// Demo composition: recipe (JSON) -> TransitionSeries of pixi shots with gl-transitions between them, lyric layers and the audio excerpt on top.
import { glTransition } from "@gl-transitions/remotion";
import { linearTiming, TransitionSeries } from "@remotion/transitions";
import React, { useEffect, useState } from "react";
import { AbsoluteFill, Audio, CalculateMetadataFunction, continueRender, delayRender, Sequence, staticFile } from "remotion";
import { loadFonts } from "./load-fonts";
import { Scene } from "./scene/Scene";
import { TEXT } from "./text/Text";
import type { Recipe } from "./types";

export const calcMeta: CalculateMetadataFunction<Recipe> = async ({ props }) => ({ fps: props.fps, width: props.w, height: props.h, durationInFrames: Math.round((props.t1 - props.t0) * props.fps) });

export const Demo: React.FC<Recipe> = r => {
  const [h] = useState(() => delayRender("fonts")); useEffect(() => { loadFonts().then(() => continueRender(h)); }, []);
  const F = (t: number) => Math.round((t - r.t0) * r.fps), total = F(r.t1);
  const bnd = [0, ...r.trans.map(t => F(t.at)), total];
  // transition i sits between shot i and i+1 and finishes on the beat; clamp so it fits inside both shots
  const dF = r.trans.map((t, i) => t.impl === "cut" ? 0 : Math.max(0, Math.min(Math.round(t.dur * r.fps), Math.floor((bnd[i + 1] - bnd[i]) / 2), Math.floor((bnd[i + 2] - bnd[i + 1]) / 2) + 0)));
  const els: React.ReactNode[] = [];
  r.shots.forEach((s, i) => {
    const lead = i > 0 ? dF[i - 1] : 0, start = bnd[i] - lead, dur = bnd[i + 1] - bnd[i] + lead;
    els.push(<TransitionSeries.Sequence key={`s${i}`} durationInFrames={dur}><Scene r={r} i={i} startFrame={start} /></TransitionSeries.Sequence>);
    if (i < r.trans.length && dF[i] > 0) { const t = r.trans[i];
      els.push(<TransitionSeries.Transition key={`t${i}`} presentation={glTransition({ name: t.impl.replace("gl:", ""), params: t.params as never })} timing={linearTiming({ durationInFrames: dF[i] })} />); }
  });
  return <AbsoluteFill style={{ background: "#000" }}>
    <TransitionSeries>{els}</TransitionSeries>
    {r.text.map((ev, k) => { const C = TEXT[ev.kind]; return <Sequence key={k} from={F(ev.t0)} durationInFrames={Math.max(1, F(ev.t1) - F(ev.t0))}><C ev={ev} words={r.words} /></Sequence>; })}
    <Audio src={staticFile(r.audio)} />
  </AbsoluteFill>;
};
