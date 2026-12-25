// Shared: constants, uniforms, hashing, noise, blackbody. Units: rs = 1; t in seconds, everything periodic in LOOP.
#define PI 3.14159265359
#define TAU 6.28318530718
#define LOOP 10.0
#define NSTREAM 48

uniform vec2 uRes;
uniform vec3 uCamPos, uCamF, uCamR, uCamU;
uniform float uTanHalf, uTime, uSeed, uJitter, uMaxSteps, uStepK, uOct;
uniform float uRin, uRout, uTemp, uGPow, uDiskGain, uJets, uStreamGain, uStarGain, uSkyGain;
uniform vec3 uStarC, uStarE, uSpot;
uniform float uStarR, uStarAf, uStarAb, uStarGlow, uSpotGain;
uniform vec4 uStream[NSTREAM];   // xyz: polyline point, w: half width
uniform vec4 uStreamB;           // bounding sphere of the stream
uniform vec4 uStreamG[8];        // bounding spheres of 8 runs of 6 segments: the polyline is searched only where a ray is near

uint pcg(uint v) {
  uint s = v * 747796405u + 2891336453u;
  uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
  return (w >> 22u) ^ w;
}
float u01(uint h) { return float(h) * (1.0 / 4294967295.0); }
uint hash3(ivec3 c, uint seed) { return pcg(uint(c.x) + pcg(uint(c.y) + pcg(uint(c.z) + seed))); }

float vnoise(vec3 p) {
  vec3 i = floor(p), f = p - i;
  f = f * f * (3.0 - 2.0 * f);
  ivec3 c = ivec3(i);
  float a = mix(mix(u01(hash3(c, 0u)), u01(hash3(c + ivec3(1, 0, 0), 0u)), f.x),
                mix(u01(hash3(c + ivec3(0, 1, 0), 0u)), u01(hash3(c + ivec3(1, 1, 0), 0u)), f.x), f.y);
  float b = mix(mix(u01(hash3(c + ivec3(0, 0, 1), 0u)), u01(hash3(c + ivec3(1, 0, 1), 0u)), f.x),
                mix(u01(hash3(c + ivec3(0, 1, 1), 0u)), u01(hash3(c + ivec3(1, 1, 1), 0u)), f.x), f.y);
  return mix(a, b, f.z);
}
float fbmg(vec3 p, float oct, float gain) {   // gain: amplitude ratio between octaves
  float s = 0.0, a = 0.5, n = 0.0;
  for (int i = 0; i < 5; i++) {
    if (float(i) >= oct) break;
    s += a * vnoise(p); n += a;
    p = p * 2.03 + 17.1; a *= gain;
  }
  return s / n;
}
float fbm(vec3 p, float oct) { return fbmg(p, oct, 0.5); }

// Two noise layers half a loop apart, each driven by time that wraps at LOOP, cross-faded so the wrap is invisible:
// the result is exactly periodic in LOOP. The mix keeps the contrast of a single layer.
float tA() { return mod(uTime, LOOP); }
float tB() { return mod(uTime + 0.5 * LOOP, LOOP); }
float loopMix(float a, float b) {
  float s = sin(PI * uTime / LOOP), wa = s * s, wb = 1.0 - wa;
  return 0.5 + (wa * (a - 0.5) + wb * (b - 0.5)) / sqrt(wa * wa + wb * wb);
}

// Blackbody chromaticity (Planckian locus fit, Kang et al.) as linear sRGB with luminance 1. Brightness is set by the caller.
vec3 bbChroma(float T) {
  T = clamp(T, 1700.0, 25000.0);
  float t1 = 1.0 / T, t2 = t1 * t1, t3 = t2 * t1;
  float x = T < 4000.0 ? -0.2661239e9 * t3 - 0.2343589e6 * t2 + 0.8776956e3 * t1 + 0.179910
                       : -3.0258469e9 * t3 + 2.1070379e6 * t2 + 0.2226347e3 * t1 + 0.240390;
  float y = T < 2222.0 ? -1.1063814 * x * x * x - 1.34811020 * x * x + 2.18555832 * x - 0.20219683
          : T < 4000.0 ? -0.9549476 * x * x * x - 1.37418593 * x * x + 2.09137015 * x - 0.16748867
                       :  3.0817580 * x * x * x - 5.87338670 * x * x + 3.75112997 * x - 0.37001483;
  float X = x / y, Z = (1.0 - x - y) / y;
  return max(vec3(3.2406 * X - 1.5372 - 0.4986 * Z, -0.9689 * X + 1.8758 + 0.0415 * Z, 0.0557 * X - 0.2040 + 1.0570 * Z), 0.0);
}

float erfa(float x) {   // Abramowitz-Stegun 7.1.26
  float t = 1.0 / (1.0 + 0.3275911 * abs(x));
  float y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * exp(-x * x);
  return x < 0.0 ? -y : y;
}
