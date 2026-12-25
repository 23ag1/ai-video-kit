import { createRuntime } from '../kit/runtime.js';
import { Sim } from './sim.js';
import { eventsAt, drop } from './schedule.js';
import { notanCanvas, filmCanvases, LAYERS } from './ridges.js';
import { buildM1, filmAt } from './m1.js';
import { createBirds } from './birds.js';

const W = 1920, H = 1080;
const API = window.API = {};

async function boot() {
  const canvas = document.getElementById('gl');
  const rt = await createRuntime(canvas, { preserveDrawingBuffer: true });
  if (!rt.float) throw new Error('EXT_color_buffer_float missing');
  const names = { fib: 'sim/fib', src: 'sim/src', adv: 'sim/adv', div: 'sim/div', jac: 'sim/jac', proj: 'sim/proj', wick: 'sim/wick', dep: 'sim/dep', dbg: 'dbg', hpass: 'hpass', relief: 'relief', ink: 'ink', view: 'view' };
  const P = {};
  for (const [k, v] of Object.entries(names)) P[k] = await rt.program(`shaders/${v}.frag`);
  P.diffuse = await rt.program('kit/passes/diffuse.frag');
  const sim = new Sim(rt, P);
  const blank = document.createElement('canvas'); blank.width = 64; blank.height = 36;
  const [f1, f2] = filmCanvases(); sim.setFilm(f1, f2);
  const full = [W, H];
  const blankTex = rt.texture(4, 4, { type: 'rgba8' });
  const inkTex = rt.texture(W, H, { type: 'rgba16f' }), wetTex = rt.texture(W, H, { type: 'rgba16f' });
  const inkFb = rt.target([inkTex, wetTex]);

  // advance the sim to film time t (deterministic: restarts from zero if asked to go back)
  API.simTo = (list, t, film) => {
    if (sim.step_ > Math.round(t * 60) + 1) sim.clear();
    const target = Math.round(t * 60);
    while (sim.step_ < target) sim.step(sim.step_ / 60, { ...eventsAt(list, sim.step_), film: film && film(sim.step_ / 60) });
  };
  API.render = (o = {}) => {
    rt.draw(P.ink, { to: inkFb, size: full, tex: { uA: sim.A[sim.a], uContent: o.content || blankTex }, u: { uFeather: o.feather ?? 9, uStain: o.stain ?? 1, uContentAmt: o.content ? (o.contentAmt ?? 1.3) : 0, uT: o.t ?? 0 } });
    const dif = rt.pingpong(P.diffuse, inkTex, o.diffuse ?? 14, { size: full, type: 'rgba16f', tex: { uWet: wetTex },
      u: { uStep: .8, uDesignW: W, uRate: .1, uFibreScale: .018, uCross: .22 } });
    API.lastInk = rt.mipmap(dif);
    if (o.flat === false) return;
    rt.draw(P.view, { size: full, tex: { uInk: dif }, u: { uTime: o.t ?? 0, uLightAng: o.ang ?? 2.6, uLightElev: o.elev ?? .26, uInkGain: o.gain ?? 1.5, uWetDark: o.wetDark ?? .05, uMicro: o.micro ?? .3, uRim: o.rim ?? 1.5 } });
  };
  API.dbg = (m = 1, z = [0, 0, 1, 1]) => rt.draw(P.dbg, { size: full, tex: { uA: sim.A[sim.a], uU: sim.U[sim.u] }, u: { uMul: [m, 0, 0, 0], uZoom: z } });
  const birds = await createBirds(rt); API.birds = birds;
  const M1P = { sim: { kappa: .12, nWick: 45, pow: .8, evap: .0004, psi: .55, diff: 1.5, dep: .006, dep1: .15, cross: .7, grav: .05 },
    view: { wetDark: .09, feather: 8, diffuse: 8, stain: .15, micro: .07, gain: 1.7, rim: .8 } };
  API.M1P = M1P;
  API.flight = (t, o = {}) => {
    API.m1(10, { sim: M1P.sim, view: { ...M1P.view, ...(o.view || {}) } });
    birds.draw({ t, ...(o.birds || {}) });
    return { steps: sim.step_ };
  };
  // blind emboss: a small chop "23AG" pressed into the paper, lower right, uninked
  const chop = { x: 1740, y: 975, size: 104 };
  const embCanvas = document.createElement('canvas'); embCanvas.width = W; embCanvas.height = H;
  { const g = embCanvas.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, W, H);
    g.filter = 'blur(2.2px)'; g.fillStyle = '#fff'; g.font = `700 ${chop.size}px "Times New Roman", Times, serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText('23AG', chop.x, chop.y); }
  const embTex = rt.fromCanvas(embCanvas);
  const Htex = rt.texture(W, H, { type: 'rgba16f' }), Hfb = rt.target([Htex]);
  rt.gl.bindTexture(rt.gl.TEXTURE_2D, Htex); rt.gl.texParameteri(rt.gl.TEXTURE_2D, rt.gl.TEXTURE_WRAP_S, rt.gl.MIRRORED_REPEAT); rt.gl.texParameteri(rt.gl.TEXTURE_2D, rt.gl.TEXTURE_WRAP_T, rt.gl.MIRRORED_REPEAT);
  API.relief = (o = {}) => {
    const ink = API.lastInk;
    rt.draw(P.hpass, { to: Hfb, size: full, tex: { uInk: ink, uEmb: embTex }, u: { uRelief: o.relief ?? 1, uHamp: o.hamp ?? 80, uEmbDepth: o.embDepth ?? 5, uMicro: o.micro ?? .25 } });
    rt.mipmap(Htex);
    rt.draw(P.relief, { size: full, tex: { uH: Htex, uInk: ink, uEmb: embTex }, u: { uLightAng: o.ang ?? 2.4, uLightElev: o.elev ?? .3, uTilt: o.tilt ?? .12, uAmb: o.amb ?? .6, uInkGain: o.gain ?? 1.7,
      uWetDark: o.wetDark ?? .05, uShadow: o.shadow ?? 1, uAO: o.ao ?? .6, uCavity: o.cavity ?? .5, uGlint: o.glint ?? [-1, 0, 0], uChop: [chop.x - 130, H - chop.y - 70, chop.x + 130, H - chop.y + 70] } });
  };
  API.reliefShot = (o = {}) => {
    API.m1(10, { sim: M1P.sim, view: { ...M1P.view, flat: false } });
    API.relief(o);
    return { steps: sim.step_ };
  };
  API.birdStudy = () => {
    sim.clear(); API.render({ t: 0 });
    birds.draw({ study: 1, pop: [18, 0, 0, 0], t: 0 });
    return {};
  };
  // ---- the eight styleframes -------------------------------------------------------------------------------
  const PATH_HIGH = [[-2.2, -1.15, 9.2], [.8, .45, 13], [15.5, 7.4, 31]];
  const PATH_LOW = [[-6.5, -.1, 6.4], [-.5, .75, 11.5], [13, 3.6, 27]];
  const M1S = { sim: M1P.sim, view: M1P.view };
  API.shots = {
    '01_drop_impact': () => API.m1(1.3, M1S),
    '02_bloom_ridges': () => API.m1(9, M1S),
    '03_ink_birds_lift': () => API.flight(10.6, { birds: { path: PATH_HIGH, pop: [900, 3200, 12, 0], flight: [.42, .7, .5, 1], simpBias: -.25 } }),
    '04_murmuration_over_ridges': () => API.flight(17, { birds: { path: PATH_LOW, pop: [11000, 9000, 14, 0], flight: [1, 1.1, 1, 1] } }),
    '05_relief_raking_A': () => API.reliefShot({ ang: 2.4, elev: .3 }),
    '06_relief_raking_B': () => API.reliefShot({ ang: .45, elev: .26 }),
    '07_blind_emboss': () => API.reliefShot({ ang: 1.2, elev: .34, hamp: 0, relief: 0, embDepth: 3.6, micro: .16, shadow: .6 }),
    '08_emboss_glint': () => API.reliefShot({ ang: 1.2, elev: .34, hamp: 0, relief: 0, embDepth: 3.6, micro: .16, shadow: .6, glint: [.5, 1, 20] }),
  };
  // ---- tests ----------------------------------------------------------------------------------------------
  const heroOnly = () => { const l = []; drop(l, { t: 1.2, x: 960, y: 560, sigma: 13, vol: 90, conc: .15, spray: 11, seed: 7, rs: 14, dur: .22, vr: 520, r0: 10 }); return l; };
  // fluid test: the same drop at four times, final render (crop) and the four fields (water, mobile ink, deposited ink, speed)
  API.fluidFrame = (t, mode, o = {}) => {
    sim.clear(); Object.assign(sim.params, M1P.sim);
    API.simTo(heroOnly(), t);
    if (mode === 'fields') { API.dbg(o.m ?? 1, [.5 - .125 * (o.z ?? 1), .5 - .125 * (o.z ?? 1) * 1, .25 * (o.z ?? 1), .25 * (o.z ?? 1) * 1]); return {}; }
    API.render({ t, ...M1P.view });
    return { crop: [960 - 260, 560 - 260, 520, 520, 1.5] };
  };
  // chapter transition: a wet brush of clear water sweeps across the sheet; another scene's density map comes up through it
  const contentCv = document.createElement('canvas'); contentCv.width = W; contentCv.height = H;
  await document.fonts.load('40px JB');
  { const g = contentCv.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, W, H); g.fillStyle = '#000';
    g.font = '400 54px JB'; g.fillText('chapter two', 220, 330);
    g.font = '400 26px JB'; ['a placeholder scene: any texture,', 'rendered as density, can arrive through', 'the same wet paper the first drop used.'].forEach((l, i) => g.fillText(l, 224, 392 + i * 40));
    g.lineWidth = 3; g.strokeStyle = '#000'; for (let i = 0; i < 3; i++) g.strokeRect(1000 + i * 260, 300 + (i % 2) * 40, 220, 300 - (i % 2) * 40);
    g.font = '400 22px JB'; for (let i = 0; i < 3; i++) for (let j = 0; j < 7; j++) g.fillRect(1022 + i * 260, 330 + (i % 2) * 40 + j * 30, 60 + ((i * 7 + j * 13) % 110), 8); }
  const contentTex = rt.mipmap(rt.fromCanvas(contentCv));
  const sweepCv = document.createElement('canvas'); sweepCv.width = W; sweepCv.height = H;
  { const g = sweepCv.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, W, H); g.fillStyle = '#f00'; g.fillRect(0, 160, W, 820); }
  API.transition = (t) => {
    sim.clear(); Object.assign(sim.params, M1P.sim); sim.setFilm(sweepCv, blank);
    const film = tt => ({ level: [.55, 0, 0, 0, 0], sweep: [Math.max(0, (tt - .4) / 3.2) * 1.3, 0, 0, 0, 0], pig: [.03, 0, 0, 0, 0] });
    API.simTo([], t, film);
    API.render({ t, ...M1P.view, content: contentTex, contentAmt: 1.5 });
    const [f1, f2] = filmCanvases(); sim.setFilm(f1, f2);
    return {};
  };
  API.fluidFields = (t) => { sim.clear(); Object.assign(sim.params, M1P.sim); API.simTo(heroOnly(), t); API.dbg(.35, [.22, .22, .56, .56]); return {}; };
  API.png = (crop) => {
    if (!crop) return canvas.toDataURL('image/png');
    const [x, y, w, h, z = 1] = crop, c = document.createElement('canvas'); c.width = w * z; c.height = h * z;
    const g = c.getContext('2d'); g.imageSmoothingEnabled = z < 1; g.drawImage(canvas, x, y, w, h, 0, 0, w * z, h * z); return c.toDataURL('image/png');
  };
  API.sim = sim; API.rt = rt; API.P = P;
  // test: the hero drop
  API.dropTest = (t, o = {}) => {
    const list = []; sim.clear();
    Object.assign(sim.params, o.sim || {});
    drop(list, { t: 1.2, x: 860, y: 600, sigma: 9, vol: 40, conc: 1.2, spray: 14, seed: 7, ...(o.drop || {}) });
    API.simTo(list, t);
    API.render({ t, ...(o.view || {}) });
    return { steps: sim.step_ };
  };
  API.m1 = (t, o = {}) => {
    sim.clear(); Object.assign(sim.params, o.sim || {});
    API.simTo(buildM1(o.score), t, filmAt);
    API.render({ t, ...(o.view || {}) });
    return { steps: sim.step_ };
  };
  API.notan = () => ({ url: notanCanvas().toDataURL('image/png') });
  window.READY = true;
}
boot().catch(e => { console.error(e); window.ERR = String(e); });
