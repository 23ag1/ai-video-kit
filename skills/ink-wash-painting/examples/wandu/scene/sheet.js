// Layered motifs moved onto the simulated sheet (kit/inkpaper.js). The motif paints its ink into a canvas of its own
// (its washes and depth still go to the layers); that canvas becomes a deposit of water and carbon — darkness turned
// back into carbon through the sheet's tone law (T = 1 − e^(−2.4·carbon)) — laid into the wet paper at step t, where
// its strokes feather, pool and settle as ink does. Things standing in front are cut out of it with a mask.
//   captureInk(c, draw) → canvas;  inkEvent(canvas, t, { water, dry, mask }) → { t, paint(dep) }
//   occluder() → { canvas, add(path) }
import { DW, DH } from './layers.js';

export function captureInk(c, draw) {
  const keep = c.l, cv = document.createElement('canvas');
  cv.width = keep.canvas.width; cv.height = keep.canvas.height;
  const g = cv.getContext('2d');
  g.setTransform(c.S, 0, 0, c.S, 0, 0);
  c.l = g;
  try { draw(); } finally { c.l = keep; }
  return cv;
}

export function occluder() {
  const canvas = Object.assign(document.createElement('canvas'), { width: DW * 2, height: DH * 2 }), g = canvas.getContext('2d');
  g.scale(2, 2);
  return { canvas, add: path => g.fill(path) };
}

export function inkEvent(cv, t, { water = .5, dry = .2, gain = 1, mask = null } = {}) {
  return {
    t,
    paint: dep => {
      const s = Object.assign(document.createElement('canvas'), { width: dep.W, height: dep.H }), g = s.getContext('2d', { willReadFrequently: true });
      g.drawImage(cv, 0, 0, dep.W, dep.H);
      if (mask) { g.globalCompositeOperation = 'destination-out'; g.drawImage(mask, 0, 0, dep.W, dep.H); }
      const px = g.getImageData(0, 0, dep.W, dep.H).data;
      let x0 = dep.W, y0 = dep.H, x1 = -1, y1 = -1;
      for (let y = 0; y < dep.H; y++) for (let x = 0; x < dep.W; x++) {
        const i = (y * dep.W + x) * 4, a = px[i + 3] / 255;
        if (a < .02) continue;
        const k = Math.min(.97, a * (1 - (px[i] + px[i + 1] + px[i + 2]) / 765) * gain);
        const carbon = -Math.log(1 - k) / 2.4, w = water * (.35 + .65 * Math.sqrt(k));
        const Y = dep.H - 1 - y, j = (Y * dep.W + x) * 4;
        dep.data[j] += w; dep.data[j + 1] += carbon; dep.data[j + 2] += w * dry;
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (Y < y0) y0 = Y; if (Y > y1) y1 = Y;
      }
      if (x1 >= 0) dep.bbox = dep.bbox ? [Math.min(dep.bbox[0], x0), Math.min(dep.bbox[1], y0), Math.max(dep.bbox[2], x1), Math.max(dep.bbox[3], y1)] : [x0, y0, x1, y1];
    },
  };
}
