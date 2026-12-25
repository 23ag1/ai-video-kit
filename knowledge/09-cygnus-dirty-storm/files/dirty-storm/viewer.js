// Fly camera over the eruption. While it moves, one sample per pass at a low resolution; once it rests, full-resolution
// samples accumulate up to MAX, the running sum tone-mapped after each. The density grids and the sky bake do not depend
// on the camera and stay; the light bake (its phase function does) is redone after the camera settles far from where it
// was baked, and the segments' and fountain cone's view parts whenever it settles somewhere new.
import { buildWorld, WORLD, hProf } from './world.js';
import * as R from './render.js';

const qs = new URLSearchParams(location.search);
const num = (k, d) => (qs.has(k) ? Number(qs.get(k)) : d);
for (const k of Object.keys(WORLD)) if (qs.has(k)) WORLD[k] = Number(qs.get(k));

const MAX = num('max', 32);                  // samples to accumulate at rest
const LO = num('lo', 0.3);                   // internal resolution while moving, of the canvas (adapts to hold ~30 fps)
const SETTLE = 350;                          // ms without input before it counts as at rest
const VRES = { ash: num('vres', 180), steam: num('sres', 96) };
const LOOK = { ev: num('ev', 1.4), bloom: num('bloom', 0.11), ext: num('ext', 1.0) };
const HOME = { pos: [0, 0.014, 0], yaw: -0.10, pitch: 0.27, fov: 52 };
const ONE = { vspp: 1, vsppm: 1, sppm: 1, spp: 1 };
const VENT = [1.2, 3.0, 12.0];               // for the rebake tolerance: the light bake's phase error is an angle
const BAKE_TOL = 0.03;                       // rebake when the camera is this fraction of its distance to the vent off
const MOVE_KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE', 'ShiftLeft', 'ShiftRight',
  'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown']);
const REBAKE_AFTER = 1200;                    // ms at rest before the light bake is redone: short pauses never stall
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));

const canvas = document.getElementById('c');
const hud = document.getElementById('hud');
const keys = new Set();
let cam = { ...HOME, pos: [num('cx', 0), num('cy', 0.014), num('cz', 0)], yaw: num('yaw', HOME.yaw), pitch: num('pitch', HOME.pitch), fov: num('fov', HOME.fov) };
let S, full, lo, G, fixed;
let t = num('t', 0), loadedT = -1, playing = false;
let rev = 0, camAt = performance.now();      // rev counts every change to what is seen; camAt is when it last happened
let passRev = 0, abortable = false;          // a full-resolution pass stops when rev moves on
let lowRev = -1, fullRev = -1, fullN = 0, fullT0 = 0, viewPos = null, viewAt = 0;
let loScale = LO, loTune = 0, dragging = false, lastLowAt = 0;
const groundCache = new Map();
let needFit = true, busy = '', note = '', noteUntil = 0, wakeUp = null, groundFor = null, groundVal = 0;
const stats = { fps: 0, passMs: 0, bakeMs: 0, viewMs: 0, loadMs: 0, convMs: 0, samples: 0 };

const wake = () => wakeUp?.();
const sleep = ms => new Promise(res => { wakeUp = res; setTimeout(res, Math.max(0, ms)); });
const bump = () => { rev++; camAt = performance.now(); stats.samples = 0; stats.convMs = 0; wake(); };
const setCam = c => { cam = c; bump(); };
const viewOf = () => ({ pos: cam.pos, yaw: cam.yaw, pitch: cam.pitch, fov: (cam.fov * Math.PI) / 180 });
const seedOf = () => Math.round(t * 30) * 1013;

// ---------- ground and motion

// The land's height under (x, z), read from the terrain shader; the CPU profile is the fallback.
// Probes are cached on a 20 m grid: each one waits for the GPU, so flying must not probe every frame.
function terrain(x, z) {
  const key = `${Math.round(x / 0.02)},${Math.round(z / 0.02)}`;
  if (groundCache.has(key)) return groundCache.get(key);
  const g = R.groundAt(S, x, z), v = Number.isFinite(g) ? g : hProf(x, z);
  if (groundCache.size > 4000) groundCache.clear();
  groundCache.set(key, v);
  return v;
}
function groundUnderCam() {
  if (groundFor !== cam.pos) { groundVal = Math.max(0, terrain(cam.pos[0], cam.pos[2])); groundFor = cam.pos; }
  return groundVal;
}
// The lowest the camera may be: 3 m above the sea, 5 m above land.
const floorAt = (x, z) => Math.max(0.003, terrain(x, z) + 0.005);

function fly(dt) {
  const k = c => (keys.has(c) ? 1 : 0);
  let dx = k('KeyD') - k('KeyA'), dz = k('KeyW') - k('KeyS');
  const dy = k('KeyE') - k('KeyQ');
  const turn = k('ArrowRight') - k('ArrowLeft'), tilt = k('ArrowUp') - k('ArrowDown');
  if (turn || tilt) {
    const r = 0.8 * dt * cam.fov / 52;                       // rad: a slow pan, finer when zoomed in
    cam = { ...cam, yaw: cam.yaw + turn * r, pitch: clamp(cam.pitch + tilt * r, -1.5, 1.5) };
  }
  if (!dx && !dz && !dy) return !!(turn || tilt);
  const hl = Math.hypot(dx, dz) || 1;
  dx /= hl; dz /= hl;
  const [x, y, z] = cam.pos;
  const h = Math.max(0, y - groundUnderCam());
  const v = (0.05 + 0.1 * h) * (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 5 : 1) * dt;   // km
  const s = Math.sin(cam.yaw), c = Math.cos(cam.yaw);
  const nx = x + (s * dz + c * dx) * v, nz = z + (c * dz - s * dx) * v;
  cam = { ...cam, pos: [nx, Math.max(y + dy * v, floorAt(nx, nz)), nz] };
  return true;
}

// ---------- input

function copyView() {
  const [x, y, z] = cam.pos;
  const q = `cx=${x.toFixed(4)}&cy=${y.toFixed(4)}&cz=${z.toFixed(4)}&yaw=${cam.yaw.toFixed(3)}&pitch=${cam.pitch.toFixed(3)}&fov=${cam.fov.toFixed(1)}`;
  console.log(q);
  navigator.clipboard?.writeText(q).catch(e => console.warn('clipboard:', e.message));
  note = 'copied'; noteUntil = performance.now() + 1500;
  wake();
}
const stepTime = d => { t = Math.max(0, t + d / 30); bump(); };
const ONESHOT = {
  KeyT: () => setCam({ ...HOME, pos: [...HOME.pos] }),
  KeyC: copyView,
  KeyP: () => { playing = !playing; bump(); },
  KeyH: () => { hud.hidden = !hud.hidden; },
  BracketLeft: () => stepTime(-1),
  BracketRight: () => stepTime(1),
};
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.code in ONESHOT) { e.preventDefault(); if (!e.repeat) ONESHOT[e.code](); }
  else if (MOVE_KEYS.has(e.code)) { e.preventDefault(); keys.add(e.code); wake(); }
});
addEventListener('keyup', e => keys.delete(e.code));
addEventListener('blur', () => { keys.clear(); dragging = false; });
addEventListener('resize', () => { needFit = true; bump(); });
addEventListener('wheel', e => setCam({ ...cam, fov: clamp(cam.fov * Math.exp(e.deltaY * 0.001), 12, 100) }), { passive: true });
// Look by dragging with the left button (works everywhere); a double-click captures the mouse where the browser allows it.
canvas.addEventListener('mousedown', e => { if (e.button === 0) { dragging = true; e.preventDefault(); } });
addEventListener('mouseup', () => { dragging = false; });
canvas.addEventListener('dblclick', () => { if (document.pointerLockElement !== canvas) canvas.requestPointerLock?.(); });
document.addEventListener('mousemove', e => {
  if (document.pointerLockElement !== canvas && !dragging) return;
  const k = 0.0022 * cam.fov / 52;                         // finer when zoomed in
  setCam({ ...cam, yaw: cam.yaw + e.movementX * k, pitch: clamp(cam.pitch - e.movementY * k, -1.5, 1.5) });
});

// ---------- drawing

// The canvas is the window times the pixel ratio, capped at 1600x900 so a still clears in ~10 s (w and h override);
// two target sets match it.
function fit() {
  let w = innerWidth * devicePixelRatio, h = innerHeight * devicePixelRatio;
  const s = Math.min(1, 1600 / w, 900 / h);
  w = Math.max(16, Math.round(num('w', w * s)));
  h = Math.max(16, Math.round(num('h', h * s)));
  if (full && full.W === w && full.H === h) return;
  if (full) { R.freeTargets(full); R.freeTargets(lo); }
  canvas.width = w; canvas.height = h;
  full = R.makeTargets(w, h);
  lo = R.makeTargets(Math.max(16, Math.round(w * loScale)), Math.max(16, Math.round(h * loScale)));
  lowRev = fullRev = -1;
}

function hudSet(info) {
  const [x, y, z] = cam.pos;
  const state = performance.now() < noteUntil ? note : info;
  hud.textContent = `${x.toFixed(3)} ${y.toFixed(3)} ${z.toFixed(3)} km | h ${((y - groundUnderCam()) * 1000).toFixed(0)} m | `
    + `t ${t.toFixed(2)} s ${playing ? 'play' : 'pause'} | ${state}\n`
    + 'drag or arrows: look | WASD move, QE down/up, shift x5 | wheel fov | dblclick capture mouse | T home, C copy view, P play, [ ] step, H hide';
  window.__status = state;
}

// The world at time t: built on the CPU and baked on the GPU (the grids keep the first world's frames).
async function load() {
  const t0 = performance.now();
  busy = 'world';
  hudSet('building world');
  if (G) R.freeWorld(G);
  G = await R.bakeWorld(S, buildWorld(WORLD, VRES, t, fixed, cam.pos), t, cam.pos);
  loadedT = t; viewPos = cam.pos; busy = '';
  stats.loadMs = performance.now() - t0;
}

// One sample at the low resolution: a quick preview while the camera moves. t0: when this loop turn began, so
// that the fps shown includes a world rebuild while playing.
async function lowPass(t0) {
  if (viewPos !== cam.pos && t0 - viewAt > 250) { R.setView(G, cam.pos); viewPos = cam.pos; viewAt = t0; }
  passRev = rev; abortable = false;
  R.clearTargets(lo);
  await R.addSamples(S, lo, G, viewOf(), ONE, { seed: seedOf(), jitter: false, ext: LOOK.ext, stepK: num('stepk', 2) });
  R.present(S, lo, LOOK, 0);
  lowRev = passRev;
  const end = performance.now();
  stats.passMs = end - t0;
  // A new burst of motion starts the average afresh, so one slow first pass does not drag the resolution down.
  if (end - lastLowAt > 500) { stats.fps = 0; loTune = 0; }
  lastLowAt = end;
  stats.fps = stats.fps ? 0.7 * stats.fps + 0.3 * 1000 / stats.passMs : 1000 / stats.passMs;
  // Every 8 passes, trade preview resolution for a steady ~30 fps.
  if (!playing && ++loTune >= 8) {
    loTune = 0;
    const next = stats.fps < 24 ? loScale * 0.85 : stats.fps > 45 ? loScale * 1.12 : loScale;
    const s = clamp(next, 0.15, 0.5);
    if (Math.abs(s - loScale) > 0.01) {
      loScale = s;
      R.freeTargets(lo);
      lo = R.makeTargets(Math.max(16, Math.round(full.W * s)), Math.max(16, Math.round(full.H * s)));
      lowRev = -1;
    }
  }
  hudSet(`${stats.fps.toFixed(1)} fps ${lo.W}x${lo.H}`);
}

const farFromBake = () => {
  const d = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
  return d(cam.pos, G.bakeCam) > BAKE_TOL * d(cam.pos, VENT);
};

// At rest: bring the view parts and the light bake up to date, then add one full-resolution sample.
async function restPass() {
  if (viewPos !== cam.pos) {
    const t0 = performance.now();
    R.setView(G, cam.pos); viewPos = cam.pos;
    stats.viewMs = performance.now() - t0;
  }
  if (farFromBake() && performance.now() - camAt > REBAKE_AFTER) {
    const t0 = performance.now();
    busy = 'bake';
    await R.bakeLight(S, G, cam.pos);
    busy = '';
    stats.bakeMs = performance.now() - t0;
    fullRev = -1;                                            // what was summed used the old light: start again
    return;                                                  // the camera may have moved meanwhile: look again
  }
  if (fullRev !== rev) { R.clearTargets(full); fullRev = rev; fullN = 0; fullT0 = performance.now(); }
  if (fullN >= MAX) {
    hudSet(`${fullN}/${MAX} spp`);
    await sleep(farFromBake() ? REBAKE_AFTER : 1e9);         // wake in time for a pending rebake
    return;
  }
  passRev = rev; abortable = true;
  const ok = await R.addSamples(S, full, G, viewOf(), ONE, { seed: seedOf(), s0: fullN, jitter: true, ext: LOOK.ext });
  abortable = false;
  if (!ok) return;
  fullN++;
  R.present(S, full, LOOK, 0);
  stats.samples = fullN;
  if (fullN === MAX) stats.convMs = performance.now() - fullT0;
  hudSet(`${fullN}/${MAX} spp`);
}

async function loop() {
  let last = performance.now();
  for (;;) {
    if (needFit) { needFit = false; fit(); }
    const now = performance.now(), dt = Math.min(0.25, (now - last) / 1000);
    last = now;
    if (playing) { t += 1 / 30; bump(); }
    if (fly(dt)) bump();
    if (loadedT !== t) await load();
    if (playing || now - camAt < SETTLE) {
      if (lowRev === rev && !playing) { hudSet('moving'); await sleep(camAt + SETTLE - now + 5); }
      else await lowPass(now);
    } else await restPass();
  }
}

async function main() {
  R.init(canvas, { tile: num('tile', 256), status: m => { if (busy) { hud.textContent = `${busy}: ${m}`; window.__status = `${busy}: ${m}`; } } });
  R.onAbort(() => abortable && rev !== passRev);
  S = await R.setup();
  fit(); needFit = false;
  fixed = (w => ({ ash: w.vols.ash, steam: w.vols.steam }))(buildWorld(WORLD, VRES, 0));
  cam = { ...cam, pos: [cam.pos[0], Math.max(cam.pos[1], floorAt(cam.pos[0], cam.pos[2])), cam.pos[2]] };
  window.__viewer = { stats, get cam() { return cam; }, set: c => setCam({ ...cam, ...c, ...(c.pos && { pos: [c.pos[0], Math.max(c.pos[1], floorAt(c.pos[0], c.pos[2])), c.pos[2]] }) }), get t() { return t; } };
  await loop();
}

main().catch(e => { window.__status = `error: ${e.message}`; document.title = window.__status; console.error(e); });
