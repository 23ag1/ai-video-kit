// Gas stream: polyline from the star's L1 tip to the disk edge, sampled at a step's start. Pale blue-white near the star,
// heating to orange-gold as it spirals in. The jets are analytic: no sampling noise at any step length.
vec3 streamQuery(vec3 p) {   // x: distance to the polyline, y: s in 0..1 along it, z: local half width
  float best = 1e9, bs = 0.0, bw = 1.0, far = 1e9;
  for (int g = 0; g < 8; g++) {
    vec4 G = uStreamG[g];
    float dg = distance(p, G.xyz);
    if (dg > G.w) { far = min(far, dg - G.w); continue; }
    for (int k = 0; k < 6; k++) {
      int i = g * 6 + k;
      if (i >= NSTREAM - 1) break;
      vec3 a = uStream[i].xyz, ab = uStream[i + 1].xyz - a;
      float t = clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0);
      float d = distance(p, a + ab * t);
      if (d < best) { best = d; bs = (float(i) + t) / float(NSTREAM - 1); bw = mix(uStream[i].w, uStream[i + 1].w, t); }
    }
  }
  if (best > 1e8) return vec3(far + 3.3, 0.0, 1.0);          // in no run's sphere: no gas here, and a safe distance for the step
  return vec3(best, bs, bw);
}

void streamShade(vec3 sq, float len, inout vec3 col, inout float T) {
  float d = sq.x / sq.z, s = sq.y;
  if (d > 3.2) return;
  float nA = 0.65 * vnoise(vec3(s * 26.0 - 2.4 * tA(), d * 1.6, 1.3)) + 0.35 * vnoise(vec3(s * 70.0 - 5.0 * tA(), d * 3.1, 4.1));
  float nB = 0.65 * vnoise(vec3(s * 26.0 - 2.4 * tB(), d * 1.6, 9.7)) + 0.35 * vnoise(vec3(s * 70.0 - 5.0 * tB(), d * 3.1, 12.5));
  float clump = smoothstep(0.30, 0.72, loopMix(nA, nB));
  float dens = exp(-1.6 * d * d / (0.30 + 0.70 * clump)) * (0.04 + 1.3 * clump) * smoothstep(0.0, 0.04, s);
  float heat = smoothstep(0.88, 1.0, s);
  float Tg = mix(10500.0, 3600.0, smoothstep(0.0, 0.85, s)) + 5000.0 * heat;
  col += T * bbChroma(Tg) * (uStreamGain * dens * pow(Tg / 6000.0, 2.2) * len);
  T *= exp(-0.2 * dens * len);
}

void jetShade(vec3 p0, vec3 p1, float len, inout vec3 col, inout float T) {
  vec2 a = p0.xz, dl = p1.xz - p0.xz;
  float dl2 = dot(dl, dl);
  float tau = dl2 > 1e-10 ? clamp(-dot(a, dl) / dl2, 0.0, 1.0) : 0.5;
  vec2 c = a + dl * tau;
  if (dot(c, c) > 6.2) return;                                   // beyond any beam
  float ay = abs(mix(p0.y, p1.y, tau)), w = 0.10 + 0.012 * ay;   // thin beams, slowly widening
  float d2 = dot(c, c);
  if (d2 > 9.0 * w * w || ay > 60.0) return;
  float hl = sqrt(dl2), k = hl / w;                              // integral of the gaussian profile along the step
  float avg = exp(-d2 / (w * w)) * (k < 1e-3 ? 1.0 : 0.88622693 / k * (erfa(k * (1.0 - tau)) + erfa(k * tau)));
  float ramp = smoothstep(1.2, 4.0, ay) * (1.0 - smoothstep(10.0, 38.0, ay));
  float kn = 0.5 + 0.5 * sin(TAU * (ay / 9.0 - uTime / 5.0));   // knots travel outward, period 5 s
  col += T * vec3(0.30, 0.38, 1.0) * (uJets * 1.2 * avg * ramp * (0.12 + 2.0 * pow(kn, 4.0)) * len);
}
