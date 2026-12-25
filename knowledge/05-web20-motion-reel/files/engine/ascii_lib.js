// Reusable ASCII / text-art library for the whole video (all chunks). Pure canvas, every call is a pure function of its arguments.
//   ART[key]                   hand-made text pictures (arrays of strings, monospace)
//   drawArt(ctx, key|lines, cx, cy, boxW, boxH, color, o)   fit + draw one picture
//   flash(ctx, W, H, key, color)                           full-frame 1–4 frame flash: black + huge art
//   asciiFromCanvas(ctx, src, W, H, cols, o)               live ASCII render of any canvas/image (luminance ramp, tinted, dissolve alpha)
//   asciiImage(img, key, w, h, cols, o)                    cached ASCII render of a picture as a canvas (thread attachments, covers)
// No pedobear, no real people: skulls, eyes, crosses, pills, crown, heart, padlock, coins, siren, modem, briefcase, kaomoji, banners.
import { mkc } from './u4.js';
export const MONO = '"Courier New", Menlo, monospace';
export const ART = {
  skull: ['    .-""""""-.    ', '  .\'          \'.  ', ' /   O      O   \\ ', ':           `    : ', '|                | ', ':    .------.    : ', ' \\  \'        \'  /  ', '  \'.  \\_||_/  .\'   ', '    `-.____.-\'     ', '     |_|_|_|_|      '],
  eye: ['       .-""""""""-.       ', '    .-\'   .-""-.   \'-.    ', '  .\'    .\'  ()  \'.    \'.  ', ' /      :    ##    :      \\ ', '(        \'.  ()  .\'        )', ' \\        \'-....-\'        / ', '  \'.                    .\'  ', '    \'-.______________.-\'    '],
  cross: ['      ||      ', '      ||      ', '      ||      ', '======||======', '======||======', '      ||      ', '      ||      ', '      ||      ', '      ||      ', '      ||      '],
  pill: ['   .-----------.   ', ' .\'  ####|       \'. ', '/   #####|        \\ ', '\\   #####|        / ', ' \'.  ####|       .\' ', '   \'-----------\'   '],
  crown: ['  _     _     _     _  ', ' | \\   / \\   / \\   / | ', ' |  \\ /   \\ /   \\ /  | ', ' |   V     V     V   | ', ' |___________________| ', ' |_O_|_O_|_O_|_O_|_O_| '],
  heart: ['  .--.     .--.  ', ' /    \\   /    \\ ', '|      \\ /      |', ' \\      X      / ', '  \\    / \\    /  ', '   \\  /   \\  /   ', '    \\/     \\/    ', '     \\     /     ', '      \\   /      ', '       \\ /       ', '        V        '],
  padlock: ['      .-""""-.      ', '     /  .--.  \\     ', '     | /    \\ |     ', '     | |    | |     ', '  .--|-|----|-|--.  ', '  |               |  ', '  |      .-.      |  ', '  |     ( O )     |  ', '  |      |_|      |  ', '  |               |  ', '  \'---------------\'  '],
  coins: ['  .---.      .---.      .---.  ', ' / $$$ \\    / $$$ \\    / $$$ \\ ', '| $ 1 $ |  | $ 1 $ |  | $ 1 $ |', ' \\ $$$ /    \\ $$$ /    \\ $$$ / ', "  '---'      '---'      '---'  "],
  siren: ['      ,-"""-.      ', '     / RRRR  \\     ', '    | RRRR BBBB|    ', '    |  RRRR BBBB|   ', '     \\  BBBB  /     ', '   ___`-.___.-\'___   ', '  |_________________|'],
  modem: ['.-----------------------------.', '| [=] [=] [=] [=] [=] [=] [=] |', '|  o   o   o   o   o   o   o  |', '\'-----------------------------\'', '   ~~~~~~~    ~~~~~~~    ~~~~   '],
  briefcase: ['      _________      ', '     |  _____  |     ', '   __|_|_____|_|__   ', '  |  ___________  |  ', '  | |           | |  ', '  |_|____ O ____|_|  ', '  |_______________|  '],
  shrug: ['¯\\_(ツ)_/¯'], cry: ['(ಥ﹏ಥ)'], flip: ['(╯°□°)╯︵ ┻━┻'], sunglass: ['(•_•)  ( •_•)>⌐■-■  (⌐■_■)'], bear: ['ʕ ·ᴥ· ʔ'],
  web20: ['__        _______ ____     ____    ___  ', '\\ \\      / / ____| __ )   |___ \\  / _ \\ ', ' \\ \\ /\\ / /|  _| |  _ \\     __) || | | |', '  \\ V  V / | |___| |_) |   / __/ | |_| |', '   \\_/\\_/  |_____|____/   |_____(_)\\___/ '],
};
export const flatArt = (k) => (Array.isArray(k) ? k : ART[k]);
// fit a picture into a box and draw it centred. o.colors(row,col,ch) -> colour overrides (siren). o.glow = shadow colour.
export function drawArt(ctx, key, cx, cy, bw, bh, color = '#e8e8e8', o = {}) {
  const lines = flatArt(key); const L = Math.max(...lines.map((s) => [...s].length)), N = lines.length;
  const cw = .6, lh = 1.12; const size = Math.min(bw / (L * cw), bh / (N * lh)); ctx.save(); ctx.font = `bold ${size}px ${MONO}`; ctx.textBaseline = 'top'; ctx.textAlign = 'left'; if (o.glow) { ctx.shadowColor = o.glow; ctx.shadowBlur = size * .6; }
  const x0 = cx - L * cw * size / 2, y0 = cy - N * lh * size / 2;
  lines.forEach((s, j) => { [...s].forEach((ch, i) => { if (ch === ' ') return; ctx.fillStyle = o.colors ? o.colors(j, i, ch) : color; ctx.fillText(ch, x0 + i * cw * size, y0 + j * lh * size); }); });
  ctx.restore(); return { size, x0, y0, w: L * cw * size, h: N * lh * size };
}
const sirenColors = (j, i, ch) => (ch === 'R' ? '#ff2a2a' : ch === 'B' ? '#2a6bff' : '#cfcfcf');
export function flash(ctx, W, H, key, color = '#f4f4f4', o = {}) {
  ctx.save(); ctx.fillStyle = o.bg || '#000'; ctx.fillRect(0, 0, W, H);
  drawArt(ctx, key, W / 2, H / 2, W * (o.fw ?? .8), H * (o.fh ?? .8), color, { glow: o.glow ?? color, colors: key === 'siren' ? sirenColors : undefined }); ctx.restore();
}
// ---- picture -> ASCII
const RAMP = ' .\'`^",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$';
const scratch = mkc(8, 8);
export function asciiFromCanvas(ctx, src, W, H, cols, o = {}) {
  const cwR = .55, cell = W / cols, rows = Math.max(1, Math.round(H / (cell / cwR))); const sc = scratch; sc.width = cols; sc.height = rows; const sx = sc.getContext('2d', { willReadFrequently: true }); sx.imageSmoothingEnabled = true; sx.drawImage(src, o.sx ?? 0, o.sy ?? 0, o.sw ?? src.width, o.sh ?? src.height, 0, 0, cols, rows);
  const d = sx.getImageData(0, 0, cols, rows).data; const ch = H / rows; ctx.save(); ctx.font = `bold ${ch * .98}px ${MONO}`; ctx.textBaseline = 'top'; ctx.textAlign = 'left';
  const gam = o.gamma ?? 1.15, tint = o.tint; const dis = o.dissolve ?? 1, seed = o.seed ?? 0; const ox = o.x ?? 0, oy = o.y ?? 0;
  for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
    const k = (j * cols + i) * 4; const r = d[k], g = d[k + 1], b = d[k + 2]; let l = (.299 * r + .587 * g + .114 * b) / 255; l = Math.pow(Math.min(1, l * (o.gain ?? 1)), gam);
    if (dis < 1) { const h = Math.sin((i * 12.9898 + j * 78.233 + seed) * 43758.5453) % 1; if (Math.abs(h) > dis) continue; }
    const idx = Math.min(RAMP.length - 1, Math.floor(l * (RAMP.length - 1))); if (idx < 2 && !o.dark) continue; const c = RAMP[idx]; if (c === ' ') continue;
    ctx.fillStyle = tint ? `rgb(${Math.min(255, tint[0] * (.35 + l))|0},${Math.min(255, tint[1] * (.35 + l))|0},${Math.min(255, tint[2] * (.35 + l))|0})` : `rgb(${r},${g},${b})`;
    ctx.fillText(c, ox + i * cell, oy + j * ch);
  }
  ctx.restore();
}
const imgCache = new Map();
export function asciiImage(img, key, w, h, cols, o = {}) {
  const k = `${key}|${w}|${h}|${cols}`; if (imgCache.has(k)) return imgCache.get(k);
  const c = mkc(w, h), x = c.getContext('2d'); x.fillStyle = '#000'; x.fillRect(0, 0, w, h); asciiFromCanvas(x, img, w, h, cols, { tint: o.tint ?? [120, 255, 150], gain: o.gain ?? 1.25, gamma: o.gamma ?? 1.0 }); imgCache.set(k, c); return c;
}
