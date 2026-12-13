# 工作台 E2E 回归

`run_e2e.py` 用 Playwright 守住三条曾经出过问题、且最容易复发的路径：

| 用例 | 断言 |
| --- | --- |
| `fresh` | 新访客首页 5 张卡，**0** 个 wasm / 模型 / bundle 请求，不开摄像头、不开推理 |
| `warm-single-fetch` | 标定路径 wasm 只下载 **1** 次、模型只下载 **1** 次，总传输约 **11.9MB**，引擎初始化成功 |
| `cancel` | 下载中途取消后 `engineLoading=false`、未下完、无残留面板/toast、无引擎错误 |

不需要真实摄像头：直接调用宿主调试接口 `__epblGazeHost.warmEngine()`，覆盖的正是标定和回首页会走的同一条链路。

## 本地运行

```bash
# 任选一个已有的 Python 环境
python3 -m pip install playwright
python3 -m playwright install chromium

python3 scripts/e2e/run_e2e.py --browser chromium
```

macOS 已装 Chrome 时可直接跑 `python3 scripts/e2e/run_e2e.py`（默认 `chrome`）。

模型不入 git，首次先取一次（CI 也会自动执行）：

```bash
bash scripts/fetch-gaze-model.sh
```

脚本会自动在随机端口启动 `scripts/serve.py`；也可以复用正在跑的服务：

```bash
python3 scripts/e2e/run_e2e.py --base-url http://127.0.0.1:8131
```

输出示例：

```
ok - fresh
ok - warm-single-fetch
ok - cancel

PASS e2e（3/3）
```

## CI

`.github/workflows/ci.yml` 会在每次 push / PR 跑：

1. `node --test benchmark/__tests__/*.test.mjs`（17 项）
2. `node --check workbench/app.js workbench/gaze-host.js`
3. 本目录的 3 条 E2E（Playwright Chromium，Linux）

## 维护提示

- `warm-single-fetch` 的 10.5–13.5MB 区间对应当前 `vision_wasm_internal.wasm`（8.3MB）+ `face_landmarker.task`（3.6MB）；换模型/引擎时同步更新区间。
- 如果以后用 Service Worker 替代 `window.fetch` 拦截，这 3 条断言仍然成立，不需要改测试。
- 只验证本地静态服务，不依赖公网、摄像头或后端 8899。
