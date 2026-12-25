// Semi-Lagrangian advection of velocity, water and mobile pigment by the film's own velocity; drag is
// strong in thin film and weaker along the fibres; the flow lives only where the paper is wet.
#include "../common.glsl"
uniform vec2 uRes;
uniform sampler2D uA, uU, uFib;
uniform float uG;
layout(location = 0) out vec4 oA;
layout(location = 1) out vec4 oU;
void main() {
  vec2 fc = gl_FragCoord.xy, uv = fc / uRes, px = 1. / uRes;
  vec4 A0 = texture(uA, uv);
  vec2 u0 = texture(uU, uv).xy;
  vec2 back = uv - u0 * px;
  vec4 Ab = texture(uA, back);
  vec2 ub = texture(uU, back).xy;
  vec4 f = texture(uFib, uv);
  float w = Ab.r;
  float gam = .018 + .11 * (1. - smoothstep(.04, .7, w));
  // fibre frame: split the velocity along / across the local fibre direction (cos2a, sin2a -> a)
  float a = .5 * atan(f.y, f.x);
  vec2 fd = vec2(cos(a), sin(a)), fn = vec2(-fd.y, fd.x);
  float up = dot(ub, fd), un = dot(ub, fn);
  up *= 1. - gam * .6; un *= 1. - gam * 1.5;
  vec2 u1 = (fd * up + fn * un) * smoothstep(.012, .09, w) + vec2(0., -uG) * smoothstep(.1, .5, w);   // the board is tilted a little: wet ink creeps down
  oA = vec4(Ab.r, Ab.g, A0.b, A0.a);
  oU = vec4(u1, 0., 0.);
}
