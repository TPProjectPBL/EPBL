#!/usr/bin/env bash
# 公网站点发布：构建 → 上传到独立 release → 原子切换 symlink → 探活 → 可回滚。
#
# 用法：
#   bash scripts/deploy-site.sh deploy              # 默认：构建并发布
#   bash scripts/deploy-site.sh deploy --no-build   # 直接发布现有 dist-site
#   bash scripts/deploy-site.sh deploy --skip-health
#   bash scripts/deploy-site.sh rollback            # 切回上一个 release
#   bash scripts/deploy-site.sh rollback <name>     # 切到指定 release
#   bash scripts/deploy-site.sh list
#   bash scripts/deploy-site.sh status
#
# 环境变量：
#   DEPLOY_HOST   默认 root@alexiax.com
#   DEPLOY_KEY    默认 ~/.ssh/alexiax_vps
#   SITE_ROOT     默认 /var/www/alexiax
#   SITE_BASE_URL 默认 https://alexiax.com/air-controller
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
HOST="${DEPLOY_HOST:-root@alexiax.com}"
KEY="${DEPLOY_KEY:-$HOME/.ssh/alexiax_vps}"
SITE_ROOT="${SITE_ROOT:-/var/www/alexiax}"
APP="air-controller"
APP_DIR="$SITE_ROOT/$APP"
RELEASES="$SITE_ROOT/releases"
BASE_URL="${SITE_BASE_URL:-https://alexiax.com/air-controller}"
SSH_OPTS=(-i "$KEY" -o BatchMode=yes -o ConnectTimeout=15)
SSH_CMD="ssh -i $KEY -o BatchMode=yes -o ConnectTimeout=15"
MODE="${1:-deploy}"
shift || true

say() { printf '%s\n' "$*"; }
fail() { say "FAIL $*"; exit 1; }

md5_of() {
  if command -v md5 >/dev/null 2>&1; then md5 -q "$1"
  else md5sum "$1" | cut -d' ' -f1; fi
}

ssh_run() { ssh "${SSH_OPTS[@]}" "$HOST" "$@"; }

# 只有完整发布（有 .release-ok 标记）才参与 list/rollback，避免切到中断的半个 release。
releases_ok() {
  # 输出 “排序键|路径”；排序键去掉 legacy- 前缀，避免目录 mtime 被 rsync 改乱。
  ssh_run "for d in '$RELEASES'/*/; do
    [ -f \"\$d.release-ok\" ] || continue
    b=\${d%/}; b=\${b##*/}
    echo \"\${b#legacy-}|\${d%/}\"
  done"
}

# 把线上 symlink 原子切到目标 release；目录形态的旧站先挪进 releases 保留。
switch_to() {
  local target="$1" legacy=""
  ssh_run "set -e
    if [ -d '$APP_DIR' ] && [ ! -L '$APP_DIR' ]; then
      legacy='$RELEASES/legacy-$(date +%Y%m%d-%H%M%S)'
      mv '$APP_DIR' \"\$legacy\"
      touch \"\$legacy/.release-ok\"
      echo \"legacy=\$legacy\"
    fi
    ln -sfn '$target' '$SITE_ROOT/.$APP.next'
    mv -Tf '$SITE_ROOT/.$APP.next' '$APP_DIR'
    readlink -f '$APP_DIR'"
}

http_code() { curl -sL -o /dev/null -w '%{http_code}' --max-time 30 "$1" || true; }

health() {
  local ok=1 code build body hdr
  for path in "/" "/workbench/" "/benchmark/"; do
    code="$(http_code "$BASE_URL$path")"
    if [ "$code" = "200" ]; then say "  ok   $code  $path"; else say "  FAIL $code  $path"; ok=0; fi
  done

  build="$(grep -o "const BUILD = '[^']*'" "$ROOT/workbench/gaze-host.js" | head -1 | cut -d"'" -f2)"
  body="$(curl -s --max-time 30 "$BASE_URL/workbench/gaze-host.js" || true)"
  case "$body" in
    *"BUILD = '$build'"*) say "  ok   线上 gaze-host 构建号 $build" ;;
    *) say "  FAIL 线上 gaze-host 不是构建号 $build"; ok=0 ;;
  esac

  hdr="$(curl -sI -H 'Accept-Encoding: gzip, zstd' --max-time 30 "$BASE_URL/shared/gaze/models/face_landmarker.task" || true)"
  if printf '%s' "$hdr" | grep -qi '^content-encoding:'; then
    say "  ok   模型命中预压缩"
  else
    say "  FAIL 模型没有 content-encoding"; ok=0
  fi
  if printf '%s' "$hdr" | grep -qi '^cache-control: public, max-age=604800'; then
    say "  ok   模型长缓存"
  else
    say "  FAIL 模型缺少 7 天缓存头"; ok=0
  fi

  [ "$ok" = "1" ] || return 1
}

deploy() {
  local no_build=0 skip_health=0
  for arg in "$@"; do
    case "$arg" in
      --no-build) no_build=1 ;;
      --skip-health) skip_health=1 ;;
      *) fail "未知参数：$arg" ;;
    esac
  done

  if [ "$no_build" != "1" ]; then
    say "[1/5] 构建（SITE_BASE=/air-controller/）"
    ( cd "$ROOT" && SITE_BASE=/air-controller/ sh scripts/build-site.sh )
  else
    say "[1/5] 跳过构建"
  fi
  [ -d "$ROOT/dist-site" ] || fail "dist-site 不存在，先构建"

  local ts rel prev_target current base
  ts="$(date +%Y%m%d-%H%M%S)-$$"
  rel="$RELEASES/$ts"
  base="$(ssh_run "if [ -L '$APP_DIR' ]; then readlink -f '$APP_DIR'; elif [ -d '$APP_DIR' ]; then echo '$APP_DIR'; fi")"
  say "[2/5] 创建 release：$rel${base:+（硬链接自 $base）}"
  # 先硬链接上一版，再 rsync 同步差异：未变的大资产不重复走公网。
  if [ -n "$base" ]; then
    ssh_run "cp -al '$base' '$rel'"
  else
    ssh_run "mkdir -p '$rel'"
  fi
  ssh_run "chmod 755 '$SITE_ROOT' '$RELEASES' '$rel'"

  say "[3/5] 上传差异"
  rsync -az --delete --partial -e "$SSH_CMD" "$ROOT/dist-site/" "$HOST:$rel/"

  say "[4/5] 服务器侧收尾（权限 / zstd 变体 / 校验）"
  ssh_run "set -e
    chmod -R a+rX '$rel'
    cd '$rel/shared/gaze/models'
    if command -v zstd >/dev/null 2>&1 && [ -s face_landmarker.task ]; then
      zstd -19 -f -q face_landmarker.task -o face_landmarker.task.zst
      chmod 644 face_landmarker.task.zst
    fi
    test -s face_landmarker.task.gz"
  local local_md5 remote_md5
  local_md5="$(md5_of "$ROOT/dist-site/workbench/gaze-host.js")"
  remote_md5="$(ssh_run "md5sum '$rel/workbench/gaze-host.js' | cut -d' ' -f1")"
  [ "$local_md5" = "$remote_md5" ] || fail "gaze-host.js 上传校验失败（$local_md5 != $remote_md5）"
  ssh_run "touch '$rel/.release-ok'"
  say "  ok   gaze-host.js md5 $local_md5（release 标记完成）"

  prev_target="$(ssh_run "if [ -L '$APP_DIR' ]; then readlink -f '$APP_DIR'; elif [ -d '$APP_DIR' ]; then echo DIRECTORY; fi")"
  say "[5/5] 切换 symlink：$rel"
  local switch_out
  switch_out="$(switch_to "$rel")" || fail "symlink 切换失败"
  current="$(printf '%s\n' "$switch_out" | tail -1)"
  if [ "$prev_target" = "DIRECTORY" ]; then
    prev_target="$(printf '%s\n' "$switch_out" | sed -n 's/^legacy=//p' | tail -1)"
  fi
  say "  now -> $current"

  if [ "$skip_health" != "1" ]; then
    if ! health; then
      say "探活失败，尝试回滚"
      if [ -z "$prev_target" ] || [ "$prev_target" = "DIRECTORY" ]; then
        fail "没有可自动回滚的上一版，请手动检查 $SITE_ROOT"
      fi
      switch_to "$prev_target" >/dev/null || fail "回滚切换失败"
      health || fail "回滚后探活也失败"
      fail "已回滚到 $prev_target（新版本探活失败）"
    fi
  fi

  say ""
  say "DONE 已发布：$BASE_URL/"
  say "上一版：${prev_target:-无}"
  say "回滚：bash scripts/deploy-site.sh rollback"
}

rollback() {
  local name="${1:-}" target="" current path base
  current="$(ssh_run "readlink -f '$APP_DIR' 2>/dev/null || true")"
  [ -n "$current" ] || fail "当前不是 symlink 发布结构，先执行一次 deploy"

  while IFS= read -r path; do
    [ -n "$path" ] || continue
    base="$(basename "$path")"
    if [ -n "$name" ]; then
      if [ "$base" = "$name" ]; then target="$base"; break; fi
    elif [ "$path" != "$current" ]; then
      target="$base"; break
    fi
  done < <(releases_ok | sort -r | cut -d'|' -f2-)

  [ -n "$target" ] || fail "找不到可回滚的 release${name:+：$name}"
  say "切换：$current -> $RELEASES/$target"
  switch_to "$RELEASES/$target" >/dev/null || fail "切换失败"
  health || fail "回滚后探活失败"
  say "DONE 已回滚到 $target"
}

case "$MODE" in
  deploy) deploy "$@" ;;
  rollback) rollback "$@" ;;
  list)
    releases_ok | sort -r | cut -d'|' -f2-
    ;;
  status)
    ssh_run "if [ -L '$APP_DIR' ]; then echo \"link: \$(readlink -f '$APP_DIR')\"; elif [ -d '$APP_DIR' ]; then echo 'link: (目录，非 symlink)'; else echo 'link: missing'; fi"
    ssh_run "test -d '$APP_DIR' && echo 'docroot: ok' || echo 'docroot: missing'"
    ;;
  *) say "用法：bash scripts/deploy-site.sh [deploy|rollback|list|status]"; exit 2 ;;
esac
