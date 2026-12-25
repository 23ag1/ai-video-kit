// glutil.js - shared tiny WebGL helpers for the importers: cached offscreen GL canvases + texture wrapper.
const cache = new Map();
export function getGL(W, H, kind = "webgl", owner = "") {
  const key = `${owner}:${kind}:${W}x${H}`;
  if (!cache.has(key)) {
    const canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H;
    const gl = canvas.getContext(kind, { antialias: false, alpha: false, preserveDrawingBuffer: true, premultipliedAlpha: false });
    if (!gl) throw new Error(`importers: ${kind} unavailable`);
    cache.set(key, { canvas, gl });
  }
  return cache.get(key);
}
// gl-texture2d-like object ({bind(unit), shape}) as gl-transition expects. Uploaded flipY so uv (0,0) = bottom-left.
export function makeTexture(gl, src) {
  const tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
    [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  return {
    shape: [src.width, src.height],
    bind(unit) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); return unit; },
    dispose() { gl.deleteTexture(tex); },
  };
}
export function bigTriangle(gl) {
  const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, -1, 4, 4, -1]), gl.STATIC_DRAW);
  return b;
}
