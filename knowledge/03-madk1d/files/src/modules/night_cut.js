// NIGHT cut sheet: which photo on which hit, how the frame moves (always linear: no stop before a cut).
// Sections: line 1 action (13.93–15.95), line 3 (21.122–24.74), the end of line 4 (27.52–28.47: the monitor goes out the window),
// line 5 (28.47–32.36: the fight behind the garages), line 6 (32.36–34.74: the car), the end of the hook (34.74–43.42: the roman-candle war).
export async function makeCut(N, D) {
  const { ctx, W, H, ih, clamp01, loadImg } = D;
  const { SHOT: S, plateT, drawPlate, GRADE, POP, scribbles } = N;
  const IM = {};
  const KEYS = ['P1_stairs_run', 'P2_scream_fish', 'P3_flight_leap', 'P4_door_kick', 'P5_yard_burst', 'Z1_corridor_run', 'Z2_door_smash', 'Z3_rooftop_edge',
    'Z4_ledge', 'Z5_midair', 'Z6_snow_crash', 'Z7_snow_lie', 'M1_hold_window', 'M2_fall', 'M3_smash', 'F1_circle', 'F2_punch', 'F3_fall', 'F5_yell',
    'F6_wrestle', 'F7_crowd_jump', 'F8_fist_cam', 'C2_window_rings', 'C3_inside', 'C4_redsmoke', 'C5_drift_real', 'C6_roof',
    'W1_candle_cam', 'W2_behind_car', 'W3_smoke_run', 'W4_garage_roof', 'W5_salute', 'W6_lighter', 'W7_flare_smoke', 'W8_cracker_throw',
    'W9_candle_at_cam', 'W10_duck', 'W11_battery', 'W12_hip_fire', 'W13_sparks_face', 'W14_run_cam'];
  await Promise.all(KEYS.map(async k => { IM[k] = await loadImg(`/assets/gen/night/${k}.png`); }));
  for (const k of ['S1_rings_s0', 'S2_chains_s0', 'S3_redeye_s2']) IM[k] = await loadImg(`/assets/gen/silver/${k}.png`);
  const sp = (t0, dt, n) => Array.from({ length: n }, (_, i) => +(t0 + i * dt).toFixed(3));
  const RED = 'contrast(1.25) saturate(1.3) brightness(1.05)';

  // ---------------------------------------------------------------- the sheet
  const SEC = [
    { a: 13.93, b: 15.95, hits: [13.93, 14.26, 14.61, 14.85, 15.33, 15.55, 15.76], shots: [
      S(13.93, 'P2_scream_fish', 1.04, .12, .5, .46, 0, 0, -.03, .025, { sc: [['horns', .6, .3, .26, 'r', 14.06]] }),
      S(14.26, 'P1_stairs_run', 1.1, .26, .45, .55, 0, -.03, .02, -.012),
      S(14.61, 'P3_flight_leap', 1.06, .2, .62, .5, 0, 0, -.025, .03),
      S(14.85, 'P3_flight_leap', 1.5, .3, .64, .5, .03, 0, .03, .02, { sc: [['star', .78, .32, .12, 'y', 15.0]] }),
      S(15.33, 'P4_door_kick', 1.08, .2, .5, .5, 0, 0, 0, -.02),
      S(15.55, 'P5_yard_burst', 1.08, .24, .5, .5, 0, 0, .02, 0),
      S(15.76, 'P5_yard_burst', 1.45, .3, .5, .42, 0, 0, -.03, .02, { sc: [['crown', .46, .17, .16, 'y', 15.8]] }),
    ] },
    { a: 21.122, b: 24.74, hits: [21.122, 21.55, 21.84, 22.24, 22.71, 22.95, 23.15, 23.63, 24.11, 24.51], shots: [
      S(21.122, 'Z1_corridor_run', 1.04, .1, .5, .5, 0, 0, 0, .01),
      S(21.55, 'Z1_corridor_run', 1.4, .2, .5, .5, 0, 0, .02, .01),
      S(21.84, 'Z2_door_smash', 1.06, .22, .5, .5, 0, 0, -.02, .02),
      S(22.24, 'Z4_ledge', 1.04, .14, .5, .4, 0, .02, .02, -.01, { sc: [['arrow', .55, .3, .15, 'r', 22.4]] }),
      S(22.71, 'Z5_midair', 1.06, .2, .5, .45, 0, .04, -.04, .05),
      S(22.95, 'Z5_midair', 1.5, .3, .5, .45, 0, .06, .05, .05),
      S(23.15, 'Z6_snow_crash', 1.06, .16, .5, .55, 0, 0, .02, -.02),
      S(23.63, 'Z6_snow_crash', 1.45, .25, .5, .5, 0, 0, -.02, .02, { sc: [['xeye', .51, .49, .07, 'r', 23.7], ['xeye', .56, .49, .07, 'r', 23.72]] }),
      S(24.11, 'Z7_snow_lie', 1.08, .18, .5, .5, 0, 0, 0, .12, { sc: [['halo', .47, .27, .16, 'y', 24.2]] }),
      S(24.51, 'Z3_rooftop_edge', 1.04, .14, .5, .55, 0, .03, 0, 0),
    ] },
    { a: 27.52, b: 28.47, hits: [27.52, 27.72, 28.26], shots: [
      S(27.52, 'M1_hold_window', 1.06, .2, .45, .36, 0, 0, .03, -.02),
      S(27.72, 'M2_fall', 1.08, .3, .5, .5, 0, .05, -.05, .35),
      S(28.26, 'M3_smash', 1.1, .2, .5, .5, 0, 0, .03, -.03),
    ] },
    { a: 28.47, b: 32.36, hits: [28.47, 28.86, 29.03, 29.6, 29.88, 30.31, 30.53, 30.99, 31.35, 31.49, 31.92, 32.11], shots: [
      S(28.47, 'F1_circle', 1.06, .16, .5, .5, 0, 0, -.02, .02),
      S(28.86, 'F2_punch', 1.04, .14, .5, .45, .02, 0, .02, -.02),
      S(29.03, 'F6_wrestle', 1.06, .2, .5, .5, 0, 0, -.03, .03),
      S(29.6, 'F8_fist_cam', 1.04, .25, .5, .45, 0, 0, .03, -.04, { sc: [['bolt', .78, .25, .14, 'y', 29.66]] }),
      S(29.88, 'F5_yell', 1.04, .14, .5, .45, 0, 0, -.03, .02),
      S(30.31, 'F7_crowd_jump', 1.06, .2, .5, .5, 0, 0, .03, -.02),
      S(30.53, 'F6_wrestle', 1.45, .3, .5, .55, .03, 0, .04, -.03),
      S(30.99, 'F3_fall', 1.06, .18, .5, .5, 0, .03, .04, .04),
      S(31.35, 'F7_crowd_jump', 1.4, .3, .5, .45, -.03, 0, -.03, .03),
      S(31.49, 'F5_yell', 1.35, .3, .5, .56, 0, 0, .03, -.03, { sc: [['horns', .5, .44, .3, 'r', 31.53]] }),
      S(31.92, 'F2_punch', 1.5, .3, .5, .4, .03, 0, -.03, .03),
      S(32.11, 'F1_circle', 1.35, .35, .5, .45, 0, 0, .03, .04),
    ] },
    { a: 32.36, b: 34.74, hits: [32.36, 32.79, 33.02, 33.17, 33.44, 33.56, 33.74, 34.02, 34.21, 34.48], shots: [
      S(32.36, 'C5_drift_real', 1.06, .16, .5, .5, 0, 0, -.05, .1),
      S(32.79, 'C5_drift_real', 1.45, .25, .45, .5, .03, 0, .03, .08),
      S(33.02, 'C2_window_rings', 1.06, .22, .5, .45, 0, 0, .03, -.03),
      S(33.17, 'S1_rings_s0', 1.08, .2, .5, .45, 0, 0, -.02, .02),
      S(33.44, 'S2_chains_s0', 1.1, .25, .5, .45, 0, 0, .02, -.02),
      S(33.56, 'C4_redsmoke', 1.06, .2, .5, .5, 0, 0, 0, .03, { grade: RED }),
      S(33.74, 'S3_redeye_s2', 1.12, .22, .5, .4, 0, 0, .02, -.02),
      S(34.02, 'C6_roof', 1.06, .2, .5, .5, 0, 0, -.03, .03),
      S(34.21, 'C3_inside', 1.06, .2, .5, .5, 0, 0, .03, -.02, { sc: [['crown', .52, .33, .14, 'w', 34.3]] }),
      S(34.48, 'C5_drift_real', 1.1, .3, .55, .5, 0, 0, .08, .12),
    ] },
    { a: 34.74, b: 43.42, hits: [34.74, 35.16, 35.41, 35.61, 35.76, 36.05, 36.33, 36.74, 36.99, 37.5, 37.86, 38.38, 38.76, 39.28, 39.74, 40.0,
      41.59, 41.85, 42.07, 42.35, 42.67, 42.81], shots: [
      S(34.74, 'W6_lighter', 1.1, .2, .5, .45, 0, 0, .02, -.01),
      S(35.16, 'W9_candle_at_cam', 1.04, .14, .5, .45, 0, 0, -.02, .02),
      S(35.41, 'W9_candle_at_cam', 1.45, .3, .5, .42, 0, 0, .03, -.02),
      S(35.61, 'W12_hip_fire', 1.06, .2, .5, .5, 0, 0, -.02, .02),
      S(35.76, 'W13_sparks_face', 1.06, .2, .5, .45, 0, 0, .03, -.03, { sc: [['crown', .45, .36, .18, 'y', 35.82]] }),
      S(36.05, 'W14_run_cam', 1.04, .22, .5, .5, 0, 0, -.02, .02),
      S(36.33, 'W4_garage_roof', 1.06, .15, .5, .45, 0, 0, -.02, .02),
      S(36.74, 'W10_duck', 1.06, .22, .5, .5, .02, 0, .03, -.03),
      S(36.99, 'W8_cracker_throw', 1.06, .18, .5, .55, 0, 0, -.02, .03),
      S(37.5, 'W3_smoke_run', 1.06, .22, .5, .5, .03, 0, .02, -.02),
      S(37.86, 'W12_hip_fire', 1.45, .3, .5, .45, -.03, 0, .03, -.02),
      S(38.38, 'W11_battery', 1.04, .14, .5, .5, 0, -.02, 0, .02),
      S(38.76, 'W1_candle_cam', 1.06, .2, .5, .45, 0, 0, -.03, .02),
      S(39.28, 'W9_candle_at_cam', 1.25, .3, .5, .45, 0, 0, .03, -.03, { sc: [['star', .25, .2, .12, 'y', 39.35], ['star', .8, .3, .09, 'y', 39.4]] }),
      S(39.74, 'W7_flare_smoke', 1.06, .18, .5, .5, 0, 0, -.02, .02, { grade: RED }),
      S(40.0, 'W2_behind_car', 1.06, .2, .5, .5, 0, 0, .02, -.02),
      ...sp(40.3, .1154, 11).map((t, i) => S(t, ['P2_scream_fish', 'Z5_midair', 'F8_fist_cam', 'C2_window_rings', 'W14_run_cam', 'M3_smash', 'Z6_snow_crash', 'P3_flight_leap', 'F5_yell', 'W10_duck', 'S3_redeye_s2'][i],
        1.1 + .3 * ih(i, 3, 7), .3, .5, .45, 0, 0, (ih(i, 4, 7) - .5) * .12, 0)),
      S(41.59, 'W5_salute', 1.06, .2, .5, .58, 0, -.02, -.02, .025),             // the last salute as a burst of crops on the hits
      S(41.85, 'W5_salute', 1.6, .3, .58, .62, 0, 0, .03, -.03),
      S(42.07, 'W5_salute', 1.5, .25, .55, .22, 0, .02, -.03, .02),
      S(42.35, 'W11_battery', 1.1, .25, .5, .5, 0, -.03, .02, -.02),
      S(42.67, 'W5_salute', 1.7, .35, .6, .6, 0, -.03, -.03, .03),
      S(42.81, 'W5_salute', 1.08, .25, .5, .55, 0, -.02, .02, .02, { end: 1 }),
    ] },
  ];

  async function frame(ta) {
    const sec = SEC.find(s => ta >= s.a - 1 / 60 && ta < s.b - 1 / 60);
    let k = 0; sec.shots.forEach((s, i) => { if (ta >= s.t - 1 / 60) k = i; });
    const sh = sec.shots[k], lc = Math.max(0, ta - sh.t + 1 / 60), fr = Math.floor(lc * 60 + 1e-6) - 1;
    let e = 0; for (const x of sec.hits) { const d = ta - x + 1 / 60; if (d >= 0 && d < .3) e = Math.max(e, Math.exp(-d / .07)); }
    const z = (sh.z + sh.zv * lc) * (1 + .06 * e) * (1 + .08 * Math.exp(-lc / .05)), amp = W * .014 * e;
    const ox = amp * Math.sin(lc * 97 + k) + W * .004 * Math.sin(ta * 1.7 + k), oy = amp * Math.cos(lc * 71 + k) + W * .003 * Math.sin(ta * 1.3 + k * 2);
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; ctx.filter = 'none'; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
    const im = IM[sh.k]; if (!im) return;
    const T = plateT(im, z, sh.cx + sh.vx * lc, sh.cy + sh.vy * lc, sh.r + sh.rv * lc, ox, oy);
    const end = sh.o.end && ta >= 43.05, ef = end ? Math.floor((ta - 43.05) * 60 + 1e-6) : -1;
    const pop = (fr >= 0 && fr < 2) ? POP[fr] : (ef >= 0 && ef < 2) ? POP[ef] : null;
    drawPlate(T, pop || `${sh.o.grade || GRADE} brightness(${(1 + .3 * e).toFixed(3)})`);   // the hits light the frame, the flash pops on the cuts
    if (lc < .1) for (let i = 1; i <= 3; i++) drawPlate(T, GRADE, .2 * (1 - lc / .1), 1 + .05 * i);                // crash-in zoom blur
    if (sh.o.sc) scribbles(ta, T, sh.o.sc);
    if (end) { ctx.save(); ctx.globalAlpha = clamp01((ta - 43.09) / .28); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); ctx.restore(); }   // the last flash, then black into the verse
  }
  return { frame, has: ta => SEC.some(s => ta >= s.a - 1 / 60 && ta < s.b - 1 / 60) };
}
