// Pinning (per step, before the flow): the bounce-back factor kappa of every cell. A wet (or once-wet, still damp)
// cell lets water through with the paper's own resistance; a dry one blocks it fully until a neighbour holds more
// water than the cell's threshold.
#include "kit/inkpaper.glsl"
uniform vec2 uRes;
uniform sampler2D uT2, uT3, uPaper;
uniform vec2 uKWet;        // resistance of wet paper: (bare felt, along a fibre)
out vec4 o;

void main() {
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec4 s2 = texelFetch(uT2, c, 0), s3 = texelFetch(uT3, c, 0), pp = texelFetch(uPaper, c, 0);
  float kw = mix(uKWet.x, uKWet.y, pp.r);
  float k = kw;
  if (s2.g < 1e-4 && s2.a < 1e-4 && s3.b < .05) {
    float m = 0.;
    for (int i = 1; i < 9; i++) { ivec2 n = c + E[i]; if (inb(n, uRes)) m = max(m, texelFetch(uT2, n, 0).g); }
    k = m > pp.b ? kw : 1.;
  }
  o = vec4(k, 0., 0., 1.);
}
