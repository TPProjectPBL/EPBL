/* sim.js — 确定性合成数据生成器（演示 / 回归用，不是真人实测）
 *
 * 目的：在没有摄像头与受试者的环境里，让指标、评分、图表跑在可复现的数据上。
 * 约束：输出必须携带 synthetic:true，任何对外材料不得当作真人结论。
 *
 * 模型：pred = target + 偏心收缩 + 逐点偏置 + AR(1) 平滑噪声 + 偶发离群 + 慢漂移
 * 离群点模拟误检；AR(1) 保证静止抖动落在真实量级。
 */

export const ENGINES = {
  shared: {
    id: "shared",
    name: "共享模型 · MediaPipe",
    tag: "shared-gaze",
    desc: "工作台默认链路：MediaPipe FaceLandmarker + 本地回归",
    sigma: 25,
    pull: 0.055,
    perPoint: 11,
    smooth: 0.998,
    outlier: 0.012,
    outlierMag: 120,
    dropout: 0.03,
    latencyP50: 22,
    fps: 29.4,
    extras: {
      A4: 5.2, L2: 12, L3: 3.8, S2: 12, S3: 420,
      R1: 96, R2: 1.8, R3: 12,
      G1: 94, G2: 0.5, G3: 320,
      E1: 86, E2: 2.4, E3: 6,
    },
  },
  mgaze: {
    id: "mgaze",
    name: "MGazeNet · 网关",
    tag: "gaze-gateway:8901",
    desc: "本机 WebSocket 网关，258 维特征 + 岭回归",
    sigma: 22,
    pull: 0.06,
    perPoint: 11,
    smooth: 0.996,
    outlier: 0.015,
    outlierMag: 130,
    dropout: 0.045,
    latencyP50: 11,
    fps: 28.5,
    extras: {
      A4: 5.9, L2: 8, L3: 5.2, S2: 16, S3: 600,
      R1: 91, R2: 3.5, R3: 18,
      G1: 88, G2: 1.0, G3: 360,
      E1: 72, E2: 2.9, E3: 10,
    },
  },
  webgazer: {
    id: "webgazer",
    name: "WebGazer 对照",
    tag: "vendor/webgazer",
    desc: "旧对照链路，用于展示指标区分度",
    sigma: 42,
    pull: 0.09,
    perPoint: 18,
    smooth: 0.97,
    outlier: 0.05,
    outlierMag: 200,
    dropout: 0.12,
    latencyP50: 36,
    fps: 24.6,
    extras: {
      A4: 8.8, L2: 30, L3: 6.5, S2: 28, S3: 900,
      R1: 90, R2: 4.5, R3: 30,
      G1: 88, G2: 1.2, G3: 460,
      E1: 66, E2: 3.4, E3: 14,
    },
  },
};

export const ENGINE_ORDER = ["shared", "mgaze", "webgazer"];

function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function makeGauss(rng) {
  let spare = null;
  return function () {
    if (spare !== null) {
      const v = spare;
      spare = null;
      return v;
    }
    let u = 0;
    let v = 0;
    while (u === 0) u = rng();
    while (v === 0) v = rng();
    const mag = Math.sqrt(-2 * Math.log(u));
    spare = mag * Math.sin(2 * Math.PI * v);
    return mag * Math.cos(2 * Math.PI * v);
  };
}

export function buildTargets(rng) {
  const cols = 4;
  const rows = 3;
  const x0 = 0.12;
  const x1 = 0.88;
  const y0 = 0.15;
  const y1 = 0.85;
  const out = [];
  let pid = 0;
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const tx = x0 + (c * (x1 - x0)) / (cols - 1) + (rng() - 0.5) * 0.03;
      const ty = y0 + (r * (y1 - y0)) / (rows - 1) + (rng() - 0.5) * 0.03;
      out.push({ pid: pid++, tx, ty });
    }
  }
  return out;
}

export function generate(engineId, seed = 20261211, vp = { w: 1280, h: 800 }) {
  const profile = ENGINES[engineId];
  if (!profile) throw new Error("unknown engine: " + engineId);

  const rng = mulberry32(seed);
  const gauss = makeGauss(rng);
  const targets = buildTargets(rng);

  const samples = [];
  const dt = 1000 / profile.fps;
  const settleMs = 500;
  const pointMs = 2000;
  const frames = Math.round(pointMs / dt);
  let t = 0;
  const cx = 0.5;
  const cy = 0.5;

  const offsets = targets.map(() => ({
    x: gauss() * profile.perPoint,
    y: gauss() * profile.perPoint,
  }));
  const driftDir = (rng() - 0.5) * 2;
  let noiseX = 0;
  let noiseY = 0;
  const a = profile.smooth;
  const k = Math.sqrt(1 - a * a);
  const totalMs = frames * dt * targets.length;

  for (let p = 0; p < targets.length; p++) {
    const { tx, ty, pid } = targets[p];
    const off = offsets[p];
    for (let f = 0; f < frames; f++) {
      const tInPoint = f * dt;
      const inWindow = tInPoint >= settleMs;
      if (inWindow) {
        const drop = rng() < profile.dropout;
        const outl = rng() < profile.outlier;
        noiseX = a * noiseX + k * gauss() * profile.sigma;
        noiseY = a * noiseY + k * gauss() * profile.sigma;

        const shrinkX = -profile.pull * (tx - cx) * vp.w;
        const shrinkY = -profile.pull * (ty - cy) * vp.h;
        const driftPx = (t / totalMs) * profile.sigma * 0.8 * driftDir;

        let ex = off.x + shrinkX + noiseX + driftPx;
        let ey = off.y + shrinkY + noiseY + driftPx * 0.5;
        if (outl) {
          const ang = rng() * Math.PI * 2;
          const mag = profile.outlierMag * (0.6 + rng() * 0.8);
          ex += Math.cos(ang) * mag;
          ey += Math.sin(ang) * mag;
        }

        let latency;
        if (rng() < 0.06) latency = profile.latencyP50 * 1.7 * (0.9 + rng() * 0.3);
        else latency = profile.latencyP50 * (0.8 + rng() * 0.5);

        samples.push({
          pid,
          t,
          tx,
          ty,
          px: tx + ex / vp.w,
          py: ty + ey / vp.h,
          ok: !drop,
          latency: Math.round(latency * 10) / 10,
        });
      } else {
        noiseX = a * noiseX + k * gauss() * profile.sigma;
        noiseY = a * noiseY + k * gauss() * profile.sigma;
      }
      t += dt;
    }
  }

  const extras = {};
  const percentKeys = new Set(["A5", "A4", "S2", "R1", "R2", "G1", "E1", "E3"]);
  for (const [key, value] of Object.entries(profile.extras)) {
    const wobble = 1 + (rng() - 0.5) * 0.06;
    extras[key] = percentKeys.has(key)
      ? Math.round(Math.min(99.9, value * wobble) * 10) / 10
      : Math.round(value * wobble * 10) / 10;
  }

  return {
    samples,
    targets,
    extras,
    meta: {
      synthetic: true,
      engine: profile.id,
      engineName: profile.name,
      engineTag: profile.tag,
      engineDesc: profile.desc,
      seed,
      viewport: vp,
      settleMs,
      pointMs,
      generatedAt: new Date().toISOString(),
    },
  };
}
