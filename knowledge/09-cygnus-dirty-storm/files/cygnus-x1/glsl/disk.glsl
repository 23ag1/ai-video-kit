// Thin accretion disk in y = 0, prograde (u = (z, 0, -x)/r): a glowing, partly transparent emitter.
// Observed temperature Tobs = g T(r); radiance ~ (Tobs / 6000 K)^gpow; colour = blackbody chromaticity of Tobs.
float omega(float r) { return 2.5133 * pow(r / 3.0, -1.5); }   // rad/s; the inner edge (r = 3) turns once per 2.5 s

// Turbulence in (log r, psi): stretched along phi, domain-warped so the sheared streaks do not stay concentric rings.
float diskLayer(float lr, float phi, float r, float tl, float off) {
  float psi = phi + omega(r) * tl;                              // material keeps psi while phi decreases
  vec3 p = vec3(cos(psi) * 3.0, sin(psi) * 3.0, lr * 8.0) + off;
  vec3 w = vec3(vnoise(p * 0.8 + 3.1), vnoise(p * 0.8 + 7.7), vnoise(p * 0.8 + 1.3)) - 0.5;
  return (fbmg(p + 1.8 * w, uOct, 0.62) - 0.5) * 2.4 + 0.5;   // strong fine octaves: turbulence, not brush strokes
}

// E (emitted colour) and alpha at a plane crossing; dv is the ray direction there.
vec4 diskShade(vec3 hp, vec3 dv) {
  float r = length(hp.xz), phi = atan(hp.z, hp.x), lr = log(r);
  float n = loopMix(diskLayer(lr, phi, r, tA(), 0.0), diskLayer(lr, phi, r, tB(), 41.7));
  float gap = 1.0 - 0.35 * smoothstep(0.70, 0.90, vnoise(vec3(lr * 7.0, 3.3, 7.7)));
  float x = r / uRin;
  float edge = smoothstep(0.0, 0.05, r - uRin);
  float outer = 1.0 - smoothstep(0.50 * uRout, uRout, r);
  float dens = smoothstep(0.12, 0.88, n) * gap;
  float ad = (0.10 + 0.62 * dens) * edge * outer;               // 0.1 .. 0.72: gas, not a plate
  float Tn = pow(x, -0.75) * pow(max(1.0 - inversesqrt(x), 0.0), 0.25) / 0.489;   // T(r), peak 1 near 1.4 rin
  vec3 u = normalize(vec3(hp.z, 0.0, -hp.x));
  float beta = sqrt(0.5 / (r - 1.0)), gam = inversesqrt(1.0 - beta * beta);
  float g = sqrt(1.0 - 1.0 / r) / (gam * (1.0 - beta * dot(u, -dv)));
  float Tobs = uTemp * pow(Tn, 1.8) * g;                        // ~15 000 K inner/approaching .. ~2 500 K outer/receding
  vec3 Ed = bbChroma(Tobs) * (uDiskGain * pow(Tobs / 6000.0, uGPow) * (0.45 + 1.1 * n));
  // hot spot where the stream lands: a small white-yellow core in a warm halo
  vec3 ds = hp - uSpot;
  float d2 = dot(ds, ds);
  float core = exp(-d2 / (2.0 * 0.35 * 0.35)), halo = exp(-d2 / (2.0 * 1.6 * 1.6));
  vec3 Es = bbChroma(8200.0) * (uSpotGain * core + 0.05 * uSpotGain * halo);
  float as = 1.0 - exp(-4.0 * core - 0.8 * halo);
  float a = 1.0 - (1.0 - ad) * (1.0 - as);
  return vec4((Ed * ad + Es * as) / max(a, 1e-4), a);
}
