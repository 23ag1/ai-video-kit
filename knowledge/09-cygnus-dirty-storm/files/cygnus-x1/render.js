// Pipeline: trace (HDR sum, additive) -> bloom chain -> present. Targets hold the sum of N samples.
import * as G from './gpu.js';

export const TRACE_FILES = ['common', 'sky', 'disk', 'star', 'stream', 'trace'];
const LEVELS = 6;

export async function setup(defs = '') {
  const [src, down, up, pres] = await Promise.all([G.glsl(TRACE_FILES), G.glsl(['down']), G.glsl(['up']), G.glsl(['present'])]);
  const S = { trace: G.start(src, defs), down: G.start(down), up: G.start(up), present: G.start(pres) };
  S.all = () => [S.trace, S.down, S.up, S.present];
  return S;
}

export function makeTargets(W, H) {
  const T = { W, H, accum: G.target(W, H), down: [], up: [] };
  let w = W, h = H;
  for (let i = 0; i < LEVELS; i++) {
    w = Math.max(2, Math.ceil(w / 2)); h = Math.max(2, Math.ceil(h / 2));
    T.down.push(G.target(w, h));
    if (i < LEVELS - 1) T.up.push(G.target(w, h));
  }
  return T;
}
export function freeTargets(T) { [T.accum, ...T.down, ...T.up].forEach(G.freeTarget); }

export function clear(T) {
  const gl = G.gl;
  gl.bindFramebuffer(gl.FRAMEBUFFER, T.accum.fb);
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT);
}

// Waits for the GPU (a 1-pixel read): the only portable way to time or throttle work.
export function sync(T) {
  const gl = G.gl;
  gl.bindFramebuffer(gl.FRAMEBUFFER, T.accum.fb);
  gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.FLOAT, new Float32Array(4));
}

// One sample into T.accum over the whole frame, or in tiles (so one draw never runs long).
export function drawSample(S, T, tile) {
  const gl = G.gl;
  gl.bindFramebuffer(gl.FRAMEBUFFER, T.accum.fb);
  gl.viewport(0, 0, T.W, T.H);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE);
  if (tile) {
    gl.enable(gl.SCISSOR_TEST);
    for (let y = 0; y < T.H; y += tile) for (let x = 0; x < T.W; x += tile) { gl.scissor(x, y, tile, tile); G.draw(); }
    gl.disable(gl.SCISSOR_TEST);
  } else G.draw();
  gl.disable(gl.BLEND);
}

// U: camera + scene uniforms. seed0: first sample's seed. Yields between samples so the page stays alive.
export async function addSamples(S, T, U, { spp, seed0 = 0, tile = 512, jitter = true, onSample }) {
  G.setU(S.trace, { ...U, uRes: [T.W, T.H], uJitter: jitter ? 1 : 0 });
  for (let s = 0; s < spp; s++) {
    G.gl.uniform1f(S.trace.u('uSeed'), seed0 + s);
    drawSample(S, T, tile);
    sync(T);
    onSample?.(s + 1);
    await G.yieldNow();
  }
}

function pass(P, dst, srcs, o) {
  const gl = G.gl;
  gl.bindFramebuffer(gl.FRAMEBUFFER, dst ? dst.fb : null);
  G.setU(P, o);
  srcs.forEach(([name, tex], i) => { G.bindTex(i, tex); gl.uniform1i(P.u(name), i); });
  G.draw();
}

// Bloom from the mean image, then the display image on the canvas. N: samples summed in T.accum.
export function present(S, T, look, N, W, H, seed = 0) {
  const gl = G.gl;
  gl.disable(gl.BLEND); gl.disable(gl.SCISSOR_TEST);
  let src = T.accum, k = 1 / N;
  T.down.forEach(d => {
    gl.viewport(0, 0, d.w, d.h);
    pass(S.down, d, [['uSrc', src.t]], { uTexel: [1 / src.w, 1 / src.h], uDst: [d.w, d.h], uScale: k });
    src = d; k = 1;
  });
  let coarse = T.down[LEVELS - 1];
  for (let i = LEVELS - 2; i >= 0; i--) {
    const u = T.up[i];
    gl.viewport(0, 0, u.w, u.h);
    pass(S.up, u, [['uSrc', coarse.t], ['uAdd', T.down[i].t]], { uTexel: [1 / coarse.w, 1 / coarse.h], uDst: [u.w, u.h], uWt: look.tail ?? 0.62 });
    coarse = u;
  }
  gl.viewport(0, 0, W, H);
  pass(S.present, null, [['uHdr', T.accum.t], ['uBloom', coarse.t]],
    { uRes: [W, H], uInvN: 1 / N, uEv: look.ev, uBloomK: look.bloom, uGrain: look.grain, uSeed: seed });
}
