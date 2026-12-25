// par.glsl.js - shaders for fx.parallax (2.5D depth displacement) and fx.melt (datamosh-style prev->next blend). Same conventions as common.glsl.js
// (bottom-up textures, uv=(0,0) bottom-left). Imported by fx.js only.

// Parallax: heightfield ray-march (parallax-occlusion style). Camera offset uOff (output-uv units) shifts each pixel by uOff*(depth-focus);
// near objects slide over far ones and the background is revealed behind them instead of rubber-stretching.
export const PAR_FS = `#version 300 es
precision highp float;
uniform sampler2D uSrc, uDepth; uniform vec2 uRes, uWin, uCen, uOff; uniform float uZoom, uFocus, uHasD, uLod;
out vec4 o;
vec2 mapq(vec2 q){ return clamp(uCen + (q-.5)*uWin/uZoom, vec2(.002), vec2(.998)); }
float D(vec2 q){ return textureLod(uDepth, mapq(q), uLod).r; }
void main(){
  vec2 uv = gl_FragCoord.xy/uRes, q = uv;
  if (uHasD > .5) {
    const int N = 28; const float st = 1./float(N);
    vec2 qPrev = uv - uOff*(1.-uFocus); float dPrev = D(qPrev) - 1.; vec2 qHit = uv - uOff*(0.-uFocus); bool hit = false;
    for (int i = 1; i <= N; i++) {
      float h = 1. - float(i)*st; vec2 qi = uv - uOff*(h-uFocus); float di = D(qi) - h;
      if (!hit && di >= 0.) { float t = dPrev/(dPrev-di); qHit = mix(qPrev, qi, clamp(t, 0., 1.)); hit = true; }
      qPrev = qi; dPrev = di;
    }
    q = qHit;
  }
  vec2 g0 = mapq(uv);
  o = vec4(textureGrad(uSrc, mapq(q), dFdx(g0), dFdy(g0)).rgb, 1.);
}`;

// Melt: the old frame (uA) is dragged down / sideways in 2D blocks by per-block motion vectors (noise + luminance), streaked over a few taps with the
// colour channels dragged by slightly different amounts (colour bleed); blocks flip to the new frame (uB) at staggered thresholds (top first) and the new
// frame flows into place from above. uP: 0 = old frame exactly, 1 = new frame exactly.
export const MELT_FS = `#version 300 es
precision highp float; precision highp int;
uniform sampler2D uA, uB; uniform vec2 uRes; uniform float uP, uS, uSeed, uBlock, uDrag;
out vec4 o;
uint hu(uint x){ x ^= x>>16; x *= 0x7feb352du; x ^= x>>15; x *= 0x846ca68bu; x ^= x>>16; return x; }
float hh(vec2 p, float k){ uvec2 q = uvec2(ivec2(floor(p)) + ivec2(4096)); uint h = hu(q.x*0x9e3779b1u ^ hu(q.y + 0x85ebca6bu ^ hu(uint(k*7.) + uint(uSeed)*0x27d4eb2fu))); return float(h>>8) * (1./16777216.); }
vec3 smp(sampler2D t, vec2 pd){ return texture(t, clamp(vec2(pd.x/uRes.x, 1.-pd.y/uRes.y), .001, .999)).rgb; }
float lum(vec3 c){ return dot(c, vec3(.299,.587,.114)); }
vec3 drag(sampler2D t, vec2 pd, vec2 mv){          // 10 taps along the vector; R/G/B dragged by 1.0 / 1.12 / 1.26 of it
  vec3 s = vec3(0.);
  for (int i = 0; i < 10; i++) { float f = float(i)/9.;
    s.r += smp(t, pd - mv*f).r; s.g += smp(t, pd - mv*f*1.12).g; s.b += smp(t, pd - mv*f*1.26).b; }
  return s/10.;
}
void main(){
  vec2 pd = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  float m = uP; vec3 a0 = smp(uA, pd);
  if (m <= 0.) { o = vec4(a0, 1.); return; }
  float bs = uBlock*uS; vec2 b = floor(pd/bs), sb = floor(pd/(bs*.34));
  float n1 = hh(b,1.), n2 = hh(b,2.), n3 = hh(b,3.), m2 = hh(sb,5.);
  float yn = pd.y/uRes.y, la = lum(a0);
  float cn = hh(vec2(floor(pd.x/(9.*uS)), 0.), 6.), cn2 = hh(vec2(floor(pd.x/(41.*uS)), 0.), 8.);
  float thr = clamp(.06 + .10*n1 + .50*yn + .22*cn + .10*cn2 + .04*la, .05, .97);      // ragged drip front: top first, per-column lag
  // block motion vector (px, y down): mostly down, a little sideways; brighter pixels drag further
  vec2 mv = vec2((n2-.5)*.16*uRes.x, (.30+.70*n3)*.42*uRes.y) * uDrag * (.55 + .9*la) * (.85 + .3*m2);
  float g = m*m*(3.-2.*m);
  float gl = smoothstep(0., 1., clamp((m - (thr - .38))/.38, 0., 1.));      // pixels about to flip are dragged the most
  vec3 ca = drag(uA, pd, mv*max(gl, g*.25));
  float age = clamp((m-thr)/max(1.-thr, .22), 0., 1.); age = max(age, smoothstep(.9, 1., m));
  vec2 mvB = mv*(1.-age)*(1.-age);
  vec3 cb = vec3(0.);
  for (int i = 0; i < 4; i++) { float f = float(i)/3.; vec2 d = mvB*f;
    cb.r += smp(uB, pd + d).r; cb.g += smp(uB, pd + d*1.12).g; cb.b += smp(uB, pd + d*1.26).b; }
  cb /= 4.;
  float w = smoothstep(thr-.015, thr+.015, m);
  vec3 c = mix(ca, cb, w);
  float bleed = (1.-age*w) * smoothstep(0., .25, m) * 1. + (1.-smoothstep(.0, .35, age))*w*.8;
  bleed = clamp(bleed, 0., 1.) * (1. - smoothstep(.92, 1., m));
  c = mix(vec3(lum(c)), c, 1. + .9*bleed);
  c += (n1-.5) * .10 * bleed * vec3(1., .55, .85);
  o = vec4(clamp(c, 0., 1.), 1.);
}`;
