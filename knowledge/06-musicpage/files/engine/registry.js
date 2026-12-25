// registry.js — the one contract between the engine, the technique library (tech/) and the importers (importers/).
// Everything is a pure function of time: the same (t, params, seed) must give the same pixels (frame-by-frame render).
//
// Kinds:
//   pass       (src: canvas W×H, t, p, ctx) -> canvas W×H        image treatment: grade, grain, glitch, LUT, imported shader…
//   transition (a: canvas, b: canvas, k: 0..1, t, p, ctx) -> canvas   between two shots; k is the transition progress
//   text       (g: 2d context, words: [{w, t0, t1, hit}], t, p, ctx) -> void   lyric typography drawn over the frame
//   shot       (clip, t, p, ctx) -> canvas                       how a source plate/clip moves: push-in, parallax, whip…
//
// ctx (shared, read-only): { W, H, fx, three, beats, energy(t), mkcv(), ih(a,b,c) hash 0..1, clamp01, mix }
// p: the technique's params merged over its defaults. meta: { tags: ['calm'|'hard'|'glitch'|'print'|…], energy: [lo, hi] }
// so the director can pick techniques that fit a section's energy and never repeat the same one twice in a row.
const REG = { pass: new Map(), transition: new Map(), text: new Map(), shot: new Map() };

export function register(kind, name, fn, defaults = {}, meta = {}) {
  if (!REG[kind]) throw new Error(`unknown kind ${kind}`);
  REG[kind].set(name, { name, fn, defaults, meta });
}
export function get(kind, name) {
  const e = REG[kind]?.get(name);
  if (!e) throw new Error(`no ${kind} "${name}"`);
  return e;
}
export function run(kind, name, args, params, ctx) {
  const e = get(kind, name);
  return e.fn(...args, { ...e.defaults, ...params }, ctx);
}
export function list(kind) { return [...REG[kind].values()]; }
