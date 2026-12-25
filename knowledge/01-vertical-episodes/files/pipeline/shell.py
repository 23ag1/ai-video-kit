"""Тонкие обёртки над внешними процессами: ffmpeg, ffprobe, замер времени."""

from __future__ import annotations

import shutil
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path


class ToolMissing(RuntimeError):
    pass


class StepFailed(RuntimeError):
    pass


def require(binary: str, hint: str) -> str:
    path = shutil.which(binary)
    if not path:
        raise ToolMissing(f"не найден {binary!r}. {hint}")
    return path


def run(cmd: list[str], *, label: str = "") -> subprocess.CompletedProcess:
    """Запускает процесс, глотает stdout, но при ошибке показывает stderr целиком."""
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = "\n".join(proc.stderr.strip().splitlines()[-25:])
        raise StepFailed(
            f"{label or cmd[0]} упал (код {proc.returncode})\n"
            f"команда: {' '.join(cmd)}\n"
            f"---\n{tail}"
        )
    return proc


def ffmpeg(args: list[str], *, label: str = "ffmpeg") -> None:
    run([require("ffmpeg", "brew install ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", *args],
        label=label)


def probe_duration(path: Path) -> float:
    """Длительность медиафайла в секундах."""
    proc = run([
        require("ffprobe", "brew install ffmpeg"),
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1",
        str(path),
    ], label="ffprobe")
    raw = proc.stdout.strip()
    if not raw or raw == "N/A":
        raise StepFailed(f"ffprobe не смог определить длительность {path}")
    return float(raw)


class Timings:
    """Накопитель замеров: сколько заняла каждая стадия и каждый кадр."""

    def __init__(self) -> None:
        self.stages: dict[str, float] = {}
        self.frames: list[tuple[int, float]] = []

    @contextmanager
    def stage(self, name: str):
        start = time.perf_counter()
        try:
            yield
        finally:
            self.stages[name] = self.stages.get(name, 0.0) + time.perf_counter() - start

    def add_frame(self, n: int, seconds: float) -> None:
        self.frames.append((n, seconds))
