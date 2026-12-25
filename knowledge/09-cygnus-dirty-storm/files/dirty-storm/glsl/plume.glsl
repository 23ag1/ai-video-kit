// Rocket exhaust plume: thousands of gaussian blobs built on the CPU (plume.js),
// each integrated analytically along the view ray. Rendered once, at full size.

uniform highp sampler2D uBlobs;
uniform int uCount;
uniform vec4 uCone;          // xyz: mean direction, w: cos of the half-angle that holds the plume
uniform vec3 uRo;
uniform float uGain;
uniform float uExt;
out vec4 fragColor;

// Sunlight that grazes the Earth's limb: red right above the shadow, white higher up.
vec3 sunlit(float h) {
  vec3 c = mix(vec3(1.0, 0.20, 0.05), vec3(1.0, 0.52, 0.18), smoothstep(0.0, 9.0, h));
  c = mix(c, vec3(1.0, 0.82, 0.58), smoothstep(7.0, 32.0, h));
  c = mix(c, vec3(0.90, 0.95, 1.0), smoothstep(30.0, 85.0, h));
  return c * mix(0.22, 1.0, smoothstep(-1.0, 22.0, h));
}

void main() {
  vec3 rd = cameraRay(gl_FragCoord.xy);
  if (dot(rd, uCone.xyz) < uCone.w) { fragColor = vec4(0.0); return; }
  float cs = dot(rd, SUN);
  float ph = 4.0 * PI * (0.7 * hg(cs, 0.6) + 0.3 * hg(cs, 0.0));
  vec3 em = vec3(0.0);
  float tau = 0.0;
  for (int i = 0; i < uCount; i++) {
    ivec2 ia = ivec2((2 * i) & 4095, (2 * i) >> 12);
    vec4 a = texelFetch(uBlobs, ia, 0);
    vec3 c = a.xyz - uRo;
    float tc = dot(c, rd);
    vec3 pp = c - rd * tc;
    float b2 = dot(pp, pp), s2 = a.w * a.w;
    if (tc < 0.0 || b2 > 18.0 * s2) continue;
    vec4 b = texelFetch(uBlobs, ia + ivec2(1, 0), 0);   // mass, lit, height over the shadow, kind
    float col = b.x * exp(-0.5 * b2 / s2) / (6.2831853 * s2);
    vec3 lc;
    if (b.w > 1.5) {
      lc = vec3(1.0, 0.80, 0.55) * 40.0;                 // engine glow
    } else {
      vec3 sc = sunlit(b.z);
      if (b.w > 0.5) sc *= vec3(0.86, 0.95, 1.12);        // expanded shells scatter bluer
      lc = sc * b.y * ph + vec3(0.009, 0.011, 0.016) * (1.0 - b.y);
      tau += col * uExt;
    }
    em += col * lc;
  }
  fragColor = vec4(em * uGain, tau);
}
