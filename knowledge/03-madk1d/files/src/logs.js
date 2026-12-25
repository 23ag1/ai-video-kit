// Fictional redacted "log" panel for the opening ritual: mostly █ bars, generic tokens only.
// Deliberately non-functional — no realistic credentials, cards, emails or addresses. Atmosphere, not data.
import { hash } from './util.js';

const TOKEN = ['run', 'node', '███', 'ok', 'wait', '██', 'retry', '███████', 'done', '░░░', 'queue', '██████'];
const TAG = ['[ok]', '[██]', '[..]', '[░░]', '[ok]'];

// a stable line of fake text for row i
function line(i) {
  const n = 8 + Math.floor(hash(i * 1.7) * 6);
  let s = TAG[Math.floor(hash(i * 3.3) * TAG.length)] + ' ';
  for (let k = 0; k < n; k++) {
    const r = hash(i * 7.1 + k * 2.9);
    s += (r < 0.55 ? '█'.repeat(2 + Math.floor(hash(i + k) * 8)) : TOKEN[Math.floor(r * TOKEN.length)]) + ' ';
  }
  return s;
}

// scrolling terminal (scene layer so it can light a face / be graded). lines fly in on time.
export function drawLogs(ctx, W, H, t, o = {}) {
  const { rate = 11, rows = 30, size = 22, x = 40, color = '#8ef0a0', bg = 0.9 } = o;
  ctx.save();
  ctx.fillStyle = `rgba(2,6,3,${bg})`; ctx.fillRect(0, 0, W, H);
  ctx.font = `400 ${size}px Menlo, monospace`; ctx.textBaseline = 'top';
  const lh = size * 1.5;
  const total = Math.floor(t * rate);              // newest line index
  const yBottom = H - 36;
  for (let r = 0; r < rows; r++) {
    const idx = total - r;
    if (idx < 0) break;
    const y = yBottom - r * lh - lh;
    const fresh = t * rate - idx;                   // 0 = just arrived
    const a = r === 0 ? Math.min(1, fresh * 6) : 1;
    ctx.globalAlpha = a * (0.3 + 0.7 * (1 - r / rows));
    ctx.fillStyle = r === 0 ? '#d8ffe0' : color;
    ctx.fillText(line(idx), x, y);
  }
  // blinking cursor
  const cy = yBottom - lh;
  if (Math.floor(t * 2) % 2 === 0) { ctx.globalAlpha = 1; ctx.fillStyle = '#d8ffe0'; ctx.fillRect(x, cy + 2, size * 0.6, size); }
  ctx.restore();
}

// the "list" artefact: a full-width text file, blurred + redacted — readable only as "a list", carries no data
export function drawBlurList(ctx, W, H, t, o = {}) {
  const { size = 44 } = o;
  const off = document.createElement('canvas'); off.width = W; off.height = H;
  const c = off.getContext('2d');
  c.fillStyle = '#0b0f0c'; c.fillRect(0, 0, W, H);
  // editor chrome: title bar + line-number gutter
  c.fillStyle = '#18201a'; c.fillRect(0, 0, W, 64);
  c.fillStyle = '#6f8a74'; c.font = '400 26px Menlo, monospace'; c.textBaseline = 'middle';
  c.fillText('list_██.txt', 40, 32);
  c.fillStyle = '#121813'; c.fillRect(0, 64, 110, H);
  c.font = `400 ${size}px Menlo, monospace`; c.textBaseline = 'top';
  const lh = size * 1.45, scroll = (t * 140) % lh, base = Math.floor(t * 140 / lh);
  for (let i = 0; i < Math.ceil((H - 64) / lh) + 1; i++) {
    const idx = i + base, y = 80 + i * lh - scroll;
    c.fillStyle = '#3d5242'; c.fillText(String(idx + 1).padStart(3, ' '), 14, y);
    const r = (k, lo, n) => lo + Math.floor(hash(idx * k) * n);
    c.fillStyle = '#7bdc8f';
    c.fillText('█'.repeat(r(1.3, 9, 8)) + ' : ' + '█'.repeat(r(2.7, 6, 7)) + '   ' + '█'.repeat(r(4.1, 8, 9)) + ' : ' + '░'.repeat(r(5.3, 5, 9)), 140, y);
  }
  ctx.save(); ctx.filter = 'blur(6px) brightness(0.85)'; ctx.drawImage(off, 0, 0); ctx.restore();
}
