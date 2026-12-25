// code-made layers: monitor-light bands (abstract, no text), generic notification stream, yellow subtitles.
import { hash, BEAT, PH } from './util.js';

// abstract screen light falling on a subject: soft horizontal bands drifting up (scene layer, graded)
export function screenLight(ctx, W, H, t, o = {}) {
  const { alpha = 0.22, speed = 140, gap = 34 } = o;
  ctx.save();
  ctx.globalCompositeOperation = 'screen';
  const off = (t * speed) % gap;
  for (let y = -gap; y < H + gap; y += gap) {
    const k = Math.floor((y - off + 10000) / gap);
    const w = W * (0.25 + 0.6 * hash(k * 1.7));
    const x = W * 0.08 + hash(k * 2.3) * W * 0.3;
    ctx.globalAlpha = alpha * (0.4 + 0.6 * hash(k * 3.1));
    ctx.fillStyle = '#cfe8ff';
    ctx.fillRect(x, y - off, w, 3 + 3 * hash(k * 5.9));
  }
  ctx.restore();
}

const MSG = ['новое сообщение', 'ты где', 'го', 'ответь', 'набери', 'ок', '+3 сообщения', 'голосовое 0:07', 'фото', 'видео'];
const rr = (ctx, x, y, w, h, r) => { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fill(); };

// notification bubbles stacking on the beat grid (UI layer, never shakes)
export function notifStream(ctx, W, H, t, t0, o = {}) {
  const { step = BEAT / 2, x = W / 2 - 330, w = 660, max = 7 } = o;
  const n = Math.max(0, Math.floor((t - t0) / step) + 1);
  const shown = Math.min(n, max);
  ctx.save();
  for (let j = 0; j < shown; j++) {
    const i = n - 1 - j;
    const y = 60 + j * 118;
    const age = (t - t0) - i * step;
    const a = Math.min(1, age / 0.05) * (1 - j / (max + 2));
    ctx.globalAlpha = a;
    ctx.fillStyle = 'rgba(28,30,28,0.86)'; rr(ctx, x, y, w, 100, 22);
    ctx.fillStyle = `hsl(${Math.floor(hash(i * 4.1) * 360)},18%,46%)`;
    ctx.beginPath(); ctx.arc(x + 52, y + 50, 26, 0, 7); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,0.92)'; ctx.font = '600 25px "Helvetica Neue", Helvetica, sans-serif';
    ctx.textBaseline = 'middle';
    ctx.fillText('█'.repeat(4 + Math.floor(hash(i * 9.3) * 5)), x + 96, y + 34);
    ctx.fillStyle = 'rgba(255,255,255,0.7)'; ctx.font = '400 24px "Helvetica Neue", Helvetica, sans-serif';
    ctx.fillText(MSG[Math.floor(hash(i * 2.9) * MSG.length)], x + 96, y + 68);
    ctx.fillStyle = 'rgba(255,255,255,0.45)'; ctx.font = '400 20px "Helvetica Neue", Helvetica, sans-serif';
    ctx.fillText('сейчас', x + w - 96, y + 34);
  }
  ctx.restore();
}

// in-world yellow subtitle (UI layer)
export function subtitle(ctx, W, H, text) {
  ctx.save();
  ctx.font = '700 46px "Helvetica Neue", Helvetica, sans-serif';
  ctx.textAlign = 'center'; ctx.textBaseline = 'alphabetic';
  ctx.lineJoin = 'round'; ctx.lineWidth = 7; ctx.strokeStyle = 'rgba(0,0,0,0.9)';
  ctx.strokeText(text, W / 2, H - 96);
  ctx.fillStyle = '#f0d01e'; ctx.fillText(text, W / 2, H - 96);
  ctx.restore();
}
