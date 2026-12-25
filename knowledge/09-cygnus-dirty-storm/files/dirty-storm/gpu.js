// GL plumbing shared by the renderer: shader programs, render targets and data textures, tiled draws and 3D bakes.
// gl is set by init(); everything else works on it.
export let gl;
let TILE = 256, status = () => {}, stop = () => false;

const VS = `#version 300 es
void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }`;

// o.tile: edge of a draw tile, o.status: gets progress text.
export function init(canvas, o = {}) {
  TILE = o.tile ?? TILE;
  status = o.status ?? status;
  gl = canvas.getContext('webgl2', { antialias: false, preserveDrawingBuffer: true, premultipliedAlpha: false });
  if (!gl) throw new Error('WebGL2 unavailable');
  if (!gl.getExtension('EXT_color_buffer_float')) throw new Error('EXT_color_buffer_float unavailable');
  return gl;
}

// fn() true: the viewer wants the GPU back (the camera moved), so a running pass stops after its current tile.
export const onAbort = fn => { stop = fn; };

export async function text(name) {
  const r = await fetch(name, { cache: 'no-store' });
  if (!r.ok) throw new Error(`${name}: ${r.status}`);
  return r.text();
}

function compile(type, src) {
  const s = gl.createShader(type);
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(s);
    const line = Number((/0:(\d+)/.exec(log) || [])[1]);
    const ctx = line ? `\n> ${src.split('\n')[line - 1]}` : '';
    throw new Error(log + ctx);
  }
  return s;
}

export function program(fs) {
  const p = gl.createProgram();
  gl.attachShader(p, compile(gl.VERTEX_SHADER, VS));
  gl.attachShader(p, compile(gl.FRAGMENT_SHADER, fs));
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
  const loc = {};
  return { p, u: n => (n in loc ? loc[n] : (loc[n] = gl.getUniformLocation(p, n))) };
}

// Textures are created on a spare unit so they never replace one bound for a pass.
const SPARE = 7;

export function target(w, h) {
  gl.activeTexture(gl.TEXTURE0 + SPARE);
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA16F, w, h);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  const fb = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  gl.clearColor(0, 0, 0, 0);
  gl.clear(gl.COLOR_BUFFER_BIT);
  return { t, fb, w, h };
}

// Float data in an RGBA32F texture, row width chosen by the reader.
export function dataTexture(data, texels, width) {
  const h = Math.max(1, Math.ceil(texels / width));
  const buf = new Float32Array(width * h * 4);
  buf.set(data);
  gl.activeTexture(gl.TEXTURE0 + SPARE);
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA32F, width, h);
  gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, width, h, gl.RGBA, gl.FLOAT, buf);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
  return t;
}

export function tex3D(internal, n, format, type, data, wrap) {
  gl.activeTexture(gl.TEXTURE0 + SPARE);
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_3D, t);
  if (data) gl.texImage3D(gl.TEXTURE_3D, 0, internal, n[0], n[1], n[2], 0, format, type, data);
  else gl.texStorage3D(gl.TEXTURE_3D, 1, internal, n[0], n[1], n[2]);
  gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, w, wrap);
  return t;
}

const yieldTask = () => new Promise(res => { const ch = new MessageChannel(); ch.port1.onmessage = () => res(); ch.port2.postMessage(0); });
const px = new Float32Array(4);

// Draws a full-screen pass in tiles; a 1-pixel readback after each keeps GPU submissions short.
// False if the viewer asked to stop part-way.
async function tiled(fb, w, h, label) {
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.viewport(0, 0, w, h);
  // A small pass (the viewer's preview) is one short draw: no tiles, no readback stalls.
  // It still yields once, so input and timers get their turn between passes.
  if (w * h <= 400000) { gl.drawArrays(gl.TRIANGLES, 0, 3); await yieldTask(); return !stop(); }
  gl.enable(gl.SCISSOR_TEST);
  const nx = Math.ceil(w / TILE), ny = Math.ceil(h / TILE);
  let ok = true;
  for (let j = 0; j < ny && ok; j++) {
    for (let i = 0; i < nx && ok; i++) {
      gl.scissor(i * TILE, j * TILE, TILE, TILE);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.readPixels(i * TILE, j * TILE, 1, 1, gl.RGBA, gl.FLOAT, px);
      status(`${label} ${j * nx + i + 1}/${nx * ny}`);
      await yieldTask();
      ok = !stop();
    }
  }
  gl.disable(gl.SCISSOR_TEST);
  return ok;
}

// Renders every layer of a 3D texture with the bound program.
export async function bake3D(prog, tex, n, readType, label) {
  const fb = gl.createFramebuffer();
  gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
  gl.viewport(0, 0, n[0], n[1]);
  const buf = readType === gl.FLOAT ? new Float32Array(4) : new Uint8Array(4);
  for (let k = 0; k < n[2]; k++) {
    gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, tex, 0, k);
    gl.uniform1i(prog.u('uLayer'), k);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    if (k % 6 === 5 || k === n[2] - 1) {
      gl.readPixels(0, 0, 1, 1, gl.RGBA, readType, buf);
      status(`${label} ${k + 1}/${n[2]}`);
      await yieldTask();
    }
  }
  gl.deleteFramebuffer(fb);
}

export function bind3D(prog, name, unit, tex) {
  gl.activeTexture(gl.TEXTURE0 + unit);
  gl.bindTexture(gl.TEXTURE_3D, tex);
  gl.uniform1i(prog.u(name), unit);
}

export function bind(prog, name, unit, tex) {
  gl.activeTexture(gl.TEXTURE0 + unit);
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.uniform1i(prog.u(name), unit);
}

export function pass(prog, dst, w, h) {
  gl.bindFramebuffer(gl.FRAMEBUFFER, dst);
  gl.viewport(0, 0, w, h);
  gl.uniform2f(prog.u('uDst'), w, h);
  gl.drawArrays(gl.TRIANGLES, 0, 3);
}

// n samples added to dst, numbered from s0 so a later call continues the sequence. jitter: default only if n > 1.
// False if stopped part-way.
export async function samples(prog, dst, w, h, n, frame0, label, s0 = 0, jitter = n > 1) {
  gl.enable(gl.BLEND);
  gl.blendFunc(gl.ONE, gl.ONE);
  let ok = true;
  for (let s = 0; s < n && ok; s++) {
    const k = s0 + s;
    // R2 low-discrepancy jitter, centred on the pixel
    const jx = (0.5 + k * 0.7548776662466927) % 1 - 0.5, jy = (0.5 + k * 0.5698402909980532) % 1 - 0.5;
    gl.uniform2f(prog.u('uJitter'), jitter ? jx : 0, jitter ? jy : 0);
    gl.uniform1f(prog.u('uFrame'), frame0 + k);
    ok = await tiled(dst.fb, w, h, `${label} ${s + 1}/${n}`);
  }
  gl.disable(gl.BLEND);
  return ok;
}

export const clearTarget = tg => { gl.bindFramebuffer(gl.FRAMEBUFFER, tg.fb); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); };
