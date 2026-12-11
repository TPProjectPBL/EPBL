import test from "node:test";
import assert from "node:assert/strict";
import {
  errorPx,
  errorsPx,
  mean,
  percentile,
  p90,
  p95,
  hitRate,
  dropoutRate,
  effectiveFps,
  jitterRms,
  perTargetMeans,
  summarize,
} from "../lib/metrics.js";

const VP = { w: 1000, h: 1000 };

function sample(over = {}) {
  return { pid: 0, t: 0, tx: 0.5, ty: 0.5, px: 0.5, py: 0.5, ok: true, latency: 20, ...over };
}

const close = (a, b, eps = 1e-6) => assert.ok(Math.abs(a - b) < eps, `${a} != ${b}`);

test("errorPx 按视口换算 PAGE_NORM 距离", () => {
  close(errorPx(sample({ px: 0.6 }), VP), 100);
  close(errorPx(sample({ py: 0.5 - 0.1 }), { w: 1000, h: 500 }), 50);
  close(errorPx(sample({ px: 0.53, py: 0.54 }), VP), Math.hypot(30, 40));
});

test("errorsPx 只统计有效帧", () => {
  const got = errorsPx([sample(), sample({ px: 0.6 }), sample({ ok: false })], VP);
  assert.equal(got.length, 2);
  close(got[0], 0);
  close(got[1], 100);
});

test("mean / percentile 与 numpy 默认口径一致", () => {
  assert.equal(mean([]), null);
  assert.equal(mean([1, 2, 3]), 2);

  const v = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];
  assert.equal(percentile(v, 0.5), 5.5);
  assert.equal(percentile(v, 0.9), 9.1);
  close(percentile(v, 0.95), 9.55);
  assert.equal(percentile([7], 0.9), 7);
  assert.equal(p90(v), 9.1);
  close(p95(v), 9.55);
  assert.throws(() => percentile(v, 1.2), RangeError);
});

test("hitRate 使用 ≤ 边界，空集合返回 null", () => {
  assert.equal(hitRate([], 70), null);
  assert.equal(hitRate([0, 69.9, 70, 70.1, 100], 70), 60);
  assert.equal(hitRate([70], 70), 100);
});

test("dropoutRate 统计无预测帧", () => {
  const s = [sample(), sample(), sample({ ok: false }), sample({ ok: false })];
  assert.equal(dropoutRate(s), 50);
  assert.equal(dropoutRate([]), null);
});

test("effectiveFps 用逐目标有效帧/时间跨度", () => {
  const s = Array.from({ length: 10 }, (_, i) => sample({ t: i * 100 }));
  assert.equal(effectiveFps(s), 10);
  assert.equal(effectiveFps([]), null);
});

test("jitterRms：静止预测为 0，离群跳变被截尾", () => {
  const still = Array.from({ length: 40 }, (_, i) => sample({ t: i * 33.3 }));
  assert.equal(jitterRms(still, VP), 0);

  const jumped = still.map((s, i) => (i === 20 ? { ...s, px: 0.9 } : s));
  const j = jitterRms(jumped, VP);
  assert.ok(j < 500, `expected trimmed jitter < 500, got ${j}`);
});

test("perTargetMeans 给出每点均值与偏置", () => {
  const s = [
    sample({ pid: 1, tx: 0.2, ty: 0.3, px: 0.3, py: 0.3 }),
    sample({ pid: 1, tx: 0.2, ty: 0.3, px: 0.3, py: 0.3 }),
    sample({ pid: 0, tx: 0.5, ty: 0.5 }),
    sample({ pid: 1, ok: false, px: 0.9, py: 0.9 }),
  ];
  const got = perTargetMeans(s, VP);
  assert.equal(got.length, 2);
  const p1 = got.find((x) => x.pid === 1);
  assert.equal(p1.mx, 0.3);
  assert.equal(p1.n, 2);
  assert.equal(Math.round(p1.err), 100);
});

test("summarize 汇总 A1/A2/A3/A5", () => {
  const s = [
    sample({ px: 0.5, py: 0.5 }),
    sample({ px: 0.53, py: 0.5 }),
    sample({ px: 0.54, py: 0.5 }),
    sample({ px: 0.6, py: 0.5, latency: 40 }),
    sample({ ok: false }),
  ];
  const got = summarize(s, VP);
  assert.equal(got.total, 5);
  assert.equal(got.valid, 4);
  close(got.mae, 42.5);
  assert.equal(got.hit, 75);
  assert.equal(got.dropout, 20);
  close(got.p90, 82);
});
