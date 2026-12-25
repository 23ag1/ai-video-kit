// PAPER (drop15): the hook in the intro's language — the night printed on xerox sheets (B&W ink on white or hot-pink paper) that the wind
// throws at the camera. Every sheet is a Verlet cloth (same idea as the 23AG title cloth): paper catches the wind by its normal, flaps,
// tumbles, slaps onto the glass in front of the lens, gets ripped off a taped stack, tears in half. Deterministic: each section is
// re-simulated from its start at 120 Hz (frames are rendered in order, so normally it just steps forward).
import * as THREE from 'three';

export async function makePaper(D) {
  const { W, H, ctx, ih, loadImg, mkcv } = D;
  const R = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  R.setPixelRatio(1); R.setSize(W, H, false); R.outputColorSpace = THREE.SRGBColorSpace; R.setClearColor(0x000000, 0);
  const SC = new THREE.Scene(), CAM = new THREE.PerspectiveCamera(40, W / H, .05, 100);
  SC.add(new THREE.AmbientLight(0xffffff, .55));
  const KEY = new THREE.DirectionalLight(0xfff4e8, 2.1); KEY.position.set(-.6, .9, 1); SC.add(KEY);
  const RIM = new THREE.DirectionalLight(0xff3ea5, 1.3); RIM.position.set(.4, .2, -1); SC.add(RIM);
  const PAPER = { w: '#ebe6da', p: '#ff3ea5' };
  const NX = 14, NY = 20, SW = 1, SH = 1.414, DT = 1 / 120, ZG = -1.7;          // A4 sheet, 1 unit wide; ZG = the glass in front of the lens

  // ---------------------------------------------------------------- xerox prints (made once per photo + paper)
  const TEX = new Map();
  async function print(src, paper) {
    const key = src + paper; if (TEX.has(key)) return TEX.get(key);
    const im = await loadImg(src), c = mkcv(720, 1018), x = c.getContext('2d');
    x.fillStyle = PAPER[paper]; x.fillRect(0, 0, 720, 1018);
    if (im) {
      const pw = 640, ph = 860, t = mkcv(pw, ph), tx = t.getContext('2d'), s = Math.max(pw / im.naturalWidth, ph / im.naturalHeight);
      tx.drawImage(im, (pw - im.naturalWidth * s) / 2, (ph - im.naturalHeight * s) / 2, im.naturalWidth * s, im.naturalHeight * s);
      const d = tx.getImageData(0, 0, pw, ph), a = d.data, pc = new THREE.Color(PAPER[paper]), P = [pc.r * 255, pc.g * 255, pc.b * 255];
      for (let i = 0, q = 0; i < a.length; i += 4, q++) {
        let l = (a[i] * .3 + a[i + 1] * .59 + a[i + 2] * .11) / 255;
        l = Math.min(1, Math.max(0, (l - .14) / .6)); l = l * l * (3 - 2 * l);                                   // toner: crushed, hard
        l += (ih(q, 17, 3) - .5) * .16; if (ih(q, 5, 9) > .9985) l = 0;                                           // grit + toner specks
        const ink = 1 - Math.min(1, Math.max(0, l)); for (let k = 0; k < 3; k++) a[i + k] = P[k] * (1 - .93 * ink);
      }
      tx.putImageData(d, 0, 0); x.drawImage(t, 40, 52);
      x.globalAlpha = .07; x.fillStyle = '#000'; for (let k = 0; k < 5; k++) x.fillRect(60 + ih(k, 3, 1) * 600, 0, 1 + ih(k, 4, 1) * 3, 1018);   // drum streaks
      x.globalAlpha = 1;
    }
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4; TEX.set(key, tex); return tex;
  }
  // a jagged rip down the sheet: alpha masks for the left / right half (u of the rip at row v)
  const ripU = (v, seed) => .5 + .06 * Math.sin(v * 9 + seed) + (ih(Math.floor(v * 60), seed, 2) - .5) * .05;
  function ripMask(side, seed) {
    const c = mkcv(128, 256), x = c.getContext('2d'); x.fillStyle = '#000'; x.fillRect(0, 0, 128, 256); x.fillStyle = '#fff';
    x.beginPath(); x.moveTo(side < 0 ? 0 : 128, 0); for (let j = 0; j <= 64; j++) x.lineTo(ripU(j / 64, seed) * 128, j / 64 * 256); x.lineTo(side < 0 ? 0 : 128, 256); x.fill();
    return new THREE.CanvasTexture(c);
  }

  // ---------------------------------------------------------------- one sheet = a cloth patch (columns c0..c1 of the A4 grid)
  function mkSheet(spec, tex, c0 = 0, c1 = NX - 1, mask = null) {
    const nx = c1 - c0 + 1, n = nx * NY, p = new Float32Array(n * 3), o = new Float32Array(n * 3), idx = [], uv = new Float32Array(n * 2);
    for (let j = 0; j < NY; j++) for (let i = 0; i < nx; i++) { const k = j * nx + i; uv[k * 2] = (c0 + i) / (NX - 1); uv[k * 2 + 1] = 1 - j / (NY - 1); }
    for (let j = 0; j < NY - 1; j++) for (let i = 0; i < nx - 1; i++) { const a = j * nx + i, b = a + 1, d = a + nx, e = d + 1; idx.push(a, d, b, b, d, e); }
    const C = [], rx = SW / (NX - 1), ry = SH / (NY - 1);
    const link = (a, b, r, s) => C.push([a, b, r, s]);
    for (let j = 0; j < NY; j++) for (let i = 0; i < nx; i++) {
      const k = j * nx + i;
      if (i < nx - 1) link(k, k + 1, rx, 1); if (j < NY - 1) link(k, k + nx, ry, 1);
      if (i < nx - 2) link(k, k + 2, 2 * rx, .35); if (j < NY - 2) link(k, k + 2 * nx, 2 * ry, .35);       // paper stiffness
      if (i < nx - 1 && j < NY - 1) link(k, k + nx + 1, Math.hypot(rx, ry), .6);
    }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); g.setIndex(idx);
    const front = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: tex, alphaMap: mask, alphaTest: mask ? .5 : 0, roughness: .88, side: THREE.FrontSide }));
    const back = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: new THREE.Color(PAPER[spec.paper || 'w']).multiplyScalar(.8), emissive: new THREE.Color(PAPER[spec.paper || 'w']).multiplyScalar(.22), alphaMap: mask, alphaTest: mask ? .5 : 0, roughness: .95, side: THREE.BackSide }));
    SC.add(front); SC.add(back);
    return { spec, nx, n, p, o, C, g, front, back, c0, pins: [], alive: false };
  }
  // place a sheet flat at spec.at, rotated by spec.rot (euler), moving with spec.vel and spinning with spec.spin
  function launch(S, spec) {
    const m = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...(spec.rot || [0, 0, 0]))), v = new THREE.Vector3(), w = new THREE.Vector3(...(spec.spin || [0, 0, 0]));
    const at = new THREE.Vector3(...spec.at), vel = new THREE.Vector3(...(spec.vel || [0, 0, 0])), sc = spec.scale || 1;
    for (let j = 0; j < NY; j++) for (let i = 0; i < S.nx; i++) {
      const k = j * S.nx + i; v.set(((S.c0 + i) / (NX - 1) - .5) * SW * sc, (.5 - j / (NY - 1)) * SH * sc, 0).applyMatrix4(m);
      const u = vel.clone().add(w.clone().cross(v)); S.p[k * 3] = at.x + v.x; S.p[k * 3 + 1] = at.y + v.y; S.p[k * 3 + 2] = at.z + v.z;
      S.o[k * 3] = S.p[k * 3] - u.x * DT; S.o[k * 3 + 1] = S.p[k * 3 + 1] - u.y * DT; S.o[k * 3 + 2] = S.p[k * 3 + 2] - u.z * DT;
    }
    if (sc !== 1) S.C.forEach(c => { c[2] *= sc; });
    S.pins = (spec.pins || []).filter(([i]) => i >= S.c0 && i < S.c0 + S.nx).map(([i, j, tr]) => { const k = j * S.nx + (i - S.c0); return [k, S.p[k * 3], S.p[k * 3 + 1], S.p[k * 3 + 2], tr]; });
    S.alive = true;
  }

  // ---------------------------------------------------------------- physics
  const nrm = new Float32Array(3);
  function normalAt(S, k) {
    const i = k % S.nx, j = (k / S.nx) | 0, P = S.p, a = j * S.nx + Math.max(0, i - 1), b = j * S.nx + Math.min(S.nx - 1, i + 1), c = Math.max(0, j - 1) * S.nx + i, d = Math.min(NY - 1, j + 1) * S.nx + i;
    const ux = P[b * 3] - P[a * 3], uy = P[b * 3 + 1] - P[a * 3 + 1], uz = P[b * 3 + 2] - P[a * 3 + 2], vx = P[d * 3] - P[c * 3], vy = P[d * 3 + 1] - P[c * 3 + 1], vz = P[d * 3 + 2] - P[c * 3 + 2];
    let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; const l = Math.hypot(nx, ny, nz) || 1; nrm[0] = nx / l; nrm[1] = ny / l; nrm[2] = nz / l;
  }
  function step(S, t, wind) {
    const P = S.p, O = S.o, gl = S.spec.glass && t >= S.spec.glass[0] && t < S.spec.glass[1], gz = gl ? (S.spec.glass[2] ?? ZG) : 0;
    for (let k = 0; k < S.n; k++) {
      const q = k * 3, vx = (P[q] - O[q]) * .996, vy = (P[q + 1] - O[q + 1]) * .996, vz = (P[q + 2] - O[q + 2]) * .996;
      O[q] = P[q]; O[q + 1] = P[q + 1]; O[q + 2] = P[q + 2];
      const w = wind(P[q], P[q + 1], P[q + 2], t, S.spec), rx = w[0] - vx / DT, ry = w[1] - vy / DT, rz = w[2] - vz / DT;
      normalAt(S, k); const dn = (rx * nrm[0] + ry * nrm[1] + rz * nrm[2]) * 2.6;
      P[q] += vx + (dn * nrm[0] + rx * .12) * DT * DT; P[q + 1] += vy + (dn * nrm[1] + ry * .12 - 1.2) * DT * DT; P[q + 2] += vz + (dn * nrm[2] + rz * .12) * DT * DT;
    }
    for (let it = 0; it < 7; it++) {
      for (const [a, b, r, s] of S.C) {
        const A = a * 3, B = b * 3, dx = P[B] - P[A], dy = P[B + 1] - P[A + 1], dz = P[B + 2] - P[A + 2], d = Math.hypot(dx, dy, dz) || 1e-6;
        if (s < 1 && d < r) continue;                                                                         // bending only resists stretch: paper folds, never buckles back
        const f = (d - r) / d * .5 * s; P[A] += dx * f; P[A + 1] += dy * f; P[A + 2] += dz * f; P[B] -= dx * f; P[B + 1] -= dy * f; P[B + 2] -= dz * f;
      }
      for (const [k, x, y, z, tr] of S.pins) if (t < tr) { P[k * 3] = x; P[k * 3 + 1] = y; P[k * 3 + 2] = z; }
      if (gl) for (let k = 0; k < S.n; k++) if (P[k * 3 + 2] > gz) P[k * 3 + 2] = gz;
    }
  }

  // a throw: add velocity v + spin w (around the sheet centre) once
  function kickSheet(S, { v, w }) {
    let cx = 0, cy = 0, cz = 0; for (let k = 0; k < S.n; k++) { cx += S.p[k * 3]; cy += S.p[k * 3 + 1]; cz += S.p[k * 3 + 2]; } cx /= S.n; cy /= S.n; cz /= S.n;
    for (let k = 0; k < S.n; k++) { const rx = S.p[k * 3] - cx, ry = S.p[k * 3 + 1] - cy, rz = S.p[k * 3 + 2] - cz;
      S.o[k * 3] -= (v[0] + w[1] * rz - w[2] * ry) * DT; S.o[k * 3 + 1] -= (v[1] + w[2] * rx - w[0] * rz) * DT; S.o[k * 3 + 2] -= (v[2] + w[0] * ry - w[1] * rx) * DT; }
  }

  // ---------------------------------------------------------------- a section: sheets + wind, simulated from t0
  async function section(def) {
    const sheets = [];
    for (const sp of def.sheets) {
      const tex = await print(sp.img, sp.paper || 'w');
      if (sp.tear) {                                                                // two halves joined by the rip line; the join breaks at sp.tear
        const seed = Math.floor(sp.t0 * 100), L = mkSheet(sp, tex, 0, 8, ripMask(-1, seed)), Rr = mkSheet(sp, tex, 6, NX - 1, ripMask(1, seed));
        L.twin = Rr; sheets.push(L, Rr);
      } else sheets.push(mkSheet(sp, tex));
    }
    sheets.forEach(S => { S.C0 = S.C.map(c => c.slice()); S.front.visible = S.back.visible = false; });
    let simT = Infinity;
    const reset = () => { sheets.forEach(S => { S.alive = false; S.C = S.C0.map(c => c.slice()); }); simT = def.a; };
    function advance(ta) {
      if (ta < simT) reset();
      while (simT < ta) {
        for (const S of sheets) {
          if (!S.alive && simT >= S.spec.t0) launch(S, S.spec);
          if (!S.alive) continue;
          if (S.twin && S.twin.alive && simT < S.spec.tear) {                         // keep the halves glued along the overlap columns
            const T = S.twin; for (let j = 0; j < NY; j++) for (let i = 0; i < 3; i++) { const a = (j * S.nx + 6 + i) * 3, b = (j * T.nx + i) * 3;
              for (let c = 0; c < 3; c++) { const m = (S.p[a + c] + T.p[b + c]) / 2; S.p[a + c] = T.p[b + c] = m; } }
          }
          if (S.spec.kick && Math.abs(simT - S.spec.kick.t) < DT / 2) kickSheet(S, S.spec.kick);
          step(S, simT, def.wind);
          if (S.twin && Math.abs(simT - S.spec.tear) < DT / 2) {                       // the rip: the halves get kicked apart
            const kick = (Q, sx) => { for (let k = 0; k < Q.n; k++) { Q.o[k * 3] -= sx * 1.6 * DT; Q.o[k * 3 + 2] -= .8 * DT; } };
            kick(S, -1); kick(S.twin, 1);
          }
        }
        simT += DT;
      }
    }
    async function draw(ta, cam = {}) {
      advance(ta);
      for (const S of sheets) {
        let vis = S.alive; if (vis) { let zc = 0; for (let k = 0; k < S.n; k++) zc += S.p[k * 3 + 2]; vis = zc / S.n < -.15; }
        S.front.visible = S.back.visible = vis; if (vis) { S.g.attributes.position.needsUpdate = true; S.g.computeVertexNormals(); S.g.computeBoundingSphere(); }
      }
      CAM.position.set(cam.x || 0, cam.y || 0, 0); CAM.rotation.set(cam.rx || 0, cam.ry || 0, cam.rz || 0);
      R.render(SC, CAM); ctx.drawImage(R.domElement, 0, 0, W, H);
      sheets.forEach(S => { S.front.visible = S.back.visible = false; });
    }
    return { draw, has: ta => ta >= def.a - 1 / 60 && ta < def.b - 1 / 60 };
  }
  return { section, ZG };
}
