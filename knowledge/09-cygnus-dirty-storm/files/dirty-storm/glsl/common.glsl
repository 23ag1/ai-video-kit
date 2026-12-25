// Shared constants, hashing and noise. Units: kilometres; sea level is y = 0; the default camera stands above x = z = 0.
precision highp float;
precision highp int;

const float PI = 3.14159265359;

// The moon is behind the camera, to the right: three-quarter light that models the ash.
const vec3 MOON = normalize(vec3(0.72, 0.42, -0.56));
const vec3 MOON_IRR = vec3(0.175, 0.215, 0.320);
const vec3 SKY_AMB = vec3(0.0012, 0.0016, 0.0028);
const float CAM_Y = 0.014;               // eye height above the sea

// Ash and steam volumes: grid density (extinction per km of the voxelised puffs) becomes coverage,
// noise carves the coverage's edges, and what is left is a dense medium (world.js mirrors densBase).
const float COV_K = 0.25, ERODE = 0.8, DENS_MAX = 22.0;
// Around the carved billows a thin uncarved haze remains (only in the fringe, not between the billows), so the smoke
// fades out instead of ending at a surface.
const float HALO = 0.3;                    // its extinction per km at the base (carve.glsl lets it grow with age)
float hazeCov(float cov) { return smoothstep(0.03, 0.2, cov) * (1.0 - smoothstep(0.35, 0.8, cov)); }
float densBase(float base) {               // the carving noise at its mean: used to bake the light
  float cov = 1.0 - exp(-base * COV_K), lo = 0.5 * ERODE;
  return DENS_MAX * clamp((cov - lo) / (1.0 - lo), 0.0, 1.0) + HALO * hazeCov(cov);
}

uniform vec2 uRes;
uniform float uYaw;
uniform float uPitch;
uniform float uFovY;
uniform float uTime;              // seconds into the animation; 0 for the still
uniform vec3 uCamPos;             // km; the default stands CAM_Y above the sea

float hash11(float p) { p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float hash12(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}
float hash13(vec3 p3) {
  p3 = fract(p3 * 0.1031);
  p3 += dot(p3, p3.zyx + 31.32);
  return fract((p3.x + p3.y) * p3.z);
}
vec3 hash33(vec3 p3) {
  p3 = fract(p3 * vec3(0.1031, 0.1030, 0.0973));
  p3 += dot(p3, p3.yxz + 33.33);
  return fract((p3.xxy + p3.yxx) * p3.zyx);
}

float noise1(float x) {
  float i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  return mix(hash11(i), hash11(i + 1.0), f);
}

float noise2(vec2 x) {
  vec2 i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash12(i), b = hash12(i + vec2(1.0, 0.0));
  float c = hash12(i + vec2(0.0, 1.0)), d = hash12(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

// Value noise in [-1, 1] with analytic derivatives (iq).
vec3 noised(vec2 x) {
  vec2 i = floor(x), f = fract(x);
  vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  vec2 du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  float a = hash12(i), b = hash12(i + vec2(1.0, 0.0));
  float c = hash12(i + vec2(0.0, 1.0)), d = hash12(i + vec2(1.0, 1.0));
  float k1 = b - a, k2 = c - a, k4 = a - b - c + d;
  return vec3(-1.0 + 2.0 * (a + k1 * u.x + k2 * u.y + k4 * u.x * u.y),
              2.0 * du * vec2(k1 + k4 * u.y, k2 + k4 * u.x));
}

float noise3(vec3 x) {
  vec3 i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  float n000 = hash13(i), n100 = hash13(i + vec3(1, 0, 0));
  float n010 = hash13(i + vec3(0, 1, 0)), n110 = hash13(i + vec3(1, 1, 0));
  float n001 = hash13(i + vec3(0, 0, 1)), n101 = hash13(i + vec3(1, 0, 1));
  float n011 = hash13(i + vec3(0, 1, 1)), n111 = hash13(i + vec3(1, 1, 1));
  return mix(mix(mix(n000, n100, f.x), mix(n010, n110, f.x), f.y),
             mix(mix(n001, n101, f.x), mix(n011, n111, f.x), f.y), f.z);
}

float hg(float c, float g) {
  float g2 = g * g;
  return (1.0 - g2) / (4.0 * PI * pow(1.0 + g2 - 2.0 * g * c, 1.5));
}

void camBasis(out vec3 fw, out vec3 rt, out vec3 up) {
  fw = vec3(sin(uYaw) * cos(uPitch), sin(uPitch), cos(uYaw) * cos(uPitch));
  rt = vec3(cos(uYaw), 0.0, -sin(uYaw));
  up = cross(fw, rt);
}

vec3 cameraRay(vec2 fc) {
  vec3 fw, rt, up;
  camBasis(fw, rt, up);
  vec2 uv = (2.0 * fc - uRes) / uRes.y;
  return normalize(fw + tan(0.5 * uFovY) * (uv.x * rt + uv.y * up));
}

// Pixel where direction d appears (xy), and its depth along the view axis (z < 0: behind).
vec3 screenOf(vec3 d) {
  vec3 fw, rt, up;
  camBasis(fw, rt, up);
  float z = dot(d, fw);
  vec2 uv = vec2(dot(d, rt), dot(d, up)) / (z * tan(0.5 * uFovY));
  return vec3((uv * uRes.y + uRes) * 0.5, z);
}

// Two independent standard normal numbers per pixel and sample.
vec2 gauss2(vec2 fc, float frame) {
  float u1 = max(hash13(vec3(fc, frame * 3.17 + 0.5)), 1e-6);
  float u2 = hash13(vec3(fc.yx, frame * 5.31 + 9.1));
  return sqrt(-2.0 * log(u1)) * vec2(cos(6.2831853 * u2), sin(6.2831853 * u2));
}
