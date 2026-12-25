// Escaped rays: procedural stars (hashed cells on the sphere), a faint galactic band with dust lanes.
vec3 starTint(float k) {
  vec3 blue = vec3(0.62, 0.74, 1.0), white = vec3(1.0, 0.96, 0.92), yel = vec3(1.0, 0.82, 0.58), org = vec3(1.0, 0.60, 0.36);
  return k < 0.25 ? mix(blue, white, k * 4.0) : k < 0.7 ? mix(white, yel, (k - 0.25) / 0.45) : mix(yel, org, (k - 0.7) / 0.3);
}

// One layer: cell size 1/scale rad. A star lives in a cell whose centre-ish is within half a cell of the shell |p| = scale,
// so the 27 cells around the ray's point see every star that can reach it.
vec3 starLayer(vec3 v, float scale, float dens, float sig, float gain, float pix, float foot, float seed) {
  vec3 p = v * scale, acc = vec3(0.0);
  ivec3 c0 = ivec3(floor(p));
  float s = max(sig, 0.75 * pix * foot) * scale;                 // star radius in cell units
  for (int z = -1; z <= 1; z++) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    ivec3 c = c0 + ivec3(x, y, z);
    uint h = hash3(c, uint(seed));
    if (u01(h) > dens) continue;
    uint h2 = pcg(h), h3 = pcg(h2), h4 = pcg(h3), h5 = pcg(h4);
    vec3 pos = vec3(c) + vec3(u01(h2), u01(h3), u01(h4));
    float L = length(pos);
    if (abs(L - scale) > 0.5) continue;
    float d = length(v - pos / L) * scale;
    float b = 0.06 + 0.94 * pow(u01(h5), 6.0);
    float w = s * (1.0 + 0.6 * b);
    acc += starTint(u01(pcg(h5))) * gain * b * exp(-d * d / (2.0 * w * w)) / foot;
  }
  return acc;
}

// foot >= 1: how much sky one pixel sees (large where the hole bends the ray strongly): stars are blurred by it, not aliased.
vec3 sky(vec3 v, float foot) {
  float pix = max(2.0 * uTanHalf / uRes.y, 2e-4);
  vec3 gal = normalize(vec3(0.30, 0.88, -0.36));
  float bl = dot(v, gal);
  float band = exp(-bl * bl / (2.0 * 0.13 * 0.13));
  vec3 q = v * 5.0;
  float cl = fbm(q + vec3(3.1, 1.7, 9.2), 4.0);
  float dust = smoothstep(0.50, 0.68, fbm(q * 1.9 + vec3(8.0, 2.0, 4.0), 4.0));
  float cd = dot(v, normalize(vec3(-0.5, 0.15, 0.85))) - 1.0;
  float core = exp(-cd * cd / 0.05);
  vec3 col = vec3(0.0011, 0.0013, 0.0020);
  col += vec3(0.95, 0.80, 0.68) * band * (0.30 + 1.3 * cl) * (1.0 - 0.8 * dust) * (0.016 + 0.03 * core);
  float k = band * (1.0 - 0.6 * dust);
  vec3 st = starLayer(v, 55.0, 0.010, 0.0010, 2.6, pix, foot, 1.0)
          + starLayer(v, 140.0, 0.008 * (1.0 + 2.0 * k), 0.0008, 0.9, pix, foot, 2.0)
          + starLayer(v, 330.0, 0.013 * (1.0 + 3.0 * k), 0.0006, 0.16, pix, foot, 3.0);
  return (col + st * (1.0 - 0.5 * dust)) * uSkyGain;
}
