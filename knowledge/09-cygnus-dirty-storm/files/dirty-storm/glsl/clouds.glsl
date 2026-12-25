// Sea of clouds below the crest: an inversion deck lit only by the twilight sky.

const float CB = 1.55;          // deck base, km
const float CT = 2.36;          // mean deck top
const vec3 SKY_IRR = vec3(0.020, 0.036, 0.080);
const vec3 ARCH_IRR = vec3(0.110, 0.050, 0.018);
const float FOG_K = 0.0105;     // haze above the deck, per km

float cloudTop(vec2 xz) {
  return CT + 0.30 * (noise2(xz * 0.08 + 5.0) - 0.5) + 0.16 * (noise2(xz * 0.31 + 1.7) - 0.5)
       + 0.10 * (noise2(xz * 1.1 + 3.3) - 0.5);
}

float fbm3(vec3 p, float n) {
  float a = 0.0, b = 0.5, w = 0.0;
  for (int i = 0; i < 6; i++) {
    if (float(i) >= n) break;
    float k = clamp(n - float(i), 0.0, 1.0);
    a += k * b * noise3(p);
    w += k * b;
    p = p * 2.03 + vec3(1.7, 9.2, 3.1);
    b *= 0.5;
  }
  return a / max(w, 1e-3);
}

// Extinction per km. h01 returns the height inside the deck (0 base, 1 local top).
float cloudDensity(vec3 p, float fp, out float h01) {
  float alt = p.y + drop(p.xz);
  float top = cloudTop(p.xz);
  h01 = (alt - CB) / (top - CB);
  if (alt < CB || alt > top + 0.16) return 0.0;
  vec3 q = vec3(p.x, alt * 2.0, p.z) * 1.9;
  float n = fbm3(q, clamp(log2(0.53 / (2.0 * fp)), 1.0, 6.0));
  float edge = (1.0 - h01) * 1.5 + (n - 0.52) * 1.8;
  return smoothstep(0.0, 0.22, edge) * smoothstep(0.0, 0.08, h01) * 9.0;
}

vec3 cloudLight(vec3 p, float h01, vec3 rd, float fp, bool nearField) {
  vec3 amb = SKY_IRR * (0.12 + 0.88 * smoothstep(0.45, 1.05, h01));
  float tau;
  if (nearField) {
    tau = 0.0;
    float hh;
    for (int k = 1; k <= 3; k++) {
      float seg = 0.06 * float(2 * k - 1);
      tau += cloudDensity(p + LGLOW * 0.06 * float(k * k), fp * 4.0, hh) * seg;
    }
  } else {
    tau = (1.0 - clamp(h01, 0.0, 1.0)) * 6.0;
  }
  float c = dot(rd, LGLOW);
  float ph = 4.0 * PI * mix(hg(c, 0.55), hg(c, -0.15), 0.4);
  return amb + ARCH_IRR * exp(-tau) * ph * 0.6;
}

// Roots of ro.y + rd.y t + k t^2 = y (altitude along a ray over a curved Earth).
vec2 altitudeRoots(vec3 ro, vec3 rd, float y) {
  float k = dot(rd.xz, rd.xz) / (2.0 * RE);
  float b = rd.y, c = ro.y - y;
  float disc = b * b - 4.0 * k * c;
  if (disc < 0.0) return vec2(-1.0);
  float q = -0.5 * (b + (b < 0.0 ? -1.0 : 1.0) * sqrt(disc));
  float t1 = q / k, t2 = c / q;
  return vec2(min(t1, t2), max(t1, t2));
}

// rgb = in-scattered light, a = transmittance.
vec4 marchClouds(vec3 ro, vec3 rd, float tLimit, float pxa, float jit) {
  vec2 top = altitudeRoots(ro, rd, CT + 0.32);
  if (top.y <= 0.0) return vec4(0.0, 0.0, 0.0, 1.0);
  float t0 = max(top.x, 0.0);
  float t1 = top.y;
  vec2 base = altitudeRoots(ro, rd, CB);
  if (base.x > 0.0) t1 = min(t1, base.x);
  t1 = min(t1, tLimit);
  if (t1 <= t0) return vec4(0.0, 0.0, 0.0, 1.0);

  vec3 haze = hazeColor(rd);
  vec3 acc = vec3(0.0);
  float tr = 1.0;
  float t = t0;
  float dt = clamp(0.025 + 0.011 * t, 0.025, 3.0);
  t += dt * jit;
  for (int i = 0; i < 110; i++) {
    if (t > t1 || tr < 0.01) break;
    vec3 p = ro + rd * t;
    float h01;
    float fp = pxa * t;
    float den = cloudDensity(p, fp, h01);
    if (den > 0.002) {
      vec3 l = cloudLight(p, h01, rd, fp, t < 18.0);
      float a = 1.0 - exp(-den * dt);
      acc += tr * a * mix(haze, l, exp(-t * FOG_K));
      tr *= 1.0 - a;
    }
    t += dt;
    dt = clamp(0.025 + 0.011 * t, 0.025, 3.0);
  }
  return vec4(acc, tr);
}
