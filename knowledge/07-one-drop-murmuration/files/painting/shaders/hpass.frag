// Height of the sheet (px): the inked landscape rises (macro, from pigment density), the paper has its own fibres
// (micro), and a blind emboss presses into it (uninked). One field, lit once, in relief.frag.
#include "common.glsl"
uniform vec2 uRes;
uniform sampler2D uInk, uEmb;
uniform float uRelief, uHamp, uEmbDepth, uMicro;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uRes, dp = gl_FragCoord.xy;
  // smooth macro height: gaussian-weighted taps of a mid mip (bilinear mips alone make blocks)
  float acc = 0., wsum = 0.;
  for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) {
    vec2 o = vec2(float(i), float(j)) * 7.;
    float w = exp(-dot(o, o) / (2. * 11. * 11.));
    acc += w * textureLod(uInk, uv + o / uRes, 2.5).r; wsum += w;
  }
  float macro = pow(clamp(acc / wsum / 1.3, 0., 1.4), .8);
  float crest = clamp(textureLod(uInk, uv, 1.).r / 1.4, 0., 1.);
  float H = uRelief * uHamp * (macro + .08 * crest);
  H += paperH(dp) * uMicro;
  float e = texture(uEmb, uv).r;                            // 0..1 blurred mask of the chop
  H -= uEmbDepth * e;
  o = vec4(H, 0., 0., 1.);
}
