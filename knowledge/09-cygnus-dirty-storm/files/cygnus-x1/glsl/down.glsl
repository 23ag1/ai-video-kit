// Bloom, down: 13 taps (Jimenez). uScale is 1/N on the first level (the accumulation holds a sum).
uniform sampler2D uSrc;
uniform vec2 uTexel, uDst;
uniform float uScale;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uDst;
  #define S(x, y) texture(uSrc, uv + vec2(x, y) * uTexel).rgb
  vec3 c = S(0., 0.) * 0.125 + (S(-2., 2.) + S(2., 2.) + S(-2., -2.) + S(2., -2.)) * 0.03125
         + (S(0., 2.) + S(-2., 0.) + S(2., 0.) + S(0., -2.)) * 0.0625 + (S(-1., 1.) + S(1., 1.) + S(-1., -1.) + S(1., -1.)) * 0.125;
  o = vec4(c * uScale, 1.0);
}
