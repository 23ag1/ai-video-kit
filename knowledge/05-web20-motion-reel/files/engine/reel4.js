import { createGL, PAL } from '../gl.js';
import { loadAssets, setBriefImage } from './win98.js'; import { loadMet, IMG } from './assets4.js'; import { loadTrex } from './trex_real.js'; import { buildTimeline } from './timeline4.js';
const q = new URLSearchParams(location.search); const W = +(q.get('w') || 1920), H = +(q.get('h') || 1080);
const mk = () => { const c = document.createElement('canvas'); c.width = W; c.height = H; return c; };
(async () => {
  try {
    const out = document.getElementById('out'); out.width = W; out.height = H;
    const af = new FontFace('Arimo', 'url(assets/fonts4/Arimo.ttf)', { weight: '400 700' }); await af.load(); document.fonts.add(af);
    await Promise.all(["400 20px Roboto", "500 20px Roboto", "700 20px Roboto", "700 20px Arimo", "400 11px Arimo"].map((f) => document.fonts.load(f, 'Ag0Аб')));
    await loadAssets(); await loadMet(); await loadTrex(); setBriefImage(IMG.otv);
    const grid = await (await fetch('music/user/web20.grid.json')).json(); const audio = await (await fetch('music/user/web20.v3env.json')).json();
    const sy = await (await fetch('music/user/web20.sync.json')).json(); const LEAD = sy.visual_lead_s ?? .0167;
    const sync = { kicks: sy.kicks_precise.map((k) => k.t - LEAD).filter((t) => t < 15.29), ha: sy.ha_syllables.primary_5, words: sy.words_precise };
    const glc = mk(); const G = createGL(glc); const beat = grid.beat_s;
    const env = { sync, G, glc, W, H, PAL, grid, mk, q, beat, lowAt: (t) => audio.low[Math.floor(t * 60)] ?? 0, rmsAt: (t) => audio.rms[Math.floor(t * 60)] ?? 0 };
    const tl = await buildTimeline(env); const ctx = out.getContext('2d');
    window.TL = tl; window.seek = async () => {}; window.renderAt = async (t) => { await tl.render(t, ctx); return true; };
    window.READY = true;
  } catch (e) { console.error(e); window.ERR = String(e.stack || e); }
})();
