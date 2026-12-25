// The sheet's physical properties, once per painting (design space, so they hold at any render scale).
//   r fibre density 0..1 · g height 0..1 (where a dry bristle still touches) · b pin threshold · a capacity
#include "kit/noise.glsl"
#include "kit/paper.glsl"
#include "kit/inkpaper.glsl"
uniform vec2 uRes;
uniform vec2 uDesign;
uniform float uDirScale;   // fibre direction field scale — the same one the visible paper fibres use
uniform float uTheta;      // water a wet neighbour must hold to wet a dry cell (fibres need less)
uniform float uCap;        // water the sheet soaks up per cell
out vec4 o;

float fibres(vec2 p, float seed, float len, float thin, float sharp) {
  vec2 q = fibreFrame(p + seed, uDirScale);
  return pow(1. - abs(2. * noise(vec2(q.x * len + seed, q.y * thin)) - 1.), sharp);
}

void main() {
  vec2 p = designPos(gl_FragCoord.xy, uRes, uDesign);
  // bark fibres at three sizes: long bundles, single fibres, short fine ones
  float f = max(max(fibres(p, 0., .05, 1.3, 10.), fibres(p, 37., .09, 2.6, 14.) * .9), fibres(p, 71., .16, 4.5, 16.) * .75);
  // the felt between them: grain, half of it at the pixel scale (each cell of the sheet is its own)
  float grain = .55 * noise(p * 1.9) + .33 * noise(p * 4.3 + 3.) + .12 * hash(gl_FragCoord.xy);
  float h = clamp(.55 * grain + .5 * f, 0., 1.);
  float theta = uTheta * mix(1.5, .3, f) * (.75 + .5 * noise(p * .7 + 11.));
  float cap = uCap * (.75 + .5 * f) * (.9 + .2 * grain);
  o = vec4(f, h, theta, cap);
}
