// Partial projection: the film is a free surface (it may spread into the paper), so only a fraction of the
// divergence is removed — the swirl stays, the plain expansion is allowed.
#include "../common.glsl"
uniform vec2 uRes; uniform sampler2D uU, uP, uA; uniform float uBeta;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uRes, px = 1. / uRes;
  float pc = texture(uP, uv).x;
  float pr = mix(pc, texture(uP, uv + vec2(px.x, 0.)).x, step(.02, texture(uA, uv + vec2(px.x, 0.)).r));
  float pl = mix(pc, texture(uP, uv - vec2(px.x, 0.)).x, step(.02, texture(uA, uv - vec2(px.x, 0.)).r));
  float pt = mix(pc, texture(uP, uv + vec2(0., px.y)).x, step(.02, texture(uA, uv + vec2(0., px.y)).r));
  float pb = mix(pc, texture(uP, uv - vec2(0., px.y)).x, step(.02, texture(uA, uv - vec2(0., px.y)).r));
  vec2 u = texture(uU, uv).xy - uBeta * .5 * vec2(pr - pl, pt - pb);
  o = vec4(u * smoothstep(.012, .09, texture(uA, uv).r), 0., 1.);
}
