// 晚渡 — the village across the water and its bridge, summarised as painters do at this distance: a roof is one
// dark wet wash with a crisper ridge, the wall under it is paper with a dark doorway; no tiles, no windows. The stone
// bridge: a dark back, a darker opening whose pale reflection closes the ring, a few railing ticks, ending in banks.
import { rng } from '../../../kit/brush/brush.js';
import { stroke, blob, quad } from '../../../kit/brush/ink.js';
import { poly, glaze, occlude } from './layers.js';

// [x (centre), y (foot of the wall), w, kind ('long' | 'gable'), depth]
export function cottages(c, list, notan) {
  const r = rng(13);
  for (const [x, y, w, kind, depth] of list) {
    const h = w * .34, wall = w * .22, k = .8 + r() * .4;
    const eave = y - wall, ridge = eave - h * k;
    // long side to us: a trapezoid sloping back; gable end to us: a steep triangle with the wall below it
    const roofPts = kind === 'long'
      ? [[x - w * .5, eave], [x - w * .36, ridge], [x + w * .38, ridge - 1], [x + w * .52, eave + 1], ...quad([x + w * .3, eave + 2.5], [x, eave + 3.5], [x - w * .3, eave + 2.5], 5)]
      : [[x - w * .3, eave], [x - w * .02, ridge - h * .25], [x + w * .03, ridge - h * .25], [x + w * .32, eave + 1], [x, eave + 2.5]];
    const roof = poly(roofPts);
    const ww = kind === 'long' ? w * .44 : w * .27;
    const wallP = poly([[x - ww, eave + 1], [x + ww, eave + 1], [x + ww, y], [x - ww, y]]);
    occlude(c, wallP, depth); occlude(c, roof, depth);
    if (notan) { glaze(c, roof, '80,80,80', .7, 0); continue; }
    const a = .85 - depth * .4;
    glaze(c, roof, '62,60,58', a, .7, .8);                                     // the roof: one wet dark wash
    glaze(c, poly(roofPts.slice(0, 4).map(([px, py], i) => [px, i === 1 || i === 2 ? py : py - h * .45])), '40,38,36', a * .5, .6, 1);
    stroke(c.l, kind === 'long' ? [[x - w * .36, ridge], [x + w * .38, ridge - 1]] : [[x - w * .3, eave], [x, ridge - h * .25], [x + w * .32, eave + 1]],
      { wid: 1.4, noi: .3, col: `rgba(30,28,26,${a})`, seed: x, dry: .3 });
    // the wall: paper, one shadow line under the eave, a doorway, the corners hinted
    stroke(c.l, [[x - ww, eave + 2], [x + ww, eave + 2]], { wid: 1.6, noi: .3, col: `rgba(40,38,34,${a * .5})`, seed: x + 1 });
    const dx = x + (r() - .5) * ww;
    glaze(c, poly([[dx - 2, eave + 4], [dx + 2.4, eave + 4], [dx + 2.4, y], [dx - 2, y]]), '40,38,34', a * .8, .3);
    if (r() < .7) stroke(c.l, [[x + ww, eave + 3], [x + ww, y]], { wid: .9, noi: .3, col: `rgba(40,38,34,${a * .45})`, seed: x + 2 });
  }
}

// a fence of a few posts and one rail, broken; at this distance, just a rhythm of ticks
export function fence(c, x0, x1, y, depth, notan) {
  if (notan) return;
  const r = rng(x0), a = .7 - depth * .4;
  for (let x = x0; x < x1; x += 4 + r() * 4) if (r() < .8) stroke(c.l, [[x, y], [x + (r() - .5), y - 5 - r() * 2]], { wid: 1, noi: .3, col: `rgba(40,38,34,${a})`, seed: x });
  stroke(c.l, [[x0, y - 4], [x1, y - 4.5]], { wid: .8, noi: .4, col: `rgba(40,38,34,${a * .6})`, seed: x0 + 5, dry: .5 });
}

// spec: { x0, x1 (the abutments), y (water level), rise, depth }
export function bridge(c, sp, notan) {
  const { x0, x1, y, rise, depth } = sp, cx = (x0 + x1) / 2, half = (x1 - x0) / 2;
  const top = quad([x0 - 8, y - 2], [cx, y - rise * 3], [x1 + 8, y - 2], 16);             // the curved back
  const span = half * .66, ah = rise * .8;                                                  // the opening, under it
  const arch = quad([cx - span, y], [cx, y - ah * 2], [cx + span, y], 16);
  const body = poly([...top, [x1 + 8, y + 1], ...arch.slice().reverse(), [x0 - 8, y + 1]]);
  occlude(c, body, depth);
  if (notan) { glaze(c, body, '90,90,90', .6, 0); return; }
  const a = .9 - depth * .4;
  glaze(c, body, '150,144,132', .35, .4);
  stroke(c.l, top, { wid: 2.2, fun: q => .6 + .4 * Math.sin(q * Math.PI), noi: .4, col: `rgba(30,28,26,${a})`, seed: 901, dry: .3 });
  stroke(c.l, top.map(([px, py]) => [px, py + 3.2]), { wid: 1, noi: .4, col: `rgba(40,38,34,${a * .5})`, seed: 902, dry: .5 });
  // the opening: dark under the arch, its reflection pale and broken below the water line
  const hole = poly([...arch, [cx + span, y], [cx - span, y]]);
  glaze(c, hole, '36,34,32', .9 * a, .5, .4);
  stroke(c.l, arch, { wid: 1.5, noi: .3, col: `rgba(30,28,26,${a})`, seed: 903 });
  const refl = quad([cx - span, y + 1], [cx, y + ah * 1.5], [cx + span, y + 1], 12);
  for (let i = 0; i < refl.length - 3; i += 3) stroke(c.l, refl.slice(i, i + 3), { wid: 1, noi: .4, col: `rgba(50,50,50,${a * .35})`, seed: 910 + i, dry: .5 });
  // railing: a few ticks along the back; steps: short offset strokes at the ends
  const r = rng(915);
  for (let i = 2; i < top.length - 2; i += 2 + Math.floor(r() * 2)) stroke(c.l, [top[i], [top[i][0] + .3, top[i][1] - 4.5]], { wid: 1, noi: .2, col: `rgba(34,32,30,${a * .8})`, seed: 920 + i });
  for (const s of [-1, 1]) for (let k = 0; k < 3; k++) {
    const ex = cx + s * (half + 4 + k * 4), ey = y - 3 - k * 2.4 * (1 - k * .2);
    stroke(c.l, [[ex - 2.5, ey + k * .5], [ex + 2.5, ey + k * .5]], { wid: 1, noi: .3, col: `rgba(40,38,34,${a * .6})`, seed: 930 + k + s * 7 });
  }
}

// a man walking over the bridge: a tiny dark hat, a pale robe, a staff — three or four marks
export function walker(c, x, y, s, notan) {
  if (notan) return;
  blob(c.l, x, y - 9 * s, { len: 4.4 * s, wid: 1.8 * s, ang: 0, col: 'rgba(30,28,26,.85)', noi: .3, seed: x });
  stroke(c.l, [[x - .5 * s, y - 8 * s], [x - 2 * s, y - 3 * s], [x - 1.6 * s, y]], { wid: 1.1 * s, noi: .3, col: 'rgba(36,34,30,.7)', seed: x + 1 });
  stroke(c.l, [[x + .8 * s, y - 8 * s], [x + 2.2 * s, y - 3 * s], [x + 2 * s, y]], { wid: .9 * s, noi: .3, col: 'rgba(36,34,30,.55)', seed: x + 2 });
  stroke(c.l, [[x + 3.5 * s, y - 9 * s], [x + 4.4 * s, y + .5]], { wid: .7 * s, noi: .2, col: 'rgba(36,34,30,.7)', seed: x + 3 });
}

// a tree across the water: a thin trunk, two or three branches, the foliage as clusters of flat dots (点叶) with
// paper between the clusters — a mass of leaves at this distance, never a parasol
export function farTree(c, x, y, h, depth, seed, notan) {
  const r = rng(seed), lean = (r() - .5) * .2, top = [x + lean * h, y - h];
  if (notan) { const p = new Path2D(); p.ellipse(x + lean * h * .7, y - h * .68, h * .3, h * .3, 0, 0, 7); glaze(c, p, '90,90,90', .45, 0); return; }
  const a = .75 - depth * .4;
  stroke(c.l, [[x, y], [x + lean * h * .4, y - h * .5], top], { wid: 1.8, fun: t => 1 - t * .7, noi: .4, col: `rgba(34,32,28,${a})`, seed, dry: .3 });
  for (let k = 0; k < 3; k++) {
    const t = .45 + k * .15, bx = x + lean * h * t, by = y - h * t, side = k % 2 ? 1 : -1, l = h * (.2 + r() * .15);
    stroke(c.l, [[bx, by], [bx + side * l * .6, by - l * .4], [bx + side * l, by - l * .55]], { wid: 1, fun: t => 1 - t * .7, noi: .4, col: `rgba(34,32,28,${a * .8})`, seed: seed + k + 1, dry: .4 });
  }
  const clusters = 3 + Math.floor(r() * 3);
  for (let k = 0; k < clusters; k++) {
    const cx = x + lean * h * .7 + (r() - .5) * h * .55, cy = y - h * (.55 + r() * .4), rad = h * (.14 + r() * .1), dots = 18 + Math.floor(r() * 14);
    for (let i = 0; i < dots; i++) {
      const u = r() * Math.PI * 2, q = Math.sqrt(r());
      blob(c.l, cx + Math.cos(u) * rad * q * 1.3, cy + Math.sin(u) * rad * q * .8, { len: 3 + r() * 3.5, wid: 1.6 + r() * 1.4, ang: (r() - .5) * .4, col: `rgba(52,58,44,${(.45 + r() * .35) * a})`, noi: .5, seed: seed + 50 + k * 31 + i });
    }
  }
}

// evening smoke from a roof (炊烟): a thin pale wisp rising, then bent and spread by the breeze — a wash, not a line
export function smoke(c, x, y, h, drift, seed, notan) {
  if (notan) return;
  const r = rng(seed), P = [];
  for (let i = 0; i <= 14; i++) { const t = i / 14; P.push([x + drift * Math.pow(t, 1.8) * h + Math.sin(t * 7 + seed) * 3 * t, y - h * t]); }
  const g = c.w;
  g.save(); g.globalCompositeOperation = 'multiply'; g.lineCap = 'round';
  for (let i = 0; i < P.length - 1; i++) {
    const t = i / 14;
    g.filter = `blur(${(1.2 + t * 4) * c.S}px)`; g.strokeStyle = `rgba(116,114,108,${.42 * (1 - t) + .05})`; g.lineWidth = 2 + t * 9 + r();
    g.beginPath(); g.moveTo(...P[i]); g.lineTo(...P[i + 1]); g.stroke();
  }
  g.restore();
}

// a pagoda on a far ridge, half in the mist: tiers of upturned eaves over pale bodies, narrowing to a finial
export function pagoda(c, x, y, h, depth, notan) {
  const tiers = 5, a = .85 - depth * .4, w0 = h * .3, th = k => h * .15 * (1 - k * .08);
  let top = y;
  for (let k = 0; k < tiers; k++) top -= th(k);
  const body = poly([[x - w0 * .4, y], [x - w0 * .3, top], [x + w0 * .3, top], [x + w0 * .4, y]]);
  occlude(c, body, depth);                                              // paper first, the tiers over it
  if (notan) { glaze(c, body, '110,110,110', .5, 0); return; }
  for (let k = 0, yy = y; k < tiers; k++) {
    const w = w0 * (1 - k * .13), t = th(k);
    glaze(c, poly([[x - w * .34, yy], [x - w * .34, yy - t * .6], [x + w * .34, yy - t * .6], [x + w * .34, yy]]), '104,100,94', .75, .4);
    stroke(c.l, quad([x - w * .66, yy - t * .52], [x, yy - t * .85], [x + w * .66, yy - t * .52], 8), { wid: 2, fun: q => .5 + .5 * Math.sin(q * Math.PI), noi: .3, col: `rgba(36,34,32,${a})`, seed: x + k, dry: .2 });
    glaze(c, poly([[x - w * .6, yy - t * .55], [x, yy - t * .9], [x + w * .6, yy - t * .55], [x + w * .3, yy - t * .5], [x - w * .3, yy - t * .5]]), '70,68,64', a * .7, .5, .4);
    yy -= t;
  }
  stroke(c.l, [[x, top], [x + .3, top - h * .14]], { wid: 1.1, fun: q => 1 - q * .6, noi: .2, col: `rgba(36,34,32,${a})`, seed: x + 99 });
}
