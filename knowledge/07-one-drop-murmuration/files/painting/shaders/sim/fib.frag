#include "../common.glsl"
uniform vec2 uRes; uniform float uScale;
out vec4 o;
void main() {
  vec2 dp = (gl_FragCoord.xy) * uScale;
  vec2 f = fibDir(dp);
  vec2 tA = vec2(f.x * f.x - f.y * f.y, 2. * f.x * f.y), tB = vec2(cos(2. * TH_B), sin(2. * TH_B));
  o = vec4(.58 * tA + .42 * tB, permAt(dp), noise(dp * .11) * .6 + noise(dp * .045 + 3.) * .4);
}
