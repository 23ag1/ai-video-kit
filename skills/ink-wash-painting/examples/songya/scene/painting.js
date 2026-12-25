// 松崖观月 — Pine cliff, watching the moon. An original hanging scroll in the manner of Ma Yuan (one corner, 马一角).
// Brief (神): stillness at a great height — a scholar at the lip of an axe-cut cliff, an old pine reaching out over
// the void toward a low moon, the world below gone into a sea of cloud.
// Host: the cliff lower left and the pine arching from it; guest: the far peaks under the moon; void ≈ 55%: the sky,
// the cloud sea. The eye: from the dark cliff face up the trunk, out along the limbs to the moon, back down the
// scholar's gaze. Darkest: the cliff's shadow face, its clefts, the pine's needles. Palest: the moon, the robes,
// the cliff's lit top, the cloud sea. Only colour: the seal.
import { axeRock } from './axerock.js';
import { oldPine } from './pine.js';
import { poly, glaze, dissolve } from './layers.js';
import { rng } from '../../../kit/brush/brush.js';
import { stroke, div } from '../../../kit/brush/ink.js';
import { figure } from '../../../kit/brush/figure.js';
import { SCHOLAR, ATTENDANT_QIN } from '../../../kit/brush/figure-glyphs.js';
import { drawInscription } from '../../../kit/brush/text.js';
import { shrub, grass, cloudLobes } from './details.js';
import { figLine } from '../../../kit/brush/figure.js';

const MOON = [470, 206, 13];

// the sky: a thin warm-grey wash from the top, thinning toward the cloud sea, with the moon kept as bare silk and a
// paler ring of glow around it
function sky(c) {
  const off = document.createElement('canvas'); off.width = c.canvases.wash.width; off.height = c.canvases.wash.height;
  const o = off.getContext('2d'); o.setTransform(c.S, 0, 0, c.S, 0, 0);
  const gr = o.createLinearGradient(0, 0, 0, 820);
  gr.addColorStop(0, 'rgba(118,108,92,.34)'); gr.addColorStop(.55, 'rgba(140,130,112,.2)'); gr.addColorStop(1, 'rgba(160,150,130,0)');
  o.fillStyle = gr; o.fillRect(0, 0, 640, 820);
  const [mx, my, mr] = MOON, halo = o.createRadialGradient(mx, my, mr, mx, my, mr * 5);
  halo.addColorStop(0, 'rgba(0,0,0,.75)'); halo.addColorStop(1, 'rgba(0,0,0,0)');
  o.globalCompositeOperation = 'destination-out';
  o.fillStyle = halo; o.fillRect(mx - mr * 5.2, my - mr * 5.2, mr * 10.4, mr * 10.4);
  o.beginPath(); o.arc(mx, my, mr + .8, 0, Math.PI * 2); o.fillStyle = '#000'; o.fill();
  c.w.save(); c.w.setTransform(1, 0, 0, 1, 0, 0); c.w.globalCompositeOperation = 'multiply'; c.w.filter = `blur(${1.2 * c.S}px)`; c.w.drawImage(off, 0, 0); c.w.restore();
}

// a far range (as in Ma Yuan's moon leaves, Met 36055): a long low ridge, the wash graded from the ridge DOWN (dark
// at the crest, gone a little below it), one faint line along the crest; the mist takes its foot
function farRange(c, ridge, { tone, fall, depth, seed }) {
  const yAt = x => { for (let i = 0; i < ridge.length - 1; i++) { const [ax, ay] = ridge[i], [bx, by] = ridge[i + 1]; if (x >= ax && x <= bx) return ay + (by - ay) * (x - ax) / (bx - ax || 1); } return null; };
  const off = document.createElement('canvas'); off.width = c.canvases.wash.width; off.height = c.canvases.wash.height;
  const o = off.getContext('2d'); o.setTransform(c.S, 0, 0, c.S, 0, 0);
  for (let x = ridge[0][0]; x < ridge[ridge.length - 1][0]; x += 1) {
    const y = yAt(x) + (Math.sin(x * .13 + seed) + Math.sin(x * .041 + seed * 2)) * .4, f = fall * (.8 + .4 * Math.sin(x * .021 + seed));
    const gr = o.createLinearGradient(0, y, 0, y + f);
    gr.addColorStop(0, `rgba(150,140,122,${tone})`); gr.addColorStop(.35, `rgba(160,150,132,${tone * .6})`); gr.addColorStop(1, 'rgba(170,160,140,0)');
    o.fillStyle = gr; o.fillRect(x, y, 1.3, f);
  }
  c.w.save(); c.w.setTransform(1, 0, 0, 1, 0, 0); c.w.globalCompositeOperation = 'multiply'; c.w.filter = `blur(${1 * c.S}px)`; c.w.drawImage(off, 0, 0); c.w.restore();
  stroke(c.l, div(ridge, 5), { wid: 1.1, noi: .5, col: `rgba(70,62,52,${tone * .7})`, seed, dry: .6 });
  const P = poly([...ridge, [ridge[ridge.length - 1][0], ridge[ridge.length - 1][1] + fall], [ridge[0][0], ridge[0][1] + fall]]);
  const dv = Math.round(depth * 255);
  c.d.save(); c.d.fillStyle = `rgb(${dv},${dv},${dv})`; c.d.fill(P); c.d.restore();
}

// the poem in four columns read right to left, the title and the seal under it
function poem(c) {
  const cols = ['古松临绝壁', '孤月照空山', '童子抱琴立', '先生意自闲'];
  cols.forEach((text, i) => drawInscription(c, { text, x: 160 - i * 32, y: 64, size: 24, step: 28, seal: null }));
  drawInscription(c, { text: '松崖观月', x: 34, y: 92, size: 17, step: 20, seal: null });
  drawInscription(c, { text: '', x: 0, y: 0, size: 1, step: 1, seal: { x: 34, y: 196, size: 24, chars: ['松', '崖', '观', '月'] } });
}

export function paintScene(c, notan) {
  if (!notan) sky(c);
  // guests: two long low ranges under the moon, the further one paler and higher
  farRange(c, [[300, 704], [350, 690], [400, 672], [430, 660], [455, 668], [490, 650], [520, 636], [548, 646], [590, 664], [640, 672]], { tone: .3, fall: 80, depth: .92, seed: 3 });
  farRange(c, [[352, 764], [384, 748], [420, 736], [458, 742], [500, 726], [530, 718], [562, 730], [600, 744], [640, 738]], { tone: .46, fall: 64, depth: .86, seed: 4 });

  // host: the cliff. Its top is a thin lit plane the figures stand on (seen a little from above); the face below
  // is stacked blocks, darkest under the lip by the figures; the foot goes into the cloud sea
  const top = [[0, 688], [34, 676], [78, 680], [96, 692], [150, 700], [206, 716], [256, 730], [306, 738], [346, 740], [372, 750]];
  const front = [[372, 750], [352, 764], [300, 764], [240, 756], [180, 742], [120, 730], [96, 722], [0, 722]];
  const under = [[366, 772], [344, 786], [336, 830], [350, 890], [330, 950], [300, 1010]];
  const outline = [...top, ...under, [0, 1010], [0, 688]];
  axeRock(c, {
    outline,
    // the face is built of blocks, as Ma Yuan builds a cliff: each facet hangs its own strokes from its own upper
    // edge, in its own direction and tone; the lit edges between them are left as silk (one plane of parallel
    // strokes read as a curtain of drips)
    faces: [
      { poly: [...top, ...front.slice(1)], dir: .22, tone: .1, chop: [40, 8], density: 1.3, rows: 3 },
      { poly: [[0, 722], [96, 722], [120, 730], [132, 800], [96, 846], [0, 836]], dir: 2.05, tone: .38, chop: [90, 15] },
      { poly: [[120, 730], [180, 742], [206, 800], [188, 868], [132, 800]], dir: 2.35, tone: .16, chop: [60, 11], density: 1 },
      { poly: [[0, 836], [96, 846], [132, 800], [188, 868], [170, 940], [190, 1010], [0, 1010]], dir: 1.85, tone: .6, chop: [100, 16] },
      { poly: [[180, 742], [240, 756], [300, 764], [352, 764], [372, 750], [366, 772], [344, 786], [336, 830], [300, 856], [240, 860], [206, 800]], dir: 1.62, tone: .92, chop: [90, 17] },
      { poly: [[206, 800], [240, 860], [300, 856], [336, 830], [350, 890], [330, 950], [300, 1010], [190, 1010], [170, 940], [188, 868]], dir: 1.95, tone: .7, chop: [100, 17] },
    ],
    breaks: [[[120, 730], [132, 800], [96, 846], [0, 836]], [[180, 742], [206, 800], [188, 868], [170, 940]], [[206, 800], [240, 860], [300, 856], [336, 830]]],
    clefts: [[[352, 764], [372, 750], [366, 772], [344, 786], [328, 778]]],
    cracks: [{ pts: [[270, 768], [274, 798], [266, 832]], w: 6 }, { pts: [[60, 852], [66, 890], [58, 930]], w: 5 },
      { pts: [[288, 866], [296, 906], [286, 948]], w: 5 }, { pts: [[104, 726], [108, 760], [102, 790]], w: 4 }],
    depth: .1, seed: 77, base: 1200, ridge: 3.4, moss: 12,
  }, notan);
  if (!notan) dissolve(c, poly(outline), 930, 1070);

  // the cloud sea below: soft lobes, pale tops over faintly shadowed undersides, overlapping toward the bottom
  if (!notan) cloudLobes(c, rng(57), [[470, 900, 90, 16, .16], [600, 912, 70, 14, .14], [400, 960, 110, 20, .18], [560, 982, 120, 22, .2],
    [300, 1040, 130, 24, .2], [480, 1060, 150, 26, .22], [620, 1048, 90, 22, .18], [200, 1104, 150, 26, .2], [420, 1118, 170, 28, .2]]);

  // the old pine: rooted on the cliff top, a bent-iron trunk, its limbs reaching out over the void toward the moon;
  // one limb drags down across the far peaks above the scholar's head
  oldPine(c, rng(23), {
    trunk: [[114, 716], [124, 668], [106, 616], [136, 556], [126, 500], [164, 444], [170, 392], [222, 336], [236, 300]], w0: 56, w1: 13,
    limbs: [{ at: .4, ang: .2, len: 280, w: 16, drag: true }, { at: .5, ang: -.5, len: 200, w: 12 }, { at: .6, ang: -.32, len: 260, w: 13 },
      { at: .72, ang: -.75, len: 170, w: 11 }, { at: .82, ang: -.2, len: 240, w: 10 }, { at: .92, ang: -.55, len: 160, w: 9 }, { at: 1, ang: -.3, len: 130, w: 7 },
      { at: .28, ang: -2.95, len: 130, w: 11 }, { at: .48, ang: -2.7, len: 110, w: 9 }, { at: .7, ang: -2.5, len: 120, w: 9 }, { at: .95, ang: -2.2, len: 100, w: 7 }],
    pad: 74, maxDepth: 3, fill: 1, vines: 5,
  }, { notan });

  // the pine grips the rock: roots spread from the foot of the trunk over the cliff top
  for (const pts of [[[98, 712], [80, 714], [62, 720, 1], [44, 718]], [[134, 714], [152, 720], [172, 728]], [[110, 718], [104, 726], [94, 730]]]) figLine(c.l, pts, { w: 4.2, alpha: .85, rgb: '24,19,14', press: 1, tail: 'taper', head: 1, seed: pts.length * 7 });
  // growth on the cliff top: shrubs at the left and by the roots, grass along the lip (not in front of the figures)
  if (!notan) {
    const g = rng(41);
    shrub(c, g, 22, 690, 34); shrub(c, g, 58, 684, 26, { tone: .7 }); shrub(c, g, 170, 722, 22);
    for (const [x, y, h] of [[8, 704, 14], [76, 690, 10], [150, 712, 12], [196, 726, 9], [206, 744, 8], [356, 752, 9], [364, 754, 7], [40, 724, 10]]) grass(c, g, x, y, h);
  }

  // the scholar at the lip, looking out; the boy with the qin a step behind
  figure(c, ATTENDANT_QIN, { x: 262, y: 752, h: 54, seed: 7, depth: .06, ground: .55 });
  figure(c, SCHOLAR, { x: 318, y: 757, h: 82, seed: 8, depth: .05, lean: .03, ground: .55 });

  if (!notan) {
    // the reveal's washes-only stage must not contain the inscription or the seal (they come strictly last)
    c.washesStage = Object.assign(document.createElement('canvas'), { width: c.canvases.wash.width, height: c.canvases.wash.height });
    c.washesStage.getContext('2d').drawImage(c.canvases.wash, 0, 0);
    poem(c);
  }
}
