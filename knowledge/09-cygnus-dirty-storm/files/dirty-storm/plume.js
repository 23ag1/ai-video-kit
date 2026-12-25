// Builds the exhaust plume as a list of gaussian blobs (km, camera at x = z = 0).
// Below the Earth's shadow the trail is dark; above it the sun lights it red, gold, then
// white. High up the thin air lets each puff of exhaust balloon into a shell: the shells
// of the last minutes form the glowing bell, older ones fade into a veil.

const RE = 6371;
const SUN_AZ = 1.08;
const SUN_EL = -0.14;
const SUNH = [Math.sin(SUN_AZ), Math.cos(SUN_AZ)];

export const PLUME = {
  padAz: -0.30,      // launch site direction, rad from +z towards +x
  padDist: 390,      // km
  drAz: 0.55,        // downrange heading
  amax: 165,         // altitude at the current moment, km
  dmax: 190,         // downrange distance at the current moment, km
  bell: 70,          // shell radius scale, km
  filaments: 64,
  core: 0.15,        // share of the exhaust that stays in a bright spine
  shell: 4.0,        // brightness boost of the expanded shells
};

function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const clamp01 = x => Math.min(Math.max(x, 0), 1);
const sm = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const len = v => Math.hypot(v[0], v[1], v[2]);
const norm = v => { const l = len(v) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

function makeNoise(seed) {
  const r = rng(seed);
  const table = Array.from({ length: 512 }, () => r());
  return x => {
    const i = Math.floor(x), f = x - i;
    const u = f * f * (3 - 2 * f);
    return table[i & 511] * (1 - u) + table[(i + 1) & 511] * u;
  };
}

function shadowAlt(x, z) {
  const dep = Math.max(-SUN_EL - ((x * SUNH[0] + z * SUNH[1]) / 111) * (Math.PI / 180), 0);
  return RE * (1 / Math.cos(dep) - 1) + 14;   // + screening by the dense lower air
}

export function buildPlume(cfg = PLUME) {
  const noise = makeNoise(11);
  const r = rng(5);
  const pad = [cfg.padDist * Math.sin(cfg.padAz), cfg.padDist * Math.cos(cfg.padAz)];
  const dr = [Math.sin(cfg.drAz), Math.cos(cfg.drAz)];
  const K = 0.9;   // keeps the flight path climbing at the current moment
  const norm17 = 1 - Math.pow(1 - K, 1.7);

  const traj = s => {
    const a = (cfg.amax * (1 - Math.pow(1 - K * s, 1.7))) / norm17;
    const d = cfg.dmax * s * s;
    return [pad[0] + dr[0] * d, a, pad[1] + dr[1] * d];
  };
  // Upper-air winds shear old exhaust sideways; the shear flips with height.
  const wind = a => {
    const w = 1.5 + 24 * sm(12, 95, a);
    return [3 + w * (Math.sin(a * 0.083 + 1.3) + 0.6 * Math.sin(a * 0.21 + 4.1)),
            w * 0.6 * (Math.cos(a * 0.061 + 0.4) + 0.5 * Math.sin(a * 0.27 + 2.2))];
  };
  const point = s => {
    const p = traj(s);
    const age = 1 - s;
    const w = wind(p[1]);
    return [p[0] + w[0] * age, p[1], p[2] + w[1] * age];
  };

  const data = [];
  const push = (p, sig, mass, kind) => {
    const t = shadowAlt(p[0], p[2]);
    const lit = sm(t - 2, t + 4, p[1]);
    data.push(p[0], p[1] - (p[0] * p[0] + p[2] * p[2]) / (2 * RE), p[2], sig, mass, lit, p[1] - t, kind);
  };

  const fil = Array.from({ length: cfg.filaments }, () => ({
    phase: r(), str: 0.2 + 1.7 * Math.pow(r(), 2.2), seed: r() * 100,
  }));

  let s = 0.004;
  while (s < 1) {
    const p = point(s);
    const a = p[1];
    const age = 1 - s;
    const sig = 0.16 + 0.003 * a + 1.0 * age * sm(15, 75, a);
    const rad = cfg.bell * Math.pow(age, 0.55) * Math.pow(sm(60, 130, a), 2);
    const q = point(Math.min(s + 1e-4, 1));
    const speed = Math.max(len(sub(q, p)) / 1e-4, 1);
    const sigEff = rad < 1.2 * sig ? Math.hypot(sig, rad) : sig + 0.07 * rad;
    const ds = Math.min(Math.max((0.5 * sigEff) / speed, 1e-5), 0.01);
    const fade = 1 + (Math.exp(-age / 0.45) - 1) * sm(0, 20, rad);
    const mass = speed * ds * fade * (0.55 + 0.9 * noise(s * 70));
    if (rad < 1.2 * sig) {
      push(p, sigEff * (0.8 + 0.4 * noise(s * 90 + 3)), mass, 0);
    } else {
      push(p, sig * (0.8 + 0.4 * noise(s * 90 + 3)), mass * cfg.core * (0.4 + 1.2 * noise(s * 30 + 9)), 0);
      const tng = norm(sub(q, p));
      const e1 = norm(cross(tng, [0, 1, 0]));
      const e2 = cross(e1, tng);
      for (const f of fil) {
        const ph = 2 * Math.PI * f.phase;
        const str = f.str * (0.3 + 1.4 * noise(s * 16 + f.seed));
        const c = Math.cos(ph) * rad, sn = Math.sin(ph) * rad;
        const pa = [p[0] + c * e1[0] + sn * e2[0], p[1] + c * e1[1] + sn * e2[1], p[2] + c * e1[2] + sn * e2[2]];
        push(pa, sigEff, (mass * (1 - cfg.core) * cfg.shell * str * (0.4 + 1.6 * Math.exp(-age / 0.12))) / cfg.filaments, 1);
      }
    }
    s += ds;
  }

  // The engine itself and its short incandescent jet.
  const top = point(1);
  const back = norm(sub(point(0.999), top));
  for (let i = 0; i < 6; i++) {
    const d = i * 0.35;
    push([top[0] + back[0] * d, top[1] + back[1] * d, top[2] + back[2] * d], 0.16 + 0.08 * i, 0.9 / (1 + i * i), 2);
  }

  const count = data.length / 8;
  return { data, count, cone: coneOf(data, count) };
}

// Smallest cone from the camera that holds every blob, for cheap culling.
function coneOf(data, count) {
  let m = [0, 0, 0];
  for (let i = 0; i < count; i++) {
    const d = norm([data[8 * i], data[8 * i + 1] - 3.25, data[8 * i + 2]]);
    m = [m[0] + d[0], m[1] + d[1], m[2] + d[2]];
  }
  m = norm(m);
  let worst = 1;
  for (let i = 0; i < count; i++) {
    const v = [data[8 * i], data[8 * i + 1] - 3.25, data[8 * i + 2]];
    const l = len(v);
    const c = (v[0] * m[0] + v[1] * m[1] + v[2] * m[2]) / l;
    const ang = Math.acos(Math.min(c, 1)) + (4.5 * data[8 * i + 3]) / l;
    worst = Math.min(worst, Math.cos(ang));
  }
  return [m[0], m[1], m[2], worst];
}
