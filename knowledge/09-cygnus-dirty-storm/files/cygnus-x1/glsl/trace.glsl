// One sample per pixel: a photon path in Schwarzschild, x'' = -1.5 h^2 x / |x|^5 (velocity Verlet, step ~ r, max 640).
out vec4 fragColor;

vec3 acc(vec3 x, float h2) {
  float r2 = dot(x, x);
  return -1.5 * h2 * x / (r2 * r2 * sqrt(r2));
}

vec3 trace(vec3 x, vec3 v) {
  vec3 col = vec3(0.0), c0 = cross(x, v), v0 = v;
  float T = 1.0, h2 = dot(c0, c0);
  vec3 a0 = acc(x, h2);
  for (int i = 0; i < 640; i++) {
    if (float(i) >= uMaxSteps) break;
    float r = length(x), sp = length(v), lim = 2.0;
    vec3 sq = vec3(1e9, 0.0, 1.0);
    if (distance(x, uStreamB.xyz) < uStreamB.w) {
      sq = streamQuery(x);
      lim = min(lim, max(0.45, sq.x - 2.6 * sq.z));
    }
    float rho = starRho(x);
    if (rho < 3.5) lim = min(lim, 0.5);
    float dt = min(clamp(uStepK * r, 0.02, 2.0), lim) / sp;
    vec3 x1 = x + v * dt + 0.5 * a0 * dt * dt;
    vec3 a1 = acc(x1, h2);
    vec3 v1 = v + 0.5 * (a0 + a1) * dt;
    vec3 dir = v / sp;
    float len = length(x1 - x);
    if (sq.x < 1e8) streamShade(sq, len, col, T);
    if (uJets > 0.0) jetShade(x, x1, len, col, T);
    if (rho > 1.0 && rho < 3.5) starGlow(rho, len, col, T);
    if (x.y * x1.y < 0.0) {                                      // plane crossing: interpolate, composite front to back
      float f = x.y / (x.y - x1.y);
      vec3 hp = mix(x, x1, f);
      hp.y = 0.0;
      float rh = length(hp.xz);
      if (rh > uRin && rh < uRout) {
        vec4 e = diskShade(hp, normalize(mix(v, v1, f)));
        col += T * e.a * e.rgb;
        T *= 1.0 - e.a;
      }
    }
    vec3 sn;
    float st = starHit(x, x1 - x, sn);
    if (st >= 0.0) return col + T * starShade(sn, dir, x + (x1 - x) * st);
    float r1 = length(x1);
    if (r1 < 1.0 || T < 0.003) return col;                        // captured: black
    if (r1 > 150.0 && dot(x1, v1) > 0.0) {
      vec3 vn = v1 / length(v1);
      float defl = acos(clamp(dot(v0, vn), -1.0, 1.0));
      return col + T * sky(vn, 1.0 + 8.0 * smoothstep(0.5, 2.4, defl));
    }
    x = x1; v = v1; a0 = a1;
  }
  return col;                                                     // out of steps (orbiting the photon sphere): black
}

void main() {
  uint h = pcg(uint(gl_FragCoord.x) + 8192u * uint(gl_FragCoord.y) + pcg(uint(uSeed)));
  vec2 jit = uJitter > 0.5 ? vec2(u01(h), u01(pcg(h))) : vec2(0.5);
  vec2 ndc = (floor(gl_FragCoord.xy) + jit) / uRes * 2.0 - 1.0;
  vec3 d = normalize(uCamF + ndc.x * uTanHalf * (uRes.x / uRes.y) * uCamR + ndc.y * uTanHalf * uCamU);
  vec3 c = trace(uCamPos, d);
  if (any(isnan(c)) || any(isinf(c))) c = vec3(0.0);
  fragColor = vec4(min(c, vec3(200.0)), 1.0);
}
