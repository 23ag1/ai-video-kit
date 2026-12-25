// The one sheet, lit: paper micro-relief under a raking light that breathes, pigment on top.
// Ink (density D) is the same material in every movement; macro relief (uRelief) raises it later.
#include "common.glsl"
uniform vec2 uRes;
uniform sampler2D uInk;          // r: pigment density, g: wetness (diffused)
uniform float uTime, uLightAng, uLightElev, uInkGain, uWetDark, uMicro, uRim;
out vec4 fragColor;

vec3 inkTone(float D) {
  float a = 1. - exp(-D * uInkGain);
  return mix(vec3(1.), INK / PAPER, a);        // multiplies the paper: darkest = #1a1a17 on this paper
}

void main() {
  vec2 fc = gl_FragCoord.xy, dp = fc, uv = fc / uRes;
  // micro relief -> normal -> raking light
  float h0 = paperH(dp), hx = paperH(dp + vec2(1., 0.)), hy = paperH(dp + vec2(0., 1.));
  vec2 g = vec2(hx - h0, hy - h0);
  vec3 L = normalize(vec3(cos(uLightAng), sin(uLightAng), uLightElev));
  vec3 N = normalize(vec3(-g * .55, 1.));
  float lit = clamp(dot(N, L) / L.z, 0., 2.);
  vec3 paper = PAPER;
  paper *= mix(1., lit, uMicro);
  // broad light: the sheet is brighter on the side the light comes from, never flat
  vec2 c = uv - .5;
  paper *= 1. + .028 * dot(c, vec2(cos(uLightAng), sin(uLightAng))) * 2. + .012 * (fbm(dp * .004) - .5);
  paper *= 1. - .02 * smoothstep(.3, .85, length(c * vec2(1.3, 1.)));
  vec4 I = texture(uInk, uv);
  // pigment pools at the inside of a wash's edge (kit edgeDarken idea): compare with the neighbourhood
  float Df = 0.;
  for (int i = 0; i < 8; i++) { float a = float(i) * .7854 + .3; Df += texture(uInk, uv + vec2(cos(a), sin(a)) * 13. / uRes).r; }
  Df /= 8.;
  float D = I.r + uRim * max(0., I.r - Df) * (1. - smoothstep(.6, 2., I.r));
  D *= 1. + .08 * (1.4 - h0);                      // pigment settles into the pits
  vec3 col = paper * inkTone(D);
  col *= 1. - uWetDark * smoothstep(.0, .5, I.g) * (1. - smoothstep(.2, 1.5, D));
  fragColor = vec4(clamp(col, 0., 1.), 1.);
}
