// Ash, steam and the lava fountain: thousands of gaussian puffs, lit on the CPU (world.js),
// composited front to back along each ray. uMirror renders their reflection in the sea.

uniform highp sampler2D uBlobs;   // per puff: (x, y, z, sigma), (radiance rgb, optical depth at the centre; < 0: glowing)
uniform int uCount;
uniform vec4 uCone;               // xyz: mean direction, w: cos of the half-angle that holds every puff
uniform float uMirror;
uniform float uExt;
out vec4 fragColor;

void main() {
  vec3 rd = cameraRay(gl_FragCoord.xy);
  vec3 ro = vec3(0.0, CAM_Y, 0.0);
  float pxa = uFovY / uRes.y;
  vec3 cone = uCone.xyz;
  float sgn = 1.0, tMin = 0.0, tMax;
  if (uMirror > 0.5) {
    // The reflection is the mirrored world seen beyond the water surface.
    if (rd.y > -1e-4) { fragColor = vec4(0.0, 0.0, 0.0, 1.0); return; }
    sgn = -1.0;
    cone.y = -cone.y;
    tMin = -ro.y / rd.y;
  }
  if (dot(rd, cone) < uCone.w) { fragColor = vec4(0.0, 0.0, 0.0, 1.0); return; }

  if (uMirror > 0.5) {
    vec3 p = ro + rd * tMin;
    p.y = 0.0003;
    float th = marchTerrain(p, vec3(rd.x, -rd.y, rd.z), 80.0, pxa);
    tMax = th > 0.0 ? tMin + th : 200.0;
  } else {
    float ts = rd.y < 0.0 ? -ro.y / rd.y : 1e9;
    float th = marchTerrain(ro, rd, min(ts, 80.0), pxa);
    tMax = th > 0.0 ? th : min(ts, 200.0);
  }

  vec3 L = vec3(0.0);
  float T = 1.0;
  for (int i = 0; i < uCount; i++) {
    ivec2 ia = ivec2((2 * i) & 4095, (2 * i) >> 12);
    vec4 a = texelFetch(uBlobs, ia, 0);
    vec3 c = vec3(a.x, a.y * sgn, a.z) - ro;
    float tc = dot(c, rd);
    if (tc < tMin - 3.0 * a.w || tc > tMax + 3.0 * a.w) continue;
    vec3 pp = c - rd * tc;
    float b2 = dot(pp, pp), s2 = a.w * a.w;
    if (b2 > 16.0 * s2) continue;
    vec4 b = texelFetch(uBlobs, ia + ivec2(1, 0), 0);
    float g = exp(-0.5 * b2 / s2) * smoothstep(tMax + a.w, tMax - a.w, tc);
    if (b.w > 0.0) {
      float k = 1.0 - exp(-b.w * g * uExt);
      L += T * b.rgb * k;
      T *= 1.0 - k;
      if (T < 0.003) { T = 0.0; break; }
    } else {
      L += T * b.rgb * g;
    }
  }
  fragColor = vec4(L, T);
}
