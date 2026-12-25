"""Раскладка кадров по времени.

Длительность кадра из манифеста — это минимум. Если синтезированная реплика
не влезает, кадр растягивается под неё: голос никогда не режется.
Итоговая длительность всегда кратна кадру, иначе видео и звук расходятся.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .manifest import Episode, Shot
from .shell import probe_duration


@dataclass(frozen=True)
class Slot:
    shot: Shot
    frames: int
    fps: int
    start: float
    vo: Path | None
    vo_dur: float
    lead: float
    stretched: bool

    @property
    def dur(self) -> float:
        return self.frames / self.fps


def build(ep: Episode, voices: dict[int, Path]) -> tuple[Slot, ...]:
    fps = ep.fps
    tts = ep.cfg["tts"]
    lead, tail = float(tts["lead"]), float(tts["tail"])

    slots: list[Slot] = []
    cursor = 0.0
    for shot in ep.shots:
        vo = voices.get(shot.n)
        vo_dur = probe_duration(vo) if vo else 0.0
        needed = lead + vo_dur + tail if vo else 0.0
        target = max(shot.dur, needed)
        frames = max(1, round(target * fps))
        slots.append(Slot(
            shot=shot,
            frames=frames,
            fps=fps,
            start=cursor,
            vo=vo,
            vo_dur=vo_dur,
            lead=lead,
            stretched=needed > shot.dur + 1e-6,
        ))
        cursor += frames / fps
    return tuple(slots)


def total(slots: tuple[Slot, ...]) -> float:
    return sum(s.dur for s in slots)


def report_lines(slots: tuple[Slot, ...]) -> list[str]:
    lines = []
    for slot in slots:
        mark = " ← растянут под реплику" if slot.stretched else ""
        lines.append(
            f"  [{slot.shot.n:2d}] {slot.shot.type:<5} "
            f"{slot.shot.dur:5.2f} → {slot.dur:5.2f} c"
            f"  (голос {slot.vo_dur:4.2f} c){mark}"
        )
    return lines
