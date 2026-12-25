// index.js - importers entry. registerAll(register, manifest): turns entries of library.json into registry techniques.
//   manifest entry: { type: 'lut'|'isf'|'shadertoy'|'gl-transition'|'lottie', name, file (text/json content already loaded as `src`) }
// Bundled into dist/importers.js (esbuild) so it works in a plain browser page and in the Remotion project (import from here).
import { registerLut, parseCube, applyLut } from './lut.js';
import ISFRenderer from 'interactive-shader-format/src/ISFRenderer.js';
import { registerIsf, shadertoyToIsf, drawIsf } from './isf.js';
import { registerGlTransition, parseGlsl, drawGlTransition } from './gltrans.js';
import { registerLottie, drawLottie } from './lottie.js';
import glTransitions from 'gl-transitions';

export { ISFRenderer, parseCube, applyLut, shadertoyToIsf, drawIsf, parseGlsl, drawGlTransition, drawLottie, glTransitions };
export function registerEntry(register, e, src) {
  switch (e.type) {
    case 'lut': return registerLut(register, e.name, src, e.meta);
    case 'isf': return registerIsf(register, e.name, src, { meta: e.meta });
    case 'shadertoy': return registerIsf(register, e.name, src, { shadertoy: true, meta: e.meta });
    case 'gl-transition': return registerGlTransition(register, parseGlsl(src, e.name), e.meta);
    case 'lottie': return registerLottie(register, e.name, typeof src === 'string' ? JSON.parse(src) : src, e.meta);
    default: throw new Error(`unknown importer type ${e.type}`);
  }
}
// load every entry of library.json (paths relative to baseUrl) and register it
export async function registerAll(register, baseUrl = '/importers/') {
  const manifest = await (await fetch(baseUrl + 'library.json')).json();
  const done = [];
  for (const e of manifest) {
    try { registerEntry(register, e, await (await fetch(baseUrl + e.file)).text()); done.push(e.name); }
    catch (err) { console.error(`importer ${e.name}:`, err); }
  }
  return done;
}
