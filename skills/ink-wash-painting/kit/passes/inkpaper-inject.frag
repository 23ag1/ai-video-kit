// The brush touches the paper: a deposit (r water, g carbon, b water x dryness) is added to the state. A dry
// bristle (b/r near 1) only touches the high fibres, so a running-dry brush leaves the paper's own broken white.
#include "kit/inkpaper.glsl"
uniform vec2 uRes;
uniform sampler2D uT0, uT1, uT2, uT3, uDep, uPaper;
layout(location = 0) out vec4 o0;
layout(location = 1) out vec4 o1;
layout(location = 2) out vec4 o2;
layout(location = 3) out vec4 o3;

void main() {
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec4 a0 = texelFetch(uT0, c, 0), a1 = texelFetch(uT1, c, 0), s2 = texelFetch(uT2, c, 0), s3 = texelFetch(uT3, c, 0);
  vec4 dep = texelFetch(uDep, c, 0);
  float h = texelFetch(uPaper, c, 0).g;
  float d = dep.r > 1e-6 ? clamp(dep.b / dep.r, 0., 1.) : 0.;
  float contact = smoothstep(d - .3, d + .02, h);
  float dw = dep.r * contact, dp = dep.g * contact;
  o0 = a0 + vec4(WT[1], WT[2], WT[3], WT[4]) * dw;
  o1 = a1 + vec4(WT[5], WT[6], WT[7], WT[8]) * dw;
  o2 = vec4(s2.r + WT[0] * dw, s2.g + dw, s2.b + dp, s2.a);
  o3 = s3;
}
