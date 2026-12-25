// How a still plate moves: pure function of shot-relative progress u (0..1, may run a little outside) and absolute time.
import type { Motion } from "../types";
const sines = (t: number, k: number) => Math.sin(t * 1.7 + k) * 0.55 + Math.sin(t * 3.1 + k * 2.3) * 0.3 + Math.sin(t * 6.3 + k * 4.1) * 0.15;
export type Cam = { s: number; x: number; y: number; rot: number; disp: number };
export function camera(m: Motion, u: number, t: number): Cam {
  const k = (m.seedOff ?? 0) * 0.01, lin = (a: number, b: number) => a + (b - a) * u;
  const micro = { x: sines(t, k) * 5, y: sines(t, k + 9) * 5 };                       // nothing ever sits perfectly still
  switch (m.name) {
    case 'pushIn': return { s: lin(m.from ?? 1.04, m.to ?? 1.2), ...micro, rot: 0, disp: 0 };
    case 'parallax': return { s: lin(m.from ?? 1.1, m.to ?? 1.22), x: micro.x, y: micro.y, rot: 0, disp: (m.amt ?? 46) * (u * 2 - 1) };   // depth map shifts near vs far
    case 'handheld': { const a = m.amt ?? 14; return { s: (m.from ?? 1.12) + u * 0.03, x: sines(t * 2.2, k) * a, y: sines(t * 2.2, k + 5) * a, rot: sines(t * 1.6, k + 2) * 0.012, disp: 0 }; }
    case 'speedRamp': { const e = Math.max(0, u); return { s: (m.from ?? 1.05) + ((m.to ?? 1.5) - (m.from ?? 1.05)) * e * e * e, ...micro, rot: 0, disp: 0 }; }   // slow, then slams in
  }
}
