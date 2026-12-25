// Rock mechanics — a boulder as PLANES (斧劈皴, Ma Yuan / Xia Gui). Canvas-level: each call paints on one 2D context;
// a scene composes them on its layers (wash / wet / ink). Every mark is a FIELD stroke (kit/brush/field.js), shaded
// per pixel by brushShade — a loaded side brush, not a smooth ribbon.
//
//   brushShade(p)                             shade function: hair streaks of tone, pale heel, pooled rim, dry exit
//   slab(g, s, look) / wedge(g, s, look)      one broad plane stroke / one axe chop   s = { x, y, ang, len, wid, bend, seed }
//   planeStrokes(r, face, p) → strokes        broad strokes that BUILD a plane (cover < 1: silk between them), lit lip left
//   wedgeStrokes(r, face, p) → strokes        short axe chops in clustered rows on a lit plane
//   ridge(g, r, pts, look)                    the contour of a ridge: long wet runs, rare breaks
//   faceWash(g, face, rgb, a0, a1)            flat under-tone, darker at the edge the plane hangs from
//   mossDots(g, r, pts, p)                    苔点 in clusters of 2-4
//   upperEdges(poly, dir, thr) → polylines    edges whose outward normal·fall < thr (default: against the fall;
//                                             dir π/2, thr .45: a silhouette's top and sides, not its foot)
//
// Seen in Ma Yuan's 踏歌图 at the scan's full resolution (Palace Museum; Commons 3840 px) — the rules:
//  - a dark plane is a few BROAD wet strokes laid side by side down its fall, overlapping into one mass; inside it
//    only faint long streaks of the hairs show; it ends in dry streaks at its foot
//  - a ridge is read by a LIT LIP: outside, a thin dark contour; then a narrow band of bare silk; then the dark
//    plane below it — not by a thick outline drawn on the edge
//  - lit planes carry short axe chops: broad stubby wedges (2-3.5 × as long as wide), one edge straight and sharp,
//    the other feathering into dry hairs, in parallel rows; the rest is silk
//  - edges are crisp but fibrous; a vector-smooth edge (Paint) or a blur (airbrush) both read as fake
//  - the clefts carry the darkest ink; moss dots sit in clusters on the ridges
// Placement (Leonxlnx/shanshui rock.js): marks go where the FORM asks for them (here: from the edge a plane hangs
// from, decaying down its fall), never uniformly.
import { fieldBody, cov } from './field.js';
import { noise, gnoise } from './ink.js';

const clamp01 = x => (x < 0 ? 0 : x > 1 ? 1 : x);
const lerp = (a, b, t) => a + (b - a) * t;

export function inPoly([x, y], P) {
  let ins = false;
  for (let i = 0, j = P.length - 1; i < P.length; j = i++) {
    const [xi, yi] = P[i], [xj, yj] = P[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) ins = !ins;
  }
  return ins;
}

const signedArea = P => P.reduce((s, p, i) => { const q = P[(i + 1) % P.length]; return s + p[0] * q[1] - q[0] * p[1]; }, 0) / 2;

export function upperEdges(poly, dir, thr = -.25) {
  const D = [Math.cos(dir), Math.sin(dir)], cw = signedArea(poly) > 0, runs = [];
  let run = null;
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i], b = poly[(i + 1) % poly.length], l = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (l < 1e-6) continue;
    const nx = (cw ? -1 : 1) * -(b[1] - a[1]) / l, ny = (cw ? -1 : 1) * (b[0] - a[0]) / l;   // outward (y down)
    if (nx * D[0] + ny * D[1] < thr) { if (!run) runs.push(run = [a]); run.push(b); } else run = null;
  }
  return runs;
}

export const resample = (pts, step) => {
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[i + 1], n = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / step));
    for (let k = 0; k < n; k++) out.push([lerp(ax, bx, k / n), lerp(ay, by, k / n)]);
  }
  if (pts.length) out.push(pts[pts.length - 1].slice(0, 2));
  return out;
};

// A side brush loaded with ink. Every look parameter is required:
//   body        ink in the belly (0..1)
//   streakTone  how much the hairs vary in tone along the stroke (0 = flat, .3 = clear long streaks)
//   hairs       streaks across the brush;  streak  their length along it (design units)
//   tipSide     ±1: which edge the tip runs on (v = ±1): dark and crisp there;  heel  how much paler the other edge is
//   edge        pigment pooled at the body's rim (0..1);  rimWidth  its width (design units)
//   dryFrom     u where the brush starts to run dry;  dryness  how much silk the dry part shows;  fade  ink lost to the exit
//   rough       fibrous edge (fraction): a slow wobble and a fine fibre scale, stronger on the heel
//   optional: lift (.2) the end fraction where it leaves hair by hair; fadeIn (0) a soft landing over that fraction
export function brushShade(p) {
  const need = ['body', 'streakTone', 'hairs', 'streak', 'tipSide', 'heel', 'edge', 'rimWidth', 'dryFrom', 'dryness', 'fade', 'rough', 'seed'];
  const miss = need.filter(k => p[k] === undefined);
  if (miss.length) throw new Error(`brushShade: missing ${miss.join(', ')}`);
  return (d, u, v, s, ch, D) => {
    const seed = p.seed + (ch.seed || 0), side = clamp01(.5 + .5 * v * p.tipSide);
    const sd = v > 0 ? 3 : 7;
    const rag = (gnoise(s / 7, seed + sd + .5) - .5) * 2 + (gnoise(s / 1.6, seed + sd + 10.5) - .5) * .8;   // gradient noise (off the lattice row): value noise's plateaus made the edge a staircase
    const c = cov(d - rag * p.rough * Math.abs(v) * 6 * (1.4 - side * .8));
    if (c <= 0) return 0;
    const hair = .7 * gnoise(s / p.streak, (v + 1) * p.hairs + seed) + .3 * gnoise(s / (p.streak * .25), (v + 1) * p.hairs * 2.3 + seed + 40);   // gradient noise: value noise stepped the dry edges at every cell
    let a = p.body * (1 - p.streakTone * (1 - hair) * 1.6 * (.35 + .65 * u));   // the hairs show more as it empties
    a *= 1 - p.heel * (1 - side);
    // the pooled rim belongs to the wet body: it goes as the brush lifts (and before it lands softly); left on, the
    // rim traced the round end of every faded stroke as a pale U at the foot of a plane
    const rim = Math.pow(clamp01(1 + D / p.rimWidth), 2) * p.edge * (.4 + .6 * side)
      * clamp01((1 - u) / (p.lift ?? .2) - .15) * (p.fadeIn ? clamp01(u / p.fadeIn) : 1);
    a += (1 - a) * rim;
    const dry = clamp01((u - p.dryFrom) / Math.max(.05, 1 - p.dryFrom)) * p.dryness * (1.25 - .5 * side);
    if (dry > 0) a *= clamp01((hair - dry * .8) / .06);
    // the brush LIFTS OFF: over the last `lift` of the stroke the ink leaves hair by hair (a round cap at the end
    // drew scallops along the foot of a plane); `fadeIn` > 0: it also lands softly (strokes hung from a fold)
    a *= clamp01((1 - u) / (p.lift ?? .2) + (hair - .5) * .9);
    if (p.fadeIn) a *= clamp01(u / p.fadeIn + (hair - .5) * .6);
    return a * (1 - p.fade * u) * c;
  };
}

// a centreline with a width profile → one field body. The TIP edge (v = tipSide) runs straight along the stroke
// and the width is taken off the heel side only: a side brush keeps its tip on a line (a symmetric taper read as a
// teardrop). The head is CUT straight across, at `cut` (rad) from the square: the belly lands as a line, not a
// round cap
function strokeBody(g, s, look, prof, n = 14) {
  const side = look.tipSide ?? 1, P = [], W = [];
  for (let i = 0; i <= n; i++) {
    const t = i / n, a = s.ang + s.bend * (t - .35), w = Math.max(.4, s.wid * prof(t));
    const nx = -Math.sin(a) * side, ny = Math.cos(a) * side;           // toward the tip edge
    const x = s.x + Math.cos(a) * s.len * t, y = s.y + Math.sin(a) * s.len * t;
    P.push([x + nx * (s.wid - w) / 2, y + ny * (s.wid - w) / 2]);
    W.push(w);
  }
  // the cut: a half-plane through the head, the stroke's side of it kept (the field is extended back past it);
  // cut === null: no cut, the stroke lands as it is (soft landings)
  if (s.cut === null) {
    fieldBody(g, [{ P, W, seed: s.seed % 997 }], { rgb: look.rgb, opacity: look.opacity ?? s.alpha ?? 1, shade: look.shade, chunkWidths: 4, rough: .3 });
    return;
  }
  const ca = s.ang + (s.cut ?? 0), ux = Math.cos(ca), uy = Math.sin(ca), back = s.wid;
  P.unshift([P[0][0] - Math.cos(s.ang) * back, P[0][1] - Math.sin(s.ang) * back]); W.unshift(W[0]);
  const R = 4 * (s.len + s.wid), px = -uy, py = ux;
  const keep = new Path2D();
  keep.moveTo(s.x + px * R, s.y + py * R); keep.lineTo(s.x + px * R + ux * R, s.y + py * R + uy * R);
  keep.lineTo(s.x - px * R + ux * R, s.y - py * R + uy * R); keep.lineTo(s.x - px * R, s.y - py * R); keep.closePath();
  g.save(); g.clip(keep);
  fieldBody(g, [{ P, W, seed: s.seed % 997 }], { rgb: look.rgb, opacity: look.opacity ?? s.alpha ?? 1, shade: look.shade, chunkWidths: 4, rough: .3 });
  g.restore();
}

// a broad plane stroke: lands pressed, keeps its belly, opens into dry streaks at the foot
export const slab = (g, s, look) => strokeBody(g, s, look, t => 1 - .12 * t);
// an axe chop: a short thick blade, the head cut straight, the belly kept most of the way, then a quick taper that
// frays into hairs (a triangle tapering from the head read as a shark fin, rows of them as a saw)
export const wedge = (g, s, look) => strokeBody(g, s, look, t => (t < .62 ? 1 - .18 * t : .89 * Math.pow(1 - (t - .62) / .38, .6)), 12);

const reach = (poly, [x, y], ang, max) => {                       // how far the plane goes from here along ang
  const dx = Math.cos(ang), dy = Math.sin(ang);
  let l = 0;
  while (l < max && inPoly([x + dx * l, y + dy * l], poly)) l += 2;
  return l;
};

// broad strokes that build a dark plane: side by side along the edge it hangs from (a lip of silk left under the
// ridge), each running most of the way down the plane; a second, shorter pass deepens the band under the ridge
export function planeStrokes(r, face, p) {
  const runs = face.from || upperEdges(face.poly, face.dir), out = [], sd = r() * 99;
  let along = 0;
  for (const run of runs) {
    const pts = resample(run, p.wid * .45);
    for (let i = 0; i < pts.length; i++) {
      const j = Math.min(i + 1, pts.length - 1), k = Math.max(0, j - 1);
      const ridgeA = Math.atan2(pts[j][1] - pts[k][1], pts[j][0] - pts[k][0]);
      along += p.wid * .45;
      if (r() > (p.cover ?? 1)) continue;                              // a paler plane: silk left between sweeps
      for (let pass = 0; pass < 2; pass++) {
        if (pass && r() > face.tone * .8) continue;
        const lip = p.lip * (.8 + r() * .4), a = face.dir + (noise(along / (p.wid * 6), sd + 5) - .5) * .35 + (r() - .5) * .08;   // a slow fan
        const x = pts[i][0] + Math.cos(face.dir) * lip, y = pts[i][1] + Math.sin(face.dir) * lip;
        const room = reach(face.poly, [x, y], a, 600);
        if (room < p.wid * .8) continue;
        // the head lands along the ridge: cut parallel to it (a square head on a slanted ridge made a sawtooth)
        let cut = ridgeA + Math.PI / 2 - a;
        cut = Math.atan2(Math.sin(cut), Math.cos(cut));
        if (Math.abs(cut) > Math.PI / 2) cut -= Math.sign(cut) * Math.PI;
        // lengths change slowly along the ridge (random lengths ended in a comb)
        const run = .35 + .6 * noise(along / (p.wid * 4), sd) + (r() - .5) * .3;   // ends at different heights: one height read as a fringe
        out.push({ x, y, ang: a, cut: Math.max(-1.1, Math.min(1.1, cut)), bend: (r() - .5) * .1, seed: Math.floor(r() * 1e6), wid: p.wid * (.85 + r() * .4),
          len: room * (pass ? .18 + r() * .2 : run) * (p.reach ?? 1), alpha: p.alpha * (pass ? .5 : .75 + r() * .3) });
      }
    }
  }
  return out;
}

// axe chops on a lit plane: rows along the edge it hangs from, and a few rows further down, in clusters (a slow
// noise along the ridge — evenly spaced chops read as a comb); stubby, parallel, the rest of the plane left bare
export function wedgeStrokes(r, face, p) {
  const runs = face.from || upperEdges(face.poly, face.dir), out = [], sd = r() * 99;
  let along = 0;
  for (const run of runs) {
    const step = p.wid * .7 / p.density;
    for (const [x0, y0] of resample(run, step)) {
      along += step;
      if (r() > .1 + .9 * clamp01((noise(along / (p.cluster ?? 60), sd) - .3) / .35) * .7) continue;
      for (let row = 0; row < p.rows; row++) {
        if (r() > Math.pow(.55, row)) continue;
        const into = p.lip + row * p.wid * (3 + r() * 2) + r() * p.wid;
        const a = face.dir + (r() - .5) * .12, x = x0 + Math.cos(face.dir) * into, y = y0 + Math.sin(face.dir) * into;
        if (!inPoly([x, y], face.poly)) continue;
        const wid = p.wid * (.6 + r() * .7);
        out.push({ x, y, ang: a, cut: (p.cut ?? -.3) + (r() - .5) * .3, bend: (r() - .5) * .15, seed: Math.floor(r() * 1e6), wid, len: wid * (2.4 + r() * 1.4),
          alpha: p.alpha * Math.pow(.8, row) * (.6 + r() * .6) });
      }
    }
  }
  return out;
}

// the contour of a ridge: long runs of an even, wet line that swells and thins a little, with rare breaks
export function ridge(g, r, pts, look) {
  const P = resample(pts, 3);
  for (let i = 0; i < P.length - 3;) {
    const n = Math.round((look.run ?? 60) * (.6 + r() * .8) / 3), run = P.slice(i, i + n + 1);
    if (run.length > 3) {
      const sd = r() * 99, W = run.map((_, k) => look.wid * (.75 + .5 * noise(k * .09, sd)) * Math.min(1, .5 + k * .25, .5 + (run.length - 1 - k) * .3));
      fieldBody(g, [{ P: run, W, seed: Math.floor(sd * 7) }], { rgb: look.rgb, opacity: look.alpha, shade: look.shade, chunkWidths: 6, rough: .3 });
    }
    i += Math.max(n, 2) + (r() < (look.gap ?? .2) ? 2 + Math.floor(r() * 3) : 0);
  }
}

export function faceWash(g, face, rgb, a0, a1) {
  const D = [Math.cos(face.dir), Math.sin(face.dir)];
  const pr = face.poly.map(([x, y]) => x * D[0] + y * D[1]), m0 = Math.min(...pr), m1 = Math.max(...pr);
  const cx = face.poly.reduce((s, p) => s + p[0], 0) / face.poly.length, cy = face.poly.reduce((s, p) => s + p[1], 0) / face.poly.length;
  const c0 = cx * D[0] + cy * D[1];
  const gr = g.createLinearGradient(cx + D[0] * (m0 - c0), cy + D[1] * (m0 - c0), cx + D[0] * (m1 - c0), cy + D[1] * (m1 - c0));
  gr.addColorStop(0, `rgba(${rgb},${a0})`); gr.addColorStop(.35, `rgba(${rgb},${lerp(a0, a1, .6)})`); gr.addColorStop(1, `rgba(${rgb},${a1})`);
  const path = new Path2D();
  face.poly.forEach(([x, y], i) => (i ? path.lineTo(x, y) : path.moveTo(x, y)));
  path.closePath();
  g.save(); g.fillStyle = gr; g.fill(path); g.restore();
}

export function mossDots(g, r, pts, p) {
  const P = resample(pts, 4);
  for (let i = 0; i < p.n && P.length; i++) {
    const [x, y] = P[Math.floor(r() * P.length)], k = 2 + Math.floor(r() * 3);
    for (let j = 0; j < k; j++) {
      const dx = (r() - .5) * p.size * 4, dy = (r() - .6) * p.size * 2.2, s = p.size * (.5 + r() * .7);
      g.save(); g.translate(x + dx, y + dy); g.rotate(r() * 3);
      g.fillStyle = `rgba(${p.rgb},${p.alpha * (.7 + r() * .3)})`;
      g.beginPath();
      for (let q = 0; q < 9; q++) { const a = q / 9 * Math.PI * 2, rr = s * (.75 + .5 * noise(q * .7, x + j)); g.lineTo(Math.cos(a) * rr * 1.3, Math.sin(a) * rr); }
      g.closePath(); g.fill(); g.restore();
    }
  }
}
