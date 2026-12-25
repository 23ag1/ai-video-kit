// This painting's constants: raw xuan paper (生宣), aged a little; the evening mist off the river.
#include "kit/noise.glsl"
const vec2 DESIGN = vec2(640., 1120.);
const vec3 SILK = vec3(.93, .9, .83);     // the ground: raw xuan, warm ivory (named SILK so the shared passes read it)
const vec4 INSCRIPTION = vec4(76., 170., 60., 140.);   // centre and radii of where the inscription is written
const vec3 MIST = vec3(.95, .93, .88);    // the mist: a breath lighter than the paper

// two bands of evening mist: one lying along the foot of the hills behind the village (the hills stand on it), one
// low over the river where the far bank is lost at the left; both torn, never a ruled stripe
float mistAt(vec2 p) {
  float tear = fbm(vec2(p.x * .005, p.y * .012) + 7.);
  float hills = exp(-pow((p.y - 500.) / 42., 2.)) * mix(.3, .85, tear);
  float river = exp(-pow((p.y - 640.) / 46., 2.)) * smoothstep(380., 60., p.x) * mix(.25, .7, tear);
  return clamp(max(hills, river), 0., 1.);
}
