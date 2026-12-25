// Visibility for the scene pass: soft heightfield shadows of the land (the moon and the point lights) and the ash
// column's shadow on the moonlight. Needs terrain.glsl and common.glsl before it.

uniform highp sampler3D uDensA;    // the ash grid, as the volume pass reads it
uniform vec3 uMnA, uSizeA;

const float LAND_TOP = 2.45;       // nothing rises above this, km: a ray climbing past it is free

// Soft shadow of the land along dir from p (iq): the narrowest angle by which the ray clears the ground, scaled by k.
// The march grows with the distance run, and so does the terrain's footprint: far ridges need no fine octaves.
// fp: the footprint of the point being lit, which also keeps it from shadowing itself.
float landVis(vec3 p, vec3 dir, float tMax, float fp, float k, int steps) {
  float res = 1.0;
  float t = 2.0 * fp + 0.0003;
  for (int i = 0; i < 64; i++) {
    if (i >= steps || t >= tMax) break;
    vec3 q = p + dir * t;
    if (q.y > LAND_TOP && dir.y >= 0.0) break;
    float f = max(2.0 * fp, 0.02 * t);
    float h = q.y - terrainH(q.xz, f) + 0.5 * f;     // the bump the footprint cannot resolve does not shade
    res = min(res, k * h / t);
    if (res < 0.01) return 0.0;
    t += max(0.2 * t, 0.6 * h);
  }
  res = clamp(res, 0.0, 1.0);
  return res * res * (3.0 - 2.0 * res);
}

// What the ash column lets through of the moonlight to p: the same soft transmittance as msT in bake.glsl,
// from the grid's mean extinction along the moon ray through the grid's box. jit in [0, 1) offsets the samples.
float ashMoon(vec3 p, float jit) {
  vec3 inv = 1.0 / MOON;
  vec3 a = (uMnA - p) * inv, b = (uMnA + uSizeA - p) * inv;
  vec3 lo = min(a, b), hi = max(a, b);
  float t0 = max(max(lo.x, lo.y), max(lo.z, 0.0)), t1 = min(min(hi.x, hi.y), hi.z);
  if (t1 <= t0) return 1.0;
  float ds = (t1 - t0) / 24.0, tau = 0.0;
  for (int i = 0; i < 24; i++) {
    vec3 uvw = (p + MOON * (t0 + ds * (float(i) + jit)) - uMnA) / uSizeA;
    tau += densBase(textureLod(uDensA, uvw, 0.0).r);
  }
  tau *= ds;
  return 0.7 * exp(-0.35 * tau) + 0.3 * exp(-0.1 * tau);
}
