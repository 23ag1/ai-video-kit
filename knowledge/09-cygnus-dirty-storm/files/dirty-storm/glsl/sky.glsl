// Night sky: dark dome, faint airglow, the Milky Way and stars.

const vec3 MW_A = vec3(0.2588, 0.5736, 0.7771);    // two points on the galactic band
const vec3 MW_B = vec3(0.8660, 0.0, 0.5);
const vec3 MW_N = normalize(cross(MW_A, MW_B));
const vec3 MW_CORE = normalize(vec3(0.80, 0.10, 0.59));

float fbmS(vec3 p) {
  float a = 0.0, w = 0.5;
  for (int i = 0; i < 4; i++) {
    a += w * noise3(p);
    p = p * 2.03 + 1.7;
    w *= 0.5;
  }
  return a / 0.9375;
}

float mwBand(vec3 rd) {
  float b = dot(rd, MW_N);
  return exp(-b * b / (2.0 * 0.10 * 0.10));
}

vec3 milkyWay(vec3 rd) {
  float b = dot(rd, MW_N);
  float band = mwBand(rd);
  float clump = fbmS(rd * 22.0 + 4.0);
  float lanes = smoothstep(0.42, 0.72, fbmS(rd * 9.0)) * exp(-b * b / (2.0 * 0.04 * 0.04));
  float core = exp(-dot(rd - MW_CORE, rd - MW_CORE) / 0.12);
  float glow = band * (0.3 + 0.7 * clump) * (1.0 - 0.8 * lanes) * (0.5 + 1.6 * core);
  return vec3(0.0036, 0.0037, 0.0046) * glow * smoothstep(0.0, 0.15, rd.y);
}

vec3 skyColor(vec3 rd) {
  float e = max(rd.y, 0.0);
  vec3 zen = vec3(0.0050, 0.0085, 0.0210);
  vec3 hor = vec3(0.0150, 0.0200, 0.0330);
  vec3 col = mix(hor, zen, pow(smoothstep(0.0, 1.0, e), 0.45));
  col += vec3(0.0006, 0.0016, 0.0009) * exp(-abs(e - 0.09) / 0.05);   // airglow
  return col + milkyWay(rd);
}

// Haze between the camera and a far object.
vec3 hazeColor(vec3 rd) {
  return vec3(0.0130, 0.0170, 0.0270);
}

vec3 starLayer(vec3 rd, float k, float prob, float seed) {
  vec3 c = floor(rd * k);
  vec3 h = hash33(c + seed);
  if (h.x > prob) return vec3(0.0);
  vec3 sd = normalize(c + 0.25 + 0.5 * hash33(c + seed + 17.0));
  float d = length(rd - sd);
  float psf = 0.00032;
  float i = 0.04 + 2.0 * pow(h.y, 14.0);
  vec3 tint = mix(vec3(1.0, 0.78, 0.6), vec3(0.78, 0.87, 1.0), h.z);
  return tint * i * exp(-0.5 * d * d / (psf * psf));
}

vec3 stars(vec3 rd) {
  float band = mwBand(rd);
  vec3 s = starLayer(rd, 260.0, 0.012, 3.0) + starLayer(rd, 520.0, 0.008, 41.0);
  s += starLayer(rd, 900.0, 0.03 * band, 77.0) * 0.5;
  return s * smoothstep(0.0, 0.12, rd.y);
}
