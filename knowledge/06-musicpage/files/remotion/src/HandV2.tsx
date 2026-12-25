// HandV2: hand-authored restrained edit. One font, one colour, hard cuts, graded night footage, quiet line system + two punch words.
import React, { useEffect, useMemo, useState } from "react";
import { AbsoluteFill, Audio, OffthreadVideo, continueRender, delayRender, interpolate, staticFile, useCurrentFrame } from "remotion";
import words from "./hand_v2_words.json";

const FPS = 60, T0 = 13.93, W = 1080, H = 1920;
const FONT = "SofiaXC", INK = "#ECE7DC";
const f = (t: number) => Math.round((t - T0) * FPS);

type Wd = { w: string; t0: number; t1: number };
const WD = words as Wd[];
// phrases = word index ranges [from, to]
const PHRASES: [number, number][] = [[0, 4], [5, 6], [7, 8], [9, 10], [11, 14], [15, 17], [18, 20], [21, 25]];
const PUNCH = [{ i: 8, text: "КАДР" }, { i: 17, text: "НЕТ" }];
const FIRST_TEXT_DELAY = 0.28; // "убил" waits for the dissolve to clear the old line
const SHOTS: [number, string, number][] = [[16.22, "2846", 1], [18.1, "34562", 1], [19.1, "40640", 1], [20.42, "4332", 1], [22.45, "42039", 1], [24.17, "4331", 1], [26.04, "42041", 1]];
const END = 27.8;

const useFont = () => {
  const [h] = useState(() => delayRender("font"));
  useEffect(() => {
    const ff = new FontFace(FONT, `url('${staticFile("SofiaSansXC.ttf")}')`, { weight: "200 1000" });
    ff.load().then(() => { document.fonts.add(ff); continueRender(h); }).catch(() => continueRender(h));
  }, [h]);
};

const measure = (text: string) => {
  const c = document.createElement("canvas").getContext("2d")!;
  c.font = `900 400px ${FONT}`;
  const m = c.measureText(text);
  return { l: m.actualBoundingBoxLeft, r: m.actualBoundingBoxRight, a: m.actualBoundingBoxAscent, d: m.actualBoundingBoxDescent };
};

const hash = (n: number) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };

const Line: React.FC<{ range: [number, number]; frame: number; hideIdx: number[]; fade?: number }> = ({ range, frame, hideIdx, fade = 1 }) => (
  <div style={{ position: "absolute", left: 130, right: 130, top: 0, bottom: 0, display: "flex", alignItems: "center", justifyContent: "center", opacity: fade }}>
    <div style={{ fontFamily: FONT, fontWeight: 850, fontSize: 88, lineHeight: 1, color: INK, textAlign: "center", textShadow: "0 2px 16px rgba(0,0,0,0.55)", letterSpacing: 1 }}>
      {WD.slice(range[0], range[1] + 1).map((w, k) => {
        const idx = range[0] + k;
        const ts = idx === 5 ? w.t0 + FIRST_TEXT_DELAY : w.t0;
        const o = hideIdx.indexOf(idx) >= 0 ? 0 : interpolate(frame, [f(ts), f(ts) + 4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
        return <span key={idx} style={{ opacity: o, display: "inline-block", whiteSpace: "nowrap", marginRight: k < range[1] - range[0] ? "0.26em" : 0 }}>{w.w.toLowerCase()}</span>;
      })}
    </div>
  </div>
);

const Shot: React.FC<{ id: string; len: number; from: number }> = ({ id, len, from }) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, Math.max(0, (frame - from) / len));
  const s = 1 + 0.06 * p;
  const vid = { height: H, width: (H * 16) / 9, position: "absolute" as const, left: (W - (H * 16) / 9) / 2, top: 0 };
  const src = staticFile(`footage/${id}.mp4`);
  return (
    <AbsoluteFill style={{ transform: `scale(${s})`, overflow: "hidden" }}>
      <OffthreadVideo src={src} startFrom={60} muted style={{ ...vid, filter: "brightness(0.62) contrast(1.22) saturate(0.85)" }} />
      <OffthreadVideo src={src} startFrom={60} muted style={{ ...vid, filter: "brightness(0.5) contrast(3) blur(26px) saturate(1.2)", mixBlendMode: "screen", opacity: 0.32 }} />
    </AbsoluteFill>
  );
};

export const HandV2: React.FC = () => {
  useFont();
  const frame = useCurrentFrame();
  const t = T0 + frame / FPS;
  const dissolve = interpolate(t, [16.22, 16.62], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const shotIdx = SHOTS.reduce((a, s, i) => (t >= s[0] ? i : a), -1);
  const punchNow = PUNCH.find(p => t >= WD[p.i].t0 && t < WD[p.i].t1);
  const phraseIdx = PHRASES.reduce((a, r, i) => (t >= (i === 1 ? WD[r[0]].t0 : WD[r[0]].t0) ? i : a), -1);
  const grainShift = { x: Math.floor(hash(frame) * 512), y: Math.floor(hash(frame + 99) * 512) };
  const grainOp = 0.2 + 0.35 * (1 - Math.abs(dissolve * 2 - 1));
  const m = useMemo(() => (punchNow ? measure(punchNow.text) : null), [punchNow?.text]);
  const fadeOut = interpolate(t, [27.5, END], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const pk = punchNow ? interpolate(frame, [f(WD[punchNow.i].t0), f(WD[punchNow.i].t0) + 3], [1.08, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) : 1;

  let punch: React.ReactNode = null;
  if (punchNow && m) {
    const inkW = m.l + m.r, inkH = m.a + m.d;
    const sx = (W * 0.91) / inkW, sy = (H * 0.6) / inkH;
    const cx = (m.r - m.l) / 2, cy = (-m.a + m.d) / 2;
    punch = (
      <svg width={W} height={H} style={{ position: "absolute", left: 0, top: 0 }}>
        <g transform={`translate(${W / 2} ${H / 2}) scale(${pk}) scale(${sx} ${sy}) translate(${-cx} ${-cy})`}>
          <text x={0} y={0} textAnchor="start" fontFamily={FONT} fontWeight={900} fontSize={400} fill={INK} style={{ filter: "drop-shadow(0 4px 20px rgba(0,0,0,0.5))" }}>{punchNow.text}</text>
        </g>
      </svg>
    );
  }

  // text system: first phrase fades with the dissolve; later phrases: current phrase only, hidden under punch
  const curLine = phraseIdx > 0 && !punchNow ? <Line key={phraseIdx} range={PHRASES[phraseIdx]} frame={frame} hideIdx={[]} /> : null;
  const firstLine = phraseIdx === 0 || (phraseIdx === 1 && dissolve < 1) ? <Line range={PHRASES[0]} frame={frame} hideIdx={[]} fade={t < 16.22 ? 1 : 1 - dissolve} /> : null;
  const curDelayed = phraseIdx === 1 && t < 16.22 + FIRST_TEXT_DELAY ? null : curLine;

  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <Audio src={staticFile("excerpt.wav")} />
      {shotIdx >= 0 && (
        <AbsoluteFill style={{ opacity: shotIdx === 0 ? dissolve : 1 }}>
          <Shot key={SHOTS[shotIdx][1]} id={SHOTS[shotIdx][1]} len={Math.round((((SHOTS[shotIdx + 1]?.[0] ?? 27.8) - SHOTS[shotIdx][0])) * FPS)} from={f(SHOTS[shotIdx][0])} />
          <AbsoluteFill style={{ background: "rgb(190,40,25)", mixBlendMode: "soft-light", opacity: 0.28 }} />
          <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 45%, rgba(0,0,0,0.6) 100%)" }} />
          {punchNow && <AbsoluteFill style={{ background: "#000", opacity: 0.65 }} />}
        </AbsoluteFill>
      )}
      <AbsoluteFill style={{ backgroundImage: `url(${staticFile("noise512.png")})`, backgroundPosition: `${grainShift.x}px ${grainShift.y}px`, mixBlendMode: "overlay", opacity: grainOp }} />
      {firstLine}
      {curDelayed}
      {punch}
      <AbsoluteFill style={{ background: "#000", opacity: fadeOut }} />
    </AbsoluteFill>
  );
};
