// tech/pass.js — image treatments. Implemented in remotion/src/scene/fx.ts on pixi-filters (MIT) + pixi built-ins; print looks use fx/fx.js unchanged.
import { register } from '../engine/registry.js';
const P = (name, defaults, meta) => register('pass', name, null, defaults, { impl: `pass/${name}`, ...meta });
P('grade', { contrast: 1.08, bright: 1.45, sat: 0.8, bloom: 0.35 }, { tags: ['global'], energy: [0, 1] });       // crushed blacks + halation (AdvancedBloom)
P('grain', { noise: 0.28, scratch: 0.1 }, { tags: ['global'], energy: [0, 1] });                                // OldFilmFilter + NoiseFilter
P('vhs', { lines: 4, split: 5, noise: 0.35 }, { tags: ['camcorder', 'hard'], energy: [0.6, 1] });              // CRTFilter + RGBSplit
P('glitchBurst', { slices: 12, offset: 60 }, { tags: ['glitch', 'strong'], energy: [0.7, 1], strong: true });   // GlitchFilter on a strong hit
P('rgbBurst', { px: 22 }, { tags: ['rgb', 'strong'], energy: [0.6, 1], strong: true });                         // RGBSplitFilter pulse
P('zoomBlurBurst', { strength: 0.18 }, { tags: ['zoom', 'strong'], energy: [0.6, 1], strong: true });          // ZoomBlurFilter pulse
P('xerox', { amt: 1 }, { tags: ['print', 'strong'], energy: [0.6, 1], strong: true, fx: 'xerox' });             // fx/fx.js print looks, 0.2 s on one hit
P('riso', { amt: 1 }, { tags: ['print', 'strong'], energy: [0.6, 1], strong: true, fx: 'riso' });
P('engrave', { amt: 1 }, { tags: ['print', 'calm'], energy: [0, 0.6], fx: 'engrave' });
