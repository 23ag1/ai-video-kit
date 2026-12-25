// the reel: a timeline driven by the music grid; scenes render into their own 2D canvases, a GL compositor does the cuts
import { createGL, PAL } from './gl.js';
const q = new URLSearchParams(location.search);
export const W = +(q.get('w') || 1920), H = +(q.get('h') || 1080);
export const loadImg = (u) => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error(u)); i.src = u; });
const safe = W / H > 1.2 ? { x: 96, y: 72 } : W === H ? { x: 72, y: 72 } : { x: 80, y: 220 };
const mkCanvas = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; };
async function boot() {
  const out = document.getElementById('out'); out.width = W; out.height = H;
  await Promise.all(["900 100px Archivo", "italic 100px 'Instrument Serif'", "500 20px Archivo"].map(f => document.fonts.load(f, 'Ag0')));
  const gridUrl = q.get('grid') || 'music/edits/1_90.grid.json'; const grid = await (await fetch(gridUrl)).json();
  const audio = await (await fetch(gridUrl.replace('.grid.json', '.env.json'))).json();
  const lowAt = (t) => { const i = Math.max(0, Math.min(audio.low.length - 1, Math.floor(t * 60))); return audio.low[i]; }, rmsAt = (t) => audio.rms[Math.max(0, Math.min(audio.rms.length - 1, Math.floor(t * 60)))];
  const bt = (i) => grid.bar_times[i], beat = 60 / grid.bpm;
  const glc = mkCanvas(); const G = createGL(glc);
  const env = { G, glc, W, H, PAL, safe, loadImg, grid, bt, beat, q, lowAt, rmsAt };
  const { buildTimeline } = await import('./timeline.js');
  const tl = await buildTimeline(env);
  const compC = mkCanvas(); const GC = createGL(compC); env.GC = GC;
  const { createCompositor } = await import('./compositor.js'); const comp = createCompositor(GC, W, H, PAL);
  const ctx = out.getContext('2d');
  window.REEL = { grid, tl, duration: grid.duration };
  window.seek = async (t) => { for (const sc of tl.scenes) if (sc.inst && sc.inst.seek && t >= sc.a - 1e-6 && t < sc.b + 3) sc.inst.seek(t - sc.a); };
  window.renderAt = async (t) => { await tl.render(t, ctx, comp, mkCanvasPool); return true; };
  window.READY = true;
}
const pool = []; const mkCanvasPool = (i) => pool[i] || (pool[i] = mkCanvas());
boot().catch(e => { console.error(e); window.ERR = String(e.stack || e); });
