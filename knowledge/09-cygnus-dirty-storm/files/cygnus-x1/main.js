// Stills and animation frames. ?w&h&spp&cam=hero|edge|close&t=  or  ?anim&f0&f1&fps  ; save=name POSTs a PNG to serve.py.
import * as G from './gpu.js';
import * as R from './render.js';
import { P, applyParams, sceneUniforms, cameraUniforms, lookAt, CAMS, LOOP } from './scene.js';

const qs = new URLSearchParams(location.search);
const num = (k, d) => (qs.has(k) ? Number(qs.get(k)) : d);
applyParams(qs);
const W = num('w', 1280), H = num('h', 720), SPP = num('spp', 8), TILE = num('tile', 512);
const SAVE = qs.get('save'), ANIM = qs.has('anim'), DIR = qs.get('dir');
const FPS = num('fps', 30), F0 = num('f0', 0), F1 = num('f1', F0 + 1), T0 = num('t', 0);
const base = CAMS[qs.get('cam') ?? 'hero'];
const pos = [num('cx', base.pos[0]), num('cy', base.pos[1]), num('cz', base.pos[2])];
const target = [num('tx', base.target[0]), num('ty', base.target[1]), num('tz', base.target[2])];
const FOV = num('fov', base.fov);

const status = m => { window.__status = m; document.title = m; };
const canvas = document.getElementById('c');
canvas.width = W; canvas.height = H;

async function save(name) {
  const blob = await new Promise(res => canvas.toBlob(res, 'image/png'));
  const r = await fetch(`/save?name=${encodeURIComponent(name)}${DIR ? `&dir=${DIR}` : ''}`, { method: 'POST', body: blob });
  if (!r.ok) throw new Error(`save ${name}: ${r.status}`);
}

// QA on the finished canvas: dark specks (a pixel far darker than all 8 neighbours, e.g. a NaN sample) and flat white.
function qa() {
  const gl = G.gl, px = new Uint8Array(W * H * 4);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px);
  const L = new Float32Array(W * H);
  let white = 0, sat = 0;
  for (let i = 0; i < W * H; i++) { L[i] = 0.2126 * px[4 * i] + 0.7152 * px[4 * i + 1] + 0.0722 * px[4 * i + 2]; if (px[4 * i] > 250 && px[4 * i + 1] > 250 && px[4 * i + 2] > 250) white++; if (Math.max(px[4 * i], px[4 * i + 1], px[4 * i + 2]) >= 253) sat++; }
  let specks = 0;
  for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
    const i = y * W + x, n = [L[i - 1], L[i + 1], L[i - W], L[i + W], L[i - W - 1], L[i - W + 1], L[i + W - 1], L[i + W + 1]];
    const mean = n.reduce((a, b) => a + b, 0) / 8;
    if (mean > 50 && Math.min(...n) > 0.7 * mean && L[i] < 0.35 * mean) specks++;
  }
  window.__qa = { darkSpecks: specks, whitePct: +(100 * white / (W * H)).toFixed(3), clippedPct: +(100 * sat / (W * H)).toFixed(3) };
}

async function frame(S, T, t, seed) {
  const U = { ...sceneUniforms(t), ...cameraUniforms(pos, lookAt(pos, target), FOV) };
  R.clear(T);
  await R.addSamples(S, T, U, { spp: SPP, seed0: seed, tile: TILE, onSample: n => status(`t=${t.toFixed(2)} ${n}/${SPP}`) });
  R.present(S, T, P, SPP, W, H, seed);
  if (!ANIM) qa();
}

async function run() {
  const t0 = performance.now();
  G.init(canvas);
  const S = await R.setup();
  S.all().forEach(G.finish);
  const T = R.makeTargets(W, H);
  window.__compileMs = performance.now() - t0;
  if (!ANIM) {
    await frame(S, T, T0 % LOOP + Math.floor(T0 / LOOP) * LOOP, 0);
    const secs = ((performance.now() - t0) / 1000).toFixed(1);
    if (SAVE) { await save(SAVE); status(`saved ${SAVE} ${secs}s`); } else status(`done ${secs}s`);
    return;
  }
  for (let f = F0; f < F1; f++) {
    await frame(S, T, T0 + f / FPS, f * 1013);
    if (SAVE) await save(`${SAVE}_${String(f).padStart(4, '0')}`);
    status(`frame ${f} of ${F0}..${F1 - 1}`);
  }
  status(`done ${F1 - F0} frames ${((performance.now() - t0) / 1000).toFixed(1)}s`);
}
run().catch(e => { status(`error: ${e.message}`); console.error(e); });
