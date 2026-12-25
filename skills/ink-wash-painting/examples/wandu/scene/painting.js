// 晚渡 — Evening ferry. An original hanging scroll in the Southern Song manner (Ma Yuan, Xia Gui: the river fans
// with willows and boats; Met 40092 "Boating by a Willow Bank" read at full size).
// Brief (神): the last crossing of the day — the river gone still and pale, the ferry halfway over, the village
// across the water settling under its hills, the mist rising off the water. Host: the old willow on the near bank
// leaning out over the river; guests: the village and its bridge on the far bank, the far hills; the eye's path: the
// porter waiting at the landing → the ferry → the village and the man on the bridge → the hills → the geese → the
// inscription in the sky's void upper left. Void ≈ 45%: the sky, the river, the lower right water, all one paper.
// Darkest: the ferry and its ferryman, the willow trunk, the near rock. Palest: the far range and the haze.
// Colour: a little ochre in the land, a cool grey in the hills, the seal.
import { rng } from '../../../kit/brush/brush.js';
import { stroke } from '../../../kit/brush/ink.js';
import { drawInscription } from '../../../kit/brush/text.js';
import { bareTree } from '../../tage/scene/trees.js';
import { willowTree } from '../../tage/scene/willow.js';
import { hill, farBank, nearBank, ripples, sedge, rootFoot, posts, stone } from './land.js';
import { cottages, fence, bridge, walker, farTree, smoke, pagoda } from './village.js';
import { ferry, skiff, porter } from './boats.js';
import { poly, glaze, occlude } from './layers.js';
import { captureInk, inkEvent, occluder } from './sheet.js';

// a skein of geese going south along the hills: each a body touch and two wing strokes, every wing at its own
// moment of the beat, the spacing uneven
function geese(c, list, notan) {
  if (notan) return;
  const r = rng(5);
  for (const [x, y, s] of list) {
    const up = r(), a = `rgba(36,34,32,${.55 + r() * .25})`;
    stroke(c.l, [[x - 2.4 * s, y], [x + 1.6 * s, y + .3 * s]], { wid: 1.3 * s, fun: q => 1 - q * .5, noi: .2, col: a, seed: x });
    for (const side of [-1, 1]) stroke(c.l, [[x, y], [x + 1.6 * s, y - side * (1 + up * 2) * s], [x + 3.2 * s, y - side * (2.5 - up * 3.5) * s]],
      { wid: .9 * s, fun: q => 1 - q * .7, noi: .3, col: a, seed: x + side * 3, dry: .3 });
  }
}

function inscription(c) {
  drawInscription(c, { text: '遠山收暮色', x: 92, y: 66, size: 24, step: 29, font: 'LXGW WenKai TC', weight: .035, seal: null });
  drawInscription(c, { text: '人語渡頭船', x: 60, y: 84, size: 24, step: 29, font: 'LXGW WenKai TC', weight: .035, seal: null });
  drawInscription(c, { text: '', x: 0, y: 0, size: 1, step: 1, seal: { x: 62, y: 262, size: 21, chars: ['江', '村', '晚', '渡'] } });
}

export function paintScene(c, notan) {
  // the hills, far → near: the pale range at the left, the great massif behind the village, its lower spur
  hill(c, { ridge: [[-10, 424], [40, 400], [96, 388], [150, 380], [204, 388], [262, 404], [330, 430]], base: 480, depth: .92, tone: .45, rgb: '100,108,116', seed: 3, drags: 6, crest: 5 }, notan);
  hill(c, { ridge: [[226, 478], [272, 432], [318, 392], [356, 352], [384, 318], [404, 300], [424, 290], [442, 262], [462, 244], [486, 240], [508, 256], [530, 278], [560, 290], [596, 286], [626, 298], [660, 314]], base: 530, depth: .78, tone: .9, rgb: '86,90,96', seed: 4, drags: 40, crest: 12 }, notan);
  hill(c, { ridge: [[404, 500], [440, 452], [480, 424], [522, 410], [566, 414], [604, 398], [660, 404]], base: 548, depth: .68, tone: .7, rgb: '92,94,92', seed: 5, drags: 12, crest: 9 }, notan);

  // a pagoda on the spur, its foot in the mist: the temple the village looks up to
  pagoda(c, 572, 420, 46, .7, notan);
  // the village's trees, behind the houses, rising out of the mist
  for (const [x, y, h, s] of [[386, 592, 60, 61], [520, 568, 74, 62], [624, 562, 66, 63], [470, 574, 52, 64], [580, 566, 58, 65], [420, 586, 46, 66], [350, 594, 40, 67]]) farTree(c, x, y, h, .58, s, notan);
  for (const [x, y, ang, len, s] of [[432, 580, -1.62, 46, 71], [566, 572, -1.45, 52, 72], [598, 570, -1.7, 40, 73], [356, 592, -1.5, 34, 74]]) bareTree(c, { x, y, ang, len, seed: s }, notan);
  // the far bank in two pieces with the creek between them, the bridge over it
  farBank(c, { top: [[150, 607], [200, 601], [250, 597], [302, 595]], bottom: [[150, 610], [200, 608], [250, 607], [302, 605]], depth: .58, seed: 8, fadeX: [150, 292] }, notan);
  farBank(c, { top: [[360, 592], [400, 580], [450, 568], [500, 562], [560, 558], [610, 554], [646, 554]], bottom: [[360, 605], [400, 607], [450, 609], [500, 612], [560, 614], [610, 616], [646, 618]], depth: .56, seed: 9, fadeX: [330, 372] }, notan);
  cottages(c, [[470, 576, 30, 'long', .6], [548, 582, 40, 'gable', .58], [404, 598, 44, 'long', .56], [446, 594, 32, 'gable', .56], [494, 590, 52, 'long', .56], [598, 584, 50, 'long', .57]], notan);
  fence(c, 520, 560, 600, .56, notan);
  smoke(c, 500, 572, 70, -.5, 3, notan); smoke(c, 600, 566, 56, -.6, 4, notan);
  skiff(c, { x: 576, y: 628, len: 38, deep: 4.5, tilt: .02, depth: .57, seed: 22 }, notan);
  bridge(c, { x0: 298, x1: 364, y: 605, rise: 11, depth: .56 }, notan);
  walker(c, 324, 593, 1.05, notan);
  skiff(c, { x: 96, y: 626, len: 42, deep: 5, tilt: 0, depth: .62, seed: 20 }, notan);
  ripples(c, [[470, 626, 12, 200, .45], [576, 636, 4, 40, .5], [96, 632, 4, 50, .4], [330, 614, 4, 40, .5]], notan);

  // the ferry halfway over, bow toward the village. It and the willow are painted on the simulated sheet: their
  // ink feathers into the wet paper and settles there (?layers: everything layered, for comparison)
  const onSheet = !notan && !location.search.includes('layers'), front = occluder();
  const sheet = (draw) => (onSheet ? captureInk(c, draw) : (draw(), null));
  const ferryInk = sheet(() => ferry(c, { x: 520, y: 806, len: 132, deep: 11, tilt: -.07, depth: .3, seed: 40 }, notan));
  ripples(c, [[514, 824, 9, 150, 1], [560, 980, 6, 140, .7], [250, 760, 3, 90, .5]], notan);

  // the near bank, the landing, the rock, the willow, the people waiting
  nearBank(c, { top: [[-10, 874], [28, 880], [60, 893], [88, 890], [118, 904], [150, 921], [176, 929], [204, 947], [234, 952], [258, 967], [282, 981], [304, 990], [324, 1001], [336, 1019], [358, 1030], [384, 1051], [402, 1064], [432, 1090], [470, 1106], [520, 1116], [580, 1132]], depth: .06, seed: 11 }, notan);
  ripples(c, [[330, 998, 5, 60, .8]], notan);

  // the host: the old willow leaning out over the water, its roots in the bank
  const willowInk = sheet(() => {
    willowTree(c, {
      trunk: [[142, 982], [146, 950], [150, 930], [158, 900], [176, 868], [196, 846], [206, 826], [212, 806]],
      w0: 26, head: [],
      dome: [262, 730, 170, 110],
      limbW: 14,
      limbs: [[-125, 150, .9, 210, 812], [-85, 150, 1, 212, 806], [-45, 150, .85, 208, 816], [-160, 110, .55, 192, 846], [-15, 130, .5, 200, 834], [-62, 100, .4, 178, 868]],
      knots: [[210, 816, 3], [176, 870, 4], [158, 916, 4]],
      hem: 900, wind: 4, keep: .72, perSite: 4, whipDepth: 2, backShare: .4,
      seed: 93,
    }, notan);
    rootFoot(c, 142, 980, 16, notan);
  });
  // river stones at the water's edge below the willow and by the landing, sunk in the bank, in front of its foot
  for (const [x, y, w, h, sd] of [[92, 918, 46, 20, 69], [128, 928, 26, 12, 70], [272, 984, 32, 15, 71], [60, 906, 20, 9, 72]]) front.add(stone(c, x, y, w, h, sd, notan));
  posts(c, [[318, 1004, 26, .08], [334, 1012, 18, -.05]], notan);
  sedge(c, [[30, 878, 5], [96, 893, 4], [304, 990, 6], [352, 1028, 7, 1.2], [404, 1064, 5], [462, 1106, 7, 1.2], [190, 942, 4, .8]], notan);
  if (!notan) {
    porter(c, 198, 982, 1.1, 105, notan, { pole: false, staff: true, robe: 'rgba(150,150,146,.9)' });
    porter(c, 228, 992, 1.15, 107, notan);
  }
  geese(c, [[316, 156, 3.4], [298, 165, 3.1], [283, 169, 3.3], [262, 178, 3], [247, 188, 3.2], [228, 191, 2.9], [208, 203, 3]], notan);
  // the ferry first, the willow when the ferry has settled (wet on wet they would run into each other)
  if (onSheet) c.sim = [inkEvent(ferryInk, 0, { water: .26, dry: .3, gain: 1.1 }), inkEvent(willowInk, 240, { water: .26, dry: .3, gain: 1.15, mask: front.canvas })];
  if (!notan) {
    c.washesStage = Object.assign(document.createElement('canvas'), { width: c.canvases.wash.width, height: c.canvases.wash.height });
    c.washesStage.getContext('2d').drawImage(c.canvases.wash, 0, 0);
    inscription(c);
  }
}
