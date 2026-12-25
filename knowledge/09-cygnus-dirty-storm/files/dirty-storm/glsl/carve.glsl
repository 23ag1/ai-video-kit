// The ash and steam density: grid coverage with its edges carved by warped billow noise; the ash thins into haze and
// wispy veils the older it is (higher up the column, farther down the drift).
// sc: size of the billows (km). fine: weight of the small billows (0 when baking light). veil: 1 adds the wisps (the view only).

uniform highp sampler3D uNoise;   // r, g: coarse and fine billows; b, a: smooth noise for the warp and the wisps

// How the smoke at p moves (km/s), so its billows ride along with it: up the leaning column, slowing
// with height, then off along the wind in the drift; the steam rises (world-anim.js: RISE, DRIFT_U, STEAM_U).
const vec3 WIND = vec3(-0.9119, 0.0, 0.4104);
vec3 smokeFlow(vec3 p, float sc) {
  if (sc < 0.5) return vec3(0.0, 0.05, 0.0) + WIND * 0.02;
  float h = max(p.y - 1.96, 0.0);
  vec3 col = (vec3(0.0, 1.0, 0.0) + WIND * (0.12 + 0.07 * h)) * 0.08 / (1.0 + 0.25 * h);
  return mix(col, WIND * 0.03, smoothstep(5.2, 6.4, h));
}

// How old the ash at p is: x up the column (0 at the vent, 1 in the canopy), y along the drift (0 under the canopy,
// 1 at the tail's end). TOP is the canopy's centre, VENT_Y the vent's height (axes.js).
const vec3 TOP = vec3(-0.808, 8.0, 12.904);
const float VENT_Y = 1.96, COL_H = 6.04;
vec2 smokeAge(vec3 p) {
  float u = dot(p.xz - TOP.xz, WIND.xz);
  return vec2(smoothstep(0.3, 1.0, (p.y - VENT_Y) / COL_H), clamp((u - 1.0) / 6.0, 0.0, 1.0));
}

// q with its component along the wind shrunk k times: noise read there is stretched into streaks along the wind.
vec3 streak(vec3 q, float k) { return q - WIND * (dot(q, WIND) * (1.0 - 1.0 / k)); }

const float VEIL = 2.5;   // extinction per km in the wisps' sheets, at full age

float carve(float base, vec3 p, float sc, float fine, float veil) {
  float cov = 1.0 - exp(-base * COV_K);
  if (cov < 0.03) return 0.0;
  vec2 ag = sc < 0.5 ? vec2(0.0) : smokeAge(p);
  float age = 0.5 * (ag.x + ag.y);
  cov *= 1.0 - 0.85 * smoothstep(0.3, 1.0, ag.y) - 0.1 * ag.x;        // the tail thins out
  p -= smokeFlow(p, sc) * uTime;
  vec3 u = p / (4.0 * sc) + vec3(0.0021, -0.0013, 0.0017) * uTime;   // the warp itself churns slowly
  vec4 w = texture(uNoise, u);
  vec3 q = p + (vec3(w.b, w.a, texture(uNoise, u + 0.5).b) - 0.5) * 0.5 * sc;
  vec3 qb = streak(q, 1.0 + 0.7 * ag.y);                             // billows lengthen a little along the wind
  // Wisps: ridged smooth noise makes thin sheets, two crossing make filaments. A finer scale than the billows, warped
  // again, and pulled hard along the wind in the drift. 0.2 is their mean where they are not sampled.
  float wisp = 0.2;
  if (veil > 0.0 && sc >= 0.5) {
    vec4 f = texture(uNoise, streak(q + (w.rgr - 0.5) * 0.3 * sc, 1.0 + 3.5 * ag.y) / (0.4 * sc) + 0.57);
    float sb = smoothstep(0.9, 0.995, 1.0 - abs(2.0 * f.b - 1.0)), sa = smoothstep(0.9, 0.995, 1.0 - abs(2.0 * f.a - 1.0));
    wisp = sb * (0.35 + 0.65 * sa);
  }
  float n = texture(uNoise, qb / (2.4 * sc)).r;
  if (fine > 0.0) n = mix(n, texture(uNoise, qb / (0.6 * sc) + 0.31).g, fine + 0.35 * age);
  n = smoothstep(0.3, 0.85, n);
  n *= 1.0 - 0.5 * age * (1.0 - cov) * (1.0 - wisp);                 // where coverage is thin, the wisps survive and the rest is cut away
  float lo = (1.0 - n) * ERODE * (1.0 + 0.12 * age);
  float dens = DENS_MAX * (1.0 - 0.4 * age) * clamp((cov - lo) / (1.0 - lo), 0.0, 1.0);
  if (sc < 0.5) return dens;                                         // the steam is neither aged nor hazy
  // The haze veils some stretches of the edge, not all of it (a uniform fringe reads as blur); the tail is veiled throughout.
  float patchy = mix(smoothstep(0.45, 0.75, w.a), 1.0, smoothstep(0.2, 0.7, ag.y));
  return dens + hazeCov(cov) * (HALO * (0.6 + 1.0 * age) * patchy + VEIL * (0.3 + 0.7 * age) * wisp);
}
