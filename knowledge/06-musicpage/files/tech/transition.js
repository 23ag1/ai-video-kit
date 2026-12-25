// tech/transition.js — cuts between shots. `impl` 'gl:<Name>' = shader from the gl-transitions package (MIT) via @gl-transitions/remotion;
// 'cut' = hard cut on the beat. dur is seconds of overlap (transition finishes ON the beat). strong = only on strong hits; dose = max uses per clip.
import { register } from '../engine/registry.js';
const X = (name, impl, defaults, meta) => register('transition', name, null, defaults, { impl, ...meta });
X('cut', 'cut', { dur: 0 }, { tags: ['hard', 'beat'], energy: [0.3, 1] });
X('dissolveGrain', 'gl:Fade', { dur: 0.5 }, { tags: ['calm', 'dissolve'], energy: [0, 0.6] });
X('whipPan', 'gl:WhipPan', { dur: 0.2, params: { blur: 0.5 } }, { tags: ['hard', 'motion'], energy: [0.45, 1] });
X('whipTilt', 'gl:WhipTilt', { dur: 0.22, params: { blur: 0.5, chroma: 0.6 } }, { tags: ['hard', 'motion'], energy: [0.55, 1] });
X('zoomPunch', 'gl:CrossZoom', { dur: 0.22, params: { strength: 0.5 } }, { tags: ['hard', 'zoom'], energy: [0.6, 1], strong: true });
X('flash', 'gl:Overexposure', { dur: 0.16, params: { strength: 0.9 } }, { tags: ['flash', 'strong'], energy: [0.7, 1], strong: true, dose: 2 });
X('rgbSlide', 'gl:Directional', { dur: 0.2, params: { direction: [0, 1] }, rgb: true }, { tags: ['hard', 'rgb'], energy: [0.5, 1] });
X('inkWipe', 'gl:LuminanceMelt', { dur: 0.45, params: { l_threshold: 0.6 } }, { tags: ['mid', 'luma'], energy: [0.2, 0.75] });
X('glitchBlocks', 'gl:GlitchMemories', { dur: 0.22 }, { tags: ['glitch', 'strong'], energy: [0.65, 1], strong: true, dose: 3 });
X('datamosh', 'gl:StripDatamoshGlitch', { dur: 0.3 }, { tags: ['glitch', 'strong'], energy: [0.75, 1], strong: true, dose: 1 });
// match-cut by scale: the director makes shot A end and shot B start at the same scale (see shot params), the cut itself is hard
X('matchScale', 'cut', { dur: 0, match: 1.6 }, { tags: ['hard', 'match'], energy: [0.4, 1], dose: 3 });
