// lut.js - .cube LUT -> pass. Parsing is three.js's LUTCubeLoader (3D LUTs only); we only add the WebGL2 trilinear apply.
import { FloatType } from 'three';
import { LUTCubeLoader } from 'three/examples/jsm/loaders/LUTCubeLoader.js';
import { getGL } from './glutil.js';

export function parseCube(text) {
  if (/LUT_1D_SIZE/.test(text) && !/LUT_3D_SIZE/.test(text)) throw new Error('1D .cube LUTs are not supported (3D only)');
  const r = (() => { const l = new LUTCubeLoader(); l.type = FloatType; return l.parse(text); })();
  return { title: r.title, size: r.size, data: r.texture3D.image.data, domainMin: r.domainMin.toArray(), domainMax: r.domainMax.toArray() };
}

const VS = `#version 300 es
in vec2 p; out vec2 uv; void main(){ uv = p*.5+.5; gl_Position = vec4(p,0,1); }`;
const FS = `#version 300 es
precision highp float; precision highp sampler3D;
in vec2 uv; out vec4 o; uniform sampler2D src; uniform sampler3D lut;
uniform float size, strength; uniform vec3 dmin, dmax;
void main(){
  vec4 c = texture(src, uv);
  vec3 x = clamp((c.rgb - dmin) / (dmax - dmin), 0., 1.);
  x = x * ((size - 1.) / size) + .5 / size;          // texel-centre mapping: exact at LUT nodes
  o = vec4(mix(c.rgb, texture(lut, x).rgb, strength), 1.);
}`;
const sh = (gl, t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o);
  if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };

const state = new Map();   // per WxH: program + uploaded LUT textures
export function applyLut(src, lut, strength = 1) {
  const W = src.width, H = src.height, { canvas, gl } = getGL(W, H, 'webgl2');
  let st = state.get(canvas);
  if (!st) {
    const pr = gl.createProgram(); gl.attachShader(pr, sh(gl, gl.VERTEX_SHADER, VS)); gl.attachShader(pr, sh(gl, gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(pr);
    const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, -1, 4, 4, -1]), gl.STATIC_DRAW);
    st = { pr, b, luts: new WeakMap(), src: gl.createTexture() }; state.set(canvas, st);
  }
  let lt = st.luts.get(lut);
  if (!lt) {
    lt = gl.createTexture(); gl.bindTexture(gl.TEXTURE_3D, lt); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage3D(gl.TEXTURE_3D, 0, gl.RGBA16F, lut.size, lut.size, lut.size, 0, gl.RGBA, gl.FLOAT, lut.data);
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, w, gl.CLAMP_TO_EDGE);
    st.luts.set(lut, lt);
  }
  gl.viewport(0, 0, W, H); gl.useProgram(st.pr);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, st.src);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_3D, lt);
  const u = (n) => gl.getUniformLocation(st.pr, n);
  gl.uniform1i(u('src'), 0); gl.uniform1i(u('lut'), 1); gl.uniform1f(u('size'), lut.size); gl.uniform1f(u('strength'), strength);
  gl.uniform3fv(u('dmin'), lut.domainMin); gl.uniform3fv(u('dmax'), lut.domainMax);
  gl.bindBuffer(gl.ARRAY_BUFFER, st.b); const loc = gl.getAttribLocation(st.pr, 'p');
  gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
  return canvas;
}

// registry adapter: registerLut(register, 'lut:name', cubeText) -> pass with params { strength }
export function registerLut(register, name, cubeText, meta = {}) {
  const lut = parseCube(cubeText);
  register('pass', name, (src, t, p) => applyLut(src, lut, p.strength), { strength: 1 }, { tags: ['grade', 'lut'], energy: [0, 1], ...meta });
  return lut;
}
