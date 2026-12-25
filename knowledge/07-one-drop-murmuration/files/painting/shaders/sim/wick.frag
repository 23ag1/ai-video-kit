// Capillary wicking: water and pigment exchange between the 8 neighbours with fluxes that are antisymmetric
// by construction (mass conserved). Conductance = fibre alignment (tensor averaged between the two cells) x
// permeability x mean wetness^m. Pigment rides the water flux but only a fraction (psi): the water front
// outruns the ink, leaving the damp halo (晕) and piling pigment where the front slows.
#include "../common.glsl"
uniform vec2 uRes; uniform sampler2D uA, uFib;
uniform float uKappa, uCross, uPsi, uPow, uDiff;
out vec4 o;
void main() {
  vec2 uv = gl_FragCoord.xy / uRes, px = 1. / uRes;
  vec4 A = texture(uA, uv); vec4 F = texture(uFib, uv);
  float dw = 0., dc = 0.;
  const vec2 OFF[8] = vec2[8](vec2(1,0), vec2(1,1), vec2(0,1), vec2(-1,1), vec2(-1,0), vec2(-1,-1), vec2(0,-1), vec2(1,-1));
  for (int k = 0; k < 8; k++) {
    vec2 dd = normalize(OFF[k]);
    float wd = (k % 2 == 1) ? .25 : 1.;
    vec2 nuv = uv + OFF[k] * px;
    vec4 B = texture(uA, nuv); vec4 G = texture(uFib, nuv);
    vec2 t2 = .5 * (F.xy + G.xy);
    float c2 = dd.x * dd.x - dd.y * dd.y, s2 = 2. * dd.x * dd.y;
    float al = clamp(.5 + .5 * (c2 * t2.x + s2 * t2.y) / max(length(t2), .35), 0., 1.);
    float cond = mix(uCross, 1., pow(al, 1.5)) * .5 * (F.z + G.z) * wd;
    float wm = min(.5 * (A.r + B.r), 1.);
    float fw = uKappa * cond * pow(wm, uPow) * (B.r - A.r);
    dw += fw;
    float cdon = fw > 0. ? B.g / (B.r + .02) : A.g / (A.r + .02);
    dc += uPsi * fw * cdon;
    float ca = A.g / (A.r + .02), cb = B.g / (B.r + .02);
    dc += uDiff * uKappa * cond * min(wm, .5) * (cb - ca);   // pigment also diffuses through the water
  }
  o = vec4(max(A.r + dw, 0.), max(A.g + dc, 0.), A.b, A.a);
}
