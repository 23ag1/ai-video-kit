#include "../common.glsl"
uniform vec2 uRes; uniform sampler2D uP, uDiv, uA;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uRes, px = 1. / uRes;
  float pc = texture(uP, uv).x;
  vec2 o4[4] = vec2[4](vec2(px.x, 0.), vec2(-px.x, 0.), vec2(0., px.y), vec2(0., -px.y));
  float s = 0.;
  for (int i = 0; i < 4; i++) {
    float wet = step(.02, texture(uA, uv + o4[i]).r);
    s += mix(pc, texture(uP, uv + o4[i]).x, wet);
  }
  o = vec4((s - texture(uDiv, uv).x) * .25, 0., 0., 1.);
}
