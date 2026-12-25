// The ridges of the first movement: not drawn, but WET — each ridge is a band of pre-wetted paper under a skyline,
// and drops of ink fall along it. Skylines are the single source for the water film, the notan and (later) the
// depth occlusion of the flock.
export const W = 1920, H = 1080;
const hashf = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
const vnoise = (x, s) => { const i = Math.floor(x), f = x - i, u = f * f * (3 - 2 * f); return hashf(i + s * 17.3) * (1 - u) + hashf(i + 1 + s * 17.3) * u; };

// A ridge is a MASS, not a stripe: it has its own extent, its own foot and its own wetness.
// peaks: [x, height, halfwidth, sharpness]  sharp 1 = rounded dome, <1 = pointed.   y is down.
// level = how wet the paper was (high = pale, soft, wide), tone = how heavily the ink falls.
export const LAYERS = [
  { name: 'far-right',  pig: .5, x0: 900,  x1: 1880, base: 650, foot: 790, level: .62, tone: .45, sweep: [2.3, 3.4], rough: 3,
    peaks: [[1120, 45, 150, .5], [1330, 110, 190, .5], [1580, 250, 170, .38], [1790, 80, 130, .5]] },
  { name: 'mid-left',   pig: .8, x0: -80,  x1: 820,  base: 700, foot: 880, level: .45, tone: .7, sweep: [3.8, 5.0], rough: 4,
    peaks: [[90, 330, 230, .5], [350, 95, 140, .6], [540, 160, 170, .5], [720, 60, 120, .6]] },
  { name: 'mid-right',  pig: .5, x0: 780,  x1: 1480, base: 725, foot: 880, level: .42, tone: .62, sweep: [4.2, 5.3], rough: 4,
    peaks: [[950, 90, 170, .55], [1150, 175, 190, .5], [1340, 55, 120, .6]] },
  { name: 'near-hero',  pig: .9, x0: 80,   x1: 1130, base: 890, foot: 1100, level: .27, tone: 1., sweep: [5.6, 6.7], rough: 5,
    peaks: [[300, 120, 190, .65], [575, 320, 290, .55], [860, 190, 220, .6]] },
  { name: 'near-right', pig: .7, x0: 1180, x1: 1640, base: 950, foot: 1100, level: .28, tone: .9, sweep: [6.4, 7.2], rough: 5,
    peaks: [[1360, 85, 150, .7], [1500, 60, 120, .7]] },
];

export function skyline(L, x) {
  if (x < L.x0 || x > L.x1) return null;
  let y = L.base;
  for (const [px, h, hw, sh] of L.peaks) {
    const u = Math.abs(x - px) / hw;
    if (u < 1) y -= h * Math.pow(1 - u * u, 1 + 1.4 * (1 - sh));
  }
  y += (vnoise(x * .021, L.base) - .5) * L.rough * 2 + (vnoise(x * .06, L.base + 3) - .5) * L.rough * .8;
  // the ends of a mass slope down into the paper
  const e = Math.min(x - L.x0, L.x1 - x), slope = 110;
  if (e < slope) y += (1 - e / slope) * (1 - e / slope) * (L.foot - L.base) * .6;
  return y;
}

// the painter's water: one channel per mass (up to 3 per canvas -> two canvases packed into RGBA channels of one by
// time-sharing is avoided: masses beyond 4 share a channel when they never touch). Drawn in column gradients.
// channel packing: canvas 1 = masses 0,1,2 in R,G,B; canvas 2 = masses 3,4 in R,G
export function filmCanvases() {
  const mk = () => { const cv = document.createElement('canvas'); cv.width = W; cv.height = H; const g = cv.getContext('2d'); g.fillStyle = '#000'; g.fillRect(0, 0, W, H); g.globalCompositeOperation = 'lighter'; return [cv, g]; };
  const [c1, g1] = mk(), [c2, g2] = mk();
  const chan = ['255,0,0', '0,255,0', '0,0,255', '255,0,0', '0,255,0'];
  LAYERS.forEach((L, k) => {
    const g = k < 3 ? g1 : g2, c = chan[k];
    for (let x = Math.max(0, Math.floor(L.x0)); x <= Math.min(W - 1, L.x1); x++) {
      const sk = skyline(L, x); if (sk == null) continue;
      const y0 = sk - 5, y1 = Math.min(H, sk + 150 + (L.foot - L.base) * 1.2);
      const edge = Math.min(x - L.x0, L.x1 - x), ex = Math.min(1, edge / 90);
      const gr = g.createLinearGradient(0, y0, 0, y1);
      gr.addColorStop(0, `rgba(${c},0)`); gr.addColorStop(.014, `rgba(${c},${ex})`);
      gr.addColorStop(.4, `rgba(${c},${.55 * ex})`); gr.addColorStop(1, `rgba(${c},0)`);
      g.fillStyle = gr; g.fillRect(x, y0, 1, y1 - y0);
    }
  });
  return [c1, c2];
}

export function notanCanvas() {
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const g = cv.getContext('2d');
  g.fillStyle = '#f2efe6'; g.fillRect(0, 0, W, H);
  const order = [0, 1, 2, 3, 4];
  for (const k of order) {
    const L = LAYERS[k];
    const v = Math.round(235 - 205 * L.tone * (k < 3 ? .8 : 1));
    g.fillStyle = `rgb(${v},${v},${Math.round(v * .98)})`;
    g.beginPath(); g.moveTo(L.x0, L.foot);
    for (let x = Math.ceil(L.x0); x <= L.x1; x += 4) g.lineTo(x, skyline(L, x));
    g.lineTo(L.x1, L.foot); g.closePath(); g.fill();
  }
  return cv;
}
