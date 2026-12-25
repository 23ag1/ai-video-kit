// Instanced ink birds. Program with its own vertex shader (the kit runtime only does full-screen fragments).
import { LAYERS, skyline, W } from './ridges.js';

async function fetchText(u) { const r = await fetch(u); if (!r.ok) throw new Error(u + ' ' + r.status); return r.text(); }

export async function createBirds(rt) {
  const gl = rt.gl;
  const compile = (type, src, name) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(name + ': ' + gl.getShaderInfoLog(s)); return s; };
  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, await fetchText('shaders/birds/bird.vert'), 'bird.vert'));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, await fetchText('shaders/birds/bird.frag'), 'bird.frag'));
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error('birds link: ' + gl.getProgramInfoLog(prog));
  const U = n => gl.getUniformLocation(prog, n);
  // skylines of the ridge masses -> a 1-px-high float texture (for occlusion of what flies behind a ridge)
  const mk = (cols) => {
    const data = new Float32Array(W * 4).fill(-1);
    cols.forEach((L, k) => { if (!L) return; for (let x = 0; x < W; x++) { const y = skyline(L, x); if (y != null) data[x * 4 + k] = y; } });
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32F, W, 1, 0, gl.RGBA, gl.FLOAT, data); return t;
  };
  const sky1 = mk(LAYERS.slice(0, 4)), sky2 = mk([LAYERS[4]]);
  const vao = gl.createVertexArray();
  // ridge depths: far-right, mid-left, mid-right, near-hero, near-right
  const massZ = [44, 24, 24, 8.5, 9.5];
  function draw(o = {}) {
    const { path = [[-2.2, -1.15, 9.2], [.8, .45, 13], [15.5, 7.4, 31]], study = 0, t = 0, pop = [16000, 16000, 16, 0], flight = [1, 1, 1, 1], simpBias = 0, tint = [1, 1, 1] } = o;
    gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, 1920, 1080);
    gl.useProgram(prog); gl.bindVertexArray(vao);
    gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform2f(U('uRes'), 1920, 1080); gl.uniform1f(U('uTime'), t); gl.uniform1f(U('uFocal'), 1400); gl.uniform1f(U('uSimpBias'), simpBias); gl.uniform1f(U('uStudy'), study); gl.uniform3fv(U('uP0'), path[0]); gl.uniform3fv(U('uP1'), path[1]); gl.uniform3fv(U('uP2'), path[2]);
    gl.uniform4fv(U('uPop'), pop); gl.uniform4fv(U('uFlight'), flight); gl.uniform1fv(U('uMassZ'), massZ); gl.uniform3fv(U('uTint'), tint);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, sky1); gl.uniform1i(U('uSky'), 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, sky2); gl.uniform1i(U('uSky2'), 1);
    const n = pop[0] + pop[1] + pop[2];
    gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, n);
    gl.disable(gl.BLEND); gl.bindVertexArray(null);
  }
  return { draw };
}
