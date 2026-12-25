// Sources: the painter's water film (up to 4 layers, one per channel, each with its own brush sweep and level)
// and drops (a gaussian of water and pigment) plus the impact rings (outward impulse on the film).
#include "../common.glsl"
uniform vec2 uRes;
uniform sampler2D uA, uU, uFilm, uFilm2;
uniform float uFL[5];          // per mass: target water level
uniform float uFP[5];          // per mass: pigment concentration the wet brush carries
uniform float uFS[5];          // per mass: brush position 0..1.2 across x (soft edge)
uniform float uFilmRate;
uniform vec4 uDropA[8];        // x, y (cells, y up), sigma (cells), volume
uniform vec4 uDropB[8];        // pigment concentration, 0, 0, 0
uniform int uNDrops;
uniform vec4 uRing[4];         // x, y, radius (cells), strength (cells/step)
uniform int uNRing;
layout(location = 0) out vec4 oA;
layout(location = 1) out vec4 oU;
void main() {
  vec2 fc = gl_FragCoord.xy, uv = fc / uRes;
  vec4 A = texture(uA, uv), U = texture(uU, uv);
  vec4 F = texture(uFilm, uv), F2 = texture(uFilm2, uv);
  float fm[5] = float[5](F.r, F.g, F.b, F2.r, F2.g);
  for (int k = 0; k < 5; k++) {
    float inj = fm[k] * uFL[k] * (1. - smoothstep(uFS[k] - .05, uFS[k], uv.x)) * smoothstep(uFS[k] - .22, uFS[k] - .15, uv.x);   // only the band under the moving brush
    float dw = uFilmRate * max(0., inj - A.r) * step(.001, inj);
    A.r += dw; A.g += dw * uFP[k];
  }
  for (int i = 0; i < 8; i++) {
    if (i >= uNDrops) break;
    vec2 d = fc - uDropA[i].xy;
    float g = exp(-dot(d, d) / (2. * uDropA[i].z * uDropA[i].z));
    A.r += uDropA[i].w * g;
    A.g += uDropB[i].x * uDropA[i].w * g * (1. - uDropB[i].y);
    A.b += uDropB[i].x * uDropA[i].w * g * uDropB[i].y;        // a small droplet stains where it lands
  }
  for (int i = 0; i < 4; i++) {
    if (i >= uNRing) break;
    vec2 d = fc - uRing[i].xy; float r = length(d);
    float ang = atan(d.y, d.x);
    float scal = 1. + .55 * (noise(vec2(ang * 3. + uRing[i].z * .05, uRing[i].x)) - .5) * 2.;   // scalloped, uneven
    U.xy += (d / max(r, .5)) * uRing[i].w * scal * exp(-pow((r - uRing[i].z) / 3.2, 2.));
  }
  oA = A; oU = U;
}
