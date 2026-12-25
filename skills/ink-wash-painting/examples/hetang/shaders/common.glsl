// This painting's constants: raw xuan paper (生宣), aged a little, and the faint haze over the pond's water.
#include "kit/noise.glsl"
const vec2 DESIGN = vec2(640., 1120.);
const vec3 SILK = vec3(.93, .9, .83);     // the ground: raw xuan, warm ivory (named SILK so the shared passes read it)
const vec4 INSCRIPTION = vec4(70., 330., 60., 200.);   // centre and radii of where the inscription is written
const vec3 MIST = vec3(.95, .93, .87);    // the haze over the water: a breath lighter than the paper

// a faint haze low over the water (the pond is the paper itself; no water is painted)
float mistAt(vec2 p) {
  float tear = fbm(vec2(p.x * .006, p.y * .014) + 7.);
  return clamp(smoothstep(980., 1120., p.y) * mix(.15, .45, tear), 0., 1.);
}
