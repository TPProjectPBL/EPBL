/* charts.js — Canvas 2D 图表（无第三方依赖）
 * 所有函数接收已按 DPR 缩放好的 ctx，坐标使用 CSS 像素。
 */

const C = {
  ink: "#e8f1e5",
  muted: "#9ab497",
  faint: "#6b7f6d",
  grid: "#223326",
  indigo: "#a9db7b",
  indigoSoft: "rgba(169,219,123,0.16)",
  cyan: "#83b7e6",
  amber: "#d8a657",
  green: "#a9db7b",
  red: "#e07a7a",
  surface: "#111a13",
};

const FONT = '12px ui-sans-serif, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif';
const FONT_SMALL = '11px ui-sans-serif, -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif';

export function fitCanvas(canvas) {
  const rect = canvas.getBoundingClientRect();
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const w = Math.max(1, Math.round(rect.width));
  const h = Math.max(1, Math.round(rect.height));
  if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) {
    canvas.width = Math.round(w * dpr);
    canvas.height = Math.round(h * dpr);
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  return { ctx, w, h };
}

function text(ctx, str, x, y, { color = C.muted, font = FONT, align = "left", baseline = "middle" } = {}) {
  ctx.fillStyle = color;
  ctx.font = font;
  ctx.textAlign = align;
  ctx.textBaseline = baseline;
  ctx.fillText(str, x, y);
}

function dashed(ctx, x1, y1, x2, y2, color, dash = [4, 4]) {
  ctx.save();
  ctx.setLineDash(dash);
  ctx.strokeStyle = color;
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.lineTo(x2, y2);
  ctx.stroke();
  ctx.restore();
}

/* 目标网格散点：圆 = 目标，点 = 逐帧预测，短线 = 系统偏置 */
export function drawScatter(canvas, data, vp) {
  const { ctx, w, h } = fitCanvas(canvas);
  const pad = 26;
  const iw = w - pad * 2;
  const ih = h - pad * 2;
  const X = (nx) => pad + nx * iw;
  const Y = (ny) => pad + ny * ih;

  ctx.save();
  ctx.strokeStyle = C.grid;
  ctx.lineWidth = 1;
  for (let i = 1; i <= 3; i++) {
    const gx = pad + (iw * i) / 4;
    const gy = pad + (ih * i) / 4;
    ctx.beginPath();
    ctx.moveTo(gx, pad);
    ctx.lineTo(gx, h - pad);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(pad, gy);
    ctx.lineTo(w - pad, gy);
    ctx.stroke();
  }
  ctx.strokeStyle = "#2b3f2e";
  ctx.strokeRect(pad, pad, iw, ih);
  ctx.restore();

  // 逐帧预测
  ctx.fillStyle = C.indigoSoft;
  for (const s of data.samples) {
    if (!s.ok) continue;
    ctx.beginPath();
    ctx.arc(X(s.px), Y(s.py), 1.7, 0, Math.PI * 2);
    ctx.fill();
  }

  for (const t of data.means) {
    const mx = X(t.mx);
    const my = Y(t.my);
    const tx = X(t.tx);
    const ty = Y(t.ty);

    ctx.strokeStyle = C.amber;
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(tx, ty);
    ctx.lineTo(mx, my);
    ctx.stroke();

    ctx.fillStyle = C.amber;
    ctx.beginPath();
    ctx.arc(mx, my, 2.6, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = C.ink;
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.arc(tx, ty, 6, 0, Math.PI * 2);
    ctx.stroke();
    ctx.fillStyle = "rgba(17,26,19,0.9)";
    ctx.fill();
  }

  text(ctx, "● 逐帧预测", pad, 12, { color: C.indigo });
  text(ctx, "○ 目标　— 偏置", w - pad, 12, { color: C.muted, align: "right" });
  text(ctx, `${vp.w}×${vp.h}`, pad, h - 8, { font: FONT_SMALL, color: C.faint });
}

/* 误差分布：直方图 + 70px 硬阈值 + 中位数 */
export function drawHistogram(canvas, errs, limit = 70) {
  const { ctx, w, h } = fitCanvas(canvas);
  if (!errs.length) {
    text(ctx, "无有效样本", w / 2, h / 2, { align: "center" });
    return;
  }
  const padL = 34;
  const padR = 14;
  const padT = 18;
  const padB = 26;
  const iw = w - padL - padR;
  const ih = h - padT - padB;

  const maxErr = Math.max(limit * 1.6, Math.ceil(Math.max(...errs) / 20) * 20);
  const bins = 22;
  const step = maxErr / bins;
  const counts = new Array(bins).fill(0);
  for (const e of errs) {
    const i = Math.min(bins - 1, Math.floor(e / step));
    counts[i]++;
  }
  const maxCount = Math.max(...counts);

  for (let i = 0; i <= 3; i++) {
    const y = padT + (ih * i) / 3;
    dashed(ctx, padL, y, padL + iw, y, C.grid, [3, 3]);
  }

  const bw = iw / bins;
  for (let i = 0; i < bins; i++) {
    const bh = (counts[i] / maxCount) * ih;
    const x = padL + i * bw;
    const y = padT + ih - bh;
    ctx.fillStyle = (i + 1) * step <= limit ? "rgba(169,219,123,0.42)" : "rgba(224,122,122,0.38)";
    ctx.fillRect(x + 1, y, Math.max(1, bw - 2), bh);
  }

  const tx = padL + (limit / maxErr) * iw;
  ctx.strokeStyle = C.red;
  ctx.lineWidth = 1.5;
  ctx.beginPath();
  ctx.moveTo(tx, padT);
  ctx.lineTo(tx, padT + ih);
  ctx.stroke();
  text(ctx, `${limit}px 阈值`, tx + 4, padT + 8, { color: C.red, font: FONT_SMALL });

  text(ctx, "0", padL, padT + ih + 12, { font: FONT_SMALL, color: C.faint, align: "center" });
  text(ctx, `${Math.round(maxErr)}px`, padL + iw, padT + ih + 12, { font: FONT_SMALL, color: C.faint, align: "right" });
  text(ctx, `${errs.length} 帧`, padL + iw, padT - 6, { font: FONT_SMALL, color: C.faint, align: "right" });
}

/* 延迟 CDF：P50 / P95 标注 */
export function drawLatency(canvas, latencies) {
  const { ctx, w, h } = fitCanvas(canvas);
  const vals = latencies.filter((v) => Number.isFinite(v)).sort((a, b) => a - b);
  if (vals.length < 2) {
    text(ctx, "无延迟样本", w / 2, h / 2, { align: "center" });
    return;
  }
  const padL = 34;
  const padR = 16;
  const padT = 18;
  const padB = 26;
  const iw = w - padL - padR;
  const ih = h - padT - padB;
  const maxV = Math.max(50, Math.ceil(vals[vals.length - 1] / 10) * 10);

  for (let i = 0; i <= 2; i++) {
    const y = padT + (ih * i) / 2;
    dashed(ctx, padL, y, padL + iw, y, C.grid, [3, 3]);
    text(ctx, `${100 - i * 50}%`, padL - 6, y, { font: FONT_SMALL, color: C.faint, align: "right" });
  }

  ctx.strokeStyle = C.cyan;
  ctx.lineWidth = 2;
  ctx.beginPath();
  for (let i = 0; i < vals.length; i++) {
    const x = padL + (vals[i] / maxV) * iw;
    const y = padT + ih - ((i + 1) / vals.length) * ih;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();

  const q = (p) => vals[Math.min(vals.length - 1, Math.floor((vals.length - 1) * p))];
  for (const [label, v, color] of [
    ["P50", q(0.5), C.muted],
    ["P95", q(0.95), C.red],
  ]) {
    const x = padL + (v / maxV) * iw;
    dashed(ctx, x, padT, x, padT + ih, color, [4, 3]);
    text(ctx, `${label} ${v.toFixed(0)}ms`, x - 4, padT + 8, { font: FONT_SMALL, color, align: "right" });
  }

  text(ctx, "0", padL, padT + ih + 12, { font: FONT_SMALL, color: C.faint, align: "center" });
  text(ctx, `${maxV}ms`, padL + iw, padT + ih + 12, { font: FONT_SMALL, color: C.faint, align: "right" });
}

/* 五维得分条 */
export function drawDimensions(canvas, dims) {
  const { ctx, w, h } = fitCanvas(canvas);
  const entries = Object.values(dims);
  if (!entries.length) return;
  const padL = 74;
  const padR = 30;
  const padT = 12;
  const iw = w - padL - padR;
  const rowH = (h - padT * 2) / entries.length;
  const barH = Math.min(16, rowH * 0.42);

  for (let i = 0; i < entries.length; i++) {
    const d = entries[i];
    const y = padT + rowH * i + rowH / 2;
    text(ctx, d.label, padL - 10, y, { color: C.ink, align: "right" });

    ctx.fillStyle = "rgba(169,219,123,0.10)";
    roundRect(ctx, padL, y - barH / 2, iw, barH, barH / 2);
    ctx.fill();

    const color = d.score >= 85 ? C.green : d.score >= 60 ? C.amber : C.red;
    ctx.fillStyle = color;
    roundRect(ctx, padL, y - barH / 2, Math.max(2, (iw * d.score) / 100), barH, barH / 2);
    ctx.fill();

    text(ctx, String(Math.round(d.score)), padL + iw + 8, y, { color, align: "left" });
  }

  // 60 分参考线（硬阈值折算）
  const gx = padL + iw * 0.6;
  dashed(ctx, gx, padT, gx, h - padT, C.faint, [3, 3]);
  text(ctx, "60", gx, h - 2, { font: FONT_SMALL, color: C.faint, align: "center" });
}

function roundRect(ctx, x, y, w, h, r) {
  const rr = Math.min(r, h / 2, w / 2);
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}
