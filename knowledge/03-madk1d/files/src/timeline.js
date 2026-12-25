// Draft v1 timeline, 0–44.6 s (intro + hook1 + known verse).
// HARD CUTS only on strong 808s (sync.json kicks_strong, e ≥ .62) — exception: 33.170 (808 e .60, audible) so silver lands on its line.
// In-shot changes (photo-sequence steps, in-set jumps, flashes, LED, tint flip) ride snares / grid / lyric anchors.
// Lyrics decide WHAT is on screen; they are never rendered.
import sync from '../music/sync.json' with { type: 'json' };
import picks from '../assets/pick/picks.json' with { type: 'json' };
export const SYNC = sync;

const P = (name) => `assets/gen/stills/${name}_s${picks[name] || 11}.png`;
const SEQ = (sid) => Array.from({ length: 9 }, (_, i) => `assets/seq2/up/${sid}_cell_${String(i).padStart(2, '0')}.jpg`);
const L = (id, fmt, n, extra = {}) => ({ id, fmt, n, fps: fmt === 'cctv' ? 10 : 12, ...extra });

export const TIMELINE = [
  // ── INTRO 0–13.02: the ritual. lighter → sits down → "work" → logs. practical light only.
  { t0: 0.000, kind: 'black', tint: 'none', amount: 0, grain: 0.2, vig: 0.7 },
  { t0: 0.058, kind: 'still', img: P('A02_lighter'), tint: 'amber', amount: 0.45, shake: 12, seed: 4, grain: 0.34,
    sub: { t0: 0.70, t1: 2.20, text: '— го воркать' } },
  { t0: 1.457, kind: 'leak', sh: L('lighter', 'story', 21, { user: '█████', ago: '2 ч', segs: 4, cur: 1 }), tint: 'amber', amount: 0.4, grain: 0.22 },
  { t0: 2.380, kind: 'still', img: P('A03_desk_sitdown'), tint: 'green', amount: 0.7, push: true, seed: 5, crush: 0.3, lift: 0.1, fx: 0.40 },
  { t0: 3.750, kind: 'leak', sh: L('typing', 'fwd', 22, { seed: 2 }), tint: 'green', amount: 0.55, grain: 0.2 },
  { t0: 5.143, kind: 'still', img: P('A13_hw_wallet'), tint: 'green', amount: 0.7, push: true, seed: 18, shake: 6,
    led: { x: 0.44, y: 0.585, r: 70, c: 'rgba(120,255,140,0.85)' } },
  { t0: 6.798, kind: 'logs', phase: 2.2, logo: { rate: 130.02 / 60 * 4, size: 31, rows: 24, x: 70 }, tint: 'green', amount: 0.5, grain: 0.26, vig: 0.4 },
  { t0: 8.173, kind: 'leak', sh: L('monitor', 'fwd', 22, { seed: 3, label: 'видео сжато · 240p' }), tint: 'green', amount: 0.55, grain: 0.2 },
  { t0: 9.764, kind: 'seq', frames: SEQ('room'), order: [0, 1, 2, 3, 4, 5, 6, 7, 8], tint: 'green', amount: 0.62, seed: 23, shake: 5, grain: 0.32 },
  { t0: 11.453, kind: 'still', img: P('A21_leopard_portrait'), tint: 'green', amount: 0.5, seed: 24, shake: 8,
    flash: true, flashes: [11.453, 11.860, 12.179] },

  // ── HOOK1 13.02–27.78
  // «Боже, чем оно гасится…» — face in monitor light, logs running over the skin (808 out → voice in)
  { t0: 12.527, kind: 'facelog', img: P('A04_face_monitor'), tint: 'teal', amount: 0.5, seed: 6, grain: 0.3 },
  // «…когда вышло в инет?» — the list: blurred, redacted, readable only as "a list"
  { t0: 14.843, kind: 'list', tint: 'green', amount: 0.55, grain: 0.3, vig: 0.45,
    notif: 15.743, notifOpt: { x: 1920 - 760, w: 660, step: 60 / 130.02 / 2, max: 6 } },
  // «Убил мозги, лишний кадр — Вайомингский инцидент»: CRT in the dark → the one extra frame on «лишний кадр» (18.10)
  { t0: 17.850, kind: 'still', img: P('A06_crt_static'), tint: 'uv', amount: 0.5, push: true, seed: 7, grain: 0.42 },
  { t0: 18.083, kind: 'wyoming', img: P('A07_wyoming'), tint: 'none', amount: 0, seed: 8, grain: 0.4, vig: 0.5,
    tears: [18.083, 19.093] },
  // «Нас крипипасты убили, сорри, меня уже нет» — the crew, покадрово; disintegrates on «меня уже нет»; red bleeds in on «на красном фоне»
  { t0: 21.542, kind: 'seq', frames: SEQ('parking'), order: [0, 1, 2, 4, 3, 5, 6, 8, 7], tint: 'green', amount: 0.6, seed: 25, shake: 6, grain: 0.34,
    dissolveAt: 23.127, tintAt: { t: 24.074, tint: 'red' } },
  // «На красном фоне веб-камер сидел, но не человек» — the room; on «но не человек» the chair is empty (in-set jump on the snare)
  { t0: 25.234, kind: 'still', img: P('A08_redroom_chair'), tint: 'red', amount: 0.72, push: true, seed: 11, grain: 0.3,
    jumps: [{ t: 26.802, img: P('A23_redroom_wide') }, { t: 28.648, img: P('A09_webcam_led') }],
    led: null, sub: { t0: 25.45, t1: 26.75, text: '— он там уже третьи сутки' } },

  // ── VERSE 29.63–44.40
  // «Ты чё, за [имя A], madk1d?» — «За [имя B]»: district, corridors, stairwell
  { t0: 29.600, kind: 'leak', sh: L('storage', 'fwd', 20, { seed: 5 }), tint: 'green', amount: 0.55, grain: 0.22 },
  { t0: 30.987, kind: 'still', img: P('A10_stair_phone'), tint: 'green', amount: 0.6, push: true, seed: 21, shake: 8, cover: true, fy: 0.42 },
  { t0: 31.916, kind: 'leak', sh: L('stair', 'cctv', 14, { clock0: 3 * 3600 + 14 * 60 + 7, date: '14-10-2026', label: 'CAM 03 · ПОДЪЕЗД 2' }), tint: 'green', amount: 0.35, grain: 0.2 },
  // «Весь в серебре, но вампир» — silver, flashes; mirror flash on «вампир» (35.14)
  { t0: 33.170, kind: 'still', img: P('A15_chrome_hands'), tint: 'teal', amount: 0.42, seed: 17, shake: 9, flash: true, flashes: [33.170, 33.739, 34.209] },
  { t0: 34.743, kind: 'still', img: P('A14_chrome_mirror'), tint: 'teal', amount: 0.42, seed: 16, shake: 7, fy: 0.46, flash: true, flashes: [35.125, 35.608] },
  // «У вас откаты?…» — currency, the rate in the dark
  { t0: 36.328, kind: 'leak', sh: L('cash', 'fwd', 11, { seed: 7 }), tint: 'green', amount: 0.5, grain: 0.22 },
  { t0: 36.989, kind: 'still', img: P('A11_rate_phone'), tint: 'green', amount: 0.55, push: true, seed: 19, shake: 7, cover: true, fy: 0.55 },
  { t0: 38.377, kind: 'still', img: P('A22_cash'), tint: 'green', amount: 0.65, push: true, seed: 26, shake: 8 },
  { t0: 39.277, kind: 'leak', sh: L('crew', 'story', 12, { user: '██████', ago: '41 мин', segs: 6, cur: 3 }), tint: 'green', amount: 0.5, grain: 0.22 },
  // «Все ваши рыбы вздыхают…» — messages keep landing on a phone in the dark
  { t0: 39.996, kind: 'still', img: P('A24_notifs_phone'), tint: 'green', amount: 0.55, push: true, seed: 27, shake: 6, cover: true, fy: 0.5,
    notif: 40.200, notifOpt: { x: 1920 / 2 - 330, w: 660, step: 60 / 130.02 / 2, max: 7 } },
  // «…когда династия» — the crew, wide
  { t0: 43.050, kind: 'still', img: P('A18_parking_crew'), tint: 'green', amount: 0.62, push: true, seed: 28, shake: 7, flash: true, flashes: [43.706] },
  { t0: 44.379, kind: 'black', tint: 'none', amount: 0, grain: 0.18, vig: 0.8 },
];

for (let i = 0; i < TIMELINE.length; i++) {
  const s = TIMELINE[i];
  if (s.t1 == null) s.t1 = TIMELINE[i + 1] ? TIMELINE[i + 1].t0 : s.t0 + 2;
  if (s.sh) Object.assign(s.sh, { t0: s.t0, t1: s.t1 });
}

export function ASSETS() {
  const a = [];
  for (const s of TIMELINE) {
    if (s.img) a.push(s.img);
    if (s.frames) a.push(...s.frames);
    for (const j of (s.jumps || [])) a.push(j.img);
    if (s.kind === 'leak') for (let i = 1; i <= s.sh.n; i++) a.push(`assets/leak2/${s.sh.id}/${String(i).padStart(3, '0')}.jpg`);
  }
  return a;
}
