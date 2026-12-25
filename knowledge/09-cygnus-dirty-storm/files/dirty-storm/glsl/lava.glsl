// Lava: the river down the flank, the avalanches on the upper cone, the spill over the rim and the delta at the sea.
// Whatever moves repeats every LAVA_LOOP seconds (the animation loop): each pattern is carried a whole number of its own
// periods per loop, so frame LAVA_LOOP is frame 0. Sub-pixel detail is filtered by fp, the pixel footprint in km.

const float LAVA_LOOP = 10.0;
const float LAVA_LEN = 5.8;                        // the channel's length, km
const vec2 LAVA_DIR = vec2(-0.5935, -0.8049);      // downstream, on the ground
const vec2 LAVA_PERP = vec2(0.8049, -0.5935);      // across the channel (flowCoords' sign)
const float PL_L = 0.020, PL_X = 0.014;            // crust plate size along and across the flow, km
const float ROPE_L = PL_L / 3.0;                   // fold spacing: three per plate, so the folds repeat with the plates

vec3 lavaHue(float k) {
  vec3 c = mix(vec3(0.85, 0.05, 0.005), vec3(1.0, 0.28, 0.03), smoothstep(0.0, 0.5, k));
  return mix(c, vec3(1.0, 0.68, 0.30), smoothstep(0.5, 1.0, k));
}
vec3 lavaGlow(float k) { return lavaHue(k) * (0.15 + 24.0 * k * k * k * k); }

// How far the flow's strands wander apart at u: one stream high up, a braided field lower down.
float flowSpread(float u) { return 0.03 + 0.13 * smoothstep(0.25, 0.9, u); }

// Value noise whose lattice wraps after nw cells along x: what is carried nw cells per loop comes back to where it was.
float noiseW(vec2 p, float nw) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float x0 = mod(i.x, nw), x1 = mod(i.x + 1.0, nw);
  return mix(mix(hash12(vec2(x0, i.y)), hash12(vec2(x1, i.y)), f.x),
             mix(hash12(vec2(x0, i.y + 1.0)), hash12(vec2(x1, i.y + 1.0)), f.x), f.y);
}

// Crust plates: Voronoi cells (x along the flow, y across, in cells) on a lattice that wraps after nw cells along x.
// Returns x: distance to the nearest centre, y: gap to the second nearest (the crack: small on a plate's edge), z: plate id.
vec3 plates(vec2 q, float nw, float seed) {
  vec2 ip = floor(q), f = q - ip;
  float d1 = 9.0, d2 = 9.0, id = 0.0;
  for (int j = -1; j <= 1; j++) {
    for (int i = -1; i <= 1; i++) {
      vec2 g = vec2(float(i), float(j));
      vec3 h = hash33(vec3(mod(ip.x + g.x, nw), ip.y + g.y, seed));
      vec2 r = g + h.xy - f;
      float d = dot(r, r);
      if (d < d1) { d2 = d1; d1 = d; id = h.z; } else if (d < d2) d2 = d;
    }
  }
  return vec3(sqrt(d1), sqrt(d2) - sqrt(d1), id);
}

// A surge pulse, x in its periods: a sharp front with the tail fading behind it.
float pulse(float x) {
  float b = fract(-x);
  return max(exp(-b / 0.2) - 0.007, 0.0) * smoothstep(0.0, 0.05, b);
}
// Surges: brighter, more open lava racing down the channel, at 80 and 100 m/s (a pulse every 0.8 / 1.0 km, so they repeat
// each loop). Real flows move at 5-15 m/s; this is what reads from 12 km away. Some are stronger, by place.
float surge(float s) {
  float t = uTime / LAVA_LOOP;
  float amp = 0.45 + 0.55 * smoothstep(0.25, 0.75, noise1(s * 2.3 + 4.0));
  return amp * max(pulse(s / 0.8 - t), 0.85 * pulse(s / 1.0 - t + 0.37));
}

// Strand i of the flow at u: up to three that split off, wander and rejoin at the delta.
// o: its centre across the channel, w: its half-width, born: how far it has split off (km, km, 0..1).
void strandFrame(int i, float u, float spread, float delta, float o0, out float o, out float w, out float born) {
  float fi = float(i);
  born = i == 0 ? 1.0 : smoothstep(0.2 + 0.2 * fi, 0.28 + 0.2 * fi, u) * (1.0 - delta);
  float side = i == 1 ? 1.0 : -1.0;
  o = i == 0 ? o0 : mix(o0, side * spread * (0.45 + 0.55 * noise1(u * 4.0 + 7.0 * fi)), born);
  w = (0.026 + 0.03 * u) * (i == 0 ? 1.0 : 0.65) + (i == 0 ? 0.20 * delta : 0.0);
}

// The flow. Its crust breaks into plates carried downstream in lanes (faster mid-channel than at the edges: the lane
// borders are shear cracks), glowing cracks between them; where the channel steepens, and in every surge, the crust
// is gone and the lava runs yellow in fast streaks. Far away the plates average out to a glow of the same energy.
vec3 lavaFlow(vec2 x, float fp) {
  vec2 fc = flowCoords(x);
  float u = fc.y;
  float start = smoothstep(0.0, 0.03, u);
  float spread = flowSpread(u);
  if (start <= 0.0 || abs(fc.x) > spread + 0.2) return vec3(0.0);
  float t10 = uTime / LAVA_LOOP, s = u * LAVA_LEN;
  float cool = 1.0 - 0.45 * u;
  float delta = smoothstep(0.86, 1.0, u);
  float o0 = spread * 0.8 * (noise1(u * 5.0 + 1.0) - 0.5) * (1.0 - delta);
  float steep = 0.35 * smoothstep(0.45, 0.0, u) + smoothstep(0.66, 0.88, noise1(u * 17.0 + 3.0));   // where it runs fast
  float sg = surge(s) * (1.0 - 0.5 * u);
  float open = clamp(steep + sg, 0.0, 1.0);
  float px = fp / PL_X;
  float vis = 1.0 - smoothstep(0.25, 0.7, px);                    // are the plates resolved by the pixel?
  float ropeVis = 1.0 - smoothstep(0.0008, 0.0016, fp);
  vec3 e = vec3(0.0);
  float halo = 0.0;
  for (int i = 0; i < 3; i++) {
    float o, w, born;
    strandFrame(i, u, spread, delta, o0, o, w, born);
    if (born <= 0.0) continue;
    float a = (fc.x - o) / w, ap = abs(a);
    if (ap > 1.9) continue;
    halo = max(halo, smoothstep(1.9, 1.0, ap) * born);
    float opn = open;
    if (i == 0 && delta > 0.0) {                                     // the delta frays into hot fingers
      float nf = noise2(vec2(a * 5.0 + 11.0, s * 14.0));
      ap += delta * 0.5 * (0.5 - nf);
      opn = clamp(open + 1.4 * delta * smoothstep(0.5, 0.8, nf), 0.0, 1.0);
    }
    if (ap > 1.0) continue;
    float fi = float(i);
    float ln = 2.0 + 4.999 * (1.0 - ap * ap);
    float lane = floor(ln);                                          // plates per loop: 2..6, i.e. 4-12 m/s
    float sw = s + 0.006 * (noise2(vec2(s * 90.0, a * 3.0 + 7.0 * fi)) - 0.5);   // a fixed wobble breaks the repeat
    vec3 pl = plates(vec2(sw / PL_L - lane * t10, a * w / PL_X), lane, 3.0 * fi + lane);
    float cw = mix(0.11, 0.55, opn);
    float cwe = max(cw, 1.5 * px);
    float shear = (1.0 - smoothstep(0.0, 0.10, abs(ln - floor(ln + 0.5)))) * step(2.5, ln);
    float crack = max((1.0 - smoothstep(0.0, cwe, pl.y)) * cw / cwe, 0.7 * shear);
    float rope = sin(6.2832 * (sw / ROPE_L - 3.0 * lane * t10 + 3.0 * a * a)) * ropeVis;
    float edge = smoothstep(1.0, 0.4, ap);
    float kPl = (0.44 + 0.12 * pl.z) * (0.8 + 0.2 * edge) * (0.9 + 0.1 * cool) * (1.0 + 0.10 * rope) + 0.10 * sg;
    float breathe = 0.9 + 0.1 * sin(6.2832 * (2.0 * t10 + 7.0 * pl.z));              // the cracks pulse a little
    float kCr = (0.56 + 0.12 * opn) * (0.8 + 0.2 * edge) * (0.85 + 0.15 * cool) * breathe;
    float st = noiseW(vec2(s / 0.045 - 4.0 * t10, a * w / 0.0035 + 5.0 * fi), 4.0);   // fast streaks, 18 m/s
    float kOp = (0.40 + 0.20 * st) * (0.8 + 0.2 * edge) * (0.85 + 0.15 * cool);
    float ob = 0.6 * opn;
    vec3 eDet = mix(mix(lavaGlow(kPl), lavaGlow(kCr), crack), lavaGlow(kOp), ob);
    float cbar = min(1.8 * cw + 0.2 * shear, 1.0);                                        // mean crack coverage
    vec3 eAvg = mix(mix(lavaGlow(kPl * 1.03), lavaGlow(kCr), cbar), lavaGlow(0.5 * (kOp + kCr)), ob);
    e = max(e, mix(eAvg, eDet, vis) * smoothstep(1.0, 0.85, ap) * born);
  }
  // The field around the strands is stagnant, cooled crust: static plates (nothing to loop), dull red and crazed with
  // duller-orange cracks, with a ragged edge where the levee stands.
  float fb = abs(fc.x) + 0.02 * (noise2(vec2(s * 30.0, fc.x * 12.0)) - 0.5);
  float fm = smoothstep(spread + 0.2, spread + 0.17, fb);
  if (fm > 0.0) {
    float pxf = fp / (2.0 * PL_X);
    vec3 pf = plates(vec2(s / (2.0 * PL_L), fc.x / (2.0 * PL_X)), 1e4, 77.0);
    float cwf = max(0.10, 1.5 * pxf);
    float cr = (1.0 - smoothstep(0.0, cwf, pf.y)) * 0.10 / cwf;
    float cov = mix(0.19, cr, 1.0 - smoothstep(0.25, 0.7, pxf));
    e = max(e, mix(lavaGlow(0.0) * (0.7 + 0.6 * pf.z), lavaGlow(0.26 + 0.1 * pf.z), cov) * fm);
  }
  return (e + lavaHue(0.15) * 0.22 * halo * cool * step(dot(e, vec3(1.0)), 0.3)) * start;
}

// Shading-only relief of the flow: raised levees at each strand's edge and the folds (ropes) in its crust, as a tilt of
// the normal. The geometry stays.
vec3 lavaRelief(vec2 x, vec3 n, float fp) {
  vec2 fc = flowCoords(x);
  float u = fc.y;
  float spread = flowSpread(u);
  if (u < 0.02 || u > 0.97 || abs(fc.x) > spread + 0.25) return n;
  float t10 = uTime / LAVA_LOOP, s = u * LAVA_LEN;
  float delta = smoothstep(0.86, 1.0, u);
  float o0 = spread * 0.8 * (noise1(u * 5.0 + 1.0) - 0.5) * (1.0 - delta);
  float open = clamp(0.35 * smoothstep(0.45, 0.0, u) + smoothstep(0.66, 0.88, noise1(u * 17.0 + 3.0)) + surge(s), 0.0, 1.0);
  float ropeVis = (1.0 - smoothstep(0.0012, 0.0030, fp)) * (1.0 - open);
  vec2 g = vec2(0.0);                                                // slope along and across the flow
  for (int i = 0; i < 3; i++) {
    float o, w, born;
    strandFrame(i, u, spread, delta, o0, o, w, born);
    if (born <= 0.0 || delta > 0.3) continue;
    float a = (fc.x - o) / w, ap = abs(a);
    if (ap > 2.2) continue;
    float d = (ap - 1.25) / 0.4;
    g.y += sign(a) * (-2.0 * d / 0.4) * exp(-d * d) * 0.0016 / w * born;     // a 1.6 m levee
    if (ap < 1.0 && ropeVis > 0.0) {
      float ln = 2.0 + 4.999 * (1.0 - ap * ap);
      float lane = floor(ln);
      float ph = 6.2832 * (s / ROPE_L - 3.0 * lane * t10 + 3.0 * a * a);
      float c = cos(ph) * ropeVis * (0.5 + 0.5 * noise2(vec2(s * 40.0, a * 4.0))) * smoothstep(1.0, 0.6, ap);
      g += 0.0004 * 6.2832 * c * vec2(1.0 / ROPE_L, 6.0 * a / w) * born;   // 0.4 m folds, curved downstream
    }
  }
  float dl = (abs(fc.x) - spread - 0.15) / 0.05;                      // the field's own levee, 4 m high
  g.y += sign(fc.x) * (-2.0 * dl / 0.05) * exp(-dl * dl) * 0.004 * smoothstep(0.03, 0.12, u);
  vec2 gw = g.x * LAVA_DIR + g.y * LAVA_PERP;
  return normalize(n + vec3(-gw.x, 0.0, -gw.y));
}

// The crater overflows: a tongue of lava pours over the rim where the channel starts, and flares with every surge.
vec3 lavaSpill(vec2 x, float fp) {
  vec2 d = x - VC;
  float al = dot(d, LAVA_DIR), cr = dot(d, LAVA_PERP);
  if (al < 0.2 || al > 0.62 || abs(cr) > 0.14) return vec3(0.0);
  float t10 = uTime / LAVA_LOOP;
  float wsp = mix(0.085, 0.03, smoothstep(0.26, 0.52, al));
  float m = smoothstep(0.2, 0.27, al) * (1.0 - smoothstep(0.5, 0.62, al)) * smoothstep(wsp, wsp * 0.55, abs(cr));
  if (m <= 0.0) return vec3(0.0);
  float sg = surge(al - 0.35);
  float vis = 1.0 - smoothstep(0.25, 0.7, fp / PL_X);
  vec3 pl = plates(vec2(al / PL_L - 5.0 * t10, cr / PL_X), 5.0, 41.0);
  float cwe = max(0.3, 1.5 * fp / PL_X);
  float crack = (1.0 - smoothstep(0.0, cwe, pl.y)) * 0.3 / cwe;
  float lip = smoothstep(0.5, 0.3, al);                              // hottest where it spills
  float kPl = 0.5 + 0.2 * lip + 0.12 * sg + 0.1 * pl.z;
  float kCr = 0.86 + 0.08 * lip;
  vec3 eDet = mix(lavaGlow(kPl), lavaGlow(kCr), crack);
  vec3 eAvg = mix(lavaGlow(kPl), lavaGlow(kCr), 0.22);
  return mix(eAvg, eDet, vis) * m * (0.8 + 0.4 * sg);
}

// One tumbling block of an avalanche and the track it leaves. key: which block, cyc: which of this loop's bursts, ds: how
// far behind it the pixel is along the chute (km, negative: ahead of it), dl: across, f: how far down the run it is.
vec3 avBlock(float key, float cyc, float ds, float dl, float f, float wc, float fp) {
  vec3 hc = hash33(vec3(key, cyc, 17.0));
  if (hc.x > 0.78) return vec3(0.0);                                  // not every burst throws every block
  float sz = (0.0045 + 0.0055 * hc.y) * (1.0 - 0.55 * f);             // blocks thin out as they cool
  float sa = 1.5 * sz, sl = sz;
  float lat = dl - 0.5 * wc * (hc.z * 2.0 - 1.0);
  float ra = max(sa, 0.6 * fp), rl = max(sl, 0.6 * fp);
  float body = exp(-0.5 * (ds * ds / (ra * ra) + lat * lat / (rl * rl))) * (sa * sl) / (ra * rl);
  float rt = max(0.5 * sl, 0.6 * fp);
  float trail = step(0.0, ds) * exp(-ds / 0.07) * exp(-0.5 * lat * lat / (rt * rt)) * (0.5 * sl) / rt;
  float life = 1.0 - smoothstep(0.65, 1.0, f);
  return (lavaGlow(0.80 - 0.40 * f) * body + lavaGlow(0.46 - 0.20 * f) * 0.8 * trail) * life;
}

// Incandescent avalanches down the upper cone: blocks leave the rim in bursts, tumble at 20-40 m/s, thin out and cool, and
// leave a fading track. A chute is fed every 10, 5 or 2.5 s, so the loop closes; some bursts skip, some chutes only smoulder.
const float AV_N = 56.0;
vec3 avalanches(vec2 x, float fp) {
  vec2 d = x - VC;
  float r = length(d);
  if (r < 0.28 || r > 1.78) return vec3(0.0);
  float th = atan(d.y, d.x);
  float sec = floor(th / (2.0 * PI) * AV_N);
  float along = r - 0.3;
  float t = uTime;
  vec3 e = vec3(0.0);
  for (int k = -1; k <= 1; k++) {
    float sct = mod(sec + float(k), AV_N);
    vec3 h = hash33(vec3(sct, 4.0, 11.0));
    if (h.x > 0.7) continue;
    float dth = th - (sct + 0.25 + 0.5 * h.y) / AV_N * 2.0 * PI;
    dth -= 2.0 * PI * floor((dth + PI) / (2.0 * PI));
    float L = 0.5 + 0.95 * h.z * h.z;                                  // how far down it runs, km
    if (along > L) continue;
    float f = max(along, 0.0) / L;
    float wc = 0.010 + 0.016 * max(along, 0.0);
    float cx = r * dth + 0.02 * (noise1(r * 9.0 + sct * 3.0) - 0.5);   // the chute meanders a little
    if (abs(cx) > 3.0 * wc + 0.03) continue;
    bool live = h.x < 0.38;
    float on = smoothstep(0.28, 0.34, r);
    // the glow that lingers in the chute: all along an active one, faint in a dormant one
    float tex = 0.4 + 0.6 * noise2(vec2(cx / 0.012 + sct * 5.0, r / 0.05));
    e += lavaGlow((live ? 0.30 : 0.22) * (0.8 + 0.4 * tex)) * exp(-cx * cx / (wc * wc)) * (1.0 - f) * on * (live ? 1.0 : 0.7);
    if (!live) continue;
    vec3 h2 = hash33(vec3(sct, 23.0, 7.0));
    float Pc = h2.x < 0.4 ? 10.0 : (h2.x < 0.8 ? 5.0 : 2.5);          // fed every Pc seconds
    float nc = LAVA_LOOP / Pc;
    for (int b = 0; b < 5; b++) {
      float key = sct * 5.0 + float(b);
      vec3 hb = hash33(vec3(key, 29.0, 5.0));
      float vb = 0.020 + 0.020 * hb.x;                                 // km/s
      float xx = (t - hb.y * 1.2 - along / vb) / Pc;
      float fr = fract(xx), j = floor(xx), S = vb * Pc;
      float dl = cx - wc * (hb.z * 1.4 - 0.7);
      float cyc = mod(j, nc);
      vec3 blk = vec3(0.0);
      if (hash12(vec2(sct, cyc + 0.5)) < 0.82) blk += avBlock(key, cyc, fr * S, dl, f, wc, fp);
      float cyc1 = mod(j + 1.0, nc);
      if (fr > 0.6 && hash12(vec2(sct, cyc1 + 0.5)) < 0.82) blk += avBlock(key, cyc1, fr * S - S, dl, f, wc, fp);
      e += blk * on;
    }
  }
  return e;
}

vec3 lavaEmission(vec2 x, float fp) {
  vec2 d = x - VC;
  float r = length(d);
  vec3 e = vec3(0.0);
  // The crater: a churning pool, yellow where its crust tears open. The crust sloshes in a circle, so it loops.
  float pool = smoothstep(0.24, 0.10, r);
  if (pool > 0.0) {
    vec2 sl = 0.012 * vec2(cos(6.2832 * uTime / LAVA_LOOP), sin(6.2832 * uTime / LAVA_LOOP));
    e += lavaGlow(0.55 + 0.35 * smoothstep(0.35, 0.8, fbmR(x + sl, 40.0, fp))) * pool;
  }
  e += lavaFlow(x, fp) + lavaSpill(x, fp) + avalanches(x, fp);
  // A few stray bombs still glowing where they landed.
  vec2 cell = floor(x / 0.035);
  if (r > 0.3 && r < 1.5 && hash12(cell + 7.0) > 0.975) {
    vec2 cp = (cell + 0.5 + 0.35 * (hash33(vec3(cell, 3.0)).xy - 0.5)) * 0.035;
    float rr = max(0.004, fp * 0.7);
    float dd = length(x - cp);
    e += lavaGlow(0.45 + 0.4 * hash12(cell)) * exp(-0.5 * dd * dd / (rr * rr)) * (0.004 / rr) * (0.004 / rr)
       * smoothstep(1.5, 0.6, r);
  }
  return e;
}
