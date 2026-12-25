// Near boulders as Ma Yuan cut them (大斧劈皴), from the scroll seen at full size: hewn planes with sharp corners;
// each plane a run of side-brush chops that land on the ridge it hangs from and drag down its fall; lit planes
// left as silk between the streaks, the shadow planes dark from the ridge down; thick wet contours on the upper
// ridges only; clefts nearly black; moss in clusters; the base never outlined, sunk in grass.
import { rng } from '../../../kit/brush/brush.js';
import { stroke, noise, quad, div } from '../../../kit/brush/ink.js';
import { brushShade, slab, wedge, planeStrokes, wedgeStrokes, ridge, faceWash, mossDots, upperEdges } from '../../../kit/brush/rock.js';
import { LOOK } from './looks.js';
import { feathered } from '../../../kit/brush/feather.js';
import { figLine } from '../../../kit/brush/figure.js';
import { poly, glaze, occlude, grey } from './layers.js';

// a hewn edge: each straight facet keeps its corners and gets small steps and dents between them
function hewn(pts, seed, amp) {
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[i + 1], l = Math.hypot(bx - ax, by - ay) || 1;
    const n = Math.max(1, Math.round(l / 16)), nx = -(by - ay) / l, ny = (bx - ax) / l;
    out.push([ax, ay]);
    for (let k = 1; k < n; k++) {
      const t = k / n, d = (noise(i * 3.1 + t * l * .07, seed) - .5) * 2 * amp;
      out.push([ax + (bx - ax) * t + nx * d, ay + (by - ay) * t + ny * d]);
    }
  }
  out.push(pts[pts.length - 1]);
  return out;
}

// spec: { outline (closed, first = last), faces: [{ poly, dir, tone, chop: [len, wid], rows?, density?, side? }],
//         breaks: [polyline] internal ridges, clefts: [poly], depth, seed, base (y of the foot), ridge (width) }
const INK = '24,19,14';

export function axeRock(c, sp, notan) {
  const r = rng(sp.seed);
  const outline = hewn(sp.outline, sp.seed, 1.4), P = poly(outline);
  occlude(c, P, sp.depth);
  if (notan) { for (const f of sp.faces) glaze(c, poly(f.poly), '60,52,44', .2 + .7 * f.tone, 0); return; }
  glaze(c, P, '220,208,186', .4, .2);                                  // the rock's own body: barely off the silk
  // a light under-tone plane by plane; the ink does the modelling
  c.w.save(); c.w.globalCompositeOperation = 'multiply'; c.w.clip(P);
  for (const f of sp.faces) faceWash(c.w, f, '120,104,82', .06 + .4 * Math.pow(f.tone, 1.5), .02 + .2 * Math.pow(f.tone, 1.5));
  c.w.restore();
  c.wet.save(); c.wet.clip(P); c.wet.fillStyle = grey(.22); c.wet.fill(P); c.wet.restore();
  // dark planes are BUILT of broad strokes (a lip of silk left under the ridge); lit planes get rows of axe chops
  const slabLook = { ...LOOK.plane }, wedgeLook = { ...LOOK.wedge };
  // every plane is BUILT of broad sweeps from the edge it hangs from: a dark one covered (one wet mass), a paler one
  // with silk left between them and shorter reach; planes that are not dark also get rows of axe chops
  for (const f of sp.faces) {
    const FP = poly(f.poly), t = f.tone;
    const sweeps = t < .12 ? [] : planeStrokes(r, f, { wid: f.chop[1] * (t < .5 ? 1.3 : 1), lip: f.lip ?? 4, alpha: .12 + .78 * t,
      cover: Math.min(1, .35 + t), reach: .55 + .45 * t });
    // a fold inside the plane (f.folds): a second, paler run of sweeps hangs from it (one row from the ridge only
    // left the foot of a big plane empty)
    const soft = (f.folds || []).flatMap(fold => planeStrokes(r, { ...f, from: [fold] }, { wid: f.chop[1] * 1.2, lip: 2, alpha: .1 + .6 * t, cover: .55, reach: .6 }));
    const chops = t > .25 ? [] : wedgeStrokes(r, f, { wid: f.chop[1] * .6, lip: f.lip ?? 4, rows: f.rows ?? 2, density: f.density ?? .7, alpha: .6 + .35 * t });
    feathered(c.l, .35, o => {
      o.clip(P); o.clip(FP);
      for (const s of sweeps) slab(o, s, { rgb: INK, shade: brushShade({ ...slabLook, seed: s.seed % 97 }) });
      for (const s of soft) slab(o, { ...s, cut: null }, { rgb: INK, shade: brushShade({ ...slabLook, fadeIn: .3, seed: s.seed % 97 }) });
      for (const s of chops) wedge(o, s, { rgb: INK, shade: brushShade({ ...wedgeLook, seed: s.seed % 97 }) });
    });
  }
  // clefts: the darkest ink in the picture
  feathered(c.l, .8, o => { for (const cl of sp.clefts || []) { o.fillStyle = 'rgba(20,16,12,.9)'; o.fill(poly(cl)); } });
  // cracks: a cleft is not a slot with parallel sides — a dark wedge that opens at the ridge, runs down crooked and
  // closes to nothing (figure.js line with a pressed head and a long tail)
  feathered(c.l, .5, o => { o.clip(P); for (const k of sp.cracks || []) figLine(o, k.pts, { w: k.w, alpha: .92, rgb: '20,16,12', press: 1.4, tail: 'taper', head: 1, seed: sp.seed + k.pts.length }); });
  // ridges: the silhouette's top and sides (not its foot, not where the frame crops it) and the plane breaks
  const upper = upperEdges(outline.slice(0, -1), Math.PI / 2, .45)
    .flatMap(run => { const parts = [[]]; for (const p of run) { if (p[1] > sp.base - 26 || p[0] < 3 || p[0] > 637) { if (parts[parts.length - 1].length) parts.push([]); } else parts[parts.length - 1].push(p); } return parts.filter(q => q.length > 1); });
  const W = sp.ridge ?? 3.5, rl = { rgb: INK, shade: brushShade(LOOK.ridge), run: 80, gap: .15 };
  feathered(c.l, .3, o => {
    for (const run of upper) ridge(o, r, run, { ...rl, wid: W, alpha: .88 });
    for (const b of sp.breaks || []) ridge(o, r, b, { ...rl, wid: W * .8, alpha: .8 });
  });
  mossDots(c.l, r, upper.flat(), { n: sp.moss ?? 7, size: 2.1, alpha: .88, rgb: '18,16,10' });
  // the foot: a dark wet touch where it meets the ground, grass over it
  const foot = outline.filter(p => p[1] > sp.base - 30).sort((p, q) => p[0] - q[0]);
  if (foot.length > 1) stroke(c.l, div(foot, 4), { wid: 6, noi: .6, col: 'rgba(30,26,18,.5)', seed: sp.seed + 50, dry: .5 });
  for (let i = 0; i < (sp.grass ?? 20) && foot.length > 1; i++) {
    const k = Math.floor(r() * (foot.length - 1)), x = foot[k][0] + (foot[k + 1][0] - foot[k][0]) * r(), y = sp.base + (r() - .4) * 10;
    for (let b = 0; b < 3; b++) {
      const a = -Math.PI / 2 + (r() - .5) * 1.1, l = 8 + r() * 16;
      stroke(c.l, quad([x + b * 3, y], [x + b * 3 + Math.cos(a) * l * .5 + 2, y + Math.sin(a) * l * .5], [x + b * 3 + Math.cos(a) * l, y + Math.sin(a) * l], 6), { wid: 1.6 + r(), fun: t => 1 - t * .9, noi: .3, col: `rgba(24,26,16,${.55 + r() * .35})`, seed: sp.seed + 1000 + i * 3 + b });
    }
  }
}
