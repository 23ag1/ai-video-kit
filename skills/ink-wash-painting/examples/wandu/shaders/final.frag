// Per frame: the reveal (the painting appearing on blank paper, kit/glsl/reveal.glsl), then only a faint haze
// drifts: the evening mist along the hills' foot and over the river.
#include "common.glsl"
#include "kit/atmos.glsl"
#include "kit/reveal.glsl"
uniform vec2 uRes;
uniform sampler2D uFull;
uniform sampler2D uWashes;
uniform sampler2D uBlank;
uniform sampler2D uTimeI;
uniform sampler2D uDepth;
uniform float uTime;
uniform float uProgress;     // reveal progress (unclamped; ≥ ~1.6 = finished)
uniform float uFx;           // the mist drift fades in once the painting is finished
out vec4 fragColor;

void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  vec2 p = designPos(gl_FragCoord.xy, uRes, DESIGN);
  float sc = uRes.x / DESIGN.x;
  // the inscription and its seal (upper left) are written strictly last
  float last = 1. - smoothstep(1., 1.3, length((p - INSCRIPTION.xy) / INSCRIPTION.zw));
  vec3 c = uProgress > 2. ? texture(uFull, uv).rgb : revealPainting(uBlank, uWashes, uFull, uTimeI, uv, p, uRes, sc, uProgress, last, .0038);
  float d = texture(uDepth, uv).r;
  float band = max(exp(-pow((p.y - 500.) / 50., 2.)), exp(-pow((p.y - 650.) / 60., 2.)) * smoothstep(420., 80., p.x));
  float drift = smoothstep(.55, .85, mistDrift(p, uTime, vec2(.0035, .02), .006));
  c = mix(c, MIST, drift * band * smoothstep(.25, .6, d) * .35 * uFx);
  fragColor = vec4(c, 1.);
}
