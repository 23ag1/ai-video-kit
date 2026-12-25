// Lyric typography as DOM above the picture (so it is never wiped by a transition). Karaoke reuses the template-tiktok caption pipeline.
import { Caption, createTikTokStyleCaptions } from "@remotion/captions";
import { fitText } from "@remotion/layout-utils";
import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import type { TextEv, Word } from "../types";

type P = { ev: TextEv; words: Word[] };
const NB = "NarrowBold", FB = "FiraBlack";
const col = (ev: TextEv, k: string, d: string) => (ev[k] as string) ?? d;
const useT = (ev: TextEv) => { const f = useCurrentFrame(), { fps } = useVideoConfig(); return ev.t0 + f / fps; };   // absolute-ish clock: event start + local time
const ws = (p: P) => p.ev.w.map(i => p.words[i]);

// viksum: the line builds word by word on black, then dissolves (opacity + blur) with the shot
export const Build: React.FC<P> = p => {
  const t = useT(p.ev), f = useCurrentFrame(), { fps } = useVideoConfig(), w = ws(p), end = (p.ev.t1 - p.ev.t0) * fps;
  const out = interpolate(f, [end - 0.35 * fps, end], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: "0 90px", opacity: out, filter: `blur(${(1 - out) * 14}px)` }}>
    <div style={{ fontFamily: NB, fontSize: p.ev.size as number, lineHeight: 1.02, color: col(p.ev, "color", "#ff6a1f"), textAlign: "center", textTransform: "lowercase" }}>
      {w.map((x, i) => { const a = interpolate(t, [x.t0, x.t0 + 0.12], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return a > 0 ? <span key={i} style={{ display: "inline-block", opacity: a, transform: `translateY(${(1 - a) * 18}px)`, marginRight: 22 }}>{x.w}</span> : null; })}
    </div></AbsoluteFill>;
};

// gashishaq: small caption low in the frame, sung word highlighted (template Page logic: tokens + active word by time)
export const Karaoke: React.FC<P> = p => {
  const f = useCurrentFrame(), { fps } = useVideoConfig(), ms = (f / fps) * 1000, w = ws(p);
  const caps: Caption[] = w.map((x, i) => ({ text: (i ? " " : "") + x.w, startMs: (x.t0 - p.ev.t0) * 1000, endMs: (x.t1 - p.ev.t0) * 1000, timestampMs: (x.t0 - p.ev.t0) * 1000, confidence: 1 }));
  const page = createTikTokStyleCaptions({ captions: caps, combineTokensWithinMilliseconds: 99999 }).pages[0];
  const enter = spring({ frame: f, fps, config: { damping: 200 }, durationInFrames: 6 });
  const size = Math.min(p.ev.size as number, fitText({ fontFamily: NB, text: page.text, withinWidth: 940 }).fontSize);
  return <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 330 }}>
    <div style={{ fontFamily: NB, fontSize: size, color: col(p.ev, "color", "#f2efe9"), textShadow: "0 2px 14px rgba(0,0,0,.85)", textTransform: "lowercase", opacity: enter, transform: `translateY(${(1 - enter) * 30}px)`, whiteSpace: "pre" }}>
      {page.tokens.map((tk, i) => <span key={i} style={{ color: tk.fromMs - page.startMs <= ms && tk.toMs - page.startMs > ms ? col(p.ev, "hi", "#ff6a1f") : undefined }}>{tk.text}</span>)}
    </div></AbsoluteFill>;
};

// brat: ONE word slammed over the whole frame, stretched vertically to fill it, with a short shake and RGB fringe
export const Punch: React.FC<P> = p => {
  const f = useCurrentFrame(), { fps } = useVideoConfig(), x = ws(p)[0], txt = x.w.replace(/[,.?!]/g, "").toUpperCase();
  const fit = fitText({ fontFamily: FB, text: txt, withinWidth: 1020 }), size = Math.min(fit.fontSize, 420);
  const s = spring({ frame: f, fps, config: { damping: 9, stiffness: 260 }, durationInFrames: 12 }), shake = f < 8 ? Math.sin(f * 4.1) * (8 - f) * 2.2 : 0;
  const dur = (p.ev.t1 - p.ev.t0) * fps, out = interpolate(f, [dur - 4, dur], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const sy = 1920 * 0.62 / (size * 0.78);                                                   // stretch so the cap height covers ~62% of the frame
  return <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", background: `rgba(0,0,0,${0.35 * out})`, opacity: out }}>
    <div style={{ fontFamily: FB, fontSize: size, lineHeight: 1, color: col(p.ev, "color", "#f2efe9"), transform: `translateX(${shake}px) scale(${interpolate(s, [0, 1], [1.5, 1])}, ${sy * interpolate(s, [0, 1], [1.25, 1])})`, textShadow: f < 10 ? "-7px 0 #ff2a3a, 7px 0 #00e5ff" : "0 0 24px rgba(0,0,0,.6)", whiteSpace: "nowrap" }}>{txt}</div>
  </AbsoluteFill>;
};

// every word on its own row, rows fill the frame, the sung word in the accent colour
export const Stack: React.FC<P> = p => {
  const t = useT(p.ev), w = ws(p), size = 250;
  return <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
    <div style={{ fontFamily: NB, fontSize: size, lineHeight: 0.86, textAlign: "center", textTransform: "uppercase", textShadow: "0 3px 20px rgba(0,0,0,.7)" }}>
      {w.map((x, i) => t < x.t0 - 0.02 ? null : <div key={i} style={{ color: t >= x.t0 && t < x.t1 ? col(p.ev, "hi", "#ff6a1f") : col(p.ev, "color", "#f2efe9"), fontSize: Math.min(size, fitText({ fontFamily: NB, text: x.w.toUpperCase(), withinWidth: 980 }).fontSize) }}>{x.w.replace(/,/g, "")}</div>)}
    </div></AbsoluteFill>;
};

// letters appear one by one across each word's duration, block cursor blinks
export const Typewriter: React.FC<P> = p => {
  const t = useT(p.ev), f = useCurrentFrame(), w = ws(p);
  const shown = w.map(x => x.w.slice(0, Math.max(0, Math.ceil(x.w.length * Math.min(1, (t - x.t0) / Math.max(0.12, (x.t1 - x.t0) * 0.7)))))).filter((s, i) => t >= w[i].t0).join(" ");
  return <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 330 }}>
    <div style={{ fontFamily: NB, fontSize: p.ev.size as number, color: col(p.ev, "color", "#f2efe9"), textShadow: "0 2px 14px rgba(0,0,0,.85)", textTransform: "lowercase", whiteSpace: "pre" }}>
      {shown}<span style={{ opacity: Math.floor(f / 18) % 2 ? 0.1 : 1 }}>▌</span></div></AbsoluteFill>;
};
export const TEXT: Record<string, React.FC<P>> = { build: Build, karaoke: Karaoke, punch: Punch, stack: Stack, typewriter: Typewriter };
