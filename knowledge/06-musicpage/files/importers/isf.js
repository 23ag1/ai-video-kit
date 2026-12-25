// isf.js - ISF + ShaderToy -> pass / transition. Rendering is the interactive-shader-format package (ISFRenderer);
// ShaderToy is converted to ISF source (mainImage wrapper), gl-transitions are handled in gltrans.js.
import ISFRenderer from 'interactive-shader-format/src/ISFRenderer.js';
import { getGL } from './glutil.js';

// ShaderToy mainImage -> ISF. iChannel0 = inputImage (our frame). Not supported: iChannel1-3, multi-pass buffers, sound, mouse.
export function shadertoyToIsf(src, { name = 'shadertoy' } = {}) {
  if (/iChannel[1-3]/.test(src)) console.warn(`${name}: iChannel1-3 not supported (reads black)`);
  const head = `/*{"DESCRIPTION":"${name} (ShaderToy)","INPUTS":[{"NAME":"inputImage","TYPE":"image"}]}*/
#define iChannel0 inputImage
#define iChannel1 inputImage
#define iChannel2 inputImage
#define iChannel3 inputImage
#define texture texture2D
#define iTime TIME
#define iGlobalTime TIME
#define iFrame FRAMEINDEX
`;
  const decl = `
vec3 iResolution; vec4 iMouse = vec4(0.); vec4 iDate = vec4(0.); float iTimeDelta = 0.0166;
vec3 iChannelResolution[4];
`;
  const tail = `
void main(){ iResolution = vec3(RENDERSIZE, 1.); iChannelResolution[0] = iResolution;
  vec4 c = vec4(0.); mainImage(c, isf_FragNormCoord * RENDERSIZE); gl_FragColor = vec4(c.rgb, 1.); }`;
  // `fragCoord` is a mainImage parameter name in user code, so only define it after mainImage: wrap via a rename of the param.
  const body = src.replace(/#define\s+fragCoord[^\n]*\n/g, '');
  return head.replace('#define fragCoord isf_FragCoord\n', '') + decl + body + tail;
}

const renderers = new Map();   // per (W,H,source)
function rendererFor(W, H, isfSource) {
  const { canvas, gl } = getGL(W, H, 'webgl', 'isf');
  const key = canvas;
  let m = renderers.get(key); if (!m) renderers.set(key, m = new Map());
  let r = m.get(isfSource);
  if (!r) {
    r = new ISFRenderer(gl); r.loadSource(isfSource); if (!r.valid) throw new Error("ISF compile failed: " + r.error);
    r.setDateUniforms = function () { this.setValue('TIME', this.__t || 0); this.setValue('TIMEDELTA', 1 / 30); this.setValue('FRAMEINDEX', this.__f || 0); };
    m.set(isfSource, r);
  }
  return { r, canvas, gl };
}
// deterministic: TIME comes from t. Persistent buffers (feedback) depend on frame history and are only correct when rendered in order.
export function drawIsf(isfSource, inputs, t, W, H) {
  const { r, canvas } = rendererFor(W, H, isfSource);
  r.__t = t; r.__f = Math.round(t * 30); r.program.use(); r.contextState.textureIndex = r.renderBuffers.length;   // ISF binds its pass buffers to units 0..n-1 inside draw(); keep image inputs above them
  for (const [k, v] of Object.entries(inputs)) r.setValue(k, v);
  r.gl.activeTexture(r.gl.TEXTURE15);   // draw() unbinds whatever unit is active before drawing
  r.draw(canvas);
  return canvas;
}
// does the ISF header declare the transition inputs (startImage/endImage/progress)?
export function isfIsTransition(src) { return /"NAME"\s*:\s*"startImage"/.test(src) && /"NAME"\s*:\s*"endImage"/.test(src); }
export function isfDefaults(src) {
  const m = src.match(/\/\*([\s\S]*?)\*\//); const o = {};
  try { for (const i of JSON.parse(m[1]).INPUTS || []) if (i.TYPE !== 'image' && i.DEFAULT !== undefined && i.NAME !== 'progress') o[i.NAME] = i.DEFAULT; } catch { /* no header */ }
  return o;
}

export function registerIsf(register, name, source, { shadertoy = false, meta = {} } = {}) {
  const isf = shadertoy ? shadertoyToIsf(source, { name }) : source;
  const defaults = isfDefaults(isf);
  if (!shadertoy && isfIsTransition(isf)) {
    register('transition', name, (a, b, k, t, p) => drawIsf(isf, { ...p, startImage: a, endImage: b, progress: k }, t, a.width, a.height),
      defaults, { tags: ['isf'], energy: [0, 1], ...meta });
  } else {
    register('pass', name, (src, t, p) => {
      const inputs = { ...p }; delete inputs.amt; inputs.inputImage = src;
      return drawIsf(isf, inputs, t, src.width, src.height);
    }, defaults, { tags: [shadertoy ? 'shadertoy' : 'isf'], energy: [0, 1], ...meta });
  }
}
