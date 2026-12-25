// Ink in raw paper, simulated on the GPU (kit/glsl/inkpaper.glsl explains the model). The painting deposits water and
// carbon with a brush (kit/brush/bristle.js), then lets the sheet do the rest: bleeding, hairy fronts along the
// fibres, merging of wet strokes, backruns, drying. Nothing here decides a look; the parameters are the paper's.
//   const ink = await createInkPaper(rt, { size: [w, h], design: [640, 1120] });
//   ink.inject(deposit); ink.steps(40); ... ink.state() → [T0, T1, T2, T3]; ink.paper
const PASSES = ['inkpaper-props', 'inkpaper-pin', 'inkpaper-step', 'inkpaper-inject'];

export async function createInkPaper(rt, { size, design, kit = '../../kit/', params = {} }) {
  const P = {
    dirScale: .004,   // fibre direction field (match the visible paper fibres)
    theta: .08,       // water a neighbour must hold to wet a dry cell
    cap: 1,           // water the sheet holds per cell
    kWet: [.1, .02],  // resistance of wet paper (felt, along a fibre)
    tau: .65, drag: .95, absorb: .04, catch: 1.8, carry: .55, lift: .04, diffM: .08, diffA: .003, bind: .015,
    margin: 160,      // px of paper round each deposit that the bleed may reach
    evapM: .00015, evapA: .0005, dampKeep: .996,
    ...params,
  };
  const [W, H] = size, { gl } = rt;
  const [props, pin, step, inject] = await Promise.all(PASSES.map(n => rt.program(`${kit}passes/${n}.frag`)));
  const tex = () => rt.texture(W, H, { type: 'rgba32f' });
  const paper = tex();
  rt.draw(props, { to: rt.target([paper]), size, u: { uDesign: design, uDirScale: P.dirScale, uTheta: P.theta, uCap: P.cap } });
  const sets = [0, 1].map(() => { const t = [tex(), tex(), tex(), tex()]; return { t, fb: rt.target(t) }; });
  const kTex = tex(), kFb = rt.target([kTex]), dep = tex();
  // outside the active rects kappa is never computed: start it at 1 (blocked), so nothing leaks out of them
  gl.bindFramebuffer(gl.FRAMEBUFFER, kFb); gl.clearColor(1, 1, 1, 1); gl.clear(gl.COLOR_BUFFER_BIT); gl.clearColor(0, 0, 0, 0);
  let cur = 0;
  const st = () => sets[cur].t;
  const stateTex = () => { const [a, b, c, d] = st(); return { uT0: a, uT1: b, uT2: c, uT3: d }; };
  const flip = () => { cur = 1 - cur; };

  // Only where ink has been is simulated: each deposit's box (grown by `margin` px for the bleed) joins the active
  // rects for good. Outside them both state buffers stay zero, so scissored ping-pong stays consistent.
  const rects = [], margin = P.margin;
  const overlap = (a, b) => a[0] <= b[2] && b[0] <= a[2] && a[1] <= b[3] && b[1] <= a[3];
  function activate(b) {
    let r = [Math.max(0, b[0] - margin), Math.max(0, b[1] - margin), Math.min(W - 1, b[2] + margin), Math.min(H - 1, b[3] + margin)];
    for (let i = rects.length - 1; i >= 0; i--) if (overlap(rects[i], r)) {
      const o = rects.splice(i, 1)[0];
      r = [Math.min(r[0], o[0]), Math.min(r[1], o[1]), Math.max(r[2], o[2]), Math.max(r[3], o[3])];
      i = rects.length;                       // the grown rect may now touch one already passed
    }
    rects.push(r);
  }
  const inRects = fn => {
    gl.enable(gl.SCISSOR_TEST);
    for (const [x0, y0, x1, y1] of rects) { gl.scissor(x0, y0, x1 - x0 + 1, y1 - y0 + 1); fn(); }
    gl.disable(gl.SCISSOR_TEST);
  };
  function injectDeposit(d) {
    if (!d.bbox) return;
    activate(d.bbox);
    gl.bindTexture(gl.TEXTURE_2D, dep);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, W, H, gl.RGBA, gl.FLOAT, d.data);
    inRects(() => rt.draw(inject, { to: sets[1 - cur].fb, size, tex: { ...stateTex(), uDep: dep, uPaper: paper } }));
    flip();
  }
  const stepU = { uTau: P.tau, uDrag: P.drag, uAbsorb: P.absorb, uCatch: P.catch, uCarry: P.carry, uLift: P.lift, uDiffM: P.diffM, uDiffA: P.diffA, uBind: P.bind,
    uEvapM: P.evapM, uEvapA: P.evapA, uDampKeep: P.dampKeep };
  function steps(n) {
    for (let i = 0; i < n; i++) {
      const s = st();
      inRects(() => rt.draw(pin, { to: kFb, size, tex: { uT2: s[2], uT3: s[3], uPaper: paper }, u: { uKWet: P.kWet } }));
      inRects(() => rt.draw(step, { to: sets[1 - cur].fb, size, tex: { ...stateTex(), uK: kTex, uPaper: paper }, u: stepU }));
      flip();
    }
  }
  return { paper, state: st, inject: injectDeposit, steps, params: P, rects };
}
