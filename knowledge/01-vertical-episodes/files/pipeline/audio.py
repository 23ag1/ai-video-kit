"""Звуковая дорожка: голос по таймингам + атмосфера под ним + мультиплекс."""

from __future__ import annotations

from pathlib import Path

from . import ambience
from .manifest import Episode
from .shell import Timings, ffmpeg
from .timeline import Slot, total as timeline_total


def render_voice(ep: Episode, slots: tuple[Slot, ...], work: Path, out: Path) -> Path | None:
    """Раскладывает реплики по абсолютным позициям на дорожке длиной во весь ролик."""
    rate = int(ep.cfg["tts"]["sample_rate"])
    voiced = [s for s in slots if s.vo]
    if not voiced:
        return None

    length = timeline_total(slots)
    inputs: list[str] = []
    chains: list[str] = []
    labels: list[str] = []

    for i, slot in enumerate(voiced):
        delay_ms = int(round((slot.start + slot.lead) * 1000))
        # vo_gain у кадра — ручная динамика: доверительнее тише, поворот громче.
        # Ровная громкость на всю дорожку и звучит как диктор новостей.
        shot_gain = float(slot.shot.raw.get("vo_gain", 1.0))
        inputs += ["-i", str(slot.vo)]
        chains.append(
            f"[{i}:a]aresample={rate},aformat=channel_layouts=mono,"
            f"volume={shot_gain},adelay={delay_ms}:all=1[v{i}]"
        )
        labels.append(f"[v{i}]")

    cfg = ep.cfg["audio"]
    gain = float(cfg["voice_gain"])
    chain = ",".join(str(step) for step in (cfg.get("voice_chain") or []) if str(step).strip())
    mix = (
        f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=longest[m];"
        f"[m]{chain + ',' if chain else ''}volume={gain},"
        f"apad,atrim=0:{length:.3f},asetpts=N/SR/TB[out]"
    )
    ffmpeg([
        *inputs,
        "-filter_complex", ";".join(chains) + ";" + mix,
        "-map", "[out]",
        "-ac", "1", "-ar", str(rate), "-c:a", "pcm_s16le",
        str(out),
    ], label="голос")
    return out


def render_ambience(ep: Episode, slots: tuple[Slot, ...], base: Path, out: Path) -> Path | None:
    rate = int(ep.cfg["tts"]["sample_rate"])
    return ambience.render(
        ep.cfg["audio"].get("layers", []),
        timeline_total(slots),
        rate,
        base,
        out,
        chain=ep.cfg["audio"].get("ambience_chain", ()),
    )


def _mix_filter(ep: Episode, voice: Path | None, amb: Path | None) -> tuple[list[str], str]:
    """Возвращает (доп. входы, filter_complex). Индексация: 0 — видео."""
    cfg = ep.cfg["audio"]
    inputs: list[str] = []
    idx: dict[str, int] = {}
    for name, path in (("voice", voice), ("amb", amb)):
        if path:
            idx[name] = len(idx) + 1  # 0-й вход занят видео
            inputs += ["-i", str(path)]

    if voice and amb:
        amb_chain = f"[{idx['amb']}:a]volume={cfg['ambience_gain']}[ambv]"
        if cfg.get("duck", True):
            # атмосфера приседает, когда говорит диктор
            chain = (
                f"[{idx['voice']}:a]asplit=2[vmain][vkey];"
                f"{amb_chain};"
                f"[ambv][vkey]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[ambd];"
                f"[vmain][ambd]amix=inputs=2:normalize=0:duration=first[mixed];"
            )
        else:
            chain = (
                f"{amb_chain};"
                f"[{idx['voice']}:a][ambv]amix=inputs=2:normalize=0:duration=first[mixed];"
            )
        chain += f"[mixed]{_master(cfg)}[aout]"
    elif voice:
        chain = f"[{idx['voice']}:a]{_master(cfg)}[aout]"
    elif amb:
        chain = f"[{idx['amb']}:a]volume={cfg['ambience_gain']},{_master(cfg)}[aout]"
    else:
        chain = ""
    return inputs, chain


def _master(cfg: dict) -> str:
    """Финальная цепочка мастера: ограничитель и приведение громкости.

    Без loudnorm мастер уезжает тихим, и соцсети задирают его вместе с шумом.
    """
    steps = ["alimiter=limit=0.95"]
    loudness = cfg.get("loudness")
    if loudness:
        steps.append(
            f"loudnorm=I={loudness['i']}:TP={loudness['tp']}:LRA={loudness['lra']}"
        )
    steps.append("aresample=48000")
    return ",".join(steps)


def mux(ep: Episode, silent: Path, voice: Path | None, amb: Path | None,
        final: Path, timings: Timings) -> Path:
    inputs, chain = _mix_filter(ep, voice, amb)
    args = ["-i", str(silent), *inputs]
    with timings.stage("сведение"):
        if chain:
            args += [
                "-filter_complex", chain,
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ac", "2",
                "-shortest",
            ]
        else:
            args += ["-c", "copy"]
        args += ["-movflags", "+faststart", str(final)]
        ffmpeg(args, label="сведение")
    return final
