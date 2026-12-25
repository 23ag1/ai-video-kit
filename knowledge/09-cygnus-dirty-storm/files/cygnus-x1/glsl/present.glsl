// HDR -> display: exposure, hue-preserving ACES blended with per-channel ACES, highlight desaturation, light grain.
uniform sampler2D uHdr, uBloom;
uniform vec2 uRes;
uniform float uInvN, uEv, uBloomK, uGrain, uSeed;
out vec4 o;
vec3 aces(vec3 x) { return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
vec3 srgb(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
float hsh(vec2 p, float s) { return fract(sin(dot(p + s, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec3 c = (texture(uHdr, uv).rgb * uInvN + texture(uBloom, uv).rgb * uBloomK) * uEv;
  float m0 = max(c.r, max(c.g, c.b));
  c = mix(c, vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), 0.15 * smoothstep(0.8, 8.0, m0));
  float m = max(c.r, max(c.g, c.b)) + 1e-6;
  vec3 col = mix(c * (aces(vec3(m)).x / m), aces(c), 0.20);
  vec2 q = uv * 2.0 - 1.0;
  col *= 1.0 - 0.14 * dot(q, q) * 0.5;
  col = srgb(col);
  float g = hsh(gl_FragCoord.xy, uSeed) + hsh(gl_FragCoord.yx + 7.1, uSeed + 3.3) - 1.0;   // triangular: also dithers the 8-bit output
  col += g * uGrain * (0.35 + 0.65 * sqrt(max(col, 0.0)));
  o = vec4(clamp(col, 0.0, 1.0), 1.0);
}
