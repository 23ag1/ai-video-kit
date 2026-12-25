// The eruption's GPU pipeline, shared by main.js (stills and animation) and viewer.js (the fly camera): programs, the
// baked volumes, the ash and mirror and scene passes, bloom and tone map.
// A view is { pos: [x, y, z] km, yaw, pitch, fov in radians }. A target set (makeTargets) holds one resolution's
// accumulation buffers and how many samples each has received.
import { viewParts } from './world.js';
import { gl, text, program, target, dataTexture, tex3D, bake3D, bind3D, bind, pass, samples, clearTarget } from './gpu.js';

export { init, onAbort } from './gpu.js';
const px = new Float32Array(4);

// terrainH at one point, for clamping the fly camera to the real ground (the CPU profile lacks the noise and the rocks).
const PROBE = `uniform vec2 uP;
out vec4 fragColor;
void main() { fragColor = vec4(terrainH(uP, 0.0003), 0.0, 0.0, 1.0); }`;

function setCamera(prog, view, w, h) {
  gl.uniform2f(prog.u('uRes'), w, h);
  gl.uniform1f(prog.u('uYaw'), view.yaw);
  gl.uniform1f(prog.u('uPitch'), view.pitch);
  gl.uniform1f(prog.u('uFovY'), view.fov);
  gl.uniform3fv(prog.u('uCamPos'), view.pos);
}

function setWorldUniforms(prog, world) {
  const P = new Float32Array(48), C = new Float32Array(48), R = new Float32Array(16), Sh = new Float32Array(16);
  world.lights.forEach((l, i) => { P.set(l.p, i * 3); C.set(l.c, i * 3); R[i] = l.r2; Sh[i] = l.shadow ? 1 : 0; });
  gl.uniform3fv(prog.u('uLightP[0]'), P);
  gl.uniform3fv(prog.u('uLightC[0]'), C);
  gl.uniform1fv(prog.u('uLightR[0]'), R);
  gl.uniform1fv(prog.u('uLightS[0]'), Sh);
  gl.uniform1i(prog.u('uNL'), world.lights.length);
  const G = new Float32Array(64), GR = new Int32Array(32);
  world.groups.forEach((g, i) => { G.set([...g.c, g.r], i * 4); GR.set([g.start, g.count], i * 2); });
  gl.uniform4fv(prog.u('uGroup[0]'), G);
  gl.uniform2iv(prog.u('uGroupRange[0]'), GR);
  gl.uniform1i(prog.u('uNG'), world.groups.length);
}

// Programs, and the carving noise baked once.
export async function setup() {
  const [common, sky, terrain, shadow, lava, scene, vol, carve, bake, post, ground] = await Promise.all(
    ['common', 'sky', 'terrain', 'shadow', 'lava', 'scene', 'vol', 'carve', 'bake', 'post', 'ground'].map(n => text(`glsl/${n}.glsl`)));
  const head = '#version 300 es\n';
  const dbg = new URLSearchParams(location.search).get('dbg');   // dbg=land: the scene pass paints land white, for masks
  const defs = dbg ? `#define DBG_${dbg.toUpperCase()}\n` : '';
  const S = {
    sceneProg: program(head + defs + common + sky + terrain + shadow + lava + ground + scene),
    volProg: program(head + common + terrain + carve + vol),
    noiseProg: program(`${head}#define NOISE\n${common}${carve}${bake}`),
    lightProg: program(`${head}#define LIGHT\n${common}${carve}${bake}`),
    ambProg: program(`${head}#define AMB\n${common}${carve}${bake}`),
    down: program(`${head}#define DOWN\n${post}`),
    up: program(`${head}#define UP\n${post}`),
    fin: program(`${head}#define FINAL\n${post}`),
    probe: program(head + common + terrain + PROBE),
  };
  gl.bindVertexArray(gl.createVertexArray());
  S.probeT = target(1, 1);
  const NN = 128;
  S.noiseTex = tex3D(gl.RGBA8, [NN, NN, NN], null, null, null, gl.REPEAT);
  gl.useProgram(S.noiseProg.p);
  gl.uniform1f(S.noiseProg.u('uN'), NN);
  await bake3D(S.noiseProg, S.noiseTex, [NN, NN, NN], gl.UNSIGNED_BYTE, 'noise');
  return S;
}

// Accumulation buffers for a W x H view: the ash as seen and as mirrored, the sea's mirror, the image, the bloom chain.
export function makeTargets(W, H) {
  const W2 = Math.ceil(W / 2), H2 = Math.ceil(H / 2);
  const T = { W, H, W2, H2, ashMain: target(W, H), ashMir: target(W2, H2), mir: target(W2, H2), acc: target(W, H), levels: [],
              cnt: { ash: 0, ashm: 0, mir: 0, acc: 0 } };
  for (let w = W >> 1, h = H >> 1; T.levels.length < 7 && w > 4 && h > 4; w >>= 1, h >>= 1) T.levels.push(target(w, h));
  return T;
}

export function freeTargets(T) {
  for (const tg of [T.ashMain, T.ashMir, T.mir, T.acc, ...T.levels]) { gl.deleteTexture(tg.t); gl.deleteFramebuffer(tg.fb); }
}

export function clearTargets(T) {
  [T.ashMain, T.ashMir, T.mir, T.acc].forEach(clearTarget);
  Object.assign(T.cnt, { ash: 0, ashm: 0, mir: 0, acc: 0 });
}

// What each volume's light and sky bake reads: its density, noise and (for the light) the point lights and the camera.
async function bakeVol(S, G, key, prog, dst, label) {
  const V = G.vols[key];
  gl.useProgram(prog.p);
  bind3D(prog, 'uDens', 1, V.dens);
  gl.uniform3fv(prog.u('uMn'), V.mn);
  gl.uniform3fv(prog.u('uSize'), V.size);
  gl.uniform1f(prog.u('uCell'), V.cell);
  gl.uniform1f(prog.u('uDensK'), key === 'steam' ? 0.15 : 1.0);
  gl.uniform1f(prog.u('uSc'), key === 'steam' ? 0.3 : 1.0);
  bind3D(prog, 'uNoise', 8, S.noiseTex);
  if (prog === S.lightProg) {
    bind(prog, 'uLights', 0, G.lightTex);
    gl.uniform1i(prog.u('uNL'), G.world.volLights.count);
    gl.uniform3fv(prog.u('uCamPos'), G.bakeCam);
  }
  await bake3D(prog, dst, V.n, gl.FLOAT, label);
}

// Uploads a built world and bakes the light and sky that reach each voxel. t: animation time (0 for the still).
// cam: where the light bake looks from (its phase function is view-dependent).
export async function bakeWorld(S, world, t, cam) {
  const G = {
    world, time: t, cone: world.cone, bakeCam: [...cam], vols: {},
    blobTex: dataTexture(world.blobs.data, world.blobs.count * 2, 4096),
    segTex: dataTexture(world.segs.data, world.segs.count * 3, 4095),
    lightTex: dataTexture(world.volLights.data, world.volLights.count * 2, 256),
  };
  for (const p of [S.sceneProg, S.volProg, S.lightProg, S.ambProg]) { gl.useProgram(p.p); gl.uniform1f(p.u('uTime'), t); }
  for (const [key, V] of Object.entries(world.vols)) {
    const dens = tex3D(gl.R16F, V.n, gl.RED, gl.FLOAT, V.d, gl.CLAMP_TO_EDGE);
    const light = tex3D(gl.RGBA16F, V.n, null, null, null, gl.CLAMP_TO_EDGE);
    const amb = tex3D(gl.RGBA16F, V.n, null, null, null, gl.CLAMP_TO_EDGE);
    G.vols[key] = { ...V, dens, light, amb };
    await bakeVol(S, G, key, S.lightProg, light, `${key} light`);
    await bakeVol(S, G, key, S.ambProg, amb, `${key} sky`);
  }
  return G;
}

// The light bake again for a camera that has moved; the sky bake and the densities do not depend on it.
export async function bakeLight(S, G, cam) {
  G.bakeCam = [...cam];
  for (const key of Object.keys(G.vols)) await bakeVol(S, G, key, S.lightProg, G.vols[key].light, `${key} light`);
}

// The segments' and the fountain cone's view-dependent parts, for a new camera position.
export function setView(G, cam) {
  const v = viewParts(G.world, cam);
  gl.deleteTexture(G.segTex);
  G.segTex = dataTexture(v.segs.data, v.segs.count * 3, 4095);
  G.cone = v.cone;
}

export function freeWorld(G) {
  for (const tx of [G.blobTex, G.segTex, G.lightTex]) gl.deleteTexture(tx);
  for (const V of Object.values(G.vols)) for (const tx of [V.dens, V.light, V.amb]) gl.deleteTexture(tx);
}

// Adds n = { vspp, vsppm, sppm, spp } samples to the ash, its reflection, the sea's mirror and the view, in that order.
// o.seed offsets the noise, o.s0 continues the sample numbering of an earlier call, o.jitter forces jitter on or off,
// o.ext scales the ash's extinction. False if the viewer stopped it part-way (the buffers are then unusable).
export async function addSamples(S, T, G, view, n, o = {}) {
  const { sceneProg, volProg } = S, { world } = G, c = T.cnt;
  const { seed = 0, s0 = 0, jitter, ext = 1, stepK = 1, steamShade = 4 } = o;

  // ash and steam, as seen and as mirrored
  gl.useProgram(volProg.p);
  gl.uniform1f(volProg.u('uTime'), G.time);
  bind(volProg, 'uBlobs', 0, G.blobTex);
  gl.uniform1i(volProg.u('uCount'), world.blobs.count);
  gl.uniform4fv(volProg.u('uCone'), G.cone);
  gl.uniform1f(volProg.u('uExt'), ext);
  gl.uniform1f(volProg.u('uStepK'), stepK);
  gl.uniform1f(volProg.u('uSteamShade'), steamShade);
  bind3D(volProg, 'uNoise', 8, S.noiseTex);
  [['A', G.vols.ash, 1], ['S', G.vols.steam, 4]].forEach(([k, V, u]) => {
    bind3D(volProg, `uDens${k}`, u, V.dens);
    bind3D(volProg, `uLight${k}`, u + 1, V.light);
    bind3D(volProg, `uAmb${k}`, u + 2, V.amb);
    gl.uniform3fv(volProg.u(`uMn${k}`), V.mn);
    gl.uniform3fv(volProg.u(`uSize${k}`), V.size);
    gl.uniform1f(volProg.u(`uCell${k}`), V.cell);
  });
  setCamera(volProg, view, T.W, T.H);
  gl.uniform1f(volProg.u('uMirror'), 0);
  if (!await samples(volProg, T.ashMain, T.W, T.H, n.vspp, 300 + seed, 'ash', s0, jitter)) return false;
  c.ash += n.vspp;
  setCamera(volProg, view, T.W2, T.H2);
  gl.uniform1f(volProg.u('uMirror'), 1);
  if (!await samples(volProg, T.ashMir, T.W2, T.H2, n.vsppm, 400 + seed, 'ash mirrored', s0, jitter)) return false;
  c.ashm += n.vsppm;

  // what the sea mirrors, at half size
  gl.useProgram(sceneProg.p);
  gl.uniform1f(sceneProg.u('uTime'), G.time);
  setWorldUniforms(sceneProg, world);
  bind(sceneProg, 'uSeg', 2, G.segTex);
  bind3D(sceneProg, 'uDensA', 3, G.vols.ash.dens);       // for the ash column's moon shadow on the ground
  gl.uniform3fv(sceneProg.u('uMnA'), G.vols.ash.mn);
  gl.uniform3fv(sceneProg.u('uSizeA'), G.vols.ash.size);
  setCamera(sceneProg, view, T.W2, T.H2);
  gl.uniform1i(sceneProg.u('uMode'), 1);
  bind(sceneProg, 'uAsh', 0, T.ashMir.t);
  gl.uniform1f(sceneProg.u('uAshScale'), 1 / c.ashm);
  bind(sceneProg, 'uMirror', 1, T.ashMain.t);         // unused in this mode
  gl.uniform1f(sceneProg.u('uMirrorScale'), 1);
  if (!await samples(sceneProg, T.mir, T.W2, T.H2, n.sppm, 100 + seed, 'mirror', s0, jitter)) return false;
  c.mir += n.sppm;

  // the view
  setCamera(sceneProg, view, T.W, T.H);
  gl.uniform1i(sceneProg.u('uMode'), 0);
  bind(sceneProg, 'uAsh', 0, T.ashMain.t);
  gl.uniform1f(sceneProg.u('uAshScale'), 1 / c.ash);
  bind(sceneProg, 'uMirror', 1, T.mir.t);
  gl.uniform1f(sceneProg.u('uMirrorScale'), 1 / c.mir);
  if (!await samples(sceneProg, T.acc, T.W, T.H, n.spp, seed, 'sample', s0, jitter)) return false;
  c.acc += n.spp;
  return true;
}

// Height of the land at (x, z) in km (negative under the sea).
export function groundAt(S, x, z) {
  gl.useProgram(S.probe.p);
  gl.uniform2f(S.probe.u('uP'), x, z);
  gl.bindFramebuffer(gl.FRAMEBUFFER, S.probeT.fb);
  gl.viewport(0, 0, 1, 1);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.FLOAT, px);
  return px[0];
}

// Debug: one buffer of T straight to the canvas.
export function showTarget(S, tg, scale, ev) {
  const { fin } = S;
  gl.useProgram(fin.p);
  bind(fin, 'uSrc', 0, tg.t);
  bind(fin, 'uBloom', 1, tg.t);
  gl.uniform1f(fin.u('uScale'), scale);
  gl.uniform1f(fin.u('uExpo'), ev);
  gl.uniform1f(fin.u('uBloomK'), 0);
  gl.uniform1f(fin.u('uLinear'), 0);
  pass(fin, null, tg.w, tg.h);
}

// Bloom and tone map of the accumulated view to the canvas. T may be smaller than the canvas: it is filtered up.
export function present(S, T, look, seed) {
  const { down, up, fin } = S, { acc, levels } = T, n = T.cnt.acc;
  gl.useProgram(down.p);
  let src = acc;
  levels.forEach((lv, i) => {
    bind(down, 'uSrc', 0, src.t);
    gl.uniform2f(down.u('uTexel'), 1 / src.w, 1 / src.h);
    gl.uniform1f(down.u('uScale'), i === 0 ? 1 / n : 1);
    pass(down, lv.fb, lv.w, lv.h);
    src = lv;
  });
  gl.useProgram(up.p);
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE);
  for (let i = levels.length - 1; i > 0; i--) {
    bind(up, 'uSrc', 0, levels[i].t);
    gl.uniform2f(up.u('uTexel'), 1 / levels[i].w, 1 / levels[i].h);
    pass(up, levels[i - 1].fb, levels[i - 1].w, levels[i - 1].h);
  }
  gl.disable(gl.BLEND);

  const cw = gl.canvas.width, ch = gl.canvas.height;
  gl.useProgram(fin.p);
  bind(fin, 'uSrc', 0, acc.t);
  bind(fin, 'uBloom', 1, levels[0].t);
  gl.uniform1f(fin.u('uScale'), 1 / n);
  gl.uniform1f(fin.u('uExpo'), look.ev);
  gl.uniform1f(fin.u('uBloomK'), look.bloom);
  gl.uniform1f(fin.u('uSeed'), 17 + seed * 0.37);
  gl.uniform1f(fin.u('uLinear'), cw === T.W && ch === T.H ? 0 : 1);
  pass(fin, null, cw, ch);
  gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
}
