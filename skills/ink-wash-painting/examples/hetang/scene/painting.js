// 荷塘 — Lotus pond. An original hanging scroll in the 写意 manner, on raw paper.
// Brief (神): the stillness after wind — a great leaf still tilting, a small dark bird on a bud's stem looking up.
// Host: the big leaf upper right, cut by the edge; guest: a seed pod low at the left (the summer's end answering
// the bud); depth: a far leaf floating pale in the mist at the lower left, the masses' diagonal answer to
// the host; the bird and the bud make the eye's path: from the leaf's dark rim down its stem, across to the bird, up
// its gaze to the rouge bud, out to the inscription in the void at the upper left. Darkest: the bird, the near rim
// of the big leaf, the pod's shadow side. Palest: the water (bare paper). Colour: the bud and the seal only.
// ?study=leaf (&broad): the leaf lab, four seeds; ?study=pod; ?study=bird.
import { rng } from '../../../kit/brush/brush.js';
import { figLine } from '../../../kit/brush/figure.js';
import { feathered } from '../../../kit/brush/feather.js';
import { drawInscription } from '../../../kit/brush/text.js';
import { leafTop, stem, bud, seedPod } from './lotus.js';
import { bird } from './bird.js';
import { inkLeaf, leafPath } from './inkleaf.js';
import { occlude, makeLayers, DW, DH } from './layers.js';
import { inkStem } from './inkstem.js';

function leafLab(c) {
  // four leaves, four seeds, same settings: a method has to hold for any seed, not just the one in the painting
  const r = rng(5);
  // ?study=leaf&broad: the same four with the broad side-brush wedges
  const broad = location.search.includes('broad');
  [[170, 200, 11], [470, 330, 12], [170, 640, 13], [470, 860, 14]].forEach(([x, y, sd], i) =>
    leafTop(c, r, { x, y, rx: 150, ry: 80, rot: (i % 2 ? .25 : -.3), n: 8, wet: .35, depth: .1, near: 1.9, seed: sd, blooms: 3, broad }));
}

// what stands in front of the sheet's stems: drawn at one unit a pixel, read as a mask when the sheet is painted
function occluder() {
  const cv = Object.assign(document.createElement('canvas'), { width: DW, height: DH }), g = cv.getContext('2d');
  let px = null;
  return {
    add: (path, pad = 0) => { g.fill(path); if (pad) { g.lineWidth = 2 * pad; g.stroke(path); } },
    mask: (x, y) => {
      px = px || g.getImageData(0, 0, DW, DH).data;
      const X = Math.round(x), Y = Math.round(y);
      return X < 0 || Y < 0 || X >= DW || Y >= DH ? 1 : 1 - px[(Y * DW + X) * 4 + 3] / 255;
    },
  };
}

// pale reeds low at the edges; the water itself is left as paper (a scatter of small dark dots for duckweed read
// as specks of dirt at the size of the painting)
function waterline(c) {
  feathered(c.w, 1.5, o => {
    for (const [x, y, h, a] of [[70, 1120, 150, -.08], [86, 1120, 110, .1], [560, 1120, 90, .14], [584, 1120, 130, -.05]])
      figLine(o, [[x, y], [x + Math.sin(a) * h * .5, y - h * .5], [x + Math.sin(a) * h * 1.2, y - h]], { w: 3, alpha: .35, rgb: '70,72,64', press: .2, tail: 'taper', head: .4, seed: x });
  }, 'multiply');
}

function inscription(c) {
  drawInscription(c, { text: '風定荷猶動', x: 82, y: 150, size: 25, step: 30, font: 'LXGW WenKai TC', weight: .035, seal: null });
  drawInscription(c, { text: '鳥閒水自清', x: 50, y: 172, size: 25, step: 30, font: 'LXGW WenKai TC', weight: .035, seal: null });
  drawInscription(c, { text: '', x: 0, y: 0, size: 1, step: 1, seal: { x: 50, y: 352, size: 22, chars: ['荷', '塘', '清', '夏'] } });
}

export function paintScene(c, notan) {
  const study = new URLSearchParams(location.search).get('study');
  if (study === 'leaf') return leafLab(c);
  if (study === 'pod') { const r = rng(4); [[160, 300, -1.9, .3], [460, 300, -2.3, .45], [300, 760, -1.57, .38]].forEach(([x, y, ang, open], i) => { stem(c, r, [[x, y + 260], [x + 6, y + 130], [x, y]], { seed: 50 + i, w: 6 }); seedPod(c, r, { x, y, h: 90, ang, open, seed: 60 + i }); }); return; }
  // the same leaf and stem as the simulated-paper lab (examples/inklab), for side-by-side comparison
  if (study === 'pair') { const r = rng(8); stem(c, r, [[362, 1120], [356, 960], [347, 760], [340, 560], [336, 400], [334, 350]], { seed: 41, w: 9, thorns: 14 }); return leafTop(c, r, { x: 320, y: 290, rx: 235, ry: 118, rot: -.3, n: 8, tone: 1.1, wet: .35, depth: .1, near: 1.9, seed: 42, blooms: 3, broad: true }); }
  if (study === 'bird') { const r = rng(3); stem(c, r, [[300, 1120], [304, 900], [312, 700], [322, 500]], { seed: 5, w: 8 }); return bird(c, { x: 300 + 40 * 3.2, y: 760, h: 320, flip: true }); }
  const r = rng(8);
  // depth at the foot: a far leaf floating flat on the water, seen at a grazing angle, pale in the mist and cut by the
  // left edge — the masses' diagonal answer to the host (the lower half was lines only: top-heavy), water without
  // drawing water, a ground for the pod. Painted first and from its own rng: behind the stems, the scene's running
  // sequence untouched
  // (layered: on the simulated sheet — ?farsim — the pale wet fan's raised lobes made it stand up instead of lying
  // flat on the water)
  const FAR = { cx: 70, cy: 1015, rx: 190, ry: 52, rot: .06, seed: 61 }, farOld = !location.search.includes('farsim');
  if (farOld) leafTop(c, rng(61), { x: 70, y: 1015, rx: 190, ry: 52, rot: .06, n: 7, tone: .5, wet: .45, depth: .45, near: Math.PI / 2, seed: 61, blooms: 0, broad: true, cup: .15, far: true });
  else { occlude(c, leafPath(FAR), .45); c.farLeaf = inkLeaf({ ...FAR, plan: 'wedge', navel: [.05, .35], tone: .45, wet: 1.2, dryness: .3, n: 6, veins: 4, edge: 5 }); }
  // its far rim lost in the mist: lifted off toward the back (a crisp edge all round made it a plate)
  c.w.save(); c.w.globalCompositeOperation = 'destination-out';
  const lost = c.w.createLinearGradient(0, 1015 - 60, 0, 1015 + 8);
  lost.addColorStop(0, 'rgba(0,0,0,.85)'); lost.addColorStop(1, 'rgba(0,0,0,0)');
  c.w.fillStyle = lost; c.w.fillRect(-20, 1015 - 70, 320, 78); c.w.restore();
  // stems: on the simulated sheet, the brush kept off what stands in front of them (the bird, the great leaf), or
  // with ?old layered as before. The layered stems are still drawn — into scratch layers — so the scene's running
  // random sequence (the pod, the bud) is untouched
  const old = location.search.includes('old'), ghost = old ? c : makeLayers(1), front = occluder(), sim = [];
  const stemOf = (pts, o) => { stem(ghost, r, pts, o); if (!old) sim.push(...inkStem(pts, { ...o, t0: 60, mask: front.mask })); };
  // the guest, low at the left: a seed pod on a long stem leaning out of the water — the summer's end answering the
  // bud, and the one dark accent of the lower left
  stemOf([[216, 1120], [210, 1040], [196, 960], [176, 892], [156, 849]], { seed: 21, w: 5.5, tone: .8, thorns: 9 });
  seedPod(c, r, { x: 154, y: 846, h: 66, ang: -2.15, open: .38, depth: .15, seed: 22 });
  // the bud's stem: from the water at the right, leaning left as it rises, crossing the great stem low down
  stemOf([[470, 1120], [452, 1010], [418, 880], [370, 760], [326, 660], [303, 607]], { seed: 31, w: 6.5, thorns: 16 });
  bud(c, r, { x: 301, y: 604, h: 84, lean: -.18, seed: 33 });
  // host: the great leaf, tilted hard as the wind left it and cut by the frame, its stem rising from the water
  // and vanishing under its near rim. The leaf goes on the sheet too: here only what it covers is cleared and its
  // place in the depth (near) set
  stemOf([[400, 1120], [414, 960], [432, 800], [458, 620], [490, 460], [512, 380]], { seed: 41, w: 9, thorns: 22 });
  const LEAF = { cx: 500, cy: 250, rx: 300, ry: 150, rot: -.38, seed: 42 };
  if (old) leafTop(c, r, { x: 500, y: 250, rx: 300, ry: 150, rot: -.38, n: 8, tone: 1.1, wet: .35, depth: .1, near: 1.9, seed: 42, blooms: 3, broad: true });
  else {
    occlude(c, leafPath(LEAF), .1); front.add(leafPath(LEAF));
    c.sim = [...(c.farLeaf || []), ...inkLeaf({ ...LEAF, plan: 'wedge', navel: [.06, .3], tear: { a: -Math.PI / 2 - .9, k0: .72, w: .06 } }), ...sim];
  }
  // the bird: on the great stem, looking up and left along its beak at the bud
  const perched = bird(c, { x: 438 - 40 * 1.25, y: 786, h: 125 });
  front.add(perched.body, 1);
  waterline(c);
  if (!notan) {
    c.washesStage = Object.assign(document.createElement('canvas'), { width: c.canvases.wash.width, height: c.canvases.wash.height });
    c.washesStage.getContext('2d').drawImage(c.canvases.wash, 0, 0);
    inscription(c);
  }
}
