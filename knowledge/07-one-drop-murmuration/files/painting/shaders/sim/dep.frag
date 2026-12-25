// Evaporation and deposition: pigment settles into the fibres, fastest where the film is thin (the drying
// edge: dark rim) and in the paper's grain; when the water is gone everything settles.
#include "../common.glsl"
uniform vec2 uRes; uniform sampler2D uA, uFib;
uniform float uEvap, uDep, uDep1, uTime;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec4 A = texture(uA, uv); float grain = texture(uFib, uv).w;
  float thin = 1. - smoothstep(.0, .35, A.r);
  float ev = uEvap * (.35 + 2.2 * thin);
  float w = max(0., A.r - ev * step(.0005, A.r));
  float rate = (uDep + uDep1 * thin) * (.85 + .3 * grain);
  rate = mix(rate, 1., smoothstep(.02, .0, w) * step(.0005, A.g));
  rate = clamp(rate, 0., .95);
  float dep = A.g * rate;
  float tf = (A.a == 0. && w > .03) ? uTime + .001 : A.a;
  o = vec4(w, A.g - dep, A.b + dep, tf);
}
