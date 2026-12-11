/* scoring.js — 阈值、硬门槛与等级（纯函数）
 *
 * 任何指标先过硬门槛，再算加权分。硬门槛失败 => 等级 D，与总分无关。
 */

export const THRESHOLDS = {
  version: "bench-v1.0.0",
  hitLimitPx: 70,
  metrics: {
    A1: { label: "平均偏差", unit: "px", dir: "lower", soft: 40, hard: 70 },
    A2: { label: "P90 偏差", unit: "px", dir: "lower", soft: 70, hard: 120 },
    A3: { label: "命中率", unit: "%", dir: "higher", soft: 92, hard: 80 },
    A4: { label: "标定留一误差", unit: "%diag", dir: "lower", soft: 5, hard: 9 },
    A5: { label: "无样本率", unit: "%", dir: "lower", soft: 3, hard: 10 },
    L1: { label: "端到端延迟 P95", unit: "ms", dir: "lower", soft: 33.3, hard: 50 },
    L2: { label: "推理延迟 P50", unit: "ms", dir: "lower", soft: 15, hard: 34 },
    L3: { label: "冷启动", unit: "s", dir: "lower", soft: 4, hard: 8 },
    L4: { label: "持续帧率", unit: "fps", dir: "higher", soft: 28, hard: 24 },
    S1: { label: "静止抖动", unit: "px/s", dir: "lower", soft: 60, hard: 120 },
    S2: { label: "60 秒漂移", unit: "px/min", dir: "lower", soft: 15, hard: 30 },
    S3: { label: "遮挡恢复", unit: "ms", dir: "lower", soft: 500, hard: 1000 },
    R1: { label: "长稳帧率保持", unit: "%", dir: "higher", soft: 95, hard: 90 },
    R2: { label: "长稳丢帧", unit: "%", dir: "lower", soft: 2, hard: 5 },
    R3: { label: "内存增长", unit: "MB", dir: "lower", soft: 25, hard: 50 },
    G1: { label: "手势准确率", unit: "%", dir: "higher", soft: 95, hard: 90 },
    G2: { label: "误触发率", unit: "次/min", dir: "lower", soft: 0.3, hard: 1 },
    G3: { label: "手势确认延迟", unit: "ms", dir: "lower", soft: 300, hard: 500 },
    E1: { label: "联合命中率", unit: "%", dir: "higher", soft: 90, hard: 80 },
    E2: { label: "单次用时", unit: "s", dir: "lower", soft: 2, hard: 3 },
    E3: { label: "误点率", unit: "%", dir: "lower", soft: 5, hard: 10 },
  },
  dimensions: {
    accuracy: { label: "准确性", weight: 0.4, parts: { A1: 0.5, A2: 0.25, A3: 0.25 } },
    latency: { label: "实时性", weight: 0.2, parts: { L1: 0.7, L4: 0.3 } },
    stability: { label: "稳定性", weight: 0.15, parts: { S1: 0.6, S2: 0.4 } },
    reliability: { label: "可靠性", weight: 0.15, parts: { R1: 0.6, R2: 0.4 } },
    interaction: { label: "交互可用性", weight: 0.1, parts: { E1: 0.5, E2: 0.25, E3: 0.25 } },
  },
  gates: ["A1", "A3", "L1"],
};

/** 单项得分：软目标 = 100，硬阈值 = 60，越过硬阈值后线性衰减到 0 */
export function metricScore(id, value) {
  const spec = THRESHOLDS.metrics[id];
  if (!spec || !Number.isFinite(value)) return null;
  if (spec.dir === "lower") {
    if (value <= spec.soft) return 100;
    if (value <= spec.hard) {
      const t = (value - spec.soft) / (spec.hard - spec.soft);
      return 100 - 40 * t;
    }
    if (value >= spec.hard * 2) return 0;
    return Math.max(0, 60 - 60 * ((value - spec.hard) / spec.hard));
  }
  if (value >= spec.soft) return 100;
  if (value >= spec.hard) {
    const t = (value - spec.hard) / (spec.soft - spec.hard);
    return 60 + 40 * t;
  }
  const floor = spec.hard / 2;
  if (value <= floor) return 0;
  return Math.max(0, 60 * ((value - floor) / floor));
}

export function checkMetric(id, value) {
  const spec = THRESHOLDS.metrics[id];
  if (!spec) return null;
  const pass = spec.dir === "lower" ? value <= spec.hard : value >= spec.hard;
  return {
    id,
    label: spec.label,
    unit: spec.unit,
    dir: spec.dir,
    value,
    soft: spec.soft,
    hard: spec.hard,
    pass,
    score: metricScore(id, value),
  };
}

export function evaluate(metrics) {
  const checks = [];
  for (const id of Object.keys(THRESHOLDS.metrics)) {
    if (Number.isFinite(metrics[id])) checks.push(checkMetric(id, metrics[id]));
  }

  const byId = Object.fromEntries(checks.map((c) => [c.id, c]));
  const dims = {};
  let weighted = 0;
  let weightSum = 0;

  for (const [key, dim] of Object.entries(THRESHOLDS.dimensions)) {
    let acc = 0;
    let wsum = 0;
    const parts = [];
    for (const [mid, w] of Object.entries(dim.parts)) {
      const c = byId[mid];
      if (!c) continue;
      acc += c.score * w;
      wsum += w;
      parts.push({ id: mid, score: Math.round(c.score) });
    }
    if (wsum === 0) continue;
    const score = acc / wsum;
    dims[key] = { key, label: dim.label, score, parts };
    weighted += score * dim.weight;
    weightSum += dim.weight;
  }

  const total = weightSum > 0 ? weighted / weightSum : 0;
  const failedGates = THRESHOLDS.gates.filter((id) => byId[id] && !byId[id].pass);
  const gatePass = failedGates.length === 0;

  let grade;
  if (!gatePass || total < 55) grade = "D";
  else if (total >= 85) grade = "A";
  else if (total >= 70) grade = "B";
  else grade = "C";

  return {
    checks,
    dimensions: dims,
    score: Math.round(total * 10) / 10,
    grade,
    pass: gatePass && grade !== "D",
    gatePass,
    failedGates,
    thresholdVersion: THRESHOLDS.version,
  };
}
