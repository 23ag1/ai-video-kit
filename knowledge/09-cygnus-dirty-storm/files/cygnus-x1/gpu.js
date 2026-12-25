// GL plumbing: context, programs (parallel compile where the browser has it), RGBA16F targets, uniforms.
export let gl;
let par = null;

const VS = `#version 300 es
void main() { vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2)); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;
const HEAD = '#version 300 es\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\n';

export function init(canvas) {
  gl = canvas.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true, premultipliedAlpha: false, powerPreference: 'high-performance' });
  if (!gl) throw new Error('WebGL2 недоступен');
  if (!gl.getExtension('EXT_color_buffer_float')) throw new Error('нет EXT_color_buffer_float');
  par = gl.getExtension('KHR_parallel_shader_compile');
  return gl;
}

export const yieldNow = () => new Promise(res => {
  const c = new MessageChannel();
  c.port1.onmessage = () => { c.port1.close(); res(); };
  c.port2.postMessage(0);
});

export async function glsl(names) {
  const parts = await Promise.all(names.map(async n => {
    const r = await fetch(`glsl/${n}.glsl`, { cache: 'no-store' });
    if (!r.ok) throw new Error(`glsl/${n}.glsl: ${r.status}`);
    return r.text();
  }));
  return parts.join('\n');
}

function compile(type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  return s;
}

// Starts compiling and linking without waiting; ready() polls, finish() checks errors.
export function start(fs, defs = '') {
  const src = HEAD + defs + fs, vs = compile(gl.VERTEX_SHADER, VS), f = compile(gl.FRAGMENT_SHADER, src);
  const p = gl.createProgram();
  gl.attachShader(p, vs); gl.attachShader(p, f);
  gl.linkProgram(p);
  const loc = {};
  return { p, vs, f, src, u: n => (n in loc ? loc[n] : (loc[n] = gl.getUniformLocation(p, n))) };
}
export const ready = P => !par || gl.getProgramParameter(P.p, par.COMPLETION_STATUS_KHR);
export function finish(P) {
  if (!gl.getProgramParameter(P.p, gl.LINK_STATUS)) {
    const log = gl.getShaderInfoLog(P.f) || gl.getProgramInfoLog(P.p);
    const line = Number((/0:(\d+)/.exec(log) || [])[1]);
    throw new Error(log + (line ? `\n> ${P.src.split('\n')[line - 1]}` : ''));
  }
  return P;
}
export const program = (fs, defs) => finish(start(fs, defs));

export function target(w, h) {
  gl.activeTexture(gl.TEXTURE0 + 7);
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA16F, w, h);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR],
                        [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  const fb = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT);
  return { t, fb, w, h };
}
export function freeTarget(T) { gl.deleteTexture(T.t); gl.deleteFramebuffer(T.fb); }

// Numbers -> uniform1f, arrays by length (anything longer than 4 is a vec4 array).
export function setU(P, o) {
  gl.useProgram(P.p);
  for (const k in o) {
    const loc = P.u(k);
    if (loc === null) continue;
    const v = o[k];
    if (typeof v === 'number') gl.uniform1f(loc, v);
    else if (v.length === 2) gl.uniform2fv(loc, v);
    else if (v.length === 3) gl.uniform3fv(loc, v);
    else gl.uniform4fv(loc, v);
  }
}
export const draw = () => gl.drawArrays(gl.TRIANGLES, 0, 3);
export function bindTex(unit, tex) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, tex); }
