// POPFX: the pop-art toolkit shared by the chorus modules (owner 10-27: «попарт можно юзать прикольно, делай прям разные эффекты на нем»;
// «когда все объекты летят — рандомизируй их эффекты»). wall() = a grid of copies, each cell its own paper colour + effect, re-rolled on every
// beat step; treat() = an effect applied INSIDE a layer's silhouette (for groups of flying 3D objects).
export function makePopFX(D) {
  const { ctx, W, H, FX, ih, mkcv } = D;
  const EFX = [['popart', {}], ['riso', {}], ['bit1', {}], ['linocut', {}], ['duotone', { punch: .7 }], ['engrave', {}], ['xerox', {}], ['newsprint', { dark: 1 }],
    ['sobelPaper', {}], ['edgeneon', {}], ['thermal', {}], ['pixelsort', {}], ['blockglitch', {}], ['rgbsplit', {}], ['crt', {}], ['vhs', {}], ['jpegrot', {}],
    ['ps2', {}], ['popart', { neg: 1 }], ['riso', { neg: 1 }], ['bit1', { neg: 1 }]];
  const PAL = ['#ff3ea5', '#0b0b0b', '#ebe6da', '#7fffd4', '#ffe600', '#3a8bff'];
  const pick = (a, b, c = 3) => EFX[Math.floor(ih(a, b, c) * EFX.length) % EFX.length];
  const buf = mkcv(W, H), bx = buf.getContext('2d'), layer = mkcv(W, H), lx = layer.getContext('2d');
  function treat(src, eff, ta, seed) {
    bx.globalCompositeOperation = 'source-over'; bx.fillStyle = '#000'; bx.fillRect(0, 0, W, H); bx.drawImage(src, 0, 0);
    const r = FX.apply(buf, eff[0], eff[1], ta, seed);
    lx.globalCompositeOperation = 'source-over'; lx.clearRect(0, 0, W, H); lx.drawImage(r, 0, 0);
    lx.globalCompositeOperation = 'destination-in'; lx.drawImage(src, 0, 0); lx.globalCompositeOperation = 'source-over';
    return layer;
  }
  // C×R wall; draw(g, n) paints cell n's full-frame content onto g (already filled with the cell's paper colour); step = the beat step index
  const cell = mkcv(W, H), cx = cell.getContext('2d');
  function wall(ta, C, R, step, draw, o = {}) {
    const cw = W / C, ch = H / R, sw0 = Math.min(W, H * cw / ch), sh0 = sw0 * ch / cw;
    for (let j = 0; j < R; j++) for (let i = 0; i < C; i++) {
      const n = j * C + i, lt = o.appear ? ta - o.appear(n) : 1; if (lt < 0) continue;
      cx.globalCompositeOperation = 'source-over'; cx.globalAlpha = 1; cx.filter = 'none';
      cx.fillStyle = PAL[Math.floor(ih(n, step, 7) * PAL.length) % PAL.length]; cx.fillRect(0, 0, W, H); draw(cx, n);
      const eff = (o.plain && o.plain(n)) ? null : pick(n, step, o.seed || 3), r = eff ? FX.apply(cell, eff[0], eff[1], ta, n + step * 31) : cell;
      const s = Math.min(1, .55 + 6 * lt), w = cw * s, h = ch * s;
      ctx.drawImage(r, (W - sw0) / 2, (H - sh0) / 2, sw0, sh0, i * cw + (cw - w) / 2, j * ch + (ch - h) / 2, w, h);
    }
    ctx.fillStyle = '#000'; for (let i = 1; i < C; i++) ctx.fillRect(i * cw - 3, 0, 6, H); for (let j = 1; j < R; j++) ctx.fillRect(0, j * ch - 3, W, 6);
  }
  return { EFX, PAL, pick, treat, wall };
}
