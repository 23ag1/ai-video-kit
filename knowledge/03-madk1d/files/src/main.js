// madk1d «Крипипасты» draft engine — every frame = pure function of t.
// Layers: SCENE (graded, can shake) -> grade() -> UI (never shakes, not graded).
import { FPS, LEAD, preload, IMG, drawCover, wobble, hash, clamp, lerp, easeOut, grid16, mkCanvas, BEAT, PH } from './util.js';
import { grade, initGrain, breakup, addGrain } from './grade.js';
import { drawLeak, drawLeakUI } from './leak.js';
import { drawLogs, drawBlurList } from './logs.js';
import { screenLight, notifStream, subtitle } from './overlays.js';
import { TIMELINE, ASSETS, SYNC } from './timeline.js';

const Q = new URLSearchParams(location.search);
const W = +(Q.get('w') || 1920), H = +(Q.get('h') || 1080);
const cv = document.getElementById('out'); cv.width = W; cv.height = H;
const ctx = cv.getContext('2d');
const scene = mkCanvas(W, H), sx = scene.getContext('2d');

initGrain();

// strong-808 cut times used as hard cut anchors (so nothing cuts off-beat)
const CUTS = SYNC.kicks_strong.map((k) => k.t);
function lastCut(t) { let c = 0; for (const x of CUTS) { if (x <= t + 1e-4) c = x; else break; } return c; }

// in-shot hits: strong snares + strong 808s → camera step-push + light bump (never on text)
const HITS = [...SYNC.snares_strong.map((k) => k.t), ...SYNC.kicks_strong.map((k) => k.t)].sort((a, b) => a - b);
function hitPulse(t, s) {
  let p = 0;
  for (const h of HITS) {
    if (h > t) break;
    if (h <= s.t0 + 0.05) continue;          // the cut itself already lands the hit
    const a = t - h; if (a < 0.35) p = Math.max(p, Math.exp(-a * 9));
  }
  return p;
}

// scene lookup
function sceneAt(t) {
  for (let i = TIMELINE.length - 1; i >= 0; i--) if (t >= TIMELINE[i].t0) return TIMELINE[i];
  return TIMELINE[0];
}

function drawScene(sx, s, t) {
  const lt = t - s.t0;
  const hs = wobble(t, s.seed || 1, s.shake ?? 10);     // handheld
  const vs = wobble(t, (s.seed || 1) + 3, (s.shake ?? 10) * 0.6);
  sx.clearRect(0, 0, W, H); sx.fillStyle = '#000'; sx.fillRect(0, 0, W, H);

  if (s.kind === 'still') {
    // in-set jumps (same place, next photo) on real hits: [{t, img}]
    let src = s.img;
    for (const j of (s.jumps || [])) if (t >= j.t) src = j.img;
    const im = IMG.get(src); if (!im) return;
    const hp = hitPulse(t, s);
    const k = (s.push ? lerp(1.02, 1.12, easeOut(lt / (s.t1 - s.t0))) : lerp(1.03, 1.07, lt / (s.t1 - s.t0))) * (1 + 0.04 * hp);
    if (im.height > im.width && !s.cover) {
      // vertical phone photo: blurred, darkened fill behind, sharp photo full height
      sx.save(); sx.filter = 'blur(40px) brightness(0.4)';
      drawCover(sx, im, W, H, { k: 1.2 }); sx.restore();
      const h = H * k, w = h * im.width / im.height;
      sx.drawImage(im, (W - w) / 2 + hs * 0.6, (H - h) * (s.fy ?? 0.5) + vs * 0.6, w, h);
    } else {
      drawCover(sx, im, W, H, { k, fx: s.fx ?? 0.5, fy: s.fy ?? 0.5, dx: hs, dy: vs });
    }
    if (s.led) {
      // practical LED blinking on the 1/8 grid (webcam / wallet)
      const on = Math.floor((t - PH) / (BEAT / 2)) % 2 === 0;
      if (on) {
        sx.save(); sx.globalCompositeOperation = 'screen';
        const g = sx.createRadialGradient(W * s.led.x, H * s.led.y, 0, W * s.led.x, H * s.led.y, s.led.r || 60);
        g.addColorStop(0, s.led.c || 'rgba(255,40,40,0.9)'); g.addColorStop(1, 'rgba(0,0,0,0)');
        sx.fillStyle = g; sx.fillRect(0, 0, W, H); sx.restore();
      }
    }
  } else if (s.kind === 'seq') {
    // photo sequence (покадрово): next burst photo on every 1/16 grid step (≈8.7 fps); motion comes from the jumps
    const g = grid16(t) - grid16(s.t0);
    const order = s.order || s.frames.map((_, i) => i);
    const im = IMG.get(s.frames[order[((g % order.length) + order.length) % order.length]]);
    if (im) {
      const j = hash(g * 2.3);
      drawCover(sx, im, W, H, { k: 1.06 + 0.05 * hash(g * 1.1), fx: 0.5 + (j - 0.5) * 0.1, fy: 0.5, dx: hs * 0.4, dy: vs * 0.4 });
    }
  } else if (s.kind === 'leak') {
    drawLeak(sx, W, H, s.sh, t);
  } else if (s.kind === 'logs') {
    drawLogs(sx, W, H, lt + (s.phase || 0), s.logo || {});
  } else if (s.kind === 'facelog') {
    // face in monitor light with logs running behind / over the skin
    const im = IMG.get(s.img);
    if (im) drawCover(sx, im, W, H, { k: lerp(1.04, 1.14, easeOut(lt / (s.t1 - s.t0))) * (1 + 0.04 * hitPulse(t, s)), fx: 0.5, fy: 0.42, dx: hs, dy: vs });
    sx.save(); sx.globalAlpha = 0.5; sx.globalCompositeOperation = 'screen';
    drawLogs(sx, W, H, lt * 1.3, { bg: 0, rate: 13, size: 20, color: '#9effb0' });
    sx.restore();
    screenLight(sx, W, H, t, { alpha: 0.18 });
  } else if (s.kind === 'crt') {
    // crepypasta CRT: dark room glow + rolling static (abstract, no real footage)
    const im = IMG.get(s.img);
    if (im) drawCover(sx, im, W, H, { k: 1.05, dx: hs, dy: vs });
    sx.save(); sx.globalCompositeOperation = 'screen'; sx.globalAlpha = 0.5;
    addGrain(sx, W, H, Math.floor(t * FPS), 0.5);
    const roll = (t * 220) % H;
    sx.fillStyle = 'rgba(180,220,255,0.10)'; sx.fillRect(0, roll - 40, W, 80);
    sx.restore();
  } else if (s.kind === 'wyoming') {
    // the one "лишний кадр": our ORIGINAL hijacked-broadcast still, with analog damage
    const im = IMG.get(s.img);
    if (im) {
      const jolt = CUTS.some((c) => Math.abs(c - t) < 0.03) ? 1 : 0;
      const hp = hitPulse(t, s);
      drawCover(sx, im, W, H, { k: lerp(1.06, 1.16, lt / (s.t1 - s.t0)) * (1 + 0.05 * hp) + jolt * 0.03, dx: hs + jolt * 14 + hp * 10, dy: vs });
    }
    sx.save(); sx.globalCompositeOperation = 'screen'; sx.globalAlpha = 0.35;
    const roll = ((t * 90) % (H + 200)) - 100;
    sx.fillStyle = 'rgba(255,255,255,0.14)'; sx.fillRect(0, roll, W, 120);
    addGrain(sx, W, H, Math.floor(t * FPS * 1.7), 0.4);
    sx.restore();
  } else if (s.kind === 'list') {
    drawBlurList(sx, W, H, lt);
  } else if (s.kind === 'black') {
    // held black / near-black with a single practical glow
  }
}

export async function renderAt(tFrame) {
  const t = tFrame + LEAD;                 // every visual event lands 1 frame before its transient
  const s = sceneAt(t);
  drawScene(sx, s, t);

  // grade the scene layer
  ctx.clearRect(0, 0, W, H);
  let tint = s.tint ?? 'green';
  if (s.tintAt && t >= s.tintAt.t) tint = s.tintAt.tint;
  grade(ctx, scene, W, H, {
    tint, amount: s.amount ?? 0.72, crush: s.crush ?? 1,
    flash: (s.flash ? flashAt(t, s) : 0) + 0.12 * hitPulse(t, s), frame: Math.floor(t * FPS), grain: s.grain ?? 0.3, vig: s.vig ?? 0.55,
    lift: s.lift ?? 0,
  });

  // codec breakup right on the cut (first ~110 ms of a shot), stronger for leaked footage
  const c = lastCut(t), age = t - c;
  if (age < 0.11 && s.kind !== 'black') {
    const k = (1 - age / 0.11) * (s.kind === 'leak' ? 1 : 0.6);
    breakup(ctx, W, H, Math.floor(t * FPS), k);
  }

  // analog tears on the extra frame (appearance + «Вайомингский»)
  for (const x of (s.tears || [])) {
    const a = t - x;
    if (a >= 0 && a < 0.12) breakup(ctx, W, H, Math.floor(t * FPS) + 7, 0.9 * (1 - a / 0.12));
  }

  // «меня уже нет»: the shot disintegrates into codec blocks towards its end
  if (s.dissolveAt && t >= s.dissolveAt) {
    const k = clamp((t - s.dissolveAt) / Math.max(0.2, (s.tintAt ? s.tintAt.t : s.t1) - s.dissolveAt));
    if (Math.floor(t * FPS) % 2 === 0 || k > 0.6) breakup(ctx, W, H, Math.floor(t * FPS), 0.25 + 0.6 * k);
  }

  // UI layer — never shakes, not graded
  if (s.kind === 'leak') drawLeakUI(ctx, W, H, s.sh, t);
  if (s.notif) notifStream(ctx, W, H, t, s.notif, s.notifOpt || {});
  if (s.sub) {
    const sub = Array.isArray(s.sub) ? s.sub.find((u) => t >= u.t0 && t < u.t1) : (t >= s.sub.t0 && t < s.sub.t1 ? s.sub : null);
    if (sub) subtitle(ctx, W, H, sub.text);
  }
}

function flashAt(t, s) {
  // bright on-camera flash pulse when a photo "fires" (seq / mirror)
  let f = 0;
  for (const ft of (s.flashes || [])) { const d = t - ft; if (d >= 0 && d < 0.06) f = Math.max(f, 1 - d / 0.06); }
  return f * 0.8;
}

window.renderAt = renderAt;
window.seek = (t) => renderAt(t);

(async () => {
  try {
    await preload(ASSETS());
    window.READY = true;
  } catch (e) { window.ERR = e.message; }
})();
