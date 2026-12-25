// Hand-written inscription, painted into the picture rather than typeset over it:
// per-character jitter (size, tilt, baseline), uneven ink load, dry-brush gaps, a wet halo for the
// watercolor pass, and a cinnabar seal with worn edges.
import { rng } from './brush.js';
import { stroke, div, noise } from './ink.js';
import { fieldBody } from './field.js';
import { brushShade } from './rock.js';

// Stroke data for writing a glyph stroke by stroke: Make Me a Hanzi (Arphic Public License) via the hanzi-writer-data
// package — per character the outline of every stroke (SVG path) and its median (the brush's path), in a 1024 em,
// y up; traditional forms come from AR PL UKai. Fetched at run time from jsDelivr like the web fonts; a character
// without data (or no network) falls back to the font
const STROKES = new Map();
const isPts = m => Array.isArray(m) && m.length > 1 && m.every(q => Array.isArray(q) && q.length === 2 && q.every(Number.isFinite));
export async function loadStrokes(text) {
  await Promise.all([...new Set(text)].filter(ch => ch.trim() && !STROKES.has(ch)).map(async ch => {
    try {
      const res = await fetch(`https://cdn.jsdelivr.net/npm/hanzi-writer-data@2.0/${encodeURIComponent(ch)}.json`);
      if (!res.ok) return;
      const d = await res.json();
      if (Array.isArray(d.strokes) && Array.isArray(d.medians) && d.strokes.length === d.medians.length &&
        d.strokes.every(t => typeof t === 'string') && d.medians.every(isPts)) STROKES.set(ch, d);
    } catch (e) { console.warn(`inscription: no stroke data for ${ch}`, e); }
  }));
}

// the brush's path through one stroke, in em units: the median resampled densely by arc length (a coarse polyline
// shifts the hairs at every joint: stairs), run a little past both ends, and at every point the width of the outline
// across it (marched out along the normal) with the point moved to the middle of that width
const probe = document.createElement('canvas').getContext('2d');
function spine(svg, median) {
  const path = new Path2D(svg), A = [0];
  for (let i = 1; i < median.length; i++) A.push(A[i - 1] + Math.hypot(median[i][0] - median[i - 1][0], median[i][1] - median[i - 1][1]));
  const L = A[A.length - 1] || 1, N = 28, P = [], W = [];
  const at = d => {
    let i = 1; while (i < A.length - 1 && A[i] < d) i++;
    const t = Math.max(-.6, Math.min(1.6, (d - A[i - 1]) / ((A[i] - A[i - 1]) || 1)));
    return [median[i - 1][0] + (median[i][0] - median[i - 1][0]) * t, median[i - 1][1] + (median[i][1] - median[i - 1][1]) * t];
  };
  for (let k = 0; k <= N; k++) {
    const d = -30 + (L + 60) * k / N, [x, y] = at(d), [x0, y0] = at(d - 8), [x1, y1] = at(d + 8);
    const l = Math.hypot(x1 - x0, y1 - y0) || 1, nx = -(y1 - y0) / l, ny = (x1 - x0) / l;
    let a = 0, b = 0;
    if (probe.isPointInPath(path, x, y)) {
      for (let t = 3; t < 220 && probe.isPointInPath(path, x + nx * t, y + ny * t); t += 3) a = t;
      for (let t = 3; t < 220 && probe.isPointInPath(path, x - nx * t, y - ny * t); t += 3) b = t;
    }
    P.push([x + nx * (a - b) / 2, y + ny * (a - b) / 2]); W.push(a + b);
  }
  // run-off points outside the outline take their neighbour's width (the clip gives the end its shape)
  for (let k = 1; k <= N; k++) if (!W[k]) W[k] = W[k - 1];
  for (let k = N - 1; k >= 0; k--) if (!W[k]) W[k] = W[k + 1];
  return { path, P, W: W.map(w => (w || 40) * 1.1 + 10) };
}

// a centred writing brush (中锋): both edges alike, hairs along the stroke; how dry it runs is set per stroke from the
// ink load
const WRITE = { body: 1, streakTone: .2, hairs: 7, streak: 6, tipSide: 0, heel: .1, edge: .35, rimWidth: .45, fade: .2, rough: .3, lift: .18 };

// glyphs written stroke by stroke with the brush, each stroke clipped to its outline: its own tone, hairs along it,
// dry streaks (飞白) as the load runs out, darker where two strokes cross (ink over ink) — a font is one flat fill
function writeGlyphs(o, r, glyphs, ink, grow) {
  const ring = [[0, 0], ...[...Array(8)].map((_, i) => [Math.cos(i * Math.PI / 4) * grow, Math.sin(i * Math.PI / 4) * grow])];
  for (const { ch, x, y, size, load = 1 } of glyphs) {
    const d = STROKES.get(ch), n = d.strokes.length;
    const k = size * (.97 + .014 * Math.max(-4, Math.min(5, n - 8))) * (.96 + r() * .08) / 1024, tilt = (r() - .5) * .07;   // simple characters written smaller than dense ones
    const M = new DOMMatrix().translate(x + (r() - .5) * size * .05, y + (r() - .5) * size * .05).rotate(tilt * 180 / Math.PI).scale(k, -k).translate(-512, -388);
    d.strokes.forEach((svg, j) => {
      const { path, P, W } = spine(svg, d.medians[j]), L = Math.max(.2, load - .012 * j);
      // the outline grown by `grow` em units (the union of shifted copies): UKai is a fine small-brush hand, too thin to
      // carry an inscription on a picture this size
      const clip = new Path2D(); for (const [dx, dy] of ring) clip.addPath(path, M.translate(dx, dy));
      const sd = (ch.charCodeAt(0) * 7 + j * 13) % 9973;
      o.save(); o.clip(clip);
      fieldBody(o, [{ P: P.map(([px, py]) => { const q = M.transformPoint({ x: px, y: py }); return [q.x, q.y]; }), W: W.map(w => (w + 2 * grow) * k), seed: sd }], {
        rgb: ink.join(','), opacity: Math.min(1, .86 + .14 * L + (r() - .5) * .06),
        shade: brushShade({ ...WRITE, dryFrom: .8 - (1 - L) * .7, dryness: .12 + (1 - L) * 1.1, seed: sd % 97 }), chunkWidths: 3, rough: .25 });
      o.restore();
    });
  }
}

function layerLike(g) {
  const c = document.createElement('canvas');
  c.width = g.canvas.width; c.height = g.canvas.height;
  const o = c.getContext('2d');
  o.setTransform(g.getTransform());
  return [c, o];
}

// Draw glyphs [{ch, x, y, size}] as brushed ink into the line layer, with a soft halo in the wash layer
function brushGlyphs(c, r, glyphs, family, ink = [24, 22, 20], weight = 0, grow = 14) {
  const [cv, o] = layerLike(c.l);
  if (glyphs.length && glyphs.every(g => STROKES.has(g.ch))) { writeGlyphs(o, r, glyphs, ink, grow); return settle(c, cv); }
  const bounds = [Infinity, Infinity, -Infinity, -Infinity];
  for (const { ch, x, y, size } of glyphs) {
    const s = size * (.94 + r() * .12), tilt = (r() - .5) * .07;
    o.save();
    o.translate(x + (r() - .5) * size * .05, y + (r() - .5) * size * .05);
    o.rotate(tilt);
    o.font = `${s}px "${family}", serif`;
    o.textAlign = 'center'; o.textBaseline = 'middle';
    o.fillStyle = o.strokeStyle = `rgba(${ink.join(',')},${.84 + r() * .14})`;
    o.fillText(ch, 0, 0);
    // weight: a thin pen-like face (a Kai text font) thickened toward the weight of a brush, the stroke joined round
    if (weight) { o.lineWidth = s * weight; o.lineJoin = 'round'; o.strokeText(ch, 0, 0); }
    o.restore();
    bounds[0] = Math.min(bounds[0], x - size); bounds[1] = Math.min(bounds[1], y - size);
    bounds[2] = Math.max(bounds[2], x + size); bounds[3] = Math.max(bounds[3], y + size);
  }
  // uneven ink load: lift pigment in soft noisy patches
  o.save();
  o.globalCompositeOperation = 'destination-out';
  for (let y = bounds[1]; y < bounds[3]; y += 3)
    for (let x = bounds[0]; x < bounds[2]; x += 3) {
      const n = noise(x * .06, y * .06 + 40);
      if (n > .55) { o.fillStyle = `rgba(0,0,0,${(n - .55) * .9})`; o.fillRect(x, y, 3, 3); }
    }
  // dry-brush gaps: thin streaks where the hairs ran out of ink
  for (let i = 0; i < glyphs.length * 6; i++) {
    const { x, y, size } = glyphs[Math.floor(r() * glyphs.length)];
    const a = (r() < .6 ? 0 : Math.PI / 2) + (r() - .5) * .5, l = size * (.2 + r() * .35);
    const x0 = x + (r() - .5) * size * .7, y0 = y + (r() - .5) * size * .7;
    stroke(o, div([[x0, y0], [x0 + Math.cos(a) * l, y0 + Math.sin(a) * l]], 6),
      { wid: .5 + r() * size * .018, noi: .8, col: `rgba(0,0,0,${.35 + r() * .45})`, seed: r() * 99 });
  }
  o.restore();
  settle(c, cv);
}

// the written layer goes down: a wet halo in the wash, the ink on the ink layer, near depth under it
function settle(c, cv) {
  // wet halo: a faint blurred copy in the wash layer, which the watercolor pass pools and bleeds
  const S = c.w.getTransform().a;
  c.w.save(); c.w.setTransform(1, 0, 0, 1, 0, 0);
  c.w.filter = `blur(${2.5 * S}px)`; c.w.globalAlpha = .22;
  c.w.drawImage(cv, 0, 0);
  c.w.restore();
  c.l.save(); c.l.setTransform(1, 0, 0, 1, 0, 0); c.l.drawImage(cv, 0, 0); c.l.restore();
  // the writing is on the surface of the paper, not in the scene: NEAR depth under it (a little wider than the
  // strokes), or the aerial veil and the mist read unwritten depth as far and grey the inscription out
  if (c.d) { c.d.save(); c.d.setTransform(1, 0, 0, 1, 0, 0); c.d.filter = `blur(${1.2 * S}px)`; for (let i = 0; i < 3; i++) c.d.drawImage(cv, 0, 0); c.d.restore(); }
}

// Cinnabar seal: rough-edged square of seal paste, characters left as paper (白文), worn speckles
function seal(c, r, x, y, size, chars) {
  const g = c.w, pts = [];
  for (let i = 0; i < 24; i++) {
    const t = i / 24 * 4, side = Math.floor(t), f = t - side;
    const [px, py] = [[f, 0], [1, f], [1 - f, 1], [0, 1 - f]][side];
    pts.push([x + px * size + (r() - .5) * 1.2, y + py * size + (r() - .5) * 1.2]);
  }
  g.fillStyle = 'rgba(184,46,38,.9)';
  g.beginPath(); pts.forEach(([px, py], i) => (i ? g.lineTo(px, py) : g.moveTo(px, py))); g.closePath(); g.fill();
  if (c.d) { c.d.save(); c.d.fillStyle = '#000'; c.d.beginPath(); pts.forEach(([px, py], i) => (i ? c.d.lineTo(px, py) : c.d.moveTo(px, py))); c.d.closePath(); c.d.fill(); c.d.restore(); }
  g.save();
  g.globalCompositeOperation = 'destination-out';
  g.font = `${size * .44}px "Ma Shan Zheng", serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
  g.fillStyle = 'rgba(0,0,0,.9)';
  chars.forEach((ch, i) => g.fillText(ch, x + size * (i < 2 ? .72 : .28), y + size * (i % 2 ? .72 : .28)));
  for (let i = 0; i < 70; i++) { g.fillStyle = `rgba(0,0,0,${.3 + r() * .6})`; g.fillRect(x + r() * size, y + r() * size, .5 + r() * 1.3, .5 + r() * 1.1); }
  g.restore();
}

// Title in large regular script and its seal — the only writing on the painting, so it reads as one accent
// spec: { text, x, y, size, step, font?, weight? (stroke thickening, ~.03 for a thin face), seal: { x, y, size, chars: [4 chars] } | null }
// font: 'Ma Shan Zheng' (default) has SIMPLIFIED characters only — traditional ones silently fall back to a system
// Hei/Song face in the middle of the brush writing; for traditional text use 'LXGW WenKai TC' (load it in the page)
// With stroke data loaded (await loadStrokes(text) before painting) the glyphs are written stroke by stroke; the ink
// load runs down the column from a fresh dip (浓 → 枯: dark and full at the top, dry hairs showing toward the end)
export function drawInscription(c, spec) {
  const r = rng(77), dry = spec.dryRate ?? .13;
  brushGlyphs(c, r, [...spec.text].map((ch, i) => ({ ch, x: spec.x + (r() - .5) * 4, y: spec.y + i * spec.step, size: spec.size, load: 1 - dry * i })), spec.font || 'Ma Shan Zheng', undefined, spec.weight || 0, spec.grow ?? 14);
  if (spec.seal) seal(c, r, spec.seal.x, spec.seal.y, spec.seal.size, spec.seal.chars);
}
