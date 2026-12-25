// 墨 lab: one lotus leaf and one stem painted with the hair brush into the simulated sheet (kit/inkpaper.js), the
// strokes laid in time so wet meets wet. The sheet is stepped a few dozen times a frame, so the ink is seen
// spreading; window.__done is set when it has dried. ?s=2 scale, ?per=60 steps per frame, ?end= last step.
import { createRuntime } from '../../kit/runtime.js';
import { createInkPaper } from '../../kit/inkpaper.js';
import { makeDeposit, clearDeposit } from '../../kit/brush/bristle.js';
import { labEvents } from './scene/lab.js';

const DW = 640, DH = 1120;

async function start() {
  const q = new URLSearchParams(location.search);
  const fitted = Math.min(innerWidth / DW, innerHeight / DH) * (window.devicePixelRatio || 1);
  const S = Math.min(3, Math.max(1, Number(q.get('s')) || Math.min(2, fitted)));
  const canvas = document.getElementById('gl');
  const W = Math.round(DW * S), H = Math.round(DH * S), size = [W, H];
  canvas.width = W; canvas.height = H;
  const rt = await createRuntime(canvas, { preserveDrawingBuffer: true });
  if (!rt.float) throw new Error('EXT_color_buffer_float is not available');
  const ink = await createInkPaper(rt, { size, design: [DW, DH] });
  const fin = await rt.program('shaders/final.frag');
  const events = labEvents(q.get('study')).sort((a, b) => a.t - b.t);
  const END = Number(q.get('end')) || events[events.length - 1].t + 900;
  const PER = Number(q.get('per')) || 30;
  const dep = makeDeposit(W, H, S);
  let t = 0, ei = 0;
  if (q.has('debug')) {
    // __probe(x, y): the sheet's state at a design point — [f0, rho, Pm, A], [Pa, Pd, damp], paper [fibre, h, theta, cap]
    const { gl } = rt, fbOf = new Map();
    const px = (t, X, Y) => { if (!fbOf.has(t)) fbOf.set(t, rt.target([t])); gl.bindFramebuffer(gl.FRAMEBUFFER, fbOf.get(t)); const o = new Float32Array(4); gl.readPixels(X, Y, 1, 1, gl.RGBA, gl.FLOAT, o); return [...o].map(v => +v.toFixed(4)); };
    window.__probe = (x, y) => { const X = Math.round(x * S), Y = Math.round(H - y * S), s = ink.state(); return { t, s2: px(s[2], X, Y), s3: px(s[3], X, Y), paper: px(ink.paper, X, Y) }; };
  }
  const show = () => { const s = ink.state(); rt.draw(fin, { size, tex: { uT2: s[2], uT3: s[3], uPaper: ink.paper }, u: { uTone: 2.4, uDesign: [DW, DH] } }); };
  const frame = () => {
    for (let k = 0; k < PER && t < END; k++) {
      while (ei < events.length && events[ei].t <= t) { clearDeposit(dep); events[ei++].paint(dep); ink.inject(dep); }
      ink.steps(1); t++;
    }
    show();
    window.__t = t;
    // a timer, not requestAnimationFrame: a page in a hidden or covered window gets one animation frame a second
    if (t < END) setTimeout(frame, 0); else window.__done = true;
  };
  setTimeout(frame, 0);
}

start().catch(err => { console.error(err); document.body.textContent = 'Lab failed: ' + err.message; });
