// Shared tools: seeded random, value noise, erosion noise, tapered brush marks.
export const rng = s => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x;
export const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const lerp = (a, b, t) => a + (b - a) * t;
export const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
export const mix = (a, b, t) => [0, 1, 2].map(i => a[i] + (b[i] - a[i]) * t);
export const css = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;
const h2 = (x, y) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
export function noise(x, y) {
  const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return lerp(lerp(h2(i, j), h2(i + 1, j), u), lerp(h2(i, j + 1), h2(i + 1, j + 1), u), v);
}
export function fbm(x, y, o = 4) { let v = 0, a = .5, s = 0; for (let i = 0; i < o; i++) { v += a * noise(x, y); s += a; x = x * 2.03 + 17.1; y = y * 2.03 + 9.2; a *= .5; } return v / s; }
// Gullies that run along the slope and branch (waves across the direction d, blended between cells).
function cell(px, py, dx, dy, out) {
  const ix = Math.floor(px), iy = Math.floor(py), fx = px - ix, fy = py - iy; let a = 0, b = 0, c = 0, w = 0;
  for (let i = -2; i <= 1; i++) for (let j = -2; j <= 1; j++) {
    const hx = h2(ix - i, iy - j) * .5, hy = h2(ix - i + 57, iy - j + 113) * .5, qx = fx + i - hx, qy = fy + j - hy;
    const k = Math.exp(-2 * (qx * qx + qy * qy)), m = (qx * dx + qy * dy) * 6.2832, s = -Math.sin(m);
    w += k; a += Math.cos(m) * k; b += s * (qx + dx) * k; c += s * (qy + dy) * k;
  }
  out[0] = a / w; out[1] = b / w; out[2] = c / w;
}
const T = [0, 0, 0];
export function gullies(x, y, gx, gy, f0, oct = 4) {
  const l = Math.hypot(gx, gy) || 1, dx = -gy / l, dy = gx / l; let h = 0, sx = 0, sy = 0, a = .55, f = f0;
  for (let i = 0; i < oct; i++) { cell(x * f, y * f, dx - sy * .55, dy + sx * .55, T); h += T[0] * a; sx += T[1] * a; sy += T[2] * a; a *= .5; f *= 2; }
  return h;
}
// One brush mark: a tapered filled shape along the points; `dry` breaks it into pieces and frays the edge.
export function mark(g, pts, w, col, a, r, dry = 0, tail = .12) {
  const n = pts.length; if (n < 2) return;
  const run = (i0, i1) => {
    const L = [], R = [];
    for (let i = i0; i <= i1; i++) {
      const p = pts[i], q = pts[Math.min(i + 1, n - 1)], o = pts[Math.max(i - 1, 0)];
      const dx = q[0] - o[0], dy = q[1] - o[1], l = Math.hypot(dx, dy) || 1, t = i / (n - 1), e = (i - i0) / Math.max(1, i1 - i0);
      const k = w * .5 * (tail + (1 - tail) * Math.pow(Math.sin(Math.PI * clamp(t * .86 + .1)), .7)) * Math.min(1, .25 + 3 * Math.min(e, 1 - e)) * (.75 + r() * .5);
      L.push([p[0] - dy / l * k, p[1] + dx / l * k]); R.push([p[0] + dy / l * k, p[1] - dx / l * k]);
    }
    g.beginPath(); g.moveTo(...L[0]); for (const p of L) g.lineTo(p[0], p[1]); for (let i = R.length - 1; i >= 0; i--) g.lineTo(R[i][0], R[i][1]); g.closePath(); g.fill();
  };
  g.fillStyle = css(col, a);
  if (!dry || n < 5) return run(0, n - 1);
  let i = 0; while (i < n - 1) { const e = Math.min(n - 1, i + 2 + Math.floor(r() * n * (1 - dry))); run(i, e); i = e + (r() < dry ? 1 + Math.floor(r() * 2) : 0); }
}
export function curve(P, n = 8) {
  const o = []; for (let i = 0; i < P.length - 1; i++) { const a = P[i - 1] || P[i], b = P[i], c = P[i + 1], d = P[i + 2] || c;
    for (let s = 0; s < n; s++) { const t = s / n, u = t * t, v = u * t; o.push([0, 1].map(k => .5 * (2 * b[k] + (c[k] - a[k]) * t + (2 * a[k] - 5 * b[k] + 4 * c[k] - d[k]) * u + (3 * b[k] - a[k] - 3 * c[k] + d[k]) * v))); } }
  o.push(P[P.length - 1]); return o;
}
