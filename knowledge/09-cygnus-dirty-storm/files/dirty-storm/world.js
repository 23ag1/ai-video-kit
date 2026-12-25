// The eruption, built on the CPU: ash and steam as gaussian puffs voxelised into density grids
// (the GPU carves, lights and ray-marches them), the lava fountain, lightning, ballistic bomb trails,
// and the point lights.
// Units: km, km/s. Must match terrain.glsl (VC, VPEAK, ENTRY, flow line) and common.glsl (MOON, CAM_Y).

import { animPlumes, animBolts, animBombs } from './world-anim.js';
import { plumeAxes, driftShape, columnStep, columnCount, columnPuff } from './axes.js';

export const WORLD = { seed: 11, top: 8.0, drift: 6.0, ash: 1.0, bolts: 1.0, arcs: 70, arcI: 1.0, steam: 1.0, fount: 1.0, entryK: 1.2 };

const VC = [1.2, 12.0], VPEAK = 2.3, ENTRY = [-2.45, 7.05];
const CAM = [0, 0.014, 0];
const BOLT_COL = [0.80, 0.74, 1.0];
const ASH_ALB = [0.44, 0.40, 0.36];        // brownish grey
const BOLT_GLOW = [0.75, 0.55, 1.0];      // light scattered in ash looks violet

const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = a => Math.sqrt(dot(a, a));
const norm = a => mul(a, 1 / (len(a) || 1));
const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
// Must match common.glsl: the density the light is baked through.
const COV_K = 0.25, ERODE = 0.8, DENS_MAX = 22, HALO = 0.3;
const densBase = b => {
  const cov = 1 - Math.exp(-b * COV_K), lo = 0.5 * ERODE;
  return DENS_MAX * Math.min(1, Math.max(0, (cov - lo) / (1 - lo))) + HALO * sm(0.03, 0.2, cov) * (1 - sm(0.35, 0.8, cov));
};

function rng(seed) {
  let a = seed | 0;
  return () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const gauss = R => Math.sqrt(-2 * Math.log(Math.max(R(), 1e-9))) * Math.cos(2 * Math.PI * R());
const randUnit = R => norm([gauss(R), gauss(R), gauss(R)]);

// Volcano profile without the noise: enough to land bombs and place strikes.
function hProf(x, z) {
  const r = Math.hypot(x - VC[0], z - VC[1]);
  return VPEAK / (1 + r * r * 0.25) - 0.20 - 0.14 * sm(0.32, 0, r) + 0.045 * Math.exp(-(((r - 0.31) / 0.07) ** 2));
}

function lavaHue(k) {
  const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  const c = mix([0.85, 0.05, 0.005], [1.0, 0.28, 0.03], sm(0, 0.5, k));
  return mix(c, [1.0, 0.68, 0.30], sm(0.5, 1, k));
}
const lavaGlow = k => mul(lavaHue(k), 0.15 + 24 * k ** 4);

function flowPoint(u) {
  const d = norm([ENTRY[0] - VC[0], 0, ENTRY[1] - VC[1]]);
  const s = [VC[0] + d[0] * 0.35, VC[1] + d[2] * 0.35];
  const e = [ENTRY[0] - s[0], ENTRY[1] - s[1]];
  const el = Math.hypot(e[0], e[1]), perp = [-e[1] / el, e[0] / el];
  const m = 0.18 * Math.sin(9 * u + 1) * 4 * u * (1 - u);
  const x = s[0] + e[0] * u + perp[0] * m, z = s[1] + e[1] * u + perp[1] * m;
  return [x, Math.max(hProf(x, z), 0) + 0.02, z];
}

// ---------- puffs

function puffTree(R, list, p, s, tau, out, levels, alb, kids) {
  list.push({ p, s, tau, alb });
  if (levels <= 0) return;
  for (let i = 0; i < kids; i++) {
    const u = norm(add(randUnit(R), mul(out, 0.9)));
    const q = add(p, mul(u, s * (0.85 + 0.35 * R())));
    puffTree(R, list, q, s * (0.36 + 0.12 * R()), tau * 0.8, u, levels - 1, alb, 3);
  }
}

function buildPlumes(R, W) {
  const list = [];
  const A = plumeAxes(W), { V, wind, side, H, driftC } = A;

  for (let h = 0; h < H * 1.04; h += columnStep(A, h)) {
    for (let i = 0, n = columnCount(A, h); i < n; i++) {
      const q = columnPuff(A, R, h);
      puffTree(R, list, q.p, q.s, 5.0 * W.ash * (0.55 + 0.45 * sm(0, 0.6, h)), q.out, 2, ASH_ALB, 5);
    }
  }
  for (let u = 0.2; u < W.drift;) {
    const { end, rv, rh } = driftShape(W, u), fade = (1 - 0.08 * u) * (1 - 0.85 * end);
    const c = driftC(u);
    const n = Math.round(4 + 2.2 * rh);
    for (let i = 0; i < n; i++) {
      const a = R() * 2 * Math.PI, q = 0.25 + 0.7 * Math.sqrt(R());
      const off = add(mul(side, Math.cos(a) * rh * q), [0, Math.sin(a) * rv * q, 0]);
      const p = add(add(c, off), mul(wind, (R() - 0.5) * 0.4 * rv));
      puffTree(R, list, p, rv * (0.38 + 0.2 * R()), 4.5 * fade * W.ash, norm(add(off, [0, 0.2, 0])), u < 3 ? 2 : 1, ASH_ALB, 5);
    }
    u += 0.33 * rv;
  }
  // Steam where the lava meets the sea.
  const E = [ENTRY[0], 0, ENTRY[1]];
  for (let h = 0; h < 1.7 * W.steam;) {
    const r = 0.10 + 0.22 * h;
    const c = add(E, add(mul(wind, 0.30 * h + 0.10 * h * h), [0, h + 0.02, 0]));
    const n = Math.round(3 + 3 * r);
    for (let i = 0; i < n; i++) {
      const a = R() * 2 * Math.PI, rad = r * (0.2 + 0.7 * Math.sqrt(R()));
      const off = add(mul(side, Math.cos(a) * rad), mul(wind, Math.sin(a) * rad));
      puffTree(R, list, add(c, off), r * (0.35 + 0.2 * R()), 2.2 * (1 - 0.45 * h / 1.7), norm(add(off, [0, 0.2, 0])), 1, 0.93, 4);
    }
    h += 0.35 * r;
  }
  for (let i = 0; i < 25; i++) {
    const p = add(E, [(R() - 0.5) * 0.7, 0.03 + 0.05 * R(), (R() - 0.5) * 0.4]);
    puffTree(R, list, p, 0.05 + 0.05 * R(), 1.5, [0, 1, 0], 1, 0.93, 3);
  }
  // Lava fountain: glowing, no shadowing.
  for (let i = 0; i < 180; i++) {
    const f = R(), spread = 0.015 + 0.07 * f;
    const p = [V[0] + gauss(R) * spread, V[1] + 0.34 * f ** 0.8, V[2] + gauss(R) * spread];
    list.push({ p, s: 0.010 + 0.02 * R(), tau: -1, emis: mul(lavaGlow(0.95 - 0.55 * f), 0.2 * W.fount) });
  }
  return { list, ...A };
}

// ---------- density grid for shadows

// fixed: { mn, cell, n } to reuse a grid's frame (the animation keeps one for every frame); margin pads a new one.
function makeGrid(list, cells, fixed = null, margin = 0) {
  let mn, mx, cell, n;
  if (fixed) {
    ({ mn, cell, n } = fixed);
    mx = mn.map((v, k) => v + n[k] * cell);
  } else {
    mn = [1e9, 1e9, 1e9]; mx = [-1e9, -1e9, -1e9];
    for (const b of list) {
      if (b.tau <= 0) continue;
      for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], b.p[k] - 2 * b.s - margin); mx[k] = Math.max(mx[k], b.p[k] + 2 * b.s + margin); }
    }
    const ext = sub(mx, mn);
    cell = Math.max(ext[0], ext[1], ext[2]) / cells;
    n = ext.map(e => Math.max(2, Math.ceil(e / cell)));
  }
  const d = new Float32Array(n[0] * n[1] * n[2]);
  const at = (i, j, k) => (k * n[1] + j) * n[0] + i;
  for (const b of list) {
    if (b.tau <= 0) continue;
    const A = b.tau / (Math.sqrt(2 * Math.PI) * b.s);          // peak extinction per km
    const c = sub(b.p, mn).map(v => v / cell);
    if (b.s < 0.7 * cell) {
      // shared among the eight nearest cells, so a moving puff glides instead of hopping
      const m = A * (2 * Math.PI) ** 1.5 * b.s ** 3 / cell ** 3;
      const f = c.map(v => v - 0.5), i0 = f.map(Math.floor), w = f.map((v, k) => v - i0[k]);
      for (let dk = 0; dk < 2; dk++) for (let dj = 0; dj < 2; dj++) for (let di = 0; di < 2; di++) {
        const i = i0[0] + di, j = i0[1] + dj, k = i0[2] + dk;
        if (i < 0 || j < 0 || k < 0 || i >= n[0] || j >= n[1] || k >= n[2]) continue;
        d[at(i, j, k)] += m * (di ? w[0] : 1 - w[0]) * (dj ? w[1] : 1 - w[1]) * (dk ? w[2] : 1 - w[2]);
      }
      continue;
    }
    const r = 2 * b.s / cell;
    for (let k = Math.max(0, Math.floor(c[2] - r)); k <= Math.min(n[2] - 1, Math.ceil(c[2] + r)); k++)
      for (let j = Math.max(0, Math.floor(c[1] - r)); j <= Math.min(n[1] - 1, Math.ceil(c[1] + r)); j++)
        for (let i = Math.max(0, Math.floor(c[0] - r)); i <= Math.min(n[0] - 1, Math.ceil(c[0] + r)); i++) {
          const q = [(i + 0.5 - c[0]) * cell, (j + 0.5 - c[1]) * cell, (k + 0.5 - c[2]) * cell];
          d[at(i, j, k)] += A * Math.exp(-0.5 * dot(q, q) / (b.s * b.s));
        }
  }
  return { mn, mx, cell, n, d, at };
}

// Optical depth from p along dir for up to maxLen, inside the grid only.
function tauAlong(G, p, dir, maxLen) {
  let t0 = 0, t1 = maxLen;
  for (let k = 0; k < 3; k++) {
    if (Math.abs(dir[k]) < 1e-9) { if (p[k] < G.mn[k] || p[k] > G.mx[k]) return 0; continue; }
    let a = (G.mn[k] - p[k]) / dir[k], b = (G.mx[k] - p[k]) / dir[k];
    if (a > b) [a, b] = [b, a];
    t0 = Math.max(t0, a); t1 = Math.min(t1, b);
  }
  if (t1 <= t0) return 0;
  const ds = G.cell * 0.8;
  let acc = 0;
  for (let t = t0 + 0.5 * ds; t < t1; t += ds) {
    const i = Math.floor((p[0] + dir[0] * t - G.mn[0]) / G.cell);
    const j = Math.floor((p[1] + dir[1] * t - G.mn[1]) / G.cell);
    const k = Math.floor((p[2] + dir[2] * t - G.mn[2]) / G.cell);
    if (i < 0 || j < 0 || k < 0 || i >= G.n[0] || j >= G.n[1] || k >= G.n[2]) continue;
    acc += G.d[G.at(i, j, k)] * ds;
  }
  return acc;
}

// ---------- lightning and bomb trails

function boltPath(R, a, b, depth, rough) {
  let pts = [a, b];
  for (let l = 0; l < depth; l++) {
    const nx = [pts[0]];
    for (let i = 0; i < pts.length - 1; i++) {
      const p = pts[i], q = pts[i + 1], pq = sub(q, p), L = len(pq);
      const rv = randUnit(R);
      const perp = sub(rv, mul(pq, dot(rv, pq) / (L * L)));
      nx.push(add(mul(add(p, q), 0.5), mul(perp, gauss(R) * rough * L)), q);
    }
    pts = nx;
  }
  return pts;
}

function addBolt(R, segs, a, b, I, depth, w, branch, rough = 0.25) {
  const pts = boltPath(R, a, b, depth, rough);
  for (let i = 0; i < pts.length - 1; i++) {
    segs.push({ a: pts[i], b: pts[i + 1], w, halo: 0.004, c: mul(BOLT_COL, I * 250) });
    if (depth > 2 && R() < branch) {
      const dir = norm(sub(pts[i + 1], pts[i]));
      const bd = norm(add(dir, mul(randUnit(R), 0.9)));
      const L = len(sub(b, a)) * (0.15 + 0.3 * R());
      addBolt(R, segs, pts[i], add(pts[i], mul(bd, L)), I * 0.45, depth - 2, w * 0.7, branch * 0.5, rough);
    }
  }
  return pts;
}

function buildBolts(R, P, W) {
  const bolts = [];
  const colPoint = (h, f, ang) => {
    const r = P.colR(h) * f;
    return add(P.colC(h), [Math.cos(ang) * r, 0, Math.sin(ang) * r]);
  };
  const toCam = norm([CAM[0] - VC[0], 0, CAM[2] - VC[1]]);
  const strike = [VC[0] + toCam[0] * 0.45, 0, VC[1] + toCam[2] * 0.45];
  strike[1] = hProf(strike[0], strike[2]);
  const I = W.bolts;
  const face = Math.atan2(toCam[2], toCam[0]);   // the side of the column facing the camera
  const specs = [
    { a: colPoint(1.5, 0.9, face + 0.5), b: strike, I: 1.0 * I, depth: 6, branch: 0.08 },
    { a: colPoint(2.6, 1.0, face - 0.6), b: colPoint(0.9, 0.95, face + 0.2), I: 0.8 * I, depth: 6, branch: 0.08 },
    { a: add(P.driftC(1.0), [0, -0.12, 0]), b: add(P.driftC(3.6), [0, -0.2, 0]),   // inside the drift's lower half
      I: 0.6 * I, depth: 7, branch: 0.10, rough: 0.18 },
  ];
  for (let i = 0; i < 4; i++) {
    const h = 0.4 + 2.8 * R(), a = colPoint(h, 0.8 + 0.3 * R(), face + (R() - 0.5) * 2.4);
    const d = norm(add(randUnit(R), [0, -0.6, 0]));
    specs.push({ a, b: add(a, mul(d, 0.35 + 0.35 * R())), I: (0.35 + 0.25 * R()) * I, depth: 5, branch: 0.06 });
  }
  for (let i = 0; i < 6; i++) {                 // short vent discharges in the fountain
    const a = add(P.V, [gauss(R) * 0.05, 0.12 + 0.25 * R(), gauss(R) * 0.05]);
    specs.push({ a, b: add(a, mul(randUnit(R), 0.05 + 0.1 * R())), I: 0.3 * I, depth: 3, branch: 0 });
  }
  for (const s of specs) {
    const segs = [];
    const pts = addBolt(R, segs, s.a, s.b, s.I, s.depth, 0.0016 * Math.sqrt(s.I), s.branch, s.rough);
    bolts.push({ segs, pts, I: s.I });
  }
  return bolts;
}

function buildArcs(R, P, W) {
  const segs = [], g = 9.81e-3;
  for (let i = 0; i < W.arcs; i++) {
    const v = 0.035 + 0.075 * R() ** 1.5, th = 0.5 * Math.sqrt(R()), ph = R() * 2 * Math.PI;
    const vel = [v * Math.sin(th) * Math.cos(ph), v * Math.cos(th), v * Math.sin(th) * Math.sin(ph)];
    const p0 = add(P.V, [gauss(R) * 0.03, 0.05 + 0.04 * R(), gauss(R) * 0.03]);
    const tr = [];
    for (let t = 0; t < 60; t += 0.25) {
      const p = [p0[0] + vel[0] * t, p0[1] + vel[1] * t - 0.5 * g * t * t, p0[2] + vel[2] * t];
      tr.push({ p, t });
      if (t > 1 && p[1] < hProf(p[0], p[2])) break;
    }
    const step = Math.max(1, Math.floor(tr.length / 14)), size = 0.5 + R();
    for (let j = 0; j + 1 < tr.length; j += step) {
      const a = tr[j], b = tr[Math.min(j + step, tr.length - 1)];
      const tm = 0.5 * (a.t + b.t), k = Math.exp(-tm / 9);
      const speed = Math.hypot(vel[0], vel[2], vel[1] - g * tm);
      const bright = (0.4 + 5 * k ** 3) * (0.05 / Math.max(speed, 0.012)) * size * W.arcI;
      segs.push({ a: a.p, b: b.p, w: 0.0010, halo: 0.004, c: mul(lavaHue(0.35 + 0.55 * k), 12 * bright) });
    }
  }
  return segs;
}

// ---------- packing

const volume = G => ({ mn: G.mn, cell: G.cell, n: G.n, size: G.n.map(v => v * G.cell), d: G.d });

function group(segs, start) {
  const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (const s of segs) for (const p of [s.a, s.b]) for (let k = 0; k < 3; k++) { mn[k] = Math.min(mn[k], p[k]); mx[k] = Math.max(mx[k], p[k]); }
  const c = mul(add(mn, mx), 0.5);
  return { c, r: len(sub(mx, mn)) * 0.5 + 0.3, start, count: segs.length };
}

// ---------- the parts that depend on where the camera stands

// Mean direction from cam to the fountain's puffs, and the cosine of the cone around it that holds them all.
function fountCone(fount, cam) {
  let mean = [0, 0, 0];
  for (const b of fount) mean = add(mean, norm(sub(b.p, cam)));
  mean = norm(mean);
  let cosMin = 1;
  for (const b of fount) {
    const d = sub(b.p, cam), dl = len(d);
    const ang = Math.acos(Math.min(1, dot(norm(d), mean))) + Math.min(1.2, 4 * b.s / dl);
    cosMin = Math.min(cosMin, Math.cos(Math.min(ang, Math.PI)));
  }
  return [...mean, cosMin];
}

// Each segment's colour dimmed by the ash between it and cam: the segments are drawn over the ash pass.
function segData(all, GT, cam) {
  const data = new Float32Array(all.length * 12);
  all.forEach((s, i) => {
    const mid = mul(add(s.a, s.b), 0.5), toCam = sub(cam, mid);
    const T = Math.exp(-tauAlong(GT, mid, norm(toCam), len(toCam)));
    data.set([...s.a, s.w, ...s.b, s.halo, ...mul(s.c, T), 0], i * 12);
  });
  return data;
}

// The cone and the segment data for a camera at cam, from a built world: a fly camera recomputes just these.
export function viewParts(world, cam) {
  const { all, fount, GT } = world.parts;
  return { cone: fountCone(fount, cam), segs: { data: segData(all, GT, cam), count: all.length } };
}

// t: a time in seconds builds that frame of the animation (fixed: the grids' frames to keep); null, the still.
// cam: where the view is taken from. Only the per-view parts follow it (see viewParts); the scene's composition stays with CAM.
export function buildWorld(W, res = { ash: 180, steam: 96 }, t = null, fixed = null, cam = CAM) {
  const anim = t !== null;
  const R = rng(W.seed);
  const P = anim ? animPlumes(W, t, plumeAxes(W)) : buildPlumes(R, W);
  const lit = anim ? animBolts(W, P, t) : { bolts: buildBolts(rng(W.seed + 101), P, W), flashes: null };
  const bolts = lit.bolts;                                   // own streams: changing the ash keeps the bolts
  const arcs = anim ? animBombs(W, P, t) : buildArcs(rng(W.seed + 202), P, W);

  // Point lights: fountain, lava flow, sea entry, and three points on each bolt.
  const shaderLights = [
    { p: add(P.V, [0, 0.22, 0]), c: mul([1.0, 0.42, 0.10], 1.3 * W.fount), r2: 0.012, shadow: true },   // above the rim: lights the upper cone
    ...[0.25, 0.55, 0.85].map(u => ({ p: flowPoint(u), c: [0.02, 0.006, 0.001], r2: 0.0625 })),
    { p: [ENTRY[0], 0.03, ENTRY[1]], c: [0.06, 0.021, 0.005], r2: 0.0225 },
  ];
  // Each bolt lights the ash right around its channel; the big ones densely, the crackles a little, vent sparks not at all.
  const boltLights = [];
  for (const b of bolts) {
    if (b.I < 0.32) continue;
    const big = b.I >= 0.6, n = big ? 14 : 3;
    for (let i = 0; i < n; i++) {
      const f = (i + 0.5) / n;
      boltLights.push({ p: b.pts[Math.floor(f * (b.pts.length - 1))], c: mul(BOLT_GLOW, (big ? 0.035 : 0.02) * b.I * (b.k ?? 1)), r2: 0.03 });
    }
  }
  // Flashes hidden inside the cloud (over the long exposure, or those lit in this frame): they light it from within.
  if (lit.flashes) boltLights.push(...lit.flashes);
  else for (let i = 0; i < 7; i++) {
    const h = 0.8 + 4.5 * R();
    const p = add(P.colC(h), mul(randUnit(R), P.colR(h) * 0.6));
    boltLights.push({ p, c: mul(BOLT_GLOW, 0.05 + 0.05 * R()), r2: 0.08 });
  }
  const strongest = [...bolts].sort((a, b) => b.I * (b.k ?? 1) - a.I * (a.k ?? 1)).slice(0, 4);
  for (const b of strongest) shaderLights.push({ p: b.pts[b.pts.length >> 1], c: mul(BOLT_COL, 0.12 * b.I * (b.k ?? 1)), r2: 0.03, shadow: true });

  const GA = makeGrid(P.list.filter(b => b.tau > 0 && Array.isArray(b.alb)), res.ash, fixed?.ash, anim ? 0.4 : 0);
  const GS = makeGrid(P.list.filter(b => b.tau > 0 && !Array.isArray(b.alb)), res.steam, fixed?.steam, anim ? 0.15 : 0);
  const GT = { ...GA, d: GA.d.map(densBase) };   // what the bolts are seen through
  // The lava field and fountain also light the column from below, broadly.
  // It sits on the camera's side of the cone, where the lava field is: it lights the front of the column, not its back.
  const toCam = norm([CAM[0] - VC[0], 0, CAM[2] - VC[1]]);
  const underGlow = { p: add(P.V, add(mul(toCam, 0.7), [0, 0.2, 0])), c: mul([1.0, 0.38, 0.08], 1.1 * W.fount), r2: 0.8 };
  const lavaUp = shaderLights.slice(1, 4).map(l => ({ ...l, c: mul(l.c, 6) }));   // the flow lights the column's lower front
  // The entry lights the steam it raises from below and close by: unboosted, and spread over ~250 m, so the plume
  // keeps its billows instead of turning into one white glow.
  const entryUp = { ...shaderLights[4], c: mul(shaderLights[4].c, W.entryK), r2: 0.06 };
  // The fountain is a column of glowing clots 0.3 km tall, not a point: in the smoke its light softens over that
  // radius (r² 0.09), so the base keeps its billows instead of washing out right next to it.
  const fountLight = { ...shaderLights[0], r2: 0.09 };
  const volLights = [fountLight, ...lavaUp, entryUp, underGlow, ...boltLights].slice(0, 128);
  const lightData = new Float32Array(volLights.length * 8);
  volLights.forEach((l, i) => lightData.set([...l.p, l.r2, ...l.c, 0], i * 8));

  // Only the glowing fountain is still drawn as puffs.
  const fount = P.list.filter(b => b.tau <= 0);
  const blobData = new Float32Array(fount.length * 8);
  fount.forEach((b, i) => blobData.set([b.p[0], b.p[1], b.p[2], b.s, b.emis[0], b.emis[1], b.emis[2], -1], i * 8));

  const groups = [], all = [];
  for (const b of bolts.slice(0, 14)) { groups.push(group(b.segs, all.length)); all.push(...b.segs); }
  if (arcs.length) { groups.push(group(arcs, all.length)); all.push(...arcs); }
  const parts = { all, fount, GT };
  return {
    blobs: { data: blobData, count: fount.length },
    vols: { ash: volume(GA), steam: volume(GS) }, volLights: { data: lightData, count: volLights.length },
    groups: groups.slice(0, 16), lights: shaderLights.slice(0, 16),
    parts, ...viewParts({ parts }, cam),
  };
}

export {
  add, sub, mul, norm, sm, rng, gauss, randUnit, puffTree, hProf, lavaHue, lavaGlow, addBolt,
  VC, ENTRY, CAM, ASH_ALB, BOLT_GLOW,
};
