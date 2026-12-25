// One shot as a canvas (pixi) — captured by @gl-transitions/remotion's HTML-in-canvas when it sits inside a transition.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { AbsoluteFill, staticFile, useCurrentFrame, useDelayRender, useVideoConfig } from "remotion";
import type { Recipe } from "../types";
import { createFX } from "../fx/fx.js";
import { createGfx, W, H } from "./gfx";

type G = Awaited<ReturnType<typeof createGfx>>;
const hash = (n: number) => { n = Math.imul(n ^ 61, 0x45d9f3b); n ^= n >>> 15; return (n >>> 0) / 4294967296; };

export const Scene: React.FC<{ r: Recipe; i: number; startFrame: number }> = ({ r, i, startFrame }) => {
  const frame = useCurrentFrame(), { fps } = useVideoConfig(), { delayRender, continueRender } = useDelayRender();
  const outRef = useRef<HTMLCanvasElement>(null), gfx = useRef<G | null>(null), pix = useRef<HTMLCanvasElement | null>(null), fxr = useRef<ReturnType<typeof createFX> | null>(null);
  const [ready, setReady] = useState(false), [handle] = useState(() => delayRender("scene init"));
  const shot = r.shots[i];
  useEffect(() => {
    let dead = false; const c = document.createElement("canvas"); c.width = W; c.height = H; pix.current = c;
    createGfx(c, shot.plate ? staticFile(`plates/${shot.plate}.png`) : null, shot.plate && shot.motion.name === "parallax" ? staticFile(`depth/${shot.plate}.png`) : null).then(g => {
      if (dead) { g.destroy(); return; } gfx.current = g; setReady(true); continueRender(handle);
    });
    return () => { dead = true; gfx.current?.destroy(); gfx.current = null; };
  }, []);
  useLayoutEffect(() => {
    const g = gfx.current, out = outRef.current; if (!ready || !g || !out) return;
    const t = r.t0 + (startFrame + frame) / fps, len = shot.t1 - shot.t0, u = (t - shot.t0) / len;
    const bursts = r.bursts.filter(b => !b.fx && t >= b.t && t < b.t + b.dur).map(b => ({ b, k: (t - b.t) / b.dur }));
    const vh = r.vhs.some(v => t >= v.t0 - 0.1 && t < v.t1 + 0.2) ? 1 : 0;
    const tr = r.trans.find(x => x.rgb && t >= x.at - x.dur && t <= x.at + 0.05); const rgb = tr ? Math.sin(Math.PI * Math.min(1, (t - (tr.at - tr.dur)) / tr.dur)) : 0;
    g.draw({ u, t, seed: Math.floor(hash(startFrame + frame + i * 977) * 65535), vhs: vh, bursts, rgb, grade: r.grade, grain: r.grain, motion: shot.motion });
    const ctx = out.getContext("2d")!, pr = r.bursts.find(b => b.fx && t >= b.t && t < b.t + b.dur);
    if (pr) { fxr.current ??= createFX(W, H); ctx.drawImage(fxr.current.apply(pix.current!, pr.fx!, { amt: 0.9, dark: 1 }, t, Math.floor(t * 60)), 0, 0); }
    else ctx.drawImage(pix.current!, 0, 0);
  }, [ready, frame]);
  return <AbsoluteFill style={{ background: "#000" }}><canvas ref={outRef} width={W} height={H} style={{ width: W, height: H }} /></AbsoluteFill>;
};
