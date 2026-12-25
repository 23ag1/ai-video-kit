// Real relief of Ararat seen from the Ararat plain (39.856 N, 44.532 E), from open elevation tiles (Terrarium, zoom 12).
// node bake.mjs <tiles dir> -> ../ararat.js : heights above the plain in view pixels (1800 px wide frame, focal 1686 px), x across, y away from the viewer
import fs from 'fs'; import { elev } from './dem.mjs';
const src = fs.readFileSync(new URL('../core.js', import.meta.url), 'utf8'); const { gullies, ss, fbm } = await import('data:text/javascript;base64,' + Buffer.from(src).toString('base64'));
const la = 39.856, lo = 44.532, f = 1686.15, bc = 3.7951, R = 6371000, rad = Math.PI / 180, c = Math.cos(la * rad), e0 = elev(la, lo) + 3;
const x0 = -40, dx = 2, nx = 981, d0 = 3000, dd = 50, ny = 770, yu = f / 25000 / 200; let Z = new Float32Array(nx * ny);
for (let i = 0; i < nx; i++) { const t = (x0 + i * dx - 900) / f, b = bc + Math.atan(t), k = Math.hypot(1, t), kx = Math.sin(b) / R / rad / c, ky = Math.cos(b) / R / rad;
  for (let j = 0; j < ny; j++) { const d = (d0 + j * dd) * k; Z[j * nx + i] = ((elev(la + ky * d, lo + kx * d) - e0) / d - d / 2 / R * .87) * f * k / 200; } }
const smooth = A => { const B = A.slice(); for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const q = j * nx + i; B[q] = (A[q] * 4 + (A[q - 1] + A[q + 1] + A[q - nx] + A[q + nx]) * 2 + A[q - 1 - nx] + A[q + 1 - nx] + A[q - 1 + nx] + A[q + 1 + nx]) / 16; } return B; };
let S = Z; for (let i = 0; i < 14; i++) S = smooth(S); Z = smooth(smooth(Z));
// the survey is coarser than the brush: ribs and runnels are added along the real slopes
const A = new Int16Array(nx * ny); let m = -1, at = 0;
for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const q = j * nx + i, x = (x0 + i * dx) / 200, y = (d0 + j * dd) * yu, gx = (S[q + 1] - S[q - 1]) / (2 * dx / 200), gy = (S[q + nx] - S[q - nx]) / (2 * dd * yu), sl = Math.hypot(gx, gy);
  const a = .027 * ss(.12, .45, sl) * ss(.25, .8, Z[q]) * (.45 + 1.1 * ss(.35, .65, fbm(x * 3, y * 3, 2))); const v = Z[q] + (a ? (gullies(x, y, gx, gy, 5, 3) - .1) * a : 0); A[q] = Math.round(v * 12800); if (v > m) { m = v; at = q; } }
for (let i = 0; i < nx; i++) { A[i] = A[nx + i]; A[(ny - 1) * nx + i] = A[(ny - 2) * nx + i]; } for (let j = 0; j < ny; j++) { A[j * nx] = A[j * nx + 1]; A[j * nx + nx - 1] = A[j * nx + nx - 2]; }
fs.writeFileSync(new URL('../ararat.js', import.meta.url), `// baked by dem/bake.mjs\nexport const meta = ${JSON.stringify({ x0, dx, nx, d0, dd, ny, f, scale: 64 })};\nexport const data = "${Buffer.from(A.buffer).toString('base64')}";\n`);
console.log('summit', m * 200, 'at x', x0 + at % nx * dx);
