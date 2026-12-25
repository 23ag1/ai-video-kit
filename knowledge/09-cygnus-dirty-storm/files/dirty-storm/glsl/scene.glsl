// Scene pass. uMode 0: the view, one jittered sample per pixel, summed by additive blending.
// uMode 1: what the calm sea would mirror at each below-horizon pixel (sampled later with wave tilt).

uniform vec2 uJitter;
uniform float uFrame;
uniform int uMode;
uniform sampler2D uAsh;            // ash for this view (rgb in-scattered, a transmittance)
uniform float uAshScale;          // 1 / its sample count
uniform sampler2D uMirror;         // mirror pass sum
uniform float uMirrorScale;        // 1 / its sample count
uniform highp sampler2D uSeg;      // light segments: lightning and bomb trails, 3 texels each
uniform int uNG;
uniform vec4 uGroup[16];           // bounding sphere of each bolt / the bomb trails
uniform ivec2 uGroupRange[16];
uniform vec3 uLightP[16];
uniform vec3 uLightC[16];
uniform float uLightR[16];         // softening radius squared
uniform float uLightS[16];         // 1: the light throws land shadows (the fountain and the lightning, not the lava on the ground)
uniform int uNL;
out vec4 fragColor;

const float HAZE = 0.035;          // per km

// The flow lights the ground beside it: a glowing ribbon lying on the slope.
vec3 flowLight(vec3 p, vec3 n) {
  vec2 fc = flowCoords(p.xz);
  float u = fc.y;
  float along = smoothstep(0.0, 0.04, u) * smoothstep(1.06, 0.98, u) * (1.0 - 0.4 * u);
  if (along <= 0.0) return vec3(0.0);
  float W = 0.05 + 0.25 * flowSpread(u);
  return lavaHue(0.5) * 2.2 * along * W * W / (fc.x * fc.x + W * W) * (0.45 + 0.55 * max(n.y, 0.0));
}

vec3 townLights(vec2 x, float fp) {
  vec2 cell = floor(x / 0.12);
  float zone = smoothstep(0.45, 0.75, noise2(x * 0.15));
  if (hash12(cell + 31.0) > 0.65 * zone) return vec3(0.0);
  vec2 cp = (cell + 0.5 + 0.6 * (hash33(vec3(cell, 9.0)).xy - 0.5)) * 0.12;
  float rr = max(0.008, fp * 0.8);
  float dd = length(x - cp);
  vec3 c = hash12(cell + 2.0) > 0.8 ? vec3(0.85, 0.9, 1.0) : vec3(1.0, 0.55, 0.18);
  return c * 1.5 * exp(-0.5 * dd * dd / (rr * rr)) * (0.008 / rr) * (0.008 / rr);
}

// fp > 0 turns the land shadows on: only for lights flagged in uLightS, and only where one would add more than
// LIGHT_SHADOW_MIN, so a quiet frame pays nothing.
const float LIGHT_SHADOW_MIN = 0.005;
vec3 pointLights(vec3 p, vec3 n, float fp) {
  vec3 e = vec3(0.0);
  for (int i = 0; i < 16; i++) {
    if (i >= uNL) break;
    vec3 l = uLightP[i] - p;
    float d2 = dot(l, l);
    vec3 dir = l * inversesqrt(d2);
    vec3 c = uLightC[i] * max(dot(n, dir), 0.0) / (d2 + uLightR[i]);
    if (fp > 0.0 && uLightS[i] > 0.0 && max(c.r, max(c.g, c.b)) > LIGHT_SHADOW_MIN) c *= landVis(p, dir, sqrt(d2), fp, 8.0, 28);
    e += c;
  }
  return e;
}

// What a mirror at sea level shows in direction r: the mirror pass where it covers it, else the sky.
vec3 reflection(vec3 r) {
  if (uMode == 0) {
    vec3 s = screenOf(vec3(r.x, -r.y, r.z));
    vec2 uv = s.xy / uRes;
    if (s.z > 0.0 && uv.x > 0.001 && uv.x < 0.999 && uv.y > 0.001 && uv.y < 0.999)
      return texture(uMirror, uv).rgb * uMirrorScale;
  }
  return skyColor(r) + stars(r);
}

vec3 shadeTerrain(vec3 p, vec3 rd, float t, float pxa) {
  float fp = pxa * t;
  vec3 n = terrainNormal(p.xz, fp);
  float R = length(p.xz);
  bool field = R > 0.5;                 // the lava field and the town are world features
  if (field) n = lavaRelief(p.xz, n, fp);   // the flow's levees and folds tilt the normal (shading only)
  float wet;
  vec3 alb = groundMaterial(p, n, fp, wet);   // materials and sub-pixel relief; n now carries them
  // The moon: shadowed by the land, then by the ash column (jittered, so the samples average its banding away).
  float ndl = max(dot(n, MOON), 0.0), moonVis = 0.0;
  if (ndl > 0.0) {
    moonVis = landVis(p, MOON, 20.0, fp, 10.0, 44);
    if (moonVis > 0.0) moonVis *= ashMoon(p, hash12(gl_FragCoord.xy + 7.3 * uFrame));
  }
  vec3 e = MOON_IRR * ndl * moonVis + SKY_AMB * (0.5 + 0.5 * n.y) + pointLights(p, n, fp);
  if (field) e += flowLight(p, n);
  vec3 col = alb * e;
  if (wet > 0.01) {
    // Wet ground mirrors the eruption in its facets; the mirror pass is a sea-level one, so only near the water.
    vec3 r = reflect(rd, n);
    float F = 0.03 + 0.97 * pow(1.0 - max(dot(-rd, n), 0.0), 5.0);
    if (r.y > 0.0) col += wet * F * reflection(r);
  }
  if (field) {
    col += lavaEmission(p.xz, fp);
    if (R > 18.0 && p.y < 0.10) col += townLights(p.xz, fp);
  }
  return col;
}

vec3 waveNormal(vec2 x, float fp, vec2 jit) {
  vec2 g = vec2(0.0), q = x;
  float lost = 0.0, amp = 0.075, lam = 0.110;           // a breeze: reflections break into streaks
  for (int i = 0; i < 7; i++) {
    float vis = smoothstep(2.5, 0.8, fp / lam);           // is this octave resolved by the pixel?
    vec2 qt = q + vec2(0.35, 1.0) * sqrt(9.81e-3 * lam / 6.2832) * uTime;   // each octave at its own wave speed
    g += vis * amp * noised(vec2(qt.x * 0.6, qt.y * 1.6) / lam).yz;
    lost += (1.0 - vis) * amp * amp * 2.0;
    q = M2 * q + vec2(3.1, 1.7);
    lam *= 0.47;
    amp *= 0.82;
  }
  g += sqrt(lost + 0.0030) * jit;                           // unresolved waves become roughness
  return normalize(vec3(-g.x, 1.0, -g.y));
}

vec3 shadeSea(vec3 ro, vec3 rd, float t, float pxa, vec2 fc) {
  vec3 p = ro + rd * t;
  vec3 n = waveNormal(p.xz, pxa * t, gauss2(fc, uFrame));
  vec3 r = reflect(rd, n);
  r = normalize(vec3(r.x, max(r.y, 0.003), r.z));
  float F = 0.02 + 0.98 * pow(1.0 - clamp(dot(-rd, n), 0.0, 1.0), 5.0);
  vec3 col = F * reflection(r);
  float de = length(p.xz - ENTRY);
  col += (1.0 - F) * (vec3(0.0003, 0.0006, 0.0009) + vec3(1.0, 0.28, 0.05) * 0.4 * exp(-de / 0.10));
  float hr = rocksH(p.xz, pxa * t);
  if (hr > -0.006) {
    float foam = smoothstep(-0.006, -0.0005, hr) * smoothstep(0.35, 0.75, noise2(p.xz * 260.0 + 3.0 * noise2(p.xz * 60.0)));
    float moonT = ashMoon(p, hash12(fc + 7.3 * uFrame));
    col = mix(col, 0.55 * (MOON_IRR * MOON.y * moonT + SKY_AMB + pointLights(p, vec3(0.0, 1.0, 0.0), 0.0)), foam);
  }
  return col;
}

// Lightning and bomb trails: thin glowing segments, with a halo from the air around them.
vec3 segLight(vec3 ro, vec3 rd, float tEnd, float pxa) {
  vec3 sum = vec3(0.0);
  for (int g = 0; g < 16; g++) {
    if (g >= uNG) break;
    vec3 c = uGroup[g].xyz - ro;
    float tc = dot(c, rd), gr = uGroup[g].w;
    if (dot(c, c) - tc * tc > gr * gr || tc < -gr) continue;
    ivec2 rg = uGroupRange[g];
    for (int i = rg.x; i < rg.x + rg.y; i++) {
      ivec2 at = ivec2((i % 1365) * 3, i / 1365);
      vec4 A = texelFetch(uSeg, at, 0);
      vec4 B = texelFetch(uSeg, at + ivec2(1, 0), 0);
      vec3 ab = B.xyz - A.xyz, w0 = ro - A.xyz;
      float b = dot(rd, ab), cc = dot(ab, ab), d = dot(rd, w0), e = dot(ab, w0);
      float sRaw = (e - b * d) / max(cc - b * b, 1e-12);
      float s = clamp(sRaw, 0.0, 1.0);
      float t = b * s - d;
      if (t <= 0.0 || t > tEnd) continue;
      float dist = length(ro + rd * t - A.xyz - ab * s);
      if (dist > 0.3) continue;
      float len = sqrt(cc);
      float rho = max(A.w, 0.7 * pxa * t);
      float dl = rho / len, dh = 0.05 / len;
      float core = exp(-0.5 * dist * dist / (rho * rho)) * (A.w / rho)
                 * smoothstep(-dl, dl, sRaw) * smoothstep(1.0 + dl, 1.0 - dl, sRaw);
      float halo = B.w * exp(-dist / 0.05) * smoothstep(-dh, dh, sRaw) * smoothstep(1.0 + dh, 1.0 - dh, sRaw);
      sum += texelFetch(uSeg, at + ivec2(2, 0), 0).rgb * (core + halo);
    }
  }
  return sum;
}

// Light from the fountain, the lava and the lightning, scattered by the hazy air along the ray.
vec3 airGlow(vec3 ro, vec3 rd, float tEnd) {
  vec3 s = vec3(0.0);
  for (int i = 0; i < 16; i++) {
    if (i >= uNL) break;
    vec3 c = uLightP[i] - ro;
    float tc = dot(c, rd);
    float h = sqrt(max(dot(c, c) - tc * tc, 0.0) + uLightR[i]);
    s += uLightC[i] * (atan((tEnd - tc) / h) + atan(tc / h)) / h;
  }
  return s * HAZE * 0.0796;
}

void main() {
  vec2 fc = gl_FragCoord.xy + uJitter;
  vec3 rd = cameraRay(fc);
  vec3 ro = uCamPos;
  float pxa = uFovY / uRes.y;
  if (uMode == 1) {
    if (rd.y > -1e-4) { fragColor = vec4(0.0); return; }
    ro += rd * (-ro.y / rd.y);
    ro.y = 0.0003;
    rd.y = -rd.y;
  }
  float tSea = (uMode == 0 && rd.y < 0.0) ? -ro.y / rd.y : 1e9;
  float tT = marchTerrain(ro, rd, min(tSea, 80.0), pxa);
#ifdef DBG_MAT                            // dbg=mat: the ground mask as colour (r aa basalt, g scoria, b ash)
  vec3 q = ro + rd * max(tT, 0.0);
  fragColor = vec4(tT > 0.0 ? 0.3 * groundMask(q.xz, length(q.xz - VC)) + 0.02 : vec3(0.0), 1.0);
  return;
#endif
#ifdef DBG_LAND
  fragColor = vec4(vec3(tT > 0.0 ? 1.0 : 0.0), 1.0);
  return;
#endif
  vec3 bg;
  float tEnd;
  if (tT > 0.0) {
    tEnd = tT;
    bg = mix(hazeColor(rd), shadeTerrain(ro + rd * tT, rd, tT, pxa), exp(-HAZE * tT));
  } else if (tSea < 1e8) {
    tEnd = tSea;
    bg = mix(hazeColor(rd), shadeSea(ro, rd, tSea, pxa, fc), exp(-HAZE * tSea));
  } else {
    tEnd = 90.0;
    bg = skyColor(rd) + stars(rd);
  }
  vec4 ash = texture(uAsh, gl_FragCoord.xy / uRes) * uAshScale;
  bg = bg * ash.a + ash.rgb;
  bg += segLight(ro, rd, tEnd, pxa) + airGlow(ro, rd, tEnd);
  fragColor = vec4(bg, 1.0);
}
