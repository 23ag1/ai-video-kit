// NIGHT (drop14): the hook as ONE night of a VK-era crew (~2015), shot with on-camera flash. Only photographs: no CG pretending to be
// real (owner 10-27: inserted phones / fireballs / salutes = «криво и уёбищно»). Action = the photos themselves, cut on the hits, flash pops,
// camera kicks, pushes that never stop before a cut; the era's internet bleeds in as MS Paint / VK-graffiti scribbles. Pure function of ta.
export async function makeNight(D) {
  const { ctx, W, H, ih, mix, clamp01 } = D;
  const SHOT = (t, k, z = 1.06, zv = .12, cx = .5, cy = .5, vx = 0, vy = 0, r = 0, rv = 0, o = {}) => ({ t, k, z, zv, cx, cy, vx, vy, r, rv, o });

  // ---------------------------------------------------------------- plates
  function plateT(im, z, cx, cy, rot, ox, oy) {                 // cover-fit (incl. the rotated bounding box) * z around image point (cx, cy)
    const iw = im.naturalWidth || im.width, ihh = im.naturalHeight || im.height, cs = Math.abs(Math.cos(rot)), sn = Math.abs(Math.sin(rot));
    const BW = W * cs + H * sn, BH = W * sn + H * cs, s = Math.max(BW / iw, BH / ihh) * z, hw = BW / (2 * s * iw), hh = BH / (2 * s * ihh);
    const ux = Math.min(1 - hw, Math.max(hw, cx)), uy = Math.min(1 - hh, Math.max(hh, cy)), c = Math.cos(rot), si = Math.sin(rot);
    const map = (u, v) => { const dx = (u - ux) * iw * s, dy = (v - uy) * ihh * s; return [W / 2 + ox + dx * c - dy * si, H / 2 + oy + dx * si + dy * c]; };
    return { im, iw, ihh, s, ux, uy, rot, ox, oy, map };
  }
  function drawPlate(T, filter, al = 1, zm = 1) {
    ctx.save(); ctx.globalAlpha = al; ctx.filter = filter; ctx.translate(W / 2 + T.ox, H / 2 + T.oy); ctx.rotate(T.rot); ctx.scale(T.s * zm, T.s * zm);
    ctx.drawImage(T.im, -T.ux * T.iw, -T.uy * T.ihh); ctx.restore();
  }
  const GRADE = 'contrast(1.14) saturate(.82) brightness(.97)';
  const POP = ['brightness(2.5) contrast(.8) saturate(.5)', 'brightness(1.55) contrast(.95) saturate(.75)'];   // the flash: 2 frames, then the grade

  // ---------------------------------------------------------------- scribbles: MS Paint / VK graffiti, drawn on and boiling at 12 fps
  const SH = {
    horns: (x, y, s) => [[[x - s * .45, y], [x - s * .62, y - s * .8], [x - s * .2, y - s * .12]], [[x + s * .45, y], [x + s * .62, y - s * .8], [x + s * .2, y - s * .12]]],
    halo: (x, y, s) => [Array.from({ length: 25 }, (_, i) => { const a = i / 22 * Math.PI * 2; return [x + Math.cos(a) * s * .6, y + Math.sin(a) * s * .16]; })],
    crown: (x, y, s) => [[[x - s * .5, y], [x - s * .55, y - s * .55], [x - s * .25, y - s * .25], [x, y - s * .7], [x + s * .25, y - s * .25], [x + s * .55, y - s * .55], [x + s * .5, y], [x - s * .5, y]]],
    star: (x, y, s) => [[0, 2, 4, 1, 3, 0].map(i => { const a = -Math.PI / 2 + i * Math.PI * 2 / 5; return [x + Math.cos(a) * s * .5, y + Math.sin(a) * s * .5]; })],
    bolt: (x, y, s) => [[[x + s * .15, y - s * .6], [x - s * .2, y], [x + s * .12, y], [x - s * .15, y + s * .6]]],
    arrow: (x, y, s) => [[[x + s * 1.1, y - s * .9], [x, y]], [[x + s * .38, y - s * .02], [x, y], [x + s * .04, y - s * .4]]],
    xeye: (x, y, s) => [[[x - s * .2, y - s * .2], [x + s * .2, y + s * .2]], [[x + s * .2, y - s * .2], [x - s * .2, y + s * .2]]],
  };
  const SCOL = { r: '#ff1414', w: '#f4f4f4', g: '#2bff2b', y: '#ffe600' };
  // list: [shape, u, v, size (image-width units), colour, t0]
  function scribbles(ta, T, list) {
    ctx.save(); ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    const bf = Math.floor(ta * 12), yS = T.iw / T.ihh;                       // size is in image-width units: v offsets scale by aspect
    for (const [shape, u, v, s, col, t0] of list) {
      const lt = ta - t0; if (lt < 0) continue;
      const seed = Math.floor(u * 997 + v * 131);
      const pts = SH[shape](u, v, s).map(p => { const q = []; for (let i = 0; i < p.length - 1; i++) for (let j = 0; j < 4; j++) q.push([mix(p[i][0], p[i + 1][0], j / 4), mix(p[i][1], p[i + 1][1], j / 4)]); q.push(p[p.length - 1]); return q; });
      let left = pts.reduce((n, q) => n + q.length - 1, 0) * clamp01(lt / .16);    // drawn on in 0.16 s
      ctx.strokeStyle = SCOL[col]; ctx.lineWidth = W * .0075; ctx.shadowColor = 'rgba(0,0,0,.35)'; ctx.shadowBlur = 2;
      pts.forEach((q, qi) => {
        if (left <= 0) return; ctx.beginPath();
        q.forEach((p, i) => {
          if (i > left) return;
          const [x, y] = T.map(p[0], v + (p[1] - v) * yS), jx = (ih(i + qi * 50, bf, seed) - .5) * W * .006, jy = (ih(i + qi * 50, bf, seed + 1) - .5) * W * .006;
          i ? ctx.lineTo(x + jx, y + jy) : ctx.moveTo(x + jx, y + jy);
        });
        ctx.stroke(); left -= q.length - 1;
      });
    }
    ctx.restore();
  }

  return { SHOT, plateT, drawPlate, GRADE, POP, scribbles };
}
