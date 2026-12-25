// Stills and animation frames: the world on the CPU, then render.js bakes it and draws it.
import { buildWorld, WORLD } from './world.js';
import * as R from './render.js';

const qs = new URLSearchParams(location.search);
const num = (k, d) => (qs.has(k) ? Number(qs.get(k)) : d);

const W = num('w', 1280), H = num('h', 720);
const SPP = num('spp', 2);
const SPPM = num('sppm', Math.max(2, Math.round(SPP / 3)));
// pos: where the camera stands, km; the default is the origin at eye height (CAM_Y in common.glsl)
const CAM = { pos: [num('cx', 0), num('cy', 0.014), num('cz', 0)], yaw: num('yaw', -0.10), pitch: num('pitch', 0.27), fov: (num('fov', 52) * Math.PI) / 180 };
const LOOK = { ev: num('ev', 1.4), bloom: num('bloom', 0.11), ext: num('ext', 1.0) };
const VRES = { ash: num('vres', 180), steam: num('sres', 96) };
const VSPP = num('vspp', Math.max(3, Math.round(SPP / 3)));   // volume samples for the view
const VSPPM = num('vsppm', 2);                                  // and for its reflection
const SAVE = qs.get('save');
const ANIM = qs.has('anim');
const FPS = num('fps', 30), F0 = num('f0', 0), F1 = num('f1', F0 + 1), TIME = num('t', 0);
const VIEW = qs.get('view');   // debug: show 'ash', 'ashm' or 'mir' instead of the image
for (const k of Object.keys(WORLD)) if (qs.has(k)) WORLD[k] = Number(qs.get(k));

const status = msg => { window.__status = msg; document.title = msg; };
const canvas = document.getElementById('c');
canvas.width = W;
canvas.height = H;
R.init(canvas, { tile: num('tile', 256), status });

// One image: the world at time t (null: the still), seed: offsets every sample's noise, fixed: grid frames to keep.
async function frame(S, T, t, seed, fixed) {
  const tc = performance.now();
  const world = buildWorld(WORLD, VRES, t, fixed, CAM.pos);
  window.__world = { blobs: world.blobs.count, segs: world.segs.count, groups: world.groups.length,
                     lights: world.volLights.count, cpu: ((performance.now() - tc) / 1000).toFixed(2) };
  const G = await R.bakeWorld(S, world, t ?? 0, CAM.pos);
  R.clearTargets(T);
  await R.addSamples(S, T, G, CAM, { vspp: VSPP, vsppm: VSPPM, sppm: SPPM, spp: SPP }, { seed, ext: LOOK.ext, steamShade: num('shade', 4) });
  R.freeWorld(G);
  if (VIEW) {
    const show = { ash: [T.ashMain, 1 / VSPP], ashm: [T.ashMir, 1 / VSPPM], mir: [T.mir, 1 / SPPM] }[VIEW];
    R.showTarget(S, show[0], show[1], LOOK.ev);
    return;
  }
  R.present(S, T, LOOK, seed);
}

async function save(name) {
  const blob = await new Promise(res => canvas.toBlob(res, 'image/png'));
  const r = await fetch(`/save?name=${encodeURIComponent(name)}`, { method: 'POST', body: blob });
  if (!r.ok) throw new Error(`save ${name} failed: ${r.status}`);
}

// ?anim renders frames f0..f1-1 at FPS, starting TIME seconds in, saving SAVE_0000.png and on;
// without it, the still.
async function run() {
  const t0 = performance.now();
  const S = await R.setup();
  const T = R.makeTargets(W, H);
  if (!ANIM) {
    await frame(S, T, null, 0, null);
    const secs = ((performance.now() - t0) / 1000).toFixed(1);
    if (VIEW) { status(`view ${VIEW}`); return; }
    if (!SAVE) { status(`done ${secs}s`); return; }
    status(`saving after ${secs}s`);
    await save(SAVE);
    status(`saved ${SAVE} ${secs}s`);
    return;
  }
  const base = buildWorld(WORLD, VRES, 0);             // every frame keeps the grids of the first
  const fixed = { ash: base.vols.ash, steam: base.vols.steam };
  window.__frames = [];
  for (let f = F0; f < F1; f++) {
    const tf = performance.now();
    await frame(S, T, TIME + f / FPS, f * 1013, fixed);
    if (SAVE) await save(`${SAVE}_${String(f).padStart(4, '0')}`);
    window.__frames.push([f, ((performance.now() - tf) / 1000).toFixed(1)]);
    status(`frame ${f} of ${F0}..${F1 - 1}`);
  }
  status(`done ${F1 - F0} frames ${((performance.now() - t0) / 1000).toFixed(1)}s`);
}

run().catch(e => { status(`error: ${e.message}`); console.error(e); });
