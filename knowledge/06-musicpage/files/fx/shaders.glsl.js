// Shader effects: free, raw-digital looks. They own `amt` (OWN_AMT): amt scales the effect strength itself.
// params: [name, default, enumMap?]. Pixel sizes are for a 1080-wide frame (multiplied by uS = W/1080 in GLSL).
// Time-based ones use only uT / seed (deterministic).

const rgbsplit = {
  own: true, params: [['dir', 0], ['px', 26], ['pulse', 0]],
  frag: `
vec3 fx(vec2 uv, vec2 p){
  float a = radians(p_dir);
  float k = p_pulse > 0. ? .55 + .45*sin(uT*p_pulse*2.*PI) : 1.;
  vec2 d = vec2(cos(a), sin(a)) * p_px*uS*uAmt*k/uRes;
  vec3 c;
  c.r = (texture(uBase, uv + d).r*.6 + texture(uBase, uv + d*1.7).r*.4);
  c.g = texture(uBase, uv).g;
  c.b = (texture(uBase, uv - d).b*.6 + texture(uBase, uv - d*1.7).b*.4);
  vec3 ghost = vec3(texture(uBase, uv + d*2.6).r, 0., texture(uBase, uv - d*2.6).b);
  c = max(c, ghost*.35*uAmt);
  return c;
}`};

const blockglitch = {
  own: true, params: [['rate', 12], ['density', .34]],
  frag: `
vec3 fx(vec2 uv, vec2 p){
  float k = floor(uT*p_rate + .0001);
  vec2 pp = p/uS;
  float dens = p_density*uAmt;
  vec2 bs = vec2(mix(70., 300., rnd(vec2(k,1.))), mix(30., 170., rnd(vec2(k,2.))));
  vec2 cid = floor(pp/bs);
  float r0 = rnd(cid, k*3.+1.);
  vec2 shift = vec2(0.);
  float mode = 0.;
  if (r0 < dens){
    shift = (vec2(rnd(cid+7., k), rnd(cid+13., k)) - .5) * vec2(.45, .14);
    mode = rnd(cid+3., k+50.);
  }
  // thin horizontal tear strips on top
  vec2 sid = floor(vec2(pp.x/900., pp.y/mix(5.,40.,rnd(vec2(k,3.)))));
  float rs = rnd(sid + vec2(0.,40.), k*7.);
  if (rs < dens*.5) shift.x += (rnd(sid+9., k) - .5)*.25;
  vec2 u = uv + shift;
  if (mode > .72 && r0 < dens){ // datamosh pixel-stretch: hold the block's first column
    u.x = (cid.x*bs.x + 1.)*uS/uRes.x + shift.x*.0; u.y = uv.y;
  }
  vec2 cs = shift*vec2(.35, .0) + vec2(.012*dens*(rnd(cid, k+9.)-.3), 0.);
  vec3 c;
  c.r = texture(uBase, u + cs).r; c.g = texture(uBase, u).g; c.b = texture(uBase, u - cs).b;
  if (r0 < dens){
    if (mode < .12) c = c.gbr;                       // channel rotate
    else if (mode < .19) c = vec3(c.r, c.r, c.r)*vec3(1.,.2,.75)*1.6;   // pink-tinted freeze
    else if (mode < .23) c = 1. - c;
  }
  return c;
}`};

const pixelsort = {
  own: true, stats: true, params: [['thr', .62], ['len', .55]],
  frag: `
vec3 fx(vec2 uv, vec2 p){
  vec3 base = photo(uv);
  float gx = floor(p.x/(mix(1.,3.,rnd(vec2(floor(p.x/(9.*uS)),5.)))*uS));
  float lenFrac = (.12 + .88*rnd(vec2(gx,3.)))*p_len*uAmt*(.5 + vnoise(vec2(p.x/(90.*uS), 4.)));
  float lenPx = lenFrac*uRes.y;
  float thr = p_thr;
  float best = lev(rawL(base)); vec3 bc = base;
  for (int i=1;i<=56;i++){
    float f = float(i)/56.; float dist = f*f*lenPx;          // taps get sparser with distance
    vec2 su = vec2(uv.x, uv.y + dist/uRes.y);
    if (su.y > 1.) break;
    vec3 s = texture(uBase, su).rgb; float L = lev(rawL(s));
    if (L > thr){ float score = L*(1. - dist/lenPx); if (score > best){ best = score; bc = s; } }
  }
  // brightness ramps down the streak, like a sorted run
  return bc;
}`};

const crt = {
  own: true, params: [['curve', .11], ['scan', 3.2], ['bloom', .7]],
  frag: `
vec3 fx(vec2 uv, vec2 p){
  vec2 c = uv*2.-1.; float r2 = dot(c,c)*.5;
  c *= 1. + p_curve*uAmt*r2*2.; vec2 u = c*.5+.5;
  if (u.x < 0. || u.x > 1. || u.y < 0. || u.y > 1.) return vec3(0.);
  vec2 px = vec2(1.2*uS)/uRes;
  vec3 col = texture(uBase, u).rgb*.5 + (texture(uBase, u+vec2(px.x,0.)).rgb + texture(uBase, u-vec2(px.x,0.)).rgb)*.25;
  vec3 bl = textureLod(uBase, u, 3.).rgb*.35 + textureLod(uBase, u, 4.5).rgb*.4 + textureLod(uBase, u, 6.).rgb*.35;
  col += max(bl - .12, 0.)*p_bloom*uAmt*1.4;
  float sl = .5 + .5*cos(2.*PI*gl_FragCoord.y/(p_scan*uS));
  float L = dot(col, vec3(.3,.59,.11));
  col *= mix(1., pow(sl, 1.2 - L*.6), .72*uAmt) * (1. + .35*uAmt);
  float xi = mod(floor(gl_FragCoord.x/uS), 3.);
  vec3 m = vec3(xi < .5 ? 1.35 : .55, (xi > .5 && xi < 1.5) ? 1.35 : .55, xi > 1.5 ? 1.35 : .55);
  col *= mix(vec3(1.), m, .55*uAmt);
  col *= 1. - dot(c,c)*.22*uAmt;
  col *= 1. + .03*sin(uT*47. + p.y/(40.*uS));
  float edge = smoothstep(0., .012, min(min(u.x, 1.-u.x), min(u.y, 1.-u.y)));
  return col*edge;
}`};

const edgeneon = {
  own: true, stats: true, defs: { lc: .3 }, params: [['gain', 1.7], ['bg', .08]],
  pre: `
float tn(vec2 uv){ return toneRaw(uv, 2.2); }
vec4 preFx(vec2 uv, vec2 p){
  float s1 = 1.2*uS, s2 = 2.6*uS; float m = 0.;
  for (int k=0;k<2;k++){
    vec2 e = vec2(k==0 ? s1 : s2)/uRes;
    float a=tn(uv+vec2(-e.x,e.y)), b=tn(uv+vec2(0.,e.y)), c=tn(uv+vec2(e.x,e.y)), d=tn(uv+vec2(-e.x,0.)), f=tn(uv+vec2(e.x,0.)), g=tn(uv+vec2(-e.x,-e.y)), h=tn(uv+vec2(0.,-e.y)), i=tn(uv+vec2(e.x,-e.y));
    m = max(m, length(vec2((c+2.*f+i)-(a+2.*d+g), (a+2.*b+c)-(g+2.*h+i))));
  }
  return vec4(clamp(m*p_gain - .12, 0., 1.), 0., 0., 1.);
}`,
  frag: `
vec3 fx(vec2 uv, vec2 p){
  float core = texture(uTmp, uv).r;
  float gl = textureLod(uTmp, uv, 2.).r*.9 + textureLod(uTmp, uv, 3.).r*.8 + textureLod(uTmp, uv, 4.).r*.7 + textureLod(uTmp, uv, 5.).r*.6;
  gl *= uAmt;
  vec3 col = PINK*gl*1.5 + mix(PINK, vec3(1.,.8,.92), .5)*pow(core, 1.5)*1.15*uAmt;
  col += PINK*.25*tone(uv, 2.)*p_bg*3.;
  return 1. - exp(-col*1.25);
}`};

const thermal = {
  own: true, stats: true, params: [['block', 3], ['bands', 0]],
  frag: `
vec3 ramp(float t){
  vec3 c0=vec3(0.,0.,.02), c1=vec3(.16,0.,.5), c2=vec3(.62,.02,.55), c3=vec3(.95,.22,.12), c4=vec3(1.,.72,.05), c5=vec3(1.,.97,.7);
  t = clamp(t,0.,1.)*5.;
  if (t < 1.) return mix(c0,c1,t); if (t < 2.) return mix(c1,c2,t-1.); if (t < 3.) return mix(c2,c3,t-2.);
  if (t < 4.) return mix(c3,c4,t-3.); return mix(c4,c5,t-4.);
}
vec3 fx(vec2 uv, vec2 p){
  float blk = max(1., floor(p_block*uS + .5)); vec2 q = floor(p/blk);
  vec2 cuv = (q+.5)*blk/uRes;
  float t = toneRaw(cuv, log2(blk)+.5);
  t = pow(t, .85) + (rnd(p, floor(uT*24.))-.5)*.03;
  if (p_bands > 0.) t = mix(t, floor(t*p_bands)/p_bands, .6);
  vec3 th = ramp(t);
  return mix(photo(uv), th, uAmt);
}`};

const vhs = {
  own: true, params: [['bleed', 1], ['track', .5]],
  frag: `
vec3 yiq(vec3 c){ return vec3(dot(c,vec3(.299,.587,.114)), dot(c,vec3(.596,-.274,-.322)), dot(c,vec3(.211,-.523,.312))); }
vec3 rgb(vec3 y){ return vec3(y.x + .956*y.y + .621*y.z, y.x - .272*y.y - .647*y.z, y.x - 1.106*y.y + 1.703*y.z); }
vec3 fx(vec2 uv, vec2 p){
  float k = floor(uT*30.);
  float line = floor(p.y/(1.*uS));
  float jit = (rnd(vec2(line, k)) - .5)*.004*uAmt + sin(uv.y*7. + uT*2.3)*.0014*uAmt + sin(uv.y*55. + uT*5.)*.0007*uAmt*smoothstep(.5,0.,uv.y);
  float yb = fract(float(uSeedI&255u)*.0137 + uT*.21);
  float dd = abs(uv.y - yb); dd = min(dd, 1.-dd);
  float band = smoothstep(.11, .0, dd)*p_track*uAmt*2.;
  float sh = band*(.02 + .035*rnd(vec2(line, k+3.)))*(rnd(vec2(line, k+8.)) > .5 ? 1. : -1.)*1.2 + band*.03*sin(uv.y*400.+uT*20.);
  // head-switch region at the bottom: lines drift sideways
  float hs = 1. - smoothstep(0., .055, uv.y);
  float tear = hs*hs*(.08 + .03*sin(uT*9.)) + hs*(rnd(vec2(line, k+21.)) - .5)*.09;
  float off = jit + sh + tear*uAmt;
  vec2 u = vec2(uv.x + off, uv.y);
  float bl = p_bleed*uAmt;
  float Y = 0.; for (int i=-2;i<=2;i++) Y += yiq(texture(uBase, u + vec2(float(i)*1.1*uS/uRes.x, 0.)).rgb).x*(i==0?.36:.16);
  vec3 ref = yiq(texture(uBase, u).rgb);
  Y += (ref.x - Y)*.0;                      // keep as-is, sharpened below
  float Ys = ref.x + (ref.x - Y)*.9;
  vec2 iq = vec2(0.);
  for (int i=0;i<9;i++){ float o = (float(i)-2.)*5.5*uS*bl; iq += yiq(texture(uBase, u + vec2(o/uRes.x, 0.)).rgb).yz; }
  iq /= 9.;
  float ghost = yiq(texture(uBase, u - vec2(11.*uS/uRes.x, 0.)).rgb).x;
  vec3 c = rgb(vec3(mix(ref.x, Ys, .6)*.88 + ghost*.14*uAmt, mix(ref.yz, iq, clamp(bl,0.,1.))*1.35));
  // tracking-band snow + head-switch noise
  float snow = step(.55, rnd(vec2(floor(p.x/(2.*uS)), line), k+5.));
  c = mix(c, vec3(.85), snow*band*.7);
  float hn = step(.35, rnd(vec2(floor(p.x/(3.*uS)), line), k+2.))*hs;
  c = mix(c, vec3(.2+.7*rnd(vec2(line,k+6.))), hn*.75*uAmt);
  c *= 1. - .06*uAmt*mod(line, 2.);
  c = mix(photo(uv), c, min(1., uAmt*1.0));
  return c;
}`};

const ps2 = {
  own: true, stats: true, params: [['block', 3], ['r', 4], ['g', 4], ['b', 2]],
  frag: `
float bayer4(vec2 q){
  int x = int(mod(q.x,4.)), y = int(mod(q.y,4.));
  int m[16] = int[16](0,8,2,10, 12,4,14,6, 3,11,1,9, 15,7,13,5);
  return (float(m[y*4+x]) + .5)/16.;
}
vec3 fx(vec2 uv, vec2 p){
  float blk = max(1., floor(p_block*uS + .5)); vec2 q = floor(p/blk);
  vec3 c = textureLod(uBase, (q+.5)*blk/uRes, log2(blk)).rgb;
  c = stretch(c, 4.);
  float L = dot(c, vec3(.3,.59,.11)); c = clamp(mix(vec3(L), c, 1.25), 0., 1.);
  vec3 lv = vec3(p_r, p_g, p_b) - 1.;
  float b = bayer4(q) - .5;
  vec3 qd = floor(c*lv + .5 + b*uAmt*1.0)/lv;
  return mix(photo(uv), clamp(qd,0.,1.), min(1., uAmt*4.));
}`};

const jpegrot = {
  own: true, stats: true, params: [['block', 8], ['q', .4], ['rot', .015]],
  frag: `
vec3 ycc(vec3 c){ return vec3(dot(c,vec3(.299,.587,.114)), (c.b - dot(c,vec3(.299,.587,.114)))*.564, (c.r - dot(c,vec3(.299,.587,.114)))*.713); }
vec3 rgbOf(vec3 y){ return vec3(y.x + 1.403*y.z, y.x - .344*y.y - .714*y.z, y.x + 1.773*y.y); }
float qz(float v, float s){ return floor(v/s + .5)*s; }
vec3 tx(vec2 uv, float lod){ return ycc(stretch(textureLod(uBase, uv, lod).rgb, 3.)); }
vec3 fx(vec2 uv, vec2 p){
  float B = max(4., floor(p_block*uS/2. + .5)*2.);
  float qual = clamp(p_q, .02, 1.);
  float qs = mix(.22, .03, qual*qual*qual*2.);                  // luma step: smaller = better quality
  float kk = floor(uT*8.);
  vec2 bi = floor(p/B), bc = (bi + .5)*B;
  float lq = log2(B/2.);
  vec2 o = vec2(B*.25);
  vec3 a00 = tx((bc+vec2(-o.x,-o.y))/uRes, lq), a10 = tx((bc+vec2(o.x,-o.y))/uRes, lq), a01 = tx((bc+vec2(-o.x,o.y))/uRes, lq), a11 = tx((bc+o)/uRes, lq);
  float dc = (a00.x+a10.x+a01.x+a11.x)*.25;
  float gx = (a10.x+a11.x-a00.x-a01.x)*.25, gy = (a01.x+a11.x-a00.x-a10.x)*.25, gxy = (a11.x-a10.x-a01.x+a00.x)*.25;
  vec2 f = (p - bc)/B;
  float bx = sin(PI*f.x), by = sin(PI*f.y);
  float Y = qz(dc, qs) + qz(gx, qs*1.8)*bx*1.3 + qz(gy, qs*1.8)*by*1.3 + qz(gxy, qs*3.)*bx*by;
  // high-frequency detail survives only where it is strong (ringing / mosquito noise)
  float hf = tx(p/uRes, 0.).x - tx(p/uRes, lq).x;
  Y += abs(hf) > qs*1.4 ? hf*.9 : 0.;
  // chroma lives on 2B blocks, coarsely quantised
  vec2 cb = (floor(p/(2.*B)) + .5)*2.*B;
  vec2 cq = tx(cb/uRes, log2(2.*B)).yz;
  float cs = mix(.16, .04, qual);
  cq = vec2(qz(cq.x, cs), qz(cq.y, cs));
  // rotten blocks: wrong colour / wrong DC
  vec2 ci = floor(p/(2.*B));
  if (rnd(ci, kk) < p_rot*uAmt){ cq += (vec2(rnd(ci+3.,kk), rnd(ci+8.,kk)) - .5)*.9; Y += (rnd(ci+5.,kk)-.5)*.3; }
  vec3 c = rgbOf(vec3(Y, cq));
  return mix(photo(uv), clamp(c,0.,1.), min(1., uAmt*3.));
}`};

const mirror = {
  own: true, params: [['axis', 0, { x: 0, y: 1, xy: 2 }], ['pos', .5], ['flip', 0], ['drift', 0]],
  frag: `
float fold(float v, float pos, float flipSide){
  float side = flipSide > .5 ? -1. : 1.;
  return (v - pos)*side < 0. ? 2.*pos - v : v;
}
vec3 fx(vec2 uv, vec2 p){
  vec2 u = uv;
  float dr = p_drift*sin(uT*1.7 + float(uSeedI&255u))*.12;
  vec2 pos = vec2(p_pos + dr, p_pos + dr*.6);
  if (p_axis < .5 || p_axis > 1.5) u.x = fold(u.x, pos.x, p_flip);
  if (p_axis > .5) u.y = fold(u.y, pos.y, p_flip);
  return mix(photo(uv), photo(clamp(u, 0., 1.)), min(1., uAmt*1.0));
}`};

export const SHADERS = { rgbsplit, blockglitch, pixelsort, crt, edgeneon, thermal, vhs, ps2, jpegrot, mirror };
