// 晚渡 — the land. Far hills as Xia Gui paints his distance: a graded wash pooled under a soft ridge, a few long
// drag strokes down the slope, specks of trees on the crest, the foot lost in mist. The far bank: a low strip the
// village stands on, its waterline the one crisp line, melting into the river haze at its left end. The near bank:
// one field of wet ground washes the rocks, the willow and the waiting figures stand in. The water is the paper.
import { rng, smooth } from '../../../kit/brush/brush.js';
import { stroke, blob, quad } from '../../../kit/brush/ink.js';
import { hairyStroke } from '../../../kit/brush/hairy.js';
import { poly, glaze, occlude, dissolve, grey } from './layers.js';

const lerp = (a, b, t) => a + (b - a) * t;
const along = (R, t) => { const f = t * (R.length - 1), i = Math.min(R.length - 2, Math.floor(f)), u = f - i; return [lerp(R[i][0], R[i + 1][0], u), lerp(R[i][1], R[i + 1][1], u)]; };

// spec: { ridge (left → right), base (y where it melts), depth, tone, rgb, seed, drags, crest }
export function hill(c, sp, notan) {
  const r = rng(sp.seed), R = smooth(sp.ridge, 8), tone = sp.tone;
  const x0 = R[0][0], x1 = R[R.length - 1][0];
  const mass = poly([...R, [x1, sp.base], [x0, sp.base]]);
  occlude(c, mass, sp.depth);
  if (notan) { glaze(c, mass, '128,128,128', .2 + .4 * tone, 0); return; }
  // the wash, graded from the ridge down: the ridge offset lower and lower, each pass paler and softer
  const g = c.w;
  g.save(); g.clip(mass); g.globalCompositeOperation = 'multiply'; g.lineJoin = 'round'; g.lineCap = 'round';
  for (let k = 0; k < 9; k++) {
    g.filter = `blur(${(3 + k * 2.2) * c.S}px)`;
    g.strokeStyle = `rgba(${sp.rgb},${(.34 - k * .03) * tone})`; g.lineWidth = 14 + k * 5;
    g.beginPath(); R.forEach(([x, y], i) => (i ? g.lineTo(x, y + 4 + k * 13) : g.moveTo(x, y + 4 + k * 13))); g.stroke();
  }
  g.restore();
  glaze(c, mass, '255,255,255', 0, .55);
  // lumps: the ridge's own shape echoed lower down, broken, so the mass reads as folds, not a cut-out
  for (let j = 0; j < 3; j++) {
    const t0 = .08 + r() * .5, t1 = Math.min(.98, t0 + .2 + r() * .3), dy = 22 + j * 26 + r() * 10, P = [];
    for (let t = t0; t <= t1; t += .04) { const [x, y] = along(R, t); P.push([x + 6, y + dy]); }
    if (P.length > 2) hairyStroke(c.l, P, 2.6, sp.seed + 10 + j, { rgb: '58,60,62', alpha: .1 * tone, bristles: 6, dryFrom: .2, dryness: .8, streak: 60, edge: .3, fade: .6, tipSide: .3, close: 0, profile: q => Math.sin(q * Math.PI) });
  }
  // drag strokes down the slopes (a soft side brush pulled from the crest)
  for (let i = 0; i < sp.drags; i++) {
    const t = r(), [x, y] = along(R, t), [xa] = along(R, Math.max(0, t - .02)), [xb, yb] = along(R, Math.min(1, t + .02));
    const slope = (yb - y) / ((xb - xa) || 1), dir = slope > 0 ? 1 : -1, len = 26 + r() * 50;
    const P = quad([x, y + 3], [x + dir * len * .25, y + len * .5], [x + dir * len * .3 + (r() - .5) * 8, y + len], 8);
    hairyStroke(c.l, P, 3 + r() * 4, sp.seed + 30 + i, { rgb: '58,60,62', alpha: (.1 + r() * .09) * tone, bristles: 7, dryFrom: .1, dryness: .9, streak: 50, edge: .2, fade: .7, tipSide: .6, close: 0, profile: q => 1 - q * .6 });
  }
  // the crest: specks of far trees, in little groups with gaps
  for (let i = 0; i < sp.crest; i++) {
    const t = .05 + r() * .9, [x, y] = along(R, t), n = 2 + Math.floor(r() * 4);
    for (let k = 0; k < n; k++) {
      const tx = x + (k - n / 2) * 3.2 + r() * 2, h = 3 + r() * 5;
      stroke(c.l, [[tx, y + 2], [tx + (r() - .5), y - h]], { wid: 1.6 + r(), fun: q => 1 - q * .7, noi: .4, col: `rgba(46,48,46,${(.25 + r() * .25) * tone})`, seed: sp.seed + 300 + i * 9 + k, dry: .2 });
    }
  }
  dissolve(c, mass, sp.base - 90, sp.base);
}

// spec: { top, bottom (left → right, same x range), depth, seed, fadeX: [x where it is gone, x where it is whole] }
export function farBank(c, sp, notan) {
  const r = rng(sp.seed), T = smooth(sp.top, 6), B = smooth(sp.bottom, 6);
  const land = poly([...T, ...B.slice().reverse()]);
  occlude(c, land, sp.depth);
  const [fx0, fx1] = sp.fadeX, fadeAt = x => Math.max(0, Math.min(1, (x - fx0) / (fx1 - fx0)));
  if (notan) { glaze(c, land, '96,96,96', .5, 0); return; }
  const g = c.w;
  g.save(); g.clip(land); g.globalCompositeOperation = 'multiply'; g.filter = `blur(${2 * c.S}px)`;
  const gx = g.createLinearGradient(fx0, 0, fx1, 0);
  gx.addColorStop(0, 'rgba(120,112,96,0)'); gx.addColorStop(1, 'rgba(120,112,96,.2)');
  g.fillStyle = gx; g.fill(land);
  // deeper toward the waterline, the land behind it paler as it recedes (one flat tone read as a concrete shelf)
  g.lineJoin = 'round';
  for (let k = 0; k < 5; k++) {
    const gk = g.createLinearGradient(fx0, 0, fx1, 0);
    gk.addColorStop(0, 'rgba(98,92,80,0)'); gk.addColorStop(1, `rgba(98,92,80,${.32 - k * .055})`);
    g.filter = `blur(${(1.5 + k * 1.6) * c.S}px)`; g.strokeStyle = gk; g.lineWidth = 5 + k * 5;
    g.beginPath(); B.forEach(([x, y], i) => (i ? g.lineTo(x, y - 2 - k * 4) : g.moveTo(x, y - 2 - k * 4))); g.stroke();
  }
  g.restore();
  glaze(c, land, '255,255,255', 0, .5);
  // the waterline: the one crisp edge, dark, broken where the light catches the water
  for (let s = 0, i = 0; s < B.length - 2; i++) {
    const n = 3 + Math.floor(r() * 6), P = B.slice(s, Math.min(B.length, s + n + 1));
    const a = fadeAt(P[0][0]);
    if (P.length > 1 && r() < .8 && a > .05) stroke(c.l, P.map(([x, y]) => [x, y - 1]), { wid: 1.8 + r() * 1.2, fun: q => .4 + .6 * Math.sin(q * Math.PI), noi: .4, col: `rgba(34,32,28,${(.45 + r() * .3) * a})`, seed: sp.seed + i, dry: .3 });
    s += n + (r() < .3 ? 1 : 0);
  }
  // a few dry strokes lying along the land, and the grass edge on top
  for (let i = 0; i < 14; i++) {
    const t = r(), [x, y] = along(T, t), [, yb] = along(B, t), yy = lerp(y, yb, .3 + r() * .5), len = 14 + r() * 30;
    hairyStroke(c.l, [[x, yy], [x + len * .5, yy + (r() - .5) * 2], [x + len, yy + (r() - .5) * 3]], 2.5 + r() * 2, sp.seed + 50 + i,
      { rgb: '60,56,48', alpha: .12 * fadeAt(x), bristles: 6, dryFrom: .1, dryness: .9, streak: 40, edge: .3, fade: .5, tipSide: .5, close: 0, profile: q => Math.sin(q * Math.PI) });
  }
  for (let i = 0; i < 40; i++) {
    const [x, y] = along(T, r()), a = fadeAt(x);
    if (a > .1) blob(c.l, x, y + 1, { len: 3 + r() * 4, wid: 1.5 + r() * 1.5, ang: (r() - .5) * .5, col: `rgba(36,38,30,${(.25 + r() * .35) * a})`, noi: .5, seed: sp.seed + 400 + i });
  }
}

// spec: { top (the water's edge, left → right), depth, seed } — the land fills everything below-left of the edge
export function nearBank(c, sp, notan) {
  const r = rng(sp.seed), T = smooth(sp.top, 6);
  const field = poly([...T, [T[T.length - 1][0], 1130], [-10, 1130]]);
  occlude(c, field, sp.depth);
  if (notan) { glaze(c, field, '60,56,50', .62, 0); return; }
  // the wash: pale over the land, deeper along the water's edge where the bank drops (the edge offset inland, pass
  // by pass, each paler) — a filled field of even tone read as a plate
  const g = c.w;
  g.save(); g.clip(field); g.globalCompositeOperation = 'multiply'; g.lineJoin = 'round';
  g.filter = `blur(${6 * c.S}px)`; g.fillStyle = 'rgba(176,160,132,.22)'; g.fill(field);
  const corner = g.createRadialGradient(-20, 1140, 20, -20, 1140, 300);
  corner.addColorStop(0, 'rgba(96,84,64,.75)'); corner.addColorStop(1, 'rgba(120,108,88,0)');
  g.fillStyle = corner; g.fill(field);
  for (let k = 0; k < 7; k++) {
    g.filter = `blur(${(2 + k * 2) * c.S}px)`; g.strokeStyle = `rgba(118,104,82,${.3 - k * .035})`; g.lineWidth = 10 + k * 6;
    g.beginPath(); T.forEach(([x, y], i) => (i ? g.lineTo(x - k * 6, y + 6 + k * 9) : g.moveTo(x - k * 6, y + 6 + k * 9))); g.stroke();
  }
  g.restore();
  glaze(c, field, '255,255,255', 0, .6);
  // the slope: dry hemp-fibre strokes running down to the water, in groups, and a few broken terrace lines inland
  for (let i = 0; i < 70; i++) {
    const t = r(), [ex, ey] = along(T, t), [nx2, ny2] = along(T, Math.min(1, t + .01)), tx = nx2 - ex, ty = ny2 - ey, tl = Math.hypot(tx, ty) || 1;
    const inx = -ty / tl, iny = tx / tl;                                           // the inland normal (down-left)
    const d0 = 8 + Math.pow(r(), 1.5) * 90, len = 12 + r() * 26, sx = ex - inx * -d0, sy = ey + Math.abs(iny) * d0;
    const P = quad([sx, sy], [sx - inx * -len * .5 + (r() - .5) * 4, sy - Math.abs(iny) * len * .5], [ex + (r() - .5) * 6, ey + 4 + r() * 6 + d0 * .1], 6);
    hairyStroke(c.l, P, 2 + r() * 2.5, sp.seed + 20 + i, { rgb: '70,62,50', alpha: .1 + r() * .14, bristles: 5, dryFrom: .1, dryness: .85, streak: 30, edge: .3, fade: .5, tipSide: .4, close: 0, profile: q => 1 - q * .6 });
  }
  for (let i = 0; i < 7; i++) {
    const t0 = r() * .8, P = [];
    const off = 30 + r() * 110;
    for (let t = t0; t < Math.min(1, t0 + .12 + r() * .15); t += .02) { const [x, y] = along(T, t); P.push([x - off * .5, y + off]); }
    if (P.length > 2) stroke(c.l, P, { wid: 1.4 + r(), fun: q => Math.sin(q * Math.PI), noi: .5, col: `rgba(70,62,50,${.2 + r() * .15})`, seed: sp.seed + 120 + i, dry: .5 });
  }
  // moss dots in clusters along the edge and over the bank
  for (let k = 0; k < 9; k++) {
    const [x, y] = along(T, r()), cx = x - r() * 60, cy = y + 6 + r() * 70;
    for (let i = 0; i < 3 + r() * 5; i++) blob(c.l, cx + (r() - .5) * 18, cy + (r() - .5) * 8, { len: 2.4 + r() * 3, wid: 2 + r() * 2, ang: (r() - .5) * .6, col: `rgba(30,30,22,${.45 + r() * .35})`, noi: .5, seed: sp.seed + 500 + k * 11 + i });
  }
  // the water's edge: a soft dark lip with gaps, and the pale shallows just beyond it
  for (let s = 0, i = 0; s < T.length - 2; i++) {
    const n = 6 + Math.floor(r() * 10), P = T.slice(s, Math.min(T.length, s + n + 1));
    if (P.length > 1 && r() < .85) stroke(c.l, P.map(([x, y]) => [x - 1, y + 1.5]), { wid: 1.6 + r() * 1.8, fun: q => Math.pow(Math.sin(q * Math.PI), .6), noi: .5, col: `rgba(36,32,26,${.5 + r() * .3})`, seed: sp.seed + 200 + i, tip: .5, dry: .35 });
    s += n - 1;
  }
  c.d.save(); c.d.strokeStyle = grey(sp.depth); c.d.lineWidth = 8; c.d.beginPath(); T.forEach((p, i) => (i ? c.d.lineTo(...p) : c.d.moveTo(...p))); c.d.stroke(); c.d.restore();
}

// ripples: short broken horizontal strokes, paler and shorter with distance — the water is said by them only
export function ripples(c, list, notan) {
  if (notan) return;
  const r = rng(77);
  for (const [x, y, n, spread, tone] of list) for (let i = 0; i < n; i++) {
    const px = x + (r() - .5) * spread, py = y + (r() - .3) * spread * .18, len = (6 + r() * 16) * (spread / 80 + .4);
    stroke(c.l, [[px, py], [px + len * .5, py + (r() - .5) * .8], [px + len, py + (r() - .5)]], { wid: .9 + r() * .7, fun: q => Math.sin(q * Math.PI), noi: .3, col: `rgba(52,54,54,${(.18 + r() * .2) * tone})`, seed: 700 + i + x, dry: .4 });
  }
}

// sedge at the water's edge: small tufts of blades fanning out of one root, curved, some bent over; scaled to the
// figures (a reed taller than a man reads as a stake in the water)
export function sedge(c, list, notan) {
  if (notan) return;
  const r = rng(91);
  for (const [x, y, n, size = 1] of list) for (let i = 0; i < n; i++) {
    const a = -Math.PI / 2 + (i / Math.max(1, n - 1) - .5) * 1.3 + (r() - .5) * .3, l = (8 + r() * 14) * size;
    const bend = (r() < .25 ? 1 : .3) * (a < -Math.PI / 2 ? -1 : 1);
    const bx = x + (r() - .5) * 6, mid = [bx + Math.cos(a) * l * .55, y + Math.sin(a) * l * .55];
    const tip = [mid[0] + Math.cos(a + bend) * l * .45, mid[1] + Math.sin(a + bend) * l * .45];
    stroke(c.l, quad([bx, y], mid, tip, 8), { wid: 1.3 + r() * .8, fun: t => 1 - t * .85, noi: .3, col: `rgba(30,32,24,${.45 + r() * .35})`, seed: 1600 + i + x, dry: .3 });
  }
}

// the roots of a tree on the bank: a few short dark strokes spreading from the foot, sunk in a smudge of wet earth
// and grass, so the trunk grows out of the ground (a trunk ending in a round edge reads as a post stood on it)
export function rootFoot(c, x, y, w, notan) {
  if (notan) return;
  const r = rng(x + y);
  c.l.save(); c.l.globalCompositeOperation = 'destination-out'; c.l.filter = `blur(${3 * c.S}px)`;
  const gr = c.l.createLinearGradient(0, y - 8, 0, y + 6); gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,1)');
  c.l.fillStyle = gr; c.l.fillRect(x - w * 2, y - 8, w * 4, w * 2 + 14); c.l.restore();
  const earth = new Path2D(); earth.ellipse(x + 4, y + 4, w * 1.6, w * .45, 0, 0, 7);
  glaze(c, earth, '70,62,50', .45, .6, 3);
  for (const [dx, dy, l] of [[-1, .25, 1.3], [1, .3, 1.1], [-.4, .5, .7], [.6, .45, .8]]) {
    const P = quad([x + dx * w * .3, y - 4], [x + dx * w * .7, y + dy * w * .3], [x + dx * w * l, y + dy * w * .7], 8);
    stroke(c.l, P, { wid: w * .32, fun: q => 1 - q * .85, noi: .5, col: `rgba(34,30,24,${.6 + r() * .2})`, seed: x + dx * 10, tip: .5, dry: .4 });
  }
  for (let i = 0; i < 4; i++) {
    const gx = x + (r() - .5) * w * 2.6, gy = y + 4 + r() * 6;
    for (let k = 0; k < 4; k++) { const a = -Math.PI / 2 + (r() - .5) * 1.2, l = 6 + r() * 9; stroke(c.l, [[gx, gy], [gx + Math.cos(a) * l * .5, gy + Math.sin(a) * l * .5], [gx + Math.cos(a) * l, gy + Math.sin(a) * l]], { wid: 1.2, fun: q => 1 - q * .85, noi: .3, col: `rgba(30,32,22,${.5 + r() * .3})`, seed: x + i * 7 + k }); }
  }
}

// mooring posts at the landing: two short dark posts leaning a little, each with a pale broken reflection
export function posts(c, list, notan) {
  for (const [x, y, h, lean] of list) {
    const P = [[x, y], [x + lean * h, y - h]];
    if (notan) { stroke(c.l, P, { wid: 3, noi: .2, col: 'rgba(40,40,40,.9)', seed: x }); continue; }
    stroke(c.l, P, { wid: 3.2, fun: q => 1 - q * .25, noi: .4, col: 'rgba(30,26,22,.85)', seed: x, tip: .3, dry: .3 });
    stroke(c.l, [[x - .5, y - h + 1], [x + lean * h + 2, y - h - 1]], { wid: 1.6, noi: .3, col: 'rgba(30,26,22,.8)', seed: x + 1 });
    for (let k = 0; k < 3; k++) stroke(c.l, [[x - lean * 4 - 1, y + 3 + k * 4], [x - lean * 4 + 1.5, y + 5.5 + k * 4]], { wid: 2.2 - k * .5, noi: .4, col: `rgba(50,50,48,${.3 - k * .08})`, seed: x + 10 + k, dry: .4 });
    for (const w of [6, 11]) stroke(c.l, quad([x - w, y + 1], [x, y + 3], [x + w, y + 1], 6), { wid: .8, fun: q => Math.sin(q * Math.PI), noi: .3, col: 'rgba(50,50,48,.3)', seed: x + w, dry: .4 });
  }
}

// a river stone sunk in the bank: a low irregular dome, its upper contour one dark dry stroke, the shadow side
// washed darker toward the ground, a fold line, moss on the crown; the foot is never outlined
export function stone(c, x, y, w, h, seed, notan) {
  const r = rng(seed), P = [];
  for (let i = 0; i <= 12; i++) { const a = Math.PI + i / 12 * Math.PI, k = 1 + (r() - .5) * .25; P.push([x + Math.cos(a) * w * .5 * k, y + Math.sin(a) * h * k * (a > 1.3 * Math.PI ? 1 : .85)]); }
  const body = poly(smooth([...P, [x + w * .5, y + 2], [x - w * .5, y + 2]], 3));
  occlude(c, body, .08);
  if (notan) { glaze(c, body, '50,50,50', .8, 0); return body; }
  glaze(c, body, '118,110,96', .6, .45);
  const shadow = poly(smooth([...P.slice(6), [x + w * .5, y + 2], [x - w * .05, y + 2], [x, y - h * .35]], 3));
  glaze(c, shadow, '56,52,46', .7, .5, .8);
  stroke(c.l, smooth(P.slice(0, 12), 3), { wid: 2.4, fun: q => .45 + .55 * Math.sin(q * Math.PI), noi: .25, col: 'rgba(28,26,22,.85)', seed, tip: .5, dry: .3 });
  stroke(c.l, quad([x - w * .1, y - h * .7], [x + w * .05, y - h * .4], [x + w * .02, y - h * .05], 6), { wid: 1.3, fun: q => Math.sin(q * Math.PI), noi: .5, col: 'rgba(36,32,28,.5)', seed: seed + 1, dry: .4 });
  for (let i = 0; i < 3; i++) blob(c.l, x - w * .2 + r() * w * .35, y - h * (.85 + r() * .1), { len: 2.4 + r() * 2, wid: 2 + r() * 1.5, ang: 0, col: 'rgba(28,28,22,.75)', noi: .5, seed: seed + 9 + i });
  return body;
}
