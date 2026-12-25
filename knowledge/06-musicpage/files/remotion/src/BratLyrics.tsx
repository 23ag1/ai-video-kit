// BratLyrics: bratify-style lyric video. Words (Whisper timings) → phrases → one brat card per word:
// flat colour, Arial Narrow, lowercase, lines justified edge to edge, slight blur. mode "build" grows the phrase word by word,
// "word" shows only the sung word. Presets = bratify's background/text pairs; invertOnHit flips the card on word.hit.
import React, { useMemo } from "react";
import { AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import words from "./brat_words.json"; // tools/align.py output: lyrics lines force-aligned to the vocal stem

export type BratWord = { w: string; t0: number; t1: number; line?: number; hit?: boolean };
export type BratProps = {
  words: BratWord[]; t0: number; audio: string; preset: keyof typeof PRESETS;
  mode: "build" | "word"; maxWords: number; blur: number; lower: boolean; invertOnHit: boolean;
};

export const PRESETS = {
  green: { bg: "#8ACE00", fg: "#000000" },
  black: { bg: "#000000", fg: "#FFFFFF" },
  white: { bg: "#FFFFFF", fg: "#000000" },
  pink: { bg: "#F7A8C8", fg: "#000000" },
  pumpkin: { bg: "#FF7518", fg: "#000000" },
};

const FONT = "'Arial Narrow', Arial, sans-serif", PAD = 60, LINE = 0.95;
const GAP = 0.7, DOT_STEP = 0.45; // silence longer than GAP shows "." ".." "..." cycling every DOT_STEP s

// phrase breaks: after punctuation, every maxWords words, before a pause longer than GAP or a capitalised word (new lyric line)
// with aligned lyrics (word.line) a phrase is exactly one line of the lyrics file
const toPhrases = (ws: BratWord[], maxWords: number) => {
  if (ws.every((w) => w.line !== undefined)) {
    const byLine: number[][] = [];
    ws.forEach((w, i) => { if (!byLine.length || ws[i - 1].line !== w.line) byLine.push([]); byLine[byLine.length - 1].push(i); });
    return byLine;
  }
  const out: number[][] = [[]];
  ws.forEach((w, i) => {
    const cur = out[out.length - 1];
    cur.push(i);
    const pause = i < ws.length - 1 && (ws[i + 1].t0 - w.t1 > GAP || (cur.length > 1 && /^\p{Lu}/u.test(ws[i + 1].w)));
    if ((/[,.!?…:;]$/.test(w.w) || cur.length >= maxWords || pause) && i < ws.length - 1) out.push([]);
  });
  return out;
};

const ctx2d = () => document.createElement("canvas").getContext("2d")!;

// largest font size whose greedy wrap fits the box
const fit = (tokens: string[], bw: number, bh: number, max: number) => {
  const g = ctx2d();
  for (let s = max; s > 40; s -= 4) {
    g.font = `${s}px ${FONT}`;
    const space = g.measureText(" ").width, lines: string[][] = [[]];
    let x = 0, ok = true;
    for (const t of tokens) {
      const w = g.measureText(t).width;
      if (w > bw) { ok = false; break; }
      if (x > 0 && x + space + w > bw) { lines.push([]); x = 0; }
      lines[lines.length - 1].push(t); x += (x > 0 ? space : 0) + w;
    }
    if (ok && lines.length * s * LINE <= bh) return { size: s, lines };
  }
  return { size: 40, lines: [tokens] };
};

const Dots: React.FC<{ n: number; fg: string; blur: number; W: number }> = ({ n, fg, blur, W }) => (
  <div style={{ display: "flex", gap: W * 0.12, filter: `blur(${blur}px)` }}>
    {Array.from({ length: n }, (_, i) => <div key={i} style={{ width: W * 0.085, height: W * 0.085, backgroundColor: fg }} />)}
  </div>
);

const Card: React.FC<{ tokens: string[]; bg: string; fg: string; blur: number; W: number; H: number }> = ({ tokens, bg, fg, blur, W, H }) => {
  const { size, lines } = useMemo(() => fit(tokens, W - PAD * 2, H * 0.45, W * 0.24), [tokens, W, H]);
  return (
    <AbsoluteFill style={{ backgroundColor: bg, justifyContent: "center", padding: `0 ${PAD}px` }}>
      <div style={{ fontFamily: FONT, fontSize: size, lineHeight: LINE, color: fg, filter: `blur(${blur}px)` }}>
        {lines.map((l, i) => (
          <div key={i} style={{ display: "flex", justifyContent: l.length > 1 ? "space-between" : "flex-start" }}>
            {l.map((t, k) => <span key={k}>{t}</span>)}
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

export const BratLyrics: React.FC<BratProps> = (p) => {
  const frame = useCurrentFrame(), { fps, width: W, height: H } = useVideoConfig();
  const t = p.t0 + frame / fps;
  const phrases = useMemo(() => toPhrases(p.words, p.maxWords), [p.words, p.maxWords]);
  // current word = last one already started; before the first word the card stays empty
  let cur = -1;
  p.words.forEach((w, i) => { if (w.t0 <= t) cur = i; });
  const ph = phrases.find((x) => x.indexOf(cur) >= 0) ?? [];
  const shown = p.mode === "word" ? [cur] : ph.filter((i) => i <= cur);
  // in silence (before the first word, or a phrase ended and the next word is far) show growing dots instead
  const last = ph.length ? p.words[ph[ph.length - 1]] : undefined, next = p.words[cur + 1];
  const gapFrom = cur < 0 ? p.t0 : last && t > last.t1 + GAP && (!next || next.t0 - t > 0.2) ? last.t1 : -1;
  const dots = gapFrom >= 0 ? [".".repeat(1 + (Math.floor((t - gapFrom) / DOT_STEP) % 3))] : null;
  const tokens = dots ?? shown.map((i) => (p.lower ? p.words[i].w.toLowerCase() : p.words[i].w));
  const c = PRESETS[p.preset], hit = p.invertOnHit && cur >= 0 && !!p.words[cur].hit;
  return (
    <AbsoluteFill>
      {dots ? <AbsoluteFill style={{ backgroundColor: hit ? c.fg : c.bg, justifyContent: "center", padding: `0 ${PAD}px` }}><Dots n={dots[0].length} fg={c.fg} blur={p.blur} W={W} /></AbsoluteFill> : null}
      {dots ? null : <Card tokens={tokens} bg={hit ? c.fg : c.bg} fg={hit ? c.bg : c.fg} blur={p.blur} W={W} H={H} />}
      <Audio src={staticFile(p.audio)} />
    </AbsoluteFill>
  );
};

export const bratDefaults: BratProps = {
  words: words as BratWord[], t0: 13.93, audio: "excerpt.wav", preset: "white",
  mode: "build", maxWords: 6, blur: 4, lower: false, invertOnHit: false,
};
