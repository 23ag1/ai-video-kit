// The old pine over the void (kit/brush/pine.js): back pads pale, wood washed and lined, trunk in front of where
// its limbs leave, front pads last. Unlike the lab it also records its DEPTH (near), so the aerial veil leaves it
// dark, and it can be painted paler for a pine further back (tone).
import { pineSkeleton, woodBody, woodLines, shadowBand, barkScales, fishScales, padWash, needles } from '../../../kit/brush/pine.js';
import { brushShade } from '../../../kit/brush/rock.js';
import { feathered } from '../../../kit/brush/feather.js';
import { grey, depthLine, inkSnapshot, depthFromInk } from './layers.js';
import { LOOK } from './looks.js';
import { figLine } from '../../../kit/brush/figure.js';

const INK = '24,19,14';

export function oldPine(c, r, sp, { tone = 1, depth = .08, notan = false } = {}) {
  const { limbs, pads } = pineSkeleton(r, sp);
  const back = pads.filter(p => p.depth >= 2), front = pads.filter(p => p.depth < 2);
  // depth: the wood is near; the needles and vines record theirs from their own ink at the end
  c.d.save(); c.d.fillStyle = grey(depth); for (const l of limbs) c.d.fill(woodBody(l)); c.d.restore();
  const before = notan ? null : inkSnapshot(c);
  if (notan) {
    c.w.save(); c.w.globalCompositeOperation = 'multiply'; c.w.fillStyle = 'rgba(40,40,36,.9)';
    for (const l of limbs) c.w.fill(woodBody(l));
    for (const p of pads) { c.w.beginPath(); c.w.ellipse(p.x, p.y, p.w * .5, p.h * .5, p.tilt || 0, 0, Math.PI * 2); c.w.fill(); }
    c.w.restore(); return;
  }
  const padsOn = (list, k = 1) => {
    feathered(c.w, 2.5, o => { for (const p of list) padWash(o, r, p, '60,64,50', .5 * tone * k); }, 'multiply');
    c.wet.save(); for (const p of list) padWash(c.wet, r, p, '120,120,120', 1); c.wet.restore();
    feathered(c.l, .25, o => { for (const p of list) needles(o, r, p, { rgb: '20,24,16', alpha: .8 * tone * k, width: 1, perFan: 11 }); });
  };
  padsOn(back, .55);
  const wood = l => { c.w.save(); c.w.globalCompositeOperation = 'multiply'; c.w.fillStyle = `rgba(140,120,92,${.62 * tone})`; c.w.fill(woodBody(l)); shadowBand(c.w, l, '80,66,50', .5 * tone); c.w.restore(); };
  limbs.slice(1).forEach(wood);
  // the trunk is a BODY, darker than the silk (a pale band with two outlines read as a strip of road): an opaque
  // bark tone hides the limbs leaving behind it, a darker band on its shadow side, dry streaks of bark along it
  c.w.save(); c.w.fillStyle = `rgba(150,132,104,${.92 * tone})`; c.w.fill(woodBody(limbs[0])); c.w.restore();
  // and in front of the rock it stands on: the cliff's ridge line must not run across its foot
  c.l.save(); c.l.globalCompositeOperation = 'destination-out'; c.l.fill(woodBody(limbs[0])); c.l.restore();
  c.w.save(); c.w.globalCompositeOperation = 'multiply'; shadowBand(c.w, limbs[0], '70,58,44', .6 * tone); c.w.restore();
  feathered(c.l, .35, o => { o.save(); o.clip(woodBody(limbs[0])); barkStreaks(o, r, limbs[0], tone); o.restore(); });
  const trunk = woodBody(limbs[0]), wl = { rgb: INK, alpha: .92 * tone, shade: brushShade(LOOK.wood), width: 3.4, press: 1.4, single: 3.4, gaps: .7 };
  const scales = { size: 12, minW: 9, chance: .9, rgb: INK, alpha: .62 * tone, shadow: .7, lineW: 1.2 };
  feathered(c.l, .3, o => {
    for (const l of limbs.slice(1)) woodLines(o, r, l, wl);
    for (const l of limbs.slice(1)) if (Math.max(...l.W) > 11) { o.save(); o.clip(woodBody(l)); fishScales(o, r, l, { ...scales, chance: .5, alpha: .5 * tone }); o.restore(); }
    o.save(); o.globalCompositeOperation = 'destination-out'; o.fill(trunk); o.restore();
    o.save(); o.clip(trunk); fishScales(o, r, limbs[0], scales); o.restore();
    woodLines(o, r, limbs[0], wl);
    barkScales(o, r, limbs[0], { minW: 10, chance: .25, knots: .3, rgb: INK, alpha: .7 * tone });
  });
  padsOn(front);
  if (sp.vines) vines(c, r, limbs.slice(1), sp.vines, tone, depth);
  depthFromInk(c, before, depth);
}

// bark of an old pine: short dry strokes running along the trunk, denser and darker toward the shadow side, and
// broken arcs of scale here and there (Ma Lin's pines, Met 36037: the trunk is a dark textured body)
function barkStreaks(g, r, limb, tone) {
  const { P, W } = limb;
  for (let i = 0; i < P.length - 1; i++) {
    const [ax, ay] = P[i], [bx, by] = P[i + 1], l = Math.hypot(bx - ax, by - ay) || 1, ux = (bx - ax) / l, uy = (by - ay) / l;
    for (let k = 0, n = Math.round(l * W[i] / 70); k < n; k++) {
      const t = r(), v = Math.pow(r(), .7) * (r() < .7 ? -1 : 1), w = W[i] / 2 * v * .9;
      const x = ax + (bx - ax) * t - uy * w, y = ay + (by - ay) * t + ux * w, len = 6 + r() * 12, a = Math.atan2(uy, ux) + (r() - .5) * .35;
      const pts = [[x, y], [x + Math.cos(a) * len * .5 + (r() - .5) * 2, y + Math.sin(a) * len * .5], [x + Math.cos(a) * len, y + Math.sin(a) * len]];
      figLine(g, pts, { w: .9 + r() * 1.4, alpha: (.25 + .4 * Math.max(0, -v)) * tone, rgb: INK, press: .5, tail: 'taper', head: .6, seed: Math.floor(r() * 999) });
    }
  }
}

// old vines hanging from the limbs (Ma Yuan's moon leaves, Met 36055): strands in twos and threes, nearly
// straight, swaying a little, thinning to nothing
function vines(c, r, limbs, n, tone, depth) {
  // the longest limbs (bent iron has only 3-4 points a limb, so pick by LENGTH, and hang from a point along it)
  const len = l => l.P.slice(1).reduce((s, q, i) => s + Math.hypot(q[0] - l.P[i][0], q[1] - l.P[i][1]), 0);
  const along = (l, f) => {
    let d = len(l) * f;
    for (let i = 1; i < l.P.length; i++) {
      const [ax, ay] = l.P[i - 1], [bx, by] = l.P[i], sl = Math.hypot(bx - ax, by - ay);
      if (d <= sl) return [ax + (bx - ax) * d / sl, ay + (by - ay) * d / sl + l.W[i] * .3];
      d -= sl;
    }
    return l.P[l.P.length - 1];
  };
  const long = limbs.filter(l => l.depth <= 1).sort((a, b) => len(b) - len(a)).slice(0, n);
  for (const l of long) {
    const [x0, y0] = along(l, .4 + r() * .4);
    for (let k = 0, m = 2 + Math.floor(r() * 2); k < m; k++) {
      const len = 50 + r() * 120, sw = (r() - .5) * 14, ph = r() * 6, pts = [];
      for (let t = 0; t <= 1.0001; t += .1) pts.push([x0 + k * 3 + Math.sin(t * 3 + ph) * 2.5 + sw * t * t, y0 + 2 + len * t]);
      depthLine(c, pts, 2, depth);
      figLine(c.l, pts, { w: .75 - k * .12, alpha: .62 * tone, rgb: '30,26,20', press: .3, tail: 'taper', head: .4, seed: Math.floor(r() * 999) });
    }
  }
}
