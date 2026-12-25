#version 300 es
precision highp float;
// An ink bird: a dot and two brushed wings. Phase runs the flap cycle  \·/  ~·~  -·-  /·\  -·-  ~·~ ; `simplify`
// turns the brushwork (curl, taper, dry tips) into the plain homepage glyph shapes -- still ink, never a font.
in vec2 vL; in vec4 vP; in vec4 vQ; in vec2 vFC;
uniform vec3 uTint;
out vec4 o;
float hh(float n) { return fract(sin(n * 127.1 + 311.7) * 43758.5453); }
float n1(float x, float s) { float i = floor(x), f = x - i; f = f * f * (3. - 2. * f); return mix(hh(i + s * 7.1), hh(i + 1. + s * 7.1), f); }

// distance to a tapered segment; returns (distance minus radius, arc position 0..1 along the whole wing)
vec2 seg(vec2 p, vec2 a, vec2 b, float r0, float r1, float s0, float s1) {
  vec2 pa = p - a, ba = b - a;
  float h = clamp(dot(pa, ba) / dot(ba, ba), 0., 1.);
  float d = length(pa - ba * h) - mix(r0, r1, h);
  return vec2(d, mix(s0, s1, h));
}

void main() {
  float hs = vQ.x, seed = vQ.y, curl = vQ.z, rw = vQ.w;
  float phase = vP.x, simp = vP.y, tone = vP.z, alpha = vP.w;
  float f = cos(6.28318 * phase);                       // +1 wings up, -1 wings down
  vec2 p = vec2(abs(vL.x), vL.y);                       // mirror: one wing
  p.y += .04 * vL.x * sign(curl);                       // one wing a touch higher than the other
  float wav = (1. - f * f) * .38 * mix(1., .7, simp);
  float a1 = f * .78 + wav, a2 = f * .78 - wav * 1.1 + curl * .5 * (1. - simp) * (1. - abs(f) * .4);
  // the homepage glyph set as poses: \·/  ~·~  -·-  /·\  -·-  ~·~   (wings: angle of the stroke, wave)
  float k6 = phase < .30 ? 0. : phase < .40 ? 1. : phase < .50 ? 2. : phase < .80 ? 3. : phase < .90 ? 4. : 5.;   // the reel, V and ^ held longer than the passes
  float gA[6] = float[6](.82, .0, .0, -.82, .0, .0);
  float gW[6] = float[6](0., .55, 0., 0., 0., .55);
  float ga = gA[int(k6)], gw = gW[int(k6)];
  a1 = mix(a1, ga + gw, simp); a2 = mix(a2, ga - gw, simp);
  float L1 = .5, L2 = .5;
  vec2 S = vec2(.2, 0.);
  vec2 E = S + L1 * vec2(cos(a1), sin(a1));
  vec2 T = E + L2 * vec2(cos(a2), sin(a2));
  // brush: pressed and thick at the shoulder, thinning to a dry tip; the glyph form is an even stroke
  float rS = rw * mix(1.05, .8, simp), rE = rw * mix(.7, .72, simp), rT = rw * mix(.12, .62, simp);
  vec2 d1 = seg(p, S, E, rS, rE, 0., .5), d2 = seg(p, E, T, rE, rT, .5, 1.);
  vec2 dw = d1.x < d2.x ? d1 : d2;
  float body = length(vL) - mix(.1, .085, simp);
  float d = min(dw.x, body);
  // brush edge: soft, a little wetter near the shoulder; a hair of bleed at large sizes
  float aa = max(.7 / hs, .02);
  float soft = aa + mix(.035, .0, simp) * smoothstep(8., 40., hs);
  float cov = 1. - smoothstep(-soft, soft, d);
  // dry brush on the tip of an ink bird: streaks run along the wing
  float s = dw.y;
  float streak = n1(s * 9. + p.y * 40. + seed, seed) * .6 + n1(s * 23. + seed, seed + 2.) * .4;
  float dry = (1. - simp) * smoothstep(.45, 1., s) * smoothstep(.35, .85, streak);
  cov *= 1. - .85 * dry * (dw.x < body ? 1. : 0.);
  // pooled rim for big wet marks
  float rim = (1. - simp) * smoothstep(-soft * 3., -soft, d) * (1. - smoothstep(-soft, 0., d)) * smoothstep(10., 50., hs) * .25;
  float dens = .9 + rim;
  vec3 ink = vec3(.102, .102, .090);
  vec3 mist = vec3(.76, .75, .72);
  vec3 col = mix(ink, mist, clamp(tone, 0., 1.));
  // the ink sits on the fibres: a little lighter where a fibre stands up
  float a = clamp(cov * alpha * dens, 0., 1.);
  o = vec4(col * uTint, a);
}
