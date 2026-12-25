#include "../common.glsl"
uniform vec2 uRes; uniform sampler2D uU;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uRes, px = 1. / uRes;
  float r = texture(uU, uv + vec2(px.x, 0.)).x, l = texture(uU, uv - vec2(px.x, 0.)).x;
  float t = texture(uU, uv + vec2(0., px.y)).y, b = texture(uU, uv - vec2(0., px.y)).y;
  o = vec4(.5 * (r - l + t - b), 0., 0., 1.);
}
