"""Бэкенд генерации: draw-things-cli — headless-бинарник Draw Things.

Он читает те же .ckpt из папки моделей приложения, что и сам Draw Things,
но работает из командной строки: ни сервера, ни скриптов, ни кликов.
Это основной путь конвейера.

Установка (версия должна совпадать с версией приложения):
    curl -L -o ~/.local/bin/draw-things-cli \\
      https://github.com/drawthingsai/draw-things-community/releases/download/<tag>/draw-things-cli
    chmod +x ~/.local/bin/draw-things-cli

Список того, что уже скачано:  draw-things-cli models list --downloaded-only
"""

from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

from .manifest import Episode, Shot
from .shell import StepFailed, run

FALLBACKS = (
    Path.home() / ".local" / "bin" / "draw-things-cli",
    Path("/usr/local/bin/draw-things-cli"),
    Path("/opt/homebrew/bin/draw-things-cli"),
)

TIMING = re.compile(r"avg\s+([\d.]+)\s*s", re.IGNORECASE)


def _binary(ep: Episode) -> str:
    cfg = ep.cfg["backend"]
    explicit = cfg.get("binary")
    if explicit:
        path = Path(explicit).expanduser()
        if not path.exists():
            raise StepFailed(f"draw-things-cli не найден по backend.binary: {path}")
        return str(path)

    found = shutil.which("draw-things-cli")
    if found:
        return found
    for candidate in FALLBACKS:
        if candidate.exists():
            return str(candidate)

    raise StepFailed(
        "не найден draw-things-cli. Скачай бинарник той же версии, что и приложение, "
        "из релизов drawthingsai/draw-things-community, положи в ~/.local/bin/ и "
        "сделай chmod +x. Либо укажи путь в backend.binary."
    )


def check(ep: Episode) -> None:
    cfg = ep.cfg["backend"]
    binary = _binary(ep)
    proc = run([binary, "models", "list", "--downloaded-only"], label="draw-things-cli models list")

    model = cfg.get("model")
    if model and model not in proc.stdout:
        available = "\n".join(
            line for line in proc.stdout.splitlines() if line.strip().endswith(".ckpt") or ".ckpt" in line
        )
        raise StepFailed(
            f"модель {model!r} не скачана в Draw Things. Есть:\n{available}"
        )


def _dimensions(ep: Episode) -> tuple[int, int]:
    width, height = ep.gen_size
    if width % 64 or height % 64:
        raise StepFailed(
            f"Draw Things требует размеры кратные 64, а gen_width×gen_height = {width}×{height}. "
            "Для 9:16 бери 1152×2048."
        )
    return width, height


def generate(ep: Episode, shot: Shot, prompt: str, out: Path) -> None:
    cfg = ep.cfg
    backend = cfg["backend"]
    width, height = _dimensions(ep)
    out.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        _binary(ep),
        "generate",
        "--disable-preview",
        "--prompt", prompt,
        "--steps", str(int(cfg["steps"])),
        "--width", str(width),
        "--height", str(height),
        "--seed", str(int(cfg["seed"]) + shot.n),
        "--output", str(out),
    ]
    if backend.get("model"):
        cmd += ["--model", str(backend["model"])]
    if backend.get("models_dir"):
        cmd += ["--models-dir", str(Path(backend["models_dir"]).expanduser())]
    if backend.get("offline", True):
        cmd += ["--offline", "--no-download-missing"]

    # turbo-модели дистиллированы без CFG: негатив и guidance имеют смысл
    # только когда guidance задан в манифесте явно
    if cfg.get("guidance") is not None:
        cmd += ["--cfg", str(cfg["guidance"])]
        if cfg.get("negative"):
            cmd += ["--negative-prompt", str(cfg["negative"])]

    env_note = os.environ.get("DRAWTHINGS_MODELS_DIR")
    if env_note and not backend.get("models_dir"):
        print(f"[gen ] DRAWTHINGS_MODELS_DIR={env_note}")

    run(cmd, label=f"draw-things-cli (кадр {shot.n})")
