// director.mjs — beats/energy + word timings -> recipe (plain JSON, hand-editable, re-renderable). Pure node, no DOM.
// Rules: cut rate follows energy; technique picked by tag+energy; never the same transition / text technique twice in a row;
// strong FX (flash, glitch, datamosh, punch word, print/glitch bursts) only on strong hits and dosed (<= ~3 punch words / 10 s).
import '../tech/text.js'; import '../tech/transition.js'; import '../tech/shot.js'; import '../tech/pass.js';
import { list } from './registry.js';

const rng = seed => () => { seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const fits = (m, e) => e >= m.energy[0] && e <= m.energy[1];

export function direct({ sync, words, t0, t1, plates, fps = 60, seed = 7, lineStarts = [], intro = true }) {
  const R = rng(seed), log = [];
  // ---- energy: rms smoothed over 1 s, normalised by the track's 95th percentile
  const rms = sync.energy_10hz.rms, win = [...rms.slice(Math.round(t0 * 10), Math.round(t1 * 10))].sort((a, b) => a - b);
  const lo = win[Math.floor(win.length * 0.1)], hi = win[Math.floor(win.length * 0.95)];      // normalise to THIS excerpt so calm/hard actually differ
  const E = t => { let s = 0, n = 0; for (let k = -5; k <= 5; k++) { const v = rms[Math.round(t * 10) + k]; if (v != null) { s += v; n++; } } return Math.max(0, Math.min(1, (s / n - lo) / (hi - lo))); };
  const near = (arr, t, tol) => arr.some(x => Math.abs((x.t ?? x) - t) < tol);
  const strongHits = [...sync.kicks_strong.filter(k => k.e >= 0.6), ...sync.downbeats.map(t => ({ t }))].filter(k => k.t > t0 && k.t < t1);
  const isStrong = t => near(strongHits, t, 0.07);
  const beats = sync.beats_librosa.filter(b => b > t0 + 0.2 && b < t1 - 0.3);
  // ---- cut grid: black intro until the first line ends, then beats-per-cut from energy (calm 4 .. hard 1)
  const per = e => e < 0.3 ? 4 : e < 0.55 ? 2 : 1;
  const bnd = [t0]; let bi = 0;
  if (intro) { const end = words.find(w => w.t0 > 16)?.t0 ?? t0 + 2; bi = beats.findIndex(b => b >= end - 0.1); bnd.push(beats[bi]); log.push(`intro black ${t0}..${beats[bi]}`); }
  let run1 = 0;
  while (bi < beats.length) {
    let n = per(E(beats[bi])); if (n === 1 && run1 >= 5) n = 2;       // never a long stroboscopic run of single-beat cuts
    run1 = n === 1 ? run1 + 1 : 0; bi += n; if (beats[bi] != null && t1 - beats[bi] > 0.35) bnd.push(beats[bi]);
  }
  bnd.push(t1);
  // ---- transitions at every inner boundary
  const T = list('transition'), used = {}, lastStrongT = { flash: -9 }; let prev = null, flashes = 0, lastFxAt = -9;
  const trans = bnd.slice(1, -1).map((b, i) => {
    const e = E(b), strong = isStrong(b);
    if (intro && i === 0) { prev = 'dissolveGrain'; return { at: b, name: 'dissolveGrain', impl: 'gl:Fade', ...T.find(x => x.name === 'dissolveGrain').defaults }; }
    let c = T.filter(x => fits(x.meta, e) && x.name !== prev && (strong || !x.meta.strong) && (used[x.name] ?? 0) < (x.meta.dose ?? 99));
    if (!strong) c = c.filter(x => x.name !== 'flash' && x.name !== 'matchScale' || x.name === 'matchScale');
    if (b - lastStrongT.flash < 3 || flashes >= 2) c = c.filter(x => x.name !== 'flash');
    // weight: hard cuts dominate when it is fast, strong hits favour the strong techniques
    const calmDown = lastFxAt > b - 1.0 ? 3 : 1;                         // after a visible effect let the next cut breathe
    const wt = x => (x.name === 'cut' ? (e > 0.6 ? 3.2 : 1.2) * calmDown : 1) * (strong && x.meta.strong ? 2.2 : 1) * (x.name === prev ? 0 : 1);
    let tot = c.reduce((s, x) => s + wt(x), 0), r = R() * tot, pick = c[0]; for (const x of c) { r -= wt(x); if (r <= 0) { pick = x; break; } }
    used[pick.name] = (used[pick.name] ?? 0) + 1; if (pick.name === 'flash') { flashes++; lastStrongT.flash = b; }
    if (pick.name !== 'cut') lastFxAt = b; prev = pick.name === 'cut' ? prev : pick.name;                      // consecutive hard cuts are fine; non-cut transitions never repeat back-to-back
    log.push(`cut@${b.toFixed(2)} e=${e.toFixed(2)} ${strong ? 'STRONG ' : ''}${pick.name}`);
    return { at: b, name: pick.name, impl: pick.meta.impl, ...pick.defaults };
  });
  // ---- shots: plate + motion per segment
  const S = list('shot'), plateUse = {}; let lastPlate = null, lastMotion = null; const shotsPicked = [];
  const shots = bnd.slice(0, -1).map((a, i) => {
    const b = bnd[i + 1], e = E((a + b) / 2), len = b - a;
    if (intro && i === 0) return { t0: a, t1: b, black: true, motion: { name: 'pushIn', from: 1, to: 1 } };
    const recent = shotsPicked.slice(-4), ok = plates.filter(p => !recent.includes(p.id)), want = e > 0.6 ? 'hard' : 'calm';
    const sc = p => (p.tags.includes(want) ? 2 : 1) * 1 / (1 + (plateUse[p.id] ?? 0)) * (0.5 + R());
    const plate = ok.sort((x, y) => sc(y) - sc(x))[0]; plateUse[plate.id] = (plateUse[plate.id] ?? 0) + 1; lastPlate = plate.id; shotsPicked.push(plate.id);
    let m = S.filter(x => fits(x.meta, e) && x.name !== lastMotion && (!x.meta.needsDepth || plate.depth) && !(x.name === 'pushIn' && len < 0.5));
    if (len < 0.9) m = m.filter(x => x.name !== 'parallax');
    const mm = m[Math.floor(R() * m.length)] ?? S[0]; lastMotion = mm.name;
    return { t0: a, t1: b, plate: plate.id, motion: { name: mm.name, ...mm.defaults, seedOff: Math.floor(R() * 1e4) } };
  });
  // match-cut by scale: A ends big, B starts at the same scale and relaxes
  trans.forEach((tr, i) => { if (tr.name !== 'matchScale') return; const m = tr.match; shots[i].motion = { name: 'speedRamp', from: 1.05, to: m }; shots[i + 1].motion = { name: 'pushIn', from: m, to: 1.18 }; });
  // ---- text: lines from the sung lines, technique per line (no repeats), punch words on strong hits only
  const starts = lineStarts.filter(s => s > t0 - 1 && s < t1); const lineOf = w => starts.filter(s => s <= w.t0 + 0.05).length;
  const lines = []; words.forEach((w, i) => { const k = lineOf(w); (lines[k] ??= []).push(i); });
  const text = []; let lastText = null;
  const chunks = lines.filter(Boolean).flatMap(idx => { const k = Math.ceil(idx.length / 5), sz = Math.ceil(idx.length / k); return Array.from({ length: k }, (_, j) => idx.slice(j * sz, (j + 1) * sz)); });
  chunks.forEach((idx, li) => {
    const ws = idx.map(i => words[i]), a = ws[0].t0, b = ws.at(-1).t1, e = E((a + b) / 2);
    const onBlack = shots.some(s => s.black && a >= s.t0 - 0.01 && a < s.t1 - 0.15);
    let c = list('text').filter(x => !x.meta.word && fits(x.meta, e) && x.name !== lastText && (onBlack || !x.meta.needsBlack) && (!x.meta.maxWords || ws.length <= x.meta.maxWords));
    const byName = n => list('text').find(x => x.name === n);
    if (onBlack) c = [byName('build')]; else if (!c.length) c = [byName('karaoke')];
    const pick = [...c].sort(() => R() - 0.5)[0]; lastText = pick.name;
    // a built line stays until it dissolves with the shot; captions hold a beat after the last word
    text.push({ kind: pick.name, t0: a - 0.04, t1: onBlack ? shots.find(s => s.black).t1 + 0.35 : Math.min(b + 0.45, t1, (chunks[li + 1] ? words[chunks[li + 1][0]].t0 - 0.02 : t1)), w: idx, ...pick.defaults }); log.push(`line ${li} ${pick.name} "${ws.map(x => x.w).join(' ')}"`);
  });
  const budget = Math.floor((t1 - t0) / 10 * 3 + 1), punches = [];       // <= ~3 per 10 s
  for (const h of strongHits) {
    if (punches.length >= budget) break;
    const wi = words.findIndex(w => w.hit && Math.abs(w.t0 - h.t) < 0.3 && !text.some(x => x.kind === 'punch' && x.w[0] === words.indexOf(w)));
    if (wi < 0 || words[wi].t0 < t0 + 2.8 || punches.some(p => Math.abs(p - h.t) < 1.5)) continue;
    punches.push(h.t); text.push({ kind: 'punch', t0: h.t, t1: h.t + 0.42, w: [wi], ...list('text').find(x => x.name === 'punch').defaults }); log.push(`PUNCH "${words[wi].w}" @${h.t.toFixed(2)}`);
  }
  // ---- passes: grade+grain global; vhs where energy stays high; one-shot bursts only on strong hits and not on glitch/flash transitions
  const vhs = []; bnd.slice(1).forEach((b, i) => { const a = bnd[i]; if (!shots[i].black && E((a + b) / 2) > 0.7) { const l = vhs.at(-1); if (l && Math.abs(l.t1 - a) < 1e-3) l.t1 = b; else vhs.push({ t0: a, t1: b }); } });
  const bursts = []; let lb = null;
  for (const h of strongHits) {
    const tr = trans.find(x => Math.abs(x.at - h.t) < 0.1); if (tr && /glitch|datamosh|flash/.test(tr.name)) continue;
    const c = list('pass').filter(x => x.meta.strong && x.name !== lb && fits(x.meta, E(h.t)) && !(x.meta.fx && bursts.some(y => y.fx)));
    if (!c.length || h.t < t0 + 2.8 || bursts.some(y => Math.abs(y.t - h.t) < 1.2)) continue;
    const p = c[Math.floor(R() * c.length)]; lb = p.name; bursts.push({ t: h.t, name: p.name, dur: p.meta.fx ? 0.2 : 0.18, fx: p.meta.fx, ...p.defaults }); log.push(`burst ${p.name} @${h.t.toFixed(2)}`);
  }
  return { fps, w: 1080, h: 1920, t0, t1, audio: 'excerpt.wav', seed, words, shots, trans, text, vhs, bursts, grade: list('pass').find(x => x.name === 'grade').defaults, grain: list('pass').find(x => x.name === 'grain').defaults, energy: Array.from({ length: Math.ceil((t1 - t0) * 10) }, (_, k) => +E(t0 + k / 10).toFixed(2)), log };
}
