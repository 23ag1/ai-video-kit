// Bloom, up: 3x3 tent of the coarser level, weighted, added to this level's down image.
uniform sampler2D uSrc, uAdd;
uniform vec2 uTexel, uDst;
uniform float uWt;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uDst;
  #define S(x, y) texture(uSrc, uv + vec2(x, y) * uTexel).rgb
  vec3 c = (S(-1., 1.) + S(1., 1.) + S(-1., -1.) + S(1., -1.)) * 0.0625 + (S(0., 1.) + S(-1., 0.) + S(1., 0.) + S(0., -1.)) * 0.125 + S(0., 0.) * 0.25;
  o = vec4(texture(uAdd, uv).rgb + c * uWt, 1.0);
}
