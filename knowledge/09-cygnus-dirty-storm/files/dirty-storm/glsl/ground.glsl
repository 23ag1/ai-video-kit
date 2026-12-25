// Ground materials and the relief too fine to be geometry. Shading only: the rubble that casts shadows lives in
// terrain.glsl (rubbleH). Every octave is filtered by the pixel footprint fp, so nothing shimmers at distance.
// Needs terrain.glsl before it.

// Is a wave of this frequency (per km) resolved by the footprint? 1 yes, 0 no; no octave is drawn half-aliased.
float resolved(float freq, float fp) { return 1.0 - smoothstep(0.15, 0.45, fp * freq); }

// Brightness variation of the ground, mean zero, from broad stains down to grains as far as the footprint shows.
float mottle(vec2 x, float fp) {
  float m = 0.0, a = 0.5, f = 6.0;
  for (int i = 0; i < 5; i++) {
    float v = resolved(f, fp);
    if (v <= 0.0) break;
    m += a * v * (noise2(x * f + float(i) * 13.1) - 0.5);
    a *= 0.7;
    f *= 4.0;
  }
  return m;
}

// Tilt of blocky rock: three ridged octaves, 1.7 m down to 0.3 m. Sharp crests make facets, not smooth lumps.
vec2 blockTilt(vec2 x, float fp, float k) {
  vec2 g = vec2(0.0);
  float f = 600.0;
  for (int i = 0; i < 3; i++) {
    float v = resolved(f, fp);
    if (v <= 0.0) break;
    vec3 n = noised(x * f + float(i) * 17.0);
    g -= sign(n.x) * n.yz * (0.30 * k * v);
    f *= 2.3;
    k *= 0.8;
  }
  return g;
}

// One generation of rills: valley floors (0) between flat interfluves (1), lines that run radially from the vent and
// drift with r so they fork and merge on the way down.
float rill(vec2 x, float K, float gen) {
  vec2 d = x - VC;
  float r = length(d);
  float n = noise3(vec3(d / max(r, 1e-4) * K, r * (0.8 + 0.5 * gen) + 7.0 * gen));
  return smoothstep(0.0, 0.22, abs(2.0 * n - 1.0));
}

// Erosion gullies in the ash as a tilt, finer generations appearing as the footprint shrinks. The differences are
// taken over at least a footprint, which also filters them. dark: how much the floors darken, 0..1.
vec2 rillTilt(vec2 x, float r, float fp, out float dark) {
  vec2 a = (x - VC) / r, tg = vec2(-a.y, a.x);
  vec2 g = vec2(0.0);
  float e = max(0.8 * fp, 0.0004), K = 24.0;
  dark = 0.0;
  for (int i = 0; i < 3; i++) {
    float v = 1.0 - smoothstep(0.15, 0.45, fp * K / r);   // the spacing is about r / K
    if (v <= 0.0) break;
    float h0 = rill(x, K, float(i)), ht = rill(x + tg * e, K, float(i)), hr = rill(x + a * e, K, float(i));
    g += (tg * (ht - h0) + a * (hr - h0)) * (0.11 * r / (K * e)) * v;
    dark += 0.5 * (1.0 - h0) * v;
    K *= 2.5;
  }
  return g;
}

// Albedo, the normal tilted by the fine relief (n in/out) and how wet the ground is (0 dry .. 1 streaming).
vec3 groundMaterial(vec3 p, inout vec3 n, float fp, out float wet) {
  vec2 x = p.xz;
  float R = length(x), r = length(x - VC);
  float mot = mottle(x, fp);
  wet = 0.0;
  vec2 g = vec2(0.0);
  vec3 alb;
  float slope = 1.0 - n.y;
  if (r > 7.2 && R > 0.7) return vec3(0.034, 0.040, 0.030) * (1.0 + 0.8 * mot);   // the far land: vegetation, low contrast
  if (R < 0.7) {                                                           // the outcrop: wet dark basalt, blocky
    float sea = smoothstep(0.006, 0.0005, p.y);
    wet = (0.35 + 0.65 * sea) * smoothstep(0.06, 0.03, p.y);
    alb = vec3(0.044, 0.042, 0.040) * (1.0 + 1.2 * mot) * (1.0 - 0.5 * sea);
    g = blockTilt(x, fp, 1.0);
  } else {
    vec3 m = groundMask(x, r);
    float ash = m.z * smoothstep(0.27, 0.13, slope);                       // ash sheds off steep ground
    float old = max(1.0 - m.x - m.y - ash, 0.0);
    alb = m.x * vec3(0.052, 0.050, 0.049) + m.y * vec3(0.118, 0.071, 0.048)
        + ash * vec3(0.132, 0.128, 0.120) + old * vec3(0.066, 0.062, 0.058);
    alb *= 1.0 + 2.4 * mot;
    float lg = smoothstep(0.36, 0.52, abs(flowCoords(x).x)) * smoothstep(0.3, 0.5, r);   // the channel keeps its look
    float dark = 0.0;
    g = blockTilt(x, fp, m.x + 0.9 * m.y + 0.35 * old + 0.1 * ash);
    if (ash > 0.02) g += rillTilt(x, r, fp, dark) * ash;
    alb *= 1.0 - 0.45 * dark * ash;
    if (fp < 0.0045) alb *= 0.7 + 0.5 * clamp(rubbleH(x, fp, r) / 0.0015 + 0.3, 0.0, 1.0);   // dips between blocks are dark
    g *= lg;
    // The shore: dark gravel beaches where it is flat, wet rock where it is steep, spray-dark within a few metres.
    float shore = smoothstep(0.008, 0.002, p.y) * (1.0 - m.x);
    float level = smoothstep(0.80, 0.93, n.y);
    wet = 0.7 * smoothstep(0.003, 0.0, p.y);
    alb = mix(alb, mix(vec3(0.040, 0.039, 0.040), vec3(0.062, 0.058, 0.052) * (1.0 + 1.2 * mot), level), shore);
    alb *= 1.0 - 0.45 * wet;
  }
  n = normalize(n + vec3(-g.x, 0.0, -g.y));
  return alb;
}
