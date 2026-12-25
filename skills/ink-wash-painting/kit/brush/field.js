// Strokes as a FIELD, not as an outline (after Ciallo / Krita-style brush engines; tested in a stroke lab against the
// offset-rail strokes of ink.js and hairy.js). For every pixel the nearest point of the centreline gives
//   d  distance outside the brush edge (device px; < 0 inside)
//   u  0..1 along the stroke (entry → exit),  s  the same in design units
//   v  -1..1 across it (signed, in brush widths: ±1 = the edges)
// and the ink there is a function shade(d, u, v, s, chain) of those coordinates. What that removes by construction:
// - no rail twist: where the width exceeds the turning radius, offset rails crossed into loops, spikes and holes;
//   a distance field simply overlaps itself
// - no stacked alpha: inside one body the coverage is united by MAX and the body is composited ONCE, so self-
//   overlaps, forks and joints never darken into seams, rings or blots
// - texture without geometry: dry streaks, darker edges, ink running out are functions of (u, v), continuous
//   along the stroke and across forks; a bristle model costs nothing extra
// - antialiasing from the distance itself (no blur pass)
// Texture is decided per CHUNK (a few widths of one chain): inside a chunk the nearest point wins (so the dry
// streaks of one pass are not filled in by its neighbouring segments); chunks and chains are blended by how deep
// inside each the pixel lies, so the most interior part decides and every change is soft (a max filled the dry
// streaks wherever a branch overlapped its trunk and drew the branch inside the wood). For SEPARATE strokes that
// cross, call fieldBody once per stroke: each is composited on its own, as ink over ink.
// The reveal: if the ink context has a time recorder (kit/brush/inktime.js), every chain also writes WHEN it is
// drawn, running entry → exit along u, so the line travels in the reveal.
import { noise } from './ink.js';

const clamp01 = x => (x < 0 ? 0 : x > 1 ? 1 : x);

// chains: [{ P: [[x, y], …], W: [full width at each point], seed? }]  (kit/brush/tree.js chains work as they are)
// shade: (d, u, v, s, chain, D) → ink alpha 0..1, D = distance to the whole body's edge in design units (< 0 inside;
// use it for rims); use cov(d) for the edge. rgb: 'r,g,b'; opacity: the body's alpha
export function fieldBody(g, chains, { rgb, opacity, shade, chunkWidths = 3, rough = 0 }) {
  if (!rgb || opacity === undefined || !shade) throw new Error('fieldBody: rgb, opacity and shade are required');
  const m = g.getTransform(), S = Math.hypot(m.a, m.b);
  const dev = ([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f];
  // bounding box of the whole body in device px
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  const C = chains.filter(ch => ch.P.length > 1).map(ch => {
    const P = ch.P.map(dev), R = ch.W.map(w => w / 2 * S);
    const A = [0];
    for (let i = 1; i < P.length; i++) A.push(A[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
    P.forEach(([x, y], i) => { const r = R[i] * (1 + rough) + 2; x0 = Math.min(x0, x - r); y0 = Math.min(y0, y - r); x1 = Math.max(x1, x + r); y1 = Math.max(y1, y + r); });
    return { ch, P, R, A, L: A[A.length - 1] || 1 };
  });
  if (!C.length) return;
  x0 = Math.max(0, Math.floor(x0)); y0 = Math.max(0, Math.floor(y0));
  x1 = Math.min(g.canvas.width, Math.ceil(x1)); y1 = Math.min(g.canvas.height, Math.ceil(y1));
  const bw = x1 - x0, bh = y1 - y0;
  if (bw <= 0 || bh <= 0) return;
  const acc = new Float32Array(bw * bh), wsum = new Float32Array(bw * bh), wbest = new Float32Array(bw * bh), when = new Float32Array(bw * bh);
  const rec = g.__inkTime;                                               // the reveal's time recorder, if any
  // pass 1: the distance to the edge of the WHOLE body (min over every chain). Rims and edge effects are read from
  // it, so a branch's rim never shows inside the trunk it grows from (per-chain rims drew rings at every joint)
  const body = new Float32Array(bw * bh).fill(1e9);
  for (const c of C) for (let i = 0; i < c.P.length - 1; i++) {
    const [ax, ay] = c.P[i], [bx, by] = c.P[i + 1], ra = c.R[i], rb = c.R[i + 1];
    const pad = Math.max(ra, rb) * (1 + rough) + 2;
    const sx0 = Math.max(x0, Math.floor(Math.min(ax, bx) - pad)), sx1 = Math.min(x1, Math.ceil(Math.max(ax, bx) + pad));
    const sy0 = Math.max(y0, Math.floor(Math.min(ay, by) - pad)), sy1 = Math.min(y1, Math.ceil(Math.max(ay, by) + pad));
    const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy + 1e-9;
    for (let y = sy0; y < sy1; y++) for (let x = sx0; x < sx1; x++) {
      const px = x + .5 - ax, py = y + .5 - ay, t = clamp01((px * dx + py * dy) / L2);
      const d = Math.hypot(px - t * dx, py - t * dy) - (ra + (rb - ra) * t), o = (y - y0) * bw + (x - x0);
      if (d < body[o]) body[o] = d;
    }
  }

  for (const c of C) {
    const t0 = rec ? rec.next() : 0, dur = rec ? rec.dur : 0;
    // chunks a few widths long: long enough to hide their borders (texture is continuous in u), too short to
    // cover themselves
    const maxR = Math.max(...c.R), step = Math.max(8, chunkWidths * 2 * maxR);
    let a = 0;
    while (a < c.P.length - 1) {
      let b = a + 1;
      while (b < c.P.length - 1 && c.A[b] - c.A[a] < step) b++;
      paintChunk(c, Math.max(0, a - 1), Math.min(c.P.length - 1, b + 1), t0, dur);
      a = b;
    }
  }

  function paintChunk(c, ia, ib, t0, dur) {
    let cx0 = Infinity, cy0 = Infinity, cx1 = -Infinity, cy1 = -Infinity;
    for (let i = ia; i <= ib; i++) {
      const r = c.R[i] * (1 + rough) + 2, [x, y] = c.P[i];
      cx0 = Math.min(cx0, x - r); cy0 = Math.min(cy0, y - r); cx1 = Math.max(cx1, x + r); cy1 = Math.max(cy1, y + r);
    }
    cx0 = Math.max(x0, Math.floor(cx0)); cy0 = Math.max(y0, Math.floor(cy0));
    cx1 = Math.min(x1, Math.ceil(cx1)); cy1 = Math.min(y1, Math.ceil(cy1));
    const w = cx1 - cx0, h = cy1 - cy0;
    if (w <= 0 || h <= 0) return;
    const best = new Float32Array(w * h).fill(1e9), bu = new Float32Array(w * h), bv = new Float32Array(w * h);
    for (let i = ia; i < ib; i++) {
      const [ax, ay] = c.P[i], [bx, by] = c.P[i + 1], ra = c.R[i], rb = c.R[i + 1];
      const pad = Math.max(ra, rb) * (1 + rough) + 2;
      const sx0 = Math.max(cx0, Math.floor(Math.min(ax, bx) - pad)), sx1 = Math.min(cx1, Math.ceil(Math.max(ax, bx) + pad));
      const sy0 = Math.max(cy0, Math.floor(Math.min(ay, by) - pad)), sy1 = Math.min(cy1, Math.ceil(Math.max(ay, by) + pad));
      const dx = bx - ax, dy = by - ay, L2 = dx * dx + dy * dy + 1e-9;
      for (let y = sy0; y < sy1; y++) for (let x = sx0; x < sx1; x++) {
        const px = x + .5 - ax, py = y + .5 - ay;
        const t = clamp01((px * dx + py * dy) / L2);
        const qx = px - t * dx, qy = py - t * dy, dist = Math.hypot(qx, qy);
        const r = ra + (rb - ra) * t;
        const k = (y - cy0) * w + (x - cx0);
        // the nearest point by distance to the EDGE (so a thick part is not overruled by a thin neighbour)
        const d = dist - r;
        if (d < best[k]) {
          best[k] = d;
          bu[k] = (c.A[i] + t * (c.A[i + 1] - c.A[i])) / c.L;
          // v is ACROSS the stroke. Past the very END of the chain (the caps) it is the perpendicular offset: the
          // distance to the end point bent every hair streak into rings round the end (pale U loops at the foot of
          // a plane). Everywhere else it is the distance to the nearest point, which stays continuous where a wide
          // stroke bends (the perpendicular jumped at every joint there and drew stairs)
          const cap = (t <= 0 && i === 0) || (t >= 1 && i === c.P.length - 2);
          bv[k] = cap ? (dx * py - dy * px) / Math.sqrt(L2) / Math.max(r, 1e-6) : Math.sign(dx * py - dy * px) * dist / Math.max(r, 1e-6);
        }
      }
    }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const k = y * w + x, d = best[k];
      if (d > 2 + rough * 20) continue;
      const u = bu[k], s = u * c.L / S;
      const o = (y + cy0 - y0) * bw + (x + cx0 - x0);
      const a = clamp01(shade(d, u, bv[k], s, c.ch, body[o] / S));
      // chunks are blended by how deep inside each one the pixel lies (|v| in widths): the most interior part
      // decides the texture, and the change between parts is soft. A plain max filled every dry streak where a
      // branch overlapped its trunk, so the branch's outline showed inside the wood as a smooth lens
      const wt = Math.exp(-7 * Math.abs(bv[k])) * (cov(d) + .02);   // a part that does not cover here has no say
      acc[o] += wt * a; wsum[o] += wt;
      if (wt > wbest[o]) { wbest[o] = wt; when[o] = t0 + u * dur; }
    }
  }

  for (let k = 0; k < acc.length; k++) acc[k] = wsum[k] > 0 ? acc[k] / wsum[k] : 0;
  // composite once: one body, one alpha
  const [cr, cg, cb] = rgb.split(',').map(Number);
  const im = new ImageData(bw, bh);
  for (let k = 0; k < acc.length; k++) {
    const o = k * 4;
    im.data[o] = cr; im.data[o + 1] = cg; im.data[o + 2] = cb; im.data[o + 3] = Math.round(acc[k] * opacity * 255);
  }
  const tmp = new OffscreenCanvas(bw, bh);
  tmp.getContext('2d').putImageData(im, 0, 0);
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(tmp, x0, y0); g.restore();
  if (rec) {
    for (let k = 0; k < acc.length; k++) {
      const o = k * 4, tv = Math.round(clamp01(when[k]) * 255);
      im.data[o] = im.data[o + 1] = im.data[o + 2] = tv; im.data[o + 3] = acc[k] > .02 ? 255 : 0;
    }
    tmp.getContext('2d').putImageData(im, 0, 0);
    rec.g.save(); rec.g.setTransform(1, 0, 0, 1, 0, 0); rec.g.drawImage(tmp, x0, y0); rec.g.restore();
  }
}

// antialiased coverage from the signed distance (device px)
export const cov = d => clamp01(.5 - d);

// A brush loaded with ink, as a shade function. Every look parameter is required:
//   body      ink density in the belly of the stroke (0..1); the wet middle is paler than the edges
//   edge      extra pigment pooling at the body's edge, the darker rim of real ink (0..1);  rimWidth  its width (units)
//   tipSide   where the brush tip runs: 0 = centred (中锋), ±1 = toward the v = ±1 edge (侧锋: that edge dark and crisp)
//   dryFrom   u where the brush starts to run dry;  dryness  how much paper the dry part shows (0..1)
//   streak    length of the dry streaks along the stroke (design units);  hairs  streaks across the brush
//   fade      ink lost from entry to exit (0..1);  rough  edge raggedness (fraction of the width)
export function inkShade(p) {
  const need = ['body', 'edge', 'rimWidth', 'tipSide', 'dryFrom', 'dryness', 'streak', 'hairs', 'fade', 'rough', 'seed'];
  const miss = need.filter(k => p[k] === undefined);
  if (miss.length) throw new Error(`inkShade: missing ${miss.join(', ')}`);
  return (d, u, v, s, ch, D) => {
    const seed = p.seed + (ch.seed || 0);
    // ragged edge: the brush edge breathes along the stroke (smooth in s, never per-pixel jitter)
    const rag = (noise(s / 9, seed + (v > 0 ? 3 : 7)) - .5) * 2 * p.rough;
    const dd = d - rag * Math.abs(v) * 6;
    const c = cov(dd);
    if (c <= 0) return 0;
    const av = Math.min(1, Math.abs(v)), side = clamp01(.5 + .5 * v * p.tipSide);
    const rim = Math.pow(clamp01(1 + D / p.rimWidth), 2) * p.edge;       // pigment pools at the body's edge
    const tip = p.tipSide ? (side * side) * .35 : 0;                       // the tip side carries more ink
    let a = p.body + (1 - p.body) * Math.min(1, rim + tip);
    a *= 1 - p.fade * u;
    // dry brush: hairs skip along their own slow noise; streaks long along s, narrow across v
    const dry = clamp01((u - p.dryFrom) / Math.max(.05, 1 - p.dryFrom)) * p.dryness * (1 - tip * 1.5);
    if (dry > 0) {
      const n = noise(s / p.streak, (v + 1) * p.hairs * .5 + seed) * .8 + noise(s / (p.streak * .2), (v + 1) * p.hairs + seed + 40) * .2;
      a *= clamp01((n - dry * .85) / .07);
    }
    return a * c;
  };
}
