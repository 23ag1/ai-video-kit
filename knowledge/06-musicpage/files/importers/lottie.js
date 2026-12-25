// lottie.js - Lottie JSON (Bodymovin export from AE) -> canvas overlay pass, via lottie-web's canvas renderer
// (the same engine @remotion/lottie wraps). In Remotion itself prefer <Lottie animationData={...}/> from @remotion/lottie
// (it syncs to useCurrentFrame()); this adapter is for the registry/canvas path. Deterministic: goToAndStop(frame, true).
import lottie from 'lottie-web/build/player/lottie_canvas.js';

const cache = new Map();
function player(data, W, H) {
  const key = data;
  let e = cache.get(key);
  if (!e || e.W !== W || e.H !== H) {
    const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
    const anim = lottie.loadAnimation({ renderer: 'canvas', loop: false, autoplay: false, animationData: JSON.parse(JSON.stringify(data)),
      rendererSettings: { context: canvas.getContext('2d'), clearCanvas: true, preserveAspectRatio: 'xMidYMid meet' } });
    e = { canvas, anim, W, H }; cache.set(key, e);
  }
  return e;
}
// time (s) -> lottie frame; optional loop. Returns a transparent W x H canvas.
export function drawLottie(data, t, W, H, { loop = false, speed = 1 } = {}) {
  const { canvas, anim } = player(data, W, H);
  const total = anim.totalFrames, fps = data.fr || 30;
  let f = t * speed * fps; f = loop ? f % total : Math.min(f, total - 1);
  anim.goToAndStop(Math.max(0, f), true);
  return canvas;
}
// pass: draws the animation over the incoming frame. params: t0 (start time), loop, speed, opacity
export function registerLottie(register, name, data, meta = {}) {
  register('pass', name, (src, t, p) => {
    const W = src.width, H = src.height;
    const out = document.createElement('canvas'); out.width = W; out.height = H;
    const g = out.getContext('2d'); g.drawImage(src, 0, 0);
    g.globalAlpha = p.opacity; g.drawImage(drawLottie(data, t - p.t0, W, H, p), 0, 0);
    return out;
  }, { t0: 0, loop: true, speed: 1, opacity: 1 }, { tags: ['lottie', 'overlay'], energy: [0, 1], ...meta });
}
