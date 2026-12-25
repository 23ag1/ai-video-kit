// remotion.js - for the Remotion project. Lottie: use the official component (syncs to useCurrentFrame, no custom wrapper).
//   import { Lottie } from '@remotion/lottie';  <Lottie animationData={json} />
// Passes/transitions from here are canvas functions: call inside a Remotion canvas layer / useEffect with a frame time t.
//   import { applyLut, parseCube, drawIsf, shadertoyToIsf, drawGlTransition, parseGlsl } from './index.js';
// (verified in a plain browser page via test.html, NOT yet inside a Remotion render)
export { Lottie } from '@remotion/lottie';
export { applyLut, parseCube, drawIsf, shadertoyToIsf, drawGlTransition, parseGlsl, glTransitions } from './index.js';
