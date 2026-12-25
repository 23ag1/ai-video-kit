// Small growth on the cliff: dot-leaf shrubs (点叶) and grass tufts — the texture that keeps a cliff top from
// reading as a plank, and a scale reference for the figures. Every mark a brush line (figure.js) or a dab.
import { figLine } from '../../../kit/brush/figure.js';
import { blob } from '../../../kit/brush/ink.js';
import { depthLine } from './layers.js';

// a shrub: a few wiry twigs from one root, leaf dabs clustered at their ends, the far ones paler
export function shrub(c, r, x, y, s, { depth = .08, tone = 1 } = {}) {
  const tips = [];
  for (let i = 0, n = 3 + Math.floor(r() * 3); i < n; i++) {
    const a = -Math.PI / 2 + (r() - .5) * 2, l = s * (.6 + r() * .5), pts = [[x, y]];
    for (let k = 1; k <= 4; k++) { const t = k / 4; pts.push([x + Math.cos(a) * l * t + (r() - .5) * s * .12, y + Math.sin(a) * l * t + (r() - .5) * s * .08 + t * t * s * .15]); }
    figLine(c.l, pts, { w: .9, alpha: .8 * tone, rgb: '26,22,16', press: 1, tail: 'taper', head: .5, seed: Math.floor(r() * 999) });
    depthLine(c, pts, 2, depth);
    tips.push(...pts.slice(2));
  }
  for (const [tx, ty] of tips) for (let k = 0, m = 4 + Math.floor(r() * 5); k < m; k++) {
    const far = r() < .35, ang = -Math.PI / 2 + (r() - .5) * 2.4;
    const px = tx + (r() - .5) * s * .45, py = ty + (r() - .5) * s * .3;
    blob(c.l, px, py, { len: s * (.1 + r() * .06), wid: s * (.045 + r() * .02), ang, col: `rgba(22,26,16,${(far ? .45 : .85) * tone})`, noi: .4, seed: Math.floor(r() * 9999), reso: 10 });
    depthLine(c, [[px, py], [px + 1, py]], s * .16, depth);
  }
}

// a grass tuft: blades from one point, fanning and bending over, the outer ones shorter
export function grass(c, r, x, y, h, { depth = .08, tone = 1, lean = 0 } = {}) {
  for (let i = 0, n = 4 + Math.floor(r() * 4); i < n; i++) {
    const a = -Math.PI / 2 + lean + (i / (n - 1) - .5) * 1.5 + (r() - .5) * .3, l = h * (1 - Math.abs(i / (n - 1) - .5) * .9) * (.7 + r() * .4);
    const bend = (Math.cos(a) >= 0 ? 1 : -1) * l * .25, pts = [[x + (r() - .5) * 2, y]];
    for (let k = 1; k <= 4; k++) { const t = k / 4; pts.push([x + Math.cos(a) * l * t + bend * t * t, y + Math.sin(a) * l * t + Math.abs(bend) * .4 * t * t]); }
    figLine(c.l, pts, { w: .62, alpha: .75 * tone, rgb: '24,26,16', press: .5, tail: 'taper', head: .6, seed: Math.floor(r() * 999) });
    depthLine(c, pts, 1.5, depth);
  }
}

// the cloud sea given volume with washes only (drawn billow lines read as a fence, then as scribbles — the medium
// says it better boneless): long soft lobes, each pale on top and a faint warm grey on its underside, the further
// ones smaller and higher; the shader's mist lies over them
export function cloudLobes(c, r, lobes) {
  const off = document.createElement('canvas'); off.width = c.canvases.wash.width; off.height = c.canvases.wash.height;
  const o = off.getContext('2d'); o.setTransform(c.S, 0, 0, c.S, 0, 0);
  for (const [x, y, rx, ry, a] of lobes) {
    const gr = o.createLinearGradient(0, y - ry, 0, y + ry);
    gr.addColorStop(0, 'rgba(150,140,124,0)'); gr.addColorStop(.55, `rgba(150,140,124,${a * .35})`); gr.addColorStop(1, `rgba(140,130,114,${a})`);
    o.fillStyle = gr; o.beginPath(); o.ellipse(x, y, rx, ry, (r() - .5) * .06, 0, Math.PI * 2); o.fill();
  }
  c.w.save(); c.w.setTransform(1, 0, 0, 1, 0, 0); c.w.globalCompositeOperation = 'multiply'; c.w.filter = `blur(${7 * c.S}px)`; c.w.drawImage(off, 0, 0); c.w.restore();
}
