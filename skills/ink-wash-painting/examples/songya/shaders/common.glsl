// This painting's constants: the silk, the mist, the moon. Noise from the kit.
#include "kit/noise.glsl"
const vec2 DESIGN = vec2(640., 1120.);
const vec3 SILK = vec3(.89, .82, .69);    // aged silk: warm, darker than paper
const vec3 MIST = vec3(.94, .9, .81);     // mist on old silk: lighter than the silk, still warm
const vec3 MOON = vec3(470., 206., 13.);  // centre, radius (design units): small, as Ma Yuan paints it

// the moon: a disc of the palest silk with a faint glow around it
float moonAt(vec2 p) {
  float r = length(p - MOON.xy);
  return max(1. - smoothstep(MOON.z - 1.5, MOON.z + 1.5, r), .22 * exp(-pow((r - MOON.z) / 26., 2.)) * step(MOON.z, r));
}

// the cloud sea the cliff rises from (lower right, swallowing the cliff's foot), a band of mist at the foot of the
// far peaks, the moon
float mistAt(vec2 p) {
  float tear = fbm(vec2(p.x * .006, p.y * .012) + 4.);
  float slope = p.y - (360. - p.x) * .5;                       // the sea line rises a little toward the cliff
  float sea = smoothstep(820., 1000., slope) * mix(.42, .72, tear);   // not opaque: the cloud lobes under it must show
  float footOfPeaks = smoothstep(640., 720., p.y) * (1. - smoothstep(780., 860., p.y)) * smoothstep(300., 380., p.x) * mix(.55, 1., tear);
  float drift = smoothstep(860., 960., p.y) * smoothstep(.45, .7, fbm(vec2(p.x * .01, p.y * .006) + 2.)) * .5;
  return clamp(max(max(sea, footOfPeaks), max(drift, moonAt(p))), 0., 1.);
}
