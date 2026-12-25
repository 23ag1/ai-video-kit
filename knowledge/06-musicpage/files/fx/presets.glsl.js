// Print presets: flat 2-colour (or 2-ink) looks. All run auto-levels (stats:true) so dark night photos keep structure.
// params: [name, default, enumMap?]. Pixel sizes are given for a 1080-wide frame and multiplied by uS = W/1080 in GLSL.
// Common to all: neg (tone inverted -> bitmap negative), amt (mix photo -> print), lc (local contrast), key (median target).
// bit1/newsprint/engrave/linocut/xerox also take dark:1 (swap ink/paper colours, positive image: light ink on black).

// Round-dot halftone on a rotated grid. Needs `float layerCov(vec2 uv, int layer)` (ink coverage 0..1) defined first.
const HT = `
float dotR(float c){ return c < .785 ? sqrt(max(c,0.)/PI) : mix(.5, .7072, (c-.785)/.215); }
float halftoneAA(vec2 p, float cell, float ang, int layer){
  mat2 R = rot(ang); mat2 Ri = transpose(R); vec2 pr = R*p; vec2 gc = floor(pr/cell)+.5; float cov = 0.;
  for (int j=-1;j<=1;j++) for (int i=-1;i<=1;i++){
    vec2 cc = (gc+vec2(i,j))*cell; float c = layerCov((Ri*cc)/uRes, layer);
    cov = max(cov, clamp(.5 - (length(pr-cc) - dotR(c)*cell), 0., 1.));
  } return cov; }
`;

const bit1 = {
  params: [['cell', 2], ['shimmer', 0]], stats: true,
  frag: `
vec3 fx(vec2 uv, vec2 p){
  float cell = max(1., floor(p_cell*uS+.5));
  vec2 q = floor(p/cell);
  float x = tone((q+.5)*cell/uRes, log2(cell));
  float k = floor(uT*p_shimmer);
  vec2 off = vec2(rnd(vec2(k,1.)), rnd(vec2(k,2.)))*64. + vec2(float(uSeedI&63u), float((uSeedI>>6)&63u));
  float th = texture(uNoise, (q+off+.5)/64.).r;
  return x > th ? paperCol() : inkCol();
}`};

const newsprint = {
  params: [['cell', 9], ['angle', 45], ['gain', 1]], stats: true,
  frag: `
float layerCov(vec2 uv, int layer){ return clamp((1. - tone(uv, log2(p_cell*uS)))*p_gain, 0., 1.); }
${HT}
vec3 fx(vec2 uv, vec2 p){
  float cell = p_cell*uS;
  float cov = halftoneAA(p, cell, radians(p_angle), 0);
  float g = paperG(p);
  cov = clamp(cov*(.9 + .2*vnoise(p/(.8*uS))) , 0., 1.);       // slight ink mottle
  vec3 paper = paperCol() * (.93 + .1*g);
  vec3 ink = inkCol() * (.9 + .25*g);
  return mix(paper, ink, cov);
}`};

const engrave = {
  params: [['pitch', 7], ['angle', 62], ['bend', 1.6], ['cross', 1]], stats: true,
  frag: `
vec3 fx(vec2 uv, vec2 p){
  float pitch = p_pitch*uS, a1 = radians(p_angle);
  float tb = tone(uv, 4.);                                  // smooth tone drives the line bending
  float wob = vnoise(p/(140.*uS)) - .5;
  vec2 n1 = vec2(cos(a1), sin(a1));
  float ph = dot(p, n1)/pitch + p_bend*(tb-.5)*2. + wob*1.2;
  float fr = fract(ph) - .5;
  vec2 pc = p - n1*(fr*pitch);                              // centre of this line: thickness is sampled here
  float t1 = tone(pc/uRes, 1.5);
  float h1 = pitch*.5*smoothstep(.03, .96, 1.-t1)*1.04;
  float cov = clamp(.5 - (abs(fr)*pitch - h1), 0., 1.);
  if (p_cross > .5){                                        // second hatch family in the darkest tones
    float a2 = a1 + radians(68.); vec2 n2 = vec2(cos(a2), sin(a2));
    float ph2 = dot(p, n2)/pitch + p_bend*(tb-.5)*1.4 + wob;
    float fr2 = fract(ph2) - .5;
    vec2 pc2 = p - n2*(fr2*pitch);
    float t2 = tone(pc2/uRes, 2.);
    float h2 = pitch*.5*smoothstep(.34, .02, t2)*.95;
    cov = max(cov, clamp(.5 - (abs(fr2)*pitch - h2), 0., 1.));
  }
  cov *= .88 + .12*vnoise(p/(.7*uS));
  vec3 paper = paperCol()*(.95 + .07*paperG(p));
  return mix(paper, inkCol(), clamp(cov,0.,1.));
}`};

const linocut = {
  params: [['rough', 1], ['gouge', 1]], stats: true,
  frag: `
vec3 fx(vec2 uv, vec2 p){
  vec2 w = vec2(fbm(p/(30.*uS)), fbm(p/(30.*uS)+31.7)) - .5;
  vec2 pw = p + w*10.*uS*p_rough;                           // carved, wobbly edges
  vec2 puv = pw/uRes;
  float t = tone(puv, 2.6);
  // gouge direction follows image contours, quantised to 8 bins so strokes read as separate cuts
  vec2 e = vec2(26.*uS)/uRes;
  vec2 gr = vec2(tone(puv+vec2(e.x,0.),5.5)-tone(puv-vec2(e.x,0.),5.5), tone(puv+vec2(0.,e.y),5.5)-tone(puv-vec2(0.,e.y),5.5));
  float ang = atan(gr.y, gr.x) + PI*.5;
  ang = mix(.55, ang, smoothstep(.004, .03, length(gr)));
  ang = floor(mod(ang, PI)/(PI/8.) + .5)*(PI/8.);
  vec2 d = vec2(cos(ang), sin(ang)), nrm = vec2(-d.y, d.x);
  float u = dot(pw, d), v = dot(pw, nrm);
  float s = .65*vnoise(vec2(u/(70.*uS), v/(4.4*uS))) + .35*vnoise(vec2(u/(30.*uS), v/(2.3*uS)+9.));
  s = smoothstep(.3, .7, s);
  float edge = (vnoise(pw/(2.4*uS)) - .5)*.08*p_rough;
  float m = pow(smoothstep(.14, .64, t + edge), 1.5);       // 0 = solid black, 1 = solid white; strokes only in between
  float white = mix(m, step(s, m), p_gouge);
  vec3 paper = paperCol()*(.96 + .06*paperG(p));
  return mix(inkCol(), paper, white);
}`};

const duotone = {
  params: [['gamma', 1], ['punch', .55]], stats: true,
  frag: `
vec3 fx(vec2 uv, vec2 p){
  float t = pow(tone(uv, .6), p_gamma);
  t = mix(t, smoothstep(.04, .96, t), p_punch);
  t += (rnd(p)-.5)/255.;
  return mix(vec3(.043,.043,.047), PINK, clamp(t,0.,1.));
}`};

const riso = {
  params: [['cell', 10], ['misreg', 4], ['grain', 1]], stats: true,
  frag: `
float layerCov(vec2 uv, int layer){
  float t = tone(uv, log2(p_cell*uS)); float dk = 1. - t;
  if (layer == 0) return smoothstep(.0, .9, dk);                       // pink: broad tones
  vec3 c = stretch(textureLod(uBase, uv, log2(p_cell*uS)).rgb, 3.);
  float cool = clamp(c.b - c.r*.8, 0., 1.);
  return clamp(smoothstep(.42, 1., dk)*1.1 + cool*.5*dk, 0., 1.);       // blue: shadows + cool areas
}
${HT}
vec3 fx(vec2 uv, vec2 p){
  float cell = p_cell*uS;
  vec2 mo = (vec2(rnd(vec2(3.,1.)), rnd(vec2(5.,2.))) - .5);
  vec2 offP = mo*2.*p_misreg*uS + vec2(1.5,-1.)*uS*p_misreg*.5;
  vec2 offB = -mo*1.6*p_misreg*uS - vec2(1.5,-1.)*uS*p_misreg*.5;
  float cp = halftoneAA(p - offP, cell, radians(15.), 0);
  float cb = halftoneAA(p - offB, cell, radians(75.), 1);
  float g = paperG(p);
  float mottleP = .86 + .2*vnoise(p/(2.2*uS)) , mottleB = .86 + .2*vnoise(p/(2.2*uS)+50.);
  float dropP = 1. - p_grain*step(.93, vnoise(p/(1.1*uS)+5.))*.5, dropB = 1. - p_grain*step(.93, vnoise(p/(1.1*uS)+77.))*.5;
  cp *= mottleP*dropP; cb *= mottleB*dropB;
  vec3 paper = paperCol() * (1. - p_grain*.07 + p_grain*.1*g);
  vec3 col = paper * mix(vec3(1.), PINK, clamp(cp,0.,1.)) * mix(vec3(1.), BLUE, clamp(cb,0.,1.));
  return col;
}`};

const xerox = {
  params: [['gen', 1]], stats: true, defs: { key: .55, lc: 1.2 },
  frag: `
vec3 fx(vec2 uv, vec2 p){
  float gen = clamp(p_gen, 0., 5.);
  float smear = (2. + 2.5*gen)*uS;
  float t = 0.;
  for (int i=0;i<7;i++) t += tone(uv + vec2(0., (float(i)-3.)*smear/3./uRes.y), .5 + .35*gen);
  t /= 7.;
  float n = (fbm(p/(3.*uS)) - .5)*(.28 + .1*gen) + (rnd(floor(p/uS)) - .5)*.12*gen;
  float th = .47 + .03*gen;
  float inkAmt = 1. - smoothstep(th-.05, th+.05, t + n);   // 1 = toner
  // toner dirt in the paper, pinholes in the solids
  float cell = 1.4*uS; vec2 q = floor(p/cell);
  float speck = step(1. - .0035*(1.+gen*1.6), rnd(q, 3.));
  float cloud = smoothstep(.66, .9, fbm(p/(46.*uS)+11.)) * step(.55, vnoise(p/(1.3*uS)));
  inkAmt = max(inkAmt, max(speck, cloud*clamp(.25*gen,0.,1.)));
  inkAmt *= 1. - step(1. - .004*(1.+gen), rnd(q, 9.));
  // vertical dust lines + dark copier-edge streaks
  float colId = floor(p.x/(1.3*uS));
  float line = step(.9965 - .0012*gen, rnd(vec2(colId, 4.))) * step(.3, vnoise(vec2(p.y/(330.*uS), colId*.13)));
  float dx = min(uv.x, 1.-uv.x)*uRes.x/uS, dy = min(uv.y, 1.-uv.y)*uRes.y/uS;
  float streakV = vnoise(vec2(p.x/(1.7*uS), p.y/(240.*uS)));
  float streakH = vnoise(vec2(p.x/(240.*uS), p.y/(1.7*uS)));
  float edgeV = exp(-dx/(26.+14.*gen)) * smoothstep(.25, .8, streakV) * (.5 + .25*gen);
  float edgeH = exp(-dy/(18.+10.*gen)) * smoothstep(.3, .85, streakH) * (.4 + .2*gen) * step(uv.y, .5);
  inkAmt = max(inkAmt, max(line, max(edgeV, edgeH)));
  vec3 paper = uDark > .5 ? INK : vec3(.95,.945,.925)*(.985 - .03*vnoise(p/(30.*uS)));
  vec3 ink = uDark > .5 ? vec3(.93,.92,.9) : vec3(.05,.05,.048);
  return mix(paper, ink, clamp(inkAmt, 0., 1.));
}`};

const popart = {
  params: [['cell', 17], ['levels', 4], ['line', 3.4]], stats: true,
  frag: `
float layerCov(vec2 uv, int layer){
  vec3 c = stretch(textureLod(uBase, uv, log2(p_cell*uS)).rgb, 4.);
  float L = dot(c, vec3(.3,.59,.11)); c = clamp(mix(vec3(L), c, 1.7), 0., 1.);
  if (uNeg > .5) c = 1. - c;
  float v = layer == 0 ? 1.-c.r : (layer == 1 ? 1.-c.g : 1.-c.b);
  v = smoothstep(.12, .9, v);
  return floor(v*p_levels + .5)/p_levels;
}
${HT}
float edgeAt(vec2 uv, float st){
  vec2 e = vec2(st)/uRes;
  float a = tone(uv+vec2(-e.x,e.y),1.8), b = tone(uv+vec2(0.,e.y),1.8), c = tone(uv+vec2(e.x,e.y),1.8);
  float d = tone(uv+vec2(-e.x,0.),1.8), f = tone(uv+vec2(e.x,0.),1.8);
  float g = tone(uv+vec2(-e.x,-e.y),1.8), h = tone(uv+vec2(0.,-e.y),1.8), i = tone(uv+vec2(e.x,-e.y),1.8);
  vec2 s = vec2((c+2.*f+i)-(a+2.*d+g), (a+2.*b+c)-(g+2.*h+i));
  return length(s);
}
vec3 fx(vec2 uv, vec2 p){
  float cell = p_cell*uS;
  float cc = halftoneAA(p, cell, radians(15.), 0), cm = halftoneAA(p, cell, radians(75.), 1), cy = halftoneAA(p, cell, 0., 2);
  vec3 paper = vec3(.96,.94,.87)*(.96+.06*paperG(p));
  vec3 col = paper * mix(vec3(1.), vec3(0.,.62,.88), cc) * mix(vec3(1.), vec3(.93,0.,.5), cm) * mix(vec3(1.), vec3(1.,.86,0.), cy);
  float t = toneRaw(uv, 2.);
  float kmin = min(layerCov(uv, 0), min(layerCov(uv, 1), layerCov(uv, 2)));   // grey component -> flat black plate (UCR)
  float k = max(smoothstep(.3, .17, t), smoothstep(.58, .8, kmin));
  float ed = smoothstep(.34, .62, edgeAt(uv, p_line*uS*.7));
  float line = max(ed, k);
  return mix(col, INK, clamp(line, 0., 1.));
}`};

const sobelPaper = {
  params: [['gain', 1.4], ['hatch', 1]], stats: true, defs: { lc: .5 },
  frag: `
float tn(vec2 uv){ return tone(uv, 2.3); }
vec3 fx(vec2 uv, vec2 p){
  vec2 e = vec2(1.6*uS)/uRes;
  float a=tn(uv+vec2(-e.x,e.y)), b=tn(uv+vec2(0.,e.y)), c=tn(uv+vec2(e.x,e.y)), d=tn(uv+vec2(-e.x,0.)), f=tn(uv+vec2(e.x,0.)), g=tn(uv+vec2(-e.x,-e.y)), h=tn(uv+vec2(0.,-e.y)), i=tn(uv+vec2(e.x,-e.y));
  float mag = length(vec2((c+2.*f+i)-(a+2.*d+g), (a+2.*b+c)-(g+2.*h+i)));
  float line = smoothstep(.07, .4, mag*p_gain);
  float t = tn(uv);
  vec2 q = rot(.78)*p;                                          // soft graphite hatching in the shadows
  float hl = smoothstep(.55, .0, abs(fract(q.y/(4.5*uS)) - .5)*2. - (1.-t)*1.2 + .3);
  float shade = p_hatch*hl*smoothstep(.55, .1, t)*.55;
  float grain = .75 + .5*vnoise(p/(.9*uS));
  float ink = clamp((line*.95 + shade)*grain, 0., 1.);
  vec3 paper = paperCol()*(.95 + .08*paperG(p));
  return mix(paper, inkCol()*1.8, ink);
}`};

export const PRESETS = { bit1, newsprint, engrave, linocut, duotone, riso, xerox, popart, sobelPaper };
