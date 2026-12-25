// A lotus stem for the simulated sheet (kit/inkpaper.js): pulled with the brush upright (中锋) in two or three pulls,
// from the top DOWN — the brush lands pressed where the stem meets the pod or the bud (pulled up, it ran dry there:
// a thin pale neck under a heavy pod) and runs out toward the water; it is reloaded where a pull ends, so the line
// breaks there — then, when it is damp, the thorns as quick touches
// of the tip on either side, leaning down the stem. o.mask keeps the brush off what stands in front of the stem (the
// bird) and stops it at the rim of the leaf it carries, the way a painter leaves the gap.
//   inkStem(pts (bottom first), { w, tone, seed, thorns, t0, mask }) → [{ t, paint(dep) }]
import { bristleStroke } from '../../../kit/brush/bristle.js';
import { rng } from '../../../kit/brush/brush.js';

export function inkStem(bottomFirst, { w = 5, tone = 1, seed = 1, thorns = 14, t0 = 0, mask } = {}) {
  const r = rng(seed * 7 + 3), ev = [], pts = [...bottomFirst].reverse();
  const A = [0];
  for (let i = 1; i < pts.length; i++) A.push(A[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const L = A[A.length - 1];
  const along = d => {
    let i = 0; while (i < pts.length - 2 && A[i + 1] < d) i++;
    const t = (d - A[i]) / ((A[i + 1] - A[i]) || 1), ux = pts[i + 1][0] - pts[i][0], uy = pts[i + 1][1] - pts[i][1], ul = Math.hypot(ux, uy) || 1;
    return { p: [pts[i][0] + ux * t, pts[i][1] + uy * t], u: [ux / ul, uy / ul] };
  };
  // the pulls: the brush lands pressed, runs full, eases where it lifts. A thin brush needs its hairs packed
  // close (the default count leaves gaps between them: a pale, streaky line), and little water: a wet line dries
  // with its carbon carried to the edges (a coffee ring) and reads as a pipe
  const cuts = [0, ...(L > 300 ? [L * (.35 + r() * .1), L * (.68 + r() * .1)] : [L * (.5 + r() * .1)]), L];
  for (let k = 0; k < cuts.length - 1; k++) {
    const a = cuts[k] + (k ? 2 + r() * 3 : 0), b = cuts[k + 1], P = [];
    for (let d = a; d < b; d += 30) P.push(d);
    P.push(b);
    const pull = P.map(d => { const f = (d - a) / (b - a); return [...along(d).p, (k ? Math.min(1, .7 + 1.5 * f) : 1) * (1 - .35 * Math.max(0, f - .8) / .2)]; });
    ev.push({ t: t0 + k * 6, paint: dep => bristleStroke(dep, pull, { size: w * .5 * (1 - .08 * k), water: .5, ink: .95 * tone, tip: 1,
      dry: 1.1, dryAt: .45, splay: .45, round: .7, rag: 1.5, n: Math.round(w * 5), mask, seed: seed * 13 + k }) });
  }
  // the thorns: short fat touches of the tip growing out of the edge, leaning down the stem (detached ticks read as
  // hooks)
  let side = r() < .5 ? 1 : -1, j = 0;
  for (let d = 12 + r() * 10; d < L - 10; d += L / thorns * (.6 + r() * .8)) {
    const { p: [x, y], u: [ux, uy] } = along(d), nx = -uy * side, ny = ux * side, s = .8 + w * .12;
    const px = x + nx * w * .3, py = y + ny * w * .3, dx = (nx * 1.7 + ux * .9) * s, dy = (ny * 1.7 + uy * .9) * s;
    const touch = [[px, py, .9], [px + dx * .5, py + dy * .5, .6], [px + dx, py + dy, .15]];
    ev.push({ t: t0 + 200 + j++, paint: dep => bristleStroke(dep, touch, { size: 1.05 * s, water: .55, ink: .85 * tone, tip: 1,
      dry: .2, splay: .1, round: .5, rag: .3, mask, seed: seed * 13 + 50 + j }) });
    if (r() < .7) side = -side;
  }
  return ev;
}
