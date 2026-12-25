// fx.js - WebGL2 image-treatment library (print presets + shader effects) for the madk1d intro engine.
//
//   import { createFX } from '/fx/fx.js';
//   const fx = createFX(1080, 1920);                     // one offscreen WebGL2 canvas, reused for every call
//   ctx.drawImage(fx.apply(img, 'riso', { neg: 1 }, t, seed), 0, 0);
//
// apply(src, name, params={}, t=0, seed=0) -> the fx canvas (HTMLCanvasElement, W x H). Draw it before the next apply().
//  - src: HTMLImageElement | canvas | ImageBitmap | video, ANY size. It is cover-fitted (centre crop) to W x H here,
//    so the caller may pass the raw photo or an already composed W x H canvas (then the fit is 1:1).
//  - Textures: images/bitmaps are uploaded once and cached (WeakMap). Canvases and videos are re-uploaded on every call
//    (their pixels change); pass params.fresh = 1 to force a re-upload of an image too.
//  - Deterministic: same (src pixels, name, params, t, seed) -> same pixels. Hashing is integer based, no Math.random/Date.
//  - Common params: amt (0..1 strength, default 1), neg (1 = inverted tone / negative), dark (print presets with one ink:
//    swap ink/paper colours, keeping the image positive), lc (local contrast, default .7), key (auto-levels median target, .42).
//  - fx.params(name) lists an effect's own params + defaults. Pixel sizes are for a 1080-wide frame and scale with W/1080.
import { VERT, COVER_FS, STATS_FS, HEADER, MAIN_FX, MAIN_PRE } from './common.glsl.js';
import { PRESETS } from './presets.glsl.js';
import { PAR_FS, MELT_FS } from './par.glsl.js';
import { SHADERS } from './shaders.glsl.js';

const EFFECTS = { ...PRESETS, ...SHADERS };
const GLOBAL_DEFAULTS = { amt: 1, neg: 0, dark: 0, lc: 0.7, key: 0.42 };

// 64x64 tiling blue noise by void-and-cluster (Ulichney), seeded + deterministic. Returns Uint8Array of ranks.
function blueNoise(N = 64, sigma = 1.5) {
  let s = 12345; const rand = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  const n = N * N, R = Math.ceil(sigma * 3), kern = [];
  for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) kern.push([dx, dy, Math.exp(-(dx * dx + dy * dy) / (2 * sigma * sigma))]);
  const bits = new Uint8Array(n), en = new Float32Array(n);
  const splat = (i, sgn) => { const x = i % N, y = (i / N) | 0;
    for (const [dx, dy, w] of kern) en[((y + dy + N) % N) * N + ((x + dx + N) % N)] += sgn * w; };
  const set = (i, v) => { bits[i] = v; splat(i, v ? 1 : -1); };
  const extreme = (val, max) => { let bi = -1, bv = max ? -Infinity : Infinity;       // tightest cluster (max energy among 1s) / largest void (min among 0s)
    for (let i = 0; i < n; i++) if (bits[i] === val) { const e = en[i]; if (max ? e > bv : e < bv) { bv = e; bi = i; } } return bi; };
  const init = n / 10 | 0; for (let k = 0; k < init;) { const i = (rand() * n) | 0; if (!bits[i]) { set(i, 1); k++; } }
  for (let it = 0; it < 2000; it++) { const c = extreme(1, true); set(c, 0); const v = extreme(0, false); set(v, 1); if (v === c) break; }
  const rank = new Float32Array(n), ones = bits.reduce((a, b) => a + b, 0), keep = bits.slice();
  for (let r = ones - 1; r >= 0; r--) { const c = extreme(1, true); set(c, 0); rank[c] = r; }
  bits.set(keep); en.fill(0); for (let i = 0; i < n; i++) if (bits[i]) splat(i, 1);
  for (let r = ones; r < n; r++) { const v = extreme(0, false); rank[v] = r; set(v, 1); }
  const out = new Uint8Array(n); for (let i = 0; i < n; i++) out[i] = Math.round(rank[i] / (n - 1) * 255); return out;
}

export function createFX(W, H) {
  const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
  const gl = canvas.getContext('webgl2', { antialias: false, alpha: false, preserveDrawingBuffer: true, premultipliedAlpha: false, powerPreference: 'high-performance' });
  if (!gl) throw new Error('fx: WebGL2 unavailable');
  const S = W / 1080;

  // ---- program cache ----
  const compile = (type, src, label) => { const sh = gl.createShader(type); gl.shaderSource(sh, src); gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(`fx: ${label} shader error\n${gl.getShaderInfoLog(sh)}`); return sh; };
  const vs = compile(gl.VERTEX_SHADER, VERT, 'vertex');
  const link = (fsSrc, label, names) => { const pr = gl.createProgram(); gl.attachShader(pr, vs); gl.attachShader(pr, compile(gl.FRAGMENT_SHADER, fsSrc, label)); gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) throw new Error(`fx: link ${label}\n${gl.getProgramInfoLog(pr)}`);
    const loc = {}; for (const n of names) loc[n] = gl.getUniformLocation(pr, n); return { pr, loc }; };
  const COMMON = ['uBase', 'uTmp', 'uNoise', 'uRes', 'uT', 'uAmt', 'uNeg', 'uDark', 'uS', 'uGam', 'uLC', 'uSeedI', 'uStat'];
  const progs = new Map();
  const getProg = (name, which) => { const key = name + ':' + which; let p = progs.get(key); if (p) return p;
    const e = EFFECTS[name]; if (!e) throw new Error('fx: unknown effect ' + name);
    const decl = e.params.map(([n]) => `uniform float p_${n};`).join('\n');
    const body = which === 'pre' ? e.pre + MAIN_PRE : e.frag + MAIN_FX;
    const src = HEADER + (e.own ? '#define OWN_AMT\n' : '') + decl + '\n' + body;
    p = link(src, name + ':' + which, [...COMMON, ...e.params.map(([n]) => 'p_' + n)]); progs.set(key, p); return p; };
  const coverP = link(COVER_FS, 'cover', ['uSrc', 'uRes', 'uScale']);
  const statsP = link(STATS_FS, 'stats', ['uBase', 'uRes', 'uLod']);
  gl.bindVertexArray(gl.createVertexArray());

  // ---- render targets ----
  const nlev = (w, h) => Math.floor(Math.log2(Math.max(w, h))) + 1;
  const makeRT = (w, h, mip) => { const tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texStorage2D(gl.TEXTURE_2D, mip ? nlev(w, h) : 1, gl.RGBA8, w, h);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    const fbo = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex, 0); return { tex, fbo, w, h, mip }; };
  const base = makeRT(W, H, true), tmp = makeRT(W, H, true);
  const SW = 32, SH = Math.max(8, Math.round(SW * H / W)), small = makeRT(SW, SH, false), smallBuf = new Uint8Array(SW * SH * 4);

  const noiseTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, noiseTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, 64, 64, 0, gl.RED, gl.UNSIGNED_BYTE, blueNoise());
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.REPEAT], [gl.TEXTURE_WRAP_T, gl.REPEAT]]) gl.texParameteri(gl.TEXTURE_2D, k, v);

  // ---- source textures ----
  const srcCache = new WeakMap();
  const srcSize = s => s.naturalWidth ? [s.naturalWidth, s.naturalHeight] : s.videoWidth ? [s.videoWidth, s.videoHeight] : [s.width, s.height];
  const isStatic = s => (typeof HTMLImageElement !== 'undefined' && s instanceof HTMLImageElement) || (typeof ImageBitmap !== 'undefined' && s instanceof ImageBitmap);
  const PAR = { fxParallaxResult: true }; let parRT = null;                   // fx.PAR: pass as `src` to apply() to treat the output of fx.parallax() without a canvas round-trip
  function uploadSrc(src, fresh) {
    if (src === PAR) { if (!parRT) throw new Error('fx: parallax() not run yet'); return { tex: parRT.tex, w: W, h: H }; }
    let e = srcCache.get(src); const st = isStatic(src);
    if (e && st && !fresh) return e;
    const [w, h] = srcSize(src);
    if (!w || !h) throw new Error('fx: source has no size (image not loaded?)');
    if (!e || e.w !== w || e.h !== h) { e = { tex: e ? e.tex : gl.createTexture(), w, h }; srcCache.set(src, e); }
    gl.bindTexture(gl.TEXTURE_2D, e.tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
    const big = st && (w > W * 1.3 || h > H * 1.3);                       // mipmaps only for cached images that get downscaled
    if (big) gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, big ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return e;
  }

  const bindTex = (unit, tex) => { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); };
  const target = (rt, w, h) => { gl.bindFramebuffer(gl.FRAMEBUFFER, rt ? rt.fbo : null); gl.viewport(0, 0, w, h); };
  const mips = rt => { gl.bindTexture(gl.TEXTURE_2D, rt.tex); gl.generateMipmap(gl.TEXTURE_2D); };

  // Auto-levels from a 32xN blurred luma read-back: lo/hi percentiles + median -> gamma so median lands on `key`.
  function levels(key) {
    gl.useProgram(statsP.pr); target(small, SW, SH); bindTex(0, base.tex);
    gl.uniform1i(statsP.loc.uBase, 0); gl.uniform2f(statsP.loc.uRes, SW, SH); gl.uniform1f(statsP.loc.uLod, Math.log2(W / SW));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.readPixels(0, 0, SW, SH, gl.RGBA, gl.UNSIGNED_BYTE, smallBuf);
    const v = new Float32Array(SW * SH); for (let i = 0; i < v.length; i++) v[i] = smallBuf[i * 4] / 255; v.sort();
    const pc = f => v[Math.min(v.length - 1, Math.floor(f * v.length))];
    const lo = pc(0.015); let hi = pc(0.985); if (hi - lo < 0.06) hi = lo + 0.06;
    const med = pc(0.5), mn = Math.min(0.97, Math.max(0.03, (med - lo) / (hi - lo)));
    return { lo, hi, med, gam: Math.min(1.4, Math.max(0.35, Math.log(key) / Math.log(mn))) };
  }

  function setCommon(p, e, P, t, seed, lv) {
    const L = p.loc;
    gl.uniform1i(L.uBase, 0); gl.uniform1i(L.uTmp, 1); gl.uniform1i(L.uNoise, 2);
    gl.uniform2f(L.uRes, W, H); gl.uniform1f(L.uT, t); gl.uniform1f(L.uAmt, P.amt); gl.uniform1f(L.uNeg, P.neg ? 1 : 0); gl.uniform1f(L.uDark, P.dark ? 1 : 0);
    gl.uniform1f(L.uS, S); gl.uniform1f(L.uGam, lv.gam); gl.uniform1f(L.uLC, P.lc);
    gl.uniform1ui(L.uSeedI, (Math.floor(seed) >>> 0) + 1 >>> 0); gl.uniform4f(L.uStat, lv.lo, lv.hi, lv.med, 0);
    for (const [n, def, en] of e.params) { let v = P[n] !== undefined ? P[n] : def; if (en && typeof v === 'string') v = en[v] ?? 0; gl.uniform1f(L['p_' + n], +v); }
  }

  function apply(src, name, params = {}, t = 0, seed = 0) {
    const e = EFFECTS[name]; if (!e) throw new Error('fx: unknown effect ' + name);
    const P = { ...GLOBAL_DEFAULTS, ...e.defs, ...params };
    const se = uploadSrc(src, P.fresh);
    // 1. cover-fit into the mipmapped base target
    gl.useProgram(coverP.pr); target(base, W, H); bindTex(0, se.tex);
    const sa = se.w / se.h, da = W / H;
    gl.uniform1i(coverP.loc.uSrc, 0); gl.uniform2f(coverP.loc.uRes, W, H);
    gl.uniform2f(coverP.loc.uScale, sa > da ? da / sa : 1, sa > da ? 1 : sa / da);
    gl.drawArrays(gl.TRIANGLES, 0, 3); mips(base);
    // 2. auto-levels stats (print presets and a few shaders)
    const lv = e.stats ? levels(P.key) : { lo: 0, hi: 1, med: .5, gam: 1 };
    bindTex(0, base.tex); bindTex(2, noiseTex);
    // 3. optional pre pass (e.g. edge field for the neon glow)
    if (e.pre) { bindTex(1, noiseTex); const pp = getProg(name, 'pre'); gl.useProgram(pp.pr); target(tmp, W, H); setCommon(pp, e, P, t, seed, lv); gl.drawArrays(gl.TRIANGLES, 0, 3); mips(tmp); }
    bindTex(1, tmp.tex);
    // 4. the effect itself, straight onto the output canvas
    const mp = getProg(name, 'main'); gl.useProgram(mp.pr); target(null, W, H); setCommon(mp, e, P, t, seed, lv);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    return canvas;
  }

  // ---- feedback / echo: fx.feedback(canvas, amt, {zoom, dx, dy}) blends the current frame with the previous OUTPUT
  // (trail zooms/shifts a little each frame). Stateful: call once per frame, in order; fx.resetFeedback() at cuts.
  const FB_FS = `#version 300 es
precision highp float; uniform sampler2D uCur, uPrev; uniform vec2 uRes, uShift; uniform float uAmt, uZoom; out vec4 o;
void main(){ vec2 uv = gl_FragCoord.xy/uRes; vec3 cur = texture(uCur, uv).rgb;
  vec3 prev = texture(uPrev, (uv-.5)/uZoom + .5 + uShift).rgb;
  o = vec4(max(cur, prev*uAmt*vec3(1., .97, 1.03)), 1.); }`;
  let fb = null;
  function feedback(src, amt = 0.8, o = {}) {
    if (!fb) fb = { p: link(FB_FS, 'feedback', ['uCur', 'uPrev', 'uRes', 'uAmt', 'uZoom', 'uShift']), cur: makeRT(W, H, false), a: makeRT(W, H, false), b: makeRT(W, H, false), has: false };
    const se = uploadSrc(src, 1), sa = se.w / se.h, da = W / H;
    gl.useProgram(coverP.pr); target(fb.cur, W, H); bindTex(0, se.tex);
    gl.uniform1i(coverP.loc.uSrc, 0); gl.uniform2f(coverP.loc.uRes, W, H); gl.uniform2f(coverP.loc.uScale, sa > da ? da / sa : 1, sa > da ? 1 : sa / da);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.useProgram(fb.p.pr); target(fb.b, W, H); bindTex(0, fb.cur.tex); bindTex(1, fb.has ? fb.a.tex : fb.cur.tex);
    const L = fb.p.loc; gl.uniform1i(L.uCur, 0); gl.uniform1i(L.uPrev, 1); gl.uniform2f(L.uRes, W, H);
    gl.uniform1f(L.uAmt, fb.has ? amt : 0); gl.uniform1f(L.uZoom, o.zoom ?? 1.012); gl.uniform2f(L.uShift, (o.dx ?? 0) / W, (o.dy ?? 0) / H);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.useProgram(coverP.pr); target(null, W, H); bindTex(0, fb.b.tex);             // blit to the output canvas
    gl.uniform2f(coverP.loc.uScale, 1, 1); gl.drawArrays(gl.TRIANGLES, 0, 3);
    [fb.a, fb.b] = [fb.b, fb.a]; fb.has = true; return canvas;
  }
  const resetFeedback = () => { if (fb) fb.has = false; };


  // ---- parallax: fx.parallax(img, depthImg|null, {zoom, panX, panY, ox, oy, focus, lod}) -> fx canvas (also kept in fx.PAR for apply()).
  // Cover-fits `img` (zoom 1 = plain cover fit; panX/panY in -1..1 move the crop window inside the free room), then displaces it by depth:
  // ox/oy = camera shift as a fraction of W between depth 1 (near) and depth 0 (far); the pixel at depth `focus` stays put. depthImg = 8-bit grey,
  // white = near, any size (it is sampled in the same normalised uv as img). null depth -> plain zoom/pan, no displacement.
  let parP = null; const depthCache = new WeakMap();
  function uploadDepth(img) {
    let e = depthCache.get(img); if (e) return e;
    e = { tex: gl.createTexture() }; depthCache.set(img, e); gl.bindTexture(gl.TEXTURE_2D, e.tex); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img); gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return e;
  }
  function parallax(src, depth, o = {}) {
    if (!parP) { parP = link(PAR_FS, 'parallax', ['uSrc', 'uDepth', 'uRes', 'uWin', 'uCen', 'uOff', 'uZoom', 'uFocus', 'uHasD', 'uLod']); parRT = makeRT(W, H, false); }
    gl.activeTexture(gl.TEXTURE0); const se = uploadSrc(src, o.fresh);
    gl.activeTexture(gl.TEXTURE1); const de = depth ? uploadDepth(depth) : null; if (de) gl.bindTexture(gl.TEXTURE_2D, de.tex);
    const sa = se.w / se.h, da = W / H, wx = sa > da ? da / sa : 1, wy = sa > da ? 1 : sa / da, z = o.zoom ?? 1;
    const cx = .5 + (o.panX ?? 0) * (1 - wx / z) / 2, cy = .5 + (o.panY ?? 0) * (1 - wy / z) / 2;
    gl.useProgram(parP.pr); target(parRT, W, H); const L = parP.loc;
    bindTex(0, se.tex); if (de) bindTex(1, de.tex); else bindTex(1, noiseTex);
    gl.uniform1i(L.uSrc, 0); gl.uniform1i(L.uDepth, 1); gl.uniform2f(L.uRes, W, H); gl.uniform2f(L.uWin, wx, wy); gl.uniform2f(L.uCen, cx, cy);
    gl.uniform2f(L.uOff, o.ox ?? 0, (o.oy ?? 0) * W / H); gl.uniform1f(L.uZoom, z); gl.uniform1f(L.uFocus, o.focus ?? .45); gl.uniform1f(L.uHasD, de ? 1 : 0); gl.uniform1f(L.uLod, o.lod ?? 1.2);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.useProgram(coverP.pr); target(null, W, H); bindTex(0, parRT.tex);               // blit to the output canvas
    gl.uniform1i(coverP.loc.uSrc, 0); gl.uniform2f(coverP.loc.uRes, W, H); gl.uniform2f(coverP.loc.uScale, 1, 1); gl.drawArrays(gl.TRIANGLES, 0, 3);
    return canvas;
  }

  // ---- melt: fx.melt(fromCanvas, toCanvas, p, {seed, block, drag}) -> fx canvas. p 0 = from, 1 = to (datamosh-style flow, see par.glsl.js).
  let meltP = null;
  function melt(from, to, p, o = {}) {
    if (!meltP) meltP = link(MELT_FS, 'melt', ['uA', 'uB', 'uRes', 'uP', 'uS', 'uSeed', 'uBlock', 'uDrag']);
    gl.activeTexture(gl.TEXTURE0); const ea = uploadSrc(from, 1); gl.activeTexture(gl.TEXTURE1); const eb = uploadSrc(to, 1);
    gl.useProgram(meltP.pr); target(null, W, H); const L = meltP.loc; bindTex(0, ea.tex); bindTex(1, eb.tex);
    gl.uniform1i(L.uA, 0); gl.uniform1i(L.uB, 1); gl.uniform2f(L.uRes, W, H); gl.uniform1f(L.uP, p); gl.uniform1f(L.uS, S);
    gl.uniform1f(L.uSeed, o.seed ?? 0); gl.uniform1f(L.uBlock, o.block ?? 40); gl.uniform1f(L.uDrag, o.drag ?? 1);
    gl.drawArrays(gl.TRIANGLES, 0, 3); return canvas;
  }

  const params = name => { const e = EFFECTS[name]; return e ? { ...GLOBAL_DEFAULTS, ...e.defs, ...Object.fromEntries(e.params.map(([n, d]) => [n, d])) } : null; };
  const warm = (list = Object.keys(EFFECTS)) => { for (const n of list) { getProg(n, 'main'); if (EFFECTS[n].pre) getProg(n, 'pre'); } };
  return { apply, feedback, resetFeedback, parallax, melt, PAR, params, warm, canvas, names: Object.keys(EFFECTS), presets: Object.keys(PRESETS), shaders: Object.keys(SHADERS), gl };
}
