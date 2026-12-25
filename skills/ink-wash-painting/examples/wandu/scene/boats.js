// 晚渡 — the boats and the people in them. A hull is one lens (two blunt arcs, sin(t·π)^.5), pale inside, with a
// dark gunwale swelling mid-hull and a darker keel line; figures first, the hull over their legs. People are
// summarised: a hat that hides the head (never a brim line over a dot — it reads as an eye), a robe as a soft
// bell or mound with a lit and a shaded edge, a pole as one long line. Nothing else: no faces, no hands.
import { rng, smooth } from '../../../kit/brush/brush.js';
import { stroke, blob, quad } from '../../../kit/brush/ink.js';
import { poly, glaze, occlude, grey } from './layers.js';

const ink = a => `rgba(30,26,22,${a})`;
const ROBE = 'rgba(210,204,190,.94)', DARK_ROBE = 'rgba(120,120,116,.94)';

function hull(x, y, len, deep, tilt) {
  const top = [], bot = [];
  for (let i = 0; i <= 20; i++) {
    const t = i / 20, px = x - len / 2 + t * len, lift = (t - .5) * tilt * len;
    const curl = Math.pow(Math.abs(t - .5) * 2, 3) * deep * .5;                         // the ends rise a little
    top.push([px, y + lift - curl]);
    bot.push([px, y + lift - curl + Math.pow(Math.sin(t * Math.PI), .5) * deep]);
  }
  return { top, bot, path: poly([...top, ...bot.slice().reverse()]) };
}

function paintHull(c, H, depth, a, seed) {
  occlude(c, H.path, depth);
  c.w.save(); c.w.fillStyle = 'rgba(214,204,184,.5)'; c.w.globalCompositeOperation = 'multiply'; c.w.fill(H.path); c.w.restore();
  stroke(c.l, H.top, { wid: 2.4, fun: q => .35 + .65 * Math.sin(q * Math.PI), noi: .4, col: ink(a), seed, tip: .5, dry: .25 });
  stroke(c.l, H.bot.slice(2, -2), { wid: 2, fun: q => .3 + .7 * Math.sin(q * Math.PI), noi: .4, col: ink(a * .85), seed: seed + 1, tip: .5, dry: .35 });
  // the side of the hull: a darker wash toward the keel, the strakes as one pale line
  glaze(c, poly([...H.top.map(([x, y], i) => [x, (y + H.bot[i][1]) / 2]), ...H.bot.slice().reverse()]), '70,64,56', .45 * a, .5, .6);
  stroke(c.l, H.top.slice(3, -3).map(([x, y], i) => [x, (y + H.bot[i + 3][1]) / 2 - .5]), { wid: .8, noi: .4, col: ink(a * .4), seed: seed + 2, dry: .5 });
}

// a seated passenger: a low robe mound, sleeves folded, a hat or a hair knot
export function seated(c, x, y, s, seed, { hat = true, a = .85, bundle = false } = {}) {
  const r = rng(seed), lean = (r() - .5) * .3;
  const neck = [x + lean * 6 * s, y - 13 * s];
  const mound = poly(smooth([[x - 8 * s, y], [x - 6 * s, y - 7 * s], [neck[0] - 3 * s, neck[1] + 1 * s], [neck[0] + 3 * s, neck[1] + 1 * s], [x + 7 * s, y - 6 * s], [x + 9 * s, y], [x - 8 * s, y]], 4));
  c.w.save(); c.w.fillStyle = ROBE; c.w.fill(mound); c.w.restore();
  c.d.save(); c.d.fillStyle = grey(.2); c.d.fill(mound); c.d.restore();
  const line = (pts, w, al, sd) => stroke(c.l, smooth(pts, 4), { wid: w * s, fun: t => .35 + .65 * Math.sin(t * Math.PI), noi: .5, col: ink(al * a), seed: seed + sd, tip: .6, dry: .4 });
  line([[neck[0] - 3 * s, neck[1] + 1 * s], [x - 6 * s, y - 7 * s], [x - 8 * s, y]], 1.4, .85, 1);
  line([[neck[0] + 3 * s, neck[1] + 1 * s], [x + 7 * s, y - 6 * s], [x + 9 * s, y]], 1.1, .6, 2);
  line([[x - 4 * s, y - 6 * s], [x + 1 * s, y - 4 * s], [x + 5 * s, y - 5.5 * s]], .9, .5, 3);          // the folded arms
  if (hat) {
    const hp = poly([[neck[0] - 7 * s, neck[1] - 1 * s], [neck[0] - .5 * s, neck[1] - 7 * s], [neck[0] + 1 * s, neck[1] - 7.2 * s], [neck[0] + 7 * s, neck[1] - 1.6 * s], [neck[0], neck[1] + .2 * s]]);
    c.l.save(); c.l.fillStyle = ink(.75 * a); c.l.fill(hp); c.l.restore();
  } else {
    blob(c.l, neck[0], neck[1] - 3 * s, { len: 4.6 * s, wid: 4.4 * s, ang: 0, col: ink(.8 * a), noi: .3, seed: seed + 5 });   // a hood
  }
  if (bundle) {
    const bp = poly(smooth([[x + 10 * s, y], [x + 11 * s, y - 6 * s], [x + 17 * s, y - 7 * s], [x + 19 * s, y], [x + 10 * s, y]], 4));
    glaze(c, bp, '120,110,90', .5 * a, .4); stroke(c.l, [[x + 11 * s, y - 6 * s], [x + 17 * s, y - 7 * s], [x + 19 * s, y - 1 * s]], { wid: 1 * s, noi: .4, col: ink(.6 * a), seed: seed + 7, dry: .4 });
  }
}

// the ferryman: standing at the stern, leaning into the pole, both hands on it; the pole down into the water
export function poler(c, x, y, s, pole, seed, a = .9) {
  const lean = .55, neck = [x + lean * 10 * s, y - 25 * s];
  const robeL = quad([neck[0] - 3 * s, neck[1] + 2 * s], [x - 3 * s, y - 14 * s], [x - 6 * s, y - 2 * s], 6);
  const robeR = quad([neck[0] + 3 * s, neck[1] + 2 * s], [x + 6 * s, y - 13 * s], [x + 6 * s, y - 3 * s], 6);
  const robe = poly(smooth([...robeL, [x, y - 1 * s], ...robeR.slice().reverse()], 4));
  c.w.save(); c.w.fillStyle = DARK_ROBE; c.w.fill(robe); c.w.restore();
  c.d.save(); c.d.fillStyle = grey(.2); c.d.fill(robe); c.d.restore();
  const line = (pts, w, al, sd) => stroke(c.l, smooth(pts, 4), { wid: w * s, fun: t => .35 + .65 * Math.sin(t * Math.PI), noi: .5, col: ink(al * a), seed: seed + sd, tip: .6, dry: .4 });
  line(robeL, 1.5, .9, 1); line(robeR, 1.2, .7, 2);
  // the pole: from high in front of him, through his hands, down behind the stern into the water
  stroke(c.l, [pole[0], pole[1]], { wid: 1.3 * s, fun: t => 1 - t * .5, noi: .2, col: ink(.85 * a), seed: seed + 3, dry: .2 });
  const hand = [neck[0] + 5 * s, neck[1] + 8 * s];
  line([[neck[0] + 2 * s, neck[1] + 4 * s], [neck[0] + 6 * s, neck[1] + 6 * s], hand], 1.3, .8, 4);          // the arms on the pole
  line([[neck[0] - 1 * s, neck[1] + 5 * s], [neck[0] + 2 * s, neck[1] + 10 * s], [hand[0] - 1 * s, hand[1] + 5 * s]], 1.1, .65, 5);
  stroke(c.l, [[x - 2 * s, y - 2 * s], [x - 6 * s, y + 1 * s]], { wid: 1.3 * s, noi: .3, col: ink(.7 * a), seed: seed + 6 });          // the braced back leg
  const hp = poly([[neck[0] - 8 * s, neck[1] - .5 * s], [neck[0] - .5 * s, neck[1] - 8 * s], [neck[0] + 1.5 * s, neck[1] - 8.2 * s], [neck[0] + 8.5 * s, neck[1] - 2.5 * s], [neck[0], neck[1] + .5 * s]]);
  c.l.save(); c.l.fillStyle = ink(.8 * a); c.l.fill(hp); c.l.restore();
}

// spec: { x, y (waterline centre), len, deep, tilt, depth, seed }
export function ferry(c, sp, notan) {
  const H = hull(sp.x, sp.y, sp.len, sp.deep, sp.tilt);
  if (notan) { occlude(c, H.path, sp.depth); glaze(c, H.path, '40,40,40', .85, 0); glaze(c, poly([[sp.x - sp.len * .45, sp.y - 26], [sp.x + sp.len * .1, sp.y - 16], [sp.x + sp.len * .1, sp.y], [sp.x - sp.len * .45, sp.y]]), '60,60,60', .6, 0); return; }
  const at = t => { const i = Math.round(t * 20); return H.top[i]; };
  // figures first; the hull covers their legs
  const s = sp.len / 130;
  const st = at(.1), p0 = [st[0] + 28 * s, st[1] - 40 * s], p1 = [st[0] - 34 * s, st[1] + 26 * s];
  poler(c, st[0] + 2 * s, st[1] + 4 * s, s, [p0, p1], sp.seed);
  const m1 = at(.46), m2 = at(.64);
  seated(c, m1[0], m1[1] + 3 * s, s, sp.seed + 20, { hat: true });
  seated(c, m2[0], m2[1] + 3 * s, s * .95, sp.seed + 30, { hat: false, bundle: true, a: .8 });
  paintHull(c, H, sp.depth, .9, sp.seed + 40);
  // where the pole enters the water, two rings drawn as short curved strokes
  for (const [k, w] of [[0, 9], [1, 15]]) stroke(c.l, quad([p1[0] - w * s, p1[1] + k * 2], [p1[0], p1[1] + 2 + k * 2.5], [p1[0] + w * s, p1[1] + k * 2], 6), { wid: .9, fun: q => Math.sin(q * Math.PI), noi: .3, col: ink(.35 - k * .12), seed: sp.seed + 60 + k, dry: .4 });
}

// a small fishing skiff far off: hull, a low arched awning, one figure crouched at the stern
export function skiff(c, sp, notan) {
  const H = hull(sp.x, sp.y, sp.len, sp.deep, sp.tilt);
  occlude(c, H.path, sp.depth);
  if (notan) { glaze(c, H.path, '90,90,90', .6, 0); return; }
  const a = .8 - sp.depth * .5, s = sp.len / 60;
  const aw = quad([sp.x - sp.len * .12, sp.y - 1], [sp.x + sp.len * .04, sp.y - 16 * s], [sp.x + sp.len * .22, sp.y - 1], 8);
  const awning = poly([...aw]);
  occlude(c, awning, sp.depth);
  glaze(c, awning, '70,66,60', .7 * a, .6, .6);
  stroke(c.l, aw, { wid: 1.4, noi: .4, col: ink(a), seed: sp.seed });
  const st = H.top[4];
  blob(c.l, st[0] + 1, st[1] - 6 * s, { len: 5 * s, wid: 2.2 * s, ang: -.1, col: ink(.8 * a), noi: .3, seed: sp.seed + 1 });     // the hat
  stroke(c.l, [[st[0] + 1, st[1] - 5 * s], [st[0] - 2 * s, st[1]]], { wid: 2.4 * s, noi: .3, col: ink(.5 * a), seed: sp.seed + 2 });
  stroke(c.l, [[st[0] + 3 * s, st[1] - 5 * s], [st[0] + 22 * s, st[1] - 20 * s]], { wid: .6, noi: .2, col: ink(.6 * a), seed: sp.seed + 3 });   // the rod
  stroke(c.l, H.top, { wid: 1.5, fun: q => .35 + .65 * Math.sin(q * Math.PI), noi: .4, col: ink(a), seed: sp.seed + 4, dry: .3 });
  stroke(c.l, H.bot.slice(3, -3), { wid: 1.2, noi: .4, col: ink(a * .7), seed: sp.seed + 5, dry: .4 });
}

// a traveller waiting at the landing with a carrying pole on his shoulder, two bundles hanging from it
export function porter(c, x, y, s, seed, notan, { pole = true, robe = 'rgba(196,188,170,.95)', staff = false } = {}) {
  if (notan) return;
  const neck = [x + 1 * s, y - 25 * s];
  const robeP = poly(smooth([[neck[0] - 3 * s, neck[1] + 2 * s], [x - 5 * s, y - 13 * s], [x - 7 * s, y - 2 * s], [x, y], [x + 7 * s, y - 2 * s], [x + 5 * s, y - 14 * s], [neck[0] + 3 * s, neck[1] + 2 * s]], 4));
  c.w.save(); c.w.fillStyle = robe; c.w.fill(robeP); c.w.restore();
  c.d.save(); c.d.fillStyle = grey(.05); c.d.fill(robeP); c.d.restore();
  const line = (pts, w, al, sd) => stroke(c.l, smooth(pts, 4), { wid: w * s, fun: t => .35 + .65 * Math.sin(t * Math.PI), noi: .5, col: ink(al), seed: seed + sd, tip: .6, dry: .4 });
  line([[neck[0] - 3 * s, neck[1] + 2 * s], [x - 5 * s, y - 13 * s], [x - 7 * s, y - 2 * s]], 1.5, .85, 1);
  line([[neck[0] + 3 * s, neck[1] + 2 * s], [x + 5 * s, y - 14 * s], [x + 7 * s, y - 2 * s]], 1.2, .65, 2);
  line([[x - 6 * s, y - 2 * s], [x, y - .5 * s], [x + 6 * s, y - 2 * s]], .9, .5, 3);
  line([[neck[0] - 2 * s, neck[1] + 5 * s], [x - 3 * s, y - 15 * s], [x + 1 * s, y - 13 * s]], 1, .55, 11);      // the arm folded in the sleeve
  if (staff) stroke(c.l, [[x + 8 * s, y - 30 * s], [x + 10 * s, y + 2 * s]], { wid: 1.2 * s, noi: .2, col: ink(.75), seed: seed + 12 });
  if (pole) {
  // the pole across the shoulder, bowed by the loads; the loads as two soft dark bundles on cords
  const L = [neck[0] - 18 * s, neck[1] + 7 * s], R = [neck[0] + 18 * s, neck[1] + 6 * s];
  stroke(c.l, quad(L, [neck[0], neck[1] + 1 * s], R, 8), { wid: 1.2 * s, noi: .2, col: ink(.85), seed: seed + 4 });
  for (const [px, py, k] of [[...L, 0], [...R, 1]]) {
    stroke(c.l, [[px, py], [px + .5 * s, py + 7 * s]], { wid: .6 * s, noi: .2, col: ink(.6), seed: seed + 5 + k });
    const b = poly(smooth([[px - 4 * s, py + 7 * s], [px + 4.5 * s, py + 7 * s], [px + 5 * s, py + 13 * s], [px - 4.5 * s, py + 13 * s], [px - 4 * s, py + 7 * s]], 3));
    glaze(c, b, '90,80,64', .7, .5); stroke(c.l, [[px - 4.5 * s, py + 13 * s], [px + 5 * s, py + 13 * s]], { wid: 1 * s, noi: .4, col: ink(.6), seed: seed + 8 + k });
  }
  }
  const hp = poly([[neck[0] - 8 * s, neck[1] - 1 * s], [neck[0] - .5 * s, neck[1] - 8 * s], [neck[0] + 1 * s, neck[1] - 8.2 * s], [neck[0] + 8 * s, neck[1] - 1.5 * s], [neck[0], neck[1] + .5 * s]]);
  c.l.save(); c.l.fillStyle = ink(.78); c.l.fill(hp); c.l.restore();
  stroke(c.l, [[x - 2 * s, y - 1 * s], [x - 3 * s, y + 2 * s]], { wid: 1.3 * s, noi: .3, col: ink(.7), seed: seed + 9 });
  stroke(c.l, [[x + 3 * s, y - 1 * s], [x + 4 * s, y + 2 * s]], { wid: 1.3 * s, noi: .3, col: ink(.7), seed: seed + 10 });
}
