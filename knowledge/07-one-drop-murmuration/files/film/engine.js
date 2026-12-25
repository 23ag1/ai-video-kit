"use strict";
// Shared engine for the chapter pages. Every frame is a pure function of t: window.renderAsync(t).
// No CSS animation, no timers. Seeded hash noise only.
const W = 1920, H = 1080;
const cl = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const seg = (x, a, b) => cl((x - a) / (b - a));
const mix = (a, b, t) => a + (b - a) * t;
const sm = (a, b, x) => { const t = seg(x, a, b); return t * t * (3 - 2 * t); };
const outCubic = (t) => 1 - Math.pow(1 - cl(t), 3);
const $ = (id) => document.getElementById(id);

function hash(x, y, s = 0) {
  let h = (Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263) + Math.imul(s | 0, 1442695041)) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}
function vnoise(x, y, s) {
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
  const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  const a = hash(xi, yi, s), b = hash(xi + 1, yi, s), c = hash(xi, yi + 1, s), d = hash(xi + 1, yi + 1, s);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
const fbm = (x, y, s) => (0.5 * vnoise(x, y, s) + 0.25 * vnoise(x * 2, y * 2, s + 7) + 0.125 * vnoise(x * 4, y * 4, s + 13) + 0.0625 * vnoise(x * 8, y * 8, s + 29)) / 0.9375;

// ---- frame sequences captured from the live pages (real time, timestamps in STAMPS) ----
function seqIndex(name, t, loop) {
  const s = STAMPS[name], end = s[s.length - 1];
  if (loop) t = ((t % end) + end) % end; else t = cl(t, 0, end);
  let lo = 0, hi = s.length - 1;
  while (lo < hi) { const m = (lo + hi + 1) >> 1; if (s[m] <= t) lo = m; else hi = m - 1; }
  return lo;
}
const seqSrc = (name, t, loop) => `${SEQDIR}/${name}/f${String(seqIndex(name, t, loop)).padStart(4, "0")}.jpg`;

// ---- typing at a human pace (deterministic per character) ----
function typedLen(str, lt, start, cps = 14, seed = 1) {
  let t = start, n = 0;
  for (let i = 0; i < str.length; i++) {
    const jitter = 0.6 + 0.9 * hash(i, str.length, seed);
    t += (1 / cps) * jitter * (str[i] === " " ? 0.8 : 1);
    if (t > lt) break; n = i + 1;
  }
  return n;
}
const typed = (str, lt, start, cps, seed) => str.slice(0, typedLen(str, lt, start, cps, seed));

// ---- image decoding gate: renderAsync waits for every <img> whose src changed ----
const _src = new WeakMap();
function setSrc(img, src) { if (_src.get(img) !== src) { img.src = src; _src.set(img, src); } }
async function settleImages() {
  const imgs = [...document.images].filter((i) => i.getAttribute("src"));
  await Promise.all(imgs.map((i) => (i.complete && i.naturalWidth ? 0 : new Promise((r) => { i.onload = i.onerror = r; }))));
  await Promise.all(imgs.map((i) => i.decode().catch(() => 0)));
}

// ---- transitions: mask canvases built from the techniques of his own projects ----
// ink: bleed through wet paper (research) · crt: tearing bands (lab) · flock: ASCII birds (23ag.one) · engrave: line hatch (Ornament)
function maskInk(p, seed) {
  const w = 384, h = 216, c = document.createElement("canvas"); c.width = w; c.height = h;
  const g = c.getContext("2d"), im = g.createImageData(w, h), e = document.createElement("canvas"); e.width = w; e.height = h;
  const eg = e.getContext("2d"), ei = eg.createImageData(w, h);
  const th = mix(-0.08, 1.12, p);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
    const v = fbm(x / 70 + seed, y / 70, seed) * 0.8 + 0.2 * (x / w) * 0 + 0.2 * fbm(x / 18, y / 18, seed + 3);
    const d = th - v;                         // >0 revealed
    const a = sm(0, 0.05, d);
    const i = (y * w + x) * 4;
    im.data[i] = im.data[i + 1] = im.data[i + 2] = 255; im.data[i + 3] = Math.round(a * 255);
    const ring = sm(-0.012, 0.01, d) * (1 - sm(0.01, 0.075, d));   // dark pigment where it is still wet
    ei.data[i] = 20; ei.data[i + 1] = 20; ei.data[i + 2] = 19; ei.data[i + 3] = Math.round(ring * 150);
  }
  g.putImageData(im, 0, 0); eg.putImageData(ei, 0, 0);
  return { mask: c, edge: e };
}
function maskCrt(p, seed) {
  const w = 96, h = 540, c = document.createElement("canvas"); c.width = w; c.height = h;
  const g = c.getContext("2d"); g.fillStyle = "#fff";
  const rows = []; let y = 0, k = 0;
  while (y < h) { const bh = 2 + Math.floor(hash(k, seed, 5) * 26); rows.push([y, bh, hash(k, seed, 9), (hash(k, seed, 11) - 0.5)]); y += bh; k++; }
  const noise = [];
  for (const [ry, bh, r, off] of rows) {
    const rp = cl(p * 1.5 - r * 0.5);
    g.globalAlpha = rp > 0.02 ? 1 : 0; g.fillRect(0, ry, w, bh);
    noise.push([ry * 2, bh * 2, rp, off]);
  }
  return { mask: c, rows: noise };
}
function maskFlock(p, seed) {
  const cw = 24, cols = W / cw, rows = Math.ceil(H / cw), c = document.createElement("canvas"); c.width = cols; c.height = rows;
  const g = c.getContext("2d"); const im = g.createImageData(cols, rows), edge = [];
  for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
    const n = hash(x, y, seed) * 0.35 + vnoise(x / 6, y / 6, seed) * 0.4;
    const front = (x / cols) * 0.6 + n;        // flock flies left to right
    const d = p * 1.35 - front;
    const i = (y * cols + x) * 4;
    im.data[i] = im.data[i + 1] = im.data[i + 2] = 255; im.data[i + 3] = d > 0 ? 255 : 0;
    if (d > -0.1 && d < 0.1 && hash(x, y, seed + 3) < 0.5) edge.push([x * cw, y * cw, hash(x, y, seed + 4)]);
  }
  g.putImageData(im, 0, 0);
  return { mask: c, edge, cw };
}
function maskEngrave(p, seed) {
  const w = 960, h = 540, per = 6, c = document.createElement("canvas"); c.width = w; c.height = h;
  const g = c.getContext("2d"); g.fillStyle = "#fff";
  for (let y = 0; y < h; y += per) for (let x = 0; x < w; x += 4) {
    const n = fbm(x / 160 + seed, y / 160, seed);
    const t = cl((p * 1.3 - n * 0.5 - (x / w) * 0.2) * 1.6) * per;
    if (t > 0.2) g.fillRect(x, y, 4, Math.min(per, t + 0.4));
  }
  return { mask: c };
}
async function applyMask(el, canvas) {
  if (!canvas) { el.style.webkitMaskImage = el.style.maskImage = "none"; return; }
  const url = canvas.toDataURL("image/png"), im = new Image(); im.src = url; await im.decode();
  const v = `url(${url})`;
  el.style.webkitMaskImage = v; el.style.maskImage = v; el.style.webkitMaskSize = el.style.maskSize = "100% 100%";
  el.style.webkitMaskRepeat = el.style.maskRepeat = "no-repeat";
}
function drawFx(ctx, kind, m, p, tone) {
  if (!m) return;
  if (kind === "ink") { ctx.imageSmoothingEnabled = true; ctx.drawImage(m.edge, 0, 0, W, H); }
  if (kind === "crt") {
    for (const [y, bh, rp, off] of m.rows) {
      if (rp <= 0.02 || rp >= 0.98) continue;
      const k = 1 - Math.abs(rp - 0.5) * 2;
      ctx.fillStyle = `rgba(236,168,56,${0.2 * k})`; ctx.fillRect(0, y, W, bh);
      for (let i = 0; i < 12; i++) { const x = hash(i, y, 77) * W; ctx.fillStyle = `rgba(255,236,190,${0.32 * k})`; ctx.fillRect(x, y, 30 + hash(i, y, 78) * 160, Math.max(1, bh * 0.4)); }
    }
    ctx.fillStyle = `rgba(0,0,0,0.15)`; for (let y = 0; y < H; y += 4) ctx.fillRect(0, y, W, 1);
  }
  if (kind === "flock") {
    ctx.font = "700 30px 'SF Mono', Menlo, monospace"; ctx.fillStyle = tone; ctx.textBaseline = "top";
    const glyphs = ["~·~", "/·\\", "-·-", "\\·/"];
    for (const [x, y, r] of m.edge) ctx.fillText(glyphs[Math.floor(r * 4)], x, y);
  }
}

// ---- layers + timeline ----
// scenes: [{id, t0, t1, tr: {kind, d, tone}, update(lt, t)}]
function makeTimeline(scenes) {
  const ctx = $("fx").getContext("2d");
  return async function renderAsync(t) {
    window.__t = t;
    let fxKind = null, fxM = null, fxP = 0, fxTone = "#888";
    const jobs = [];
    scenes.forEach((s, i) => {
      const el = $(s.id), nx = scenes[i + 1];
      const inD = s.tr ? s.tr.d : 0, outD = nx && nx.tr ? nx.tr.d : 0;
      const vis = t >= s.t0 - inD / 2 && t <= s.t1 + outD / 2;
      el.style.display = vis ? "block" : "none";
      if (!vis) return;
      el.style.zIndex = i + 1;
      { const r = s.update && s.update(t - s.t0, t); if (r && r.then) jobs.push(r); }
      const incoming = s.tr && t < s.t0 + inD / 2;
      if (incoming) {
        const p = seg(t, s.t0 - inD / 2, s.t0 + inD / 2), seed = i * 7 + 3;
        const kind = s.tr.kind;
        let m = null;
        if (kind === "ink") m = maskInk(p, seed);
        else if (kind === "crt") m = maskCrt(p, seed);
        else if (kind === "flock") m = maskFlock(p, seed);
        else if (kind === "engrave") m = maskEngrave(p, seed);
        else { const c = document.createElement("canvas"); c.width = c.height = 1; const g = c.getContext("2d"); g.fillStyle = "#fff"; if (p >= 0.5) g.fillRect(0, 0, 1, 1); m = { mask: c }; }
        jobs.push(applyMask(el, m.mask));
        el.style.filter = kind === "crt" ? `brightness(${1 + 0.6 * Math.sin(p * Math.PI)})` : "none";
        fxKind = kind; fxM = m; fxP = p; fxTone = s.tr.tone || "#888";
      } else { jobs.push(applyMask(el, null)); el.style.filter = "none"; }
    });
    ctx.clearRect(0, 0, W, H); drawFx(ctx, fxKind, fxM, fxP, fxTone);
    await Promise.all(jobs);
    await settleImages();
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  };
}
window.ready = async () => { await document.fonts.ready; await Promise.all([...document.fonts].map((f) => f.load().catch(() => 0))); };
