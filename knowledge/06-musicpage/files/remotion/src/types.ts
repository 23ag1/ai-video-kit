// Recipe = the director's JSON (recipes/demo.json). Everything the video needs; hand-editable.
export type Word = { w: string; t0: number; t1: number; hit?: boolean; est?: boolean };
export type Motion = { name: 'pushIn' | 'parallax' | 'handheld' | 'speedRamp'; from?: number; to?: number; amt?: number; seedOff?: number };
export type Shot = { t0: number; t1: number; black?: boolean; plate?: string; motion: Motion };
export type Trans = { at: number; name: string; impl: string; dur: number; params?: Record<string, unknown>; rgb?: boolean; match?: number };
export type TextEv = { kind: string; t0: number; t1: number; w: number[]; [k: string]: unknown };
export type Burst = { t: number; name: string; dur: number; fx?: string; [k: string]: unknown };
export type Recipe = {
  fps: number; w: number; h: number; t0: number; t1: number; audio: string; seed: number; words: Word[]; shots: Shot[]; trans: Trans[];
  text: TextEv[]; vhs: { t0: number; t1: number }[]; bursts: Burst[]; grade: Record<string, number>; grain: Record<string, number>;
};
