// GPU ink-on-wet-paper simulation. Deterministic: fixed step (1/60 film second), no randomness except the
// hashed paper fields, so state(t) is a pure function of the event schedule.
//   A = (water, mobile pigment, deposited pigment, time first wet)     U = (ux, uy) cells/step
export const SIM_W = 960, SIM_H = 540, SCALE = 2;      // sim cell = 2 frame pixels

export class Sim {
  constructor(rt, P) {
    this.rt = rt; this.P = P;
    const T = (type = 'rgba16f') => rt.texture(SIM_W, SIM_H, { type });
    this.A = [T(), T()]; this.U = [T(), T()]; this.Pr = [T(), T()]; this.Div = T(); this.Fib = T();
    this.fbA = this.A.map(t => rt.target([t])); this.fbU = this.U.map(t => rt.target([t]));
    this.fbAU = [0, 1].map(i => [0, 1].map(j => rt.target([this.A[i], this.U[j]])));
    this.fbP = this.Pr.map(t => rt.target([t])); this.fbDiv = rt.target([this.Div]);
    this.film = null; this.a = 0; this.u = 0; this.step_ = 0;
    this.params = { kappa: .11, cross: .18, psi: .5, pow: 1.1, diff: .6, grav: 0, nWick: 12, nJac: 14, beta: .45, evap: .0009, dep: .006, dep1: .3, rate: .12 };
    rt.draw(P.fib, { to: rt.target([this.Fib]), size: [SIM_W, SIM_H], u: { uScale: SCALE } });
    this.clear();
  }
  clear() {
    const { rt } = this, gl = rt.gl;
    for (const fb of [...this.fbA, ...this.fbU, ...this.fbP]) { gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); }
    this.a = 0; this.u = 0; this.step_ = 0;
  }
  // film: RGBA8 canvas, one water layer per channel (painted by the caller)
  setFilm(canvas, canvas2 = canvas) { this.film = this.rt.fromCanvas(canvas); this.film2 = this.rt.fromCanvas(canvas2); }
  get A_() { return this.A[this.a]; }
  // ev: { drops: [{x,y,sigma,vol,conc}], rings: [{x,y,r,s}], film: {level:[4], sweep:[4]} }  (x,y in frame px, y DOWN)
  step(t, ev = {}) {
    const { rt, P } = this, S = [SIM_W, SIM_H], pr = this.params;
    const drops = (ev.drops || []).slice(0, 8), rings = (ev.rings || []).slice(0, 4);
    const pad = (arr, n) => { const o = new Float32Array(n * 4); arr.forEach((v, i) => o.set(v, i * 4)); return o; };
    const cell = (x, y) => [x / SCALE, SIM_H - y / SCALE];
    const dA = drops.map(d => [...cell(d.x, d.y), d.sigma / SCALE, d.vol]);
    const dB = drops.map(d => [d.conc, d.direct || 0, 0, 0]);
    const rg = rings.map(r => [...cell(r.x, r.y), r.r / SCALE, r.s]);
    const f = ev.film || { level: [0, 0, 0, 0, 0], sweep: [0, 0, 0, 0, 0] };
    const a = this.a, u = this.u, a1 = 1 - a, u1 = 1 - u;
    // 1 sources: (A[a],U[u]) -> (A[a1],U[u1])
    rt.draw(P.src, { to: this.fbAU[a1][u1], size: S, tex: { uA: this.A[a], uU: this.U[u], uFilm: this.film, uFilm2: this.film2 },
      u: { uFL: f.level, uFS: f.sweep, uFP: f.pig || [0, 0, 0, 0, 0], uFilmRate: pr.rate, uDropA: pad(dA, 8), uDropB: pad(dB, 8), uNDrops: drops.length,
        uRing: pad(rg, 4), uNRing: rings.length } });
    // 2 advect: (A[a1],U[u1]) -> (A[a],U[u])
    rt.draw(P.adv, { to: this.fbAU[a][u], size: S, tex: { uA: this.A[a1], uU: this.U[u1], uFib: this.Fib }, u: { uG: pr.grav } });
    // 3 partial projection of U[u] -> U[u1]
    rt.draw(P.div, { to: this.fbDiv, size: S, tex: { uU: this.U[u] } });
    let p = 0;
    for (let i = 0; i < pr.nJac; i++) { rt.draw(P.jac, { to: this.fbP[1 - p], size: S, tex: { uP: this.Pr[p], uDiv: this.Div, uA: this.A[a] } }); p = 1 - p; }
    rt.draw(P.proj, { to: this.fbU[u1], size: S, tex: { uU: this.U[u], uP: this.Pr[p], uA: this.A[a] }, u: { uBeta: pr.beta } });
    // 4 wicking substeps on A (ping-pong), then evaporation + deposition
    let cur = a;
    for (let i = 0; i < pr.nWick; i++) {
      const nx = 1 - cur;
      rt.draw(P.wick, { to: this.fbA[nx], size: S, tex: { uA: this.A[cur], uFib: this.Fib }, u: { uKappa: pr.kappa, uCross: pr.cross, uPsi: pr.psi, uPow: pr.pow, uDiff: pr.diff } });
      cur = nx;
    }
    const nx = 1 - cur;
    rt.draw(P.dep, { to: this.fbA[nx], size: S, tex: { uA: this.A[cur], uFib: this.Fib }, u: { uEvap: pr.evap, uDep: pr.dep, uDep1: pr.dep1, uTime: t } });
    this.a = nx; this.u = u1;
    this.step_++;
  }
}
