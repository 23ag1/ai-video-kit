// The willow (垂柳), built the way procedural trees and painted willows are actually made (references/technique-sources.md):
//  - the crown ENVELOPE comes first: a dome where the limbs arch, and under it curtains of whips falling to a
//    ragged hem. Branches are grown INTO the dome (kit/brush/crown.js), so the silhouette is a tree — a literal
//    copy of Ma Yuan's sparse pollard (3 wands + one arm) read as "a stick with three hairs"
//  - wood: a short gnarled trunk that SPLITS into limbs as thick as itself (pipe model: the limbs' cross-sections
//    add up to the trunk's — thin sticks out of a fat trunk read as 'a stump with sticks'), starting inside it,
//    rising and arching over, thinner branches whose ends droop; written by local width: thick wood like the
//    trunk (contour + pale belly), melting into a dark single stroke where it is thin; all ONE ink body written with contour + pale belly (kit/brush/field.js), knots as dots
//  - whips hang from the outer branches in CLUMPS (whole groups kept or dropped, so paper shows between clumps);
//    each whip leaves along its branch, carries over and falls (strandCurve), with small leaf ticks (挑叶)
//  - mass: under every clump a pale wash, darkest where the whips leave the branch and fading to the hem (渲染) —
//    fine strokes alone never read as a mass
//  - layering (as in a painted maple: back tier, wood, front tier): back clumps pale under the wood, then the
//    wood, then front clumps darker over it, so the limbs disappear into the curtain
import { rng, smooth } from '../../../kit/brush/brush.js';
import { stroke, blob, div, noise } from '../../../kit/brush/ink.js';
import { fieldBody, inkShade } from '../../../kit/brush/field.js';
import { chainShape, strandCurve, arcLens, barkMarks } from '../../../kit/brush/tree.js';
import { growCrown, keepClumps } from '../../../kit/brush/crown.js';
import { grey, depthLine, occlude, glaze } from './layers.js';

const D2R = Math.PI / 180;

// a chain from explicit points, width falling with `hold`
function chain(pts, w0, hold, depth, wEnd = .5) {
  const P = div(pts, 6), S = arcLens(P), L = S[S.length - 1] || 1;
  return { P, S, L, depth, W: S.map(s => Math.max(wEnd, w0 * Math.pow(1 - s / L, hold))) };
}

// a grown segment as a chain: subdivided, its widths interpolated along the same pieces
function segChain(s, k = 5) {
  const P = div(s.P, k), S = arcLens(P);
  // pressure along the stroke: willow wood swells at the buds and pinches between them (no wire of even width)
  const W = P.map((_, j) => { const i = Math.min(s.W.length - 2, Math.floor(j / k)), f = j / k - i; return (s.W[i] + (s.W[i + 1] - s.W[i]) * f) * (.75 + .5 * noise(S[j] * .09, s.depth * 7 + s.P[0][0])); });
  return { P, S, L: S[S.length - 1] || 1, W, depth: s.depth, s0: s.s0 };
}

export function willowTree(c, sp, notan) {
  const r = rng(sp.seed);
  const wood = [];
  // 1. the trunk, gnarled: the width swells and pinches, widest at the foot and the head
  const tr = chain(smooth(sp.trunk, 2), sp.w0, 0, 0);
  tr.W = tr.S.map(s => { const u = s / tr.L; return sp.w0 * (1.2 - .35 * u) * (.85 + .3 * noise(s * .05, sp.seed)); });
  wood.push(tr);
  const [hx, hy] = sp.trunk[sp.trunk.length - 1];
  // 2. the head: a knuckle of fused lumps where the limbs leave
  sp.head.forEach(([dx, dy, w]) => wood.push(chain([[hx, hy + 6], [hx + dx * .5, hy + dy * .5 + 3], [hx + dx, hy + dy]], w, .35, 0, w * .55)));
  // 3. limbs and branches, grown into the dome
  const gr = rng(sp.seed + 10);
  const grownTips = growCrown({ r: gr, base: [hx, hy - 4], crown: sp.dome, w: sp.limbW, limbs: sp.limbs.map(([a, l, w, x, y]) => [a * D2R, l, w, x, y]),
    maxDepth: 3, kink: .45, spread: .55, sideShoots: .3, pull: .45, droop: .3, stiffness: 3, minLen: 12, taper: .45 });
  const { segs } = grownTips;
  const grown = segs.map(s => segChain(s));
  // a collar: a limb flares into the trunk over its first ~18 units (no narrow neck at the fork)
  grown.forEach(ch => { if (ch.depth === 1) ch.W = ch.W.map((w, j) => w * (1 + .55 * Math.max(0, 1 - ch.S[j] / 18))); });
  const all = [...wood, ...grown];
  const body = new Path2D();
  all.forEach(ch => body.addPath(chainShape(ch, r, ch.depth > 1 ? .04 : .08)));
  if (notan) { glaze(c, body, '40,34,28', .9, 0); return; }

  // 4. whips: a clump hangs from the outer stretch of every limb and branch — a bundle sharing its direction and its
  // length (clumps differ: no common hem line). Whole clumps are kept or reduced to one lone whip, so paper
  // shows between them
  const groups = [];
  segs.forEach(s => {                                                 // runs of 4 buds along the outer part of each stroke
    const P = s.P, k0 = Math.max(1, Math.floor(P.length * .35));
    for (let k = k0; k < P.length; k += 4) groups.push(P.slice(k, k + 4).map((p, j) => ({ x: p[0], y: p[1], a: Math.atan2(p[1] - P[k + j - 1][1], p[0] - P[k + j - 1][0]) })));
  });
  const sites = keepClumps(rng(sp.seed + 20), groups, sp.keep);
  const hem = x => sp.hem + (noise(x * .02, sp.seed) - .5) * 50;
  const clumps = new Map();
  sites.forEach((s, i) => {
    const rr = rng(sp.seed + 500 + i * 13);
    if (!clumps.has(s.g)) clumps.set(s.g, { back: rr() < sp.backShare, len: .3 + rr() * .7, drift: sp.wind * (.4 + rr()) + (rr() - .5) * 12, whips: [] });
    const cl = clumps.get(s.g), n = 2 + Math.floor(rr() * sp.perSite);
    for (let k = 0; k < n; k++) {
      const L = Math.max(16, (hem(s.x) - s.y) * cl.len * (.55 + rr() * .5));
      // a whip leaves sideways, hardly up: from an upward twig a long rising start read as a dark spike
      const a = s.a + (rr() - .5) * .5, la = Math.atan2(Math.max(-.25, Math.sin(a)), Math.cos(a));
      cl.whips.push(smooth(strandCurve(s.x, s.y, la, 5 + rr() * 12, L, cl.drift + (rr() - .5) * 6), 2));
    }
  });
  const tiers = [...clumps.entries()];
  const paintTier = back => tiers.filter(([, cl]) => cl.back === back).forEach(([g, cl]) => {
    clumpWash(c, cl.whips, back ? .1 : .2);
    cl.whips.forEach((pts, k) => whip(c, pts, back ? .45 : 1, sp.seed + 600 + g * 31 + k * 7));
  });
  paintTier(true);                                                     // behind the wood

  // 5. the wood: paper under it (it hides the back clumps), a pale wet mid-tone, then ONE ink field body
  occlude(c, body, .08);
  c.w.save(); c.w.globalCompositeOperation = 'multiply'; c.w.fillStyle = 'rgba(92,80,62,.5)';
  c.w.fill(body);                                                     // under ALL the wood: a step in tone at a fork reads as a seam
  c.w.restore();
  c.wet.save(); c.wet.globalCompositeOperation = 'lighten'; c.wet.fillStyle = grey(.55); c.wet.fill(body); c.wet.restore();
  const woodInk = inkShade({ body: .5, edge: 1, rimWidth: 1.6, tipSide: .9, dryFrom: .1, dryness: .4, streak: 70, hairs: 9, fade: .1, rough: .12, seed: sp.seed + 200 });
  const thinInk = inkShade({ body: .8, edge: .3, rimWidth: .6, tipSide: 0, dryFrom: .5, dryness: .4, streak: 40, hairs: 5, fade: .25, rough: .05, seed: sp.seed + 210 });
  all.forEach((ch, k) => { ch.seed = k * 17; });
  // the style changes with the path length from the trunk (continuous through every fork; by width it jumped at
  // forks and the stroke looked broken): written like the trunk near it, a dark single stroke from ~90 units out
  fieldBody(c.l, all, { rgb: '20,16,12', opacity: .92, shade: (d, u, v, s, ch, D) => {
    const t = ch.s0 === undefined ? 0 : Math.min(1, (ch.s0 + s) / 90), k = 1 - t * t * (3 - 2 * t);
    return woodInk(d, u, v, s, ch, D) * k + thinInk(d, u, v, s, ch, D) * (1 - k);
  } });
  // the trunk's shadow side modelled with a drier, darker second stroke (ink over ink, 皴擦)
  const n = tr.P.length, side = tr.P.map((p, i) => {
    const q = tr.P[Math.min(n - 1, i + 1)], o = tr.P[Math.max(0, i - 1)], a = Math.atan2(q[1] - o[1], q[0] - o[0]);
    return [p[0] - Math.sin(a) * tr.W[i] * .24, p[1] + Math.cos(a) * tr.W[i] * .24];
  });
  fieldBody(c.l, [{ P: side, W: tr.W.map(w => w * .34), seed: 400 }], { rgb: '14,11,8', opacity: .5,
    shade: inkShade({ body: .9, edge: .1, rimWidth: .5, tipSide: 0, dryFrom: 0, dryness: .8, streak: 60, hairs: 7, fade: .3, rough: .15, seed: sp.seed + 220 }) });
  // bark: lens marks along the thick wood (trunk and the thick part of the limbs)
  const br = rng(sp.seed + 250);
  all.forEach((ch, j) => barkMarks(ch, br, { every: 4, minW: 9, alpha: [.4, .75] }, (x, y, len, wid, ang, al, i) => blob(c.l, x, y, { len, wid, ang, col: `rgba(18,14,10,${al})`, noi: .5, seed: sp.seed + 2000 + j * 97 + i })));
  sp.knots.forEach(([x, y, s], i) => blob(c.l, x, y, { len: s, wid: s * .75, ang: r() * 3, col: `rgba(14,11,8,${.7 + r() * .25})`, noi: .5, seed: sp.seed + 300 + i }));

  paintTier(false);                                                    // in front of the wood

  // 6. the base half hidden in the bank: a soft wet ground shadow and grass over the foot
  const [bx, by] = sp.trunk[0], gg = rng(sp.seed + 900);
  c.w.save(); c.w.globalCompositeOperation = 'multiply'; c.w.filter = `blur(${4 * c.S}px)`; c.w.fillStyle = 'rgba(70,60,46,.4)';
  c.w.beginPath(); c.w.ellipse(bx - 4, by + 3, 46, 8, 0, 0, 6.283); c.w.fill(); c.w.restore();
  for (let i = 0; i < 16; i++) {
    const x = bx - 40 + gg() * 70, y = by + 2 + gg() * 6, h = 8 + gg() * 16, lean = (gg() - .5) * 8;
    stroke(c.l, smooth([[x, y], [x + lean * .4, y - h * .55], [x + lean, y - h]], 3), { wid: .9 + gg() * .8, fun: t => 1 - t * .9, noi: .3, col: `rgba(22,18,14,${.55 + gg() * .3})`, seed: sp.seed + 910 + i, tip: .3, dry: .3 });
  }
}

// the mass of one clump: a pale wet wash along its whips, darkest at the top (where they leave the branch)
function clumpWash(c, whips, a0) {
  let y0 = 1e9, y1 = -1e9;
  whips.forEach(p => p.forEach(([, y]) => { y0 = Math.min(y0, y); y1 = Math.max(y1, y); }));
  const path = new Path2D();
  whips.forEach(p => p.forEach(([x, y], i) => (i ? path.lineTo(x, y) : path.moveTo(x, y))));
  const g = c.w.createLinearGradient(0, y0, 0, y1 + 1);
  g.addColorStop(0, `rgba(74,64,50,${a0 * .4})`); g.addColorStop(.2, `rgba(74,64,50,${a0})`); g.addColorStop(.5, `rgba(74,64,50,${a0 * .5})`); g.addColorStop(1, 'rgba(74,64,50,0)');
  for (const [ctx, style, op] of [[c.w, g, 'multiply'], [c.wet, grey(.45), 'lighten']]) {
    ctx.save(); ctx.globalCompositeOperation = op; ctx.filter = `blur(${5 * c.S}px)`;
    ctx.strokeStyle = style; ctx.lineWidth = 10; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    ctx.stroke(path); ctx.restore();
  }
}

// one whip: a fine stroke fading toward its tip, with small slanted leaf ticks on alternating sides, denser and
// darker near the top
function whip(c, pts, tone, seed) {
  const rr = rng(seed);
  depthLine(c, pts, 1.5, .08);
  const al = tone * (.3 + rr() * .3);
  stroke(c.l, pts, { wid: .45 + rr() * .3, fun: t => 1 - t * .8, noi: .25, col: `rgba(30,26,20,${al})`, seed: seed + 30, tip: .3, dry: .3 });
  const S = arcLens(pts), total = S[S.length - 1];
  let side = rr() < .5 ? 1 : -1;
  for (let s = 7 + rr() * 4; s < total * .7; s += 4 + rr() * 5 + s / total * 14) {
    const i = Math.min(pts.length - 2, S.findIndex(v => v >= s)), p0 = pts[Math.max(0, i - 1)], p1 = pts[i + 1];
    // a willow leaf hangs close along the whip; leaves grow from small at the twig to full a third of the way down
    // and shrink toward the end (big dark leaves at the very top made every clump end in a dark spike)
    const dir = Math.atan2(p1[1] - p0[1], p1[0] - p0[0]), t = s / total, ang = dir + (side = -side) * (.25 + rr() * .25);
    const size = Math.sin(Math.PI * Math.min(1, .15 + t * 1.2));
    blob(c.l, pts[i][0] + Math.cos(ang) * 2, pts[i][1] + Math.sin(ang) * 2, { len: 2.5 + (3 + rr() * 2.5) * size, wid: .9 + (.5 + rr() * .5) * size, ang, col: `rgba(28,24,18,${al * (.6 + .6 * size)})`, noi: .4, seed: seed + 200 + Math.round(s * 7) });
  }
}
