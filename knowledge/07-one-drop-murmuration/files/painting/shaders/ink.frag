// Sim fields -> pigment density and wetness at frame resolution. Each fibre soaks the ink a different distance
// along its own length: the field is sampled at an offset along the local fibre direction that varies from
// fibre to fibre, so every edge turns into hairs that follow the sheet's fibres (then the kit's diffusion softens them).
#include "common.glsl"
uniform vec2 uRes; uniform sampler2D uA, uContent; uniform float uFeather, uStain, uContentAmt, uT;
layout(location = 0) out vec4 oCol;
layout(location = 1) out vec4 oWet;
// cubic B-spline sampling (4 bilinear taps): the sim lives on 2-px cells, this keeps small drops round
vec4 texB(sampler2D t, vec2 uv, vec2 res) {
  vec2 x = uv * res - .5, f = fract(x), i = floor(x);
  vec2 w0 = (1. - f) * (1. - f) * (1. - f) / 6., w1 = (4. - 6. * f * f + 3. * f * f * f) / 6., w2 = (1. + 3. * f + 3. * f * f - 3. * f * f * f) / 6., w3 = f * f * f / 6.;
  vec2 g0 = w0 + w1, g1 = w2 + w3;
  vec2 h0 = (i - 1. + w1 / g0 + .5) / res, h1 = (i + 1. + w3 / g1 + .5) / res;
  return g0.y * (g0.x * texture(t, vec2(h0.x, h0.y)) + g1.x * texture(t, vec2(h1.x, h0.y))) + g1.y * (g0.x * texture(t, vec2(h0.x, h1.y)) + g1.x * texture(t, vec2(h1.x, h1.y)));
}
void main() {
  vec2 dp = gl_FragCoord.xy, uv = dp / uRes;
  vec2 fd = fibDir(dp); vec2 q = fibQA(dp);
  float n1 = noise(vec2(q.x * .004, q.y * .1)), n2 = noise(vec2(q.x * .012 + 5., q.y * .2));
  float L = uFeather * ((n1 * 2. - 1.) * .75 + (n2 * 2. - 1.) * .45);
  vec2 off = fd * L / uRes;
  vec4 A = texB(uA, uv + off, vec2(960., 540.));
  float D = A.b + .55 * A.g;
  // stain: in the pale fringe the pigment sits on individual fibres (long, thin), the dark core is solid
  vec2 r = fibQB(dp);
  float s1 = noise(vec2(q.x * .012, q.y * .2)) * .6 + noise(vec2(r.x * .012 + 2., r.y * .2)) * .4, s2 = noise(vec2(q.x * .006 + 4., q.y * .1)) * .55 + noise(vec2(r.x * .006 + 9., r.y * .1)) * .45;
  float st = smoothstep(.28, .82, s1 * .6 + s2 * .4);
  D *= mix(1., .3 + 1.9 * st, uStain * (1. - smoothstep(.12, 1., D)));
  float w = A.r;
  // chapter transition: another scene's density map arrives through the wet paper. It appears where the sheet
  // has been wet (first-wet time A.a), blurred while it is wet (the ink is still running), sharp once it has dried.
  if (uContentAmt > 0.) {
    float since = uT - A.a;
    float seen = step(.0005, A.a) * smoothstep(0., 1.4, since);
    float lod = 5. * (1. - smoothstep(.2, 3.5, since));
    D += uContentAmt * seen * (1. - textureLod(uContent, uv + off * .4, lod).r);
  }
  oCol = vec4(D, w, 0., 1.);
  oWet = vec4(clamp(max(smoothstep(.0, .12, w) * .9, smoothstep(.0, .05, D) * .5), 0., 1.), 0., 0., 1.);
}
