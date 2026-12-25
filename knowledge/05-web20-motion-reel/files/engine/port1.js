// Chunk-1 portrait (9:16) helpers. Every helper returns the landscape value when W >= H, so the 16:9 output is unchanged.
export const isP = (W, H) => H > W;
// UI / board-page scale: landscape = W/1920; portrait = phone-legible (≈1.7× the native-proportional size)
export const uiK = (W, H) => (H > W ? (W / 1920) * 1.7 : W / 1920);
// platform safe zone (TikTok/Reels) in px of the actual frame
export const safe = (W, H) => ({ x0: W * 60 / 1080, x1: W * 960 / 1080, y0: H * 220 / 1920, y1: H * 1500 / 1920 });
