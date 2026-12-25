// One sheet of paper, shared by the sim, the ink pass and the light. Coordinates: dp = frame pixels, y UP
// (gl_FragCoord of a 1920x1080 target).
// Fibres: two families (a dominant one and a weaker crossing one). A fibre coordinate is a plain rotation of dp by a
// FIXED angle plus a slow warp of the across-coordinate, so fibres curve gently and nothing jitters per pixel
// (a position-dependent rotation angle makes white noise: never use it).
#include "kit/noise.glsl"
#ifndef OD_COMMON
#define OD_COMMON
const vec2 FRAME = vec2(1920., 1080.);
const vec3 PAPER = vec3(.957, .945, .914);
const vec3 INK = vec3(.102, .102, .090);          // #1a1a17
const float TH_A = .22, TH_B = 1.12;
float fibWarp(vec2 dp, float seed) { return 22. * (noise(dp * .0038 + seed) * .7 + noise(dp * .009 + seed * 2.) * .3 - .5) * 2.; }
// fibre frame of family A or B: .x along the fibre, .y across it
vec2 fibQ(vec2 dp, float th, float seed) {
  vec2 t = vec2(cos(th), sin(th));
  return vec2(dot(dp, t), dot(dp, vec2(-t.y, t.x)) + fibWarp(dp, seed));
}
vec2 fibQA(vec2 dp) { return fibQ(dp, TH_A, 1.7); }
vec2 fibQB(vec2 dp) { return fibQ(dp, TH_B, 8.3); }
// unit tangent of family A at dp (perpendicular to the gradient of the across-coordinate)
vec2 fibDir(vec2 dp) {
  float e = 6.;
  float wx = fibWarp(dp + vec2(e, 0.), 1.7) - fibWarp(dp - vec2(e, 0.), 1.7);
  float wy = fibWarp(dp + vec2(0., e), 1.7) - fibWarp(dp - vec2(0., e), 1.7);
  vec2 t = vec2(cos(TH_A), sin(TH_A));
  vec2 g = vec2(-t.y, t.x) + vec2(wx, wy) / (2. * e);
  return normalize(vec2(g.y, -g.x)) * (g.y * t.x - g.x * t.y > 0. ? 1. : -1.);
}
// permeability the sim can resolve (2 px cells): channels ~60 px along the fibre, ~4 px across
float permAt(vec2 dp) {
  vec2 q = fibQA(dp), r = fibQB(dp);
  float ch = smoothstep(.1, .9, noise(vec2(q.x * .012, q.y * .12)) * .6 + noise(vec2(r.x * .012 + 4., r.y * .12)) * .4);
  return .62 + .38 * ch;
}
// micro relief of the sheet, in pixel units. Everything stays below ~0.4 cycles per pixel: long fibres stand
// up (~2.5 px wide, ~50 px long), a few pits, a very soft grain.
float paperH(vec2 dp) {
  vec2 q = fibQA(dp), r = fibQB(dp);
  float fib = pow(1. - abs(2. * noise(vec2(q.x * .016, q.y * .36)) - 1.), 14.);
  float fib2 = pow(1. - abs(2. * noise(vec2(q.x * .028 + 7., q.y * .3)) - 1.), 8.);
  float fib3 = pow(1. - abs(2. * noise(vec2(q.x * .010 + 3., q.y * .15)) - 1.), 6.);
  float fibB = pow(1. - abs(2. * noise(vec2(r.x * .02 + 1., r.y * .33)) - 1.), 14.);
  float grain = noise(dp * .21) * .6 + noise(dp * .09 + 9.) * .4;
  return 1.5 * fib + .9 * fibB + 1.2 * fib3 - .9 * fib2 + .45 * grain;
}
#endif
