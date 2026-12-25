// Shared GLSL for fx.js: vertex shader, cover-fit pass, stats pass, and the common header/helpers every effect gets.
// Texture convention: everything is bottom-up (UNPACK_FLIP_Y on upload), uv=(0,0) is bottom-left, "down the screen" = -v.

export const VERT = `#version 300 es
void main(){ vec2 p = vec2((gl_VertexID<<1)&2, gl_VertexID&2); gl_Position = vec4(p*2.-1., 0., 1.); }`;

// Cover-fit the source into the base render target. uScale shrinks the sampled window (cover crop).
export const COVER_FS = `#version 300 es
precision highp float;
uniform sampler2D uSrc; uniform vec2 uRes; uniform vec2 uScale; out vec4 o;
void main(){ vec2 uv = gl_FragCoord.xy/uRes; o = vec4(texture(uSrc, (uv-.5)*uScale+.5).rgb, 1.); }`;

// Stats pass: heavily blurred luma sampled to a tiny target; read back on CPU for percentiles.
export const STATS_FS = `#version 300 es
precision highp float;
uniform sampler2D uBase; uniform vec2 uRes; uniform float uLod; out vec4 o;
void main(){ vec3 c = textureLod(uBase, gl_FragCoord.xy/uRes, uLod).rgb;
  float L = mix(dot(c, vec3(.299,.587,.114)), max(c.r,max(c.g,c.b)), .3); o = vec4(L, 0., 0., 1.); }`;

export const HEADER = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform sampler2D uBase;   // cover-fit photo (mipmapped)
uniform sampler2D uTmp;    // output of the effect's optional pre pass (mipmapped)
uniform sampler2D uNoise;  // 64x64 tiling blue noise (R)
uniform vec2 uRes; uniform float uT, uAmt, uNeg, uDark, uS, uGam, uLC;
uniform uint uSeedI; uniform vec4 uStat; // uStat = lo, hi (luma levels from auto-levels), median, unused
out vec4 oCol;
const float PI = 3.14159265;
const vec3 INK = vec3(.043,.043,.047), PAPER = vec3(.937,.910,.839);
const vec3 PINK = vec3(.9664,.1936,.6316), BLUE = vec3(.1686,.2824,1.);

// ---- deterministic integer hash (no sin(): identical on every GPU) ----
uint hu(uint x){ x ^= x>>16; x *= 0x7feb352du; x ^= x>>15; x *= 0x846ca68bu; x ^= x>>16; return x; }
float rnd(vec2 p, float k){
  uvec2 q = uvec2(ivec2(floor(p)));
  uint h = hu(q.x*0x9e3779b1u ^ hu(q.y + 0x85ebca6bu ^ hu(uint(int(k)) + uSeedI*0x27d4eb2fu)));
  return float(h>>8) * (1./16777216.);
}
float rnd(vec2 p){ return rnd(p, 0.); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x), mix(rnd(i+vec2(0,1)),rnd(i+vec2(1,1)),f.x), f.y); }
float fbm(vec2 p){ float a=.5, s=0.; for(int i=0;i<4;i++){ s+=a*vnoise(p); p=p*2.03+17.1; a*=.5; } return s; }
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,s,-s,c); }

// ---- photo + tone helpers ----
vec3 photo(vec2 uv){ return texture(uBase, uv).rgb; }
float rawL(vec3 c){ return mix(dot(c, vec3(.299,.587,.114)), max(c.r,max(c.g,c.b)), .3); }
// auto-levels: stretch to the photo's own percentiles, gamma'd so the median lands on params.key
float lev(float L){ float x = clamp((L-uStat.x)/(uStat.y-uStat.x), 0., 1.); return pow(x, uGam); }
// leveled luminance 0..1 (1 = bright) with local contrast so dark night shots keep structure. lod = blur level.
float toneRaw(vec2 uv, float lod){
  float x = lev(rawL(textureLod(uBase, uv, lod).rgb));
  float b = lev(rawL(textureLod(uBase, uv, 5.5).rgb));
  x = clamp(x + uLC*(x-b), 0., 1.);
  return mix(x, x*x*(3.-2.*x), .35);
}
float tone(vec2 uv, float lod){ float x = toneRaw(uv, lod); return uNeg > .5 ? 1.-x : x; }
// colour version of the auto-levels: keeps hue, brightens by the same gain as the luma
vec3 stretch(vec3 c, float maxGain){ float L = rawL(c); return clamp(c * min(lev(L)/max(L,.01), maxGain), 0., 1.); }
float paperG(vec2 p){ return .5*vnoise(p/(1.3*uS)) + .3*vnoise(p/(3.1*uS)+9.) + .2*vnoise(p/(.9*uS)+3.); }
vec3 inkCol(){ return uDark > .5 ? PAPER : INK; }
vec3 paperCol(){ return uDark > .5 ? INK : PAPER; }
`;

export const MAIN_FX = `
void main(){
  vec2 p = gl_FragCoord.xy, uv = p/uRes; vec3 c = fx(uv, p);
#ifndef OWN_AMT
  c = mix(photo(uv), c, uAmt);
#endif
  oCol = vec4(clamp(c, 0., 1.), 1.);
}`;
export const MAIN_PRE = `void main(){ vec2 p = gl_FragCoord.xy; oCol = preFx(p/uRes, p); }`;
