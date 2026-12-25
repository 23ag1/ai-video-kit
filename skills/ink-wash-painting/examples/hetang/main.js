// 荷塘 — an original hanging scroll of a lotus pond in the 写意 manner (Bada Shanren's wet ink, read at full size: Met
// 49143), on raw xuan. Marks painted once into four canvases; the kit runtime runs the scene field (paper + haze), the
// diffusion pass (raw paper: wet marks spread far), the paint pass and a per-frame pass where only a haze drifts.
// ?mode=notan renders only the masses as flat tones (the composition gate); ?s=2 renders sharper for zoom checks.
// The great leaf is painted on a simulated sheet of raw paper (kit/inkpaper.js, scene/inkleaf.js) and laid over the
// layers; ?old paints it with the layered renderer instead (before/after).
import { createRuntime } from '../../kit/runtime.js';
import { recordInkTimes } from '../../kit/brush/inktime.js';
import { loadStrokes } from '../../kit/brush/text.js';
import { makeLayers, DW, DH } from './scene/layers.js';
import { paintScene } from './scene/painting.js';
import { createInkPaper } from '../../kit/inkpaper.js';
import { makeDeposit, clearDeposit } from '../../kit/brush/bristle.js';

// the simulated sheet (kit/inkpaper.js): marks painted as hair-brush events ({ t, paint(dep) }, t in sheet steps)
// are laid into raw paper one by one and left to spread and dry. At most s=2 (it is read up to the canvas).
async function paintSheet(rt, events, s) {
  const size = [Math.round(DW * s), Math.round(DH * s)];
  const sheet = await createInkPaper(rt, { size, design: [DW, DH] });
  const ev = [...events].sort((a, b) => a.t - b.t), END = ev[ev.length - 1].t + 900, dep = makeDeposit(...size, s);
  for (let t = 0, ei = 0; t < END; t++) {
    while (ei < ev.length && ev[ei].t <= t) { clearDeposit(dep); ev[ei++].paint(dep); sheet.inject(dep); }
    sheet.steps(1);
    if (t % 60 === 59) await new Promise(r => setTimeout(r, 0));      // a timer: rAF crawls in a covered window
  }
  const st = sheet.state();
  return { size, tex: { uT2: st[2], uT3: st[3], uPaper: sheet.paper } };
}

async function start() {
  const q = new URLSearchParams(location.search);
  const notan = q.get('mode') === 'notan';
  const fitted = Math.min(innerWidth / DW, innerHeight / DH) * (window.devicePixelRatio || 1);
  const S = Math.min(3, Math.max(1, Number(q.get('s')) || fitted));
  const canvas = document.getElementById('gl');
  canvas.width = Math.round(DW * S); canvas.height = Math.round(DH * S);
  // the inscription is written stroke by stroke from stroke data; the Kai font stays as the fallback without it
  await Promise.all([document.fonts.load('25px "Ma Shan Zheng"', '荷塘清夏'), document.fonts.load('25px "LXGW WenKai TC"', '風定荷猶動鳥閒水自清'), loadStrokes('風定荷猶動鳥閒水自清')]).catch(() => []);
  const c = makeLayers(S);
  // the reveal (painting appearing on blank paper, then the mist starts to drift): ?still skips it, ?t=3 freezes it
  const still = q.has('still') || notan;
  const timeCv = still ? null : recordInkTimes(c.l, c.canvases.ink.width, c.canvases.ink.height, { seed: 31337, dur: .22 });
  paintScene(c, notan);
  if (q.has('debug')) window.__layers = c.canvases;                      // inspection: the raw wash / wet / ink / depth

  const rt = await createRuntime(canvas, { preserveDrawingBuffer: true });
  if (!rt.float) throw new Error('EXT_color_buffer_float is not available');
  const size = [canvas.width, canvas.height];
  const [scene, diffuse, paint, fin, simink] = await Promise.all(
    ['shaders/scene.frag', '../../kit/passes/diffuse.frag', 'shaders/paint.frag', 'shaders/final.frag', 'shaders/simink.frag'].map(rt.program));
  const T = c.canvases, depth = rt.fromCanvas(T.depth);
  const sheet = c.sim ? await paintSheet(rt, c.sim, Math.min(2, S)) : null;
  // one pass of the whole material pipeline for one state of the painting (wash, wetness, ink canvases); the
  // sheet's ink goes on last
  const render = (washCv, wetCv, inkCv, withSheet = true) => {
    const tw = rt.fromCanvas(washCv), twet = rt.fromCanvas(wetCv), ti = rt.fromCanvas(inkCv);
    const col = rt.texture(...size, { type: 'rgba16f' }), wet = rt.texture(...size, { type: 'rgba16f' });
    rt.draw(scene, { to: rt.target([col, wet]), size, tex: { uWash: tw, uWetC: twet, uDepth: depth } });
    // raw xuan: wet ink travels far along the fibres
    const diffused = rt.pingpong(diffuse, col, 32, {
      size, type: 'rgba16f', tex: { uWet: wet },
      u: { uStep: S * .9, uDesignW: DW, uRate: .12, uFibreScale: .022, uCross: .25 },
    });
    const painted = rt.texture(...size);
    rt.draw(paint, { to: rt.target([painted]), size, tex: { uDiffused: diffused, uWet: wet, uLines: notan ? rt.fromCanvas(document.createElement('canvas')) : ti, uDepth: depth } });
    if (!sheet || !withSheet) return rt.mipmap(painted);
    const laid = rt.texture(...size);
    rt.draw(simink, { to: rt.target([laid]), size, tex: { uPainted: painted, ...sheet.tex }, u: { uTone: 2.4, uSimRes: sheet.size } });
    return rt.mipmap(laid);
  };
  const blankCv = (fill) => { const cv = document.createElement('canvas'); cv.width = T.wash.width; cv.height = T.wash.height; if (fill) { const g = cv.getContext('2d'); g.fillStyle = fill; g.fillRect(0, 0, cv.width, cv.height); } return cv; };
  const full = render(T.wash, T.wet, T.ink);
  let blank = full, washes = full, timeI = full;
  if (!still) {
    const empty = blankCv(null);
    blank = render(blankCv('#fff'), blankCv('#000'), empty, false);
    washes = render(c.washesStage || T.wash, T.wet, empty);
    timeI = rt.mipmap(rt.fromCanvas(timeCv));
  }
  // timeline (s): a breath of bare paper, washes bloom, ink follows locally, inscription last, then the mist drifts
  const freeze = parseFloat(q.get('t')), WASH = [.25, 4.5], FX = 7.2;
  const t0 = performance.now();
  const frame = now => {
    const t = Number.isFinite(freeze) ? freeze : (now - t0) / 1000;
    const progress = still ? 9 : Math.max(0, (t - WASH[0]) / WASH[1]), fx = still ? 1 : Math.max(0, Math.min(1, (t - FX) / 2.5));
    rt.draw(fin, { size, tex: { uFull: full, uWashes: washes, uBlank: blank, uTimeI: timeI, uDepth: depth }, u: { uTime: t, uProgress: progress, uFx: fx } });
    requestAnimationFrame(frame);
  };
  requestAnimationFrame(frame);
  window.__ready = true;                                                  // for checks: the sheet has dried
}

start().catch(err => { console.error(err); document.body.textContent = 'Painting failed: ' + err.message; });
