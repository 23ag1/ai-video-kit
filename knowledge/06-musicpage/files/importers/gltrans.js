// gltrans.js - gl-transitions.com shaders -> transition. Rendering is the official `gl-transition` package;
// shader format/params come from the `gl-transitions` npm collection or a raw .glsl file (with // uniform T name; // = default comments).
import createTransition from 'gl-transition';
import { getGL, makeTexture, bigTriangle } from './glutil.js';

// parse a raw gl-transitions .glsl file: "uniform float amount; // = 0.5" lines -> paramsTypes/defaultParams
export function parseGlsl(glsl, name = 'custom') {
  const paramsTypes = {}, defaultParams = {};
  for (const m of glsl.matchAll(/uniform\s+(\w+)\s+(\w+)\s*;\s*(?:\/\/\s*=\s*(.+))?/g)) {
    paramsTypes[m[2]] = m[1];
    if (m[3]) { const v = m[3].trim(); defaultParams[m[2]] = /^[\d.\-]+$/.test(v) ? Number(v) : v.startsWith('vec') ? v.replace(/vec\d\(|\)/g, '').split(',').map(Number) : v === 'true' ? true : v === 'false' ? false : v; }
  }
  return { name, glsl, paramsTypes, defaultParams };
}

const cache = new Map();
export function drawGlTransition(tr, a, b, k, params = {}) {
  const W = a.width, H = a.height, { canvas, gl } = getGL(W, H, 'webgl', 'gltrans');
  let T = cache.get(canvas); if (!T) cache.set(canvas, T = new Map());
  let t = T.get(tr.glsl);
  if (!t) { gl.bindBuffer(gl.ARRAY_BUFFER, bigTriangle(gl)); t = createTransition(gl, tr); T.set(tr.glsl, t); }
  gl.viewport(0, 0, W, H);
  const A = makeTexture(gl, a), B = makeTexture(gl, b);
  t.draw(k, A, B, W, H, params);
  A.dispose(); B.dispose();
  return canvas;
}
export function registerGlTransition(register, tr, meta = {}) {
  register('transition', `gl:${tr.name}`, (a, b, k, t, p) => drawGlTransition(tr, a, b, k, p),
    tr.defaultParams || {}, { tags: ['gl-transitions', ...(tr.tags || [])], energy: [0, 1], ...meta });
}
