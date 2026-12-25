// Post passes, selected by a #define the loader prepends: DOWN, UP, FINAL.
precision highp float;

uniform sampler2D uSrc;
uniform vec2 uTexel;       // texel size of uSrc
uniform vec2 uDst;         // target size in pixels
out vec4 fragColor;

#ifdef DOWN
// 13-tap downsample (Jimenez 2014); the first level divides out the sample count.
uniform float uScale;
void main() {
  vec2 uv = gl_FragCoord.xy / uDst;
  vec2 t = uTexel;
  vec3 a = texture(uSrc, uv + t * vec2(-2, 2)).rgb, b = texture(uSrc, uv + t * vec2(0, 2)).rgb;
  vec3 c = texture(uSrc, uv + t * vec2(2, 2)).rgb, d = texture(uSrc, uv + t * vec2(-2, 0)).rgb;
  vec3 e = texture(uSrc, uv).rgb, f = texture(uSrc, uv + t * vec2(2, 0)).rgb;
  vec3 g = texture(uSrc, uv + t * vec2(-2, -2)).rgb, h = texture(uSrc, uv + t * vec2(0, -2)).rgb;
  vec3 i = texture(uSrc, uv + t * vec2(2, -2)).rgb;
  vec3 j = texture(uSrc, uv + t * vec2(-1, 1)).rgb, k = texture(uSrc, uv + t * vec2(1, 1)).rgb;
  vec3 l = texture(uSrc, uv + t * vec2(-1, -1)).rgb, m = texture(uSrc, uv + t * vec2(1, -1)).rgb;
  vec3 s = e * 0.125 + (a + c + g + i) * 0.03125 + (b + d + f + h) * 0.0625 + (j + k + l + m) * 0.125;
  fragColor = vec4(min(s * uScale, vec3(4000.0)), 1.0);
}
#endif

#ifdef UP
// 3x3 tent upsample, blended additively onto the next larger level.
void main() {
  vec2 uv = gl_FragCoord.xy / uDst;
  vec2 t = uTexel;
  vec3 s = texture(uSrc, uv).rgb * 4.0;
  s += (texture(uSrc, uv + vec2(t.x, 0)).rgb + texture(uSrc, uv - vec2(t.x, 0)).rgb +
        texture(uSrc, uv + vec2(0, t.y)).rgb + texture(uSrc, uv - vec2(0, t.y)).rgb) * 2.0;
  s += texture(uSrc, uv + t).rgb + texture(uSrc, uv - t).rgb +
       texture(uSrc, uv + vec2(t.x, -t.y)).rgb + texture(uSrc, uv + vec2(-t.x, t.y)).rgb;
  fragColor = vec4(s / 16.0, 1.0);
}
#endif

#ifdef FINAL
uniform sampler2D uBloom;
uniform float uScale;      // 1 / sample count
uniform float uExpo;
uniform float uBloomK;
uniform float uSeed;
uniform float uLinear;     // 1: uSrc is smaller than the target (a low-resolution preview): filter it up

const mat3 ACES_IN = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777);
const mat3 ACES_OUT = mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602);

vec3 aces(vec3 v) {
  v = ACES_IN * v;
  vec3 a = v * (v + 0.0245786) - 0.000090537;
  vec3 b = v * (0.983729 * v + 0.4329510) + 0.238081;
  return clamp(ACES_OUT * (a / b), 0.0, 1.0);
}

vec3 toSrgb(vec3 c) {
  return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
}

float h12(vec2 p) {
  vec3 p3 = fract(vec3(p.xyx) * 0.1031);
  p3 += dot(p3, p3.yzx + 33.33);
  return fract((p3.x + p3.y) * p3.z);
}

void main() {
  vec2 uv = gl_FragCoord.xy / uDst;
  vec3 hdr = (uLinear > 0.5 ? texture(uSrc, uv).rgb : texelFetch(uSrc, ivec2(gl_FragCoord.xy), 0).rgb) * uScale;
  vec3 bloom = texture(uBloom, uv).rgb;
  vec3 c = mix(hdr, bloom, uBloomK) * exp2(uExpo);
  vec2 q = uv - 0.5;
  c *= 1.0 - 0.32 * dot(q, q) * 1.6;
  c = toSrgb(aces(c));
  float g = h12(gl_FragCoord.xy + uSeed) + h12(gl_FragCoord.xy * 1.37 + uSeed + 11.0) - 1.0;
  c += g * (0.012 + 0.02 * (1.0 - c.g)) ;
  fragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
#endif
