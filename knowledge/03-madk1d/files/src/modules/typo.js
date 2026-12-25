// typo.js — «Крипипасты» 37.86–41.59: (1) BIG TYPE STROBE: the title words fill the frame edge to edge, the look re-rolls on every 1/8,
// the 1/16 strobes word/negative, hits slam; (2) THE MELT 40.3+: the frozen type drips off in columns and turns into a pink/green ASCII terminal.
// Pure function of ta (the shared clock carries a 1/60 lead: t = ta + 1/60).
export async function makeTypo(D) {
  const { ctx, W, H, ih, mix, clamp01, mkcv, FX, POP } = D;
  for (const [n, s] of [['TypoRus', 'url(/assets/fonts/RuslanDisplay.ttf)'], ['TypoImp', 'local("Impact"), local("Impact-Regular")']]) {
    try { const f = new FontFace(n, s); await f.load(); document.fonts.add(f); } catch (e) { console.warn('typo font', n, e.message); } }
  const FONTS = ['CyrX', 'TypoRus', 'TypoImp', 'CyrX'];
  for (const f of FONTS) { try { await document.fonts.load(`900 100px ${f}`, 'MADK1DКРИПИ'); } catch (e) {} }
  const T0 = 37.86, T1 = 41.59, TM = 40.3, E8 = 0.2308, E16 = E8 / 2, FR = 1 / 60, E4 = 2 * E8;
  const HITS = [38.38, 39.28, 39.74, 40.0], TEARS = [40.4, 40.62, 40.81, 40.94, 41.16, 41.4];
  const PINK = '#ff3ea5', BONE = '#ebe6da', MINT = '#7fffd4', GREEN = '#2bff2b', BLACK = '#050505';
  const fr = mkcv(W, H), fx = fr.getContext('2d'), src = mkcv(W, H), sx = src.getContext('2d'), mc = mkcv(W, H), mcx = mc.getContext('2d');
  const hash = (a, b = 0, c = 0) => ih(a, b, c);
  // v2 (owner 10-27): MAD/K1D stacked in 2 rows with the engrave texture = the reference; КРИПИПАСТЫ gets the same treatment in 3 justified rows (КРИП/ИПА/СТЫ)
  const ROWS = { MADK1D: ['MAD', 'K1D'], 'КРИПИПАСТЫ': ['КРИП', 'ИПА', 'СТЫ'] };
  const wordOf = k => (k % 2 === 0 ? 'MADK1D' : 'КРИПИПАСТЫ');
  const VAR = [['bone', 'engrave'], ['dark', 'engrave'], ['pink', 'linocut'], ['bone', 'xerox'], ['dark', 'bit1'], ['pink', 'engrave']];
  const FONT = 'CyrX';
  const mcache = {};
  const meas = (font, s) => { const k = font + s; if (mcache[k]) return mcache[k]; fx.font = `900 200px ${font}`; fx.textAlign = 'left'; fx.textBaseline = 'alphabetic';
    const m = fx.measureText(s); return (mcache[k] = { abl: m.actualBoundingBoxLeft, abr: m.actualBoundingBoxRight, asc: m.actualBoundingBoxAscent, desc: m.actualBoundingBoxDescent }); };

  // one row stretched edge to edge to fill box (x,y,w,h); tone-shaded so the engraving FX cuts strokes inside the letters (light src on black when dark)
  function line(g, str, x, y, w, h, dark) {
    const m = meas(FONT, str), tw = m.abr + m.abl, th = m.asc + m.desc; if (tw < 1 || th < 1) return;
    g.save(); g.translate(x + w / 2, y + h / 2); g.scale(w / tw, h / th); g.font = `900 200px ${FONT}`; g.textAlign = 'left'; g.textBaseline = 'alphabetic';
    const ox = -(m.abr - m.abl) / 2, oy = (m.asc - m.desc) / 2;
    const gr = g.createLinearGradient(0, -th / 2, 0, th / 2);
    if (dark) { gr.addColorStop(0, '#f2f2f2'); gr.addColorStop(1, '#a0a0a0'); } else { gr.addColorStop(0, '#0d0d0d'); gr.addColorStop(1, '#5e5e5e'); }
    g.fillStyle = gr; g.strokeStyle = gr; g.lineJoin = 'round'; g.lineWidth = 7; g.fillText(str, ox, oy); g.strokeText(str, ox, oy);   // the stroke packs the letters edge to edge, slightly overlapping
    g.restore();
  }
  function typeSrc(g, word, dark, ex = 8) {
    g.globalCompositeOperation = 'source-over'; g.fillStyle = dark ? '#000' : '#fff'; g.fillRect(0, 0, W, H);
    const rows = ROWS[word], n = rows.length;
    rows.forEach((s, i) => line(g, s, -ex, H * i / n - 3, W + 2 * ex, H / n + 6, dark));
  }
  // paper/ink look of an engraving-like FX
  function paint(srcCv, paper, eff, t, seed) { return FX.apply(srcCv, eff, paper === 'dark' ? { dark: 1 } : {}, t, seed) || srcCv; }
  function typeFrame(t, k, slam) {
    const word = wordOf(k), [paper, eff] = VAR[k % VAR.length], dt = t - T0;
    sx.save(); sx.fillStyle = '#000'; typeSrc(sx, word, paper === 'dark'); sx.restore();
    // drift: slow zoom + wander + tilt of the SOURCE, the engraving strokes stay on screen (like a block being pulled under the press)
    fx.globalCompositeOperation = 'source-over'; fx.fillStyle = paper === 'dark' ? '#000' : '#fff'; fx.fillRect(0, 0, W, H);
    fx.save(); const z = (1.0 + .035 * dt + .012 * Math.sin(dt * 2.3 + k)) * slam;
    fx.translate(W / 2 + 8 * Math.sin(dt * 1.7 + k), H / 2 + 14 * Math.cos(dt * 1.3 + k * 2)); fx.rotate(.012 * Math.sin(dt * 1.1 + k)); fx.scale(z, z); fx.translate(-W / 2, -H / 2);
    fx.drawImage(src, 0, 0); fx.restore();
    const out = paint(fr, paper, eff, t, 3 + k);
    fx.globalCompositeOperation = 'source-over'; fx.drawImage(out, 0, 0);
    if (paper === 'pink') { fx.globalCompositeOperation = 'multiply'; fx.fillStyle = PINK; fx.fillRect(0, 0, W, H); fx.globalCompositeOperation = 'source-over'; }
    return k;
  }
  function strobe(t) {
    const k = Math.min(Math.floor((t - T0) / E4), 5);                      // a new look every 1/4 note, alternating the two words
    let slam = 1;
    for (const h of HITS) { const d = t - h; if (d >= 0 && d < 5 * FR) slam = mix(1.2, 1, 1 - Math.pow(1 - d / (5 * FR), 3)); }
    typeFrame(t, k, slam); ctx.drawImage(fr, 0, 0);                        // no strobes / negatives / white frames (owner: «смерть эпилептика»)
  }

  // ---- the melt
  const RAMP = ' .:;+=x*#%@&$', GA = 32, atlas = mkcv(GA * RAMP.length, GA * 2), ax = atlas.getContext('2d');
  ax.font = `900 ${GA * .95}px CyrX`; ax.textAlign = 'center'; ax.textBaseline = 'middle';
  [PINK, BONE].forEach((c, r) => { ax.fillStyle = c; [...RAMP].forEach((ch, i) => ax.fillText(ch === ' ' ? '' : ch, i * GA + GA / 2, r * GA + GA / 2 + 1)); });   // the clip's ramp, pink + bone (no Matrix 0/1)
  const lowc = mkcv(2, 2), lx = lowc.getContext('2d', { willReadFrequently: true });
  const COL = 6;
  function melt(t) {
    const age = clamp01((t - TM) / (T1 - TM - .04)), step = Math.min(Math.floor((TM - .02 - T0) / E4), 5);
    typeFrame(t, step, 1); sx.drawImage(fr, 0, 0);
    mcx.fillStyle = '#000'; mcx.fillRect(0, 0, W, H);
    for (let x = 0; x < W; x += COL) {
      const k = x / COL, hh = hash(k, 11, 5), dy = H * (.05 + 1.5 * (hh * hh + .15)) * age * age * age * 1.35 * (age < .02 ? 0 : 1) + 40 * age * hh;
      if (dy > 0) { mcx.globalAlpha = .9; mcx.drawImage(src, x, H * (.05 + .5 * hash(k, 12, 5)), COL, 2, x, 0, COL, dy + 2); mcx.globalAlpha = 1; }   // the smear streak above the drip
      mcx.drawImage(src, x, 0, COL, H, x, dy, COL, H);
    }
    // ASCII terminal takes over, denser over time
    const am = clamp01((age - .1) / .3);
    if (am > 0) {
      const cs = Math.round(mix(30, 9, clamp01(age * 1.15))), cw = Math.ceil(W / cs), ch = Math.ceil(H / (cs * 1.6));
      lowc.width = cw; lowc.height = ch; lx.drawImage(mc, 0, 0, cw, ch); const px = lx.getImageData(0, 0, cw, ch).data;
      mcx.globalAlpha = clamp01(.15 + 1.5 * am); mcx.fillStyle = '#000'; mcx.fillRect(0, 0, W, H); mcx.globalAlpha = 1;
      const cell = W / cw, chh = H / ch, fl = Math.floor(t * 60 / 3);
      for (let j = 0; j < ch; j++) for (let i = 0; i < cw; i++) {
        const p = (j * cw + i) * 4, l = (px[p] * .3 + px[p + 1] * .59 + px[p + 2] * .11) / 255; if (l < .06) continue;
        const gi = Math.min(RAMP.length - 1, 1 + Math.floor(l * (RAMP.length - 1) + hash(i, j, fl) * .9)), row = (px[p] > px[p + 1] + 30 || hash(i * 3, j, 4) < .3) ? 0 : 1;
        mcx.globalAlpha = 1; mcx.drawImage(atlas, gi * GA, row * GA, GA, GA, i * cell, j * chh, cell, chh);
      }
      mcx.globalAlpha = 1;
    }
    // VHS tears on the hits
    let tear = 0; for (const h of TEARS) { const d = t - h; if (d >= 0 && d < .16) tear = Math.max(tear, Math.exp(-d / .06)); }
    let out = mc; if (tear > .35) out = FX.apply(mc, 'vhs', {}, t, 5) || mc;
    ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); ctx.drawImage(out, 0, 0);
    if (tear > 0) { const nb = 6 + Math.floor(tear * 8), f = Math.floor(t * 60);
      for (let b = 0; b < nb; b++) { const y = Math.floor(hash(b, f, 21) * H), bh = 10 + Math.floor(hash(b, f, 22) * 90 * tear), dx = (hash(b, f, 23) - .5) * W * .5 * tear;
        ctx.drawImage(out, 0, y, W, bh, dx, y, W, bh); ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = .5 * tear; ctx.drawImage(out, 0, y, W, bh, dx + 22 * tear, y, W, bh); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; }
      ctx.globalCompositeOperation = 'screen'; ctx.fillStyle = `rgba(255,62,165,${.18 * tear})`; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over'; }
    if (t > T1 - 3 * FR) { ctx.fillStyle = `rgba(0,0,0,${clamp01((t - (T1 - 3 * FR)) / (3 * FR))})`; ctx.fillRect(0, 0, W, H); }
  }

  // ---- background layer for the hook's end (titleBack 34.74–36.33, stele 36.33–37.86 / 41.59–43.42): the same engraved giant type, plum on near-black,
  // scrolling and breathing slowly; a soft pink glow behind the hero. Tiles are engraved once at init; bg(ta, e, fade) is a pure function of ta.
  const tiles = [];
  for (const w of ['MADK1D', 'КРИПИПАСТЫ']) {
    typeSrc(sx, w, true); const o = FX.apply(src, 'engrave', { dark: 1 }, 0, 11) || src, c = mkcv(W, H), g = c.getContext('2d');
    g.drawImage(o, 0, 0); g.globalCompositeOperation = 'multiply'; g.fillStyle = '#8a2a63'; g.fillRect(0, 0, W, H); tiles.push(c); }
  function bg(ta, e = 0, fade = 1) {
    ctx.save(); ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; ctx.fillStyle = '#060206'; ctx.fillRect(0, 0, W, H);
    const sc = 1.12 + .03 * Math.sin(ta * .9), per = 2 * H * sc, off = ((ta * 55) % per + per) % per, dx = 40 * Math.sin(ta * .7);
    ctx.globalAlpha = (.42 + .15 * e) * fade;
    for (let k = -1; k < 2; k++) for (let i = 0; i < 2; i++) {
      const y = -off + k * per + i * H * sc - H * .06;
      if (y > H || y + H * sc < 0) continue; ctx.drawImage(tiles[(i + 2) % 2], -W * (sc - 1) / 2 + dx, y, W * sc, H * sc); }
    ctx.globalAlpha = 1;
    const g = ctx.createRadialGradient(W / 2, H * .47, 0, W / 2, H * .47, H * .55); g.addColorStop(0, '#ff3ea5'); g.addColorStop(1, 'rgba(255,62,165,0)');
    ctx.globalAlpha = (.2 + .35 * e) * fade; ctx.fillStyle = g; ctx.fillRect(0, 0, W, H); ctx.restore();
  }

  function typo(ta) {
    const t = Math.min(Math.max(ta + FR, T0), T1);
    ctx.save(); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.filter = 'none';
    if (t < TM) strobe(t); else melt(t);
    ctx.restore();
  }
  typo.card = k => { typeFrame(T0, k, 1); const c = mkcv(W, H); c.getContext('2d').drawImage(fr, 0, 0); return { c, rows: ROWS[wordOf(k)] }; };   // engraved full-frame look k as a canvas (flythru.js tunnel)
  typo.bg = bg;
  return typo;
}
