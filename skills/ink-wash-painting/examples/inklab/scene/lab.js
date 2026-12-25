// The lab subject: a lotus leaf in six broad side-brush sweeps and a stem in one pull, laid in time. Each event is
// { t: sheet step, paint(dep) }; strokes a few steps apart meet wet, later ones meet damp or dry paper.
import { bristleStroke } from '../../../kit/brush/bristle.js';
import { inkLeaf } from '../../hetang/scene/inkleaf.js';

// the leaf: a tilted ellipse (seen a little from above), its navel a little off the middle
const CEN = [320, 290], RX = 235, RY = 118, ROT = -.3, NAVEL = CEN;
const rim = (a, k = 1) => {
  const x = Math.cos(a) * RX * k, y = Math.sin(a) * RY * k;
  return [CEN[0] + x * Math.cos(ROT) - y * Math.sin(ROT), CEN[1] + x * Math.sin(ROT) + y * Math.cos(ROT)];
};
const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

// ?study=drop: the physics on its own — dabs from nearly dry to flooded, and a wet stroke laid into a damp one
function drops() {
  const ev = [];
  [.4, .8, 1.3, 2, 3].forEach((w, i) => ev.push({ t: 0, paint: dep => bristleStroke(dep, [[120 + i * 100, 200, .8], [124 + i * 100, 260, .8]], { size: 14, water: w, ink: .6, seed: 80 + i }) }));
  ev.push({ t: 0, paint: dep => bristleStroke(dep, [[120, 500, .8], [520, 520, .8]], { size: 30, water: 1.6, ink: .5, dry: .9, dryAt: .4, seed: 90 }) });
  ev.push({ t: 200, paint: dep => bristleStroke(dep, [[320, 440, .8], [330, 600, .8]], { size: 16, water: 2.4, ink: .05, seed: 91 }) });
  return ev;
}

export function labEvents(study) {
  if (study === 'drop') return drops();
  // ?study=leaf2: the fan-swing leaf (examples/hetang/scene/inkleaf.js) at three seeds and tilts
  if (study === 'leaf2') return [[200, 7, -.3], [560, 8, .2], [920, 9, -.1]].flatMap(([y, sd, rot], i) =>
    inkLeaf({ cx: 320, cy: y, rx: 230, ry: 112, rot, seed: sd, t0: i * 3, plan: 'swing' }));
  // ?study=leaf3: the leaf kept inside its rim, wedge plan at three seeds (&plan=across|swing: the other plans)
  if (study === 'leaf3') {
    const only = new URLSearchParams(location.search).get('plan');
    return [[200, 7, -.3, 'wedge'], [560, 8, .2, 'wedge'], [920, 9, -.1, 'wedge']].flatMap(([y, sd, rot, plan], i) =>
      inkLeaf({ cx: 320, cy: y, rx: 230, ry: 112, rot, seed: only ? sd + i : sd, t0: i * 3, plan: only || plan }));
  }
  const ev = [];
  // the leaf: six broad wedges from the navel out to the rim — the brush laid on its side across the stroke, loaded
  // with pale ink and its tip dipped dark, pressed harder as it runs out so the footprint fans open, lifted at the
  // rim (the hairs leave one by one: the rim is the strokes' ragged ends). The hair streaks run radially like the
  // leaf's ribs; the dark tip edges, alternating, are its pleats. Laid quickly, so they meet wet.
  const SIZE = 150;
  // the leaf is tilted away: the far wedges (upper) pale, drier and quicker, the near ones (lower) wet and dark
  const DRY = [.45, .55, .42, .3, .25, .32], WATER = [1.05, 1, 1.05, 1.2, 1.3, 1.2];
  // the dark tip falls where the leaf folds, not in a regular pinwheel; some sweeps carry more ink than others
  const TIP = [-1, 1, 1, -1, 1, -1], INK = [.15, .11, .17, .36, .44, .34], TIPINK = [.5, .42, .55, .95, 1.05, .9];
  // wedges evenly spaced by the angle seen from the navel (in the leaf's own frame, before the tilt): spaced by
  // the ellipse's parameter they crowd at the long ends and leave gaps at the short ones
  const rimPolar = phi => { const c = Math.cos(phi), s = Math.sin(phi), rr = 1 / Math.hypot(c / RX, s / RY);
    const x = c * rr, y = s * rr; return [CEN[0] + x * Math.cos(ROT) - y * Math.sin(ROT), CEN[1] + x * Math.sin(ROT) + y * Math.cos(ROT)]; };
  [-2.62, -1.55, -.5, .52, 1.6, 2.62].forEach((phi, i) => {
    const bend = (i % 2 ? 1 : -1) * .06, fan = [.1, .34, .58, .8, 1];
    const pts = fan.map((k, j) => {
      const ph = phi + bend * Math.sin(Math.PI * k), P = rimPolar(ph), rr = Math.hypot(P[0] - CEN[0], P[1] - CEN[1]);
      const half = Math.max(4, .66 * rr * k * (j === 4 ? .95 : 1));
      return [...lerp(CEN, P, k), Math.max(0, (half / SIZE - .1) / .9)];
    });
    ev.push({ t: i * 10, paint: dep => bristleStroke(dep, pts,
      { size: SIZE, water: WATER[i], ink: INK[i], tip: TIPINK[i], tipSide: TIP[i], dry: DRY[i], dryAt: .25, splay: .7, round: .32, rag: 6, seed: 11 + i }) });
  });
  // while it is wet: two touches of dark ink into it (破墨)
  [[[214, 368, .8], [236, 352, .6], [262, 334, .2]], [[402, 372, .9], [388, 352, .6], [372, 334, .15]]].forEach((p, i) =>
    ev.push({ t: 80 + i * 6, paint: dep => bristleStroke(dep, p, { size: 9, water: 1.4, ink: .9, tip: 1.1, dry: .2, splay: .5, seed: 31 + i }) }));
  // the stem: one pull up from the water with an upright brush, ending under the leaf
  ev.push({ t: 260, paint: dep => bristleStroke(dep, [[362, 1120, .9], [360, 980, .7], [350, 820, .78], [341, 640, .66], [338, 480, .74], [335, 380, .6], [334, 350, .4]],
    { size: 6.5, water: 1.1, ink: .45, tip: .8, dry: .7, dryAt: .35, splay: .4, round: .3, rag: 1, seed: 41 }) });
  // the veins, when the leaf is damp: fine lines out from the navel that fade before the rim
  [-2.1, -1.05, 0, 1.05, 2.1, 3.1].forEach((phi, i) => {
    const R = rimPolar(phi);
    ev.push({ t: 520 + i * 4, paint: dep => bristleStroke(dep, [[...lerp(CEN, R, .05), .5], [...lerp(CEN, R, .45), .6], [...lerp(CEN, R, .78), .15]],
      { size: 1.4, water: .8, ink: .8, tip: 1, dry: .7, splay: .3, round: .2, rag: 1, seed: 51 + i }) });
  });
  // the navel: a small pale ring pressed in with the tip
  ev.push({ t: 600, paint: dep => bristleStroke(dep, [[CEN[0] - 5, CEN[1] + 1, .5], [CEN[0], CEN[1] - 3, .7], [CEN[0] + 5, CEN[1] + 1, .6], [CEN[0], CEN[1] + 4, .5], [CEN[0] - 4, CEN[1] + 1, .3]],
    { size: 1.8, water: .7, ink: .9, dry: .4, round: .2, rag: .5, seed: 70 }) });
  // the thorns, last, on the dry stem: short dabs, alternating sides
  for (let k = 0; k < 14; k++) {
    const y = 1080 - k * 50 - (k % 3) * 9, x = 362 - (1120 - y) * .036, s = k % 2 ? 1 : -1;
    ev.push({ t: 760, paint: dep => bristleStroke(dep, [[x + s * 3, y, .9], [x + s * 7, y - 3, .3]], { size: 1.6, water: .6, ink: 1, dry: .3, seed: 60 + k }) });
  }
  return ev;
}
