// Ash and steam as volumes: ray-marched through the density grids, their edges carved by billowy noise,
// lit from the baked light and sky volumes plus short shadow rays through the carved detail.
// The lava fountain is still a set of glowing puffs. uMirror: the same, seen in the sea.

uniform highp sampler3D uDensA, uLightA, uAmbA, uDensS, uLightS, uAmbS;
uniform vec3 uMnA, uSizeA, uMnS, uSizeS;
uniform float uCellA, uCellS;
uniform highp sampler2D uBlobs;   // fountain puffs: (x, y, z, sigma), (radiance rgb, -1)
uniform int uCount;
uniform vec4 uCone;               // xyz: mean direction from the camera, w: cos of the half-angle holding them
uniform float uMirror;
uniform float uExt;
uniform float uFrame;
uniform vec2 uJitter;
uniform float uStepK;
uniform float uSteamShade;         // weight of the steam's short shadow rays              // step length multiplier: 1 for samples kept, more for the moving preview
out vec4 fragColor;

const vec3 ASH_ALB = vec3(0.44, 0.40, 0.36);
const vec3 STEAM_ALB = vec3(0.93);
const vec3 AMB_SKY = vec3(0.005, 0.007, 0.0135);   // the night sky's light on an unshadowed particle

float densAt(highp sampler3D D, vec3 mn, vec3 size, vec3 p, float sc, float dk) {
  vec3 uvw = (p - mn) / size;
  if (any(lessThan(uvw, vec3(0.0))) || any(greaterThan(uvw, vec3(1.0)))) return 0.0;
  return dk * carve(texture(D, uvw).r, p, sc, 0.25, 0.0);
}

float softT(float tau) { return 0.75 * exp(-tau) + 0.25 * exp(-0.25 * tau); }

void marchVol(highp sampler3D D, highp sampler3D Lt, highp sampler3D Am, vec3 mn, vec3 size, float cell,
              vec3 alb, float sc, float dk, vec3 ro, vec3 rd, float tB, float jit, inout vec3 L, inout float T) {
  vec3 inv = 1.0 / rd;
  vec3 a = (mn - ro) * inv, b = (mn + size - ro) * inv;
  vec3 lo = min(a, b), hi = max(a, b);
  float t0 = max(max(lo.x, lo.y), max(lo.z, 0.0));
  float t1 = min(min(hi.x, hi.y), min(hi.z, tB));
  if (t1 <= t0 || T < 0.005) return;
  float ds = 0.45 * cell * uStepK;
  float t = t0 + ds * jit;
  for (int i = 0; i < 1200; i++) {
    if (t >= t1) break;
    vec3 p = ro + rd * t;
    vec3 uvw = (p - mn) / size;
    float base = texture(D, uvw).r;
    if (base < 0.06) { t += 2.0 * ds; continue; }
    float dn = dk * carve(base, p, sc, 0.25, 1.0);
    if (dn > 0.0) {
      vec4 li = texture(Lt, uvw);
      float ao = texture(Am, uvw).r;
      // short shadow rays through the carved detail: billows shade one another (haze and veils are too thin to bother)
      float tm = 0.0, tu = 0.0, td = 0.0;
      if (dn > 1.0 || sc < 0.5) {
        tm = (densAt(D, mn, size, p + MOON * 0.04 * sc, sc, dk) * 0.06
            + densAt(D, mn, size, p + MOON * 0.12 * sc, sc, dk) * 0.10
            + densAt(D, mn, size, p + MOON * 0.30 * sc, sc, dk) * 0.20) * sc;
        tu = (densAt(D, mn, size, p + vec3(0.0, 0.06, 0.0) * sc, sc, dk) * 0.10
            + densAt(D, mn, size, p + vec3(0.0, 0.20, 0.0) * sc, sc, dk) * 0.16) * sc;
        td = (densAt(D, mn, size, p - vec3(0.0, 0.06, 0.0) * sc, sc, dk) * 0.10
            + densAt(D, mn, size, p - vec3(0.0, 0.20, 0.0) * sc, sc, dk) * 0.16) * sc;
      }
      // steam is thin and its billows small, so these short rays barely darken it: give them weight, or the plume is flat white
      float shK = sc < 0.5 ? uSteamShade : 1.0;
      vec3 S = alb * (li.rgb * softT(td * shK) + MOON_IRR * li.a * softT(tm * shK) + AMB_SKY * ao * softT(tu * shK));
      float e = exp(-dn * ds * uExt);
      L += T * S * (1.0 - e);
      T *= e;
      if (T < 0.005) { T = 0.0; return; }
    }
    t += ds;
  }
}

vec3 fountain(vec3 ro, vec3 rd, float tMax) {
  if (uMirror < 0.5 && dot(rd, uCone.xyz) < uCone.w) return vec3(0.0);
  vec3 L = vec3(0.0);
  for (int i = 0; i < uCount; i++) {
    ivec2 ia = ivec2((2 * i) & 4095, (2 * i) >> 12);
    vec4 a = texelFetch(uBlobs, ia, 0);
    vec3 c = a.xyz - ro;
    float tc = dot(c, rd);
    if (tc < 0.0 || tc > tMax + 3.0 * a.w) continue;
    vec3 pp = c - rd * tc;
    float b2 = dot(pp, pp), s2 = a.w * a.w;
    if (b2 > 16.0 * s2) continue;
    L += texelFetch(uBlobs, ia + ivec2(1, 0), 0).rgb * exp(-0.5 * b2 / s2) * smoothstep(tMax + a.w, tMax - a.w, tc);
  }
  return L;
}

void main() {
  vec3 rd = cameraRay(gl_FragCoord.xy + uJitter);
  vec3 ro = uCamPos;
  float pxa = uFovY / uRes.y;
  float tMax;
  if (uMirror > 0.5) {
    // the mirrored world, traced from the water along the reflected ray
    if (rd.y > -1e-4) { fragColor = vec4(0.0, 0.0, 0.0, 1.0); return; }
    ro += rd * (-ro.y / rd.y);
    ro.y = 0.0003;
    rd.y = -rd.y;
    float th = marchTerrain(ro, rd, 80.0, pxa);
    tMax = th > 0.0 ? th : 200.0;
  } else {
    float ts = rd.y < 0.0 ? -ro.y / rd.y : 1e9;
    float th = marchTerrain(ro, rd, min(ts, 80.0), pxa);
    tMax = th > 0.0 ? th : min(ts, 200.0);
  }
  float jit = hash13(vec3(gl_FragCoord.xy, uFrame * 7.13 + 1.0));
  vec3 L = vec3(0.0);
  float T = 1.0;
  marchVol(uDensS, uLightS, uAmbS, uMnS, uSizeS, uCellS, STEAM_ALB, 0.3, 0.15, ro, rd, tMax, jit, L, T);   // nearer
  marchVol(uDensA, uLightA, uAmbA, uMnA, uSizeA, uCellA, ASH_ALB, 1.0, 1.0, ro, rd, tMax, jit, L, T);
  fragColor = vec4(L + T * fountain(ro, rd, tMax), T);
}
