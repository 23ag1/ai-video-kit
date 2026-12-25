// tech/shot.js — how a still plate moves. Implemented in remotion/src/scene/motion.ts (pure function of local time).
import { register } from '../engine/registry.js';
const S = (name, defaults, meta) => register('shot', name, null, defaults, { impl: `shot/${name}`, ...meta });
S('pushIn', { from: 1.04, to: 1.2 }, { tags: ['calm', 'slow'], energy: [0, 0.7] });
S('parallax', { amt: 90, from: 1.1, to: 1.22 }, { tags: ['calm', 'depth'], energy: [0, 0.8], needsDepth: true });
S('handheld', { amt: 14, from: 1.12 }, { tags: ['hard', 'camcorder'], energy: [0.35, 1] });
S('speedRamp', { from: 1.05, to: 1.5 }, { tags: ['hard', 'ramp'], energy: [0.5, 1] });
