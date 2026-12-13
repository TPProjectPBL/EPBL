#!/usr/bin/env python3
"""工作台视线引擎的关键回归（不依赖真实摄像头）。

覆盖三条最容易复发的路径：
  1. fresh  新访客首页不请求 wasm / 模型 / bundle
  2. warm   标定路径只下载一次 wasm + 一次模型，总传输约 11.9MB
  3. cancel 下载/初始化中途取消后立即停手，不留半截引擎

用法：
  python scripts/e2e/run_e2e.py                  # 自动起本地服务 + Chrome
  python scripts/e2e/run_e2e.py --browser chromium
  python scripts/e2e/run_e2e.py --base-url http://127.0.0.1:8131

依赖：playwright（及其浏览器）。CI 里由 workflow 安装。
"""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ASSET_NAMES = (
    "vision_wasm_internal.wasm",
    "vision_wasm_nosimd_internal.wasm",
    "face_landmarker.task",
    "vision_bundle.mjs",
)
WASM_NAMES = ("vision_wasm_internal.wasm", "vision_wasm_nosimd_internal.wasm")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_http(url: str, timeout: float = 15.0) -> None:
    end = time.time() + timeout
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200:
                    return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError(f"本地服务未就绪：{url}")


def start_server() -> tuple[subprocess.Popen, str]:
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts" / "serve.py"), str(port), str(ROOT)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    wait_http(f"{base}/workbench/")
    return proc, base


def status(pg) -> dict:
    return pg.evaluate("() => window.__epblGazeHost.getStatus()")


def test_fresh(pg, base: str) -> None:
    reqs: list[str] = []
    pg.on(
        "request",
        lambda r: reqs.append(r.url) if any(k in r.url for k in ASSET_NAMES) else None,
    )
    pg.goto(f"{base}/workbench/", wait_until="load", timeout=60000)
    pg.evaluate("sessionStorage.setItem('epbl.gaze.calibrated','1'); location.hash='#/home'")
    pg.wait_for_selector('.space-card[data-id="benchmark"]', timeout=30000)
    pg.wait_for_timeout(2500)

    cards = pg.eval_on_selector_all(".space-card", "els => els.length")
    st = status(pg)
    assert cards == 5, f"首页卡片数 {cards} != 5"
    assert not reqs, f"新访客不应请求大资产，实际：{reqs}"
    assert st["engineLoaded"] == 0, f"engineLoaded={st['engineLoaded']}"
    assert st["hasModel"] is False, "新访客不应有模型"
    assert st["inference"] is False, "新访客不应开推理"
    assert "尚未标定" in pg.inner_text("#navPill")


def test_warm_single_fetch(ctx, pg, base: str) -> None:
    cdp = ctx.new_cdp_session(pg)
    cdp.send("Network.enable")
    urls: dict[str, str] = {}
    sizes: dict[str, int] = {}
    cdp.on(
        "Network.responseReceived",
        lambda e: urls.__setitem__(e["requestId"], e["response"]["url"]),
    )
    cdp.on(
        "Network.dataReceived",
        lambda e: sizes.__setitem__(e["requestId"], sizes.get(e["requestId"], 0) + e.get("dataLength", 0)),
    )

    pg.goto(f"{base}/workbench/", wait_until="load", timeout=60000)
    pg.evaluate("async () => { await window.__epblGazeHost.warmEngine(); return 1; }")
    st = status(pg)
    # CDP 事件可能比 evaluate 晚一拍；等两个大资产的数据包基本到齐
    for _ in range(100):
        got = sum(sizes.get(rid, 0) for name in WASM_NAMES + ("face_landmarker.task",)
                  for rid, u in urls.items() if u.endswith("/" + name))
        if got > 10.5 * 1048576:
            break
        pg.wait_for_timeout(100)

    def rec(name: str) -> list[str]:
        return [rid for rid, u in urls.items() if u.endswith("/" + name)]

    wasm = [rid for name in WASM_NAMES for rid in rec(name)]
    model = rec("face_landmarker.task")
    assert len(wasm) == 1, f"wasm 应只下载 1 次，实际 {len(wasm)} 次：{urls}"
    assert len(model) == 1, f"模型应只下载 1 次，实际 {len(model)} 次：{urls}"

    if os.environ.get("E2E_DEBUG"):
        print("  debug urls:", urls)
        print("  debug sizes:", {urls.get(k, k): v for k, v in sizes.items()})
    total = sum(sizes.get(rid, 0) for rid in wasm + model) / 1048576
    assert 10.5 <= total <= 13.5, f"大资产总传输 {total:.2f}MB，期望约 11.9MB"
    assert st["engineLoaded"] > 11 * 1024 * 1024, f"engineLoaded={st['engineLoaded']}"
    assert st["engineLoading"] is False
    assert not st["engineErr"], f"引擎初始化失败：{st['engineErr']}"


def test_cancel(ctx, pg, base: str) -> None:
    cdp = ctx.new_cdp_session(pg)
    cdp.send("Network.enable")
    # 限速到 0.5MB/s，确保取消时只下了一小部分
    cdp.send(
        "Network.emulateNetworkConditions",
        {
            "offline": False,
            "latency": 20,
            "downloadThroughput": 512 * 1024,
            "uploadThroughput": 512 * 1024,
        },
    )

    pg.goto(f"{base}/workbench/", wait_until="load", timeout=60000)
    pg.evaluate("() => { window.__warmPromise = window.__epblGazeHost.warmEngine(); return 1; }")
    pg.wait_for_function(
        "() => { const s = window.__epblGazeHost.getStatus(); return s.engineLoading && s.engineLoaded > 100000; }",
        timeout=20000,
    )
    pg.evaluate("() => window.__epblGazeHost.cancel()")
    pg.wait_for_timeout(3000)

    st = status(pg)
    assert st["engineLoading"] is False, "取消后仍在加载"
    assert st["engineLoaded"] < 8 * 1024 * 1024, f"取消后仍下了 {st['engineLoaded']} 字节"
    assert not st["engineErr"], f"取消不应留下引擎错误：{st['engineErr']}"

    ui = pg.evaluate(
        "() => ({panel: !!document.getElementById('gazeHostPanel'),"
        " toast: (document.getElementById('gazeHostToast') || {}).style?.display || null})"
    )
    assert not ui["panel"], "取消后仍残留标定面板"
    assert ui["toast"] in (None, "none"), f"取消后 toast 未隐藏：{ui['toast']}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", help="已有本地服务地址；不传则自动启动 scripts/serve.py")
    ap.add_argument("--browser", choices=("chromium", "chrome"), default=os.environ.get("E2E_BROWSER") or ("chrome" if sys.platform == "darwin" else "chromium"))
    ap.add_argument("--headed", action="store_true")
    ap.add_argument("--only", choices=("fresh", "warm", "cancel"), help="只跑一条用例")
    args = ap.parse_args()

    proc = None
    if args.base_url:
        base = args.base_url.rstrip("/")
        wait_http(f"{base}/workbench/")
    else:
        proc, base = start_server()

    failures = 0
    ran = 0
    try:
        with sync_playwright() as p:
            launch_args = [
                "--use-fake-ui-for-media-stream",
                "--use-fake-device-for-media-stream",
            ]
            if sys.platform.startswith("linux"):
                launch_args.append("--no-sandbox")
            kwargs = {"headless": not args.headed, "args": launch_args}
            if args.browser == "chrome":
                kwargs["channel"] = "chrome"
            browser = p.chromium.launch(**kwargs)

            tests = [
                ("fresh", test_fresh, False),
                ("warm-single-fetch", test_warm_single_fetch, True),
                ("cancel", test_cancel, True),
            ]
            if args.only:
                tests = [t for t in tests if t[0].startswith(args.only)]
            for name, fn, needs_cdp in tests:
                ctx = browser.new_context(viewport={"width": 1440, "height": 900})
                pg = ctx.new_page()
                pg.set_default_timeout(120000)
                ran += 1
                try:
                    if needs_cdp:
                        fn(ctx, pg, base)
                    else:
                        fn(pg, base)
                    print(f"ok - {name}")
                except Exception as e:
                    failures += 1
                    print(f"not ok - {name}\n  {type(e).__name__}: {e}")
                finally:
                    ctx.close()
            browser.close()
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    print(f"\n{'PASS' if failures == 0 else 'FAIL'} e2e（{ran - failures}/{ran}）")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
