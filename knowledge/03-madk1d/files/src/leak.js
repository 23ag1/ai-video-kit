// leaked / forwarded footage: low-res codec frames shown nearest-neighbour, in the format they "arrived" in
import { IMG, drawCover, wobble } from './util.js';

export function leakFrame(sh, t) {
  const fps = sh.fps || 12;
  const i = Math.min(sh.n - 1, Math.max(0, Math.floor((t - sh.t0) * fps)));
  return IMG.get(`assets/leak2/${sh.id}/${String(i + 1).padStart(3, '0')}.jpg`);
}

// scene layer (gets graded): the picture itself
export function drawLeak(ctx, W, H, sh, t) {
  const im = leakFrame(sh, t);
  if (!im) return;
  const lt = t - sh.t0;
  if (sh.fmt === 'story') {
    // blurred, darkened fill of the same frame behind the vertical video
    ctx.save();
    ctx.filter = 'blur(38px) brightness(0.45)';
    drawCover(ctx, im, W, H, { k: 1.15 });
    ctx.restore();
    const h = H, w = Math.round(h * 9 / 16);
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(im, Math.round((W - w) / 2), 0, w, h);
    ctx.imageSmoothingEnabled = true;
  } else {
    // phone-held re-recording drifts a little; CCTV is locked off
    const amp = sh.fmt === 'cctv' ? 0 : 7;
    drawCover(ctx, im, W, H, { k: sh.fmt === 'cctv' ? 1.0 : 1.04, dx: wobble(lt, sh.seed || 1, amp), dy: wobble(lt, (sh.seed || 1) + 5, amp * 0.6), smooth: false });
  }
}

const pill = (ctx, x, y, w, h, r) => { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fill(); };

// UI layer (never shakes, not graded): format tags
export function drawLeakUI(ctx, W, H, sh, t) {
  ctx.save();
  ctx.textBaseline = 'middle';
  if (sh.fmt === 'fwd') {
    ctx.font = '500 26px "Helvetica Neue", Helvetica, sans-serif';
    ctx.fillStyle = 'rgba(10,12,10,0.55)'; pill(ctx, 40, 40, 214, 50, 25);
    ctx.fillStyle = 'rgba(255,255,255,0.86)'; ctx.fillText('↪  Переслано', 62, 66);
    ctx.font = '500 22px "Helvetica Neue", Helvetica, sans-serif';
    const lab = sh.label || 'видео сжато · 360p';
    const w = ctx.measureText(lab).width + 36;
    ctx.fillStyle = 'rgba(10,12,10,0.55)'; pill(ctx, W - 40 - w, H - 84, w, 44, 22);
    ctx.fillStyle = 'rgba(255,255,255,0.8)'; ctx.fillText(lab, W - 40 - w + 18, H - 61);
  } else if (sh.fmt === 'story') {
    const w = Math.round(H * 9 / 16), x0 = Math.round((W - w) / 2);
    const segs = sh.segs || 5, cur = sh.cur ?? 2, k = Math.min(1, (t - sh.t0) / (sh.t1 - sh.t0));
    const gw = (w - 40 - (segs - 1) * 6) / segs;
    for (let i = 0; i < segs; i++) {
      ctx.fillStyle = 'rgba(255,255,255,0.35)'; pill(ctx, x0 + 20 + i * (gw + 6), 22, gw, 5, 2.5);
      const f = i < cur ? 1 : i === cur ? k : 0;
      if (f > 0) { ctx.fillStyle = 'rgba(255,255,255,0.92)'; pill(ctx, x0 + 20 + i * (gw + 6), 22, gw * f, 5, 2.5); }
    }
    ctx.fillStyle = 'rgba(255,255,255,0.35)'; ctx.beginPath(); ctx.arc(x0 + 46, 70, 20, 0, 7); ctx.fill();
    ctx.font = '600 24px "Helvetica Neue", Helvetica, sans-serif'; ctx.fillStyle = 'rgba(255,255,255,0.9)';
    ctx.fillText(sh.user || '█████', x0 + 78, 70);
    ctx.font = '400 22px "Helvetica Neue", Helvetica, sans-serif'; ctx.fillStyle = 'rgba(255,255,255,0.6)';
    ctx.fillText(sh.ago || '3 ч', x0 + 78 + ctx.measureText(sh.user || '█████').width + 30, 70);
    // screen-recording dot
    ctx.fillStyle = '#e0242c'; ctx.beginPath(); ctx.arc(x0 + w - 36, 70, 9, 0, 7); ctx.fill();
  } else if (sh.fmt === 'cctv') {
    const sec = Math.floor(sh.clock0 + (t - sh.t0));
    const hh = String(Math.floor(sec / 3600) % 24).padStart(2, '0'), mm = String(Math.floor(sec / 60) % 60).padStart(2, '0'), ss = String(sec % 60).padStart(2, '0');
    ctx.font = '700 34px Menlo, monospace';
    const txt = [`${sh.date || '14-10-2026'}  ${hh}:${mm}:${ss}`, sh.label || 'CAM 03'];
    ctx.lineWidth = 6; ctx.strokeStyle = 'rgba(0,0,0,0.85)'; ctx.fillStyle = 'rgba(240,240,232,0.92)';
    ctx.strokeText(txt[0], 52, 62); ctx.fillText(txt[0], 52, 62);
    ctx.strokeText(txt[1], 52, H - 60); ctx.fillText(txt[1], 52, H - 60);
    if (Math.floor((t - sh.t0) * 2) % 2 === 0) {
      ctx.fillStyle = '#e0242c'; ctx.beginPath(); ctx.arc(W - 150, 62, 12, 0, 7); ctx.fill();
      ctx.fillStyle = 'rgba(240,240,232,0.92)'; ctx.strokeText('REC', W - 126, 62); ctx.fillText('REC', W - 126, 62);
    }
  }
  ctx.restore();
}
