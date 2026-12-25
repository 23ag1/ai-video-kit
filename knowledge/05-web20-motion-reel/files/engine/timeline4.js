// v4 chunk-1 timeline: cuts follow the sung phrases of web20.grid.json; inversions on bar starts; neon only on hits.
// Scene modules expose create(env, info) -> { frame(tl, ctx, t, dur) } so v3 scene modules (gold, badge, open) can be dropped in unchanged.
import * as open from './s_open.js'; import * as thread from './s_thread.js'; import * as pills from './s_pills.js';
import { mkc, rng, MAG, CYAN } from './u4.js';
import { flash } from './ascii_lib.js';
// ASCII flashes: [time, frames, art, colour] — each tied to its moment (no flashes inside the pills screensaver 9.3–10.78)
const FLASHES = [];   // v7: no full-screen ASCII cutaways (they read as cheap clip-art); ASCII stays only inside the picture (OP photo flicker, dithered briefcase)
export async function buildTimeline(env) {
  const { grid, W, H } = env; const P = grid.phrases;
  const STAB = 3.878 - 1 / 60; const plan = [['open', open, 0, STAB], ['load', { create: thread.createLoad }, STAB, P[1].t], ['lock', { create: thread.createLock }, P[1].t, P[2].t], ['pills', pills, P[2].t, 10.845 - 1 / 60], ['late', { create: thread.createLate }, 10.845 - 1 / 60, 15.3, { off: 10.845 - 1 / 60 - P[3].t }]];
  const scenes = []; for (const [id, mod, a, b, extra] of plan) scenes.push({ id, a, b, off: extra?.off || 0, inst: await mod.create(env, { a, b, dur: b - a, beat: env.beat, ...extra }) });
  const sceneAt = (t) => { let s = scenes[0]; for (const sc of scenes) if (sc.a <= t + 1e-9) s = sc; return s; };
  const INV = [[STAB, 1], [9.3 - 1 / 60, 1]];   // inversion frames only on real events: the stab, «Сплю»
  const kicks = env.sync.kicks;
  const hits = [STAB, ...kicks, ...scenes.filter((s) => s.id !== 'lock').map((s) => s.a).filter((x) => x > 0)];   // v14: 6.5 (load→lock) is a seamless page scroll, not an onset — no split/smear there (it blurred the cursor landing on «Я»)   // v2 treatment: RGB split on hits and scene changes
  const decay = (arr, t, rate, win) => { let m = 0; for (const a of arr) { const d = t - a; if (d >= 0 && d < win) m = Math.max(m, Math.exp(-d * rate)); } return m; };
  const A = mkc(W, H), B = mkc(W, H), Cc = mkc(W, H); const vg = (() => { const c = mkc(W, H), x = c.getContext('2d'); const g = x.createRadialGradient(W / 2, H / 2, H * .45, W / 2, H / 2, H * .95); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(0,0,0,.32)'); x.fillStyle = g; x.fillRect(0, 0, W, H); return c; })();
  return { scenes, sceneAt, END: 15.3,
    async render(t, ctx) {
      const sc = sceneAt(t); const f = Math.round(t * 60);
      sc.inst.frame(Math.max(0, t - sc.a) + sc.off, ctx, t, sc.b - sc.a);
      const pk = decay(kicks.concat(scenes.map((s) => s.a)), t, 18, .25);
      if (pk > .02 && !['open', 'load', 'lock', 'late'].includes(sc.id)) { A.getContext('2d').drawImage(ctx.canvas, 0, 0); const z = 1 + .045 * pk; ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-W / 2, -H / 2); ctx.drawImage(A, 0, 0); ctx.restore(); }
      const sm = scenes.reduce((m, s) => { const d = t - s.a; return d >= 0 && d < .13 && s.a > 0 && s.id !== 'lock' ? Math.max(m, 1 - d / .13) : m; }, 0);   // long-exposure smear on cuts (the «мрачные треды» cover language)
      if (sm > .02) { A.getContext('2d').drawImage(ctx.canvas, 0, 0); ctx.save(); ctx.globalAlpha = .2; for (let i = -5; i <= 5; i++) if (i) ctx.drawImage(A, i * sm * 14 * W / 1920, 0); ctx.restore(); }
      const hit = decay(hits, t, 16, .3);
      if (hit > .03 && sc.id !== 'open' && !(sc.id === 'lock' && t > 6.6)) {   // v13: the catalog cut and the snap carry their own impact; no global split inside the lock scene
        A.getContext('2d').drawImage(ctx.canvas, 0, 0); const d = 10 * hit * W / 1920;
        for (const [col, dx, cv] of [[MAG, -d, B], [CYAN, d, Cc]]) { const x = cv.getContext('2d'); x.globalCompositeOperation = 'source-over'; x.drawImage(A, 0, 0); x.globalCompositeOperation = 'multiply'; x.fillStyle = col; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'source-over';
          ctx.save(); ctx.globalCompositeOperation = 'screen'; ctx.globalAlpha = .55 * hit; ctx.drawImage(cv, dx, 0); ctx.restore(); }
      }
      for (const [ft, fn, art, col] of FLASHES) { const df = Math.round((t - ft) * 60); if (df >= 0 && df < fn) { flash(ctx, W, H, art, col, { glow: col }); break; } }
      for (const [bt, bn] of INV) { const df = Math.round((t - bt) * 60); if (df >= 0 && df < bn) { ctx.globalCompositeOperation = 'difference'; ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, W, H); ctx.globalCompositeOperation = 'source-over'; } }
    },
  };
}
