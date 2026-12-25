// A lotus leaf for the simulated sheet (kit/inkpaper.js), painted with the hair brush (kit/brush/bristle.js).
// What makes a painted lotus leaf read at a glance is its SILHOUETTE — one broad tilted disc with a gently waving
// rim, never notched — then the veins from the navel, then the tone: the near half wet and dark, the far half pale
// and dry. The painter keeps the brush inside the leaf (o.mask: hairs past the rim are in the air), so the rim is
// one continuous edge whatever the strokes inside do. Three stroke plans:
//   plan 'wedge'  — eight to ten broad side-brush drags from beyond the rim in toward the navel, lifting as they go
//                   (the textbook 扇形 fan): wet and dark where they land at the rim, broken and dry by the middle
//                   (a clean white disc round the navel reads as a flower's eye); the brush tip runs one edge of
//                   each, so dark ribs run between them.
//   plan 'across' — four or five broad strokes laid ACROSS the tilted disc, far to near, overlapping wet.
//   plan 'swing'  — five pivot swings round the navel (07.12: reads as a four-petal flower; kept for the record).
// While wet: dark touches into the near folds (破墨) and the near rim drawn as its own wet line; when damp: veins
// from the navel, some broken, fading before the rim; last the navel ring.
//   inkLeaf({ cx, cy, rx, ry, rot, seed, t0, wet, tone, dryness, n (wedges), veins, edge (px of soft rim), blooms, plan, navel: [x, y] (fractions of rx, ry), tear: { a, k0, w } })
//     → [{ t, paint(dep) }];  leafPath(same) → Path2D
import { bristleStroke, bristleSweep } from '../../../kit/brush/bristle.js';
import { rng } from '../../../kit/brush/brush.js';
import { noise } from '../../../kit/brush/ink.js';

// the outline as a path (for the depth layer and for clearing what the leaf covers)
export function leafPath(o) {
  const { at, rimK } = frame(o), p = new Path2D();
  for (let k = 0; k <= 180; k++) { const phi = k / 180 * 2 * Math.PI, [x, y] = at(phi, rimK(phi)); k ? p.lineTo(x, y) : p.moveTo(x, y); }
  p.closePath(); return p;
}

export function inkLeaf(o) {
  const { rx, ry, seed = 1, t0 = 0, wet = 1, tone = 1, dryness = 1, plan = 'wedge' } = o;
  const r = rng(seed), ev = [], { toPage, radius, rimK, at, spoke, nearness, mask } = frame(o);

  const look = nf => ({ water: (1 + .3 * nf) * wet, ink: (.05 + .1 * nf) * tone, tip: (.25 + .45 * nf) * tone, dry: (.95 - .75 * nf) * dryness, dryAt: .3, mask });

  if (plan === 'wedge') {
    const n = o.n ?? 8 + Math.floor(r() * 3), a0 = r() * 2 * Math.PI;
    for (let i = 0; i < n; i++) {
      const a = a0 + (i + (r() - .5) * .7) * 2 * Math.PI / n, nf = nearness(a), bend = (r() - .5) * .14;
      const inner = .04 + r() * .07, size = (1.2 + .3 * r()) * radius(a) * Math.PI / n, tipSide = r() < .5 ? 1 : -1;
      const L = look(nf), kInk = .7 + .7 * r(), kDry = .7 + .6 * r();
      const k0 = nf < .3 && r() < .5 ? .88 + .08 * r() : 1.12;
      const pts = [[...spoke(a, k0), 1], [...spoke(a + bend * .3, .8), .9], [...spoke(a + bend * .7, .45), .5], [...spoke(a + bend, inner), .12]];
      ev.push({ t: t0 + i * 5, paint: dep => bristleStroke(dep, pts, { size, ...L, ink: L.ink * kInk, tip: Math.min(1, L.tip * kInk), dry: L.dry * kDry,
        tipSide, splay: .35, round: .3, rag: .03 * rx, seed: seed * 31 + i }) });
    }
  } else if (plan === 'across') {
    const n = 4 + Math.floor(r() * 2), size = .62 * ry * 2 / n;
    for (let j = 0; j < n; j++) {
      const v = -.82 + 1.62 * (j + (r() - .5) * .3) / (n - 1), hw = rx * Math.sqrt(Math.max(.05, 1 - v * v)) * 1.12;
      const dir = j % 2 ? -1 : 1, bow = (r() - .5) * .16 * ry, nf = (v + 1) / 2;
      const pts = [-1, -.5, 0, .5, 1].map(u => [...toPage(dir * u * hw, v * ry + bow * (1 - u * u)), .85 + .15 * (1 - u * u)]);
      ev.push({ t: t0 + j * 10, paint: dep => bristleStroke(dep, pts, { size, ...look(nf),
        tipSide: dir, splay: .35, round: .3, rag: .03 * rx, seed: seed * 31 + j }) });
    }
  } else {
    // five pivot swings round the navel: the heel turns near the navel, the tip runs the rim
    const n = 5, w = Array.from({ length: n }, () => .7 + r() * .9), sum = w.reduce((a, b) => a + b, 0);
    let phi = -Math.PI / 2 + (r() - .5) * .8;
    const gapAt = new Set([Math.floor(r() * n), Math.floor(r() * n), Math.floor(r() * n)]);
    for (let i = 0; i < n; i++) {
      const span = w[i] / sum * 2 * Math.PI;
      const a0 = phi - (gapAt.has((i + n - 1) % n) ? -.035 : .05), a1 = phi + span + (gapAt.has(i) ? -.035 : .05);
      phi += span;
      const nf = nearness((a0 + a1) / 2), dir = r() < .5 ? 1 : -1, prof = [.86, .97, 1, 1, .95, .82], heel = [], tipP = [];
      prof.forEach((pr, k) => {
        const a = dir > 0 ? a0 + (a1 - a0) * k / 5 : a1 - (a1 - a0) * k / 5;
        heel.push(at(a, .1 + .04 * (noise(k * .7 + i * 3, seed + 5) - .5)));
        tipP.push(at(a, .1 + (rimK(a) - .1) * pr));
      });
      ev.push({ t: t0 + i * 8, paint: dep => bristleSweep(dep, heel, tipP, {
        size: .52 * rx, water: (1.2 + .35 * nf) * wet, ink: .1 + .18 * nf, tip: .5 + .45 * nf,
        dry: .3 - .18 * nf, dryAt: .22, splay: .4, round: .25, rag: .03 * rx, seed: seed * 31 + i }) });
    }
  }
  if (plan !== 'swing') {
    // the near rim: its own wet line, the tip on the edge, laid while the leaf is wet so it melts inward
    const a0 = .12 * Math.PI + r() * .2, a1 = .88 * Math.PI - r() * .2;
    const rim = Array.from({ length: 7 }, (_, k) => { const a = a0 + (a1 - a0) * k / 6; return [...at(a, rimK(a) - .02), k === 0 || k === 6 ? .3 : .8]; });
    ev.push({ t: t0 + 45, paint: dep => bristleStroke(dep, rim, { size: .022 * rx, water: .8 * wet, ink: .3 * tone, tip: .75 * tone, tipSide: 1,
      dry: .3, splay: .4, round: .4, rag: 2, mask, seed: seed * 31 + 25 }) });
  }
  // while still damp (by ~140 steps most carbon has bound to the fibre and will not move): a few touches of nearly
  // clear water into the dark near half (in the pale far half there is too little carbon to
  // push: nothing shows) — the water pushes the carbon out to a dark, ragged front (a backrun, 水渍): the leaf's surface breathes instead of grading smoothly like an airbrush
  for (let i = 0; i < (o.blooms ?? 0); i++) {
    const a = Math.PI / 2 + (r() - .5) * 2.4, k = .35 + r() * .4, da = (r() < .5 ? 1 : -1) * (.12 + r() * .1);
    const pts = [[...spoke(a, k), .7], [...spoke(a + da * .5, k + .04), 1], [...spoke(a + da, k + .02), .6]];
    ev.push({ t: t0 + 50 + i * 8, paint: dep => bristleStroke(dep, pts, { size: .06 * rx, water: 1.8 * wet, ink: .015, tip: .02,
      dry: 0, splay: .4, round: .6, rag: 2, mask, seed: seed * 31 + 70 + i }) });
  }
  // while wet: dark ink touched into the near folds, from the rim inward
  for (let k = 0; k < 3; k++) {
    const a = Math.PI / 2 + (k - 1) * .75 + (r() - .5) * .4, k0 = .8 + r() * .15;
    ev.push({ t: t0 + 35 + k * 5, paint: dep => bristleStroke(dep, [[...at(a, k0), .9], [...at(a + .04, k0 - .2), .7], [...at(a + .03, k0 - .42), .2]],
      { size: .045 * rx, water: 1.2 * wet, ink: .85 * tone, tip: tone, dry: .25, splay: .5, round: .4, rag: 2, mask, seed: seed * 31 + 20 + k }) });
  }
  // when damp: veins from the navel, a few broken, fading before the rim
  const veins = o.veins ?? 7 + Math.floor(r() * 3);
  for (let k = 0; k < veins; k++) {
    const a = -Math.PI + (k + .3 + r() * .4) * 2 * Math.PI / veins, nf = nearness(a);
    const end = .72 + r() * .18, brk = r() < .4 ? .3 + r() * .2 : 0;
    const seg = (k0, k1, sd) => ev.push({ t: t0 + 300 + k * 3, paint: dep => bristleStroke(dep,
      [[...spoke(a, k0), .5], [...spoke(a + .03, (k0 + k1) / 2), .7], [...spoke(a + .05, k1), .1]],
      { size: .01 * rx + .5, water: .75, ink: (.6 + .35 * nf) * tone, tip: (.85 + .15 * nf) * tone, dry: .3, splay: .3, round: .2, rag: .5, seed: sd }) });
    if (brk) { seg(.05, brk, seed * 31 + 40 + k); seg(brk + .07, end, seed * 31 + 60 + k); } else seg(.05, end, seed * 31 + 40 + k);
  }
  // the navel: a small ring pressed with the tip
  const N = spoke(0, 0), q = .018 * rx;
  ev.push({ t: t0 + 340, paint: dep => bristleStroke(dep, [[N[0] - q, N[1], .5], [N[0], N[1] - q * .7, .7], [N[0] + q, N[1], .6], [N[0], N[1] + q * .6, .5], [N[0] - q * .8, N[1], .3]],
    { size: .006 * rx + .5, water: .7, ink: .9 * tone, dry: .4, round: .2, rag: .3, seed: seed * 31 + 90 }) });
  return ev;
}

// the leaf's frame: x along the long axis, +y toward the viewer (the near half); the rim waves a little
function frame({ cx, cy, rx, ry, rot, seed = 1, navel = [0, 0], tear = null, edge: soft = 1.5 }) {
  const cr = Math.cos(rot), sr = Math.sin(rot);
  const toPage = (x, y) => [cx + x * cr - y * sr, cy + x * sr + y * cr];
  const radius = phi => 1 / Math.hypot(Math.cos(phi) / rx, Math.sin(phi) / ry);
  const rimK = phi => 1 + .05 * Math.sin(5 * phi + seed) + .05 * (noise(phi * 1.3 + 7, seed) - .5);
  const at = (phi, k) => { const R = radius(phi) * k; return toPage(Math.cos(phi) * R, Math.sin(phi) * R); };
  const nearness = phi => (Math.sin(phi) + 1) / 2;
  // a spoke: from the navel (off centre: the leaf is a shallow cup, tilted) out to the rim at angle phi; k = 1 at the
  // rim (an umbrella's ribs meet in the middle, a tilted leaf's do not)
  const N = [navel[0] * rx, navel[1] * ry];
  const spoke = (phi, k) => { const R = radius(phi); return toPage(N[0] + k * (Math.cos(phi) * R - N[0]), N[1] + k * (Math.sin(phi) * R - N[1])); };
  // the leaf's shape: 1 inside the (wandering, hair-ragged) rim, 0 outside; crisp on the near side, lost toward the
  // far side; a tear (a V from the rim in) where the wind split it
  const mask = (px, py) => {
    const dx = px - cx, dy = py - cy, x = dx * cr + dy * sr, y = -dx * sr + dy * cr;
    const phi = Math.atan2(y, x), R = radius(phi) * rimK(phi) + .012 * rx * (noise(phi * rx * .09, seed + 11) - .5) + .015 * rx * (noise(phi * 6, seed + 13) - .5);
    const d = Math.hypot(x, y);
    if (tear) { const da = Math.atan2(Math.sin(phi - tear.a), Math.cos(phi - tear.a)), rr = d / R; if (rr > tear.k0 && Math.abs(da) < tear.w * (rr - tear.k0) / (1 - tear.k0)) return 0; }
    const edge = soft + 9 * Math.pow(1 - nearness(phi), 3);
    return Math.min(1, Math.max(0, (R - d) / edge + .5));
  };
  return { toPage, radius, rimK, at, spoke, nearness, mask };
}
