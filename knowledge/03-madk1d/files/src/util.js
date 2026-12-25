// shared helpers: deterministic noise, easing, image loading, cover drawing
export const FPS = 60;
export const LEAD = 1 / 60;                 // visual events 1 frame before the transient
export const BEAT = 60 / 130.02;
export const PH = 0.053;                    // beat phase
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const easeOut = (k) => 1 - Math.pow(1 - clamp(k), 3);

export function hash(n) {                    // 0..1, deterministic
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
}

// smooth handheld noise: sum of incommensurate sines, seeded
export function wobble(t, seed, amp = 1) {
  const a = hash(seed) * 6.28, b = hash(seed + 1) * 6.28, c = hash(seed + 2) * 6.28;
  return amp * (0.55 * Math.sin(t * 1.13 + a) + 0.3 * Math.sin(t * 2.71 + b) + 0.15 * Math.sin(t * 5.3 + c));
}

// 1/16-note grid index (photo sequences jump on the beat grid)
export const grid16 = (t) => Math.floor((t - PH) / (BEAT / 4));

const cache = new Map();
export function loadImage(src) {
  if (cache.has(src)) return cache.get(src);
  const p = new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => res(im);
    im.onerror = () => rej(new Error('load ' + src));
    im.src = src;
  });
  cache.set(src, p);
  return p;
}
export const IMG = new Map();                // src -> HTMLImageElement after preload
export const MISSING = [];
export async function preload(list) {
  await Promise.all([...new Set(list)].map(async (s) => {
    try { IMG.set(s, await loadImage(s)); }
    catch (e) { MISSING.push(s); }            // tolerate not-yet-generated assets during smoke tests
  }));
}

// draw image covering W×H with scale k (≥1 overscan), focus fx/fy (0..1), offset dx/dy, rotation rot
export function drawCover(ctx, im, W, H, o = {}) {
  const { k = 1, fx = 0.5, fy = 0.5, dx = 0, dy = 0, rot = 0, smooth = true } = o;
  const s = Math.max(W / im.width, H / im.height) * k;
  const w = im.width * s, h = im.height * s;
  // keep the frame full: clamp the focus so no edge enters the frame
  let x = W / 2 - fx * w, y = H / 2 - fy * h;
  const m = Math.abs(dx) + Math.abs(dy) + Math.abs(rot) * W * 0.6;   // margin eaten by shake/rotation
  x = w - W > 2 * m ? Math.min(-m, Math.max(W - w + m, x)) : (W - w) / 2;
  y = h - H > 2 * m ? Math.min(-m, Math.max(H - h + m, y)) : (H - h) / 2;
  ctx.save();
  ctx.imageSmoothingEnabled = smooth;
  ctx.translate(W / 2 + dx, H / 2 + dy); ctx.rotate(rot); ctx.translate(-W / 2, -H / 2);
  ctx.drawImage(im, x, y, w, h);
  ctx.restore();
}

export function mkCanvas(w, h) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; return c;
}
