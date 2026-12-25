// Crown mechanics — grow a tree's branches INTO a crown envelope, and pick its foliage sites in clumps.
// Mechanics only (no look, no species); pair with tree.js (one-body wood) and field.js (the ink of the wood).
//
//   const { segs, tips } = growCrown({ r, base: [x, y], crown: [cx, cy, rx, ry], limbs: [[ang, len, wFrac, x?, y?], ...],
//                                      w: 10, maxDepth: 4, kink: .3, spread: .6, sideShoots: .25, pull: .45,
//                                      droop: .5, stiffness: 4, minLen: 10, taper: .3 });
//   const groups = segs.filter(s => s.depth >= 2).map(s => s.P.slice(1).map(p => ({ x: p[0], y: p[1], seg: s })));
//   const sites = keepClumps(r, groups, .7);                         // whole clumps, paper between them
//
// Where this comes from (each was read, not guessed — see references/technique-sources.md):
//  - the ENVELOPE makes the silhouette (Runions et al. 2007, space colonization): a tree read as "a stick with
//    hairs" because its branches went anywhere; here every child is steered to stay inside the crown ellipse
//    (Leonxlnx/shanshui flora.js planMaple: rayEllipse + a pull toward the centre, length cut to the room left)
//  - branches arch: they leave upward and their thin ends bend down (Blender Sapling willow preset: curve +
//    curveBack; here a cantilever droop that grows toward the tip and with thinness, like growLimb)
//  - every segment knows its path length from the root (s0): anything that changes along the wood (ink style,
//    tone, dryness) should be a function of s0 + s, which is continuous through every fork — a function of the
//    width jumps at a fork (a child is thinner than its parent) and shows as a break in the stroke
//  - foliage is kept or dropped by WHOLE groups to a target, so the clumps stay dense and paper shows between
//    them (planMaple's coverage rule); a dropped group keeps one site so no twig end is left bare
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

// distance from p along angle a to the boundary of the ellipse; 0 if p is outside or the ray points away
export function rayEllipse(p, a, [cx, cy, rx, ry]) {
  const dx = Math.cos(a) / rx, dy = Math.sin(a) / ry, ox = (p[0] - cx) / rx, oy = (p[1] - cy) / ry;
  const A = dx * dx + dy * dy, B = 2 * (ox * dx + oy * dy), C = ox * ox + oy * oy - 1, disc = B * B - 4 * A * C;
  return disc < 0 ? 0 : Math.max(0, (-B + Math.sqrt(disc)) / (2 * A));
}

const need = (o, keys) => { const m = keys.filter(k => o[k] === undefined); if (m.length) throw new Error(`growCrown: missing ${m.join(', ')}`); };

export function growCrown(o) {
  need(o, ['r', 'base', 'crown', 'w', 'maxDepth', 'kink', 'spread', 'sideShoots', 'pull', 'droop', 'stiffness', 'minLen']);
  const { r, crown } = o, segs = [], tips = [], taper = o.taper ?? .3;
  // steer a child so it stays inside the crown: turn it toward the centre by `pull` and cut it to the room left
  const steer = (from, a, l) => {
    const room = rayEllipse(from, a, crown);
    if (room >= l) return [a, l];
    let d = Math.atan2(crown[1] - from[1], crown[0] - from[0]) - a;
    d = Math.atan2(Math.sin(d), Math.cos(d));
    const a2 = a + d * o.pull;
    return [a2, Math.max(l * .55, Math.min(l, rayEllipse(from, a2, crown) * .9))];
  };
  function branch(p, ang, len, w, depth, s0) {
    // ONE stroke per branch: at every fork the side shoots start new strokes, but the leader CONTINUES this one
    // (Weber–Penn / Sapling: the stem goes on, splits are clones) — a leader started as a new stroke from the
    // parent's end showed a cut and a seam at every fork
    const P = [p.slice()], W = [w], S = [0], seg = { P, W, depth, s0 };   // s0: path length from the root
    segs.push(seg);
    let a = ang, q = p, d = depth, L = len, w0 = w;
    for (;;) {
      // crooked: a bend at every bud (short runs on twigs, long on old wood); the droop of a cantilever grows
      // toward the tip and with thinness, so a limb that leaves upward arches over
      const n = clamp(Math.round(L / (d <= 1 ? 22 : 12)), 2, 10), i0 = P.length - 1;
      for (let i = 0; i < n; i++) {
        const t = (i + 1) / n, wi = w0 * (1 - taper * t);
        const down = Math.PI / 2 - a, dn = Math.atan2(Math.sin(down), Math.cos(down));
        a += (r() * 2 - 1) * o.kink * (d === 0 ? .45 : 1) * (1.5 / Math.sqrt(n)) + Math.sign(dn) * Math.min(Math.abs(dn), o.droop * t / (1 + wi / o.stiffness));
        const l = L / n * (.75 + r() * .5);
        q = [q[0] + Math.cos(a) * l, q[1] + Math.sin(a) * l];
        P.push(q); W.push(wi); S.push(S[S.length - 1] + l);
      }
      const end = P.length - 1;
      if (d >= o.maxDepth || L < o.minLen) { tips.push({ p: q, a, depth: d, seg }); return; }
      if (d >= 1) {                                                   // side shoots fill the crown's inside
        let sd = r() < .5 ? 1 : -1;
        for (let i = i0 + 1; i < end; i++) {
          if (r() > o.sideShoots) continue;
          const ai = Math.atan2(P[i + 1][1] - P[i][1], P[i + 1][0] - P[i][0]);
          const [ca, cl] = steer(P[i], ai + sd * (.6 + r() * .5), L * (.38 + r() * .22));
          sd = -sd;
          branch(P[i], ca, cl, Math.max(.7, W[i] * (.3 + r() * .12)), d + 1, s0 + S[i]);
        }
      }
      let side = r() < .5 ? 1 : -1;
      for (let k = r() < .15 ? 2 : 1; k > 0; k--, side = -side) {     // 1-2 side kids leave the fork
        const [ca, cl] = steer(q, a + side * o.spread * (.7 + r() * .7), L * (.5 + r() * .2));
        branch(q, ca, Math.max(o.minLen, cl), Math.max(.7, W[end] * .6), d + 1, s0 + S[end]);
      }
      const [ca, cl] = steer(q, a + (r() - .5) * .6, L * (.66 + r() * .16));   // the leader goes on
      const turn = Math.atan2(Math.sin(ca - a), Math.cos(ca - a));    // the stem bends at a fork, it does not snap
      a += Math.max(-.6, Math.min(.6, turn)); L = Math.max(o.minLen, cl); w0 = Math.max(.7, W[end] * .9); d++;
    }
  }
  // explicit limbs [angle, length, width fraction, x?, y?] leaving a trunk you drew yourself (each from its own point
  // on it, or all from `base`) — or a grown trunk
  if (o.limbs) o.limbs.forEach(([la, ll, lw, bx, by]) => branch(bx === undefined ? o.base : [bx, by], la, ll, o.w * lw, 1, 0));
  else { need(o, ['ang', 'len']); branch(o.base, o.ang, o.len, o.w, 0, 0); }
  return { segs, tips };
}

// groups: [[site, ...], ...]. Keeps about `keep` of the groups whole (shuffled); every other group keeps only its
// first site. Returns the kept sites, each tagged with its group index `g`.
export function keepClumps(r, groups, keep) {
  const order = groups.map((g, i) => i);
  for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
  const whole = new Set(order.slice(0, Math.round(order.length * keep)));
  return groups.flatMap((g, i) => (whole.has(i) ? g : g.slice(0, 1)).map(s => ({ ...s, g: i })));
}
