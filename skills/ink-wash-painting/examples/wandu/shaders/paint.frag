// Paint pass (once), from kit modules with this leaf's choices: raw xuan — wet washes pool at their edges as they
// dry (水痕), ink bleeds a little into the fibres, the paper's own fibres and mottle show, warm toward the edges.
#include "common.glsl"
#include "kit/wash.glsl"
#include "kit/ink.glsl"
#include "kit/paper.glsl"
uniform vec2 uRes;
uniform sampler2D uDiffused;
uniform sampler2D uWet;
uniform sampler2D uLines;
uniform sampler2D uDepth;
out vec4 fragColor;

void main() {
  vec2 fc = gl_FragCoord.xy, uv = fc / uRes, px = 1. / uRes;
  float sc = uRes.x / DESIGN.x;
  vec2 dp = fc / sc;
  vec2 p = designPos(fc, uRes, DESIGN);
  float rot = hash(fc) * 6.2832;
  float dep = texture(uDepth, uv).r;

  vec2 wob = handWobble(dp, .03, 1.4, sc, px);
  WashSample w = gatherWash(uDiffused, uWet, uv + wob, uv, px, sc, rot, 1.4, 6.);
  vec3 c = mix(w.c0, w.near, .2 + .3 * smoothstep(.5, 1., dep));
  float lc = lum(c);
  c = edgeDarken(c, w.far, dp, 1.8, .3, .006, .3, .5);            // raw xuan: wet edges pool darker
  c = washHalo(c, lc, w.far, w.farWet, vec3(.95, .94, .93), .3);

  InkSample s = gatherInk(uLines, uv + wob * .3, px, sc, rot, .7, 2.);
  float haze = .55 * smoothstep(.3, .95, dep);
  c = inkBleed(c, s, vec3(.3, .28, .25), .24 * (1. - haze));     // ink creeps into the fibres
  vec4 L = inkVeil(inkFeather(s, .5), MIST, haze * .7, haze * .75);
  L.rgb *= vec3(1., .98, .95);                         // pine-soot ink on paper: neutral, faintly warm
  c = inkOver(c, L, .95);
  // mist also passes in front of the ink of what stands in it
  c = mix(c, MIST, mistAt(p) * smoothstep(.3, .8, dep) * .55);

  c = paperFibres(c, dp, .018, .5, .07);
  c = paperMottle(c, dp, .04);
  c = paperBlotch(c, dp, .05);
  c = paperAge(c, uv, dp, vec3(.92, .86, .74), .35, .2);
  fragColor = vec4(clamp(c, 0., 1.), 1.);
}
