"""Сборка немого видеоряда: клип на кадр + склейка.

Все клипы кодируются одним и тем же профилем, поэтому concat идёт без
перекодирования. Любое расхождение параметров здесь ломает склейку, так что
профиль задан один раз в _encode().
"""

from __future__ import annotations

from pathlib import Path

from . import textcard
from .images import image_path
from .manifest import Episode, Shot
from .shell import StepFailed, Timings, ffmpeg
from .timeline import Slot


def _encode(ep: Episode) -> list[str]:
    """Профиль кодирования. Один на все клипы — иначе concat не склеит копией."""
    look = ep.cfg["look"]
    return [
        "-c:v", "libx264",
        "-preset", str(look["preset"]),
        "-crf", str(look["crf"]),
        "-pix_fmt", "yuv420p",
        "-profile:v", "high",
        "-level", "4.2",
        "-an",
    ]


def _move_expr(move: str, frames: int, look: dict) -> tuple[str, str, str]:
    """z/x/y для zoompan. Прогресс считаем от номера выходного кадра `on`,
    а не накоплением zoom — так движение линейное и без дрейфа."""
    last = max(1, frames - 1)
    p = f"(on/{last})"
    zmax = float(look["zoom_max"])
    zpan = float(look["pan_zoom"])
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"

    if move == "in":
        return f"1+{zmax - 1:.4f}*{p}", cx, cy
    if move == "out":
        return f"{zmax:.4f}-{zmax - 1:.4f}*{p}", cx, cy
    if move == "left":
        return f"{zpan:.4f}", f"(iw-iw/zoom)*(1-{p})", cy
    if move == "right":
        return f"{zpan:.4f}", f"(iw-iw/zoom)*{p}", cy
    if move == "up":
        return f"{zpan:.4f}", cx, f"(ih-ih/zoom)*(1-{p})"
    if move == "down":
        return f"{zpan:.4f}", cx, f"(ih-ih/zoom)*{p}"
    if move in ("none", "still"):
        return "1", cx, cy
    raise StepFailed(f"неизвестный move={move!r}; есть in, out, left, right, up, down, none")


def _grain(look: dict) -> list[str]:
    parts = []
    if float(look["grain"]) > 0:
        parts.append(f"noise=alls={int(look['grain'])}:allf=t+u")
    parts.append(f"eq=saturation={look['saturation']}:contrast={look['contrast']}")
    return parts


def _analog(ep: Episode) -> list[str]:
    """Аналоговый грейд. Порядок важен: сначала оптика, потом временны́е
    артефакты, потом геометрия, вигнетка последней."""
    cfg = ep.cfg["look"]["analog"]
    if not cfg.get("enabled"):
        return []

    chain: list[str] = []

    softness = float(cfg["softness"])
    if softness > 0:
        chain.append(f"gblur=sigma={softness}")

    shift = int(cfg["chroma_shift"])
    if shift:
        # красный и синий разъезжаются — цветная кайма по контрастным краям
        chain.append(f"rgbashift=rh={shift}:bh={-shift}:rv={shift // 2}")

    smear = int(cfg["smear"])
    if smear > 1:
        chain.append(f"tmix=frames={smear}:weights='{' '.join(['1'] * smear)}'")

    flicker = float(cfg["flicker"])
    black = float(cfg["black_level"])
    if flicker > 0 or black > 0:
        # мерцание — сумма двух несинхронных синусов, иначе читается как ровная пульсация
        hz = float(cfg["flicker_hz"])
        expr = f"{black}"
        if flicker > 0:
            expr += (
                f"+{flicker:.4f}*sin(2*PI*t*{hz})"
                f"+{flicker * 0.6:.4f}*sin(2*PI*t*{hz * 0.37:.3f})"
            )
        chain.append(f"eq=brightness='{expr}'")

    jitter = int(cfg["jitter"])
    if jitter:
        # кадр не стоит на месте: подрезаем с запасом и гуляем по вертикали
        pad = jitter * 2
        chain.append(f"scale={ep.width}:{ep.height + pad}")
        wobble = (
            f"2*floor({jitter}+{jitter * 0.5:.2f}*sin(2*PI*t*13.1)"
            f"+{jitter * 0.4:.2f}*sin(2*PI*t*3.7))"
        )
        chain.append(f"crop={ep.width}:{ep.height}:0:'{wobble}'")

    vignette = float(cfg["vignette"])
    if vignette > 0:
        chain.append(f"vignette=angle=PI/{max(1.5, 6 - 4 * vignette):.2f}")

    return chain


def _default_move(shot: Shot) -> str:
    """У картинок движение по умолчанию есть, у текстовых карточек — нет."""
    return str(shot.raw.get("move") or ("in" if shot.type == "image" else "none"))


def _still_clip(ep: Episode, slot: Slot, source: Path, out: Path, *, grain: bool) -> None:
    look = ep.cfg["look"]
    move = _default_move(slot.shot)
    chain: list[str] = []
    head: list[str] = []

    if move in ("none", "still"):
        # без движения апскейл только мылит картинку, просто держим кадр
        head = ["-loop", "1"]
        chain.append(f"scale={ep.width}:{ep.height}:flags=lanczos")
    else:
        ss = int(look["supersample"])
        z, x, y = _move_expr(move, slot.frames, look)
        chain += [
            f"scale={ep.width * ss}:{ep.height * ss}:flags=lanczos",
            f"zoompan=z='{z}':x='{x}':y='{y}':d={slot.frames}"
            f":s={ep.width}x{ep.height}:fps={ep.fps}",
        ]
    if grain:
        chain += _grain(look)
    chain += _analog(ep)
    chain.append("format=yuv420p")

    ffmpeg([
        *head,
        "-i", str(source),
        "-frames:v", str(slot.frames),
        "-vf", ",".join(chain),
        "-r", str(ep.fps),
        *_encode(ep),
        str(out),
    ], label=f"клип {slot.shot.n} ({slot.shot.type})")


def _image_clip(ep: Episode, slot: Slot, work: Path, out: Path) -> None:
    _still_clip(ep, slot, image_path(work, slot.shot), out, grain=True)


def _text_clip(ep: Episode, slot: Slot, work: Path, out: Path) -> None:
    card = textcard.render(ep, slot.shot, work / "text" / f"card_{slot.shot.n:02d}.png")
    _still_clip(ep, slot, card, out, grain=bool(ep.cfg["text_style"].get("grain")))


def _black_clip(ep: Episode, slot: Slot, out: Path) -> None:
    # чёрный кадр тоже проходит грейд: ровная заливка посреди зернистого
    # материала читается как обрыв файла, а не как пауза
    chain = _grain(ep.cfg["look"]) + _analog(ep) + ["format=yuv420p"]
    ffmpeg([
        "-f", "lavfi",
        "-i", f"color=c=black:s={ep.width}x{ep.height}:r={ep.fps}",
        "-frames:v", str(slot.frames),
        "-vf", ",".join(chain),
        "-r", str(ep.fps),
        *_encode(ep),
        str(out),
    ], label=f"клип {slot.shot.n} (black)")


def build_clips(ep: Episode, slots: tuple[Slot, ...], work: Path, timings: Timings) -> list[Path]:
    clips_dir = work / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    paths = []
    for slot in slots:
        out = clips_dir / f"clip_{slot.shot.n:02d}.mp4"
        print(f"[clip] кадр {slot.shot.n:02d} ({slot.shot.type}, {slot.dur:.2f} c)", flush=True)
        with timings.stage("клипы"):
            if slot.shot.type == "image":
                _image_clip(ep, slot, work, out)
            elif slot.shot.type == "text":
                _text_clip(ep, slot, work, out)
            else:
                _black_clip(ep, slot, out)
        paths.append(out)
    return paths


def concat(clips: list[Path], work: Path, timings: Timings) -> Path:
    listing = work / "concat.txt"
    listing.write_text(
        "".join("file '{}'\n".format(str(c.resolve()).replace("'", r"'\''")) for c in clips),
        encoding="utf-8",
    )
    out = work / "silent.mp4"
    with timings.stage("склейка"):
        ffmpeg([
            "-f", "concat", "-safe", "0",
            "-i", str(listing),
            "-c", "copy",
            "-movflags", "+faststart",
            str(out),
        ], label="concat")
    return out
