// one-colour grade: crushed blacks, mono tint, vignette, grain, flash, block breakup
import { mkCanvas, hash } from './util.js';

export const TINT = {
  green: '#738f45',   // dirty green base
  red: '#c8121c',
  teal: '#1f9a92',
  uv: '#3a36e0',
  amber: '#d0661c',   // lighter flame only
  none: null,
};

let grains = [];
export function initGrain() {
  grains = [0, 1, 2, 3, 4, 5].map((s) => {
    const c = mkCanvas(512, 512), x = c.getContext('2d');
    const d = x.createImageData(512, 512);
    for (let i = 0; i < d.data.length; i += 4) {
      const v = 128 + (hash(i * 0.37 + s * 999) - 0.5) * 255 * 0.9;
      d.data[i] = d.data[i + 1] = d.data[i + 2] = v; d.data[i + 3] = 255;
    }
    x.putImageData(d, 0, 0);
    return c;
  });
}

// src canvas (scene) -> dst ctx, graded
export function grade(dst, src, W, H, o) {
  const { tint = 'green', amount = 0.78, crush = 1.0, lift = 0, flash = 0, frame = 0, grain = 0.32, vig = 0.55 } = o;
  dst.save();
  dst.globalCompositeOperation = 'source-over';
  dst.filter = `contrast(${1.28 + 0.22 * crush}) brightness(${0.84 + 0.5 * flash + lift}) saturate(${0.7})`;
  dst.drawImage(src, 0, 0, W, H);
  dst.filter = 'none';
  const col = TINT[tint];
  if (col) {
    dst.globalCompositeOperation = 'color';
    dst.globalAlpha = amount; dst.fillStyle = col; dst.fillRect(0, 0, W, H);
    // slight colour bleed into the mids, never into the blacks
    dst.globalCompositeOperation = 'soft-light';
    dst.globalAlpha = 0.35 * amount; dst.fillRect(0, 0, W, H);
  }
  // vignette (multiply)
  dst.globalCompositeOperation = 'multiply'; dst.globalAlpha = vig;
  const g = dst.createRadialGradient(W / 2, H / 2, H * 0.25, W / 2, H / 2, W * 0.72);
  g.addColorStop(0, '#ffffff'); g.addColorStop(1, '#000000');
  dst.fillStyle = g; dst.fillRect(0, 0, W, H);
  dst.restore();
  addGrain(dst, W, H, frame, grain);
}

export function addGrain(dst, W, H, frame, a) {
  if (!a) return;
  dst.save();
  dst.globalCompositeOperation = 'overlay'; dst.globalAlpha = a;
  const gc = grains[frame % grains.length];
  const ox = Math.floor(hash(frame * 3.1) * 512), oy = Math.floor(hash(frame * 7.7) * 512);
  dst.translate(-ox, -oy);
  dst.fillStyle = dst.createPattern(gc, 'repeat');
  dst.fillRect(0, 0, W + 512, H + 512);
  dst.restore();
}

// codec breakup on a cut: blocky downsample + shifted block rows (deterministic per frame)
const small = mkCanvas(80, 45);
export function breakup(ctx, W, H, frame, k = 1) {
  const c = ctx.canvas;
  const sx = small.getContext('2d');
  const bw = Math.round(W / (24 + 40 * (1 - k))), bh = Math.round(bw * H / W);
  small.width = bw; small.height = bh;
  sx.imageSmoothingEnabled = true; sx.drawImage(c, 0, 0, bw, bh);
  const snap = mkCanvas(W, H), s2 = snap.getContext('2d');
  s2.drawImage(c, 0, 0);
  ctx.save();
  ctx.imageSmoothingEnabled = false;
  ctx.globalAlpha = 0.85 * k; ctx.drawImage(small, 0, 0, W, H);
  ctx.globalAlpha = 1;
  const rows = 5;
  for (let r = 0; r < rows; r++) {
    const y = Math.floor(hash(frame * 13 + r) * H / 16) * 16, h = 16 * (1 + Math.floor(hash(frame + r * 5) * 6));
    const dx = Math.round((hash(frame * 3 + r) - 0.5) * 220 * k / 16) * 16;
    ctx.drawImage(snap, 0, y, W, h, dx, y, W, h);
  }
  ctx.restore();
}
