// A brush made of hairs, for the simulated sheet (kit/inkpaper.js). It does not draw a picture of a stroke: it lays
// WATER and CARBON where each hair touches, and the paper decides what that becomes.
//   - each hair has its own load; the load runs out along the stroke (faster for some hairs than others), so a
//     stroke goes from wet and solid to dry and broken by itself; a hair low on water only touches the high fibres
//     (the deposit carries its dryness and the paper's height decides) — the flying white (飞白)
//   - the footprint's width is the pressure; the hairs sit across it and wander a little, more as they dry
//   - the carbon is not uniform across the brush: a side brush (tipSide ±1) is loaded pale and its tip dipped in
//     dark ink, an upright brush (tipSide 0) is darkest at its centre
//   bristleStroke(dep, [[x, y, pressure], ...], { size, water, ink, tip, tipSide, dry, dryAt, splay, seed, n })
import { rng } from './brush.js';
import { noise } from './ink.js';

// bbox: the pixels this deposit touched (GL rows, bottom-up) — the sheet only simulates where ink has been
export function makeDeposit(W, H, S) { return { W, H, S, data: new Float32Array(W * H * 4), bbox: null }; }
export function clearDeposit(dep) {
  if (!dep.bbox) return;
  const [x0, y0, x1, y1] = dep.bbox;
  for (let y = y0; y <= y1; y++) dep.data.fill(0, (y * dep.W + x0) * 4, (y * dep.W + x1 + 1) * 4);
  dep.bbox = null;
}
function grow(dep, px, py, r) {
  const b = [Math.max(0, Math.floor(px - r)), Math.max(0, Math.floor(dep.H - py - r)), Math.min(dep.W - 1, Math.ceil(px + r)), Math.min(dep.H - 1, Math.ceil(dep.H - py + r))];
  dep.bbox = dep.bbox ? [Math.min(dep.bbox[0], b[0]), Math.min(dep.bbox[1], b[1]), Math.max(dep.bbox[2], b[2]), Math.max(dep.bbox[3], b[3])] : b;
}

// Catmull-Rom through the points (pressure linear between them), resampled every `step` design units
function resample(pts, step) {
  const P = [pts[0], ...pts, pts[pts.length - 1]], dense = [];
  for (let i = 1; i < P.length - 2; i++) {
    const [p0, p1, p2, p3] = [P[i - 1], P[i], P[i + 1], P[i + 2]];
    for (let k = 0; k < 24; k++) {
      const t = k / 24, t2 = t * t, t3 = t2 * t;
      const v = j => .5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2 + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t3);
      dense.push([v(0), v(1), Math.max(0, v(2))]);
    }
  }
  dense.push(pts[pts.length - 1]);
  const out = [];
  let s = 0, next = 0;
  for (let i = 1; i < dense.length; i++) {
    const [ax, ay, ap] = dense[i - 1], [bx, by, bp] = dense[i];
    const l = Math.hypot(bx - ax, by - ay);
    if (l < 1e-9) continue;
    while (next <= s + l) {
      const u = (next - s) / l;
      out.push({ x: ax + (bx - ax) * u, y: ay + (by - ay) * u, p: ap + (bp - ap) * u, tx: (bx - ax) / l, ty: (by - ay) / l, s: next });
      next += step;
    }
    s += l;
  }
  return { path: out, len: s };
}

const wbuf = new Float32Array(81);
function splat({ W, H, data }, px, py, sig, w, c, d) {
  const gx = px - .5, gy = H - py - .5, R = Math.min(4, Math.ceil(2.5 * sig));
  const x0 = Math.round(gx), y0 = Math.round(gy), k = -.5 / (sig * sig);
  let sum = 0, j = 0;
  for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++, j++) {
    const dx = x0 + x - gx, dy = y0 + y - gy, g = Math.exp((dx * dx + dy * dy) * k);
    wbuf[j] = g; sum += g;
  }
  if (sum <= 0) return;
  j = 0;
  for (let y = -R; y <= R; y++) for (let x = -R; x <= R; x++, j++) {
    const X = x0 + x, Y = y0 + y;
    if (X < 0 || Y < 0 || X >= W || Y >= H) continue;
    const a = w * wbuf[j] / sum, i = (Y * W + X) * 4;
    data[i] += a; data[i + 1] += a * c; data[i + 2] += a * d;
  }
}

// samples of a stroke along one path: the footprint is across the path, its half-width the pressure
function strokeSamples(pts, size, ds) {
  const { path, len } = resample(pts, ds);
  return { len, samples: path.map(q => ({ x: q.x, y: q.y, nx: -q.ty, ny: q.tx, rad: size * (.1 + .9 * Math.max(0, q.p)), s: q.s })) };
}

// samples of a SWING: the heel and the tip of a brush laid on its side each follow their own path (a pivot round
// a leaf's navel: the heel barely moves, the tip runs the rim). Stepped so the faster end moves ≤ ds per sample.
function sweepSamples(heel, tip, ds) {
  const dense = [];
  const P = (pts, t) => { const n = pts.length - 1, f = Math.min(n - 1e-9, Math.max(0, t * n)), i = Math.floor(f), u = f - i;
    const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(n, i + 2)];
    const v = j => .5 * (2 * p1[j] + (p2[j] - p0[j]) * u + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * u * u + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * u * u * u);
    return [v(0), v(1)]; };
  const N = 400 * heel.length;
  for (let k = 0; k <= N; k++) dense.push([P(heel, k / N), P(tip, k / N)]);
  const samples = [];
  let s = 0, acc = ds, prev = null;
  for (const [h, t] of dense) {
    if (prev) { const m = Math.max(Math.hypot(h[0] - prev[0][0], h[1] - prev[0][1]), Math.hypot(t[0] - prev[1][0], t[1] - prev[1][1])); acc += m; s += Math.hypot((h[0] + t[0]) / 2 - (prev[0][0] + prev[1][0]) / 2, (h[1] + t[1]) / 2 - (prev[0][1] + prev[1][1]) / 2); }
    prev = [h, t];
    if (acc < ds) continue;
    acc = 0;
    const dx = t[0] - h[0], dy = t[1] - h[1], l = Math.hypot(dx, dy) || 1;
    samples.push({ x: (h[0] + t[0]) / 2, y: (h[1] + t[1]) / 2, nx: dx / l, ny: dy / l, rad: l / 2, s });
  }
  return { samples, len: s };
}

// a stroke along a path: pts [[x, y, pressure], ...]
export function bristleStroke(dep, pts, o) {
  const { samples, len } = strokeSamples(pts, o.size, .5 / dep.S);
  layHairs(dep, samples, len, o);
}
// a swing: heel [[x, y], ...] and tip [[x, y], ...], the same count; tipSide +1 puts the dark tip at the tip end
export function bristleSweep(dep, heel, tip, o) {
  const { samples, len } = sweepSamples(heel, tip, .5 / dep.S);
  layHairs(dep, samples, len, { tipSide: 1, ...o });
}

function layHairs(dep, samples, len, o) {
  const { S } = dep;
  const { size, water = 1, ink = .5, tip = ink, tipSide = 0, dry = 0, dryAt = .35, splay = .6, seed = 1, round = .8, rag = 2 } = o;
  // o.mask(x, y) → 0..1 (design units): where the painter keeps the brush inside a shape — a hair outside it is in
  // the air, lays nothing and keeps its load
  const mask = o.mask;
  const n = o.n ?? Math.max(10, Math.round(size * S * 1.2));
  const ds = .5 / S;
  if (!samples.length) return;
  for (const q of samples) grow(dep, q.x * S, q.y * S, (q.rad + 2 * splay * size / 3 + 4) * S);
  const r = rng(seed);
  const r0 = samples[0].rad, r1 = samples[samples.length - 1].rad;
  // hairs gather in bundles: a bundle wanders and runs dry as one, so a drying stroke breaks into a few irregular
  // ribbons, not into even hairlines
  const nb = Math.max(3, Math.round(n / 14));
  const bundles = Array.from({ length: nb }, () => ({ sd: r() * 997, k: .75 + .5 * r() }));
  const hairs = Array.from({ length: n }, (_, i) => {
    const off = -1 + 2 * (i + .5) / n + (r() - .5) * 1.4 / n;
    const side = tipSide ? (off * tipSide + 1) / 2 : 1 - Math.abs(off);
    const b = bundles[Math.min(nb - 1, Math.floor((off + 1) / 2 * nb + (r() - .5) * .8))] || bundles[0];
    // a round brush lands and lifts with its middle first: the edge hairs touch later and leave sooner
    const curve = 1 - Math.sqrt(Math.max(0, 1 - off * off));
    return { off, b, c: ink + (tip - ink) * Math.pow(Math.max(0, side), 1.5), L: 1, sd: r() * 997, w: .9 + .2 * r(),
      k: dry * 1.9 / Math.max(len, 1) * b.k * (.85 + .3 * r()),
      s0: round * r0 * curve + rag * r(), s1: len - round * r1 * curve - rag * r() };
  });
  let prevS = samples[0].s;
  for (const q of samples) {
    const step = Math.max(1e-6, q.s - prevS) || ds; prevS = q.s;
    const rad = q.rad, sp = Math.max(.35, 2 * rad * S / n), sig = Math.max(.55, .7 * sp);
    for (const h of hairs) {
      if (q.s < h.s0 || q.s > h.s1) continue;
      const dryness = 1 - h.L;
      const wob = splay * 2 * rad / nb * (.5 * (2 * noise(q.s * .04, h.b.sd) - 1) * (1 + 3 * dryness) + .15 * (2 * noise(q.s * .15, h.sd) - 1));
      const lat = h.off * rad + wob, x = q.x + q.nx * lat, y = q.y + q.ny * lat;
      // each hair lays ink by its OWN travel (a hair near a pivot moves little and must not flood)
      const move = h.x === undefined ? ds : Math.hypot(x - h.x, y - h.y);
      h.x = x; h.y = y;
      if (move < 1e-6) continue;
      const m = mask ? mask(x, y) : 1;
      if (m <= 0) continue;
      const amt = water * h.L * h.w * sp * move * S * m;
      const d = h.L < dryAt ? 1 - h.L / dryAt : 0;
      splat(dep, x * S, y * S, sig, amt, h.c, d);
      h.L *= Math.exp(-h.k * step);
    }
  }
}
