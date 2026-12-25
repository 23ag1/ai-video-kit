// Real-time flight round the black hole. While the camera moves or time runs, one sample per frame at a resolution that
// adapts to hold the frame time; at rest with time paused, full-resolution samples accumulate up to MAX.
import * as G from './gpu.js';
import * as R from './render.js';
import { P, applyParams, sceneUniforms, cameraUniforms, lookAt, inStar, CAMS } from './scene.js';

const qs = new URLSearchParams(location.search);
const num = (k, d) => (qs.has(k) ? Number(qs.get(k)) : d);
applyParams(qs);
const MAX = num('max', 32), TARGET_MS = num("ms", 22), LADDER = [0.12, 0.16, 0.2, 0.25, 0.3, 0.4, 0.5, 0.65, 0.8, 1.0];
const RMIN = 1.5, RMAX = 120;
const HOME = CAMS[qs.get('cam') ?? 'hero'], FOV = num('fov', HOME.fov);
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const canvas = document.getElementById('c'), hud = document.getElementById('hud');
const f0 = lookAt(HOME.pos, HOME.target);
const home = () => ({ pos: [...HOME.pos], yaw: Math.atan2(f0[2], f0[0]), pitch: Math.asin(f0[1]) });
const fwdOf = c => [Math.cos(c.pitch) * Math.cos(c.yaw), Math.sin(c.pitch), Math.cos(c.pitch) * Math.sin(c.yaw)];

let S, full, cam = home(), t = num('t', 0), playing = !qs.has('pause'), speedMul = 1;
let rev = 0, fullRev = -1, fullN = 0, ladder = 3, fast = 0, frame = 0, dragging = false, needFit = true, hudAt = 0;
const low = new Map(), keys = new Set();
const stats = { fps: 0, traceMs: 0, scale: 0, w: 0, h: 0, spp: 0, firstImageMs: 0, compileMs: 0, mode: '', frames: 0 };

// ---------- input
const bump = () => { rev++; };
const MOVE = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE', 'ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'];
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  if (e.code === 'KeyR') { cam = home(); bump(); }
  else if (e.code === 'Space') { playing = !playing; bump(); }
  else if (MOVE.includes(e.code) || e.code.startsWith('Shift')) keys.add(e.code);
  else return;
  e.preventDefault();
});
addEventListener('keyup', e => keys.delete(e.code));
addEventListener('blur', () => { keys.clear(); dragging = false; });
addEventListener('resize', () => { needFit = true; bump(); });
addEventListener('wheel', e => { speedMul = clamp(speedMul * Math.exp(-e.deltaY * 0.001), 0.05, 20); }, { passive: true });
canvas.addEventListener('mousedown', e => { if (e.button === 0) { dragging = true; e.preventDefault(); } });
addEventListener('mouseup', () => { dragging = false; });
canvas.addEventListener('dblclick', () => { if (document.pointerLockElement !== canvas) canvas.requestPointerLock?.(); });
document.addEventListener('mousemove', e => {
  if (document.pointerLockElement !== canvas && !dragging) return;
  cam = { ...cam, yaw: cam.yaw + e.movementX * 0.0035, pitch: clamp(cam.pitch - e.movementY * 0.0035, -1.55, 1.55) };
  bump();
});

// ---------- motion: the camera never goes inside r = 1.5, nor into the star
function fly(dt) {
  const k = c => (keys.has(c) ? 1 : 0);
  const turn = k('ArrowRight') - k('ArrowLeft'), tilt = k('ArrowUp') - k('ArrowDown');
  if (turn || tilt) cam = { ...cam, yaw: cam.yaw + turn * 1.4 * dt, pitch: clamp(cam.pitch + tilt * 1.4 * dt, -1.55, 1.55) };
  const fx = k('KeyW') - k('KeyS'), sx = k('KeyD') - k('KeyA'), uy = k('KeyE') - k('KeyQ');
  if (!fx && !sx && !uy) return !!(turn || tilt);
  const f = fwdOf(cam), r = [-f[2], 0, f[0]], rl = Math.hypot(r[0], r[2]) || 1;
  const dist = Math.hypot(...cam.pos);
  const v = 0.4 * Math.max(dist - 0.8, 0.7) * speedMul * (keys.has('ShiftLeft') || keys.has('ShiftRight') ? 4 : 1) * dt;
  let p = cam.pos.map((x, i) => x + (f[i] * fx + (r[i] / rl) * sx + (i === 1 ? uy : 0)) * v);
  const d = Math.hypot(...p);
  if (d < RMIN) p = p.map(x => (x / (d || 1)) * RMIN);
  if (d > RMAX) p = p.map(x => (x / d) * RMAX);
  if (!inStar(p)) cam = { ...cam, pos: p };
  return true;
}

// ---------- drawing
function fit() {
  let w = innerWidth * devicePixelRatio, h = innerHeight * devicePixelRatio;
  const s = Math.min(1, 1600 / w, 900 / h);
  w = Math.max(64, Math.round(w * s)); h = Math.max(64, Math.round(h * s));
  if (full && full.W === w && full.H === h) return;
  if (full) R.freeTargets(full);
  low.forEach(R.freeTargets); low.clear();
  canvas.width = w; canvas.height = h;
  full = R.makeTargets(w, h);
  fullRev = -1;
}
function lowTarget() {
  const s = LADDER[ladder], w = Math.max(48, Math.round(full.W * s)), h = Math.max(32, Math.round(full.H * s));
  const key = `${w}x${h}`;
  if (!low.has(key)) low.set(key, R.makeTargets(w, h));
  return low.get(key);
}
const uniforms = (T, q) => ({ ...sceneUniforms(t), ...cameraUniforms(cam.pos, fwdOf(cam), FOV), uRes: [T.W, T.H], uJitter: 1, ...q });

// A quick frame at the adaptive resolution (coarser steps, fewer noise octaves): the camera or time is moving.
function lowPass() {
  const T = lowTarget(), t0 = performance.now();
  R.clear(T);
  G.setU(S.trace, uniforms(T, { uSeed: frame, uStepK: 0.095, uOct: 2, uMaxSteps: 190 }));
  R.drawSample(S, T, 0);
  R.sync(T);
  const ms = performance.now() - t0;
  R.present(S, T, P, 1, full.W, full.H, frame);
  stats.traceMs = stats.traceMs ? 0.8 * stats.traceMs + 0.2 * ms : ms;
  stats.scale = LADDER[ladder]; stats.w = T.W; stats.h = T.H; stats.spp = 1; stats.mode = 'движение';
  const next = ladder < LADDER.length - 1 ? ms * (LADDER[ladder + 1] / LADDER[ladder]) ** 2 : 1e9;
  if (ms > TARGET_MS * 1.1 && ladder > 0) { ladder--; fast = 0; }
  else if (next < TARGET_MS * 0.85 && ++fast >= 8) { ladder++; fast = 0; }
  else if (next >= TARGET_MS * 0.85) fast = 0;
}

// At rest and paused: one more full-resolution sample, tone-mapped from the running sum.
function restPass() {
  if (fullRev !== rev) { R.clear(full); fullRev = rev; fullN = 0; }
  if (fullN >= MAX) return false;
  G.setU(S.trace, uniforms(full, { uSeed: fullN, uStepK: P.stepk, uOct: P.oct, uMaxSteps: P.steps }));
  R.drawSample(S, full, 0);
  R.sync(full);
  fullN++;
  R.present(S, full, P, fullN, full.W, full.H, fullN);
  stats.spp = fullN; stats.w = full.W; stats.h = full.H; stats.mode = 'накопление';
  return true;
}

function hudSet(now) {
  if (now - hudAt < 250) return;
  hudAt = now;
  const d = Math.hypot(...cam.pos).toFixed(1);
  hud.textContent = `Лебедь X-1 · ${stats.fps.toFixed(0)} к/с · ${d} rs от чёрной дыры · ${stats.w}×${stats.h} · ${stats.spp}/${MAX} spp${playing ? '' : ' · пауза'}\n`
    + 'Мышь (перетаскивание) и стрелки — взгляд · WASD — полёт · Q/E — вниз/вверх · Shift — быстрее · колесо — скорость · двойной клик — захват мыши · R — сброс · Пробел — пауза времени';
}

const pause = ms => new Promise(res => setTimeout(res, ms));
async function loop() {
  let last = performance.now();
  for (;;) {
    const now = performance.now(), dt = Math.min(0.1, (now - last) / 1000);
    last = now;
    if (needFit) { needFit = false; fit(); }
    if (fly(dt)) bump();
    if (playing) { t += dt; bump(); }
    const moving = playing || performance.now() - lastRev() < 120;
    if (moving) {
      lowPass(); frame++; stats.frames++;
      const inst = 1 / Math.max(0.001, dt);                       // frame interval, not render time: includes the pacing wait
      stats.fps = stats.fps ? 0.9 * stats.fps + 0.1 * inst : inst;
      if (!stats.firstImageMs) stats.firstImageMs = performance.now();
    } else if (!restPass()) await pause(40);
    hudSet(performance.now());
    const spent = performance.now() - now;
    if (moving && spent < 14) await pause(14 - spent); else await G.yieldNow();
  }
}
let seenRev = -1, revAt = 0;
function lastRev() { if (rev !== seenRev) { seenRev = rev; revAt = performance.now(); } return revAt; }

async function main() {
  const t0 = performance.now();
  G.init(canvas);
  S = await R.setup();
  S.all().forEach(G.finish);
  stats.compileMs = performance.now() - t0;
  fit(); needFit = false;
  window.__viewer = { stats, get cam() { return cam; }, get t() { return t; }, get playing() { return playing; },
    press: c => { keys.add(c); }, release: c => { keys.delete(c); }, set: c => { cam = { ...cam, ...c }; bump(); },
    pause: v => { playing = !v; bump(); } };
  await loop();
}
main().catch(e => { hud.textContent = `Ошибка: ${e.message}`; window.__status = `error: ${e.message}`; console.error(e); });
