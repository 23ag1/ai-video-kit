// Pine mechanics — the old pine of the Southern Song academy (Ma Yuan 松下玩月 Met 36037, Ma Lin "Landscape with
// great pine" Met 36055, both read at full resolution). Canvas-level; a scene puts the parts on its layers.
//
//   const { limbs, pads } = pineSkeleton(r, spec)    the tree as bent iron + where its needle pads sit
//   woodBody(g, limb) → Path2D                        the limb's silhouette (fill it pale, occlude with it)
//   woodLines(g, r, limb, look)                       its two contours in a wet line with pressure at the bends
//   shadowBand(g, limb, rgb, a)                       a darker band along the limb's shadow edge
//   barkScales(g, r, limb, look)                      鳞: sparse small arcs across the trunk
//   fishScales(g, r, limb, look)                      鱼鳞皴: staggered scale rows over the trunk as a cylinder
//   padWash(g, r, pad, rgb, a) / needles(g, r, pad, look)   one needle pad: a soft dome, then fans of needles
//
// What the masters do (the rules this follows):
//  - BENT IRON: trunk and limbs are straight runs with sharp elbows that alternate, never smooth S-curves; limbs
//    leave near-horizontal; one long limb may DRAG down (拖枝) over the void
//  - the wood is DRAWN: two dark wet contours, heavier where they turn, the inside pale with a darker band along
//    the shadow side and a few scale marks; thin twigs are a single line
//  - needles are FANS: from a few points along a twig, many short straight needles radiate upward in a half wheel;
//    the fans of one twig merge into a flat dome-shaped pad, near solid at its core, spiky at its rim, over a
//    pale wash of its own shape; pads sit in horizontal tiers, the near ones darkest
import { fieldBody } from './field.js';
import { noise } from './ink.js';
import { figLine } from './figure.js';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;

// spec: { trunk: [[x, y], ...] (base → top, the elbows as given), w0, w1 (base / top width),
//         limbs: [{ at (0..1 along the trunk), ang, len, w, drag?, depth? }], pad (pad width), fill (.8: share of
//         pad sites kept along a limb), maxDepth }
export function pineSkeleton(r, sp) {
  const limbs = [], pads = [];
  const T = sp.trunk, L = [0];
  for (let i = 1; i < T.length; i++) L.push(L[i - 1] + Math.hypot(T[i][0] - T[i - 1][0], T[i][1] - T[i - 1][1]));
  {                                                                 // the trunk, subdivided so its edges can be lumpy
    const P = [], W = [];
    for (let i = 0; i < T.length - 1; i++) {
      const n = Math.max(1, Math.round((L[i + 1] - L[i]) / 14));
      for (let k = 0; k < n; k++) { P.push([lerp(T[i][0], T[i + 1][0], k / n), lerp(T[i][1], T[i + 1][1], k / n)]); W.push(lerp(sp.w0, sp.w1, lerp(L[i], L[i + 1], k / n) / L[L.length - 1])); }
    }
    P.push(T[T.length - 1].slice()); W.push(sp.w1);
    limbs.push({ P, W, depth: 0 });
  }
  const along = f => {                                              // a point and width at a fraction of the trunk
    const l = f * L[L.length - 1];
    let i = 1;
    while (i < L.length - 1 && L[i] < l) i++;
    const t = (l - L[i - 1]) / (L[i] - L[i - 1] || 1);
    return [[lerp(T[i - 1][0], T[i][0], t), lerp(T[i - 1][1], T[i][1], t)], lerp(sp.w0, sp.w1, f)];
  };
  const grow = (p, ang, len, w, depth, drag) => {
    const n = 2 + Math.floor(r() * 2), P = [p.slice()], W = [w * 1.4];   // a collar where it leaves
    let a = ang, sign = r() < .5 ? 1 : -1;
    for (let i = 0; i < n; i++) {
      a += sign * (.22 + r() * .4) * (i ? 1 : .6); sign = -sign;     // elbows that alternate: bent iron
      if (drag) a += (Math.PI / 2 - a) * .22 * (i + 1) / n;            // a dragging limb bends down toward its end
      else a += (Math.atan2(Math.sin(a), Math.cos(a)) > 0 ? -.12 : 0); // others keep near level
      const sl = len / n * (.75 + r() * .5), q = P[P.length - 1];
      P.push([q[0] + Math.cos(a) * sl, q[1] + Math.sin(a) * sl]);
      W.push(Math.max(.7, w * (1 - .7 * (i + 1) / n)));
      if (depth < (sp.maxDepth ?? 2) && i < n - 1 && r() < .7) {     // a side twig leaves the elbow, upward
        const side = r() < .5 ? 1 : -1, up = Math.cos(a) >= 0 ? -1 : 1;
        grow(P[P.length - 1], a + side * (.5 + r() * .5) + up * .25, len * (.3 + r() * .25), W[W.length - 1] * .55, depth + 1, false);
      }
    }
    limbs.push({ P, W, depth });
    // pads ALONG the limb, from about a third of its length out, overlapping into one tier (pads only at the tips
    // read as a bare stick with puffballs); bigger toward the tip, a few skipped so the tier breathes
    const Ls = [0];
    for (let i = 1; i < P.length; i++) Ls.push(Ls[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
    const tot = Ls[Ls.length - 1];
    for (let d = tot * (.3 + r() * .1); d < tot * .9; d += sp.pad * (.38 + r() * .2)) {
      if (r() > (sp.fill ?? .8)) continue;
      let i = 1; while (i < Ls.length - 1 && Ls[i] < d) i++;
      const t = (d - Ls[i - 1]) / (Ls[i] - Ls[i - 1] || 1), q = [lerp(P[i - 1][0], P[i][0], t), lerp(P[i - 1][1], P[i][1], t)];
      const la = Math.atan2(P[i][1] - P[i - 1][1], P[i][0] - P[i - 1][0]), lt = clamp(Math.atan2(Math.sin(la), Math.abs(Math.cos(la))), -.3, .3) * (Math.cos(la) >= 0 ? 1 : -1);
      const s2 = sp.pad * (.5 + .45 * d / tot) * (.8 + r() * .4) * (depth > 1 ? .8 : 1);
      pads.push({ x: q[0] + (r() - .5) * s2 * .2, y: q[1] - s2 * (.05 + r() * .12), w: s2, h: s2 * (.5 + r() * .15), tilt: lt, depth: depth + (r() < .3 ? 1 : 0) });
    }
    const tip = P[P.length - 1], dirx = Math.cos(a) >= 0 ? 1 : -1;
    const tilt = clamp(Math.atan2(Math.sin(a), Math.abs(Math.cos(a))), -.35, .35) * dirx;   // pads stay near level
    const s = sp.pad * (.7 + r() * .5) * (depth ? .85 : 1.1);
    pads.push({ x: tip[0] - dirx * s * .25, y: tip[1] + s * .08, w: s, h: s * (.52 + r() * .15), tilt, depth });
  };
  for (const b of sp.limbs) { const [p, w] = along(b.at); grow(p, b.ang, b.len, b.w ?? w * .5, b.depth ?? 1, b.drag); }
  return { limbs, pads };
}

// offset polylines ±W/2 (mitred, clamped)
function edges(limb) {
  const { P, W } = limb, n = P.length, L = [], R = [];
  for (let i = 0; i < n; i++) {
    const a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)];
    let nx = -(b[1] - a[1]), ny = b[0] - a[0];
    const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l;
    let k = 1;
    if (i > 0 && i < n - 1) {                                          // mitre: keep the width across the elbow
      const d0 = [P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]], l0 = Math.hypot(...d0) || 1;
      const nx0 = -d0[1] / l0, ny0 = d0[0] / l0;
      k = 1 / Math.max(.45, nx * nx0 + ny * ny0);
    }
    const h = W[i] / 2 * k;
    // old wood is lumpy: each edge bulges and dents on its own (a smooth pipe read as drawn with a ruler)
    const bl = W[i] > 6 ? W[i] * .09 * (noise(i * .9, 3.3 + limb.P[0][0]) - .5) * 2 : 0, br = W[i] > 6 ? W[i] * .09 * (noise(i * .9, 7.7 + limb.P[0][1]) - .5) * 2 : 0;
    L.push([P[i][0] + nx * (h + bl), P[i][1] + ny * (h + bl)]); R.push([P[i][0] - nx * (h + br), P[i][1] - ny * (h + br)]);
  }
  return [L, R];
}

export function woodBody(limb) {
  const [L, R] = edges(limb), p = new Path2D();
  L.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y)));
  for (let i = R.length - 1; i >= 0; i--) p.lineTo(...R[i]);
  p.closePath();
  return p;
}

// a polyline → points every `step`, each with how sharply the line turns there (0 straight .. 1 a hard elbow)
function sampleTurn(pts, step) {
  const out = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[i + 1], n = Math.max(1, Math.round(Math.hypot(bx - ax, by - ay) / step));
    for (let k = 0; k < n; k++) out.push({ p: [lerp(ax, bx, k / n), lerp(ay, by, k / n)], i, t: k / n });
  }
  out.push({ p: pts[pts.length - 1].slice(), i: pts.length - 1, t: 0 });
  const turn = i => {
    if (i <= 0 || i >= pts.length - 1) return 0;
    const a0 = Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]), a1 = Math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]);
    return clamp(Math.abs(Math.atan2(Math.sin(a1 - a0), Math.cos(a1 - a0))) / 1.2, 0, 1);
  };
  return out.map(o => ({ ...o, k: Math.max(turn(o.i) * (1 - o.t * 3), turn(o.i + 1) * (o.t * 3 - 2)) }));
}

// the two contours: one wet line each, pressed (wider, darker) where the limb turns; twigs as a single line.
// look.gaps (0..1): the contour is not one closed outline but a few strokes; the LIT edge (L, toward +normal) breaks
// often and runs thinner (light eats it), the shadow edge runs long and heavy (Ma Lin's pine trunks)
export function woodLines(g, r, limb, look) {
  const thin = Math.max(...limb.W) < look.single;
  const lines = thin ? [limb.P] : edges(limb);
  for (const [li, pts] of lines.entries()) {
    const S = sampleTurn(pts, 2.5), sd = r() * 99, lit = !thin && li === 0;
    const base = j => thin ? Math.max(.8, limb.W[Math.min(limb.W.length - 1, S[j].i)] * .9) : look.width * (li ? 1.15 : lit && look.gaps ? .72 : .9);
    // the runs this edge is drawn in: [from, to] sample indices, a gap of silk (or body) between them
    const runs = [];
    if (thin || !look.gaps) runs.push([0, S.length - 1]);
    else for (let j = 0; j < S.length - 1;) {
      const len = Math.round((lit ? 18 + r() * 40 : 40 + r() * 70) / (1 + look.gaps)), to = Math.min(S.length - 1, j + len);
      runs.push([j, to]);
      j = to + (r() < look.gaps * (lit ? 1 : .45) ? 1 + Math.floor(r() * 3) : -1);      // a gap, or the next stroke overlaps
      if (S.length - 1 - j < 4) { runs[runs.length - 1][1] = S.length - 1; break; }
    }
    for (const [a, b] of runs) {
      const P = [], W = [];
      for (let j = a; j <= b; j++) {
        const end = Math.min(1, .35 + (j - a) * .2, .35 + (b - j) * .12);
        P.push(S[j].p); W.push(base(j) * (1 + look.press * S[j].k) * (.8 + .4 * noise(j * .07, sd)) * end);
      }
      if (P.length > 1) fieldBody(g, [{ P, W, seed: Math.floor(sd * 7) + a }], { rgb: look.rgb, opacity: look.alpha, shade: look.shade, chunkWidths: 8, rough: .25 });
    }
  }
}

// a darker band inside the limb along one edge (the side away from the light)
export function shadowBand(g, limb, rgb, a, side = -1) {
  const [L, R] = edges(limb), E = side < 0 ? R : L;
  const p = new Path2D();
  E.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y)));
  for (let i = E.length - 1; i >= 0; i--) p.lineTo(lerp(E[i][0], limb.P[i][0], .7), lerp(E[i][1], limb.P[i][1], .7));
  p.closePath();
  g.save(); g.fillStyle = `rgba(${rgb},${a})`; g.fill(p); g.restore();
}

// 鳞 scale marks: small open arcs across the wide wood, sparse, more toward the shadow side
export function barkScales(g, r, limb, look) {
  const { P, W } = limb;
  for (let i = 0; i < P.length - 1; i++) {
    if (W[i] < look.minW) continue;
    const [ax, ay] = P[i], [bx, by] = P[i + 1], l = Math.hypot(bx - ax, by - ay), ang = Math.atan2(by - ay, bx - ax);
    for (let d = W[i] * .5; d < l; d += W[i] * (.5 + r() * .6)) {
      if (r() > look.chance) continue;
      const t = d / l, w = lerp(W[i], W[i + 1], t), off = (r() - .35) * w * .6;
      const x = lerp(ax, bx, t) - Math.sin(ang) * off, y = lerp(ay, by, t) + Math.cos(ang) * off, s = w * (.12 + r() * .1);
      if (r() < (look.knots ?? .08)) {                                 // a knot: a dark eye in a ring
        g.save(); g.translate(x, y); g.rotate(ang);
        g.fillStyle = `rgba(${look.rgb},${look.alpha * 1.3})`; g.beginPath(); g.ellipse(0, 0, s * 1.1, s * .7, 0, 0, Math.PI * 2); g.fill();
        g.strokeStyle = `rgba(${look.rgb},${look.alpha})`; g.lineWidth = Math.max(.6, s * .3); g.beginPath(); g.ellipse(0, 0, s * 2.2, s * 1.5, 0, .3, Math.PI * 1.7); g.stroke();
        g.restore(); continue;
      }
      g.save(); g.translate(x, y); g.rotate(ang + Math.PI / 2 + (r() - .5) * .5);
      g.strokeStyle = `rgba(${look.rgb},${look.alpha * (.6 + r() * .4)})`; g.lineWidth = Math.max(.5, s * .35); g.lineCap = 'round';
      g.beginPath(); g.ellipse(0, 0, s * 1.4, s, 0, Math.PI * (.15 + r() * .1), Math.PI * (1.05 + r() * .15)); g.stroke();
      g.restore();
    }
  }
}

// 鱼鳞皴 fish-scale bark, the old pine's signature: staggered rows of open arcs laid over the trunk as over a
// CYLINDER (the columns are even in angle, so the scales crowd and narrow toward both contours), each a tapered
// brush arc that bulges toward the root; denser and darker on the shadow side (−normal), sparse where the light
// falls; a few dark eyes. look: { size (scale width at the middle), minW, chance, rgb, alpha, shadow (0..1) }
export function fishScales(g, r, limb, look) {
  const { P, W } = limb, A = [0];
  for (let i = 1; i < P.length; i++) A.push(A[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
  const L = A[A.length - 1];
  const at = s => {
    let i = 0; while (i < P.length - 2 && A[i + 1] < s) i++;
    const t = clamp((s - A[i]) / ((A[i + 1] - A[i]) || 1), 0, 1), ang = Math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]);
    return { x: lerp(P[i][0], P[i + 1][0], t), y: lerp(P[i][1], P[i + 1][1], t), ang, w: lerp(W[i], W[i + 1], t) };
  };
  const size = look.size ?? 9, sh = look.shadow ?? .6;
  for (let s = 4, row = 0; s < L - 4; row++) {
    const q = at(s), cols = Math.max(2, Math.round(q.w * 1.25 / size)), dTh = Math.PI / cols;
    const ux = Math.cos(q.ang), uy = Math.sin(q.ang), nx = -uy, ny = ux, h = Math.min(size, q.w * 1.25 / cols) * .62;
    if (q.w >= look.minW) for (let k = 0; k < cols; k++) {
      const th = -Math.PI / 2 + dTh * (k + .5 + (row % 2 ? .5 : 0) + (r() - .5) * .25);
      if (th > Math.PI / 2 - .12) continue;
      const v = Math.sin(th), dark = clamp(.5 - v * .5 * sh * 2, 0, 1);                 // 1 at the shadow contour
      if (r() > look.chance * (.35 + .65 * dark)) continue;
      if (noise(s * .03 + k * .7, P[0][0] * .1) < (look.patch ?? .35)) continue;     // bark comes in patches, not a net
      const half = Math.cos(th) * dTh * q.w / 2 * (.65 + r() * .6), off = v * q.w / 2 * .9, hh = h * (.7 + r() * .6);
      const cx = q.x + nx * off + ux * (r() - .5) * h * .5, cy = q.y + ny * off + uy * (r() - .5) * h * .5;
      const pts = [];
      for (let m = 0; m <= 6; m++) { const f = -Math.PI / 2 + Math.PI * m / 6; pts.push([cx + nx * Math.sin(f) * half - ux * Math.cos(f) * hh, cy + ny * Math.sin(f) * half - uy * Math.cos(f) * hh]); }
      figLine(g, pts, { w: Math.max(.5, (.55 + .5 * dark) * (look.lineW ?? 1.1)), alpha: look.alpha * (.45 + .55 * dark) * (.75 + r() * .25), rgb: look.rgb, press: .6, tail: 'taper', head: .5, seed: Math.floor(r() * 997) });
      if (r() < (look.eyes ?? .05) * dark) { g.save(); g.fillStyle = `rgba(${look.rgb},${look.alpha})`; g.beginPath(); g.ellipse(cx - ux * h * .2, cy - uy * h * .2, half * .32, h * .3, q.ang, 0, Math.PI * 2); g.fill(); g.restore(); }
    }
    s += h * 1.35;
  }
}

// the pale dome a pad is built on: flat underside, rounded top, a breathing rim
export function padWash(g, r, pad, rgb, a) {
  const sd = r() * 99, p = new Path2D();
  for (let i = 0; i <= 24; i++) {
    const t = i / 24, ang = Math.PI + t * Math.PI;                    // over the top, left → right
    const rr = .85 + .3 * noise(t * 4, sd);
    const x = Math.cos(ang) * pad.w * .4 * rr, y = Math.sin(ang) * pad.h * .62 * rr;   // inside the needles' core
    i ? p.lineTo(x, y) : p.moveTo(x, y);
  }
  p.lineTo(pad.w * .3, pad.h * .12); p.lineTo(-pad.w * .3, pad.h * .12); p.closePath();
  g.save(); g.translate(pad.x, pad.y); g.rotate(pad.tilt); g.fillStyle = `rgba(${rgb},${a})`; g.fill(p); g.restore();
}

// the needles of one pad: fans from a few points along the twig. Each fan is a dense CORE of many short needles
// (they merge into the near-solid dark heart of the pad) and a sparser FRINGE of longer ones that makes the spiky
// rim, longest straight up (the dome); a few short fine ones hang under. Long sparse needles alone read as a sea
// urchin
export function needles(g, r, pad, look) {
  const fans = 3 + Math.floor(pad.w / 12);
  g.save(); g.translate(pad.x, pad.y); g.rotate(pad.tilt);
  for (let f = 0; f < fans; f++) {
    const cx = (f / (fans - 1) - .5) * pad.w * .7 + (r() - .5) * 3, cy = (r() - .5) * 2;
    const edge = 1 - .35 * Math.abs(cx) / pad.w * 2;
    const fan = (m, l0, l1, wk) => {
      for (let k = 0; k < m; k++) {
        const u = (k + r()) / m, ang = Math.PI * (1.06 + u * .88), up = -Math.sin(ang);
        needle(g, cx, cy, ang, pad.h * edge * (l0 + (l1 - l0) * Math.pow(up, .6)) * (.8 + r() * .4), look, r, wk);
      }
    };
    fan(look.perFan * 2, .22, .5, 1);                                  // core
    fan(look.perFan, .45, .95, .75);                                   // fringe
    for (let k = 0; k < 3; k++) needle(g, cx, cy, Math.PI * (.25 + r() * .5), pad.h * (.1 + r() * .14), look, r, .6);   // hanging under
  }
  g.restore();
}

function needle(g, x, y, ang, len, look, r, wk = 1) {
  const w = look.width * wk * (.8 + r() * .4), ex = x + Math.cos(ang) * len, ey = y + Math.sin(ang) * len;
  const nx = -Math.sin(ang) * w / 2, ny = Math.cos(ang) * w / 2;
  const p = new Path2D();
  p.moveTo(x + nx, y + ny); p.lineTo(ex, ey); p.lineTo(x - nx, y - ny); p.closePath();
  g.fillStyle = `rgba(${look.rgb},${look.alpha * (.6 + r() * .4)})`;
  g.fill(p);
}
