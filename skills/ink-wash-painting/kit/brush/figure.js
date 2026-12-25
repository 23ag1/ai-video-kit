// Figures as Ma Yuan / Liang Kai draw them (read at full size: Met 36037, 40086; 踏歌图 figures): a figure is a few
// dozen SEPARATE lines over a robe left the colour of the silk. What makes it read as drawn by a master:
//  - the line is 折芦描 / 钉头鼠尾: the brush lands with a blunt pressed knob (it enters against the stroke and
//    turns back), runs thin and tense, PRESSES at every angular break (a reed folded, not a curve), and leaves in
//    a long rat tail or a quick hook at the hem; never one closed outline: contours are 2-3 strokes with gaps
//  - very few folds: long ones from the sleeve and the waist to the hem, each ending in a hook
//  - the darks are only hair, cap, belt and shoes; the face is three hair-thin lines
//  - a little shadow wash inside the back contour and under the sleeve gives the robe weight
// A figure is a GLYPH: fills and lines authored in a box 100 units tall, feet at y = 0, facing +x (see
// figure-glyphs.js), placed by figure(c, glyph, { x, y, h, flip, lean, seed, depth }).
import { noise } from './ink.js';
import { fieldBody } from './field.js';
import { brushShade } from './rock.js';
import { feathered } from './feather.js';

const clamp01 = x => (x < 0 ? 0 : x > 1 ? 1 : x);

// the look of a figure line: almost no streaks (a fine wolf-hair brush), a faint pooled edge, a dry exit
export const FIG_LINE = { body: .95, streakTone: .05, hairs: 3, streak: 14, tipSide: 0, heel: 0, edge: .2, rimWidth: .5,
  dryFrom: .82, dryness: .35, fade: .12, rough: .18, seed: 1, lift: .1 };

// authored points → a dense centreline. A point [x, y, 1] is a CORNER (the line breaks there); between corners
// the line runs through the points as a Catmull-Rom curve
export function spline(pts, step) {
  const pieces = [[pts[0]]];
  for (let i = 1; i < pts.length; i++) { pieces[pieces.length - 1].push(pts[i]); if (pts[i][2] && i < pts.length - 1) pieces.push([pts[i]]); }
  const out = [];
  for (const q of pieces) {
    for (let i = 0; i < q.length - 1; i++) {
      const p0 = q[Math.max(0, i - 1)], p1 = q[i], p2 = q[i + 1], p3 = q[Math.min(q.length - 1, i + 2)];
      const n = Math.max(1, Math.ceil(Math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / step));
      for (let k = 0; k < n; k++) {
        const t = k / n, t2 = t * t, t3 = t2 * t;
        const f = (a, b, c, d) => .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3);
        out.push({ p: [f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])], corner: k === 0 && !!p1[2] });
      }
    }
  }
  out.push({ p: pts[pts.length - 1].slice(0, 2), corner: false });
  return out;
}

// one figure line. o: { w, alpha, rgb, press (how much a break swells), tail: 'taper' | 'hook' | 'blunt', head (knob
// size, 0 none), seed }. Widths in design units
export function figLine(g, pts, o) {
  const S = spline(pts, Math.max(.15, o.w * .35)), n = S.length;
  if (n < 2) return;
  const A = [0];
  for (let i = 1; i < n; i++) A.push(A[i - 1] + Math.hypot(S[i].p[0] - S[i - 1].p[0], S[i].p[1] - S[i - 1].p[1]));
  const L = A[n - 1] || 1, w = o.w, head = o.head ?? 1, press = o.press ?? 1;
  // how sharply the line turns at each sample (over a window of about a width each side)
  const dirAt = i => { const a = S[Math.max(0, i - 1)].p, b = S[Math.min(n - 1, i + 1)].p; return Math.atan2(b[1] - a[1], b[0] - a[0]); };
  const win = Math.max(1, Math.round(n * Math.min(.08, 1.2 * w / L)));
  const turn = S.map((_, i) => { const a = dirAt(Math.max(0, i - win)), b = dirAt(Math.min(n - 1, i + win)); return clamp01(Math.abs(Math.atan2(Math.sin(b - a), Math.cos(b - a))) / 1.3); });
  const tailLen = o.tail === 'hook' ? Math.min(L * .2, 2.4 * w) : o.tail === 'blunt' ? w * .6 : Math.min(L * .45, Math.max(4 * w, L * .18));
  const P = S.map(s => s.p), W = S.map((s, i) => {
    const x = A[i];
    const knob = 1 + head * .42 * Math.pow(clamp01(1 - x / (1.8 * w)), 1.5);        // the nail head: a slight press, not a ball
    const tense = 1 - (L > 20 * w ? .16 * Math.sin(Math.PI * x / L) : 0);         // a long line runs thin
    const tail = Math.pow(clamp01((L - x) / tailLen), .75) * .88 + .12;
    return w * knob * tense * (1 + press * .9 * turn[i]) * (.88 + .24 * noise(x * .2, o.seed || 0)) * tail;
  });
  // the brush enters against the stroke: a short lead from the side merges into the knob
  if (head > 0) {
    const a = dirAt(0), [x0, y0] = P[0];
    P.unshift([x0 - Math.cos(a) * w * .25 + Math.sin(a) * w * .35, y0 - Math.sin(a) * w * .25 - Math.cos(a) * w * .35]);
    W.unshift(w * (1 + head * .25));
  }
  // a fibrous edge and a dry exit are brush marks at the scale of a wide line; on a line 2 px wide they break it into
  // specks, so both fade out as the line gets thin on the device
  const m = g.getTransform(), wd = w * Math.hypot(m.a, m.b);
  const look = { ...FIG_LINE, rough: FIG_LINE.rough * clamp01(wd / 10), dryness: FIG_LINE.dryness * clamp01((wd - 2) / 6), seed: (o.seed || 0) % 97 };
  fieldBody(g, [{ P, W, seed: o.seed || 0 }], { rgb: o.rgb, opacity: o.alpha, shade: brushShade(look), chunkWidths: 10, rough: look.rough });
}

const path = pts => { const p = new Path2D(); pts.forEach(([x, y], i) => (i ? p.lineTo(x, y) : p.moveTo(x, y))); p.closePath(); return p; };
const smoothPts = pts => spline([...pts, pts[0]], 1).map(s => s.p);

// the figure's own colours: robe and skin as near-silk (a touch lighter than the ground so the figure stands out
// of a washed slope), shadow as warm grey, darks as ink
const TONES = { robe: '240,233,214', skin: '238,226,204', inner: '226,214,190' };
const INK = '26,21,16';

// glyph: { fills: [{ kind: 'robe'|'skin'|'inner'|'shade'|'dark', pts, a? }], lines: [{ pts, w, a?, tail?, head?, press?, fine? }] }
// or { parts: [glyph, ...] } painted back to front: a later part's robe ERASES the ink of earlier parts (and of the
// ground) under it, so a sleeve in front of a bundle hides the bundle's lines
// at: { x, y (feet), h (height in design units), flip (face −x), lean (shear, + leans forward), seed, depth (0 near),
//       ground (alpha of a contact shadow under the feet, 0 none), groundRgb }
export function figure(c, glyph, at) {
  const k = at.h / 100, sx = at.flip ? -1 : 1, lean = at.lean || 0;
  const T = ([x, y, corner]) => { const q = [at.x + sx * (x - lean * y) * k, at.y + y * k]; if (corner) q.push(1); return q; };
  const dv = Math.round((at.depth ?? .05) * 255);
  // at.ground: a figure stands ON something — a soft wash where the feet press the ground (without it a figure on
  // a pale plane floats)
  if (at.ground) feathered(c.w, 1.5 + at.h * .02, o => {
    o.fillStyle = `rgba(${at.groundRgb || '120,104,80'},${at.ground})`;
    o.beginPath(); o.ellipse(at.x - sx * at.h * .02, at.y + at.h * .006, at.h * .17, at.h * .028, 0, 0, Math.PI * 2); o.fill();
  }, 'multiply');
  (glyph.parts || [glyph]).forEach((part, pi) => paintPart(c, part, T, k, at, dv, pi));
}

const OPAQUE = new Set(['robe', 'skin', 'inner']);

function paintPart(c, part, T, k, at, dv, pi) {
  const minW = .42;                                                       // thinner than this a line breaks up
  const fills = part.fills.map(f => ({ ...f, P: path(smoothPts(f.pts.map(T))) }));
  // the body: robe and skin occlude what is behind — the wash under them is replaced, the ink under them erased,
  // their depth is near
  for (const f of fills) if (OPAQUE.has(f.kind)) {
    c.l.save(); c.l.globalCompositeOperation = 'destination-out'; c.l.fillStyle = '#000'; c.l.fill(f.P); c.l.restore();
    c.w.save(); c.w.fillStyle = `rgba(${TONES[f.kind]},${f.a ?? .97})`; c.w.fill(f.P); c.w.restore();
    c.d.save(); c.d.fillStyle = `rgb(${dv},${dv},${dv})`; c.d.fill(f.P); c.d.restore();
  }
  // the darks (hair, shoes) are part of the figure too: near, so the mist and the aerial veil leave them dark
  for (const f of fills) if (f.kind === 'dark') { c.d.save(); c.d.fillStyle = `rgb(${dv},${dv},${dv})`; c.d.fill(f.P); c.d.restore(); }
  // shadow washes inside the robe: soft, feathered, multiplied
  feathered(c.w, 1.2 * Math.min(k, 2), o => { for (const f of fills) if (f.kind === 'shade') { o.fillStyle = `rgba(${f.rgb || '150,136,112'},${f.a ?? .3})`; o.fill(f.P); } }, 'multiply');
  // lines, in the order authored (the brush order: head, collar, contours, sleeves, folds, hem); the hair-thin ones
  // (eye, ear, beard) only where the figure is big enough to carry them
  c.d.save(); c.d.strokeStyle = `rgb(${dv},${dv},${dv})`; c.d.lineCap = 'round'; c.d.lineJoin = 'round';
  for (const ln of part.lines) { const q = ln.pts.map(T); c.d.lineWidth = ln.w * k * 2 + 1; c.d.beginPath(); q.forEach(([x, y], j) => (j ? c.d.lineTo(x, y) : c.d.moveTo(x, y))); c.d.stroke(); }
  c.d.restore();
  part.lines.forEach((ln, i) => (ln.fine && at.h < 110) || figLine(c.l, ln.pts.map(T), {
    w: Math.max(minW, ln.w * k), alpha: ln.a ?? .9, rgb: INK, press: ln.press ?? 1, tail: ln.tail ?? 'taper',
    head: ln.head ?? (ln.w < .6 ? .3 : 1), seed: (at.seed || 0) * 31 + pi * 300 + i * 7,
  }));
  // darks last: hair, cap, belt, shoes — ink with a soft edge
  feathered(c.l, .3 * Math.min(k, 1.5) + .15, o => { for (const f of fills) if (f.kind === 'dark') { o.fillStyle = `rgba(${INK},${f.a ?? .92})`; o.fill(f.P); } });
}
