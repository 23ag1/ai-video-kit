// Blue supergiant, teardrop towards the hole: two half ellipsoids (axis uStarE points at the hole) sharing one equator.
float starRho(vec3 p) {   // 1 on the surface, grows outward
  vec3 q = p - uStarC;
  float a = dot(q, uStarE), A = a > 0.0 ? uStarAf : uStarAb;
  return sqrt(a * a / (A * A) + dot(q - a * uStarE, q - a * uStarE) / (uStarR * uStarR));
}

float starHit(vec3 o, vec3 dd, out vec3 nrm) {
  vec3 w = uStarC - o;
  float kk = clamp(dot(w, dd) / max(dot(dd, dd), 1e-9), 0.0, 1.0);
  if (length(w - dd * kk) > uStarAf * 1.01) return -1.0;
  vec3 q = o - uStarC;
  float qa = dot(q, uStarE), da = dot(dd, uStarE);
  vec3 qp = q - qa * uStarE, dp = dd - da * uStarE;
  float ir = 1.0 / (uStarR * uStarR), best = 2.0, bestA = uStarAf;
  for (int k = 0; k < 2; k++) {
    float A = k == 0 ? uStarAf : uStarAb, ia = 1.0 / (A * A);
    float a = da * da * ia + dot(dp, dp) * ir;
    float b = 2.0 * (qa * da * ia + dot(qp, dp) * ir);
    float c = qa * qa * ia + dot(qp, qp) * ir - 1.0;
    float disc = b * b - 4.0 * a * c;
    if (disc < 0.0 || a < 1e-12) continue;
    float t0 = (-b - sqrt(disc)) / (2.0 * a);
    if (t0 < 0.0) { if (c < 0.0) t0 = 0.0; else continue; }
    if (t0 > 1.0) continue;
    if ((k == 0) != (qa + t0 * da > 0.0)) continue;
    if (t0 < best) { best = t0; bestA = A; }
  }
  if (best > 1.0) return -1.0;
  vec3 hq = q + dd * best;
  float ha = dot(hq, uStarE);
  nrm = normalize(ha / (bestA * bestA) * uStarE + (hq - ha * uStarE) * ir);
  return best;
}

// Hot emitter: near-white blue centre, deep blue limb, granulation (two scales, carried round a circle: periodic in LOOP).
vec3 starShade(vec3 nrm, vec3 dv, vec3 pos) {
  float mu = clamp(dot(nrm, -dv), 0.0, 1.0);
  float th = TAU * uTime / LOOP;
  vec3 cir = vec3(cos(th), sin(th), 0.0);
  float gr = (0.6 * fbm(nrm * 3.2 + cir * 0.8 + 11.0, 3.0) + 0.4 * fbm(nrm * 11.0 + cir * 1.3 + 40.0, 3.0) - 0.5) * 3.2 + 0.5;
  float tip = smoothstep(0.35, 1.0, dot(pos - uStarC, uStarE) / uStarAf);
  vec3 col = mix(vec3(0.08, 0.26, 1.0), vec3(0.80, 0.90, 1.0), pow(mu, 0.8));
  col = mix(col, vec3(1.0, 0.82, 0.64), 0.22 * tip);
  return col * (uStarGain * (0.10 + 0.90 * pow(mu, 1.3)) * clamp(0.70 + 0.60 * gr, 0.35, 1.5) * (1.0 + 0.35 * tip));
}

// Faint blue corona just outside the surface, added per step (rho = starRho at the step's start).
void starGlow(float rho, float len, inout vec3 col, float T) {
  col += T * vec3(0.22, 0.45, 1.0) * (uStarGlow * exp(-(rho - 1.0) / 0.20) * len / uStarR);
}
