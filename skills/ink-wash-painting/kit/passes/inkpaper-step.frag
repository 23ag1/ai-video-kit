// One step of water and carbon in the sheet: stream (with partial bounce-back = the paper's resistance, full at a
// pinned dry cell), carry carbon across the links the water actually crosses, soak water into the fibres, lift
// loose carbon back into moving water (a second wet stroke into a damp one pushes the first one's carbon to its
// front: the backrun), evaporate, fix what a drying fibre holds, then relax toward equilibrium (BGK) for the next
// step. Mass and carbon are conserved exactly by the streaming; only evaporation removes water.
#include "kit/inkpaper.glsl"
uniform vec2 uRes;
uniform sampler2D uT0, uT1, uT2, uT3, uK, uPaper;
uniform float uTau;        // BGK relaxation (>.5)
uniform float uDrag;       // velocity kept per step: the felt slows the water (Darcy-like)
uniform float uAbsorb;     // share of the mobile water a fibre with room soaks up per step
uniform float uCatch;      // carbon caught by the fibres relative to the water they soak (>1: halo paler than core)
uniform float uCarry;      // carbon's speed relative to the water's (<1: it lags)
uniform float uLift;       // loose carbon taken back up by moving water per step
uniform float uDiffM;      // carbon diffusion in the moving water
uniform float uDiffA;      // carbon diffusion in the fibres' water
uniform float uBind;       // share of the loose carbon in a fibre that binds to it per step (glue: it does not wait for drying)
uniform float uEvapM;      // mobile water lost per step
uniform float uEvapA;      // water held in the fibres lost per step (the drying)
uniform float uDampKeep;   // damp memory kept per step
layout(location = 0) out vec4 o0;
layout(location = 1) out vec4 o1;
layout(location = 2) out vec4 o2;
layout(location = 3) out vec4 o3;

void main() {
  ivec2 c = ivec2(gl_FragCoord.xy);
  vec4 a0 = texelFetch(uT0, c, 0), a1 = texelFetch(uT1, c, 0), s2 = texelFetch(uT2, c, 0), s3 = texelFetch(uT3, c, 0);
  vec4 pp = texelFetch(uPaper, c, 0);
  float kx = texelFetch(uK, c, 0).r;
  float rho0 = s2.g, pm = s2.b, ab = s2.a, pa = s3.r, pd = s3.g, damp = s3.b;
  float cx = rho0 > 1e-6 ? pm / rho0 : 0., ca = ab > 1e-6 ? pa / ab : 0.;
  float kN[9];                                   // kappa of each neighbour c + E[i]
  for (int i = 1; i < 9; i++) { ivec2 d = c + E[i]; kN[i] = inb(d, uRes) ? texelFetch(uK, d, 0).r : 1.; }
  float f[9];
  f[0] = s2.r;
  float pin = 0., pout = 0., dm = 0., da = 0.;
  for (int i = 1; i < 9; i++) {
    ivec2 n = c - E[i];
    float fn = 0.;
    if (inb(n, uRes)) {
      fn = i <= 4 ? texelFetch(uT0, n, 0)[i - 1] : texelFetch(uT1, n, 0)[i - 5];
      vec4 t2 = texelFetch(uT2, n, 0);
      float tpa = texelFetch(uT3, n, 0).r;
      float cn = t2.g > 1e-6 ? t2.b / t2.g : 0., can = t2.a > 1e-6 ? tpa / t2.a : 0.;
      pin += (1. - kx) * fn * cn;
      // carbon also spreads by itself between wet neighbours (symmetric, so conserved): in the moving water and,
      // much slower, in the water the fibres hold — the hair streaks of a wet stroke run together
      float wgt = i <= 4 ? 1. : .5;
      dm += wgt * min(rho0, t2.g) * (cn - cx);
      da += wgt * min(ab, t2.a) * (can - ca);
    }
    f[i] = (1. - kx) * fn + kN[OPP[i]] * fOf(a0, a1, OPP[i]);
    pout += (1. - kN[i]) * fOf(a0, a1, i) * cx;
  }
  pm = max(0., pm + uCarry * (pin - pout) + uDiffM * dm);
  pa = max(0., pa + uDiffA * da);
  float rho = 0.;
  for (int i = 0; i < 9; i++) rho += f[i];

  // soak: the fibres take water up to their capacity, and catch carbon with it
  float take = min(rho * uAbsorb, max(0., pp.a - ab));
  if (rho > 1e-6 && take > 0.) {
    float s = (rho - take) / rho;
    for (int i = 0; i < 9; i++) f[i] *= s;
    float pt = min(pm, pm * take / rho * uCatch);
    pm -= pt; pa += pt; rho -= take; ab += take;
  }
  // moving water takes loose carbon back up
  float lift = pa * uLift * clamp(rho / .25, 0., 1.);
  pa -= lift; pm += lift;
  // evaporation; a drying fibre fixes the carbon it holds in proportion to the water it loses
  float em = min(rho, uEvapM);
  if (rho > 1e-6) { float s = (rho - em) / rho; for (int i = 0; i < 9; i++) f[i] *= s; rho -= em; }
  float ea = min(ab, uEvapA);
  float fix = ab > 1e-6 ? pa * ea / ab : pa;
  fix += (pa - fix) * uBind;
  ab -= ea; pa -= fix; pd += fix;
  if (rho < 1e-5) { pa += pm; pm = 0.; rho = 0.; for (int i = 0; i < 9; i++) f[i] = 0.; }
  damp = max(damp * uDampKeep, clamp((ab + rho) / pp.a, 0., 1.));

  // collision (BGK) toward an equilibrium whose velocity the felt has slowed
  vec2 u = vec2(0.);
  if (rho > 1e-6) { for (int i = 1; i < 9; i++) u += f[i] * vec2(E[i]); u = u / rho * uDrag; }
  float ul = length(u); if (ul > .3) u *= .3 / ul;          // lattice-Boltzmann is only stable for slow flow
  float uu = dot(u, u);
  for (int i = 0; i < 9; i++) {
    float eu = dot(vec2(E[i]), u);
    float feq = WT[i] * rho * (1. + 3. * eu + 4.5 * eu * eu - 1.5 * uu);
    f[i] += (feq - f[i]) / uTau;
  }
  o0 = vec4(f[1], f[2], f[3], f[4]);
  o1 = vec4(f[5], f[6], f[7], f[8]);
  o2 = vec4(f[0], rho, pm, ab);
  o3 = vec4(pa, pd, damp, 0.);
}
