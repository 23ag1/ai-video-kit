// Real 3D objects rendered as ASCII: a CPU sphere-tracer over signed-distance fields (procedural skull with a hinged jaw, procedural padlock with a snapping shackle),
// key + rim lighting + cavity occlusion, ordered dither, a dense character ramp, drawn in monospace with a restrained phosphor glow in the scene's colours.
// Our own ASCII pass (the vendored three.js AsciiEffect needs a WebGL render target per object; this is a pure function of its parameters).
const V = { len: Math.hypot };
const smin = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
const smax = (a, b, k) => -smin(-a, -b, k);
const ell = (x, y, z, rx, ry, rz) => (Math.hypot(x / rx, y / ry, z / rz) - 1) * Math.min(rx, ry, rz);
const box = (x, y, z, hx, hy, hz) => { const qx = Math.abs(x) - hx, qy = Math.abs(y) - hy, qz = Math.abs(z) - hz; return Math.hypot(Math.max(qx, 0), Math.max(qy, 0), Math.max(qz, 0)) + Math.min(Math.max(qx, qy, qz), 0); };
const rbox = (x, y, z, hx, hy, hz, r) => box(x, y, z, hx - r, hy - r, hz - r) - r;
const cap = (x, y, z, ax, ay, az, bx, by, bz, r) => { const pax = x - ax, pay = y - ay, paz = z - az, bax = bx - ax, bay = by - ay, baz = bz - az; const h = Math.max(0, Math.min(1, (pax * bax + pay * bay + paz * baz) / (bax * bax + bay * bay + baz * baz))); return Math.hypot(pax - bax * h, pay - bay * h, paz - baz * h) - r; };
// ---- skull (x right, y up, z toward the camera; the face looks +z). jaw = mandible opening angle in radians.
export const skullSDF = (jaw, hollow = false) => { const cj = Math.cos(jaw), sj = Math.sin(jaw);
  return (x, y, z) => {
    const ax = Math.abs(x);
    let d = ell(x, y - .25, z + .08, .52, .58, .66);                                            // cranium
    d = smin(d, ell(x, y + .12, z - .30, .34, .40, .30), .16);                                  // face mass
    d = smin(d, ell(ax - .38, y + .02, z - .38, .13, .11, .12), .09);                           // cheekbones
    d = smin(d, ell(x, y - .08, z - .55, .38, .08, .10), .09);                                  // brow ridge
    d = smax(d, -ell(ax - .56, y - .08, z - .10, .18, .26, .28), .08);                          // temples
    d = smax(d, -ell(ax - .20, y - .00, z - .52, .14, .13, .34), .05);                          // orbits (deep)
    d = smax(d, -ell(x, y + .14, z - .62, .05, .11, .22), .03);                                 // nasal cavity
    d = smax(d, -ell(x, y + .22, z - .62, .09, .045, .20), .03);
    { const sut = Math.abs(x + .012 * Math.sin(z * 38)) < .0045 && y > .1 ? 1 : 0, cor = Math.abs(z + .10 + .014 * Math.sin(x * 31)) < .0045 && y > .0 ? 1 : 0, lam = Math.abs(z + .46 + .012 * Math.sin(x * 27)) < .004 && y > .1 ? 1 : 0, crk = Math.abs(ax - .20 - .05 * Math.sin(y * 18) - (y - .4) * .25) < .003 && y > .35 && z > -.2 ? 1 : 0; if (sut || cor || lam || crk) d += .012; }   // sutures + a hairline crack (visible only up close)
    if (hollow) { d = smax(d, -Math.min(ell(x, y - .20, z + .02, .43, .46, .56), ell(x, y + .22, z - .14, .26, .24, .34)), .05); }   // hollow cranium + mouth cavity (camera can fly in)
    d = smin(d, box(x, y + .34, z - .44, .20, .05, .07), .04);                                  // upper teeth ridge
    { const g = ((ax + .0333) % .0667) - .0333; d = smax(d, -box(g, y + .34, z - .54, .005, .045, .1), .008); }   // tooth gaps
    // mandible, hinged at the rami (y=-.12, z=0): rotate about x by `jaw`
    const yy = y + .12, zz = z; const my = yy * cj + zz * sj, mz = -yy * sj + zz * cj, Y = my;
    let m = rbox(x, Y + .38, mz - .38, .19, .05, .08, .03);                                     // chin / body
    m = smin(m, rbox(ax - .31, Y + .24, mz - .02, .045, .26, .06, .02), .04);                   // rami
    m = smin(m, rbox(ax - .24, Y + .38, mz - .22, .05, .045, .20, .03), .05);                   // body sides
    m = smin(m, box(x, Y + .32, mz - .38, .16, .04, .06), .03);                                 // lower teeth
    { const g = ((ax + .0333) % .0667) - .0333; m = smax(m, -box(g, Y + .32, mz - .47, .005, .04, .1), .008); }
    return Math.min(d, m);
  };
};
// ---- padlock: shackle lifts by `lift` (0 closed .. .38 open)
export const padlockSDF = (lift) => (x, y, z) => {
  const ax = Math.abs(x);
  let d = rbox(x, y + .30, z, .58, .43, .21, .08);                                              // body
  const cy = .13 + lift;
  const torus = Math.hypot(Math.hypot(x, y - cy) - .34, z) - .085;                               // shackle: upper half-ring + two legs
  const arc = Math.max(torus, -(y - cy));
  const leg = cap(ax, y, z, .34, cy, 0, .34, cy - .36, 0, .085);   // legs keep their length: lifted, they leave the body (a visible gap)
  d = smin(d, Math.min(arc, leg), .02);
  const kh = Math.min(Math.hypot(x, y + .22) - .075, box(x, y + .33, 0, .032, .13, 1));          // keyhole engraved in the front plate
  d = smax(d, -Math.max(kh, .12 - z), .01);
  const bevel = Math.max(Math.abs(Math.max(ax - .46, Math.abs(y + .30) - .31)) - .012, .17 - z);   // engraved border line
  d = smax(d, -bevel, .005);
  return d;
};
// ---- tracer: returns per-cell {l (0..1 luminance), r (rim), cav (cavity 0..1), hit}
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5];
export function trace(sdf, cols, rows, o = {}) {
  const yaw = o.yaw ?? 0, pitch = o.pitch ?? 0, cam = o.cam ?? 3.4, fov = o.fov ?? .40, asp = (cols * (o.cw ?? .5)) / rows;   // cell aspect
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  const rotInv = (x, y, z) => { let x1 = x * cy - z * sy, z1 = x * sy + z * cy; const y1 = y * cp - z1 * sp, z2 = y * sp + z1 * cp; return [x1, y1, z2]; };   // world -> object (yaw then pitch)
  const ro = rotInv(0, o.camY ?? 0, cam), L = norm(o.key ?? [-.5, .55, .75]), F = norm([.35, -.25, .9]), R2 = norm(o.rimDir ?? [.8, .25, -.6]);
  const I0 = o.i0 ?? 0, I1 = o.i1 ?? cols, J0 = o.j0 ?? 0, J1 = o.j1 ?? rows, WC = I1 - I0;
  const out = new Float32Array(WC * (J1 - J0) * 4);
  const e = .0025;
  for (let j = J0; j < J1; j++) for (let i = I0; i < I1; i++) {
    const u = ((i + .5) / cols - .5) * 2 * fov * asp, v = (.5 - (j + .5) / rows) * 2 * fov; const rd0 = norm([u, v, -1]); const rd = rotInv(rd0[0], rd0[1], rd0[2]);
    let t = Math.max(0, cam - 1.6), hit = false, st = 0;
    for (; st < 64; st++) { const px = ro[0] + rd[0] * t, py = ro[1] + rd[1] * t, pz = ro[2] + rd[2] * t; const d = sdf(px, py, pz); if (d < .0012) { hit = true; break; } t += d * .9; if (t > cam + 1.8) break; }
    const k = ((j - J0) * WC + (i - I0)) * 4; if (!hit) { out[k + 3] = 0; continue; }
    const px = ro[0] + rd[0] * t, py = ro[1] + rd[1] * t, pz = ro[2] + rd[2] * t;
    const n = norm([sdf(px + e, py, pz) - sdf(px - e, py, pz), sdf(px, py + e, pz) - sdf(px, py - e, pz), sdf(px, py, pz + e) - sdf(px, py, pz - e)]);
    const Lo = rotInv(...L), Fo = rotInv(...F), Ro = rotInv(...R2), Vo = [-rd[0], -rd[1], -rd[2]];
    const diff = Math.min(1, Math.max(0, n[0] * Lo[0] + n[1] * Lo[1] + n[2] * Lo[2]) + .38 * Math.max(0, n[0] * Fo[0] + n[1] * Fo[1] + n[2] * Fo[2])); const nv = Math.max(0, n[0] * Vo[0] + n[1] * Vo[1] + n[2] * Vo[2]); const rim = Math.pow(1 - nv, 2.4) * Math.max(0, .35 + n[0] * Ro[0] + n[1] * Ro[1] + n[2] * Ro[2]);
    let ao = 0; for (let q = 0; q < 4; q++) { const h = [.05, .12, .24, .42][q]; ao += Math.max(0, h - sdf(px + n[0] * h, py + n[1] * h, pz + n[2] * h)) / h * [.5, .35, .25, .15][q]; } ao = Math.max(0, Math.min(1, 1 - ao * .9));
    const spec = Math.pow(Math.max(0, n[0] * norm([Lo[0] + Vo[0], Lo[1] + Vo[1], Lo[2] + Vo[2]])[0] + n[1] * norm([Lo[0] + Vo[0], Lo[1] + Vo[1], Lo[2] + Vo[2]])[1] + n[2] * norm([Lo[0] + Vo[0], Lo[1] + Vo[1], Lo[2] + Vo[2]])[2]), 22) * .45;
    out[k] = Math.max(0, Math.min(1, Math.pow(Math.max(0, .04 + .95 * diff * (.2 + .8 * ao) + .40 * rim * (.4 + .6 * ao) + spec * ao * .7), 1.0) * 1.0 + (BAYER[(j & 3) * 4 + (i & 3)] / 16 - .5) * .05)); out[k + 1] = rim; out[k + 2] = 1 - ao; out[k + 3] = 1;
  }
  return out;
}
const norm = (v) => { const l = Math.hypot(v[0], v[1], v[2]) || 1; return [v[0] / l, v[1] / l, v[2] / l]; };
// ---- drawing: dense ramp, restrained glow, scene colours. o.dis = dissolve 0..1 (1 = fully shown), o.scatter drifts dissolved cells down.
const RAMP = ' .:-=+*#%@';
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
export function drawCells(ctx, cells, cols, rows, x0, y0, w, h, o = {}) {
  const I0 = o.i0 ?? 0, I1 = o.i1 ?? cols, J0 = o.j0 ?? 0, J1 = o.j1 ?? rows, WC = I1 - I0;
  const cw = w / cols, ch = h / rows, lo = hex(o.lo ?? '#2a3558'), mid = hex(o.mid ?? '#9aa6c8'), hi = hex(o.hi ?? '#f2efe2'), rimc = hex(o.rimc ?? '#ff5a46'); const dis = o.dis ?? 1, seed = o.seed ?? 0;
  const RMP = o.ramp ?? RAMP;   // optional per-call ramp / glyph scale (v8 hook skull); defaults keep every existing caller identical
  ctx.save(); ctx.font = `bold ${ch * (o.fontScale ?? .98)}px "Courier New", Menlo, monospace`; ctx.textBaseline = 'top'; ctx.textAlign = 'center';
  if (o.ground) { ctx.fillStyle = o.ground; for (let j = J0; j < J1; j++) for (let i = I0; i < I1; i++) { const k = ((j - J0) * WC + (i - I0)) * 4; if (!cells[k + 3]) continue; if (dis < 1) { const h = Math.abs(Math.sin((i * 12.9898 + j * 78.233 + seed) * 43758.5453) % 1); if (h > dis) continue; } ctx.fillRect(x0 + i * cw, y0 + j * ch, cw + .6, ch + .6); } }   // the object's own cells get a dark body so characters read over any picture (no halo around it)
  for (let pass = 0; pass < 2; pass++) {
    if (pass === 0 && !(o.glow ?? .5)) continue;
    ctx.lineJoin = 'round'; ctx.shadowColor = pass === 0 ? (o.glowCol ?? 'rgba(160,190,255,.55)') : 'transparent'; ctx.shadowBlur = pass === 0 ? ch * (o.glow ?? .5) : 0; ctx.globalAlpha = pass === 0 ? .55 : 1;
    for (let j = J0; j < J1; j++) for (let i = I0; i < I1; i++) {
      const k = ((j - J0) * WC + (i - I0)) * 4; if (!cells[k + 3]) continue; let l = cells[k], rim = cells[k + 1];
      let ox = 0, oy = 0; if (dis < 1) { const hsh = Math.abs(Math.sin((i * 12.9898 + j * 78.233 + seed) * 43758.5453) % 1); if (hsh > dis) { if (!o.scatter) continue; oy = (hsh - dis) * ch * 2.5 * (1 - dis); } }
      const idx = Math.min(RMP.length - 1, Math.floor(l * RMP.length)); const c = RMP[idx]; if (c === ' ') continue;
      const t = Math.min(1, l * 1.15); const a = t < .5 ? lo : mid, b = t < .5 ? mid : hi, f = t < .5 ? t * 2 : (t - .5) * 2;
      const rr = a[0] + (b[0] - a[0]) * f + (rimc[0] - mid[0]) * rim * .35, gg = a[1] + (b[1] - a[1]) * f + (rimc[1] - mid[1]) * rim * .35, bb = a[2] + (b[2] - a[2]) * f + (rimc[2] - mid[2]) * rim * .35;
      if (pass === 1 && o.outline) { ctx.strokeStyle = o.outline; ctx.lineWidth = ch * .16; ctx.strokeText(c, x0 + (i + .5) * cw + ox, y0 + j * ch + oy); }
      ctx.fillStyle = `rgb(${Math.max(0, Math.min(255, rr)) | 0},${Math.max(0, Math.min(255, gg)) | 0},${Math.max(0, Math.min(255, bb)) | 0})`; ctx.fillText(c, x0 + (i + .5) * cw + ox, y0 + j * ch + oy);
    }
  }
  ctx.restore();
}
// ---- pill: capsule lying at an angle, two halves (the SDF only gives the shape; the split is drawn as a rim/groove)
export const pillSDF = (open = 0) => (x, y, z) => { const cap = (yy) => Math.hypot(x, yy, z) - .27; const L = .46; const dy = Math.max(Math.abs(y) - L, 0); const body = Math.hypot(x, dy, z) - .27; const groove = Math.abs(y) < .018 ? .012 : 0; return body + groove; };
// ---- crown (принц): circlet band + 5 points ending in small spheres + low arches meeting at an orb with a small cross + jewels on the band. `drop` lifts it (it falls in).
export const crownSDF = (drop = 0) => (x, y, z) => {
  const yy = y - .70 - drop, r = Math.hypot(x, z); let d = Math.max(Math.abs(r - .50) - .045, Math.abs(yy) - .075);          // band
  const top = .30; const pts = [];
  for (let i = 0; i < 5; i++) { const a = (i - 2) * .66; const px = Math.sin(a) * .5, pz = Math.cos(a) * .5; pts.push([px, pz]); const h = .20 + (i === 2 ? .04 : 0);
    d = Math.min(d, cap(x, yy, z, px, .05, pz, px, h, pz, .028), Math.hypot(x - px, yy - h - .02, z - pz) - .05);              // point + sphere tip
    // low arch: from the tip toward the centre top, three short capsules along a parabola
    let ax = px, ay = h, az = pz; for (let s = 1; s <= 3; s++) { const u = s / 3; const bx = px * (1 - u), bz = pz * (1 - u), by = h + (top - h) * (1 - Math.pow(1 - u, 2)); d = Math.min(d, cap(x, yy, z, ax, ay, az, bx, by, bz, .016)); ax = bx; ay = by; az = bz; } }
  d = Math.min(d, Math.hypot(x, yy - top - .04, z) - .055);                                                                    // orb
  d = Math.min(d, Math.abs(x) + Math.abs(z) - .012 > 0 ? Math.max(Math.abs(x) - .012, Math.abs(z) - .012, Math.abs(yy - top - .12) - .06) : 1, Math.max(Math.abs(x) - .04, Math.abs(z) - .012, Math.abs(yy - top - .13) - .012));   // cross
  for (const a of [-.55, 0, .55]) { const jx = Math.sin(a) * .54, jz = Math.cos(a) * .54; d = Math.min(d, Math.abs(x - jx) + Math.abs(yy) + Math.abs(z - jz) * .9 - .06); }   // jewels
  return d;
};
// ---- round pressed tablet (axis z, face toward the camera) with an embossed smiley: eyes + smile as shallow dents. variant 0 smile, 1 wink, 2 tongue, 3 frown
export const discSDF = (v = 0) => (x, y, z) => {
  const r = Math.hypot(x, y); const q1 = r - .86, q2 = Math.abs(z) - .15; let d = Math.hypot(Math.max(q1, 0), Math.max(q2, 0)) + Math.min(Math.max(q1, q2), 0) - .1;
  if (z > 0) { const eye = (ex, ey) => Math.hypot(x - ex, y - ey, z - .27) - .085; let e = eye(-.3, .26); if (v !== 1) e = Math.min(e, eye(.3, .26)); else e = Math.min(e, Math.max(Math.abs(y - .26) - .02, Math.abs(x - .3) - .12, Math.abs(z - .25) - .05));
    const my = v === 3 ? -.52 : -.12, sg = v === 3 ? -1 : 1; const ang = Math.atan2((y - my) * sg, x); const rr = Math.hypot(x, y - my); const arc = Math.max(Math.abs(rr - .38) - .035, ang < -.05 || ang > Math.PI + .05 ? 1 : -1);   // lower arc for a smile (mirrored for the frown)
    const mouth = Math.hypot(Math.max(Math.abs(rr - .38) - .035, 0), Math.max(z - .24, 0)) + (ang > -.05 && ang < Math.PI + .05 ? 1 : 0) * 0; const m = (y * sg - my * sg < .02 ? Math.max(Math.abs(rr - .38) - .04, z - .26) : 1);
    d = Math.max(d, -Math.min(e, m * .9), -.0) ; }
  return d;
};
