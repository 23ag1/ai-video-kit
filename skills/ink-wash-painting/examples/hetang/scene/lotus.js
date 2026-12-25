// Lotus in the 写意 manner, as Bada Shanren and the Shanghai masters paint it on raw paper (Met 49143 read at full
// size): every mass is a few WET strokes of a loaded brush, never an outline filled in.
//  - the brush carries pale ink in its belly and dark at its tip: one stroke holds several tones (墨分五色), darker
//    where it lands and along its tip side, paler toward the heel, opening into dry streaks (飞白) as it empties
//  - a leaf seen from above is laid in sectors: each stroke lands on the rim (the dark, wavy edge), drags in toward
//    the hub and lifts before reaching it; between two sectors the paper often shows (a white seam), where two
//    overlap the ink is darker; the hub stays light
//  - veins go in while the leaf is still damp: dark, thick at the hub, thinning out toward the rim, a little soft
//  - a stem is one long mid-grey line of a centred brush, bent a little, with dark thorn dots along it
import { fieldBody } from '../../../kit/brush/field.js';
import { brushShade } from '../../../kit/brush/rock.js';
import { feathered } from '../../../kit/brush/feather.js';
import { figLine } from '../../../kit/brush/figure.js';
import { noise } from '../../../kit/brush/ink.js';
import { rng } from '../../../kit/brush/brush.js';
import { grey } from './layers.js';

const TAU = Math.PI * 2;

// the loaded wet brush: streaky, dark where it lands and on its tip side, empties into dry hairs
export const WET = { body: .94, streakTone: .38, hairs: 22, streak: 70, tipSide: .7, heel: .5, edge: .3, rimWidth: 3,
  dryFrom: .55, dryness: .75, fade: .5, rough: .55, seed: 5, lift: .25 };

// a stroke that LANDS: the brush is set down at P[0] across the way it travels, so its head is cut straight (a round
// cap the size of a wide side brush bulged out behind every landing), then it runs on and lifts off at the end
export function landed(g, P, W, opts) {
  const [x0, y0] = P[0], [x1, y1] = P[1], l = Math.hypot(x1 - x0, y1 - y0) || 1, ux = (x1 - x0) / l, uy = (y1 - y0) / l;
  const ca = Math.atan2(uy, ux) + (opts.cut ?? 0), cx = Math.cos(ca), cy = Math.sin(ca), back = W[0];
  const Q = [[x0 - ux * back, y0 - uy * back], ...P], V = [W[0], ...W], R = 4 * (back + W.reduce((a, b) => Math.max(a, b), 0)) + 400;
  const keep = new Path2D();
  keep.moveTo(x0 - cy * R, y0 + cx * R); keep.lineTo(x0 - cy * R + cx * R, y0 + cx * R + cy * R);
  keep.lineTo(x0 + cy * R + cx * R, y0 - cx * R + cy * R); keep.lineTo(x0 + cy * R, y0 - cx * R); keep.closePath();
  g.save(); g.clip(keep);
  fieldBody(g, [{ P: Q, W: V, seed: opts.seed }], { rgb: opts.rgb, opacity: opts.alpha, shade: opts.shade, chunkWidths: 3, rough: opts.rough ?? .5 });
  g.restore();
}

// lf: { x, y (hub), rx, ry (half axes: ry < rx tilts it away), rot, n (sector strokes), tone, wet, rgb, depth,
// near (angle of the rim nearest the viewer: that half is laid darker), seed }
// The leaf laid in SECTORS: each stroke lands on the rim (dark, its hair streaks running in like veins), drags in
// toward the hub and lifts before it; the strokes are uneven in width and tone, a little off the radius, and leave
// one or two seams of paper. The rim is ragged (the brush's landing), the middle one pale wet wash, veins last
export function leafTop(c, r, lf) {
  const { x, y, rx, ry, rot = 0, n = 6, tone = 1, wet = .6, rgb = '30,30,27', depth = .1, seed = 1, near = Math.PI / 2 } = lf;
  const cr = Math.cos(rot), sr = Math.sin(rot);
  // a wavy rim: slow lobes, scallops, and a fine ragged edge
  const R = th => 1 + .12 * (noise(th * 1.1, seed) - .5) * 2 + .035 * Math.sin(th * 9 + seed + 2 * noise(th, seed + 3)) + .03 * (noise(th * 14, seed + 5) - .5) * 2;
  // the leaf is a shallow cup seen from the front: its hub sits toward the FAR rim (an umbrella's hub sits in the
  // middle of its ellipse), so the near half is wide and the far half short. rho 0 → the hub, 1 → the rim
  const hubV = -(lf.cup ?? .28) * ry * Math.sin(near);
  const hubU = -(lf.cup ?? .28) * rx * Math.cos(near) * .5;
  const at = (th, rho) => {
    const k = rho * R(th), u = rx * k * Math.cos(th) + (1 - rho) * hubU, v = ry * k * Math.sin(th) + (1 - rho) * hubV;
    return [x + u * cr - v * sr, y + u * sr + v * cr];
  };
  const sil = new Path2D();
  for (let k = 0; k <= 240; k++) { const p = at(k / 240 * TAU, 1); k ? sil.lineTo(...p) : sil.moveTo(...p); }
  sil.closePath();
  // the leaf hides the stem under it (it is seen from above), and is wet and near
  c.l.save(); c.l.globalCompositeOperation = 'destination-out'; c.l.fill(sil); c.l.restore();
  // wet, and the water runs a little past the strokes into the unsized paper (生宣): the diffusion then carries the
  // ink out into a fibrous fringe (洇). Wetness only inside the silhouette gave a wet-on-dry edge, sharp as a cut-out
  feathered(c.wet, 2.5, o => { o.fillStyle = grey(wet); o.fill(sil); o.strokeStyle = grey(Math.max(wet, .7)); o.lineWidth = 10; o.stroke(sil); }, 'lighten');   // the rim band soaked: there the ink creeps out
  c.d.save(); c.d.fillStyle = grey(depth); c.d.fill(sil); c.d.strokeStyle = grey(depth); c.d.lineWidth = 10; c.d.stroke(sil); c.d.restore();

  // the middle: one pale wet wash, darker toward the hub
  feathered(c.w, 1.5, o => {
    const [hx, hy] = at(0, 0), g = o.createRadialGradient(hx, hy, 2, hx, hy, rx * 1.05);
    g.addColorStop(0, `rgba(${rgb},${.32 * tone})`); g.addColorStop(1, `rgba(${rgb},${.2 * tone})`);   // the whole leaf is covered: bare paper inside the rim read as an outline drawing
    o.save(); o.clip(sil); o.translate(hx, hy); o.rotate(rot); o.scale(1, ry / rx); o.translate(-hx, -hy);
    o.fillStyle = g; o.beginPath(); o.arc(hx, hy, rx * 1.3, 0, TAU); o.fill(); o.restore();
  }, 'multiply');

  // the strokes, in two passes as a painter lays them (淡破浓 the other way round: 浓破淡):
  //  1. the pale wet pass: a big side brush, tip loaded a little darker than the belly, laid 10-14 times round the
  //     leaf, landing on the rim and dragging in toward the hub. NOT evenly spaced: the brush comes back next to the
  //     last stroke most of the time and overlaps it, now and then jumps and leaves a seam of paper; widths and
  //     lengths vary a lot (a big sweep, then two narrow ones). Hairs run along the stroke; it empties into dry hairs
  //     toward the middle (飞白)
  //  2. the dark pass, into the still-wet first one, only on the near (shadow) half: fewer, narrower, shorter
  //     strokes of dark ink that land on the rim and blur where they meet the wet pale (破墨)
  //  3. two or three nearly black accents on the rim of the shadow side
  const look = { ...WET, tipSide: .5, heel: .4, streakTone: .5, hairs: 11, streak: 150, fade: .5, dryFrom: .42, dryness: 1, lift: .3, rough: .6 };
  const angles = [];
  for (let a = r() * TAU, a0 = a; a < a0 + TAU - .25;) {
    angles.push(a);
    a += (TAU / (n * (lf.broad ? .95 : 1.8))) * (r() < .1 ? 1.5 + r() * .4 : .45 + r() * .7);        // mostly overlapping, now and then a seam
  }
  const lay = (o, list) => {
    for (const s of list) {
      const P = [], W = [];
      for (let k = 0; k <= 24; k++) {                                         // dense: a coarse polyline shifts the hairs at every joint (stairs)
        const t = k / 24, rho = 1.08 - t * (1.08 - s.end), a = s.a + s.skew * t;
        P.push(at(a, rho));
        W.push(Math.hypot(rx * Math.sin(a), ry * Math.cos(a)) * s.w * (1 - .45 * t));   // the rim tangent: narrower where foreshortened
      }
      fieldBody(o, [{ P, W, seed: s.seed }], { rgb: s.rgb, opacity: Math.min(1, s.al), shade: brushShade({ ...look, ...s.look, seed: s.seed % 97 }), chunkWidths: 4, rough: .6 });
    }
  };
  const pale = angles.map((a, i) => {
    const nearness = .5 + .5 * Math.cos(a - near), big = r() < .3;
    const bw = lf.broad ? (big ? 1 + r() * .35 : .62 + r() * .3) : (big ? .55 + r() * .2 : .3 + r() * .18);
    return { a, skew: (r() - .5) * (lf.broad ? .9 : .3), end: .04 + Math.pow(r(), 2) * .4, w: bw,
      al: (lf.broad ? .14 + .5 * nearness * nearness + r() * .15 : .3 + .3 * nearness + r() * .15) * tone, rgb, seed: seed * 31 + i * 7, look: r() < .35 ? {} : { dryFrom: .6, dryness: .5 } };
  });
  const dark = [];
  for (const a of angles) {
    const nearness = .5 + .5 * Math.cos(a - near);
    if (nearness > .35 && r() < .85) dark.push({ a: a + (r() - .5) * .15, skew: (r() - .5) * .25, end: .3 + r() * .4, w: .2 + r() * .16,
      al: (.6 + .4 * nearness) * tone, rgb: '18,18,16', seed: seed * 53 + dark.length * 11, look: { streakTone: .4, dryFrom: .35, lift: .4 } });
  }
  const black = dark.filter(() => r() < .4).slice(0, 4).map((s, i) => ({ ...s, a: s.a + .04, end: .62 + r() * .2, w: s.w * .7, al: 1, rgb: '10,10,9', seed: s.seed + 500 + i,
    look: { streakTone: .25, dryFrom: .5, dryness: .8 } }));
  // the pale pass is laid wet: its strokes merge (soft, few dry hairs); the dark pass half-wet; the blacks and the
  // veins dry and sharp on top. A leaf all at one sharpness is either out of focus or a sunburst of streaks
  const paleLook = lf.broad ? { streakTone: .1, hairs: 5, tipSide: .95, heel: .2, edge: .04, dryness: .3, rough: .3 } : { streakTone: .25, hairs: 7, dryness: .3, rough: .3 };
  feathered(c.w, 2.6, o => { o.save(); o.clip(sil); lay(o, pale.map(p => ({ ...p, look: { ...p.look, ...paleLook } }))); o.restore(); }, 'multiply');
  feathered(c.w, 1.3, o => { o.save(); o.clip(sil); lay(o, dark); o.restore(); }, 'multiply');      // into the wet: half soft
  backruns(c, sil, at, near, rx, lf.blooms ?? 0, rgb, tone, seed);
  for (let i = 0; i < (lf.blooms ?? 0) * 5; i++) r();   // the running sequence advances as it did when the backruns drew from it, so the rim and veins after them keep their places
  // the black accents go on LATER, on the dry leaf: crisp, on the ink layer, over the soft wet greys (干湿: the
  // contrast of a soft wet mass and a few sharp darks is what a wet leaf on raw paper looks like — Bada)
  if (!lf.far) feathered(c.l, .35, o => { o.save(); o.clip(sil); lay(o, black); o.restore(); });
  // the rim: where the loaded tip touched down, a darker ragged edge, broken here and there
  feathered(c.w, .8, o => {
    o.save(); o.clip(sil);
    for (let k = 0; k < 4; k++) {
      const a0 = near + (r() - .5) * 2.4 - .3, len = .25 + r() * .45, pts = [];
      for (let m = 0; m <= 10; m++) pts.push(at(a0 + len * m / 10, .985));
      figLine(o, pts, { w: 4.5 * Math.sqrt(rx / 150), alpha: .45 * tone, rgb, press: .3, tail: 'taper', head: .5, seed: seed * 7 + k });
    }
    o.restore();
  }, 'multiply');

  // veins, while the leaf is damp: few, quick, each its own curve; they start a little way out from the hub (the
  // hub is a knot, not a point they all meet in), break once or twice, and fade before the rim. Straight full-length
  // veins from one point made the leaf an umbrella
  // a far leaf (lf.far) has no veins, hub or blacks: at a distance they are lost in the wet, and with them it read as
  // a flat umbrella / a spider web on the water
  const veins = 5 + Math.floor(r() * 3);
  if (!lf.far) feathered(c.l, .6, o => {
    for (let i = 0; i < veins; i++) {
      const a0 = (i + (r() - .5) * .7) / veins * TAU, bend = (r() - .5) * .5, reach = .6 + r() * .3, r0 = .04 + r() * .05;
      const pts = [];
      for (let k = 0; k <= 10; k++) { const t = k / 10; pts.push(at(a0 + bend * t * t + (noise(t * 3, seed + i) - .5) * .06, r0 + (reach - r0) * t)); }
      const lead = i < 2, cut = r() < .5 ? 10 : 5 + Math.floor(r() * 4), al = (lead ? .5 + r() * .2 : .16 + r() * .16) * tone, w = (lead ? 2 + r() * .8 : 1 + r() * .8) * Math.sqrt(rx / 150);   // two lead veins, the rest half-lost in the wet
      figLine(o, pts.slice(0, cut + 1), { w, alpha: al, rgb: '20,20,18', press: .3, tail: 'taper', head: .8, seed: seed * 13 + i });
      if (cut < 10) figLine(o, pts.slice(cut + 1), { w: w * .8, alpha: al * .8, rgb: '20,20,18', press: .3, tail: 'taper', head: .4, seed: seed * 17 + i });
    }
    const [hx, hy] = at(0, 0);
    o.fillStyle = `rgba(20,20,18,${.75 * tone})`; o.beginPath(); o.ellipse(hx, hy, 4.2, 3, rot, 0, TAU); o.fill();
  });
  return { sil, at };
}

// a stem: a centred brush pulled up in two or three goes (a small joint where it was lifted and set down again),
// mid-grey and a little wet, darker along one edge; its thorns as short dark dots on both sides
// 水渍 backruns: clean water (or thin ink) dropped into a wash that is half dry pushes the pigment out ahead of it;
// the water front stops where the paper is drier and leaves the pigment there. So a backrun is a SHAPE with a FRONT:
// a paler middle (the pigment was carried away), a dark edge that is crisp on the outside (where the water stopped)
// and fades inward, and the front is a chain of small lobes (the cauliflower edge), not a smooth curve.
// A diffusion pass (any blur, however it is gated by wetness) cannot make this: blur spreads pigment both ways and
// has no front — it reads as a photograph out of focus. Paint the front.
// Placement is seeded from the leaf's own seed (not the scene's running r()), so the backruns stay where they are when
// anything painted before them changes; one per slice of the shadow half, so two never land on top of each other
// (two overlapping fronts merged into one pale cartoon cloud)
function backruns(c, sil, at, near, rx, count, rgb, tone, seed) {
  const r = rng(seed * 7919 + 101);
  for (let i = 0; i < count; i++) {
    const [bx, by] = at(near - .95 + 1.9 * (i + .2 + .6 * r()) / count, .55 + r() * .35), rad = rx * (.08 + r() * .08), sd = seed * 13 + i * 5;
    const ph = r() * TAU;
    // the front: slow wander, then lobes of uneven size (cauliflower), then a fine ragged edge
    const N = 200, pts = [];
    for (let k = 0; k < N; k++) {
      const a = k / N * TAU;
      const R = 1 + .3 * (noise(a * 1.3 + 3, sd) - .5) * 2 + .13 * Math.pow(Math.abs(Math.sin(a * 3.5 + ph + 1.5 * noise(a * 2, sd + 2))), .6) + .035 * (noise(a * 20, sd + 7) - .5) * 2;
      pts.push([bx + Math.cos(a) * rad * R * 1.25, by + Math.sin(a) * rad * R * .85]);
    }
    const shape = new Path2D(); pts.forEach((q, k) => (k ? shape.lineTo(...q) : shape.moveTo(...q))); shape.closePath();
    // the middle lifted toward the paper (the water carried the ink away)
    feathered(c.w, 2.5, o => { o.save(); o.clip(sil); o.fillStyle = `rgba(255,255,255,${.18 + r() * .1})`; o.fill(shape); o.restore(); }, 'screen');
    // the front: the pigment piled at the edge — bands stroked along the shape, clipped INSIDE it, so the outer edge
    // is sharp and the dark fades inward. The front is not a closed outline: where the water reached paper as wet as
    // itself it left none, so its strength wanders along the edge and drops out for a stretch (a closed even ring
    // reads as a drawn cell)
    feathered(c.w, .5, o => {
      o.save(); o.clip(sil); o.clip(shape); o.lineJoin = o.lineCap = 'round';
      for (let k = 0; k < N; k += 4) {
        const f = Math.max(0, (noise(k / N * 5, sd + 11) - .38) / .62);
        if (f < .03) continue;
        const seg = [pts[k], pts[(k + 2) % N], pts[(k + 4) % N], pts[(k + 5) % N]];
        for (const [lw, a] of [[1.6, .24], [4.5, .09], [9, .045]]) {
          o.strokeStyle = `rgba(${rgb},${a * f * tone})`; o.lineWidth = lw * 2;
          o.beginPath(); seg.forEach((q, j) => (j ? o.lineTo(...q) : o.moveTo(...q))); o.stroke();
        }
      }
      o.restore();
    }, 'multiply');
  }
}

export function stem(c, r, pts, { w = 5, tone = 1, seed = 1, thorns = 14 } = {}) {
  const A = [0];
  for (let i = 1; i < pts.length; i++) A.push(A[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const L = A[A.length - 1];
  const along = d => {
    let i = 0; while (i < pts.length - 2 && A[i + 1] < d) i++;
    const t = (d - A[i]) / ((A[i + 1] - A[i]) || 1), ux = pts[i + 1][0] - pts[i][0], uy = pts[i + 1][1] - pts[i][1], ul = Math.hypot(ux, uy) || 1;
    return { p: [pts[i][0] + ux * t, pts[i][1] + uy * t], u: [ux / ul, uy / ul] };
  };
  // the pulls: break the line at one or two points, each piece sampled densely
  const cuts = [0, ...(L > 300 ? [L * (.35 + r() * .1), L * (.68 + r() * .1)] : [L * (.5 + r() * .1)]), L];
  // 中锋: the stem is pulled with the brush upright — both edges alike, a round line, not a side-brush tube (one dark
  // edge, a pale middle: a pipe); a breath of dry hairs where each pull ends
  const look = { ...WET, tipSide: .2, heel: .2, edge: .15, streakTone: .25, hairs: 6, streak: 120, dryFrom: .78, dryness: .4, fade: .08, rough: .35, lift: .05 };
  feathered(c.w, .7, o => {
    for (let k = 0; k < cuts.length - 1; k++) {
      const P = [], W = [], a = cuts[k] + (k ? 1.5 : 0), b = cuts[k + 1];
      for (let d = a; d <= b; d += 6) { P.push(along(d).p); W.push(w * (1 - .15 * (d / L)) * (.92 + .16 * noise(d * .05, seed))); }
      if (P.length > 1) fieldBody(o, [{ P, W, seed: seed + k }], { rgb: '50,50,43', opacity: .8 * tone, shade: brushShade({ ...look, seed: (seed + k) % 97 }), chunkWidths: 6, rough: .35 });
    }
  }, 'multiply');
  c.wet.save(); c.wet.globalCompositeOperation = 'lighten'; c.wet.strokeStyle = grey(.25); c.wet.lineWidth = w; c.wet.beginPath(); pts.forEach((p, i) => (i ? c.wet.lineTo(...p) : c.wet.moveTo(...p))); c.wet.stroke(); c.wet.restore();
  for (let d = 12 + r() * 10; d < L - 10; d += L / thorns * (.6 + r() * .8)) {
    const { p: [x, y], u: [ux, uy] } = along(d), side = r() < .5 ? -1 : 1, nx = -uy * side, ny = ux * side;
    const px = x + nx * w * .45, py = y + ny * w * .45, s = .8 + w * .12;
    figLine(c.l, [[px, py], [px + (nx * 2.6 - ux * 1.4) * s, py + (ny * 2.6 - uy * 1.4) * s]], { w: 1.2 * s, alpha: .85 * tone, rgb: '20,20,18', press: .2, tail: 'taper', head: .6, seed: seed + Math.floor(d) });
  }
}

// a lotus bud, 没骨 in rouge (the only colour besides the seal): three petal strokes land at the tip — the rouge is
// deepest there — and run down the belly paler, the front petal over the two side ones; two hair lines of ink
// finish an edge. b: { x, y (base, where the stem enters), h (height), lean (rad), tone }
export function bud(c, r, b) {
  // 没骨 bud as it is painted: the brush is loaded pale pink in the belly and its tip dipped in deep rouge (胭脂), so
  // every stroke laid from the point of the bud down to its base runs deep crimson → pale. Two side petals and the
  // middle one, a hair of paper left between them; a few fine rouge lines on the shadow side only; the receptacle a
  // touch of dark green-grey where the stem swells into it. Little water: a wet bud melts into a pink cloud
  const { x, y, h, lean = 0, tone = 1, seed = 3 } = b;
  const cl = Math.cos(lean), sl = Math.sin(lean);
  // u across, v down (v = -1 at the tip); the tip bends a little to one side (a bud is never a symmetric drop) and
  // the left half is fuller than the right
  const bend = .08 + .06 * r();
  const P = (u, v) => { u = u * (u < 0 ? 1.08 : .93) + bend * v * v; return [x + (u * cl - v * sl) * h, y + (u * sl + v * cl) * h]; };
  // the silhouette: a peach — pointed tip, widest a third of the way up, narrowing into the stem
  const half = v => { const t = Math.min(1, Math.max(0, -v)); return .3 * Math.pow(t, .6) * Math.pow(1 - t, 1.1) / .331 + .05 * Math.pow(1 - t, 4); };
  const sil = new Path2D();
  for (let k = 0; k <= 40; k++) { const v = -k / 40; sil[k ? 'lineTo' : 'moveTo'](...P(-half(v), v)); }
  for (let k = 40; k >= 0; k--) { const v = -k / 40; sil.lineTo(...P(half(v), v)); }
  sil.closePath();
  const look = { ...WET, tipSide: .6, heel: .4, streakTone: .2, hairs: 12, streak: 60, dryFrom: .85, dryness: .2, fade: .3, rough: .35, lift: .2 };
  const petal = (o, side, w, rgb, a, from, to, sd) => {
    const Q = [], W = [];
    for (let k = 0; k <= 16; k++) {
      const t = k / 16, v = -1 + (from + (to - from) * t) * 1, u = side * half(v) * .52;
      Q.push(P(u, v)); W.push(Math.max(.02, half(v) * w) * h);
    }
    fieldBody(o, [{ P: Q, W, seed: sd }], { rgb, opacity: a * tone, shade: brushShade({ ...look, seed: sd % 97 }), chunkWidths: 4, rough: .35 });
  };
  c.l.save(); c.l.globalCompositeOperation = 'destination-out'; c.l.fill(sil); c.l.restore();
  c.wet.save(); c.wet.globalCompositeOperation = 'lighten'; c.wet.fillStyle = grey(.15); c.wet.fill(sil); c.wet.restore();
  c.d.save(); c.d.fillStyle = grey(.08); c.d.fill(sil); c.d.restore();
  // NOT clipped to the silhouette: the outer edge of each side stroke IS the contour, a brush edge. Clipped to a
  // smooth path the bud is a vector drop
  feathered(c.w, .5, o => {
    // the pale load: the side petals (the shadow one fuller, the lit one narrower and starting below the point),
    // then the middle one (narrower, it is the petal turned toward us); where they overlap the pink deepens
    petal(o, -1, 1.08, '232,182,190', .95, 0, 1, seed);
    petal(o, 1, .98, '238,194,202', .85, .05, 1, seed + 1);
    // the rouge tip of the same strokes: deep at the point, gone by the middle
    petal(o, -1, .92, '178,58,88', .8, 0, .5, seed + 3);
    petal(o, 1, .84, '186,70,98', .65, .05, .4, seed + 4);
  }, 'multiply');
  feathered(c.w, .5, o => { petal(o, .25, .5, '214,120,138', .55, .05, .8, seed + 2); petal(o, .25, .38, '170,52,80', .55, .02, .3, seed + 5); }, 'multiply');
  // lotus petals are ribbed: a few fine rouge veins run from the base toward the point, on the shadow petal and the
  // middle one only, each broken, fading at both ends (on every petal, evenly spaced, they make a striped melon)
  feathered(c.w, .3, o => {
    [[-1, .3, -.2, -.72], [-1, .62, -.12, -.8], [-1, .85, -.25, -.62], [1, .22, -.18, -.7]].forEach(([side, f, v0, v1], i) => {
      const pts = []; for (let k = 0; k <= 10; k++) { const v = v0 + (v1 - v0) * k / 10; pts.push(P(side * half(v) * f, v)); }
      figLine(o, pts, { w: .5, alpha: .38 * tone, rgb: '160,58,84', press: .2, tail: 'taper', head: .2, seed: seed + 30 + i });
    });
  }, 'multiply');
  // the receptacle: the stem swelling into the base of the bud, green-grey, darker on the shadow side
  feathered(c.w, .5, o => {
    const Q = [], W = [];
    for (let k = 0; k <= 8; k++) { const v = .1 - .26 * k / 8; Q.push(P(-.01, v)); W.push((.05 + .08 * Math.sin(Math.PI * k / 8 * .9)) * h); }
    fieldBody(o, [{ P: Q, W, seed: seed + 11 }], { rgb: '96,100,80', opacity: .55 * tone, shade: brushShade({ ...look, tipSide: .9, heel: .6, seed: (seed + 11) % 97 }), chunkWidths: 4, rough: .3 });
  }, 'multiply');
  // fine rouge lines on the shadow side, broken
  feathered(c.l, .35, o => {
    const edge = (side, v0, v1) => { const pts = []; for (let k = 0; k <= 8; k++) { const v = v0 + (v1 - v0) * k / 8; pts.push(P(side * half(v) * .97, v)); } return pts; };
    figLine(o, edge(-1, -.98, -.55), { w: 1.3, alpha: .9 * tone, rgb: '120,36,56', press: .5, tail: 'taper', head: .6, seed: seed + 7 });
    figLine(o, edge(-1, -.45, -.12), { w: 1, alpha: .7 * tone, rgb: '120,36,56', press: .3, tail: 'taper', head: .3, seed: seed + 8 });
    figLine(o, edge(1, -.93, -.72), { w: .8, alpha: .6 * tone, rgb: '120,36,56', press: .3, tail: 'taper', head: .3, seed: seed + 9 });
    // the edge of the outer petal where it wraps over the inner one: from near the tip down across the belly
    const fold = []; for (let k = 0; k <= 10; k++) { const v = -.9 + .72 * k / 10; fold.push(P(half(v) * (.1 + .45 * k / 10), v)); }
    figLine(o, fold.slice(0, 7), { w: 1, alpha: .7 * tone, rgb: '140,44,66', press: .3, tail: 'taper', head: .4, seed: seed + 10 });
  });
}

// a young leaf still rolled (卷叶): a spindle on its stem, the blade rolled in from both edges toward the midrib, so
// it is painted as TWO side strokes laid along it, each with its dark edge on the outside, a slit of paper left
// between them where the rolled edges meet; a few fine veins run across each half toward the tip, and the tip
// flares a little where it begins to open. P0 the base (on the stem), P1 the tip; w the widest width
export function rolledLeaf(c, r, { P0, P1, w = 26, bow = .12, tone = .6, depth = .3, seed = 9 } = {}) {
  const dx = P1[0] - P0[0], dy = P1[1] - P0[1], L = Math.hypot(dx, dy), ux = dx / L, uy = dy / L, nx = -uy, ny = ux;
  const at = (t, s) => {                                                    // t along 0..1, s across in widths
    const b = bow * L * Math.sin(Math.PI * t), half = w * .5 * Math.pow(Math.sin(Math.PI * Math.min(.99, Math.max(.015, t))), .55) * (1 - .2 * t);   // pointed at both ends
    return [P0[0] + ux * L * t + nx * (b + s * half), P0[1] + uy * L * t + ny * (b + s * half)];
  };
  const sil = new Path2D();
  for (let k = 0; k <= 40; k++) sil[k ? 'lineTo' : 'moveTo'](...at(k / 40, -1));
  for (let k = 40; k >= 0; k--) sil.lineTo(...at(k / 40, 1));
  sil.closePath();
  c.l.save(); c.l.globalCompositeOperation = 'destination-out'; c.l.fill(sil); c.l.restore();
  feathered(c.wet, 2, o => { o.fillStyle = grey(.12); o.fill(sil); o.strokeStyle = grey(.45); o.lineWidth = 5; o.stroke(sil); }, 'lighten');
  c.d.save(); c.d.fillStyle = grey(depth); c.d.fill(sil); c.d.restore();
  const look = { ...WET, body: .97, tipSide: 1, heel: .2, streakTone: .35, hairs: 9, streak: 90, dryFrom: .6, dryness: .8, fade: .15, rough: .5, lift: .25 };
  // the two halves: each a side stroke whose tip runs down the outer contour; the slit between them is paper
  feathered(c.w, .6, o => {
    o.save(); o.clip(sil);
    // the slit: the paler half is laid first and reaches a hair past the midrib; the dark half's inner edge wanders,
    // so the paper between them opens and closes along the leaf. A slit of fixed width between two ragged edges
    // broke into a row of white dashes (a zip)
    const inner = (side, t) => side > 0 ? -.03 : .03 + .17 * Math.max(0, noise(t * 2.2, seed + 4) - .42) / .58;
    for (const [side, a, sd] of [[1, .8, seed + 1], [-1, 1, seed]]) {
      const P = [], W = [];
      for (let k = 0; k <= 32; k++) {
        const t = k / 32, sl = inner(side, t), q = at(t, side * (.5 + sl * .5)), [x0, y0] = at(t, side), [x1, y1] = at(t, side * sl);
        P.push(q); W.push(Math.max(.6, Math.hypot(x1 - x0, y1 - y0) * 1.04));
      }
      fieldBody(o, [{ P, W, seed: sd }], { rgb: '40,40,36', opacity: a * tone, shade: brushShade({ ...look, tipSide: -side, rough: .25, seed: sd % 97 }), chunkWidths: 4, rough: .25 });
    }
    o.restore();
  }, 'multiply');
  // veins across each half, slanting toward the tip, and the opening lip at the tip
  feathered(c.l, .45, o => {
    for (let i = 0; i < 5; i++) {                                           // on the darker half only: veins on both read as a fishbone
      const side = -1, t0 = .2 + i / 5 * .6 + (r() - .5) * .06;
      figLine(o, [at(t0, side * .25), at(t0 + .06, side * .6), at(t0 + .13, side * .9)], { w: .8, alpha: .28 * tone, rgb: '30,30,26', press: .2, tail: 'taper', head: .2, seed: seed * 7 + i });
    }
    figLine(o, [at(.9, -.8), at(.97, -1.3), at(1, -1.6)], { w: 1.4, alpha: .6 * tone, rgb: '30,30,26', press: .4, tail: 'taper', head: .5, seed: seed * 7 + 20 });
    figLine(o, [at(.08, -1), at(.4, -1.02), at(.7, -1)], { w: 1.2, alpha: .45 * tone, rgb: '30,30,26', press: .3, tail: 'taper', head: .6, seed: seed * 7 + 21 });
  });
}

// a seed pod (莲蓬) on its stem, painted in a few strokes as the xieyi painters do. The receptacle is an inverted cone
// with CONVEX sides that round over a shoulder into its flat face (a spinning top seen at a tilt): a concave flare
// from a narrow neck read as a trumpet, a gramophone horn. The body: two side strokes from the face down into the
// stem, their own ragged edges the contour (clipped to a smooth silhouette they made a vector horn). The face: a pale
// wash whose edge is the wash's own, uneven, the near rim two pressed touches with a gap, the far rim nearly lost (a
// closed elliptic outline is a dish). The seeds: dabs of the tip, uneven in size and tone, some sunk soft into the
// wet face, a few on the rim breaking it, a ring now and then only as a broken hook (round dots = polka dots).
// at: { x, y (where the stem enters), h (base → face), ang (direction base → face, rad), open (face tilt, .2–.5),
//       tone, depth, seed }
export function seedPod(c, r, at) {
  const { x, y, h, ang, open = .35, tone = 1, depth = .15, seed = 5 } = at;
  burnOldPodDraws(r);
  const q = rng(seed * 7919 + 17);                                         // the pod's marks come from its own seed
  const ax = Math.cos(ang), ay = Math.sin(ang), nx = -ay, ny = ax;
  const R = h * .6, base = h * .075;
  const P = (u, v) => [x + ax * u * h + nx * v, y + ay * u * h + ny * v];
  // convex, and flat where the side meets the face (zero slope at t = 1, so the side runs into the face's end)
  const half = t => base + (R - base) * (1 - Math.pow(1 - Math.min(1, Math.max(0, t)), 1.6));
  const F = P(1, 0);
  // the face: an uneven oval across the axis, foreshortened along it
  const wob = th => 1 + .06 * (noise(th * 1.2 + 4, seed) - .5) * 2 + .02 * (noise(th * 6, seed + 1) - .5) * 2;
  const face = (th, k = 1) => {
    const w = wob(th) * k;
    return [F[0] + (nx * Math.cos(th) * R + ax * Math.sin(th) * R * open) * w, F[1] + (ny * Math.cos(th) * R + ay * Math.sin(th) * R * open) * w];
  };
  const sil = new Path2D();
  for (let k = 0; k <= 20; k++) sil[k ? 'lineTo' : 'moveTo'](...P(k / 20, -half(k / 20)));
  for (let k = 0; k <= 30; k++) sil.lineTo(...face(Math.PI + k / 30 * Math.PI));
  for (let k = 20; k >= 0; k--) sil.lineTo(...P(k / 20, half(k / 20)));
  sil.closePath();
  const faceP = new Path2D(); for (let k = 0; k <= 64; k++) faceP[k ? 'lineTo' : 'moveTo'](...face(k / 64 * TAU)); faceP.closePath();
  c.l.save(); c.l.globalCompositeOperation = 'destination-out'; c.l.fill(sil); c.l.fill(faceP); c.l.restore();
  c.d.save(); c.d.fillStyle = c.d.strokeStyle = grey(depth); c.d.lineWidth = 5; c.d.fill(sil); c.d.stroke(sil); c.d.fill(faceP); c.d.restore();
  c.wet.save(); c.wet.globalCompositeOperation = 'lighten'; c.wet.fillStyle = grey(.18); c.wet.fill(sil); c.wet.fillStyle = grey(.3); c.wet.fill(faceP); c.wet.restore();
  const look = { ...WET, body: .96, tipSide: .9, heel: .3, streakTone: .14, hairs: 6, streak: 40, dryFrom: .88, dryness: .35, fade: .1, rough: .45, lift: .2 };
  // the body strokes stop at the face: below its plane and outside it (the face is nearer; their round ends rose past
  // it as two lobes — a heart). Nothing else clips them: their outer edges are the pod's contour
  const under = g => {
    const far = 4 * h, cut = new Path2D(), out = new Path2D();
    [P(1, -far), P(1, far), P(-3, far), P(-3, -far)].forEach((p, k) => cut[k ? 'lineTo' : 'moveTo'](...p)); cut.closePath();
    g.clip(cut);
    [P(-3, -far), P(3, -far), P(3, far), P(-3, far)].forEach((p, k) => out[k ? 'lineTo' : 'moveTo'](...p)); out.closePath();
    out.addPath(faceP); g.clip(out, 'evenodd');
  };
  // the lit side a grey wash stroke; the shadow side real ink on the ink layer, loaded twice (washes alone never reach
  // a deep dark: a pale toy funnel)
  const side = (g, sd, sideS, cx, a, rgb, extra, wide = 1.06) => {
    g.save(); under(g);
    const Q = [], W = [];
    for (let k = 0; k <= 20; k++) { const t = 1 - k / 20; Q.push(P(t, sideS * half(t) * cx)); W.push(Math.max(.8, half(t) * wide)); }
    fieldBody(g, [{ P: Q, W, seed: sd }], { rgb, opacity: a * tone, shade: brushShade({ ...look, tipSide: -sideS * .9, ...extra, seed: sd % 97 }), chunkWidths: 4, rough: .55 });
    g.restore();
  };
  feathered(c.w, .6, o => side(o, seed + 1, 1, .42, .7, '40,42,35', { streakTone: .3, dryFrom: .6, dryness: .7 }, 1.2), 'multiply');   // wide into the middle: the two strokes overlap there (a seam of paper read as a crack)
  feathered(c.l, .5, o => { side(o, seed, -1, .4, .9, '14,14,12', { body: 1, streakTone: .4, hairs: 9, dryFrom: .7, dryness: .7 }, 1.15); side(o, seed + 40, -1, .5, .55, '14,14,12', { body: 1, streakTone: .35, dryFrom: .5, dryness: .9 }, .98); });   // hair streaks along the length: one flat black wedge read as cut paper
  // the neck: the stem swelling into the pod, one short pressed stroke over the joint (the body strokes lift as they
  // reach it and left the pod floating above the stem on a white gap)
  feathered(c.w, .5, o => {
    const Q = [], W = [];
    for (let k = 0; k <= 8; k++) { const t = -.14 + .42 * k / 8; Q.push(P(t, 0)); W.push((base * 1.5 + (half(Math.max(0, t)) - base) * .9) * (1 - .3 * k / 8)); }
    fieldBody(o, [{ P: Q, W, seed: seed + 9 }], { rgb: '48,50,42', opacity: .85 * tone, shade: brushShade({ ...look, dryFrom: .7, seed: (seed + 9) % 97 }), chunkWidths: 4, rough: .4 });
  }, 'multiply');
  // the face: a pale wash, darker at the near rim, fading toward the far rim (its edge lost into the paper there)
  feathered(c.w, 1.6, o => {
    const [n0, n1] = [P(1 - open * R / h, 0), P(1 + open * R / h, 0)], g = o.createLinearGradient(n0[0], n0[1], n1[0], n1[1]);
    g.addColorStop(0, `rgba(58,60,50,${.55 * tone})`); g.addColorStop(1, `rgba(58,60,50,${.2 * tone})`);
    o.fillStyle = g; o.fill(faceP);
  }, 'multiply');
  // the near rim: two pressed touches of the tip with a gap between; the far rim one faint fragment
  feathered(c.l, .45, o => {
    const arc = (a0, a1, k = .985) => { const pts = []; for (let m = 0; m <= 12; m++) pts.push(face(Math.PI * (a0 + (a1 - a0) * m / 12), k)); return pts; };
    const g0 = 1.42 + q() * .1;
    figLine(o, arc(1.04 + q() * .05, g0), { w: 3.4, alpha: .9 * tone, rgb: '20,20,18', press: .5, tail: 'taper', head: .7, seed: seed + 3 });
    figLine(o, arc(g0 + .07 + q() * .05, 1.95), { w: 2.6, alpha: .8 * tone, rgb: '20,20,18', press: .4, tail: 'taper', head: .5, seed: seed + 5 });
    const f0 = .12 + q() * .2;
    figLine(o, arc(f0, f0 + .22), { w: 1, alpha: .32 * tone, rgb: '30,30,26', press: .2, tail: 'taper', head: .3, seed: seed + 4 });
  });
  // the seeds
  const n = 8 + Math.floor(q() * 4), dabs = [];
  for (let i = 0; i < n; i++) {
    const th = i / n * TAU * 1.618 + q() * .7, rho = Math.min(.98, .18 + .82 * Math.sqrt(q()));
    dabs.push({ th, rho, s: R * (.065 + q() * .07), kind: q(), rot: (q() - .5) * .9, sq: 1 + (q() - .5) * .5, al: .55 + q() * .4, i });
  }
  const blob = (o, d, k, fill) => {
    const [sx, sy] = face(d.th, d.rho);
    o.save(); o.translate(sx, sy); o.rotate(ang + Math.PI / 2 + d.rot); o.scale(d.sq, open * 1.4 + .3);
    o.beginPath();
    for (let m = 0; m <= 14; m++) { const a = m / 14 * TAU, s = d.s * k * (1 + .28 * (noise(a * 1.5, seed + d.i * 3) - .5) * 2); m ? o.lineTo(Math.cos(a) * s, Math.sin(a) * s) : o.moveTo(Math.cos(a) * s, Math.sin(a) * s); }
    o.closePath(); fill(o); o.restore();
  };
  // every dab bleeds a little into the wet face (a soft grey halo); a third are only that, sunk in
  feathered(c.w, 1.5, o => { for (const d of dabs) blob(o, d, d.kind < .3 ? 1.3 : 1.45, g => { g.fillStyle = `rgba(30,30,26,${(d.kind < .3 ? .5 : .28) * d.al * tone})`; g.fill(); }); }, 'multiply');
  feathered(c.l, .6, o => {
    for (const d of dabs) {
      if (d.kind < .3) continue;
      if (d.kind < .37) {                                                     // the tip turned: a hook, not a ring
        const [sx, sy] = face(d.th, d.rho), a0 = q() * TAU;
        o.save(); o.translate(sx, sy); o.rotate(ang + Math.PI / 2 + d.rot); o.scale(d.sq, open * 1.4 + .3);
        o.strokeStyle = `rgba(20,20,18,${.75 * tone})`; o.lineWidth = d.s * .6; o.lineCap = 'round';
        o.beginPath(); o.arc(0, 0, d.s * .7, a0, a0 + 2.4); o.stroke(); o.restore();   // a short arc: a longer one curled into an @
      } else blob(o, d, 1, g => { g.fillStyle = `rgba(16,16,14,${d.al * tone})`; g.fill(); });
    }
  });
}

// the draws the earlier pod took from the scene's running sequence (a count, then per seed: angle, radius, size,
// ring?, turn, squash and, for a filled one, its tone). Still taken, so the bud, the great stem and the leaf painted
// after the pod keep their places
function burnOldPodDraws(r) {
  const n = 9 + Math.floor(r() * 4);
  for (let i = 0; i < n; i++) { r(); r(); r(); const ring = r() < .25; r(); r(); if (!ring) r(); }
}
