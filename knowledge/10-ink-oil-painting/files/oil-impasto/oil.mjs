// Oil paint on canvas, simulated per stroke. Every bristle carries its own paint, picks up wet paint
// from the canvas on the way, leaves furrows, pushes ridges to the sides and a lip where the brush lifts.
// Colour is linear reflectance; paints mix by geometric mean, so blue and yellow give green.
import { deflateSync } from 'node:zlib'; import { writeFileSync } from 'node:fs';
export const rng = s => () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export const clamp = (x, a = 0, b = 1) => x < a ? a : x > b ? b : x, lerp = (a, b, t) => a + (b - a) * t;
export const ss = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const h2 = (x, y) => { let n = Math.imul(x, 374761393) + Math.imul(y, 668265263) | 0; n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
export const noise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return lerp(lerp(h2(i, j), h2(i + 1, j), u), lerp(h2(i, j + 1), h2(i + 1, j + 1), u), v); };
export const fbm = (x, y, o = 4) => { let v = 0, a = .5, s = 0; for (let i = 0; i < o; i++) { v += a * noise(x, y); s += a; x = x * 2.03 + 17.1; y = y * 2.03 + 9.2; a *= .5; } return v / s; };
const toLin = c => c <= .04045 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4), toS = c => c <= .0031308 ? c * 12.92 : 1.055 * Math.pow(c, 1 / 2.4) - .055;
export const hex = h => [1, 3, 5].map(i => toLin(parseInt(h.slice(i, i + 2), 16) / 255));
export const toLab = ([r, g, b]) => { const l = Math.cbrt(.4122214708 * r + .5363325363 * g + .0514459929 * b), m = Math.cbrt(.2119034982 * r + .6806995451 * g + .1073969566 * b), s = Math.cbrt(.0883024619 * r + .2817188376 * g + .6299787005 * b); return [.2104542553 * l + .793617785 * m - .0040720468 * s, 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s]; };
export const fromLab = ([L, a, b]) => { const l = (L + .3963377774 * a + .2158037573 * b) ** 3, m = (L - .1055613458 * a - .0638541728 * b) ** 3, s = (L - .0894841775 * a - 1.291485548 * b) ** 3; return [4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s].map(v => clamp(v, .004, 1)); };
export const mixLab = (a, b, t) => { const A = toLab(a), B = toLab(b); return fromLab([0, 1, 2].map(i => lerp(A[i], B[i], t))); };
export const ramp = stops => { const L = stops.map(([t, c]) => [t, toLab(hex(c))]); return t => { if (t <= L[0][0]) return fromLab(L[0][1]); for (let i = 1; i < L.length; i++) if (t <= L[i][0]) { const k = (t - L[i - 1][0]) / (L[i][0] - L[i - 1][0]); return fromLab([0, 1, 2].map(j => lerp(L[i - 1][1][j], L[i][1][j], k))); } return fromLab(L[L.length - 1][1]); }; };
// broken colour: the same paint, a little lighter or darker, warmer or colder
export const shift = (c, dL, hue = 0, ch = 1) => { const [L, a, b] = toLab(c), k = Math.cos(hue), s = Math.sin(hue); return fromLab([clamp(L + dL, .06, .985), (a * k - b * s) * ch, (a * s + b * k) * ch]); };

export class Oil {
  // H paint surface in pixels, Wt the part of it that is still wet, C linear reflectance, G weave
  constructor(w, h, ground, seed = 1) {
    this.w = w; this.h = h; this.r = rng(seed); this.C = new Float32Array(w * h * 3); this.H = new Float32Array(w * h); this.G = new Float32Array(w * h); this.Wt = new Float32Array(w * h); this.st = new Int32Array(w * h); this.n = 0;
    const l = ground.map(v => Math.log(v));
    for (let y = 0, i = 0; y < h; y++) for (let x = 0; x < w; x++, i++) {
      const X = x / 2.55 + 1.1 * noise(x * .03, y * .012) + .25 * noise(x * .02, y * .4), Y = y / 2.55 + 1.1 * noise(x * .012 + 7, y * .03) + .25 * noise(x * .4, y * .02), ix = Math.floor(X), iy = Math.floor(Y), fx = X - ix - .5, fy = Y - iy - .5, up = (ix + iy) & 1, tx = .75 + .5 * h2(ix, 5), ty = .75 + .5 * h2(7, iy);
      const wv = clamp(up ? (1 - 3.1 * fx * fx) * tx * (1 - 1.2 * fy * fy) : (1 - 3.1 * fy * fy) * ty * (1 - 1.2 * fx * fx)); this.G[i] = wv; this.H[i] = wv * .6 + .3 * fbm(x * .2, y * .2, 2); const t = (fbm(x * .004, y * .004, 4) - .5) * .5 + (wv - .6) * .22 + (h2(x, y) - .5) * .08; for (let c = 0; c < 3; c++) this.C[i * 3 + c] = Math.exp(l[c] + t);
    }
  }
  dry(f = 1) { const W = this.Wt; for (let i = 0; i < W.length; i++) W[i] *= 1 - f; }
  // One stroke is marched hair by hair in its own (length, width) grid: hairs scrape wet paint, trade colour with it,
  // leave a thin film, and the scraped volume is squeezed out into side crests and dropped where the brush lifts.
  stroke(pts, o) {
    const { w: W, h: Hh, C, H, G, Wt, st } = this, r = this.r, ds = 1.4, P = [[pts[0][0], pts[0][1]]]; let acc = 0;
    for (let i = 1; i < pts.length; i++) { const [x0, y0] = pts[i - 1], [x1, y1] = pts[i], d = Math.hypot(x1 - x0, y1 - y0); if (d < 1e-6) continue; let t = ds - acc; while (t <= d) { P.push([lerp(x0, x1, t / d), lerp(y0, y1, t / d)]); t += ds; } acc = d - (t - ds); }
    const n = P.length; if (n < 5) return; const L = (n - 1) * ds, id = ++this.n, T = P.map((p, i) => { const a = P[Math.max(0, i - 2)], b = P[Math.min(n - 1, i + 2)], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / d, (b[1] - a[1]) / d]; });
    const hw = o.w / 2, mar = clamp(o.w * .16, 2.5, 6), ce = 1, M = Math.ceil((o.w + 2 * mar) / ce) + 1, load = o.load ?? 1, thick = o.thick ?? 1.5, pick = o.pick ?? .5, rag = o.rag ?? 1, h0 = o.hide ?? .16, ph = r() * 999, lip = o.lip ?? (r() < .45 ? 1 : .15), fall = o.fall ?? .9;
    const c = o.c.map(v => Math.log(v)), c2 = (o.c2 || o.c).map(v => Math.log(v)), tf = clamp(o.w * .17, 3.5, 9), S = new Float32Array(M * 3), ld = new Float32Array(M), fu = new Float32Array(M), sb = new Float32Array(M), eb = new Float32Array(M), tj = new Float32Array(M), side = r() < .5 ? 1 : -1;
    for (let j = 0; j < M; j++) {
      const t = tj[j] = -hw - mar + j * ce, q = t / hw, tu = noise(t / tf + ph, 1.5), fi = .6 * noise(t * .78 + ph, 3.5) + .4 * r(); ld[j] = Math.abs(q) <= 1 ? load * (.55 + .65 * tu + .25 * r()) : 0; fu[j] = clamp(.42 + .42 * (tu - .5) + 2.1 * (fi - .5) + (r() < .07 ? -.5 : 0) + .2 * q * q, 0, 1.5);
      sb[j] = o.w * rag * (.1 * q * q + .16 * noise(t / tf + ph, 7) + .05 * r()); eb[j] = o.w * rag * (.14 * q * q + (lip > .5 ? .16 : .62) * noise(t / tf + ph, 13) + (lip > .5 ? .05 : .3) * r() * r()); const m = clamp(ss(-.7, 1.1, q * side) * .8 + 1.1 * (noise(t / tf * 1.3 + ph, 21) - .5)); for (let e = 0; e < 3; e++) S[j * 3 + e] = lerp(c[e], c2[e], m) + (r() - .5) * .1;
    }
    const rd = new Float32Array(M).fill(-1), dH = new Float32Array(n * M), RF = new Float32Array(n * M), F = new Float32Array(n * M), A = new Float32Array(n * M), K = new Float32Array(n * M * 3), wd = new Float32Array(n), dirt = [c[0], c[1], c[2]], je = Math.round(mar / ce), jf = M - 1 - je; let E = thick * o.w * .12 * load;
    for (let i = 0; i < n; i++) {
      const s = i * ds, u = s / L, pr = ss(-.06, .1, u) * (1 - .55 * ss(.55, 1, u)), [px, py] = P[i], [tx, ty] = T[i]; wd[i] = (o.taper ? Math.pow(Math.sin(Math.PI * clamp(.14 + u * (.84))), .55) : .86 + .14 * ss(0, .14, u)) * (.93 + .16 * noise(s * .03 + ph, 31)); let sc = 0;
      for (let j = je; j <= jf; j++) {
        if (s < sb[j] || s > L - eb[j]) continue; const t = tj[j] * wd[i], x = (px - ty * t) | 0, y = (py + tx * t) | 0; if (x < 0 || y < 0 || x >= W || y >= Hh) continue; const z = y * W + x, wet = Wt[z], l = ld[j]; rd[j] = rd[j] < 0 ? H[z] : rd[j] + (H[z] - rd[j]) * .1; if (j > je && rd[j - 1] >= 0) { const m = (rd[j] + rd[j - 1]) * .5; rd[j] += (m - rd[j]) * .5; rd[j - 1] += (m - rd[j - 1]) * .5; }
        let co = 1; if (l < .6) { const e = .86 - l * 1.45; co = ss(e - .13, e + .13, G[z] * .5 + .5 * noise(s * .09 + ph, j * .7) + clamp(wet * .15, 0, .25)); } if (co < .02) continue;
        const mv = wet * (o.scrape ?? .5) * co * pr, f = clamp(fu[j] + .55 * (noise(s * .05 + ph, j * .8) - .5), 0, 1.5), film = thick * l * co * (.09 + .74 * f) * (.75 + .25 * pr), ex = clamp(pick * (mv * .5 + .012) / (mv * .5 + .012 + film + .05) * ds * .16, 0, .5), q = i * M + j;
        for (let e = 0; e < 3; e++) { const cz = Math.log(C[z * 3 + e] + 1e-4); S[j * 3 + e] += (cz - S[j * 3 + e]) * ex; if (mv > .02) dirt[e] += (cz - dirt[e]) * .004; K[q * 3 + e] = S[j * 3 + e]; }
        dH[q] = film - mv * .8; F[q] = co * clamp(film * .8 + wet * .22, 0, .85); RF[q] = rd[j] * F[q]; A[q] = co * (1 - Math.exp(-(film + mv * .35) / h0)); sc += mv * .55 + film * .17; ld[j] *= 1 - fall * ds / L * (.5 + .9 * f);
      }
      // squeezed-out paint: uneven on the two sides, builds up and breaks off
      E += sc * ce; const b = .25 + .5 * noise(s * .022 + ph, 41), rl = E * clamp(ds / (o.w * .55), 0, .5); E -= rl;
      for (const [sd, sh] of [[-1, b], [1, 1 - b]]) { const cr = noise(s * .028 + ph, 50 + sd), br = ss(.12, .75, cr) * (.72 + .56 * noise(s * .21, 60 + sd + ph)), v = Math.min(rl * sh / ds * br * 1.7 * (o.crest ?? 1), 4.2), e0 = sd < 0 ? je : jf; if (v < .04 || s < o.w * .05 || s > L - o.w * .12) continue; const rw = 1.05 + .42 * v, off = (noise(s * .07 + ph, 70 + sd) - .5) * 3.2; for (let j = Math.max(0, e0 - 5); j <= Math.min(M - 1, e0 + 5); j++) { const d = ((j - e0) * sd * ce - off) / rw, g = d > 0 ? Math.max(0, 1 - d * 1.15) : Math.max(0, 1 + d * .62); if (!g) continue; const q = i * M + j, hh = v * g * g * 1.25, a = 1 - Math.exp(-hh / h0); dH[q] += hh; const js = sd < 0 ? je + 1 : jf - 1; for (let e = 0; e < 3; e++) { const rc = lerp(S[js * 3 + e], dirt[e], .3); K[q * 3 + e] = A[q] > .01 ? lerp(K[q * 3 + e], rc, a * .7) : rc; } A[q] = Math.max(A[q], a); } }
    }
    // the lip where the brush lifts off: what is left in front of it, in lumps
    if (lip > .05) for (let j = je; j <= jf; j++) { const e = L - eb[j], v = Math.min(E / o.w * 2.1 * lip * (.1 + 1.6 * noise(tj[j] * .13 + ph, 81)), 4); if (v < .06) continue; const i0 = e / ds; for (let i = Math.max(0, Math.floor(i0 - 5)); i <= Math.min(n - 1, i0 + 2); i++) { const d = i - i0, g = d > 0 ? Math.max(0, 1 - d * .75) : Math.max(0, 1 + d / 4.2), q = i * M + j, hh = v * g * g * (.8 + .4 * fu[j]), a = 1 - Math.exp(-hh / h0); dH[q] += hh; if (A[q] < .02) for (let k = 0; k < 3; k++) K[q * 3 + k] = S[j * 3 + k]; A[q] = Math.max(A[q], a); } }
    // back onto the canvas, every pixel once
    for (let i = 0; i < n - 1; i++) {
      const [x0, y0] = P[i], [x1, y1] = P[i + 1], [ax, ay] = T[i], [bx, by] = T[i + 1], R = hw * 1.1 + mar + 1, X0 = Math.max(0, Math.floor(Math.min(x0, x1) - R)), X1 = Math.min(W - 1, Math.ceil(Math.max(x0, x1) + R)), Y0 = Math.max(0, Math.floor(Math.min(y0, y1) - R)), Y1 = Math.min(Hh - 1, Math.ceil(Math.max(y0, y1) + R));
      for (let y = Y0; y <= Y1; y++) {
        // only the pixels between the two cross-sections
        let lo = X0, hi = X1; if (Math.abs(ax) > .02) { const v = x0 - (y - y0) * ay / ax; if (ax > 0) lo = Math.max(lo, Math.ceil(v - 1)); else hi = Math.min(hi, Math.floor(v + 1)); } if (Math.abs(bx) > .02) { const v = x1 - (y - y1) * by / bx; if (bx > 0) hi = Math.min(hi, Math.floor(v + 1)); else lo = Math.max(lo, Math.ceil(v - 1)); }
        for (let x = lo; x <= hi; x++) {
          const z = y * W + x; if (st[z] === id) continue; const a = (x - x0) * ax + (y - y0) * ay; if (a < 0) continue; const b = (x - x1) * bx + (y - y1) * by; if (b > 0) continue; const u = a - b > 1e-6 ? a / (a - b) : 0, t = -(x - x0 - (x1 - x0) * u) * (ay + (by - ay) * u) + (y - y0 - (y1 - y0) * u) * (ax + (bx - ax) * u), jj = (t / lerp(wd[i], wd[i + 1], u) + hw + mar) / ce; if (jj < 0 || jj >= M - 1) continue;
          const j = jj | 0, f = jj - j, q = i * M + j, w00 = (1 - u) * (1 - f), w01 = (1 - u) * f, w10 = u * (1 - f), w11 = u * f, al = A[q] * w00 + A[q + 1] * w01 + A[q + M] * w10 + A[q + M + 1] * w11; st[z] = id; if (al < .01) continue; const dh = dH[q] * w00 + dH[q + 1] * w01 + dH[q + M] * w10 + dH[q + M + 1] * w11 + RF[q] * w00 + RF[q + 1] * w01 + RF[q + M] * w10 + RF[q + M + 1] * w11 - H[z] * (F[q] * w00 + F[q + 1] * w01 + F[q + M] * w10 + F[q + M + 1] * w11); H[z] += dh; Wt[z] = Math.max(0, Wt[z] + dh);
          const a0 = A[q] * w00, a1 = A[q + 1] * w01, a2 = A[q + M] * w10, a3 = A[q + M + 1] * w11, sa = a0 + a1 + a2 + a3; for (let e = 0; e < 3; e++) { const k = (K[q * 3 + e] * a0 + K[(q + 1) * 3 + e] * a1 + K[(q + M) * 3 + e] * a2 + K[(q + M + 1) * 3 + e] * a3) / sa, i3 = z * 3 + e; C[i3] += (Math.exp(k) - C[i3]) * al; }
        }
      }
    }
  }
  // raking light from the upper left: relief, cast shadows, darkness in the furrows, small glints of oil
  render(file, o = {}) {
    const { w, h, C, H } = this, B = new Float32Array(w * h), out = Buffer.alloc((w * 3 + 1) * h), k = o.relief ?? .74, r = rng(5), box = (src, R) => { const t = new Float32Array(w * h), A = new Float32Array(w * h), N = 2 * R + 1; for (let y = 0; y < h; y++) { let s = 0; for (let x = -R; x <= R; x++) s += src[y * w + clamp(x, 0, w - 1)]; for (let x = 0; x < w; x++) { t[y * w + x] = s / N; s += src[y * w + Math.min(w - 1, x + R + 1)] - src[y * w + Math.max(0, x - R)]; } } for (let x = 0; x < w; x++) { let s = 0; for (let y = -R; y <= R; y++) s += t[clamp(y, 0, h - 1) * w + x]; for (let y = 0; y < h; y++) { A[y * w + x] = s / N; s += t[Math.min(h - 1, y + R + 1) * w + x] - t[Math.max(0, y - R) * w + x]; } } return A; };
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x, a = x ? -1 : 0, b = x < w - 1 ? 1 : 0, c = y ? -w : 0, d = y < h - 1 ? w : 0; B[i] = H[i] * .52 + (H[i + a] + H[i + b] + H[i + c] + H[i + d]) * .12; }
    const A1 = box(B, 2), A2 = box(B, 8), lx = -.56, ly = -.6, lz = .57, hl = Math.hypot(lx, ly, lz + 1);
    for (let y = 0; y < h; y++) { out[y * (w * 3 + 1)] = 0; for (let x = 0; x < w; x++) {
      const i = y * w + x, gx = (B[y * w + Math.min(w - 1, x + 1)] - B[y * w + Math.max(0, x - 1)]) * k, gy = (B[Math.min(h - 1, y + 1) * w + x] - B[Math.max(0, y - 1) * w + x]) * k, l = Math.sqrt(gx * gx + gy * gy + 1), nx = -gx / l, ny = -gy / l, nz = 1 / l;
      let sh = 0; for (let s = 1.5; s <= 12; s += 1.5) { const X = x + Math.round(lx * s * 1.2), Y = y + Math.round(ly * s * 1.2); if (X < 0 || Y < 0) break; const d = B[Y * w + X] - B[i] - s * .5; if (d > sh) sh = d; }
      const nl = Math.max(0, nx * lx + ny * ly + nz * lz) / lz, cav = clamp((B[i] - A1[i]) * .16, -.2, .1) + clamp((B[i] - A2[i]) * .07, -.2, .12), dif = (.5 + .5 * Math.min(nl, 1.75)) * (1 - .36 * clamp(sh * .8)) * (1 + cav), q = Math.max(0, (nx * lx + ny * ly + nz * (lz + 1)) / hl), spec = (Math.pow(q, 70) * ss(.12, .5, l - 1 + Math.hypot(gx, gy) * .35) * .34 + Math.pow(q, 14) * .012) * (o.spec ?? 1) * (1 - clamp(sh));
      const L = .25 * C[i * 3] + .65 * C[i * 3 + 1] + .1 * C[i * 3 + 2], sat = o.sat ?? .95, tone = o.tone || [1.01, 1, .965]; for (let c = 0; c < 3; c++) { let v = (L + (C[i * 3 + c] - L) * sat) * dif * tone[c] * (o.exp ?? 1.02) + spec; if (v > .55) v = .55 + .45 * Math.tanh((v - .55) / .45); out[y * (w * 3 + 1) + 1 + x * 3 + c] = clamp(toS(clamp(v)) * 255 + r() - .5, 0, 255) + .5 | 0; }
    } }
    writePNG(file, w, h, out);
  }
}
const crcT = new Uint32Array(256).map((_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ (n >>> 1) : n >>> 1; return n; });
function writePNG(file, w, h, raw) {
  const chunk = (t, d) => { const b = Buffer.concat([Buffer.from(t), d]); let c = ~0; for (const v of b) c = crcT[(c ^ v) & 255] ^ (c >>> 8); const l = Buffer.alloc(4), e = Buffer.alloc(4); l.writeUInt32BE(d.length); e.writeUInt32BE(~c >>> 0); return Buffer.concat([l, b, e]); };
  const I = Buffer.alloc(13); I.writeUInt32BE(w, 0); I.writeUInt32BE(h, 4); I[8] = 8; I[9] = 2; writeFileSync(file, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', I), chunk('IDAT', deflateSync(raw, { level: 4 })), chunk('IEND', Buffer.alloc(0))]));
}

// The painter: a scene gives for every point its region, colour and direction; passes go from a wide brush to a fine one.
export class Painter {
  constructor(sc, scale, seed) {
    this.sc = sc; this.k = scale; this.r = rng(seed); const W = this.W = sc.W, H = this.H = sc.H; this.oil = new Oil(Math.round(W * scale), Math.round(H * scale), hex(sc.ground), seed + 1);
    this.id = new Uint8Array(W * H); this.col = new Float32Array(W * H * 3); this.ang = new Float32Array(W * H);
    for (let y = 0, i = 0; y < H; y++) for (let x = 0; x < W; x++, i++) { const s = sc.at(x + .5, y + .5); this.id[i] = s.id; this.col.set(s.c, i * 3); this.ang[i] = s.a; }
  }
  ix(x, y) { return clamp(y | 0, 0, this.H - 1) * this.W + clamp(x | 0, 0, this.W - 1); }
  colour(x, y, R = 0) { if (!R) { const i = this.ix(x, y) * 3; return [this.col[i], this.col[i + 1], this.col[i + 2]]; } const s = [0, 0, 0], id = this.id[this.ix(x, y)]; let n = 0; for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) { const q = this.ix(x + i * R / 2, y + j * R / 2); if (this.id[q] !== id) continue; n++; for (let c = 0; c < 3; c++) s[c] += this.col[q * 3 + c]; } return s.map(v => v / Math.max(1, n)); }
  path(x, y, len, o) {
    const id = this.id[this.ix(x, y)], st = 5, go = d => { const P = []; let px = x, py = y, pa = this.ang[this.ix(x, y)] + (d < 0 ? Math.PI : 0) + (o.off || 0), over = 0; for (let l = 0; l < len / 2; l += st) { let a = this.ang[this.ix(px, py)] + (o.off || 0); while (a - pa > Math.PI / 2) a -= Math.PI; while (a - pa < -Math.PI / 2) a += Math.PI; pa += clamp(a - pa, -.34, .34); px += Math.cos(pa) * st; py += Math.sin(pa) * st; if (px < -30 || py < -30 || px > this.W + 30 || py > this.H + 30) break; if (px > 0 && py > 0 && px < this.W && py < this.H && this.id[this.ix(px, py)] !== id && !(o.into && o.into.includes(this.id[this.ix(px, py)])) && ++over > (o.over ?? 1)) break; P.push([px, py]); } return P; };
    return [...go(-1).reverse(), [x, y], ...go(1)];
  }
  // one pass over some regions
  pass(ids, o) {
    const { W, H, k } = this, r = this.r, sx = o.w * (o.gap ?? .8), sy = o.len * .34, S = [], cell = Math.sqrt(sx * sy), B = o.box || [0, 0, W, H];
    for (let y = B[1] - cell; y < B[3] + cell; y += cell) for (let x = B[0] - cell; x < B[2] + cell; x += cell) S.push([x + r() * cell, y + r() * cell]);
    for (let i = S.length - 1; i > 0; i--) { const j = r() * (i + 1) | 0; [S[i], S[j]] = [S[j], S[i]]; } if (o.sort) S.sort(o.sort);
    for (const [x, y] of S) {
      if (x < 1 || y < 1 || x >= W - 1 || y >= H - 1) { if (!o.bleed) continue; } const q = this.ix(x, y); if (!ids.includes(this.id[q])) continue; const p = o.prob ? o.prob(x, y) : 1; if (r() > p) continue;
      const z = o.scale ? o.scale(x, y) : 1, pts = this.path(x, y, o.len * z * (.65 + .7 * r()), { off: (r() - .5) * (o.wob ?? .12), over: o.over, into: o.into }); if (pts.length * 5 < o.w * z * .9) continue;
      const c0 = this.colour(x, y, o.avg ?? 0), J = o.jit ?? 1, hue = (r() + r() - 1) * (o.hue ?? .28) * J, c = shift(c0, (r() + r() - 1) * (o.dL ?? .06) * J, hue, .92 + .3 * r()), c2 = shift(c0, (r() + r() - 1) * (o.dL ?? .06) * 1.5 * J, hue + (r() - .5) * .5 * J, 1);
      this.oil.stroke(pts.map(p => [p[0] * k, p[1] * k]), { w: o.w * z * k * (.72 + .56 * r()), c: o.tint ? o.tint(c, x, y, r) : c, c2, load: (o.load ?? 1) * (.75 + .45 * r()), thick: (o.thick ?? 3) * k * .165 * Math.exp((r() + r() - 1) * .8) * (o.body ? o.body(toLab(c0)[0], x, y) : 1), pick: (o.pick ?? .25) * 2, rag: o.rag, fall: o.fall, taper: o.taper, lip: o.lip, scrape: o.scrape, crest: o.crest, hide: o.hide });
    }
  }
  dab(x, y, a, len, w, c, o = {}) { const k = this.k, b = o.bend ?? 0, P = []; const m = Math.max(6, Math.ceil(len / 5)); let X = 0, Y = 0, cx = 0, cy = 0; for (let i = 0; i <= m; i++) { const q = a + b * (i / m - .5); if (i) { X += Math.cos(q) * len / m; Y += Math.sin(q) * len / m; } P.push([X, Y]); if (i === m >> 1) { cx = X; cy = Y; } } for (const p of P) { p[0] = (x + p[0] - cx) * k; p[1] = (y + p[1] - cy) * k; } this.oil.stroke(P, { w: w * k, c, c2: o.c2 || shift(c, (this.r() - .5) * .12, (this.r() - .5) * .3), load: o.load ?? 1.1, thick: (o.thick ?? 5) * k * .165, pick: (o.pick ?? .12) * 2, rag: o.rag ?? .5, fall: o.fall ?? .5, taper: o.taper ?? 1, lip: o.lip, crest: o.crest }); }
}
