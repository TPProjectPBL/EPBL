import test from "node:test";
import assert from "node:assert/strict";
import { THRESHOLDS, metricScore, checkMetric, evaluate } from "../lib/scoring.js";

const GOOD = {
  A1: 30, A2: 60, A3: 96, A4: 4, A5: 2,
  L1: 30, L2: 12, L3: 3, L4: 29,
  S1: 40, S2: 10, S3: 300,
  R1: 97, R2: 1, R3: 10,
  G1: 96, G2: 0.2, G3: 250,
  E1: 93, E2: 1.8, E3: 4,
};

test("阈值表版本与门槛冻结", () => {
  assert.equal(THRESHOLDS.version, "bench-v1.0.0");
  assert.deepEqual(THRESHOLDS.gates, ["A1", "A3", "L1"]);
  assert.equal(THRESHOLDS.hitLimitPx, 70);
});

test("metricScore：软目标 100，硬阈值 60，越过两倍硬阈值归零", () => {
  assert.equal(metricScore("A1", 40), 100);
  assert.equal(metricScore("A1", 70), 60);
  assert.equal(metricScore("A1", 140), 0);
  assert.equal(metricScore("A1", 55), 80);

  assert.equal(metricScore("A3", 92), 100);
  assert.equal(metricScore("A3", 80), 60);
  assert.equal(metricScore("A3", 40), 0);
  assert.equal(metricScore("A3", 86), 80);

  assert.equal(metricScore("A1", NaN), null);
  assert.equal(metricScore("ZZ", 1), null);
});

test("checkMetric 判定方向：lower 看 ≤，higher 看 ≥", () => {
  assert.equal(checkMetric("A1", 70).pass, true);
  assert.equal(checkMetric("A1", 70.1).pass, false);
  assert.equal(checkMetric("A3", 80).pass, true);
  assert.equal(checkMetric("A3", 79.9).pass, false);
});

test("全优数据判 A 且通过", () => {
  const r = evaluate(GOOD);
  assert.equal(r.gatePass, true);
  assert.equal(r.pass, true);
  assert.equal(r.grade, "A");
  assert.ok(r.score >= 85);
  assert.equal(r.failedGates.length, 0);
  assert.equal(r.checks.length, 21);
});

test("门槛失败时总分再高也判 D", () => {
  const r = evaluate({ ...GOOD, A1: 95, A3: 95, L1: 20 });
  assert.equal(r.gatePass, false);
  assert.equal(r.grade, "D");
  assert.equal(r.pass, false);
  assert.deepEqual(r.failedGates, ["A1"]);
});

test("中等数据落在 B/C 区间", () => {
  const mid = { ...GOOD, A1: 58, A2: 100, A3: 84, L1: 45, L4: 25, S1: 100, S2: 25, R1: 92, E1: 82, E3: 9 };
  const r = evaluate(mid);
  assert.ok(["B", "C"].includes(r.grade), `got ${r.grade} (${r.score})`);
  assert.equal(r.gatePass, true);
});

test("缺项指标不参与该维度，且不会崩溃", () => {
  const r = evaluate({ A1: 30, A3: 95, L1: 20 });
  assert.equal(r.gatePass, true);
  assert.equal(r.checks.length, 3);
  assert.ok(r.dimensions.accuracy.score > 0);
  assert.equal(r.dimensions.reliability, undefined);
});

test("五维权重之和为 1", () => {
  const sum = Object.values(THRESHOLDS.dimensions).reduce((a, d) => a + d.weight, 0);
  assert.ok(Math.abs(sum - 1) < 1e-9);
});
