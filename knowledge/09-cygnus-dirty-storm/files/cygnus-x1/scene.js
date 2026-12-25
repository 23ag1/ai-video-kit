// The world on the CPU: parameters, the star's geometry, the gas stream polyline, cameras. Units: rs = 1.
export const P = {
  rout: 18, temp: 4200, gpow: 4.0, diskGain: 2.2, jets: 0.18, starGain: 2.5, starGlow: 0.05, streamGain: 0.5, spotGain: 10, skyGain: 1.0,
  starD: 72, starR: 4.2, starAz: 165, starY: 3, starLong: 2.4, spin: 2.0,
  stepk: 0.05, steps: 600, oct: 5,
  ev: 1.0, bloom: 0.20, grain: 0.010, tail: 0.68,
};
export const LOOP = 10;
const RIN = 3;
const rad = d => (d * Math.PI) / 180;
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const norm = a => { const l = Math.hypot(...a) || 1; return a.map(x => x / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

export const applyParams = qs => { for (const k of Object.keys(P)) if (qs.has(k)) P[k] = Number(qs.get(k)); };

function star() {
  const c = [P.starD * Math.cos(rad(P.starAz)), P.starY, P.starD * Math.sin(rad(P.starAz))];
  const e = norm(c.map(x => -x));                                  // towards the hole
  return { c, e, R: P.starR, Af: P.starR * P.starLong, Ab: P.starR };
}

// Gas stream: leaves the L1 tip, arcs prograde (phi decreasing) and joins the disk edge tangentially (dr/ds = 0, y -> 0).
function stream(st) {
  const tip = st.c.map((x, i) => x + st.e[i] * st.Af * 0.92);
  const r0 = Math.hypot(tip[0], tip[2]), phi0 = Math.atan2(tip[2], tip[0]);
  const rl = P.rout - 1.2;                                   // lands just inside the disk edge
  const pts = new Float32Array(48 * 4), at = [];
  for (let i = 0; i < 48; i++) {
    const s = i / 47, r = rl + (r0 - rl) * (1 - s) ** 2, phi = phi0 - P.spin * s;
    const y = tip[1] * (1 - s) ** 1.4;
    const w = 0.5 + 0.9 * Math.exp(-5 * s) + 0.15 * s;
    pts.set([r * Math.cos(phi), y, r * Math.sin(phi), w], i * 4);
    at.push([r * Math.cos(phi), y, r * Math.sin(phi)]);
  }
  const mid = [0, 1, 2].map(k => (Math.min(...at.map(p => p[k])) + Math.max(...at.map(p => p[k]))) / 2);
  const rad2 = Math.max(...at.map(p => Math.hypot(...sub(p, mid)))) + 6;
  const groups = new Float32Array(8 * 4);                    // 8 runs of 6 segments, each with its own sphere
  for (let g = 0; g < 8; g++) {
    const run = at.slice(g * 6, Math.min(g * 6 + 7, 48)), wmax = Math.max(...Array.from({ length: run.length }, (_, k) => pts[(g * 6 + k) * 4 + 3]));
    const c = [0, 1, 2].map(k => (Math.min(...run.map(p => p[k])) + Math.max(...run.map(p => p[k]))) / 2);
    groups.set([...c, Math.max(...run.map(p => Math.hypot(...sub(p, c)))) + 3.3 * wmax], g * 4);
  }
  return { pts, groups, bound: [...mid, rad2], spot: at[47] };
}

// Everything the shader needs at time t (seconds).
export function sceneUniforms(t) {
  const st = star(), sm = stream(st);
  return {
    uTime: t, uRin: RIN, uRout: P.rout, uTemp: P.temp, uGPow: P.gpow, uDiskGain: P.diskGain, uJets: P.jets,
    uStreamGain: P.streamGain, uStarGain: P.starGain, uStarGlow: P.starGlow, uSpotGain: P.spotGain, uSkyGain: P.skyGain, uStepK: P.stepk, uMaxSteps: P.steps, uOct: P.oct,
    uStarC: st.c, uStarE: st.e, uStarR: st.R, uStarAf: st.Af, uStarAb: st.Ab,
    uStream: sm.pts, uStreamG: sm.groups, uStreamB: sm.bound, uSpot: sm.spot,
  };
}

// Is p inside the star (the viewer keeps the camera out of it)?
export function inStar(p) {
  const st = star(), q = sub(p, st.c), a = dot(q, st.e), A = a > 0 ? st.Af : st.Ab;
  const perp = Math.hypot(...sub(q, st.e.map(x => x * a)));
  return (a / A) ** 2 + (perp / st.R) ** 2 < 1.15;
}

export const CAMS = {
  hero: { pos: [34, 24, 44], target: [-10, 0, 6], fov: 38 },
  edge: { pos: [36, 3, 22], target: [-16, 0, 10], fov: 52 },
  close: { pos: [14, 7, 5], target: [0, 0, 0], fov: 44 },
};

// Pinhole camera from position + forward direction, vertical fov in degrees.
export function cameraUniforms(pos, f, fov) {
  const r = norm(cross(f, [0, 1, 0])), u = cross(r, f);
  return { uCamPos: pos, uCamF: f, uCamR: r, uCamU: u, uTanHalf: Math.tan(rad(fov) / 2) };
}
export const lookAt = (pos, target) => norm(sub(target, pos));
