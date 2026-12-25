#!/usr/bin/env python3
"""Собирает файл сравнения TTS-моделей: перед каждым образцом — его название.

Название проговаривает отдельный женский голос silero, чтобы метка не
путалась с самими образцами.

    python tools/ab_compare.py out.wav "Название один" a.wav "Название два" b.wav
"""

from __future__ import annotations

import subprocess
import sys
import wave
from pathlib import Path

CACHE = Path.home() / ".cache" / "still-reels" / "tts"
LABEL_VOICE = "baya"
RATE = 48000
GAP = 0.45          # пауза между меткой и образцом
BETWEEN = 0.9       # пауза между блоками


def label_wav(text: str, out: Path) -> Path:
    import numpy as np
    import torch

    model = torch.package.PackageImporter(str(CACHE / "v4_ru.pt")).load_pickle(
        "tts_models", "model"
    )
    model.to(torch.device("cpu"))
    audio = model.apply_tts(text=text, speaker=LABEL_VOICE, sample_rate=RATE)
    data = np.clip(audio.cpu().numpy().astype("float32"), -1, 1)
    with wave.open(str(out), "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(RATE)
        fh.writeframes((data * 32767).astype("<i2").tobytes())
    return out


def main() -> int:
    out = Path(sys.argv[1])
    pairs = list(zip(sys.argv[2::2], sys.argv[3::2]))
    tmp = Path("/tmp/ab_parts")
    tmp.mkdir(exist_ok=True)

    inputs: list[str] = []
    chains: list[str] = []
    labels: list[str] = []
    index = 0

    for i, (name, sample) in enumerate(pairs):
        spoken = label_wav(name, tmp / f"label_{i}.wav")
        for path, pad in ((spoken, GAP), (Path(sample), BETWEEN if i < len(pairs) - 1 else 0.3)):
            inputs += ["-i", str(path)]
            chains.append(
                f"[{index}:a]aresample={RATE},aformat=channel_layouts=mono,"
                f"apad=pad_dur={pad}[s{index}]"
            )
            labels.append(f"[s{index}]")
            index += 1

    graph = ";".join(chains) + ";" + "".join(labels) + \
        f"concat=n={index}:v=0:a=1,loudnorm=I=-16:TP=-1.5[out]"
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
        "-filter_complex", graph, "-map", "[out]",
        "-ar", str(RATE), "-ac", "1", str(out),
    ], check=True)
    print(f"готово: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
