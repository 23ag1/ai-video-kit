// Painterly relief: a height field seen from the front. Washes are laid from its shading,
// then thousands of brush marks run down the real slopes, and crests get a broken contour.
import { rng, clamp, ss, lerp, mix, css, noise, fbm, mark } from './core.js';
export function relief(g, o) {
  const { W, H, hf, x0, x1, yF, yB, X, Y, P, u, sun, pal, fade, snow, seed = 1, density = 1, ink = 1, res = 2, gain = 1.25, shadow = 0, line = false } = o;
  const nx = Math.ceil((x1 - x0) * Math.abs(X(1) - X(0)) / res) + 1, ny = o.ny || 420, dx = (x1 - x0) / (nx - 1), dy = (yB - yF) / (ny - 1);
  const Z = new Float32Array(nx * ny), at = (i, j) => Z[j * nx + i];
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) Z[j * nx + i] = hf(x0 + i * dx, yF + j * dy);
  // broad form (blurred) tells gully from rib
  const B = Z.slice(), tmp = new Float32Array(nx * ny), rx = Math.round(.06 / dx), ry = Math.round(.06 / dy);
  for (let j = 0; j < ny; j++) { let s = 0, c = 0; for (let i = -rx; i < nx; i++) { if (i + rx < nx) { s += B[j * nx + i + rx]; c++; } if (i - rx - 1 >= 0) { s -= B[j * nx + i - rx - 1]; c--; } if (i >= 0) tmp[j * nx + i] = s / c; } }
  for (let i = 0; i < nx; i++) { let s = 0, c = 0; for (let j = -ry; j < ny; j++) { if (j + ry < ny) { s += tmp[(j + ry) * nx + i]; c++; } if (j - ry - 1 >= 0) { s -= tmp[(j - ry - 1) * nx + i]; c--; } if (j >= 0) B[j * nx + i] = s / c; } }
  const grad = (i, j) => [(at(Math.min(i + 1, nx - 1), j) - at(Math.max(i - 1, 0), j)) / (2 * dx), (at(i, Math.min(j + 1, ny - 1)) - at(i, Math.max(j - 1, 0))) / (2 * dy)];
  // cast shadow: how far the ground towards the sun rises above the low light ray
  const cast = (i, j, lx, ly) => { const z = at(i, j) * gain, l = Math.hypot(lx, ly); let m = 0; for (let t = 1; t <= 14; t++) { const q = .02 * t, a = Math.round(i + lx / l * q / dx), b = Math.round(j + ly / l * q / dy); if (a < 0 || b < 0 || a >= nx || b >= ny) break; m = Math.max(m, at(a, b) * gain - z - q * .62); } return ss(.0, .05, m); };
  const info = (i, j) => {
    const z = at(i, j), [gx, gy] = grad(i, j), x = x0 + i * dx, y = yF + j * dy, cv = (z - B[j * nx + i]) / .03;
    let lx = clamp((sun - x) / .5, -1, 1) * .85, ly = -.5, lz = .55; const l = Math.hypot(lx, ly, lz), n = Math.hypot(gx * gain, gy * gain, 1);
    const sh = clamp((-gx * gain * lx - gy * gain * ly + lz) / (l * n) - (shadow ? shadow * cast(i, j, lx, ly) : 0), -1, 1);
    const sn = snow ? snow(x, y, z, cv, Math.hypot(gx, gy)) : -1;
    return { z, gx, gy, x, y, cv, sh, sn };
  };
  // visibility from the front
  const sy = new Float32Array(nx * ny), vis = new Uint8Array(nx * ny), crest = [];
  const cw = Math.ceil((X(x1) - X(x0)) / res) + 1, buf = document.createElement('canvas'); buf.width = cw; buf.height = Math.ceil(H / res);
  const bg = buf.getContext('2d'), im = bg.createImageData(cw, buf.height), D = im.data;
  for (let i = 0; i < nx; i++) {
    let top = 1e9, prev = false, last = null;
    for (let j = 0; j < ny; j++) {
      const q = j * nx + i, s = Y(Z[q]) - (yF + j * dy) * P; sy[q] = s;
      if (s < top - .01) {
        vis[q] = 1; const k = info(i, j), f = fade(k.z, k.x, k.y), c = o.wash(k, f), a = clamp(c[3]) * 255, r0 = Math.max(0, Math.floor(s / res)), r1 = Math.min(buf.height - 1, Math.ceil((top > 1e8 ? s + res : top) / res));
        for (let r = r0; r <= r1; r++) { const t = (r * cw + i) * 4; if (r === r1 && D[t + 3]) continue; D[t] = c[0]; D[t + 1] = c[1]; D[t + 2] = c[2]; D[t + 3] = a; }
        if (!prev && last && j - last[1] > (line ? (last[3].z > .62 ? 7 : 26) : 7)) crest.push(last); // a real overlap, not a ripple
        top = s; prev = true; last = [i, j, s, k];
      } else prev = false;
    }
    if (last) crest.push(last);
  }
  bg.putImageData(im, 0, 0);
  g.save(); g.imageSmoothingQuality = 'high'; g.filter = `blur(${u * .55}px)`; g.drawImage(buf, X(x0), 0, cw * res, buf.height * res); g.restore();
  // brush marks down the slope
  const r = rng(seed), px = i => X(x0 + i * dx), N = Math.round(nx * ny * .06 * density);
  for (let s = 0; s < N; s++) {
    let i = r() * (nx - 1), j = r() * (ny - 1); const q = (j | 0) * nx + (i | 0); if (!vis[q]) continue;
    const k = info(i | 0, j | 0), f = fade(k.z, k.x, k.y); if (f < .04) continue;
    const m = o.stroke(k, f, r); if (!m) continue;
    const pts = [], st = u * 1.6, n = Math.max(3, Math.round(m.len / st)); let lost = 0;
    for (let t = 0; t < n; t++) {
      const a = i | 0, b = j | 0; if (a < 1 || b < 1 || a >= nx - 1 || b >= ny - 1) break; const v = b * nx + a; if (!vis[v] && ++lost > 1) break;
      pts.push([px(i) + (r() - .5) * u * .5, lerp(sy[v], sy[v + 1], i - a) + (r() - .5) * u * .4]);
      const [gx, gy] = grad(a, b);
      const vx = -gx, vy = -gy, step = st / Math.max(1e-6, Math.hypot(vx * (X(1) - X(0)), (vx * gx + vy * gy) * (Y(0) - Y(1)) + vy * P));
      i += vx * Math.min(step, .03) / dx; j += vy * Math.min(step, .03) / dy;
    }
    if (pts.length > 2) mark(g, pts, m.w, m.col, m.a * ink, r, m.dry);
  }
  if (line) { // contour as brush lines: crest points are chained, smoothed and drawn in strokes with gaps
    const done = [], by = new Map(); for (const c of crest) { if (!by.has(c[0])) by.set(c[0], []); by.get(c[0]).push(c); }
    let live = []; for (let i = 0; i < nx; i++) { const now = by.get(i) || [], next = []; for (const c of now) { let b = null; for (const l of live) { const d = Math.abs(l[l.length - 1][2] - c[2]); if (!l.used && d < u * 3 && (!b || d < b[1])) b = [l, d]; } if (b) { b[0].used = i; b[0].push(c); next.push(b[0]); } else next.push([c]); } for (const l of live) if (!next.includes(l)) done.push(l); for (const l of next) l.used = 0; live = next; }
    for (const l of [...done, ...live]) { const n = l.length; if (n < 14) continue; const ys = l.map((_, i) => { let s = 0, c = 0; for (let k = Math.max(0, i - 3); k <= Math.min(n - 1, i + 3); k++) { s += l[k][2]; c++; } return s / c; });
      for (let a = 0; a < n - 8;) { const b = Math.min(n - 1, a + 24 + Math.floor(r() * 110)), k = l[(a + b) >> 1][3], f = fade(k.z, k.x, k.y), pts = []; for (let i = a; i <= b; i += 3) pts.push([px(l[i][0]), ys[i]]); if (f > .05 && pts.length > 3) mark(g, pts, u * (.9 + 1.5 * r()), pal.ink, clamp(f * o.contour * (.45 + .6 * r())), r, 0, .2); a = b - 4 + Math.floor(r() * r() * 26); } }
    return;
  }
  // broken contour on crests
  for (const [i, j, y, k] of crest) {
    const f = fade(k.z, k.x, k.y), n = noise(i * .05, j * .03 + seed); if (f < .05 || n < .3) continue;
    g.fillStyle = css(pal.ink, clamp(f * o.contour * (n - .2) * 1.3)); const w = u * (.5 + 1.1 * n); g.fillRect(px(i) - res * .6, y - w * .5, res * 1.3, w);
  }
}
