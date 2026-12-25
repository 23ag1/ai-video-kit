// The score of the first movement: what the painter does, when. Everything in frame px, y DOWN.
export const STEP = 1 / 60;
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// a drop: impact at t, with its ring of outward impulse and a spray of satellite droplets
export function drop(list, { t, x, y, sigma, vol, conc, ring = true, spray = 0, seed = 1, rs = 1.6, r0 = 6, vr = 520, dur = .16 }) {
  list.push({ t, x, y, sigma, vol, conc, ring: ring ? { s: rs, r0, vr, dur } : null });
  const r = rng(seed);
  const l0 = r() * 6.2832, lobes = [l0, l0 + 2.1 + r() * .5, l0 + 4.2 + r() * .5];
  for (let i = 0; i < spray; i++) {
    const a = lobes[i % 3] + (r() - .5) * 1.3, d = 52 * Math.exp(r() * 1.6);          // 52..260 px, most near
    const big = r() < .22;
    list.push({ t: t + .012 + .07 * (d / 260), x: x + Math.cos(a) * d, y: y + Math.sin(a) * d, sigma: big ? 4 + 2 * r() : 1.8 + 1.4 * r(),
      vol: big ? 7 : 2 + 2 * r(), conc: conc * 1.5, ring: null, direct: .7 });
  }
}
export function eventsAt(list, n) {
  const t0 = n * STEP, t1 = t0 + STEP, out = { drops: [], rings: [] };
  for (const d of list) {
    if (d.t >= t0 && d.t < t1) out.drops.push(d);
    if (d.ring && t0 >= d.t && t0 < d.t + d.ring.dur) {
      const k = (t0 - d.t) / d.ring.dur;
      out.rings.push({ x: d.x, y: d.y, r: d.ring.r0 + d.ring.vr * (t0 - d.t), s: d.ring.s * (1 - k) });
    }
  }
  return out;
}
