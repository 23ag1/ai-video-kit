// Chunk 3 glitch kit — the chunk-1 v2 language (strip tear, RGB split, inversion frames, long-exposure smear) + a block datamosh for «разлагаюсь».
// Used ONLY on real hits (slams, kicks, vocal attacks) by timeline_c3.js / scene modules. Every function is a pure function of its arguments.
import { mkc, rng, MAG, CYAN } from './u4.js';
// cubic-bezier easing (Android fast_out_slow_in = .4,0,.2,1)
export function bezier(x1, y1, x2, y2) {
  const cx = 3 * x1, bx = 3 * (x2 - x1) - cx, ax = 1 - cx - bx, cy = 3 * y1, by = 3 * (y2 - y1) - cy, ay = 1 - cy - by;
  const sx = (t) => ((ax * t + bx) * t + cx) * t, sy = (t) => ((ay * t + by) * t + cy) * t, dx = (t) => (3 * ax * t + 2 * bx) * t + cx;
  return (x) => { if (x <= 0) return 0; if (x >= 1) return 1; let t = x; for (let i = 0; i < 6; i++) { const e = sx(t) - x, d = dx(t); if (Math.abs(e) < 1e-5 || Math.abs(d) < 1e-6) break; t -= e / d; } return sy(Math.min(1, Math.max(0, t))); };
}
export const FOSI = bezier(.4, 0, .2, 1);
export function mkFx(W, H) {
  const k = W / 1920; const A = mkc(W, H), B = mkc(W, H), C = mkc(W, H);
  const snap = (ctx) => { const a = A.getContext('2d'); a.globalCompositeOperation = 'copy'; a.drawImage(ctx.canvas, 0, 0); a.globalCompositeOperation = 'source-over'; return A; };
  const A0 = () => A;
  return {
    // magenta / cyan misregistration (amt = px at 1920)
    rgb(ctx, amt, alpha = .55) { if (amt < .3) return; snap(ctx); const d = amt * k;
      for (const [col, dx, cv] of [[MAG, -d, B], [CYAN, d, C]]) { const x = cv.getContext('2d'); x.globalCompositeOperation = 'copy'; x.drawImage(A, 0, 0); x.globalCompositeOperation = 'multiply'; x.fillStyle = col; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'source-over';
        ctx.save(); ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = alpha; ctx.drawImage(cv, dx, 0); ctx.restore(); } },
    invert(ctx) { ctx.save(); ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); ctx.restore(); },
    // horizontal strip tear: bands displaced sideways, some inverted (chunk-1 opener language)
    tear(ctx, seed, amt = 1, o = {}) { snap(ctx); const r = rng(seed * 7919 + 13); const n = 3 + (r() * 7 | 0);   // o.right: bands only move right (portrait text keeps its left margin)
     
      for (let i = 0; i < n; i++) { const y0 = r() * H, hh = (10 + r() * H * .1) * (r() < .3 ? 2 : 1), dx0 = (r() - .5) * W * .28 * amt, dx = o.right ? Math.abs(dx0) : dx0; ctx.drawImage(A, 0, y0, W, hh, dx, y0, W, hh); if (r() < .3) { ctx.save(); ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff'; ctx.fillRect(0, y0, W, hh); ctx.restore(); } } },
    // long-exposure smear on cuts (horizontal multi-copy, decays in ~8 frames)
    smear(ctx, amt) { if (amt < .02) return; snap(ctx); ctx.save(); ctx.globalAlpha = .2; for (let i = -5; i <= 5; i++) if (i) ctx.drawImage(A, i * amt * 14 * k, 0); ctx.restore(); },
    // block datamosh: macroblocks keep stale content pulled from above (the picture «drips» / rots); px = block size at 1920
    mosh(ctx, seed, age, amt, px = 24) { if (amt <= 0) return; snap(ctx); const bs = Math.max(8, Math.round(px * k)); const cols = Math.ceil(W / bs), rows = Math.ceil(H / bs);
      for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) { const h1 = hs(i, j, seed), h2 = hs(i + 31, j * 7, seed + 3); if (h1 > amt) continue;
        const run = 1 + (h2 * 4 | 0); const dy = -Math.round((8 + h2 * 90) * age * k * (1 + amt)), dx = Math.round((hs(i, j * 3, seed + 9) - .5) * 10 * k);
        ctx.drawImage(A, i * bs + dx, j * bs + dy, bs * run, bs, i * bs, j * bs, bs * run, bs); } },
    // slow liquid drip: per-column downward displacement (smooth base flow + drip tongues with rounded heads, each with its own start/speed),
    // the vacated top of every column is filled by its own top row stretched down (the run), plus a faint downward echo trail. amp = px at 1920.
    drip(ctx, amp, seed = 1) { if (amp < .3) return; snap(ctx); const cw = Math.max(2, Math.round(3 * k)), n = Math.ceil(W / cw); const A = amp * k;
      const tongues = []; for (let i = 0; i < 26; i++) { const r1 = hs(i, 3, seed), r2 = hs(i, 9, seed), r3 = hs(i, 17, seed); tongues.push({ x: r1 * W, w: (14 + r2 * 46) * k, a: .6 + r3 * 1.6 }); }
      const dy = new Float32Array(n); for (let c = 0; c < n; c++) { const x = c * cw; const u = x / W * 6 + seed; const base = .35 + .45 * (.5 + .5 * Math.sin(u * 1.7 + Math.sin(u * .6) * 2)) + .2 * hs(Math.floor(x / (40 * k)), 1, seed);
        let tg = 0; for (const t of tongues) { const d = Math.abs(x - t.x) / t.w; if (d < 1) tg = Math.max(tg, t.a * Math.sqrt(1 - d * d)); } dy[c] = A * (base + tg); }
      for (const [f, al] of [[.45, .16], [.75, .22]]) { ctx.save(); ctx.globalAlpha = al; for (let c = 0; c < n; c++) ctx.drawImage(A0(), c * cw, 0, cw, H, c * cw, dy[c] * f, cw, H); ctx.restore(); }   // echo trail
      for (let c = 0; c < n; c++) { const x = c * cw, d = dy[c]; ctx.drawImage(A0(), x, 0, cw, H, x, d, cw, H); if (d > 1) ctx.drawImage(A0(), x, 0, cw, 2, x, 0, cw, d); } },
    // pixel decay: the whole frame collapses into coarse cells (nearest neighbour)
    pixelate(ctx, cell) { if (cell < 2) return; snap(ctx); const w = Math.max(1, Math.round(W / cell)), h = Math.max(1, Math.round(H / cell)); const b = B.getContext('2d'); b.imageSmoothingEnabled = true; b.clearRect(0, 0, W, H); b.drawImage(A, 0, 0, w, h); ctx.save(); ctx.imageSmoothingEnabled = false; ctx.drawImage(B, 0, 0, w, h, 0, 0, W, H); ctx.restore(); },
  };
}
const hs = (a, b, s) => { const x = Math.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453; return x - Math.floor(x); };
