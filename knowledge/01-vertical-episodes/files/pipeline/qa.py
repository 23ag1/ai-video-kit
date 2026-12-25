"""Приёмка озвучки: ловит артефакты синтеза до того, как их услышит зритель.

Смысл: конвейер рассчитан на десятки эпизодов, и слушать каждую реплику руками
нельзя. Здесь собраны проверки на всё, что уже ловилось на слух и оказывалось
воспроизводимой поломкой, а не случайностью.

Каждая проверка возвращает предупреждение с номером кадра и куском текста —
чтобы сразу было понятно, какую строку в манифесте править.
"""

from __future__ import annotations

import re
import wave
from dataclasses import dataclass
from pathlib import Path

from .prosody import HIATUS, plain

# слова, на которых ruaccent ошибается регулярно: если такое встретилось в
# тексте и его нет в словаре ударений — предупредим
KNOWN_TRAPS = (
    "голоса", "кружках", "кружки", "заперта", "домотана", "девяносто",
    "изнутри", "вплотную", "замок", "замка", "замки", "полки", "стороны",
    "стены", "дома", "руки", "ноги", "воды", "земли", "села", "поля",
)

WORDS_PER_SECOND = (1.6, 4.2)   # разумный темп закадрового чтения
TAIL_WINDOW = 0.03              # сколько секунд хвоста смотрим
TAIL_LIMIT_DB = -30             # выше — обрыв или призвук


@dataclass(frozen=True)
class Warning_:
    shot: int
    kind: str
    detail: str

    def __str__(self) -> str:
        return f"  [{self.shot:2d}] {self.kind}: {self.detail}"


def _read(path: Path):
    import numpy as np

    with wave.open(str(path)) as fh:
        rate = fh.getframerate()
        data = np.frombuffer(fh.readframes(fh.getnframes()), dtype="<i2")
    return rate, data.astype("float32") / 32768.0


def check_part(shot: int, text: str, path: Path) -> list[Warning_]:
    """Проверки одного синтезированного куска."""
    import numpy as np

    out: list[Warning_] = []
    if not path.exists():
        return [Warning_(shot, "нет файла", str(path))]

    rate, data = _read(path)
    seconds = len(data) / rate
    if seconds <= 0:
        return [Warning_(shot, "пустой файл", str(path.name))]

    peak = float(np.abs(data).max()) or 1.0
    tail = data[-int(TAIL_WINDOW * rate):]
    tail_db = 20 * np.log10(float(np.abs(tail).mean()) / peak + 1e-9)

    # обрыв слова или лишний призвук в конце: нормальная фраза затухает
    if tail_db > TAIL_LIMIT_DB and not text.rstrip().endswith((":", ",", "—", "-")):
        out.append(Warning_(
            shot, "хвост",
            f"{tail_db:+.0f} дБ на конце «{text[-32:]}» — обрыв или призвук",
        ))

    words = len(text.split())
    speed = words / seconds
    if words >= 3 and not WORDS_PER_SECOND[0] <= speed <= WORDS_PER_SECOND[1]:
        out.append(Warning_(
            shot, "темп",
            f"{speed:.1f} слов/с на «{text[:36]}» — синтез сбился",
        ))

    return out


def check_motion(path: Path, expected_black: float) -> list[Warning_]:
    """Смотрит сам видеоряд: замершие куски и чёрный экран не по сценарию.

    Монтаж может подвести молча: zoompan иногда отдаёт статичный кадр, а
    склейка — потерянный клип. По готовому файлу это видно, по кускам нет.
    """
    import subprocess

    out: list[Warning_] = []

    # freezedetect ловит участки без изменений — то есть замерший видеоряд
    frozen = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path),
         "-vf", "freezedetect=n=-58dB:d=1.2,metadata=print:file=-",
         "-map", "0:v", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    log = frozen.stdout + frozen.stderr

    # Заморозка, дотянувшаяся до конца файла, не получает freeze_end — и
    # разбор по одной только длительности такой случай молча пропускал.
    total_seconds = float(
        subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)],
            capture_output=True, text=True,
        ).stdout.strip() or 0
    )
    frozen_total = 0.0
    opened: float | None = None
    moment = 0.0
    for line in log.splitlines():
        stamp = re.search(r"pts_time:([\d.]+)", line)
        if stamp:
            moment = float(stamp.group(1))
            continue
        if "freeze_start" in line:
            opened = moment
        elif "freeze_end" in line and opened is not None:
            frozen_total += moment - opened
            opened = None
    if opened is not None:
        frozen_total += max(0.0, total_seconds - opened)
    if frozen_total > expected_black + 1.0:
        out.append(Warning_(
            0, "замерший кадр",
            f"{frozen_total:.1f} c без движения при {expected_black:.1f} c "
            "чёрного по сценарию",
        ))

    # звук и картинка должны кончаться вместе
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
         "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    ).stdout
    lengths = {}
    for line in probe.strip().splitlines():
        kind, _, value = line.partition(",")
        try:
            lengths[kind] = float(value)
        except ValueError:
            continue
    if len(lengths) == 2 and abs(lengths.get("video", 0) - lengths.get("audio", 0)) > 0.4:
        out.append(Warning_(
            0, "рассинхрон",
            f"видео {lengths['video']:.2f} c против звука {lengths['audio']:.2f} c",
        ))
    return out


def check_text(shot: int, vo: str, stress: dict) -> list[Warning_]:
    """Проверки текста реплики до синтеза."""
    out: list[Warning_] = []
    body = plain(vo)
    known = {k.lower() for k in stress}

    for word in re.findall(r"[А-Яа-яЁё]+", body):
        if word.lower() in KNOWN_TRAPS and word.lower() not in known:
            out.append(Warning_(
                shot, "ударение",
                f"«{word}» — ruaccent на нём ошибается, добавь в assets/stress.json",
            ))

    # Стык «гласная + и/а/о» синтез читает одним словом: «голоса и грохот»
    # звучит как «голосай». Резать звук на этом месте нельзя — короткие куски
    # модель портит сильнее. Правильное лечение — переписать фразу.
    for m in HIATUS.finditer(body):
        around = body[max(0, m.start() - 22):m.end() + 14].strip()
        out.append(Warning_(
            shot, "стык гласных",
            f"«…{around}…» — синтез слепит слова, перепиши фразу",
        ))
    return out


def report(warnings: list[Warning_]) -> None:
    if not warnings:
        print("\nприёмка озвучки: чисто")
        return
    print(f"\nприёмка озвучки: {len(warnings)} замечани(й)")
    for w in warnings:
        print(str(w))


# --- приёмка готового ролика -------------------------------------------------

DURATION_RANGE = (20.0, 120.0)     # разумные границы формата
LOUDNESS_RANGE = (-18.0, -12.0)    # LUFS, что ждут соцсети
SILENT_HEAD_LIMIT = 1.2            # тишина в начале дольше — зритель уходит


def check_render(path: Path) -> list[Warning_]:
    """Последний рубеж: смотрим не на куски, а на то, что реально уйдёт зрителю.

    Здесь ловится брак, которого нет в озвучке: потерянная на сведении дорожка,
    уехавшая громкость, длинная тишина в начале.
    """
    import json
    import subprocess

    out: list[Warning_] = []
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path)],
        capture_output=True, text=True,
    )
    if probe.returncode != 0:
        return [Warning_(0, "файл", "ffprobe не смог его прочитать")]

    data = json.loads(probe.stdout)
    kinds = {s.get("codec_type") for s in data.get("streams", [])}
    if "video" not in kinds:
        out.append(Warning_(0, "файл", "нет видеодорожки"))
    if "audio" not in kinds:
        out.append(Warning_(0, "файл", "нет звуковой дорожки"))

    seconds = float(data.get("format", {}).get("duration", 0) or 0)
    if not DURATION_RANGE[0] <= seconds <= DURATION_RANGE[1]:
        out.append(Warning_(0, "длина", f"{seconds:.0f} c вне разумных границ"))

    measured = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path),
         "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    match = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", measured)
    if match:
        loudness = float(match.group(1))
        if not LOUDNESS_RANGE[0] <= loudness <= LOUDNESS_RANGE[1]:
            out.append(Warning_(0, "громкость", f"{loudness:.1f} LUFS вне нормы"))
    else:
        out.append(Warning_(0, "громкость", "не измерилась — звука может не быть"))

    head = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-t", "3",
         "-af", "silencedetect=n=-45dB:d=0.5", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    starts = re.findall(r"silence_start: (-?[\d.]+)", head)
    ends = re.findall(r"silence_end: ([\d.]+)", head)
    if starts and float(starts[0]) <= 0.05 and ends and float(ends[0]) > SILENT_HEAD_LIMIT:
        out.append(Warning_(0, "начало", f"тишина {float(ends[0]):.1f} c в самом начале"))

    return out
