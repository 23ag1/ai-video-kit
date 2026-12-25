// Ararat above the valley, Khor Virap and the river below. ?c=wide|tall &t=day|night
import { rng, clamp, ss, lerp, hex, mix, css, noise, fbm, gullies, mark, curve } from './core.js';
import { relief } from './relief.js';
import { meta, data } from './ararat.js';
const Q = new URLSearchParams(location.search), wide = Q.get('c') !== 'tall', night = Q.get('t') === 'night';
const W = wide ? 2880 : 1440, H = wide ? 2520 : 2680, u = wide ? 2 : 2.2;
const cv = document.getElementById('c'); cv.width = W; cv.height = H; const g = cv.getContext('2d', { willReadFrequently: false });
const C = Object.fromEntries(Object.entries(night ? {
  paper: '#1a2136', sky: '#10162a', glow: '#56648c', disc: '#f3ead2', mist: '#3b4561', snow: '#cfd6e6', snowSh: '#5d6984', warm: '#d9d3d8',
  rock: '#2a3147', ink: '#05070d', far: '#2b344a', wood: '#1a1f2e', stone: '#4a4e5e', tree: '#141a28', ice: '#56658a', plain: '#262b42', ochre: '#39343a', water: '#2a3450', acc: '#ffb06a', red: '#b5584a'
} : {
  paper: '#f1ece1', sky: '#d8dbdb', glow: '#f6dcca', disc: '#d9674a', mist: '#f4f0e7', snow: '#fffdf8', snowSh: '#b3bcc9', warm: '#f8ddd0',
  rock: '#7f8893', ink: '#22252c', far: '#bcc3c9', wood: '#54545a', stone: '#d9c4ad', tree: '#4a4c45', ice: '#9eadc4', plain: '#918f9d', ochre: '#b98a4e', water: '#dfe1de', acc: '#c9583a', red: '#b9402b'
}).map(([k, v]) => [k, hex(v)]));
const L = wide ? { cx: .665, k: 1.55, ex: 1.7, snowY: .382, foot: .455, sunX: .5, sunY: .262, sunR: 62, hill: .735, hillY: .735, hs: 1 }
               : { cx: .625, k: .78, ex: 2.05, snowY: .334, foot: .44, sunX: .49, sunY: .238, sunR: 42, hill: .55, hillY: .74, hs: .82 };
const soft = (x, y, rx, ry, c, a, p = .0) => { g.save(); g.translate(x, y); g.scale(rx, ry); const q = g.createRadialGradient(0, 0, p, 0, 0, 1); q.addColorStop(0, css(c, a)); q.addColorStop(.5, css(c, a * .55)); q.addColorStop(1, css(c, 0)); g.fillStyle = q; g.fillRect(-1, -1, 2, 2); g.restore(); };
const belt = (y, h, a, seed, c = C.mist) => { const r = rng(seed); for (let i = 0; i < 16; i++) soft(W * (r() * 1.2 - .1), y + (r() - .5) * h * .9, W * (.14 + .2 * r()), h * (.35 + .5 * r()), c, a * (.35 + .65 * r())); };

// ---------- sky
g.fillStyle = css(C.paper); g.fillRect(0, 0, W, H);
{ const q = g.createLinearGradient(0, 0, 0, H * .46); q.addColorStop(0, css(C.sky, night ? .95 : .6)); q.addColorStop(.55, css(C.sky, night ? .5 : .16)); q.addColorStop(1, css(C.mist, .0)); g.fillStyle = q; g.fillRect(0, 0, W, H * .46); }
const SX = W * L.sunX, SY = H * L.sunY;
soft(SX, SY, W * (wide ? .34 : .6), H * .17, C.glow, night ? .75 : .95); soft(SX, SY, W * (wide ? .13 : .26), H * .075, C.glow, night ? .8 : .7);
{ const R = L.sunR * u; g.save(); g.filter = `blur(${u * .7}px)`; const q = g.createRadialGradient(SX - R * .3, SY - R * .35, R * .1, SX, SY, R); q.addColorStop(0, css(mix(C.disc, C.snow, night ? .45 : .1), .96)); q.addColorStop(1, css(C.disc, night ? .9 : .84)); g.fillStyle = q; g.beginPath(); for (let a = 0; a < 6.3; a += .05) { const k = R * (1 + .012 * (noise(a * 3, 4) - .5)); g.lineTo(SX + Math.cos(a) * k, SY + Math.sin(a) * k); } g.fill(); g.restore();
  if (night) { g.save(); g.filter = `blur(${u * 4}px)`; g.fillStyle = css(C.ochre, .13); for (const [a, b, c] of [[-.3, -.2, .26], [.2, .1, .3], [-.1, .42, .2], [.38, -.35, .14]]) { g.beginPath(); g.ellipse(SX + a * R, SY + b * R, c * R, c * R * .7, .4, 0, 7); g.fill(); } g.restore(); } }
if (night) { const r = rng(5); for (let i = 0; i < 420; i++) { const x = r() * W, y = r() * r() * H * .3, d = Math.hypot(x - SX, (y - SY) * 1.2); if (d < W * .12) continue; g.fillStyle = css(C.snow, .25 + .65 * r() * r()); g.beginPath(); g.arc(x, y, u * (.45 + .75 * r() * r() * r()), 0, 7); g.fill(); } }

// ---------- far ranges
const X = x => W * L.cx + x * L.k * 200; // 1 unit = 200 px of the 1800 px wide view
const base = H * L.foot, X0 = p => (p - W * L.cx) / (L.k * 200);
const range = (y0, amp, f, seed, col, a) => { g.beginPath(); g.moveTo(0, y0 + amp * 2); for (let x = 0; x <= W; x += 3) { const n = 1 - Math.abs(2 * fbm(x * f / W, seed, 5) - 1); g.lineTo(x, y0 - amp * n * n * (1.3 - .5 * Math.sin(x / W * 3.1))); } g.lineTo(W, y0 + amp * 2); const q = g.createLinearGradient(0, y0 - amp, 0, y0 + amp * .9); q.addColorStop(0, css(col, a)); q.addColorStop(1, css(col, 0)); g.fillStyle = q; g.fill(); };

// ---------- Ararat: the real relief (see dem/bake.mjs), taller than life by L.ex
const sunW = (SX - W * L.cx) / (X(1) - X(0)), raw = Uint8Array.from(atob(data), c => c.charCodeAt(0)), Zm = new Int16Array(raw.buffer), yu = meta.f / 25000 / 200;
const hf = (x, y) => { const a = clamp((x * 200 + 1244 - meta.x0) / meta.dx, 0, meta.nx - 1.001), b = clamp(y / yu / meta.dd, 0, meta.ny - 1.001), i = a | 0, j = b | 0, q = j * meta.nx + i, f = a - i, h = b - j;
  const z = lerp(lerp(Zm[q], Zm[q + 1], f), lerp(Zm[q + meta.nx], Zm[q + meta.nx + 1], f), h) / meta.scale / 200;
  return z; };
const Hz = L.k * 200 * L.ex, foot = H * L.snowY + .2 * Hz, fadeA = z => ss(.12, .34, z); // the snow ends at z = .2, the lilac plain lies under it
const snow = (x, y, z, cv, sl) => (z - .33 - .2 * (fbm(x * 5 + 3, y * 5, 5) - .5)) / .06 - cv * .12 + (fbm(x * 38, y * 38, 2) - .5) * 1.1 - ss(.5, .8, sl) * 1.4 * (1 - ss(.5, .95, z));
relief(g, { W, H, hf, x0: X0(0), x1: X0(W), yF: 0, yB: (meta.ny - 2) * meta.dd * yu, ny: 768, X, Y: z => foot - z * Hz, P: 0, u, sun: sunW, pal: C, fade: fadeA, snow, seed: 11, density: wide ? 1 : 1.1, contour: .7, gain: 2.4, shadow: .75, line: true,
  wash: (k, f) => { const gr = fbm(k.x * 7, k.y * 7, 3) - .5, t = clamp(.52 - k.sh * .55 + clamp(-k.cv * .12, -.14, .3)), lit = clamp(k.sh);
    const rock = mix(mix(C.mist, C.plain, .35 + .65 * f), mix(C.rock, C.ink, .35), clamp((t - .12 + gr * .5) * .75) * f);
    const e = lit + gr * .12; let sn = mix(C.ice, C.snow, .12 + .4 * ss(.26, .36, e) + .48 * ss(.5, .62, e)); sn = mix(sn, mix(C.rock, C.ice, .25), .92 * (1 - ss(-.12, .2, e))); sn = mix(sn, C.warm, .5 * ss(.6, .95, lit) * ss(.6, 1.1, k.z));
    return [...mix(rock, sn, ss(-.4, .4, k.sn)), ss(0, .75, f)]; },
  stroke: (k, f, r) => { const t = clamp(.58 - k.sh * .75 + clamp(-k.cv * .12, -.2, .35));
    if (k.sn > .1) { if (t < .3 || r() > (t - .2) * 1.15) return null; return { len: u * (6 + 24 * r()), w: u * (.5 + 1.3 * r() * r()), col: mix(C.ice, C.ink, .25 + .6 * r() * r()), a: .2 + .55 * t, dry: .45 }; }
    if (r() > .25 + t * .8) return null; return { len: u * (6 + 20 * r()), w: u * (.6 + 1.4 * r() * r()), col: mix(C.rock, C.ink, clamp(.2 + t * .7)), a: clamp((.2 + .6 * t) * f), dry: .4 + .3 * r() }; } });

// mist between the mountain and the valley
belt(foot - Hz * .06, H * .028, .75, 23); belt(base - H * .012, H * .05, .8, 21); belt(base + H * .035, H * .045, .95, 22);
window.S = { g, W, H, u, C, L, wide, night, X, base, belt, soft, range };
