// The eruption at time t, for the animation. The ash column is a stream of parcels leaving the vent,
// rising and slowing, every other one merging into its neighbour as they climb; the cloud drifts off
// along the wind; steam rises from the sea entry. Lightning, the fountain's clots and the bombs repeat
// every LOOP seconds, so they match across the loop's seam; the smoke is crossfaded there instead.
// Nothing here runs at load time: world.js imports this module and this one imports world.js.
import {
  add, sub, mul, norm, sm, rng, gauss, randUnit, puffTree, hProf, lavaHue, lavaGlow, addBolt,
  VC, ENTRY, CAM, ASH_ALB, BOLT_GLOW,
} from './world.js';
import { driftShape, columnStep, columnCount, columnPuff } from './axes.js';

export const LOOP = 10;            // s
export const RISE = 0.08;          // km/s at the vent, slowing as 1 / (1 + 0.25 h)   (carve.glsl mirrors it)
export const DRIFT_U = 0.03;       // km/s along the wind at the top                   (and this)
export const STEAM_U = 0.05;       // km/s, the steam's rise                            (and this)
export const FLASH = 5.0;          // a flash lights the ash this much more than its long-exposure average
const SHUTTER = 1 / 60;            // s
const G = 9.81e-3;                 // km/s²

const ageToH = a => 4 * (Math.sqrt(1 + 0.5 * RISE * a) - 1);
const hToAge = h => (h + 0.125 * h * h) / RISE;
const riseV = h => RISE / (1 + 0.25 * h);

// ---------- ash, drift and steam

const DT0 = LOOP / 16;                       // a parcel leaves the vent every 0.625 s
const MERGE = [0.27, 1.03, 2.18, 3.88];      // heights by which every other parcel has merged, four times over
const NP = 8, ND = 10, NS = 4;               // primaries per column, drift and steam parcel

function level(k) { let L = 0; while (L < 4 && k % 2 === 0) { k /= 2; L++; } return L; }

// A parcel's share of the column's mass: merging ones fade as their partners grow, the sum stays put.
function mergeWeight(L, h) {
  let w = 1;
  for (let j = 1; j <= 4; j++) {
    const f = sm(0.6 * MERGE[j - 1], 1.2 * MERGE[j - 1], h);
    if (L >= j) w *= 1 + f; else { w *= 1 - f; break; }
  }
  return w;
}

// Integers k whose launch phase + k * period lies within the last `span` seconds before t.
function launches(t, phase, period, span) {
  const out = [];
  for (let k = Math.ceil((t - phase - span) / period); k <= Math.floor((t - phase) / period); k++) out.push(k);
  return out;
}

export function animPlumes(W, t, A) {
  const list = [];
  const { V, wind, side, H, driftC } = A;

  for (const k of launches(t, 0, DT0, hToAge(H * 1.05))) {
    const age = t - k * DT0, h = ageToH(age), kk = k + 16 * 4096;
    const wm = mergeWeight(level(kk), h) * sm(0, 0.08, h) * (1 - sm(H * 0.98, H * 1.05, h));
    if (wm < 1e-3) continue;
    const R = rng(W.seed * 7919 + kk);
    const thin = (riseV(h) * DT0) / columnStep(A, h) * columnCount(A, h) / NP;   // a still station's mass, spread over the parcels
    const tau = 5.0 * W.ash * (0.55 + 0.45 * sm(0, 0.6, h)) * thin * wm;
    const spin = 0.004 * age;
    for (let i = 0; i < NP; i++) {
      const q = columnPuff(A, R, h, spin);
      puffTree(R, list, q.p, q.s, tau, q.out, 2, ASH_ALB, 5);
    }
  }

  const DTD = LOOP / 2;
  for (const k of launches(t, 0, DTD, (W.drift - 0.2) / DRIFT_U)) {
    const u = 0.2 + DRIFT_U * (t - k * DTD);
    const { end, rv, rh } = driftShape(W, u);
    const fade = (1 - 0.08 * u) * (1 - 0.85 * end) * sm(0.2, 0.45, u);
    if (fade < 1e-3) continue;
    const R = rng(W.seed * 104729 + k + 65536);
    const thin = (DRIFT_U * DTD) / (0.33 * rv) * (4 + 2.2 * rh) / ND;
    const c = driftC(u);
    for (let i = 0; i < ND; i++) {
      const a = R() * 2 * Math.PI, q = 0.25 + 0.7 * Math.sqrt(R());
      const off = add(mul(side, Math.cos(a) * rh * q), [0, Math.sin(a) * rv * q, 0]);
      const p = add(add(c, off), mul(wind, (R() - 0.5) * 0.4 * rv));
      puffTree(R, list, p, rv * (0.38 + 0.2 * R()), 4.5 * fade * W.ash * thin, norm(add(off, [0, 0.2, 0])), 2, ASH_ALB, 5);
    }
  }

  const E = [ENTRY[0], 0, ENTRY[1]], hs = 1.7 * W.steam, DTS = LOOP / 8;
  for (const k of launches(t, 0, DTS, hs / STEAM_U)) {
    const h = STEAM_U * (t - k * DTS);
    const r = 0.10 + 0.22 * h;
    const fade = (1 - 0.45 * h / 1.7) * sm(0, 0.05, h) * (1 - sm(0.85 * hs, hs, h));
    if (fade < 1e-3) continue;
    const R = rng(W.seed * 15485863 + k + 65536);
    const thin = (STEAM_U * DTS) / (0.35 * r) * (3 + 3 * r) / NS;
    const c = add(E, add(mul(wind, 0.30 * h + 0.10 * h * h), [0, h + 0.02, 0]));
    for (let i = 0; i < NS; i++) {
      const a = R() * 2 * Math.PI, rad = r * (0.2 + 0.7 * Math.sqrt(R()));
      const off = add(mul(side, Math.cos(a) * rad), mul(wind, Math.sin(a) * rad));
      puffTree(R, list, add(c, off), r * (0.35 + 0.2 * R()), 2.2 * fade * thin, norm(add(off, [0, 0.2, 0])), 1, 0.93, 4);
    }
  }
  const RS = rng(W.seed + 404);
  for (let i = 0; i < 25; i++) {
    const p = add(E, [(RS() - 0.5) * 0.7, 0.03 + 0.05 * RS(), (RS() - 0.5) * 0.4]);
    puffTree(RS, list, p, 0.05 + 0.05 * RS(), 1.5, [0, 1, 0], 1, 0.93, 3);
  }

  // The fountain: clots thrown up and falling back, cooling as they fly.
  const RF = rng(W.seed + 303);
  for (let i = 0; i < 160; i++) {
    const hmax = 0.06 + 0.30 * RF() ** 1.5, v0 = Math.sqrt(2 * G * hmax), D = 2 * v0 / G;
    const lat = [gauss(RF) * 0.008, gauss(RF) * 0.008], base = [gauss(RF) * 0.012, gauss(RF) * 0.012];
    const phase = RF() * LOOP, s = 0.010 + 0.02 * RF();
    for (const k of launches(t, phase, LOOP, D)) {
      const tau = t - phase - k * LOOP, y = v0 * tau - 0.5 * G * tau * tau;
      if (y < 0) continue;
      const p = [V[0] + base[0] + lat[0] * tau, V[1] + 0.02 + y, V[2] + base[1] + lat[1] * tau];
      const heat = 0.95 - 0.55 * Math.min(1, y / 0.34) - 0.015 * tau;
      list.push({ p, s, tau: -1, emis: mul(lavaGlow(Math.max(heat, 0.2)), 0.2 * W.fount) });
    }
  }
  return { list, ...A };
}

// ---------- lightning, on a schedule

// The light a flash's strokes leave in one exposure ending at tau: each stroke decays fast,
// the continuing current lingers.
function exposure(strokes, tau) {
  let s = 0;
  for (let q = 0; q < 6; q++) {
    const x = tau - SHUTTER * (q + 0.5) / 6;
    for (const [t0, a, dk] of strokes) if (x >= t0) s += a * Math.exp(-(x - t0) / dk);
  }
  return s / 6;
}

function strokesFor(R, kind) {
  if (kind === 'vent') return [[0, 1, 0.015]];
  if (kind === 'crackle') return [[0, 1, 0.025], [0.05 + 0.05 * R(), 0.4 + 0.4 * R(), 0.025]];
  if (kind === 'sheet') return [[0, 1, 0.05], [0.07 + 0.06 * R(), 0.6 + 0.4 * R(), 0.06]];
  return [[0, 1, 0.03], [0, 0.15, 0.20], [0.06 + 0.04 * R(), 0.5 + 0.4 * R(), 0.03],
          [0.15 + 0.06 * R(), 0.6 + 0.4 * R(), 0.04], [0.30 + 0.08 * R(), 0.35, 0.05]];
}

// The loop's flashes: four big ones placed by hand, the small ones scattered.
function schedule(W) {
  const R = rng(W.seed + 505), ev = [];
  [['strike', 0.40], ['intra', 2.90], ['spider', 5.30], ['strike', 7.60]].forEach(([kind, t0]) => ev.push({ kind, t0 }));
  for (let i = 0; i < 8; i++) ev.push({ kind: 'crackle', t0: R() * LOOP });
  for (let i = 0; i < 25; i++) ev.push({ kind: 'vent', t0: R() * LOOP });
  for (let i = 0; i < 14; i++) ev.push({ kind: 'sheet', t0: R() * LOOP });
  ev.forEach((e, i) => { e.seed = W.seed * 31 + i * 977; });
  return ev;
}

function boltSpec(R, kind, A, I) {
  const toCam = norm([CAM[0] - VC[0], 0, CAM[2] - VC[1]]), face = Math.atan2(toCam[2], toCam[0]);
  const colPoint = (h, f, ang) => add(A.colC(h), [Math.cos(ang) * A.colR(h) * f, 0, Math.sin(ang) * A.colR(h) * f]);
  if (kind === 'strike') {
    const ang = face + (R() - 0.5) * 1.2, rr = 0.45 + 0.35 * R();          // onto the upper flank
    const b = [VC[0] + Math.cos(ang) * rr, 0, VC[1] + Math.sin(ang) * rr];
    b[1] = hProf(b[0], b[2]);
    return { a: colPoint(1.5 + 0.9 * R(), 0.9, face + 0.5 + (R() - 0.5) * 0.6), b, I: 1.0 * I, depth: 6, branch: 0.08 };
  }
  if (kind === 'intra') {
    return { a: colPoint(2.0 + 1.2 * R(), 1.0, face - 0.6 + (R() - 0.5) * 0.8),
             b: colPoint(0.8 + 0.6 * R(), 0.95, face + 0.2 + (R() - 0.5) * 0.8), I: 0.8 * I, depth: 6, branch: 0.08 };
  }
  if (kind === 'spider') {
    return { a: add(A.driftC(0.6 + R()), [0, -0.12, 0]), b: add(A.driftC(3.0 + 1.2 * R()), [0, -0.2, 0]),
             I: 0.6 * I, depth: 7, branch: 0.10, rough: 0.18 };
  }
  if (kind === 'crackle') {
    const a = colPoint(0.4 + 2.8 * R(), 0.8 + 0.3 * R(), face + (R() - 0.5) * 2.4);
    const d = norm(add(randUnit(R), [0, -0.6, 0]));
    return { a, b: add(a, mul(d, 0.35 + 0.35 * R())), I: (0.35 + 0.25 * R()) * I, depth: 5, branch: 0.06 };
  }
  const a = add(A.V, [gauss(R) * 0.05, 0.12 + 0.25 * R(), gauss(R) * 0.05]);
  return { a, b: add(a, mul(randUnit(R), 0.05 + 0.1 * R())), I: 0.3 * I, depth: 3, branch: 0 };
}

// Bolts lit at t, their colours scaled by the exposure (k), and the flashes hidden in the cloud.
export function animBolts(W, A, t) {
  const tm = ((t % LOOP) + LOOP) % LOOP;
  const bolts = [], flashes = [];
  for (const e of schedule(W)) {
    const tau = tm - e.t0 < 0 ? tm - e.t0 + LOOP : tm - e.t0;
    if (tau > 1.0) continue;
    const R = rng(e.seed);
    const k = exposure(strokesFor(R, e.kind), tau);
    if (k < 0.003) continue;
    if (e.kind === 'sheet') {
      const h = 0.8 + 4.5 * R();
      flashes.push({ p: add(A.colC(h), mul(randUnit(R), A.colR(h) * 0.6)), c: mul(BOLT_GLOW, (0.05 + 0.05 * R()) * k * FLASH), r2: 0.08 });
      continue;
    }
    const s = boltSpec(R, e.kind, A, W.bolts), segs = [];
    const pts = addBolt(R, segs, s.a, s.b, s.I, s.depth, 0.0016 * Math.sqrt(s.I), s.branch, s.rough);
    bolts.push({ segs: segs.map(g => ({ ...g, c: mul(g.c, k) })), pts, I: s.I, k: k * FLASH });
  }
  return { bolts, flashes };
}

// ---------- bombs, as glowing particles

function flight(p0, vel) {
  const pos = tt => [p0[0] + vel[0] * tt, p0[1] + vel[1] * tt - 0.5 * G * tt * tt, p0[2] + vel[2] * tt];
  for (let tt = 1; tt < 60; tt += 0.05) {
    const p = pos(tt);
    if (p[1] < hProf(p[0], p[2])) return { pos, D: tt };
  }
  return { pos, D: 60 };
}

export function animBombs(W, A, t) {
  const R = rng(W.seed + 202), segs = [], GLOW = 4;
  for (let i = 0; i < Math.round(W.arcs * 1.2); i++) {
    const v = 0.035 + 0.075 * R() ** 1.5, th = 0.5 * Math.sqrt(R()), ph = R() * 2 * Math.PI;
    const vel = [v * Math.sin(th) * Math.cos(ph), v * Math.cos(th), v * Math.sin(th) * Math.sin(ph)];
    const p0 = add(A.V, [gauss(R) * 0.03, 0.05 + 0.04 * R(), gauss(R) * 0.03]);
    const phase = R() * LOOP, size = 0.5 + R();
    const { pos, D } = flight(p0, vel);
    for (const k of launches(t, phase, LOOP, D + GLOW)) {
      const tau = t - phase - k * LOOP;
      let a, b, heat, dim = 1;
      if (tau < D) {
        b = pos(tau);
        a = pos(Math.max(tau - 2 * SHUTTER, 0));
        heat = Math.exp(-tau / 9);
      } else {                                         // landed: a cooling ember on the slope
        b = pos(D);
        a = add(b, [0, 0.0005, 0]);
        heat = Math.exp(-D / 9);
        dim = Math.exp(-(tau - D) / 1.5);
      }
      if (sub(a, b).every(x => Math.abs(x) < 0.0004)) a = add(b, [0, 0.0005, 0]);
      const bright = (0.4 + 5 * heat ** 3) * size * W.arcI * dim;
      segs.push({ a, b, w: 0.0010, halo: 0.004, c: mul(lavaHue(0.35 + 0.55 * heat), 36 * bright) });
    }
  }
  return segs;
}
