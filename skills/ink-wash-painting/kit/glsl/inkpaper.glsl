// Ink in raw paper, simulated (after MoXi, Chu & Tai 2005): water moves as a lattice-Boltzmann fluid (D2Q9) through
// the sheet, a dry fibre stays PINNED (blocks it, full bounce-back) until a wet neighbour holds more water than that
// fibre's threshold, so the front creeps out in hairs along the fibres instead of as a smooth disc; the fibres soak
// up water to their capacity, carbon rides with the moving water a little slower than the water itself and is
// caught in the fibres, and as the fibre dries what it holds is fixed for good.
//   state  T0 = f1..f4 (axis directions)      T1 = f5..f8 (diagonals)
//          T2 = (f0, rho = mobile water, Pm = carbon in the mobile water, A = water held in the fibres)
//          T3 = (Pa = carbon in the fibre's water, still loose; Pd = carbon fixed; damp memory; unused)
//   paper  (fibre density, height for dry bristles, pin threshold, capacity)   — inkpaper-props.frag
#ifndef KIT_INKPAPER
#define KIT_INKPAPER
const ivec2 E[9] = ivec2[9](ivec2(0, 0), ivec2(1, 0), ivec2(0, 1), ivec2(-1, 0), ivec2(0, -1),
                            ivec2(1, 1), ivec2(-1, 1), ivec2(-1, -1), ivec2(1, -1));
const int OPP[9] = int[9](0, 3, 4, 1, 2, 7, 8, 5, 6);
const float WT[9] = float[9](4. / 9., 1. / 9., 1. / 9., 1. / 9., 1. / 9., 1. / 36., 1. / 36., 1. / 36., 1. / 36.);
bool inb(ivec2 c, vec2 res) { return c.x >= 0 && c.y >= 0 && c.x < int(res.x) && c.y < int(res.y); }
float fOf(vec4 a, vec4 b, int i) { return i <= 4 ? a[i - 1] : b[i - 5]; }
#endif
