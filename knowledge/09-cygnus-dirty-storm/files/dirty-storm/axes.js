// The plume's skeleton, shared by the still (world.js) and the animation (world-anim.js) so both grow the same umbrella:
// the column's axis and width at height h above the vent, the canopy where it stops climbing and spreads sideways,
// and the drift's axis and cross-section downwind of it. Units: km.
// carve.glsl mirrors the canopy's centre (TOP) and the vent and top heights; keep them in step.
import { VC, add, mul, norm, sm } from './world.js';

const UMB = 0.78;        // the column begins to spread at this fraction of its height
const FLARE = 0.8;       // km the canopy is wider than the plain column would be there

// Integral of smoothstep: its slope eases from 0 to 1, so the climb slows smoothly instead of kinking.
const ramp = t => (t <= 0 ? 0 : t >= 1 ? t - 0.5 : t ** 3 - 0.5 * t ** 4);

export function plumeAxes(W) {
  const V = [VC[0], 1.96, VC[1]];
  const wind = norm([-1, 0, 0.45]);   // downwind is left and away: the plume recedes
  const side = norm([wind[2], 0, -wind[0]]);
  const H = W.top - V[1], h0 = UMB * H, L = (1 - UMB) * H;
  // At neutral buoyancy the plume stops rising and fans out: the climb slows to a quarter while the radius grows.
  // The shaft climbs a little faster (k) so that the top stays where W.top puts it.
  const k = 1 / (1 - 0.75 * (L / H) * ramp(1));
  const lift = h => k * (h - 0.75 * L * ramp((h - h0) / L));
  const spread = h => sm(0.85 * h0, H, h);                 // 0 in the shaft, 1 in the canopy
  const shaft = h => 0.22 + 0.27 * h;                      // the column's radius without the umbrella
  const colR = h => shaft(h) + FLARE * spread(h);
  // The canopy also slides downwind of the shaft: it is carried off as it spreads.
  const colC = h => add(add(V, mul(wind, 0.12 * h + 0.035 * h * h + 0.25 * FLARE * spread(h) ** 2)), [0, lift(h), 0]);
  const top = colC(H);
  // The drift leaves the canopy's downwind side, a little under its top.
  const driftC = u => add(top, add(mul(wind, u + 0.3 * colR(H)), [0, 0.40 * Math.sqrt(u) - 0.05 * u - 0.2, 0]));
  return { V, wind, side, H, colC, colR, driftC, shaft, spread };
}

// The drift's cross-section u km downwind: vertical and horizontal radius, and how far into its tail it is (0..1).
export function driftShape(W, u) {
  const end = sm(0.45 * W.drift, W.drift, u);               // the tail tapers away to nothing
  return { end, rv: (0.60 + 0.04 * u) * (1 - 0.7 * end), rh: (1.4 + 0.18 * u) * (1 - 0.45 * end) };
}

// Stations along the column, and how many primary puffs each holds: the canopy is packed finer and holds more.
export const columnStep = (A, h) => 0.32 * A.shaft(h) * (1 - 0.3 * A.spread(h));
export const columnCount = (A, h) => Math.round(6 + 4 * A.colR(h) + 6 * A.spread(h));

// One primary puff of the column at height h: where it sits, how big it is, and which way its children bud
// (outward and up; flat in the canopy). a0 turns the pattern (the animation's slow spin). R() is drawn in a fixed order.
export function columnPuff(A, R, h, a0 = 0) {
  const { side, wind, colC, colR, shaft, spread } = A, sp = spread(h), r = colR(h), r0 = shaft(h);
  const a = a0 + R() * 2 * Math.PI, rad = r * (0.1 + 0.8 * Math.sqrt(R()));
  const off = add(mul(side, Math.cos(a) * rad), mul(wind, Math.sin(a) * rad));
  const p = add(add(colC(h), off), [0, (R() - 0.5) * 0.3 * r0 * (1 - 0.7 * sp), 0]);
  return { p, s: r0 * (0.30 + 0.18 * R()) * (1 - 0.2 * sp), out: norm(add(off, [0, 0.35 * r0 * (1 - 0.8 * sp), 0])) };
}
