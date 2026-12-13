#!/usr/bin/env bash
# 安装/校验生产 Caddyfile（deploy/caddy/Caddyfile）。
#
# 用法：
#   bash scripts/deploy-caddy.sh check     # 只对比服务器与仓库，有差异返回 1
#   bash scripts/deploy-caddy.sh apply     # 备份 → 上传 → validate → 原子替换 → reload
#   FORCE=1 bash scripts/deploy-caddy.sh apply
#
# 环境变量：
#   DEPLOY_HOST   默认 root@alexiax.com
#   DEPLOY_KEY    默认 ~/.ssh/alexiax_vps
#   CADDY_REMOTE  默认 /etc/caddy/Caddyfile
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL="$ROOT/deploy/caddy/Caddyfile"
HOST="${DEPLOY_HOST:-root@alexiax.com}"
KEY="${DEPLOY_KEY:-$HOME/.ssh/alexiax_vps}"
REMOTE="${CADDY_REMOTE:-/etc/caddy/Caddyfile}"
MODE="${1:-check}"
TMP_DIR="$ROOT/.deepworks/tmp"
SSH=(ssh -i "$KEY" -o BatchMode=yes -o ConnectTimeout=15 "$HOST")

say() { printf '%s\n' "$*"; }

sha256_of() {
  if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1
  else sha256sum "$1" | cut -d' ' -f1; fi
}

[ -f "$LOCAL" ] || { say "找不到 $LOCAL"; exit 1; }

check() {
  mkdir -p "$TMP_DIR"
  local tmp="$TMP_DIR/caddy-remote.$$"
  if ! "${SSH[@]}" "test -f '$REMOTE'" 2>/dev/null; then
    say "服务器上没有 $REMOTE"
    return 1
  fi
  "${SSH[@]}" "cat '$REMOTE'" > "$tmp"
  if cmp -s "$LOCAL" "$tmp"; then
    say "OK 服务器 Caddyfile 与仓库一致（$REMOTE）"
    return 0
  fi
  say "DIFF 服务器与仓库不一致（左：服务器，右：仓库）"
  diff -u "$tmp" "$LOCAL" || true
  return 1
}

apply() {
  mkdir -p "$TMP_DIR"
  local stamp remote_hash local_hash
  stamp="$(date +%Y%m%d-%H%M%S)"
  remote_hash="$("${SSH[@]}" "sha256sum '$REMOTE' 2>/dev/null | cut -d' ' -f1" || true)"
  local_hash="$(sha256_of "$LOCAL")"
  if [ "$remote_hash" = "$local_hash" ] && [ "${FORCE:-0}" != "1" ]; then
    say "OK 内容未变化，跳过（FORCE=1 可强制重载）"
    return 0
  fi

  say "[1/4] 上传到 $REMOTE.new"
  "${SSH[@]}" "cat > '$REMOTE.new'" < "$LOCAL"

  say "[2/4] caddy validate"
  if ! "${SSH[@]}" "caddy validate --config '$REMOTE.new' --adapter caddyfile"; then
    say "FAIL 校验未通过，线上配置未动；保留 $REMOTE.new 供排查"
    return 1
  fi

  say "[3/4] 备份并替换（$stamp）"
  "${SSH[@]}" "set -e
    cp -a '$REMOTE' '$REMOTE.bak.$stamp'
    install -m 644 '$REMOTE.new' '$REMOTE'
    if ! systemctl reload caddy; then
      echo 'reload 失败，回滚到 $REMOTE.bak.$stamp'
      cp -a '$REMOTE.bak.$stamp' '$REMOTE'
      systemctl reload caddy || true
      exit 1
    fi
    systemctl is-active --quiet caddy"

  say "[4/4] 线上探活"
  local code
  code="$(curl -sL -o /dev/null -w '%{http_code}' --max-time 30 https://alexiax.com/ || true)"
  if [ "$code" != "200" ]; then
    say "FAIL 首页返回 $code；备份在 $REMOTE.bak.$stamp"
    return 1
  fi

  say "DONE 已生效。备份：$REMOTE.bak.$stamp"
  say "回滚：ssh -i $KEY $HOST \"cp -a $REMOTE.bak.$stamp $REMOTE && systemctl reload caddy\""
}

case "$MODE" in
  check) check ;;
  apply) apply ;;
  *) say "用法：bash scripts/deploy-caddy.sh [check|apply]"; exit 2 ;;
esac
