#!/usr/bin/env python3
"""Самопроверка детекторов брака: ловят ли они то, ради чего написаны.

Зачем. Детектор дыр в фразе однажды молча не срабатывал ни разу — ошибка в
подсчёте обнуляла счётчик до проверки, и список пауз всегда оставался пустым.
Приёмка при этом рапортовала «чисто». Для автоматического конвейера это худший
вид поломки: она не видна, пока не сверишь двумя способами.

Поэтому каждый детектор проверяется на заведомо битом звуке, который строится
здесь же. Запускается перед сборкой и стоит секунду.

    python tools/selftest.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

# в конец, а не в начало: иначе файл из tools/ перекроет одноимённый
# модуль стандартной библиотеки — так уже сломался синтез речи
sys.path.append(str(Path(__file__).resolve().parent))
import f5_check  # noqa: E402

RATE = 24000
TEXT = "проверочная фраза из нескольких слов."


def _speech(seconds: float, amplitude: float = 0.3, seed: int = 1) -> np.ndarray:
    """Похоже на речь: шум с огибающей, чтобы работали пороги по громкости."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * RATE)) / RATE
    envelope = np.abs(np.sin(2 * np.pi * 3.5 * t)) * np.hanning(len(t))
    return (amplitude * envelope * rng.standard_normal(len(t))).astype(np.float32)


def _glide(start: float, end: float, seconds: float = 1.2) -> np.ndarray:
    """Тон, уезжающий с одной частоты на другую — модель интонации."""
    t = np.arange(int(seconds * RATE)) / RATE
    ramp = np.clip((t - seconds * 0.5) / (seconds * 0.5), 0, 1)
    freq = start + (end - start) * ramp
    phase = 2 * np.pi * np.cumsum(freq) / RATE
    return (0.3 * np.sin(phase) * np.hanning(len(t))).astype(np.float32)


def _silence(seconds: float) -> np.ndarray:
    return np.zeros(int(seconds * RATE), dtype=np.float32)


AUDIO_CASES: tuple[tuple[str, np.ndarray, bool], ...] = (
    ("нормальная речь", _speech(2.0), False),
    ("тишина вместо речи", _silence(1.0), True),
    ("перегруз", np.clip(_speech(1.5) * 12, -1, 1), True),
    ("дыра внутри фразы",
     np.concatenate([_speech(0.7), _silence(1.2), _speech(0.7, seed=2)]), True),
    ("разогнанный темп", _speech(0.6), True),
    ("растянутый темп", _speech(6.0), True),
    ("подъём тона в конце", _glide(110, 210), True),
    ("падение тона в конце", _glide(200, 100), False),
)

TEXT_CASES: tuple[tuple[str, str, str, bool], ...] = (
    ("совпадает", "Дверь заперта изнутри.", "Дверь заперта изнутри.", False),
    ("текст дважды", "Дверь заперта изнутри.",
     "Дверь заперта изнутри. Дверь заперта изнутри.", True),
    ("проглочена половина", "Дверь заперта изнутри.", "Дверь", True),
    ("каша", "Дверь заперта изнутри.", "аыв фыв апр", True),
    ("подменено окончание", "не выключай.", "не выключи.", True),
    # Осознанная ложная тревога: порог жёсткий, потому что тот же порог ловит
    # подмену «выключай» -> «выключи». Лишняя перегенерация дешевле пропуска.
    ("падеж от распознавания", "Радио, посуда, Митя смеётся.",
     "Радио, посуды, Мити смеётся.", True),
    ("числа цифрами", "На сорок первой звук обрывается.",
     "На 41 звук обрывается.", False),
    ("порядковое перед числом", "Первые сорок минут — обычный вечер.",
     "Первые 40 минут — обычный вечер.", False),
)


def _vision_cases() -> list[str]:
    """Детектор лиц обязан иметь положительный контроль.

    Проверка, которая всегда возвращает «чисто», выглядит точно так же, как
    работающая. Поэтому в проекте лежит кадр с лицом: если детектор его не
    находит, значит он сломан и полагаться на него нельзя.
    """
    import numpy as np
    from PIL import Image

    sys.path.append(str(Path(__file__).resolve().parent.parent))
    from pipeline import vision

    problems: list[str] = []
    control = Path(__file__).resolve().parent.parent / "assets" / "qa" / "face_control.png"
    if not control.exists():
        return [f"нет контрольного кадра {control}"]
    if not vision.find_faces(control):
        problems.append("лицо/контроль: на кадре с лицом детектор ничего не нашёл")

    flat = Path("/tmp/_qa_flat.png")
    Image.fromarray(np.full((256, 144, 3), 90, dtype=np.uint8)).save(flat)
    kinds = {f.kind for f in vision.find_broken(flat)}
    if "однотонная заливка" not in kinds:
        problems.append("заливка: однотонный кадр не помечен")
    if vision.find_faces(flat):
        problems.append("лицо/ложное: на однотонном кадре найдено лицо")
    # похожесть кадров: сам с собой обязан дать 100%, разные — заметно меньше
    same = vision.fingerprint(control)
    if vision.similarity(same, same) < 0.999:
        problems.append("похожесть: кадр не совпал сам с собой")
    if vision.similarity(vision.fingerprint(flat), same) > vision.SIMILAR_LIMIT:
        problems.append("похожесть: однотонный кадр признан похожим на портрет")

    # замерший видеоряд: строим статичный ролик и требуем, чтобы он поймался
    import subprocess

    from pipeline import qa as render_qa

    clip = Path("/tmp/_qa_frozen.mp4")
    subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
         "-loop", "1", "-i", str(control),
         "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "5",
         "-vf", "scale=216:384", "-r", "30", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(clip)],
        capture_output=True,
    )
    if clip.exists():
        if not render_qa.check_motion(clip, 0.0):
            problems.append("движение: статичный ролик не помечен как замерший")
        clip.unlink(missing_ok=True)

    flat.unlink(missing_ok=True)
    return problems


def main() -> int:
    failures: list[str] = []
    failures += _vision_cases()

    for name, wav, expect_bad in AUDIO_CASES:
        found = f5_check.inspect(wav, RATE, TEXT, None)
        if bool(found) != expect_bad:
            failures.append(
                f"звук/{name}: ждали {'брак' if expect_bad else 'чисто'}, "
                f"получили {found or 'чисто'}"
            )

    for name, expected, heard, expect_bad in TEXT_CASES:
        caught = (
            f5_check.repeated(expected, heard)
            or f5_check.similarity(expected, heard) < f5_check.SIMILARITY_MIN
        )
        if caught != expect_bad:
            failures.append(
                f"текст/{name}: ждали {'брак' if expect_bad else 'чисто'}, "
                f"сходство {f5_check.similarity(expected, heard):.2f}"
            )

    total = len(AUDIO_CASES) + len(TEXT_CASES) + 6
    if failures:
        print(f"самопроверка детекторов: {len(failures)} из {total} мимо")
        for line in failures:
            print(f"  {line}")
        return 1
    print(f"самопроверка детекторов: {total}/{total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
