"""Бэкенд генерации: mflux-generate (CLI, MLX, веса из кэша HuggingFace).

Набор флагов у mflux между версиями плавает, поэтому команда собирается по
выводу `mflux-generate --help` конкретной установленной версии.
"""

from __future__ import annotations

import functools
from pathlib import Path

from .manifest import Episode, Shot
from .shell import require, run


@functools.lru_cache(maxsize=1)
def _supported_flags() -> frozenset[str]:
    binary = require("mflux-generate", "pip install mflux (внутри venv проекта)")
    proc = run([binary, "--help"], label="mflux-generate --help")
    text = proc.stdout + proc.stderr
    return frozenset(
        token.strip("[]().:,")
        for token in text.replace(",", " ").replace("=", " ").split()
        if token.startswith("-") and len(token) > 1
    )


def _pick(*names: str) -> str | None:
    flags = _supported_flags()
    return next((name for name in names if name in flags), None)


def build_command(ep: Episode, shot: Shot, prompt: str, out: Path) -> list[str]:
    cfg = ep.cfg
    width, height = ep.gen_size
    cmd = [require("mflux-generate", "pip install mflux"), "--prompt", prompt, "--output", str(out)]

    def add(value, *names) -> None:
        flag = _pick(*names)
        if flag:
            cmd.extend([flag, str(value)])

    add(cfg["model"], "--model", "-m")
    add(cfg["steps"], "--steps")
    add(int(cfg["seed"]) + shot.n, "--seed")
    add(width, "--width")
    add(height, "--height")
    if cfg.get("quantize"):
        add(cfg["quantize"], "--quantize", "-q")

    # turbo/schnell-модели дистиллированы без CFG: guidance и негативный промпт
    # для них бессмысленны, поэтому идут только если guidance задан явно
    if cfg.get("guidance") is not None:
        add(cfg["guidance"], "--guidance")
        if cfg.get("negative"):
            add(cfg["negative"], "--negative-prompt", "--negative_prompt")

    return cmd


def generate(ep: Episode, shot: Shot, prompt: str, out: Path) -> None:
    run(build_command(ep, shot, prompt, out), label=f"mflux-generate (кадр {shot.n})")
