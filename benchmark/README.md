# 基准 Benchmark

三种引擎同口径对比：精度、实时性、稳定性、可靠性、交互可用性。
阈值与口径来自 `outputs/benchmark-系统设计报告.html` 第 3 章，版本 `bench-v1.0.0`。

## 重要：当前是合成数据

页面上所有数值由 `lib/sim.js` 的确定性生成器产生，**不是真人实测**。

- 同一 seed 必然复现同一组数字，便于回归与演示；
- 导出 JSON 固定带 `synthetic: true`；
- 不要把这些数字写进答辩材料、论文或对外文档当作实测结论。

真实数据接入见下方「接入真实采集」。

## 目录

```
benchmark/
  index.html            页面
  bench.css             样式
  app.js                渲染与交互
  lib/metrics.js        纯函数指标：A1/A2/A3/A5/L1/L4/S1
  lib/scoring.js        阈值、硬门槛、五维加权与 A–D 等级
  lib/sim.js            确定性合成样本生成器（演示用）
  lib/charts.js         Canvas 图表：散点 / 直方图 / 延迟 CDF / 五维
  __tests__/            node --test 单测（17 例）
  package.json          仅为声明 ESM 与测试命令，无依赖、无需 npm install
```

## 本地运行

```sh
# 任意静态服务器，必须在项目根启动，否则 ../workbench/ 链接失效
python3 -m http.server 8131
# 打开 http://127.0.0.1:8131/benchmark/
```

单测（项目自带 node，无 npm 依赖）：

```sh
node --test benchmark/__tests__/*.test.mjs
```

## 指标口径

| ID | 指标 | 定义 | 硬阈值 |
| --- | --- | --- | --- |
| A1 | 平均偏差 | 有效帧 `e = hypot(Δx·W, Δy·H)` 的均值 | ≤70px |
| A2 | P90 偏差 | 同一误差集合的 90 分位 | ≤120px |
| A3 | 命中率 | `e ≤ 70px` 的帧占比 | ≥80% |
| A5 | 无样本率 | `ok=false` 帧占比 | ≤10% |
| L1 | 端到端延迟 P95 | 采集到渲染的 95 分位 | ≤50ms |
| L4 | 持续帧率 | 逐目标有效帧 / 时间跨度 | ≥24fps |
| S1 | 静止抖动 | 同目标相邻位移折算 px/s，去最大 5% 后 RMS | ≤120px/s |

评分：准确 40% / 实时 20% / 稳定 15% / 可靠 15% / 交互 10%。
A1、A3、L1 任一未过，等级直接为 D，与总分无关。

## 接入真实采集

样本形状（坐标一律 `PAGE_NORM`）：

```js
{ pid, t, tx, ty, px, py, ok, latency }
```

两条路：

1. 保留页面，改 `lib/sim.js` 的 `generate()` 返回真实样本；
2. 或在别的模块里直接调用：

```js
import { summarize, errorsPx } from "./lib/metrics.js";
import { evaluate } from "./lib/scoring.js";

const s = summarize(samples, { w: innerWidth, h: innerHeight });
const result = evaluate({ A1: s.mae, A2: s.p90, A3: s.hit, A5: s.dropout, L1: s.latencyP95, L4: s.fps, S1: s.jitter });
```

图表与 `evaluate()` 不依赖数据来源，替换样本即可。
真实采集必须遵守：每点丢弃前 500ms、后台切换 >200ms 作废、3 人 × 3 轮取中位数。

## 改动约定

- 阈值只在 `lib/scoring.js` 的 `THRESHOLDS` 改，并同步版本号与设计报告；
- 指标实现只放在 `lib/metrics.js`，新增指标必须补 `__tests__` 已知答案用例；
- 页面不得引入第三方图表库或构建步骤，保持零依赖、离线可跑。
