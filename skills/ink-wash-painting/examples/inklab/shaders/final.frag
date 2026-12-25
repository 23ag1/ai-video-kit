// The simulated sheet shown as paper: carbon (loose in moving water, loose in the fibres, fixed) → tone over raw
// xuan. Carbon settles a little more in the hollows of the felt.
#include "kit/noise.glsl"
#include "kit/paper.glsl"
uniform vec2 uRes;
uniform vec2 uDesign;
uniform sampler2D uT2, uT3, uPaper;
uniform float uTone;
out vec4 o;
const vec3 SILK = vec3(.93, .9, .83);
const vec3 INK = vec3(.075, .07, .065);

void main() {
  vec2 p = designPos(gl_FragCoord.xy, uRes, uDesign);
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec4 s2 = texelFetch(uT2, c, 0), s3 = texelFetch(uT3, c, 0), pp = texelFetch(uPaper, c, 0);
  float carbon = s2.b + s3.r + s3.g;
  float wet = clamp((s2.g + s2.a) * .5, 0., 1.);
  vec3 paper = paperFibres(paperMottle(SILK, p, .03), p, .004, .5, .06);
  float T = 1. - exp(-uTone * carbon * (1.08 - .16 * pp.g));
  o = vec4(mix(paper, INK, T) * (1. - .05 * wet), 1.);
}
