// The inked sheet in relief under a raking light: height ray-marched (the sheet is tilted a little), normal from
// the height, soft shadow marched toward the light, cavity occlusion; ink pools in the hollows. Same paper, same
// pigment as the flat movement -- nothing is overlaid.
#include "common.glsl"
uniform vec2 uRes;
uniform sampler2D uH, uInk, uEmb;
uniform float uLightAng, uLightElev, uTilt, uAmb, uInkGain, uWetDark, uShadow, uAO, uCavity;
uniform vec3 uGlint;          // x: position 0..1.3 across the chop, y: strength, z: hue offset
uniform vec4 uChop;           // x0, y0, x1, y1 of the emboss (px, y up) for the glint band
out vec4 fragColor;

float Hs(vec2 dp) { return textureLod(uH, dp / uRes, 0.).r; }
vec3 hsl2rgb(float h, float s, float l) {
  vec3 k = mod(vec3(0., 8., 4.) + h / 30., 12.);
  float a = s * min(l, 1. - l);
  return l - a * max(vec3(-1.), min(min(k - 3., 9. - k), vec3(1.)));
}

void main() {
  vec2 dp = gl_FragCoord.xy;
  // ray from the camera through this pixel down to the surface; the tilt moves what we see with its height
  vec2 tilt = vec2(0., uTilt);
  float Hmax = 110.;
  vec2 hit = dp; float z = Hmax;
  float t = 0., stepL = Hmax / 36.;
  float prevD = 1., prevT = 0.;
  for (int i = 0; i < 36; i++) {
    t += stepL;
    vec2 q = dp + tilt * t;
    float d = (Hmax - t) - Hs(q);
    if (d < 0.) { float k = prevD / (prevD - d); t = mix(prevT, t, k); break; }
    prevD = d; prevT = t;
  }
  hit = dp + tilt * t; z = Hmax - t;
  vec2 hu = hit / uRes;
  float h0 = Hs(hit), hx = Hs(hit + vec2(1.5, 0.)), hxm = Hs(hit - vec2(1.5, 0.)), hy = Hs(hit + vec2(0., 1.5)), hym = Hs(hit - vec2(0., 1.5));
  vec3 N = normalize(vec3(-(hx - hxm) / 3., -(hy - hym) / 3., 1.));
  float cE = cos(uLightElev), sE = sin(uLightElev);
  vec3 L = vec3(cos(uLightAng) * cE, sin(uLightAng) * cE, sE);
  float diff = clamp(dot(N, L) / sE, 0., 2.2);
  // soft shadow toward the light over the height field
  float sh = 1.;
  vec2 ld = L.xy / max(L.z, .05);
  for (int i = 1; i <= 26; i++) {
    float s = 1.5 + float(i) * float(i) * .32;                   // 1.8 .. 218 px, denser near
    float hr = h0 + 1.4 + s * (L.z / length(L.xy));
    float hh = Hs(hit + normalize(L.xy) * s);
    sh = min(sh, clamp(.5 + 9. * (hr - hh) / (s + 6.), 0., 1.));
  }
  sh = mix(1., sh, uShadow);
  // cavity: hollows (lower than their surroundings) are darker and hold more ink
  float hb = textureLod(uH, hu, 4.5).r;
  float cav = clamp((hb - h0) / 14., 0., 1.);
  float ao = 1. - uAO * cav;
  float shade = (uAmb + (1. - uAmb) * diff * sh) * ao;
  vec3 paper = PAPER * shade;
  paper *= 1. + .02 * dot(hu - .5, vec2(cos(uLightAng), sin(uLightAng))) * 2.;
  vec4 I = texture(uInk, hu);
  float Df = 0.;
  for (int i = 0; i < 8; i++) { float a = float(i) * .7854 + .3; Df += texture(uInk, hu + vec2(cos(a), sin(a)) * 13. / uRes).r; }
  Df /= 8.;
  float D = (I.r + .8 * max(0., I.r - Df) * (1. - smoothstep(.6, 2., I.r))) * (1. + uCavity * cav);
  float a = 1. - exp(-D * uInkGain);
  vec3 col = paper * mix(vec3(1.), INK / PAPER, a);
  col *= 1. - uWetDark * smoothstep(.0, .5, I.g) * (1. - smoothstep(.2, 1.5, D));
  // the single brand glint: a band running along the edge of the blind emboss, once
  float e = texture(uEmb, hu).r;
  float eg = length(vec2(texture(uEmb, hu + vec2(2., 0.) / uRes).r - texture(uEmb, hu - vec2(2., 0.) / uRes).r, texture(uEmb, hu + vec2(0., 2.) / uRes).r - texture(uEmb, hu - vec2(0., 2.) / uRes).r));
  float cx = (hit.x - uChop.x) / max(uChop.z - uChop.x, 1.);
  float band = smoothstep(.3, .0, abs(cx - uGlint.x));
  float edge = smoothstep(.02, .22, eg) * smoothstep(0., .02, e + eg);
  float hue = mod(cx * 300. + uGlint.z, 360.);
  col = mix(col, hsl2rgb(hue, .88, .55), clamp(edge * band * uGlint.y, 0., .92));
  fragColor = vec4(clamp(col, 0., 1.), 1.);
}
