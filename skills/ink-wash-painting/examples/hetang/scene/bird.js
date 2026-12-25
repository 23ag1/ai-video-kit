// A small bird in Bada Shanren's manner (Met 49143 read at full size). What makes his birds read at a glance is the
// VALUE DESIGN, not detail: the head and back are one black mass, the belly is left as paper and closed by a single
// fine line, the tail is a few dark flicks — the darkest dark of the painting against its lightest light, at the
// focus. Inside the mass the tone moves (wet black on the head, a greyer wing whose strokes run dry into feather
// tips); its edge is a brush edge, ragged at the scale of the hairs, not a blur and not a clean curve. Round the eye
// the paper is left as a pale crescent (Bada's "white eye"), the pupil pressed to the top of the ring: the bird
// looks up. The beak is two fine lines, the legs dry and sharp.
// How it is painted: the dark mass is a SILHOUETTE (a closed shape with a noisy edge), first flooded with a wet grey,
// then filled by long strokes laid along the feathers and clipped to it — the shape stays legible, the strokes give
// it texture — and a few strokes run past it (primaries, tail) where the brush left the body.
// Authored facing −x (left) in a box ~100 units long, the perch at (40, 0); placed with { x, y, h, flip }.
import { fieldBody } from '../../../kit/brush/field.js';
import { brushShade } from '../../../kit/brush/rock.js';
import { feathered } from '../../../kit/brush/feather.js';
import { figLine, spline } from '../../../kit/brush/figure.js';
import { noise } from '../../../kit/brush/ink.js';
import { WET } from './lotus.js';
import { occlude } from './layers.js';

const INK = '14,13,12';
const FEATHER = { ...WET, body: .97, streakTone: .3, hairs: 16, streak: 70, tipSide: .7, heel: .3, dryFrom: .62, dryness: .7, fade: .2, rough: .6, lift: .25 };

// the dark mass: crown, nape, back to the root of the tail, then the wing's lower edge, throat, back to the beak
const MASS = [[8, -76], [14, -86], [26, -90], [38, -85], [52, -73], [68, -59], [82, -45], [94, -33], [86, -28],
  [72, -31], [58, -37], [46, -45], [34, -53], [24, -59], [14, -63], [7, -68]];
// the belly: paper, closed by one line from the chin round to the root of the tail
const BELLY = [[9, -65], [10, -54], [16, -40], [28, -28], [44, -20], [60, -19], [74, -23], [86, -28]];
// the white eye: a crescent of paper from the corner of the beak, under and behind the eye
const WHITE_EYE = [[10, -74], [16, -72], [24, -71], [31, -75], [33, -80], [28, -77], [21, -76], [14, -77]];

export function bird(c, at) {
  const k = at.h / 100, sx = at.flip ? -1 : 1, fk = Math.min(1.6, k);
  const T = ([x, y]) => [at.x + sx * x * k, at.y + y * k];
  // a closed shape through the authored points; `rag` pushes the edge in and out by a hair-scale noise
  const shape = (pts, rag = 0, seed = 0) => {
    const D = spline([...pts, pts[0]], .5 / k).map(s => s.p), n = D.length, p = new Path2D();
    D.forEach((q, i) => {
      const a = D[(i + n - 1) % n], b = D[(i + 1) % n], tx = b[0] - a[0], ty = b[1] - a[1], tl = Math.hypot(tx, ty) || 1;
      const u = i * .5;                                                       // arc length in design units
      const off = rag / k * ((noise(u * .18, seed) - .5) * 1.4 + (noise(u * .9, seed + 9) - .5) * 1.1 + (noise(u * 2.3, seed + 4) - .5) * .5);
      const [x, y] = T([q[0] - ty / tl * off, q[1] + tx / tl * off]);
      i ? p.lineTo(x, y) : p.moveTo(x, y);
    });
    p.closePath(); return p;
  };
  // a stroke along authored points; W a pair [w0, w1] (linear) or one width per point
  const stroke = (o, pts, W, alpha, seed, look = FEATHER) => {
    const P = pts.map(T), n = P.length;
    const Ws = W.length === n ? W : P.map((_, i) => W[0] + (W[1] - W[0]) * i / (n - 1));
    near(pts, Math.max(...Ws));
    fieldBody(o, [{ P, W: Ws.map(w => w * k), seed }], { rgb: INK, opacity: alpha, shade: brushShade({ ...look, seed: seed % 97 }), chunkWidths: 5, rough: look.rough });
  };
  // the depth layer is 'far' (.95) everywhere nothing was painted, and far ink is veiled pale by the mist: every mark
  // of the bird that leaves the body (tail, primaries, beak, legs) must carry its nearness with it
  const near = (pts, w) => { c.d.save(); c.d.strokeStyle = 'rgb(10,10,10)'; c.d.lineWidth = w * k + 3; c.d.lineCap = c.d.lineJoin = 'round'; c.d.beginPath(); pts.map(T).forEach((q, i) => (i ? c.d.lineTo(...q) : c.d.moveTo(...q))); c.d.stroke(); c.d.restore(); };
  const line = (o, pts, w, alpha, opts = {}) => { near(pts, w * 2); figLine(o, pts.map(T), { w: w * k, alpha, rgb: INK, press: .5, tail: 'taper', head: .6, seed: 7, ...opts }); };
  const mass = shape(MASS, 1.6, 3), body = shape([...MASS.slice(0, 9), ...BELLY.slice().reverse()]);

  // the bird is near and in front: whatever was painted under it (a stem, a leaf) is gone; the paper there is dry
  occlude(c, body, .04);
  c.wet.save(); c.wet.fillStyle = '#000'; c.wet.fill(body); c.wet.restore();
  // the belly: not quite paper — a breath of warm grey under the wing, where the body turns away
  feathered(c.w, 4 * fk, o => { o.save(); o.clip(body); o.fillStyle = 'rgba(160,150,128,.3)'; o.beginPath(); o.ellipse(...T([56, -34]), 34 * k, 14 * k, -.5 * sx, 0, Math.PI * 2); o.fill(); o.restore(); }, 'multiply');

  // the mass: a wet grey flood first, then strokes along the feathers, clipped to the silhouette
  feathered(c.l, .7 * fk, o => { o.fillStyle = `rgba(${INK},.7)`; o.fill(mass); });
  feathered(c.l, .4 * fk, o => {
    o.save(); o.clip(mass);
    stroke(o, [[0, -84], [18, -91], [38, -86], [56, -71], [74, -55], [88, -42]], [18, 22, 22, 18, 13, 8], 1, 21);   // crown and back
    stroke(o, [[2, -70], [18, -72], [36, -68], [52, -60]], [14, 16, 14, 9], .85, 22);                                  // nape
    stroke(o, [[30, -58], [48, -52], [66, -42], [80, -35], [90, -31]], [10, 14, 12, 8, 4], .42, 23, { ...FEATHER, dryFrom: .3, dryness: 1, streakTone: .6 });  // the wing: grey, dry
    stroke(o, [[4, -80], [16, -86], [30, -82], [38, -76]], [14, 18, 16, 10], 1, 24, { ...FEATHER, body: 1, hairs: 8, streak: 24, dryness: .1, streakTone: .08 });  // the head: wet black
    o.restore();
    // the coverts: two short rows of small dark scallops at the front of the wing, laid while it was wet
    for (const [x, y] of [[38, -56], [46, -52], [54, -48], [44, -49], [52, -45], [60, -41]]) stroke(o, [[x, y], [x + 3, y + 3], [x + 7, y + 2]], [2.2, 2.6, 1], .7, 40 + x, { ...FEATHER, dryness: .2, streak: 8, hairs: 3 });
    // the white eye: lifted out of the wet black
    o.save(); o.globalCompositeOperation = 'destination-out'; o.fillStyle = 'rgba(0,0,0,.92)'; o.fill(shape(WHITE_EYE, .5, 5)); o.restore();
  });
  // past the silhouette: the primaries run out of the wing over the tail root; the tail, three dark flicks that
  // start thin under the body, swell, and leave
  feathered(c.l, .4 * fk, o => {
    stroke(o, [[60, -42], [76, -34], [92, -27], [106, -21]], [5, 6, 4, 1.2], .75, 31, { ...FEATHER, dryFrom: .35, dryness: .9 });
    stroke(o, [[64, -38], [80, -31], [96, -24], [110, -17]], [4, 5, 3.5, 1], .65, 32, { ...FEATHER, dryFrom: .35, dryness: .9 });
    const TAIL = { ...FEATHER, body: .98, streakTone: .15, hairs: 6, streak: 40, dryFrom: .72, dryness: .45, tipSide: .3 };
    stroke(o, [[84, -32], [100, -24], [114, -15], [128, -6]], [3, 8, 6.5, 1.6], .97, 33, TAIL);
    stroke(o, [[84, -29], [96, -18], [108, -6], [118, 4]], [3, 7, 5.5, 1.4], .94, 34, TAIL);
    stroke(o, [[86, -34], [102, -30], [118, -25], [132, -22]], [2.5, 5.5, 4.5, 1.2], .88, 35, TAIL);
  });
  // the eye: paper cut out of the black head ON the ink layer itself (inside `feathered` a destination-out only
  // clears the scratch canvas, and the ring and pupil vanished into the black)
  const e = T([22, -79]), er = 3.2 * k;
  c.l.save(); c.l.globalCompositeOperation = 'destination-out'; c.l.beginPath(); c.l.ellipse(e[0], e[1], er * 1.3, er * 1.05, 0, 0, Math.PI * 2); c.l.fill(); c.l.restore();
  feathered(c.l, .3, o => {
    // the belly line: pressed hard under the chin, running thin round the belly, lifted once, a light last touch
    // to the tail root (an even line round a white belly is a pen drawing)
    line(o, BELLY.slice(0, 4), 3, .9, { press: .9, tail: 'taper', head: 1 });
    line(o, [[30, -27], [44, -20.5], [60, -19.5]], 1.5, .8, { press: .3, head: .2 });
    line(o, [[66, -20.5], [76, -23.5], [86, -28]], 1.1, .6, { press: .2, head: 0 });
    // the eye: a ring, the pupil pressed to the top
    o.strokeStyle = `rgba(${INK},.9)`; o.lineWidth = Math.max(.6, .75 * k); o.beginPath(); o.ellipse(e[0], e[1], er * 1.3, er * 1.05, 0, 0, Math.PI * 2); o.stroke();
    o.fillStyle = `rgba(${INK},.96)`; o.beginPath(); o.arc(e[0] - sx * er * .35, e[1] - er * .38, er * .58, 0, Math.PI * 2); o.fill();
    // the beak: closed, two strokes meeting at the point, pointing up at what the bird is looking at (parted it
    // shouts)
    line(o, [[9, -77], [1, -82], [-7, -88]], 2, .92, { tail: 'taper', head: .5 });
    line(o, [[8, -72.5], [1, -78], [-6, -87]], 1.3, .85, { tail: 'taper', head: .3 });
    // the legs: dry, from under the belly to the perch; toes wrapped round it
    line(o, [[36, -21], [38, -10], [40, -1]], 1.7, .9, { press: .2, tail: 'blunt', head: .2 });
    line(o, [[48, -19], [45, -8], [42, 5]], 1.6, .9, { press: .2, tail: 'blunt', head: .2 });
    for (const [x0, y0] of [[40, -1], [42, 5]]) {
      line(o, [[x0, y0], [x0 - 5, y0 + 1], [x0 - 8, y0 + 4]], 1.2, .85, { press: .2, head: 0 });
      line(o, [[x0, y0], [x0 + 4, y0 + 2], [x0 + 6, y0 + 5]], 1.2, .85, { press: .2, head: 0 });
    }
  });
  return { body, mass };                                                  // what stands in front of the stem
}
