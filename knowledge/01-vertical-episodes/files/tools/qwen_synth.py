#!/usr/bin/env python3
"""Синтез реплик моделью Qwen3-TTS.

Отличие от ESpeech: образец голоса не нужен. Голос выбирается из набора, а
подача задаётся текстовой инструкцией — `instruct`, например
«говори глухо, медленно, с нарастающей тревогой».

В примере разработчиков стоит device_map="cuda:0" и flash_attention_2 —
на Apple Silicon нет ни того, ни другого, поэтому mps + sdpa.

Задание JSON:
  {"model_dir": "...", "language": "Russian", "speaker": "...",
   "instruct": "...", "device": "mps",
   "items": [{"text": "...", "out": "...wav"}]}

Без "items" печатает список доступных голосов и языков и выходит.
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")


def main() -> int:
    job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))

    import soundfile as sf
    import torch
    from qwen_tts import Qwen3TTSModel

    device = job.get("device", "mps")
    model = Qwen3TTSModel.from_pretrained(
        job["model_dir"],
        device_map=device,
        dtype=torch.float32 if device == "mps" else torch.bfloat16,
        attn_implementation="sdpa",
    )

    speakers = model.get_supported_speakers()
    languages = model.get_supported_languages()
    if not job.get("items"):
        print("голоса:", speakers)
        print("языки:", languages)
        return 0

    speaker = job.get("speaker") or speakers[0]
    print(f"голос: {speaker} | язык: {job.get('language')} | "
          f"инструкция: {job.get('instruct') or '—'}", file=sys.stderr)

    for item in job["items"]:
        started = time.perf_counter()
        wavs, rate = model.generate_custom_voice(
            text=item["text"],
            language=job.get("language", "Russian"),
            speaker=speaker,
            instruct=job.get("instruct") or "",
        )
        out = Path(item["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out), wavs[0], rate)
        print(f"OK {out} {time.perf_counter() - started:.1f}", flush=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
