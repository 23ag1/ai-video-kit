// One layer of a 3D texture per draw (uLayer).
// NOISE: tileable cloud noise. r, g: billows (inverted Worley fbm, coarse and fine); b, a: value-noise fbm for warping.
// LIGHT: what reaches each voxel of a volume: rgb from the point lights, a from the moon (multiply scattered, phase toward the camera).
// AMB: how much of the sky each voxel sees.

uniform int uLayer;
out vec4 fragColor;

#ifdef NOISE
uniform float uN;

float worley(vec3 u, float F) {
  vec3 x = u * F, i = floor(x), f = fract(x);
  float d = 1e9;
  for (int z = -1; z <= 1; z++)
    for (int y = -1; y <= 1; y++)
      for (int w = -1; w <= 1; w++) {
        vec3 o = vec3(float(w), float(y), float(z));
        vec3 r = o + hash33(mod(i + o, F) + 13.7) - f;
        d = min(d, dot(r, r));
      }
  return sqrt(d);
}

float vnoise(vec3 u, float F) {
  vec3 x = u * F, i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  #define H(o) hash13(mod(i + o, F) + 5.3)
  return mix(mix(mix(H(vec3(0, 0, 0)), H(vec3(1, 0, 0)), f.x), mix(H(vec3(0, 1, 0)), H(vec3(1, 1, 0)), f.x), f.y),
             mix(mix(H(vec3(0, 0, 1)), H(vec3(1, 0, 1)), f.x), mix(H(vec3(0, 1, 1)), H(vec3(1, 1, 1)), f.x), f.y), f.z);
  #undef H
}

void main() {
  vec3 u = vec3(gl_FragCoord.xy, float(uLayer) + 0.5) / uN;
  float b1 = 1.0 - (0.625 * worley(u, 4.0) + 0.25 * worley(u, 8.0) + 0.125 * worley(u, 16.0));
  float b2 = 1.0 - (0.625 * worley(u, 8.0) + 0.25 * worley(u, 16.0) + 0.125 * worley(u, 32.0));
  float v1 = (0.5 * vnoise(u, 4.0) + 0.3 * vnoise(u, 8.0) + 0.2 * vnoise(u, 16.0));
  float v2 = (0.5 * vnoise(u + 0.37, 4.0) + 0.3 * vnoise(u + 0.37, 8.0) + 0.2 * vnoise(u + 0.37, 16.0));
  fragColor = vec4(b1, b2, v1, v2);
}
#endif

#if defined(LIGHT) || defined(AMB)
uniform highp sampler3D uDens;
uniform vec3 uMn, uSize;
uniform float uCell;
uniform float uDensK;    // steam is thinner than ash
uniform float uSc;       // billow size

float densB(vec3 p) {
  vec3 uvw = (p - uMn) / uSize;
  if (any(lessThan(uvw, vec3(0.0))) || any(greaterThan(uvw, vec3(1.0)))) return 0.0;
  return uDensK * carve(texture(uDens, uvw).r, p, uSc, 0.0, 0.0);
}

float tauTo(vec3 p, vec3 dir, float L, int n) {
  float ds = L / float(n), acc = 0.0;
  for (int i = 0; i < n; i++) acc += densB(p + dir * (float(i) + 0.5) * ds);
  return acc * ds;
}

float boxExit(vec3 p, vec3 d) {
  vec3 inv = 1.0 / d;
  vec3 t1 = max((uMn - p) * inv, (uMn + uSize - p) * inv);
  return max(0.0, min(min(t1.x, t1.y), t1.z));
}

// Shadows lighter than the view's extinction: light scattered many times inside the cloud (the sky bake).
float msT(float tau) { return 0.7 * exp(-0.35 * tau) + 0.3 * exp(-0.1 * tau); }

// The light bake's multiple scattering, after Wrenninge (2015): octave n scatters less anisotropically (c^n g), is
// attenuated less (a^n tau) and weighs b^n. The phase is a forward lobe plus a back lobe (smoke scatters a little
// backwards, too). MS_NORM keeps the overall brightness near the old msT * single lobe: it lights thin smoke a little
// more and the deep interior less.
const float MS_A = 0.5, MS_B = 0.5, MS_C = 0.5, MS_NORM = 0.68;
float phaseDual(float cs, float k) { return 4.0 * PI * (0.7 * hg(cs, 0.6 * k) + 0.3 * hg(cs, -0.25 * k)); }
float msLight(float tau, float cs) {
  float s = 0.0, a = 1.0, b = 1.0, k = 1.0;
  for (int n = 0; n < 3; n++) {
    s += b * phaseDual(cs, k) * exp(-a * tau);
    a *= MS_A; b *= MS_B; k *= MS_C;
  }
  return MS_NORM * s;
}
vec3 voxel() { return uMn + vec3(gl_FragCoord.xy, float(uLayer) + 0.5) * uCell; }
#endif

#ifdef LIGHT
uniform highp sampler2D uLights;   // per light: (position, r²), (colour, 0)
uniform int uNL;

void main() {
  vec3 p = voxel();
  vec3 v = normalize(uCamPos - p);   // the phase function makes this bake depend on the view
  float tauM = tauTo(p, MOON, boxExit(p, MOON), 48);
  vec3 rgb = vec3(0.0);
  for (int i = 0; i < uNL; i++) {
    vec4 a = texelFetch(uLights, ivec2(2 * i, 0), 0), b = texelFetch(uLights, ivec2(2 * i + 1, 0), 0);
    vec3 toL = a.xyz - p;
    float d2 = dot(toL, toL), dist = sqrt(d2);
    if (max(b.r, max(b.g, b.b)) / (d2 + a.w) < 4e-4) continue;
    vec3 dir = toL / dist;
    rgb += b.rgb * msLight(tauTo(p, dir, dist, 14), -dot(dir, v)) / (d2 + a.w);
  }
  fragColor = vec4(rgb, msLight(tauM, -dot(MOON, v)));
}
#endif

#ifdef AMB
const vec3 DIRS[6] = vec3[6](vec3(0.0, 1.0, 0.0), vec3(0.906, 0.423, 0.0), vec3(0.280, 0.423, 0.862),
                             vec3(-0.733, 0.423, 0.532), vec3(-0.733, 0.423, -0.532), vec3(0.280, 0.423, -0.862));
void main() {
  vec3 p = voxel();
  float acc = 0.0, wsum = 0.0;
  for (int i = 0; i < 6; i++) {
    float w = DIRS[i].y + 0.2;
    acc += w * msT(tauTo(p, DIRS[i], min(boxExit(p, DIRS[i]), 3.0), 10));
    wsum += w;
  }
  fragColor = vec4(acc / wsum, 0.0, 0.0, 1.0);
}
#endif
