/* metrics.js — Benchmark v1 指标库（纯函数，无 DOM）
 *
 * 口径见 outputs/benchmark-系统设计报告.html 第 3 章：
 *   PAGE_NORM  x = clientX / innerWidth, y = clientY / innerHeight
 *   VIEW_PX    dx = Δx * innerWidth, dy = Δy * innerHeight
 *   DIAG_PCT   100 * e / hypot(W, H)
 *
 * 样本形状：
 *   { pid, t, tx, ty, px, py, ok, latency }
 *   pid 目标序号，t 毫秒时间戳，tx/ty 目标 PAGE_NORM，px/py 预测 PAGE_NORM
 *   ok=false 表示该帧无有效预测（无脸/丢帧）
 */

export const DEFAULT_VIEWPORT = { w: 1280, h: 800 };

export function errorPx(sample, vp = DEFAULT_VIEWPORT) {
  const dx = (sample.px - sample.tx) * vp.w;
  const dy = (sample.py - sample.ty) * vp.h;
  return Math.hypot(dx, dy);
}

export function errorsPx(samples, vp = DEFAULT_VIEWPORT) {
  const out = [];
  for (const s of samples) {
    if (s && s.ok) out.push(errorPx(s, vp));
  }
  return out;
}

export function mean(values) {
  if (!values || values.length === 0) return null;
  let sum = 0;
  for (const v of values) sum += v;
  return sum / values.length;
}

/** 线性插值分位数（与 numpy default 一致：索引 = (n-1)*q） */
export function percentile(values, q) {
  if (!values || values.length === 0) return null;
  if (q < 0 || q > 1) throw new RangeError("q must be in [0,1]");
  const sorted = [...values].sort((a, b) => a - b);
  const pos = (sorted.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  if (lo === hi) return sorted[lo];
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo);
}

export const p50 = (v) => percentile(v, 0.5);
export const p90 = (v) => percentile(v, 0.9);
export const p95 = (v) => percentile(v, 0.95);
export const p99 = (v) => percentile(v, 0.99);

/** 命中率：误差 ≤ limit 的样本占比（%） */
export function hitRate(errs, limit = 70) {
  if (!errs || errs.length === 0) return null;
  let hit = 0;
  for (const e of errs) if (e <= limit) hit++;
  return (hit / errs.length) * 100;
}

export function dropoutRate(samples) {
  if (!samples || samples.length === 0) return null;
  let valid = 0;
  for (const s of samples) if (s.ok) valid++;
  return ((samples.length - valid) / samples.length) * 100;
}

/** 有效预测帧率：逐目标统计有效帧数 / 时间跨度，再取均值 */
export function effectiveFps(samples) {
  if (!samples || samples.length < 2) return null;
  const map = new Map();
  for (const s of samples) {
    if (!s.ok) continue;
    let item = map.get(s.pid);
    if (!item) {
      item = { first: s.t, last: s.t, n: 0 };
      map.set(s.pid, item);
    }
    if (s.t < item.first) item.first = s.t;
    if (s.t > item.last) item.last = s.t;
    item.n++;
  }
  const rates = [];
  for (const item of map.values()) {
    const span = (item.last - item.first) / 1000;
    if (item.n > 1 && span > 0) rates.push((item.n - 1) / span);
  }
  return mean(rates);
}

/** 静止抖动：同目标相邻预测位移换算成 px/s，去除最大 5%（误检离群）后取 RMS */
export function jitterRms(samples, vp = DEFAULT_VIEWPORT) {
  if (!samples || samples.length < 3) return null;
  const rates = [];
  for (let i = 1; i < samples.length; i++) {
    const a = samples[i - 1];
    const b = samples[i];
    if (!a.ok || !b.ok) continue;
    if (a.pid !== b.pid) continue;
    const dt = (b.t - a.t) / 1000;
    if (!(dt > 0)) continue;
    const dp = Math.hypot((b.px - a.px) * vp.w, (b.py - a.py) * vp.h);
    rates.push(dp / dt);
  }
  if (rates.length === 0) return null;
  rates.sort((x, y) => x - y);
  const keep = Math.max(1, Math.floor(rates.length * 0.95));
  let acc = 0;
  for (let i = 0; i < keep; i++) acc += rates[i] * rates[i];
  return Math.sqrt(acc / keep);
}

/** 逐目标均值，用于散点图展示系统偏置 */
export function perTargetMeans(samples, vp = DEFAULT_VIEWPORT) {
  const map = new Map();
  for (const s of samples) {
    if (!s.ok) continue;
    let item = map.get(s.pid);
    if (!item) {
      item = { pid: s.pid, tx: s.tx, ty: s.ty, sx: 0, sy: 0, n: 0 };
      map.set(s.pid, item);
    }
    item.sx += s.px;
    item.sy += s.py;
    item.n++;
  }
  const out = [];
  for (const item of map.values()) {
    if (!item.n) continue;
    const mx = item.sx / item.n;
    const my = item.sy / item.n;
    out.push({
      pid: item.pid,
      tx: item.tx,
      ty: item.ty,
      mx,
      my,
      n: item.n,
      err: Math.hypot((mx - item.tx) * vp.w, (my - item.ty) * vp.h),
    });
  }
  return out.sort((a, b) => a.pid - b.pid);
}

/** 汇总一个会话的 A1/A2/A3/A5/L1/L4/S1 */
export function summarize(samples, vp = DEFAULT_VIEWPORT) {
  const errs = errorsPx(samples, vp);
  return {
    total: samples.length,
    valid: errs.length,
    mae: mean(errs),
    p90: p90(errs),
    p95: p95(errs),
    hit: hitRate(errs, 70),
    dropout: dropoutRate(samples),
    fps: effectiveFps(samples),
    jitter: jitterRms(samples, vp),
    latencyP50: p50(samples.filter((s) => s.ok).map((s) => s.latency)),
    latencyP95: p95(samples.filter((s) => s.ok).map((s) => s.latency)),
  };
}
