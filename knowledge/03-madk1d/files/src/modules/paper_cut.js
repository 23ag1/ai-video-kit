// PAPER cut sheet: what the wind does with the prints on each hit. Same sections as the NIGHT pass; under the sheets the dark B&W photos
// keep cutting (the intro's formula: an acting object on top, photos underneath).
export async function makePaperCut(PP, D) {
  const { ctx, W, H, ih, clamp01, loadImg } = D, ZG = PP.ZG;
  const N = k => `/assets/gen/night/${k}.png`, SV = k => `/assets/gen/silver/${k}.png`;
  let sd = 1; const rnd = () => ih(sd++, 77, 5);
  // a print thrown at the camera from the dark, tumbling
  const fly = (t0, img, o = {}) => { const x = o.x ?? (rnd() - .5) * 2.4, y = o.y ?? (rnd() - .5) * 2.4, z = o.z ?? -7 - rnd() * 3;
    return { t0, img, paper: o.p || 'w', at: [x, y, z], vel: o.v || [-x * .35 + (rnd() - .5), -y * .35 + (rnd() - .5), 5 + rnd() * 2.5],
      rot: [(rnd() - .5) * 2.4, (rnd() - .5) * 2.4, (rnd() - .5) * 2], spin: [(rnd() - .5) * 7, (rnd() - .5) * 7, (rnd() - .5) * 5] }; };
  // a print that smacks onto the glass in front of the lens ON the hit, stays `hold` s, then the wind takes it past the camera
  let gi = 0; const slap = (hit, img, hold, o = {}) => ({ t0: hit - (o.q ? .08 : .2), img, paper: o.p || 'w', at: [o.x || 0, o.y || 0, ZG - (o.q ? .6 : 1.5)], vel: [0, 0, 7.4],
    rot: [(rnd() - .5) * .5, (rnd() - .5) * .7, (rnd() - .5) * .5], spin: [(rnd() - .5) * 2, (rnd() - .5) * 2, 0], glass: [hit - .25, hit + hold, ZG + .004 * (gi++ % 12)], tear: o.tear });
  // a print taped to the wall by its corners; the wind peels it off at `rip` (or rips it in half at `tear`)
  const taped = (img, z, rip, o = {}) => ({ t0: -1, img, paper: o.p || 'w', at: [0, 0, z], rot: [0, 0, (rnd() - .5) * .08], tear: o.tear, cover: o.cover ?? -9,
    kick: o.tear ? undefined : { t: rip + .06, v: [(rnd() < .5 ? -1 : 1) * (3 + rnd() * 2), 1 + rnd() * 1.5, 4.5], w: [(rnd() - .5) * 8, (rnd() - .5) * 10, (rnd() - .5) * 6] },
    pins: [[0, 19, rip], [0, 0, rip + .03], [13, 19, rip + .06], [13, 0, rip + .1]] });
  const SEC = [
    { a: 13.93, b: 15.95, hits: [13.93, 14.26, 14.61, 14.85, 15.33, 15.55, 15.76], base: [0, 0, 3.5], under: ['P1_stairs_run', 'P4_door_kick', 'P5_yard_burst', 'P1_stairs_run'],
      sheets: [fly(13.93, N('P1_stairs_run'), { z: -6 }), fly(13.93, N('P4_door_kick'), { p: 'p', z: -8 }), fly(13.95, N('P5_yard_burst'), { z: -9 }), fly(13.97, N('P3_flight_leap'), { z: -10 }),
        slap(14.26, N('P2_scream_fish'), .3), fly(14.61, N('P1_stairs_run'), { p: 'p' }), fly(14.85, N('P5_yard_burst')), fly(15.33, N('P4_door_kick')), fly(15.55, N('P2_scream_fish'), { p: 'p' }),
        slap(15.76, N('P3_flight_leap'), .3)] },
    { a: 21.122, b: 24.74, hits: [21.122, 21.55, 21.84, 22.24, 22.71, 22.95, 23.15, 23.63, 24.11, 24.51], base: [0, 0, 1.2], under: ['Z1_corridor_run', 'Z2_door_smash', 'Z4_ledge', 'Z6_snow_crash'],
      sheets: [taped(N('Z3_rooftop_edge'), -2.43, 99, { cover: 24.11 }), taped(N('Z7_snow_lie'), -2.42, 24.11, { p: 'p', cover: 23.63 }), taped(N('Z6_snow_crash'), -2.41, 23.68, { tear: 23.63, cover: 22.71 }),
        taped(N('Z5_midair'), -2.40, 22.71, { cover: 22.24 }), taped(N('Z4_ledge'), -2.39, 22.24, { p: 'p', cover: 21.84 }), taped(N('Z2_door_smash'), -2.38, 21.84, { cover: 21.55 }), taped(N('Z1_corridor_run'), -2.37, 21.55)] },
    { a: 27.52, b: 28.47, hits: [27.52, 27.72, 28.26], base: [0, -5, 1], under: ['M2_fall'],
      sheets: [fly(27.52, N('M1_hold_window'), { x: 0, y: 1.8, z: -3.2, v: [0, -4, 1] }), fly(27.72, N('M2_fall'), { x: .3, y: 2, z: -3.6, v: [0, -5, 1.2], p: 'p' }), slap(28.26, N('M3_smash'), .25)] },
    { a: 28.47, b: 32.36, hits: [28.47, 28.86, 29.03, 29.6, 29.88, 30.31, 30.53, 30.99, 31.35, 31.49, 31.92, 32.11], base: [0, 0, 3], under: ['F1_circle', 'F2_punch', 'F7_crowd_jump', 'F6_wrestle'],
      sheets: [fly(28.47, N('F1_circle'), { z: -6 }), fly(28.86, N('F2_punch'), { x: -3, y: .2, z: -4, v: [9, 0, 2] }), fly(29.03, N('F6_wrestle'), { x: 3, y: -.2, z: -4, v: [-9, .5, 2], p: 'p' }),
        slap(29.6, N('F8_fist_cam'), .26), fly(29.88, N('F5_yell'), { z: -5 }), fly(30.31, N('F7_crowd_jump'), { x: -3, y: -.4, z: -4, v: [9, 1, 2] }),
        fly(30.53, N('F6_wrestle'), { x: 3, y: .5, z: -4, v: [-9, -.5, 2] }), slap(30.99, N('F3_fall'), .4, { tear: 31.35 }), fly(31.35, N('F7_crowd_jump'), { p: 'p' }),
        fly(31.49, N('F5_yell')), slap(31.92, N('F2_punch'), .5)] },
    { a: 32.36, b: 34.74, hits: [32.36, 32.79, 33.02, 33.17, 33.44, 33.56, 33.74, 34.02, 34.21, 34.48], base: [5.5, .4, 1.5], under: ['C5_drift_real', 'C2_window_rings', 'C4_redsmoke', 'C6_roof'],
      sheets: [fly(32.36, N('C5_drift_real'), { x: -1.3, y: .2, z: -3, v: [5, 0, .8] }), fly(32.79, N('C2_window_rings'), { x: -1.3, y: -.4, z: -2.8, v: [6, .5, .8], p: 'p' }),
        fly(33.02, SV('S1_rings_s0'), { x: -1.2, y: .5, z: -2.6, v: [6, -.5, .8] }), fly(33.17, SV('S2_chains_s0'), { x: -1.4, y: 0, z: -3.2, v: [6, 0, 1] }),
        slap(33.56, N('C4_redsmoke'), .16, { p: 'p' }), slap(33.74, SV('S3_redeye_s2'), .26), fly(34.02, N('C6_roof'), { x: -1.3, y: -.3, z: -2.8, v: [6, .3, .8] }),
        slap(34.21, N('C3_inside'), .25), fly(34.48, N('C5_drift_real'), { x: -1.3, y: .4, z: -2.8, v: [6, 0, .8], p: 'p' })] },
    { a: 34.74, b: 43.42, hits: [34.74, 35.16, 35.41, 35.61, 35.76, 36.05, 36.33, 36.74, 36.99, 37.5, 37.86, 38.38, 38.76, 39.28, 39.74, 40.0, 41.59, 41.85, 42.07, 42.35, 42.67, 42.81, 43.05],
      base: [0, .3, 4.5], under: ['W5_salute', 'W11_battery', 'W3_smoke_run', 'W14_run_cam', 'W12_hip_fire'],
      sheets: [
        slap(34.74, N('W6_lighter'), .38), ...[35.16, 35.41, 35.61, 35.76].map((t, i) => fly(t, N(['W9_candle_at_cam', 'W12_hip_fire', 'W13_sparks_face', 'W1_candle_cam'][i]), { p: i % 2 ? 'p' : 'w' })),
        slap(36.05, N('W14_run_cam'), .24), fly(36.33, N('W4_garage_roof')), fly(36.5, N('W2_behind_car'), { p: 'p' }), fly(36.74, N('W10_duck')),
        slap(36.99, N('W8_cracker_throw'), .45, { tear: 37.5 }), fly(37.5, N('W3_smoke_run'), { p: 'p' }), fly(37.6, N('W9_candle_at_cam')),
        slap(37.86, N('W12_hip_fire'), .5), slap(38.38, N('W11_battery'), .36, { p: 'p' }), fly(38.76, N('W1_candle_cam')), fly(38.9, N('W13_sparks_face'), { p: 'p' }),
        slap(39.28, N('W9_candle_at_cam'), .4), slap(39.74, N('W7_flare_smoke'), .22, { p: 'p' }), slap(40.0, N('W2_behind_car'), .28),
        ...['P2_scream_fish', 'Z5_midair', 'F8_fist_cam', 'C2_window_rings', 'W14_run_cam', 'M3_smash', 'Z6_snow_crash', 'P3_flight_leap', 'F5_yell', 'W10_duck', 'S3_redeye_s2']
          .map((k, i) => slap(+(40.3 + i * .1154).toFixed(3), k.startsWith('S3') ? SV(k) : N(k), .12 + (i === 10 ? .3 : 0), { p: i % 3 === 1 ? 'p' : 'w', x: (rnd() - .5) * .12, y: (rnd() - .5) * .12, q: 1 })),
        ...[41.59, 41.85, 42.07, 42.35, 42.67].map((t, i) => fly(t, N(['W5_salute', 'W11_battery', 'W4_garage_roof', 'W12_hip_fire', 'W1_candle_cam'][i]), { p: i % 2 ? 'p' : 'w', z: -6 })),
        slap(42.81, N('W5_salute'), .5, { p: 'p', tear: 43.05 })] },
  ];

  // wind: the section's base + slow turbulence + a gust toward the lens on every hit
  const WO = [0, 0, 0];
  const mkWind = sec => (x, y, z, t, sp) => {
    if (sp.cover !== undefined && t < sp.cover - .02) { WO[0] = WO[1] = WO[2] = 0; return WO; }      // a taped print still under the one in front: no wind on it
    let g = 0; for (const h of sec.hits) { const d = t - h; if (d >= 0 && d < .6) g = Math.max(g, Math.exp(-d / .18)); }
    WO[0] = sec.base[0] + 1.6 * Math.sin(1.7 * y + 2.3 * t) + .8 * Math.sin(2.9 * z + 1.1 * t);
    WO[1] = sec.base[1] + 1.4 * Math.sin(1.3 * x + 1.9 * t + 1) + .7 * Math.sin(2.3 * z + 2.7 * t);
    WO[2] = sec.base[2] + 9 * g + 1.2 * Math.sin(1.1 * x + 1.7 * y + 2.1 * t); WO[0] += 3 * g * Math.sin(sp.t0 * 13); return WO;
  };
  const UND = {}; for (const s of SEC) for (const k of s.under) UND[k] = UND[k] || await loadImg(N(k));
  const runs = []; for (const s of SEC) runs.push({ s, sim: await PP.section({ a: s.a, b: s.b, sheets: s.sheets, wind: mkWind(s) }) });

  async function frame(ta) {
    const { s, sim } = runs.find(r => r.sim.has(ta));
    let e = 0, hi = 0; s.hits.forEach((h, i) => { const d = ta - h + 1 / 60; if (d >= 0) { hi = i; if (d < .3) e = Math.max(e, Math.exp(-d / .07)); } });
    ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = 1; ctx.filter = 'none'; ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H);
    const u = UND[s.under[hi % s.under.length]];                                     // underneath: dark B&W photo, cut on the hits
    if (u) { const z = 1.15 + .06 * ((ta - s.hits[hi]) / .5), sc = Math.max(W / u.naturalWidth, H / u.naturalHeight) * z;
      ctx.filter = `grayscale(1) contrast(1.3) brightness(${(.3 + .25 * e).toFixed(3)}) blur(3px)`; ctx.drawImage(u, (W - u.naturalWidth * sc) / 2, (H - u.naturalHeight * sc) / 2, u.naturalWidth * sc, u.naturalHeight * sc); ctx.filter = 'none'; }
    const k = .018 * e; await sim.draw(ta, { x: k * Math.sin(ta * 91), y: k * Math.cos(ta * 73), rz: k * 1.5 * Math.sin(ta * 57) });
    if (s.a === 34.74 && ta >= 43.05) { ctx.globalAlpha = clamp01((ta - 43.1) / .28); ctx.fillStyle = '#000'; ctx.fillRect(0, 0, W, H); ctx.globalAlpha = 1; }
  }
  return { frame, has: ta => runs.some(r => r.sim.has(ta)) };
}
