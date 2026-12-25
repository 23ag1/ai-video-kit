// The simulated sheet's ink (kit/inkpaper.js) laid over the painted layers, after their own diffusion — the layered
// renderer's spreading must not blur marks that already spread in the sheet. Carbon (loose in moving water, loose
// in the fibres, fixed) → tone, as in examples/inklab; a little more settles in the hollows of the felt. The sheet
// may run at a lower scale than the canvas (≤ s=2): it is read bilinearly by hand (float textures need not filter).
uniform vec2 uRes;
uniform vec2 uSimRes;
uniform sampler2D uPainted, uT2, uT3, uPaper;
uniform float uTone;
out vec4 o;
const vec3 INK = vec3(.075, .07, .065);

float carbonAt(ivec2 c) {
  c = clamp(c, ivec2(0), ivec2(uSimRes) - 1);
  vec4 s2 = texelFetch(uT2, c, 0), s3 = texelFetch(uT3, c, 0);
  return s2.b + s3.r + s3.g;
}

void main() {
  vec2 q = gl_FragCoord.xy / uRes * uSimRes - .5;
  ivec2 c = ivec2(floor(q));
  vec2 f = fract(q);
  float carbon = mix(mix(carbonAt(c), carbonAt(c + ivec2(1, 0)), f.x), mix(carbonAt(c + ivec2(0, 1)), carbonAt(c + ivec2(1, 1)), f.x), f.y);
  float h = texelFetch(uPaper, clamp(ivec2(q + .5), ivec2(0), ivec2(uSimRes) - 1), 0).g;
  float T = 1. - exp(-uTone * carbon * (1.08 - .16 * h));
  o = vec4(mix(texture(uPainted, gl_FragCoord.xy / uRes).rgb, INK, T), 1.);
}
