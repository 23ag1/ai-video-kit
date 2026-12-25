// Below the mist: foothills, the plain with poplars, Khor Virap on its rock, the river and the near bank.
import { rng, clamp, ss, lerp, mix, css, noise, fbm, gullies, mark, curve } from './core.js';
import { relief } from './relief.js';
const { g, W, H, u, C, L, wide, night, base, belt, soft } = window.S;
const line = (P, w, c, a, r, dry = .2) => mark(g, curve(P, 7), w * u, c, a, r, dry, .25);

// ---------- foothills: low worn hills, two planes
const hills = (y, hx, hz, seed, amp, dens, fog) => { const n = wide ? 5.2 : 3.2, X = x => x / n * W;
  const f = (x, d) => { const e = Math.pow(fbm(x * 1.15 + seed, d * .9 + seed, 3), 1.6) * 1.9, k = ss(-.9, -.2, d) * ss(.9, .2, d); return e * k * amp * (hx ? hx(x / n) : 1); };
  const hf = (x, d) => { const e = .01, z = f(x, d), a = (f(x + e, d) - z) / e, b = (f(x, d + e) - z) / e; return z + gullies(x, d, a, b, 4.5, 3) * .05 * ss(.05, .5, Math.hypot(a, b)) * amp; };
  relief(g, { W, H, hf, x0: 0, x1: n, yF: -.95, yB: .9, ny: 260, X, Y: z => y - z * hz, P: hz * .18, u, sun: n / 2, pal: C, seed: seed * 7 | 0, density: dens, contour: .5,
    fade: z => ss(.03, .42 * amp, z) * fog,
    wash: (k, f) => { const t = clamp(.5 - k.sh * .5 + (fbm(k.x * 8, k.y * 8, 3) - .5) * .5), gl = .12 + .22 * ss(.32, .38, t) + .24 * ss(.54, .6, t); const run = ss(0, .75, k.z / amp / .62 + .12 - .25 * fbm(k.x * 3, k.y * 3, 3)); return [...mix(mix(C.mist, C.rock, .22 + .5 * run), C.ink, gl * run * .62), ss(0, .25, f) * (.25 + .7 * run) * fog]; },
    stroke: (k, f, r) => { const t = clamp(.6 - k.sh * .65 - k.cv * .05); if (r() > .35 + t) return null; return { len: u * (5 + 20 * r()), w: u * (.6 + 1.7 * r() * r()), col: mix(C.rock, C.ink, .35 + t * .7), a: clamp((.28 + .6 * t) * f), dry: .45 }; } }); };
hills(H * .525, x => .55 + .6 * Math.abs(x - .45), H * .085, 3.7, 1, 1.1, .62);
belt(H * .525, H * .04, .8, 31);
hills(H * .6, x => .25 + 1.15 * Math.pow(Math.abs(x - .52) * 2, 1.3), H * .1, 9.2, 1, 1.3, .9);
belt(H * .6, H * .035, .85, 32);

// ---------- the plain: level strokes, poplar rows, a few roofs
const pl0 = H * .615, pl1 = H * .78, r0 = rng(77);
for (let i = 0; i < (wide ? 300 : 190); i++) { const t = Math.pow(r0(), .8), y = lerp(pl0, pl1, t), x = r0() * W, l = W * (.02 + .11 * r0()) * (.4 + t), a = (.1 + .28 * r0()) * ss(0, .3, t); mark(g, curve([[x, y], [x + l * .5, y + (r0() - .5) * 3 * u], [x + l, y + (r0() - .5) * 2 * u]], 10), u * (.6 + 2.2 * t * r0()), r0() < .3 ? C.ochre : C.rock, a, r0, .55); }
for (let i = 0; i < 7; i++) soft(W * r0(), lerp(pl0, pl1, .25 + .7 * r0()), W * .2, H * .012, r0() < .5 ? C.ochre : C.rock, night ? .22 : .16);
const poplar = (x, y, h, r, a = 1) => { const w = h * (.062 + .03 * r()), tone = r(), lean = (r() - .5) * h * .04, body = mix(tone < .6 ? C.ochre : C.tree, C.ink, .18 + .25 * r());
  const half = t => w * Math.pow(Math.sin(Math.PI * clamp(.06 + t * .93)), .6) * (1 - .35 * t); const Lf = [], Rt = []; for (let i = 0; i <= 14; i++) { const t = i / 14, yy = y - h * (.06 + .92 * t); Lf.push([x + lean * t - half(t) * (.8 + .4 * r()), yy]); Rt.unshift([x + lean * t + half(t) * (.8 + .4 * r()), yy]); }
  g.beginPath(); [...Lf, ...Rt].forEach((q, i) => g[i ? 'lineTo' : 'moveTo'](...q)); g.fillStyle = css(body, .34 * a); g.fill(); line([[x, y], [x + lean * .5, y - h * .5]], .7 + h / (60 * u), C.ink, .75 * a, r, .1);
  const n = Math.round(34 + h / u * 1.7); for (let i = 0; i < n; i++) { const t = i / n, sx = r() * 2 - 1, px = x + lean * t + sx * half(t), py = y - h * (.05 + .9 * t), l = h * (.06 + .07 * r()), dark = sx > 0 ? .75 : .25; mark(g, [[px, py], [px + sx * l * .07, py - l * .5], [px - sx * l * .02, py - l]], u * (.8 + h / (70 * u)) * (.6 + .7 * r()), mix(body, C.ink, dark * (.3 + .6 * r())), (.4 + .5 * r()) * a, r); }
  for (let i = 0; i < 5; i++) mark(g, [[x + (r() - .5) * w * 5, y + r() * 2 * u], [x + (r() - .5) * w * 2, y - h * .05 * r()], [x + (r() - .5) * w * 5, y - h * .04]], u * (1.2 + h / (50 * u)), mix(C.tree, C.ink, .4 * r()), .55 * a, r, .2); };
const rows = wide ? [[.03, .33, .652, 30, 64, .5], [.56, .99, .646, 28, 80, .45], [-.01, .2, .704, 78, 30, .9], [.29, .55, .686, 46, 40, .68], [.87, 1.01, .715, 100, 15, .95]]
                  : [[.02, .52, .652, 26, 46, .45], [.55, .99, .646, 24, 40, .42], [-.01, .25, .704, 62, 19, .88], [.84, 1.01, .706, 66, 13, .9]];
for (const [a, b, y, h, n, al] of rows) { if (h > 40 && !window.hazed) { window.hazed = 1; belt(H * .657, H * .013, .6, 41); } const r = rng(h * 31 + n); soft(W * (a + b) / 2, H * y, W * (b - a) * .55, u * h * .3, C.rock, .35 * al); for (let i = 0; i < n; i++) { if (noise(i * .55, h) < .34) continue; poplar(W * lerp(a, b, (i + r() * .7) / n), H * y + (r() - .5) * u * 5, u * h * (.65 + .6 * r()), r, al); } }
const hut = (x, y, s, r) => { g.fillStyle = css(mix(C.stone, C.ink, night ? .1 : .12), .95); g.fillRect(x, y - s * .5, s, s * .5); g.fillStyle = css(C.ink, .25); g.fillRect(x + s * .6, y - s * .5, s * .4, s * .5); mark(g, [[x - s * .12, y - s * .46], [x + s * .5, y - s * .86], [x + s * 1.12, y - s * .46]], s * .16, C.ink, .75, r); line([[x, y], [x + s, y]], 1, C.ink, .5, r); if (night && r() < .6) { g.fillStyle = css(C.acc, .95); g.fillRect(x + s * .4, y - s * .36, s * .16, s * .18); soft(x + s * .48, y - s * .27, s * .9, s * .7, C.acc, .35); } };
{ const r = rng(404); for (let i = 0; i < (wide ? 9 : 5); i++) hut(W * (wide ? .33 + .2 * r() : .12 + .3 * r()), H * (.695 + .012 * r()), u * (11 + 7 * r()), r); }

// ---------- river
const wy0 = H * .795, wy1 = H * .955; { const q = g.createLinearGradient(0, wy0 - H * .02, 0, wy1); q.addColorStop(0, css(C.water, 0)); q.addColorStop(.16, css(C.water, .95)); q.addColorStop(1, css(C.water, .9)); g.fillStyle = q; g.fillRect(0, wy0 - H * .02, W, H); }
soft(W * .5, H * .87, W * .16, H * .07, C.glow, night ? .8 : .85); // the light of the sky on the water

// ---------- the rock of Khor Virap
const kx = W * L.hill, ky = H * L.hillY, k = u * L.hs * (wide ? 1.16 : 1.1), span = wide ? 1.5 : 1.5;
{ const X = x => kx + x * 300 * k, f = (x, d) => { const a = Math.hypot(x / .95, d / .5), b = Math.hypot((x - .78) / .62, (d + .05) / .4), c = Math.hypot((x + .85) / .5, (d + .05) / .35); return Math.max(.95 * Math.exp(-Math.pow(a, 3.2)), .5 * Math.exp(-Math.pow(b, 2.4)), .3 * Math.exp(-Math.pow(c, 2.2))) + .2 * (fbm(x * 3.2 + 4, d * 3.2, 4) - .5) * ss(1.5, .5, Math.abs(x)) * ss(.1, .4, Math.abs(x)); };
  const hf = (x, d) => { const e = .01, z = f(x, d), a = (f(x + e, d) - z) / e, b = (f(x, d + e) - z) / e; return z + gullies(x, d, a, b, 4, 4) * .1 * ss(.2, 1, Math.hypot(a, b)) * (.5 + fbm(x * 4, d * 4, 2)); };
  const P = 34 * k, Hh = 120 * k; relief(g, { W, H, hf, x0: -span, x1: span, yF: -.75, yB: .45, ny: 320, X, Y: z => ky + 34 * k - z * Hh, P, u, sun: -1.2, pal: C, seed: 51, density: 1.5, contour: .95,
    fade: (z, x) => ss(.03, .2, z) * ss(span, span * .8, Math.abs(x)),
    wash: (q, f) => { const t = clamp(.55 - q.sh * .6 + (fbm(q.x * 12, q.y * 12 + q.z * 9, 3) - .5) * .6 - q.cv * .05), gl = .1 + .25 * ss(.3, .36, t) + .28 * ss(.52, .57, t) + .22 * ss(.72, .77, t); return [...mix(mix(C.mist, mix(C.stone, C.rock, .42), .5 + .5 * f), C.ink, gl * f * .92), ss(0, .2, f)]; },
    stroke: (q, f, r) => { const t = clamp(.6 - q.sh * .75 - q.cv * .06); if (r() > .12 + t) return null; return { len: u * (3 + 14 * r()), w: u * (.7 + 2.2 * r() * r()), col: mix(C.rock, C.ink, .45 + t * .6), a: clamp((.35 + .6 * t) * f), dry: .35 }; } }); }

{ const r = rng(33), yb = ky + 30 * k; for (let i = 0; i < 70; i++) { const x = kx + (r() * 2 - 1) * 440 * k, l = u * (14 + 60 * r()), y = yb + (r() - .2) * 9 * k; mark(g, curve([[x - l, y], [x, y - 1.5 * u * r()], [x + l, y + u * r()]], 8), u * (1 + 3 * r()), mix(C.rock, C.ink, .3 + .6 * r()), .3 + .4 * r(), r, .5); }
  for (let i = 0; i < 12; i++) soft(kx + (r() * 2 - 1) * 440 * k, yb + (10 + 8 * r()) * k, 130 * k, 9 * k, C.water, .85); }
// ---------- the monastery. Local units: 1 = k px, origin on the top of the rock
{ const r = rng(90), o = [kx - 4 * k, ky - 72 * k], p = (x, y) => [o[0] + x * k, o[1] - y * k];
  const face = (P, lit, a = 1) => { g.save(); g.beginPath(); P.forEach((q, i) => g[i ? 'lineTo' : 'moveTo'](...p(...q))); g.closePath(); const xs = P.map(q => q[0]), q = g.createLinearGradient(p(Math.min(...xs), 0)[0], 0, p(Math.max(...xs), 0)[0], 0); const A = mix(C.stone, C.snow, night ? .12 : .35 * lit), B = mix(C.stone, C.ink, night ? .35 : .28 + .25 * (1 - lit)); q.addColorStop(0, css(A, a)); q.addColorStop(1, css(B, a)); g.fillStyle = q; g.fill(); g.clip(); const y = P.map(q => q[1]), lo = Math.min(...y), hi = Math.max(...y), x0 = Math.min(...xs), x1 = Math.max(...xs); for (let i = 0; i < (x1 - x0) * (hi - lo) / 22; i++) { const x = lerp(x0, x1, r()), yy = lerp(lo, hi, r()); mark(g, [p(x, yy), p(x + 2 + 4 * r(), yy + .3 * (r() - .5)), p(x + 5 + 4 * r(), yy)], u * (.4 + .6 * r()), C.ink, .1 + .22 * r() * (.5 + (x - x0) / (x1 - x0)), r, .3); } g.restore(); };
  const edge = (P, w = 1.15, a = .88) => { for (let i = 1; i < P.length; i++) { const A = P[i - 1], B = P[i]; line([p(...A), p((A[0] + B[0]) / 2 + (r() - .5) * .7, (A[1] + B[1]) / 2 + (r() - .5) * .7), p(...B)], w, C.ink, a, r, .12); } };
  const roof = (P, a = .9) => { g.beginPath(); P.forEach((q, i) => g[i ? 'lineTo' : 'moveTo'](...p(...q))); g.closePath(); g.fillStyle = css(mix(C.rock, C.ink, night ? .55 : .4), a); g.fill(); };
  const slit = (x, y, h, w = 1.5) => { if (night) soft(...p(x, y + h / 2), 9 * k, 9 * k, C.acc, .55); g.fillStyle = css(night ? C.acc : C.ink, night ? 1 : .85); g.beginPath(); g.ellipse(...p(x, y + h / 2), w * k * .5, h * k * .5, 0, 0, 7); g.fill(); };
  const cross = (x, y, s) => { line([p(x, y), p(x, y + s)], 1.1, C.ink, .95, r, 0); line([p(x - s * .28, y + s * .64), p(x + s * .28, y + s * .64)], 1, C.ink, .95, r, 0); };
  // church: cruciform body, gables, twelve-sided drum, cone
  face([[-30, 4], [-30, 30], [-19, 40], [-8, 31], [-8, 4]], 1); face([[-8, 4], [-8, 31], [32, 29], [32, 4]], .55);
  roof([[-19, 40], [-8, 31], [33, 29], [25, 38]]); edge([[-31, 29], [-19, 40.5], [-7, 30.5]]); edge([[-30, 4], [-30, 30]]); edge([[-8, 4], [-8, 31]], .9, .7); edge([[32, 4], [32, 29], [25, 38], [-19, 40.5]]); edge([[-8, 31], [33, 29]], .9);
  face([[-9, 38], [-9, 56], [13, 56], [13, 38]], .8); for (const x of [-4, 1, 5.5, 9.5]) edge([[x, 39], [x, 55]], .6, .5);
  roof([[-11.5, 55.5], [2, 84], [15.5, 55.5]]); edge([[-11.5, 55.5], [2, 84.5], [15.5, 55.5], [-11.5, 55.5]], 1.2); for (const x of [-6, -1, 4, 9]) edge([[x, 56], [2, 82]], .6, .55); edge([[-9, 38], [-9, 56]]); edge([[13, 38], [13, 56]]);
  cross(2, 84, 9); slit(-6.5, 43, 7); slit(3, 43, 7); slit(7.5, 43, 7, 1.2); slit(-19, 15, 10, 2); slit(8, 15, 8); slit(21, 15, 8);
  // bell tower
  face([[38, 3], [38, 34], [50, 34], [50, 3]], .9); face([[40, 34], [40, 45], [48, 45], [48, 34]], .7); roof([[37.5, 45], [44, 60], [50.5, 45]]); edge([[38, 3], [38, 34], [50, 34], [50, 3]]); edge([[40, 34], [40, 45]]); edge([[48, 34], [48, 45]]); edge([[37.5, 45], [44, 60.5], [50.5, 45], [37.5, 45]]); cross(44, 60, 6); slit(44, 36, 7, 2.6);
  // curtain wall following the rock
  const top = [[-104, 2], [-70, 9], [-34, 11], [2, 10], [40, 9], [74, 5], [98, -3]], bot = [[98, -22], [60, -12], [0, -7], [-50, -10], [-104, -18]];
  face([...top, ...bot], .9); edge(top, 1.3); edge([[-104, -18], [-104, 2]], 1.2); edge([[98, -22], [98, -3]], 1.2); edge([[-70, -12], [-70, 9]], .8, .6); edge([[40, -11], [40, 9]], .8, .6);
  for (const [x, y] of [[-88, -6], [-56, -2], [-20, 0], [18, 0], [60, -4]]) slit(x, y, 3.4, 1.7);
  for (let i = 0; i < 26; i++) { const x = lerp(-120, 110, r()), q = p(x, -16 - 8 * r() - Math.abs(x) * .06); for (let j = 0; j < 7; j++) mark(g, [q, [q[0] + (r() - .5) * 9 * u, q[1] - (3 + 7 * r()) * u], [q[0] + (r() - .5) * 13 * u, q[1] - (5 + 8 * r()) * u]], u * (1 + 1.6 * r()), mix(C.tree, C.ink, r()), .5 + .4 * r(), r); } }
{ const r = rng(12); for (let i = 0; i < (wide ? 7 : 4); i++) poplar(kx + (wide ? lerp(205, 330, r()) : lerp(-330, -215, r())) * k, ky + (28 + 10 * r()) * k, u * (58 + 46 * r()), r, .95); }

// ---------- water: the rock's reflection, level dry strokes
{ const r = rng(61); g.save(); g.filter = `blur(${u * 1.2}px)`; for (let i = 0; i < 260; i++) { const x = kx + (r() + r() - 1) * 330 * k, d = Math.abs(x - kx) / (330 * k), y = H * .803 + r() * H * .055 * (1 - d * .6), l = u * (10 + 46 * r()); mark(g, [[x - l, y], [x, y + (r() - .5) * u], [x + l, y]], u * (1 + 2.6 * r()), mix(C.rock, C.ink, .3 + .4 * r()), .28 * (1 - d) * (1 - (y - H * .803) / (H * .075)), r); } g.restore();
  for (let i = 0; i < (wide ? 260 : 170); i++) { const t = r(), y = lerp(wy0 + H * .006, wy1, t), x = r() * W, l = u * (16 + 90 * r()) * (.5 + t), nearSun = Math.exp(-Math.pow((x - W * .5) / (W * .09), 2)); mark(g, curve([[x - l, y], [x, y + (r() - .5) * 2 * u], [x + l, y + (r() - .5) * u]], 8), u * (.5 + 1.3 * r() * (.5 + t)), nearSun > .4 && r() < .7 ? mix(C.disc, C.water, .25) : C.rock, (nearSun > .4 ? .55 : .12 + .3 * r()), r, .6); } }

// ---------- near bank: wet stones, reeds, a stork
const stone = (x, y, w, h, seed) => { const X = v => x + v * w, f = (a, d) => Math.sqrt(Math.max(0, 1 - Math.pow(a * (1 + .25 * (noise(a * 2 + seed, d * 2) - .5)), 2) - d * d * 1.2)) * (.8 + .4 * fbm(a * 2.4 + seed, d * 2.4, 4)); relief(g, { W, H, hf: f, x0: -1.08, x1: 1.08, yF: -.95, yB: .6, ny: 200, res: 1.5, X, Y: z => y - z * h, P: h * .3, u, sun: -1.5, pal: C, seed: seed * 13 | 0, density: 1.5, contour: 1, fade: z => ss(.0, .16, z),
  wash: (q, f) => { const t = clamp(.6 - q.sh * .6 + (fbm(q.x * 7 + seed, q.y * 7, 3) - .5) * .6), gl = .22 + .24 * ss(.32, .38, t) + .26 * ss(.55, .6, t); return [...mix(mix(C.stone, C.rock, .75), C.ink, gl + (night ? .25 : .08)), ss(0, .3, f)]; },
  stroke: (q, f, r) => r() > .7 ? null : { len: u * (6 + 14 * r()), w: u * (.9 + 2 * r() * r()), col: C.ink, a: .25 + .5 * r() * clamp(.8 - q.sh * .6), dry: .4 } }); };
const S = wide ? [[.02, .985, 300, 170, 2], [.135, 1.0, 190, 92, 5], [.23, 1.004, 110, 46, 8], [.985, .99, 260, 130, 11], [.885, 1.004, 150, 58, 14], [.31, .985, 46, 18, 21]]
               : [[.03, .988, 210, 130, 2], [.2, 1.0, 120, 62, 5], [.98, .99, 190, 108, 11], [.83, 1.002, 100, 44, 14], [.33, .986, 34, 14, 21]];
const reed = (x, y, h, r) => { const b = (r() - .35) * h * .5, c = r(); mark(g, curve([[x, y], [x + b * .15, y - h * .45], [x + b * .55, y - h * .82], [x + b, y - h * (.95 + .05 * c)]], 9), u * (1 + 1.1 * r()), mix(C.tree, C.ink, .4 + .6 * r()), .6 + .35 * r(), r, .05, .1);
  if (r() < .42) { const t = [x + b, y - h]; for (let i = 0; i < 9; i++) mark(g, [[t[0] - b * .03 * i, t[1] + u * i * 2.2], [t[0] + (2 + 3 * r()) * u * Math.sign(b || 1), t[1] + u * (i * 2.2 - 2)], [t[0] + (5 + 4 * r()) * u * Math.sign(b || 1), t[1] + u * (i * 2.2 + 3)]], u * 1.1, mix(C.ochre, C.ink, .35), .7, r); }
  if (r() < .5) mark(g, curve([[x + b * .1, y - h * .35], [x + b * .4 + h * .14, y - h * .52], [x + b * .5 + h * .28, y - h * .4]], 8), u * 1.6, mix(C.tree, C.ink, .6), .7, r, 0, .05); };
const clump = (a, b, y, h, n, seed) => { const r = rng(seed); for (let i = 0; i < n; i++) reed(W * lerp(a, b, r()), H * y + r() * u * 14, u * h * (.5 + .65 * r()), r); };
if (wide) { clump(.0, .09, .965, 150, 46, 1); clump(.1, .2, .985, 96, 34, 2); clump(.9, 1.0, .97, 130, 44, 3); } else { clump(0, .14, .965, 120, 30, 1); clump(.86, 1, .97, 110, 28, 3); }
for (const s of S) stone(W * s[0], H * s[1], s[2] * u / 2 * (wide ? 1 : .95), s[3] * u / 2 * 2 * .9, s[4]);
if (wide) { clump(.04, .16, 1.0, 110, 26, 6); clump(.93, 1.0, 1.0, 100, 22, 7); } else { clump(.05, .2, 1.0, 84, 14, 6); clump(.9, 1, 1.0, 84, 12, 7); }
{ const r = rng(8), s = u * (wide ? 1.25 : 1.05), o = [W * (wide ? .335 : .345), H * (wide ? .956 : .962)], p = (x, y) => [o[0] + x * s, o[1] - y * s], white = night ? mix(C.snow, C.snowSh, .15) : C.snow;
  for (let i = 0; i < 10; i++) { const y = -1 - i * 2.4, w = 13 - i; mark(g, [p(-w, y), p(0, y - .4), p(w, y)], u * 1.1, i % 3 ? C.rock : white, .4, r, .5); }
  line([p(-2, 22), p(-2.5, 11), p(-1.5, 0)], 1.1, C.red, .95, r, 0); line([p(3, 22), p(4, 11), p(3, 0)], 1.1, C.red, .95, r, 0);
  const body = [[12, 41], [7, 45], [-2, 43], [-14, 33], [-22, 24], [-12, 22], [0, 20], [9, 25], [13, 34]]; g.beginPath(); curve([...body, body[0]].map(q => p(...q)), 6).forEach((q, i) => g[i ? 'lineTo' : 'moveTo'](...q)); g.fillStyle = css(white, .98); g.fill();
  mark(g, curve([p(9, 40), p(13, 49), p(10, 57), p(14, 63)], 8), s * 5.2, white, 1, r, 0, .8); g.beginPath(); g.ellipse(...p(15, 64), s * 3.6, s * 2.9, 0, 0, 7); g.fillStyle = css(white, 1); g.fill();
  for (let i = 0; i < 9; i++) mark(g, [p(2 - i * 1.4, 32 - i * .6), p(-10 - i * 1.2, 27 - i * .8), p(-24 - r() * 5, 21 - i * .7)], s * 2.2, C.ink, .86, r);
  line([p(18, 64.4), p(25, 62.6), p(33, 60)], 1.5, C.red, 1, r, 0); g.fillStyle = css(C.ink); g.beginPath(); g.arc(...p(16.2, 64.8), s * .7, 0, 7); g.fill(); line([p(12, 41), p(13.4, 49), p(10.6, 57), p(13, 66)], .7, C.ink, .5, r, .2); line([p(13, 34), p(9, 25), p(0, 20)], .7, C.ink, .5, r, .2); }

// ---------- birds far off, and the grain of the sheet
{ const r = rng(3), bx = W * (wide ? .155 : .3), by = H * (wide ? .165 : .192); for (const [x, y, s] of [[0, 0, 1], [34, -13, .9], [66, -22, .8], [30, 15, .85], [62, 26, .74], [98, -27, .62]]) { const q = u * s * (wide ? .8 : .66), X = bx + x * u * (wide ? 1 : .8), Y = by + y * u * (wide ? 1 : .8); mark(g, curve([[X - 10 * q, Y - 4 * q], [X - 4 * q, Y - 3.4 * q], [X, Y]], 6), q * 1.3, C.ink, .66, r); mark(g, curve([[X, Y], [X + 4 * q, Y - 4.6 * q], [X + 11 * q, Y - 3 * q]], 6), q * 1.3, C.ink, .66, r); } }
{ const im = g.getImageData(0, 0, W, H), D = im.data; for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4, f = Math.pow(1 - Math.abs(2 * noise(x * .012 + y * .004, y * .5) - 1), 10), n = (noise(x * .45, y * .45) - .5) * 5 + (noise(x * .006, y * .006) - .5) * 7 + f * 5 - 1; D[i] += n; D[i + 1] += n; D[i + 2] += n * .95; } g.putImageData(im, 0, 0); }
