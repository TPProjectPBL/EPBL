import { ENGINES, ENGINE_ORDER, generate } from "./lib/sim.js";
import { summarize, perTargetMeans, errorsPx } from "./lib/metrics.js";
import { evaluate, THRESHOLDS } from "./lib/scoring.js";
import { drawScatter, drawHistogram, drawLatency, drawDimensions } from "./lib/charts.js";

const EMBEDDED = window.self !== window.top;
if (EMBEDDED) document.body.classList.add("embedded");

const VIEWPORT = { w: 1280, h: 800 };
const DEFAULT_SEED = 20261211;

const state = {
  engine: "shared",
  seed: DEFAULT_SEED,
  data: null,
  result: null,
  comparison: [],
};

const $ = (id) => document.getElementById(id);

function fmt(v, digits = 1) {
  if (!Number.isFinite(v)) return "—";
  return v.toFixed(digits);
}

function gradeClass(grade) {
  return "grade-" + grade.toLowerCase();
}

function buildTabs() {
  const wrap = $("engine-tabs");
  wrap.textContent = "";
  for (const id of ENGINE_ORDER) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "tab";
    b.dataset.engine = id;
    b.setAttribute("role", "tab");
    b.innerHTML = `<strong>${ENGINES[id].name}</strong><span>${ENGINES[id].tag}</span>`;
    b.addEventListener("click", () => {
      if (state.engine === id) return;
      state.engine = id;
      render();
    });
    wrap.appendChild(b);
  }
}

function compute() {
  const data = generate(state.engine, state.seed, VIEWPORT);
  const s = summarize(data.samples, VIEWPORT);
  const metrics = {
    A1: s.mae,
    A2: s.p90,
    A3: s.hit,
    A5: s.dropout,
    L1: s.latencyP95,
    L4: s.fps,
    S1: s.jitter,
    ...data.extras,
  };
  const result = evaluate(metrics);
  const means = perTargetMeans(data.samples, VIEWPORT);
  const errs = errorsPx(data.samples, VIEWPORT);
  return { data, summary: s, metrics, result, means, errs };
}

function renderVerdict(ctx) {
  const { result, summary } = ctx;
  const ring = $("grade-ring");
  ring.style.setProperty("--p", String(Math.round(result.score)));
  ring.className = "ring " + gradeClass(result.grade);
  $("grade-letter").textContent = result.grade;

  const gates = result.checks.filter((c) => THRESHOLDS.gates.includes(c.id));
  const failed = gates.filter((c) => !c.pass);
  $("verdict-title").textContent = failed.length
    ? "未通过硬门槛"
    : result.grade === "D"
      ? "总分不足，判为 D"
      : "通过硬门槛";
  $("verdict-sub").textContent =
    `加权分 ${fmt(result.score)} / 100 · 有效样本 ${summary.valid} / ${summary.total} · 阈值 ${result.thresholdVersion}`;

  const list = $("gate-list");
  list.textContent = "";
  for (const g of gates) {
    const chip = document.createElement("span");
    chip.className = "chip " + (g.pass ? "ok" : "bad");
    chip.textContent = `${g.pass ? "通过" : "未过"} · ${g.id} ${g.label} ${fmt(g.value, 1)}${g.unit}（≤${g.hard}）`;
    list.appendChild(chip);
  }
}

function renderKpis(ctx) {
  const { summary } = ctx;
  $("kpi-mae").textContent = fmt(summary.mae, 1);
  $("kpi-mae-sub").textContent = `P90 ${fmt(summary.p90, 1)}px · 软目标 ≤40px`;
  $("kpi-hit").textContent = fmt(summary.hit, 1);
  $("kpi-hit-sub").textContent = `误差 ≤70px 的帧占比 · 门槛 ≥80%`;
  $("kpi-p95").textContent = fmt(summary.latencyP95, 1);
  $("kpi-p95-sub").textContent = `P50 ${fmt(summary.latencyP50, 1)}ms · 30fps 预算 33.3ms`;
  $("kpi-fps").textContent = fmt(summary.fps, 1);
  $("kpi-fps-sub").textContent = `持续帧率 · 门槛 ≥24fps`;
  $("kpi-jitter").textContent = fmt(summary.jitter, 0);
  $("kpi-jitter-sub").textContent = `px/s · 剔除最大 5% 离群后 RMS`;
  $("kpi-drop").textContent = fmt(summary.dropout, 1);
  $("kpi-drop-sub").textContent = `无脸/丢帧 · 门槛 ≤10%`;
}

function renderMeta(ctx) {
  const { data } = ctx;
  $("meta-line").textContent = `${data.meta.engineDesc} · seed ${data.meta.seed} · 视口 ${VIEWPORT.w}×${VIEWPORT.h} · 每点丢弃前 ${data.meta.settleMs}ms`;
  $("engine-note").textContent = data.meta.synthetic
    ? "当前展示为合成数据，用于验证指标与图表；接入真实采集后同一套计算无需改动。"
    : "";
}

function renderCharts(ctx) {
  drawScatter($("c-scatter"), { samples: ctx.data.samples, means: ctx.means }, VIEWPORT);
  drawHistogram($("c-hist"), ctx.errs, THRESHOLDS.hitLimitPx);
  drawLatency(
    $("c-latency"),
    ctx.data.samples.filter((s) => s.ok).map((s) => s.latency)
  );
  drawDimensions($("c-dims"), ctx.result.dimensions);
}

function renderChecks(ctx) {
  const body = $("checks-body");
  body.textContent = "";
  for (const c of ctx.result.checks) {
    const tr = document.createElement("tr");
    const isGate = THRESHOLDS.gates.includes(c.id);
    tr.innerHTML = `
      <td class="mono">${c.id}${isGate ? '<span class="gate">门槛</span>' : ""}</td>
      <td>${c.label}</td>
      <td class="num">${fmt(c.value, 1)}<span class="unit">${c.unit}</span></td>
      <td class="num muted">${c.dir === "lower" ? "≤" : "≥"} ${c.hard}</td>
      <td class="num muted">${fmt(c.score, 0)}</td>
      <td><span class="pill ${c.pass ? "ok" : "bad"}">${c.pass ? "通过" : "未过"}</span></td>`;
    body.appendChild(tr);
  }
}

function renderComparison() {
  state.comparison = ENGINE_ORDER.map((id) => {
    const { summary, result } = (() => {
      const data = generate(id, state.seed, VIEWPORT);
      const s = summarize(data.samples, VIEWPORT);
      const metrics = { A1: s.mae, A2: s.p90, A3: s.hit, A5: s.dropout, L1: s.latencyP95, L4: s.fps, S1: s.jitter, ...data.extras };
      return { summary: s, result: evaluate(metrics) };
    })();
    return { id, summary, result };
  });

  const body = $("compare-body");
  body.textContent = "";
  for (const row of state.comparison) {
    const tr = document.createElement("tr");
    if (row.id === state.engine) tr.className = "current";
    tr.innerHTML = `
      <td><strong>${ENGINES[row.id].name}</strong><span class="tag">${ENGINES[row.id].tag}</span></td>
      <td><span class="pill ${row.result.grade === "A" ? "ok" : row.result.grade === "D" ? "bad" : "warn"}">${row.result.grade}</span></td>
      <td class="num">${fmt(row.result.score, 1)}</td>
      <td class="num">${fmt(row.summary.mae, 1)}</td>
      <td class="num">${fmt(row.summary.hit, 1)}</td>
      <td class="num">${fmt(row.summary.latencyP95, 1)}</td>
      <td class="num">${fmt(row.summary.fps, 1)}</td>`;
    body.appendChild(tr);
  }
}

function render() {
  const ctx = compute();
  state.data = ctx.data;
  state.result = ctx.result;

  for (const b of $("engine-tabs").querySelectorAll(".tab")) {
    const on = b.dataset.engine === state.engine;
    b.classList.toggle("active", on);
    b.setAttribute("aria-selected", on ? "true" : "false");
  }

  renderVerdict(ctx);
  renderKpis(ctx);
  renderMeta(ctx);
  renderCharts(ctx);
  renderChecks(ctx);
  renderComparison();
  $("seed-input").value = String(state.seed);
}

function exportJson() {
  const { data, summary, metrics, result, means } = compute();
  const payload = {
    schema: "bench-result/v1",
    synthetic: true,
    note: "合成演示数据，不是真人实测结果",
    thresholdVersion: result.thresholdVersion,
    generatedAt: new Date().toISOString(),
    meta: data.meta,
    summary,
    metrics,
    evaluation: {
      score: result.score,
      grade: result.grade,
      pass: result.pass,
      gatePass: result.gatePass,
      failedGates: result.failedGates,
      checks: result.checks,
      dimensions: result.dimensions,
    },
    targets: means,
  };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `bench-${data.meta.engine}-${state.seed}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 4000);
  $("export-note").textContent = `已导出 bench-${data.meta.engine}-${state.seed}.json（含 synthetic:true 标记）`;
}

function bind() {
  $("btn-export").addEventListener("click", exportJson);
  $("btn-reseed").addEventListener("click", () => {
    state.seed = Math.floor(Math.random() * 90000000) + 10000000;
    render();
  });
  $("seed-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const v = Number($("seed-input").value);
    if (Number.isFinite(v) && v > 0) {
      state.seed = Math.floor(v);
      render();
    }
  });

  const ro = new ResizeObserver(() => {
    if (!state.data) return;
    drawScatter($("c-scatter"), { samples: state.data.samples, means: perTargetMeans(state.data.samples, VIEWPORT) }, VIEWPORT);
    drawHistogram($("c-hist"), errorsPx(state.data.samples, VIEWPORT), THRESHOLDS.hitLimitPx);
    drawLatency($("c-latency"), state.data.samples.filter((s) => s.ok).map((s) => s.latency));
    drawDimensions($("c-dims"), state.result.dimensions);
  });
  ro.observe($("charts"));
}

buildTabs();
bind();
render();
