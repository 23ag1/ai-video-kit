// Land: the volcano island, a far coast with a town, and wet lava rocks at the camera's feet.

const mat2 M2 = mat2(0.80, 0.60, -0.60, 0.80);
const vec2 VC = vec2(1.2, 12.0);               // volcano centre
const float VPEAK = 2.30;
const vec2 ENTRY = vec2(-2.45, 7.05);          // where the lava reaches the sea

float octaves(float lam0, float fp) {
  return clamp(log2(lam0 / (2.0 * fp)), 1.0, 12.0);
}

// Eroded fbm (iq): high octaves die out on steep slopes.
float fbmT(vec2 x, float freq, float fp) {
  float n = octaves(1.0 / freq, fp);
  vec2 p = x * freq;
  float a = 0.0, b = 1.0;
  vec2 d = vec2(0.0);
  for (int i = 0; i < 12; i++) {
    if (float(i) >= n) break;
    vec3 k = noised(p);
    d += k.yz;
    a += clamp(n - float(i), 0.0, 1.0) * b * k.x / (1.0 + dot(d, d));
    b *= 0.5;
    p = M2 * p * 2.0;
  }
  return a;
}

// Ridged noise: sharp crests, for broken basalt.
float fbmR(vec2 x, float freq, float fp) {
  float n = octaves(1.0 / freq, fp);
  vec2 p = x * freq;
  float a = 0.0, b = 0.5;
  for (int i = 0; i < 9; i++) {
    if (float(i) >= n) break;
    float r = 1.0 - abs(noised(p).x);
    a += clamp(n - float(i), 0.0, 1.0) * b * r * r;
    b *= 0.5;
    p = M2 * p * 2.1;
  }
  return a;
}

// The lava channel: a meandering line from the crater rim to the sea.
vec2 flowStart() { return VC + normalize(ENTRY - VC) * 0.35; }

// x: signed distance across the channel, y: position along it (0 rim, 1 sea).
vec2 flowCoords(vec2 x) {
  vec2 s = flowStart(), e = ENTRY - s;
  float u = clamp(dot(x - s, e) / dot(e, e), 0.0, 1.0);
  vec2 perp = normalize(vec2(-e.y, e.x));
  float m = 0.18 * sin(9.0 * u + 1.0) * 4.0 * u * (1.0 - u);
  return vec2(dot(x - s - e * u, perp) - m, u);
}

// Which material lies where, from position alone, so the rubble below and the shading (ground.glsl) agree on it:
// x fresh aa basalt, y oxidised scoria, z grey tephra; what is left is old weathered basalt. r: distance from the vent.
vec3 groundMask(vec2 x, float r) {
  vec2 a = (x - VC) / max(r, 1e-4);
  vec2 aw = a + 0.10 * (vec2(noise2(x * 7.0), noise2(x * 7.0 + 5.3)) - 0.5);     // ragged lobe edges, not straight rays
  float lobe = noise3(vec3(aw * 6.0, r * 0.25)) + 0.2 * (noise2(x * 13.0) - 0.5);
  float aa = smoothstep(0.50, 0.64, lobe) * smoothstep(0.5, 1.0, r);          // younger flows streak down the cone
  vec2 fc = flowCoords(x);
  aa = max(aa, smoothstep(0.5, 0.25, abs(fc.x)) * smoothstep(0.0, 0.05, fc.y));   // and the field round the channel
  float sco = smoothstep(1.1, 0.55, r + 0.4 * (noise2(x * 5.0) - 0.5)) * (1.0 - aa);    // summit and rim
  float ash = smoothstep(0.7, 1.9, r) * smoothstep(0.30, 0.42, noise2(x * 2.3 + 11.0)) * (1.0 - aa) * (1.0 - sco);
  return vec3(aa, sco, ash);
}

// Close-range rubble, as real displacement so the moon and the lights shadow it: lava humps 11 m and 4.5 m across and
// single boulders. Each part fades out where the footprint cannot resolve it (no aliasing, and no cost at distance).
// Finer relief is shading only (ground.glsl); the lava channel keeps its own look and is left out.
float rubbleH(vec2 x, float fp, float r) {
  vec3 m = groundMask(x, r);
  float rough = m.x + 0.6 * m.y + 0.3 * (1.0 - m.x - m.y - m.z) + 0.1 * m.z;
  rough *= smoothstep(0.36, 0.52, abs(flowCoords(x).x)) * smoothstep(0.3, 0.5, r);
  if (rough <= 0.0) return 0.0;
  float h = 0.0, v1 = 1.0 - smoothstep(0.15, 0.40, fp * 90.0), v2 = 1.0 - smoothstep(0.15, 0.40, fp * 220.0);
  if (v1 > 0.0) { float q = 1.0 - abs(noised(x * 90.0).x); h += 0.0011 * v1 * (q * q - 0.35); }
  if (v2 > 0.0) { float q = 1.0 - abs(noised(x * 220.0 + 5.0).x); h += 0.0005 * v2 * (q * q - 0.35); }
  if (fp < 0.0018) {                                   // boulders: one per 12.5 m cell at most, centres in the inner half
    vec2 c = floor(x * 80.0);
    vec3 hh = hash33(vec3(c, 3.0));
    float Rb = 0.0008 + 0.0017 * hh.z;
    float q = length(x - (c + 0.25 + 0.5 * hh.xy) / 80.0) / Rb;
    float vb = 1.0 - smoothstep(0.25, 0.7, fp / Rb);
    if (q < 1.0 && hh.x > 0.45) h += 0.7 * Rb * vb * (1.0 - q * q);
  }
  return h * rough;
}

float volcanoH(vec2 x, float fp) {
  vec2 d = x - VC;
  float r = length(d);
  float h = VPEAK / (1.0 + r * r * 0.25) - 0.20 - 0.6 * smoothstep(6.8, 9.0, r);
  h -= 0.14 * smoothstep(0.32, 0.0, r);                         // crater bowl
  h += 0.045 * exp(-pow((r - 0.31) / 0.07, 2.0));               // rim
  vec2 a = d / max(r, 1e-4);
  float g = 1.0 - abs(2.0 * noise3(vec3(a * 15.0, r * 0.55)) - 1.0);
  g += 0.5 * (1.0 - abs(2.0 * noise3(vec3(a * 37.0, r * 1.3 + 5.0)) - 1.0));
  if (fp < 0.0045) h += rubbleH(x, fp, r);                      // blocks and boulders where resolvable
  float flank = smoothstep(0.35, 1.3, r) * smoothstep(7.0, 3.5, r);
  h -= 0.075 * flank * (1.0 - g / 1.5) * (0.4 + 0.25 * r);      // radial gullies
  h += 0.06 * fbmT(x + vec2(7.1, 2.3), 0.9, fp) * smoothstep(0.2, 1.0, r);
  h += 0.04 * (noise2(x * 0.8) - 0.5) * smoothstep(4.0, 6.5, r);
  vec2 e = x - ENTRY;
  h += 0.05 * exp(-dot(e, e) / 0.09);                           // fresh lava delta
  vec2 fc = flowCoords(x);
  h += 0.012 * smoothstep(0.12, 0.0, abs(fc.x)) * step(0.02, fc.y); // the flow sits a little proud
  return h;
}

float farH(vec2 x, float fp) {
  float m = smoothstep(18.0, 26.0, length(x));
  if (m <= 0.0) return -1.0;
  float a = fbmT(x + vec2(40.0, 13.0), 0.07, fp);
  return m * (1.7 * a - 0.30) - (1.0 - m) * 0.5;
}

// A rocky outcrop to the right of the camera with a ragged coast. It slopes into the sea on every side (no walls, no
// straight edges); a few boulders stand in the water to its left.
float rocksH(vec2 x, float fp) {
  if (x.y > 0.65 || x.y < -0.25 || x.x < -0.2 || x.x > 0.7) return -1.0;
  vec2 w = vec2(noise2(x * 14.0), noise2(x * 14.0 + 7.3)) - 0.5;
  vec2 q = x + 0.07 * w + 0.012 * (vec2(noise2(x * 55.0), noise2(x * 55.0 + 3.1)) - 0.5);   // warped: a ragged outline
  vec2 u = vec2(q.x - 0.30 * q.y, q.y);                                                       // the old shore's tilt
  float e = 1.0 - length(vec2((u.x - 0.17) / 0.17, (u.y - 0.19) / 0.27));                     // 1 inland, 0 at the coast
  float h = 0.0175 * (1.0 - exp(-5.5 * e)) - 0.0035;
  const vec3 B0 = vec3(-0.030, 0.085, 0.010), B1 = vec3(-0.055, 0.150, 0.016);
  const vec3 B2 = vec3(-0.018, 0.230, 0.007), B3 = vec3(-0.100, 0.290, 0.024);
  vec3 bs[4] = vec3[4](B0, B1, B2, B3);
  float bh[4] = float[4](0.0045, 0.007, 0.0028, 0.009);
  for (int i = 0; i < 4; i++) {
    float b = length(x - bs[i].xy + 0.2 * bs[i].z * w) / bs[i].z;
    if (b < 1.0) h = max(h, bh[i] * (1.0 - b * b) - 0.0015);
  }
  float body = smoothstep(-0.05, 0.25, e);                                                   // relief on land, not underwater
  h += body * (0.0045 * (fbmR(x + vec2(3.0, 8.0), 70.0, max(fp, 0.00003)) - 0.3) + 0.0060 * (fbmR(x + vec2(9.0, 1.0), 20.0, max(fp, 0.00003)) - 0.3));
  return h;
}

float terrainH(vec2 x, float fp) {
  return max(volcanoH(x, fp), max(farH(x, fp), rocksH(x, fp)));
}

// Returns the distance to the land along the ray, or -1.
float marchTerrain(vec3 ro, vec3 rd, float tMax, float pxa) {
  float t = 0.0005, tPrev = t;
  for (int i = 0; i < 400; i++) {
    vec3 p = ro + rd * t;
    if (p.y > 2.45 && rd.y >= 0.0) return -1.0;
    float d = p.y - terrainH(p.xz, pxa * t * 2.0);
    float eps = pxa * t * 0.3;
    if (d < eps) {
      float a = tPrev, b = t;
      for (int k = 0; k < 6; k++) {
        float mid = 0.5 * (a + b);
        vec3 q = ro + rd * mid;
        if (q.y - terrainH(q.xz, pxa * mid * 2.0) < pxa * mid * 0.3) b = mid; else a = mid;
      }
      return b;
    }
    tPrev = t;
    t += max(d * 0.4, eps);
    if (t > tMax) return -1.0;
  }
  return -1.0;
}

vec3 terrainNormal(vec2 x, float fp) {
  float e = max(fp, 0.00002);
  float h = terrainH(x, fp);
  return normalize(vec3(h - terrainH(x + vec2(e, 0.0), fp), e, h - terrainH(x + vec2(0.0, e), fp)));
}
