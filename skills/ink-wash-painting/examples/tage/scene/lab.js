// Stroke lab (?study=chop): the rock marks one by one, large, to judge each against the master's at full size
// before they are used in the picture. A: one broad plane stroke. B: axe chops of four sizes. C: a dark plane
// built of broad strokes under a ridge with its lit lip. D: a lit plane with rows of chops.
import { rng } from '../../../kit/brush/brush.js';
import { brushShade, slab, wedge, planeStrokes, wedgeStrokes, ridge, faceWash } from '../../../kit/brush/rock.js';
import { feathered } from '../../../kit/brush/feather.js';
import { poly } from './layers.js';
import { figure } from '../../../kit/brush/figure.js';
import { SCHOLAR, ATTENDANT_QIN } from '../../../kit/brush/figure-glyphs.js';

export const LOOK = {
  slab: { body: .96, streakTone: .2, hairs: 14, streak: 90, tipSide: 1, heel: .22, edge: .35, rimWidth: 2.5, dryFrom: .6, dryness: .9, fade: .25, rough: .35, seed: 1 },
  // strokes that build one wet plane: no pooled rim between them (wet into wet merges; a rim per stroke drew seams
  // like a corrugated curtain), a weak heel, a calmer edge
  plane: { body: .9, streakTone: .22, hairs: 12, streak: 110, tipSide: 1, heel: .1, edge: 0, rimWidth: 1, dryFrom: .7, dryness: .5, fade: .3, rough: .2, seed: 4 },
  wedge: { body: .97, streakTone: .15, hairs: 10, streak: 30, tipSide: 1, heel: .3, edge: .3, rimWidth: 2, dryFrom: .5, dryness: 1, fade: .25, rough: .45, seed: 2 },
  ridge: { body: .92, streakTone: .1, hairs: 4, streak: 40, tipSide: 0, heel: 0, edge: .3, rimWidth: 1.5, dryFrom: .8, dryness: .4, fade: .1, rough: .3, seed: 3 },
};
const ink = '24,19,14';

export function paintChopLab(c) {
  const r = rng(5);
  const g = c.l;
  c.d.fillStyle = 'rgb(20,20,20)'; c.d.fillRect(0, 0, 640, 1120);            // all near: no aerial haze in the lab
  slab(g, { x: 40, y: 70, ang: .3, len: 520, wid: 60, bend: .05, seed: 11 }, { rgb: ink, opacity: .9, shade: brushShade(LOOK.slab) });
  [[60, 330, 34], [200, 330, 26], [320, 330, 18], [430, 330, 12]].forEach(([x, y, w], i) =>
    wedge(g, { x, y, ang: 2.0, len: w * 2.8, wid: w, bend: .05, cut: -.5, seed: 20 + i }, { rgb: ink, opacity: .9, shade: brushShade(LOOK.wedge) }));
  [[480, 300, 30], [540, 320, 22], [590, 300, 16]].forEach(([x, y, w], i) =>
    wedge(g, { x, y, ang: 1.2, len: w * 3.2, wid: w, bend: -.05, cut: .4, seed: 30 + i }, { rgb: ink, opacity: .9, shade: brushShade(LOOK.wedge) }));
  const dark = { poly: [[40, 520], [330, 470], [360, 1060], [60, 1080]], dir: 1.62, tone: .9 };
  c.w.save(); c.w.globalCompositeOperation = 'multiply'; faceWash(c.w, dark, '70,58,44', .8, .35); c.w.restore();
  c.wet.save(); c.wet.fillStyle = 'rgb(70,70,70)'; c.wet.fill(poly(dark.poly)); c.wet.restore();
  for (const s of planeStrokes(r, dark, { wid: 34, lip: 5, alpha: .6 })) { g.save(); g.clip(poly(dark.poly)); slab(g, s, { rgb: ink, shade: brushShade({ ...LOOK.plane, seed: s.seed % 97 }) }); g.restore(); }
  ridge(g, r, [[40, 516], [330, 466]], { wid: 4, alpha: .9, rgb: ink, shade: brushShade(LOOK.ridge), run: 80, gap: .15 });
  const lit = { poly: [[380, 470], [620, 520], [620, 1060], [380, 1060]], dir: 2.0, tone: .3 };
  for (const s of wedgeStrokes(r, lit, { wid: 14, lip: 5, rows: 3, density: .8, alpha: .9, cut: -.3 })) { g.save(); g.clip(poly(lit.poly)); wedge(g, s, { rgb: ink, shade: brushShade({ ...LOOK.wedge, seed: s.seed % 97 }) }); g.restore(); }
  ridge(g, r, [[380, 466], [620, 516]], { wid: 4, alpha: .9, rgb: ink, shade: brushShade(LOOK.ridge), run: 80, gap: .15 });
}

// Pine lab (?study=pine): one old pine, large — bent-iron trunk, a dragging limb, needle pads in tiers
import { pineSkeleton, woodBody, woodLines, shadowBand, barkScales, padWash, needles } from '../../../kit/brush/pine.js';
export const PINE_LOOK = {
  line: { body: .95, streakTone: .08, hairs: 3, streak: 30, tipSide: 0, heel: 0, edge: .25, rimWidth: 1, dryFrom: .8, dryness: .35, fade: .1, rough: .25, seed: 9 },
};
export function paintPine(c, r, sp, { tone = 1 } = {}) {
  const { limbs, pads } = pineSkeleton(r, sp);
  const pine = PINE_LOOK, back = pads.filter(p => p.depth >= 2), front = pads.filter(p => p.depth < 2);
  const padsOn = (list, k = 1) => {
    feathered(c.w, 2.5, o => { for (const p of list) padWash(o, r, p, '60,64,50', .5 * tone * k); }, 'multiply');   // wet: soft
    c.wet.save(); for (const p of list) padWash(c.wet, r, p, '120,120,120', 1); c.wet.restore();
    feathered(c.l, .25, o => { for (const p of list) needles(o, r, p, { rgb: '20,24,16', alpha: .8 * tone * k, width: 1, perFan: 11 }); });
  };
  padsOn(back, .55);                                                  // the pads behind: paler, so the crown has depth
  const wood = l => { c.w.save(); c.w.globalCompositeOperation = 'multiply'; c.w.fillStyle = `rgba(150,130,100,${.5 * tone})`; c.w.fill(woodBody(l)); shadowBand(c.w, l, '90,76,58', .35 * tone); c.w.restore(); };
  limbs.slice(1).forEach(wood);
  c.w.save(); c.w.fillStyle = '#fff'; c.w.fill(woodBody(limbs[0])); c.w.restore();   // the trunk in front of where the limbs leave
  wood(limbs[0]);
  const trunk = woodBody(limbs[0]), wl = { rgb: ink, alpha: .92 * tone, shade: brushShade(pine.line), width: 3.4, press: 1.4, single: 3.4 };
  feathered(c.l, .3, o => {
    for (const l of limbs.slice(1)) woodLines(o, r, l, wl);
    o.save(); o.globalCompositeOperation = 'destination-out'; o.fill(trunk); o.restore();   // limbs leave from behind the trunk
    woodLines(o, r, limbs[0], wl);
    barkScales(o, r, limbs[0], { minW: 12, chance: .5, rgb: ink, alpha: .55 * tone });
  });
  padsOn(front);
}
export function paintPineLab(c) {
  c.d.fillStyle = 'rgb(20,20,20)'; c.d.fillRect(0, 0, 640, 1120);
  paintPine(c, rng(17), {
    trunk: [[200, 1080], [214, 960], [190, 880], [236, 800], [226, 720], [290, 640], [300, 560], [360, 500]], w0: 46, w1: 14,
    limbs: [{ at: .38, ang: -2.95, len: 170, w: 15 }, { at: .5, ang: -.25, len: 200, w: 14 }, { at: .6, ang: -.1, len: 290, w: 15, drag: true },
      { at: .68, ang: -2.6, len: 150, w: 11 }, { at: .78, ang: -.6, len: 170, w: 11 }, { at: .86, ang: -2.3, len: 120, w: 9 },
      { at: .93, ang: -1.2, len: 110, w: 8 }, { at: 1, ang: -.35, len: 140, w: 8 }, { at: 1, ang: -2.6, len: 100, w: 7 }],
    pad: 80, maxDepth: 2, fill: .9,
  });
}

// Figure lab (?study=figure): one glyph huge (to judge every line against Ma Yuan's at full size) and the same at the
// sizes it is used at, on a washed slope (the robe must stand out of the ground as silk)
export function paintFigureLab(c) {
  c.d.fillStyle = 'rgb(20,20,20)'; c.d.fillRect(0, 0, 640, 1120);
  figure(c, SCHOLAR, { x: 190, y: 760, h: 700, seed: 1, depth: .05, lean: .03 });
  figure(c, ATTENDANT_QIN, { x: 470, y: 760, h: 470, seed: 2, depth: .05 });
  c.w.save(); c.w.globalCompositeOperation = 'multiply'; c.w.fillStyle = 'rgba(176,160,130,.55)'; c.w.fillRect(0, 820, 640, 300); c.w.restore();
  figure(c, ATTENDANT_QIN, { x: 330, y: 1060, h: 62, seed: 3 });
  figure(c, SCHOLAR, { x: 390, y: 1056, h: 92, seed: 4, lean: .03 });
  figure(c, ATTENDANT_QIN, { x: 150, y: 960, h: 40, seed: 5 });
  figure(c, SCHOLAR, { x: 188, y: 958, h: 60, seed: 6, lean: .03 });
}
