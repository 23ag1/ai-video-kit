"""Движок TTS: ESpeech-TTS (архитектура F5) через отдельное окружение.

Синтез идёт подпроцессом: у f5-tts свой набор зависимостей, который нельзя
смешивать с окружением mflux. Интерпретатор берётся из .venv-tts, сам синтез
делает tools/f5_synth.py.

В отличие от silero это модель клонирования: ей нужен образец голоса и точная
расшифровка этого образца. Манера речи приезжает с образца — тем он и задаёт
подачу всего сериала.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from .shell import StepFailed

ROOT = Path(__file__).resolve().parent.parent

# перегенерации кусков озвучки — часть бюджета
RETRIES = {"tts": 0, "pieces": 0}
SCRIPT = ROOT / "tools" / "f5_synth.py"
VENV_CANDIDATES = (ROOT / ".venv-tts" / "bin" / "python",)


def _python(cfg: dict) -> str:
    explicit = cfg.get("python")
    if explicit:
        path = Path(explicit).expanduser()
        if not path.exists():
            raise StepFailed(f"нет интерпретатора для ESpeech: {path}")
        return str(path)
    for candidate in VENV_CANDIDATES:
        if candidate.exists():
            return str(candidate)
    raise StepFailed(
        "не найдено окружение .venv-tts. Создай его:\n"
        "  uv venv --python 3.12 .venv-tts\n"
        "  VIRTUAL_ENV=.venv-tts uv pip install f5-tts ruaccent soundfile"
    )


def _reference(cfg: dict, base: Path) -> tuple[str, str]:
    ref = cfg.get("reference") or {}
    audio, text = ref.get("audio"), ref.get("text")
    if not audio or not text:
        raise StepFailed(
            "для ESpeech нужен образец голоса: tts.reference.audio (wav 5-15 c) "
            "и tts.reference.text — точная расшифровка того, что на записи."
        )
    path = Path(audio).expanduser()
    if not path.is_absolute():
        path = base / path
    if not path.exists():
        raise StepFailed(f"образец голоса не найден: {path}")
    return str(path), str(text)


def synthesize(cfg: dict, base: Path, items: list[tuple[str, Path]]) -> list[str]:
    """items — список (текст, куда положить wav). Один запуск на всю пачку:
    загрузка модели занимает секунды, гонять её на каждую реплику незачем."""
    if not items:
        return

    audio, text = _reference(cfg, base)
    job = {
        "ref_audio": audio,
        "ref_text": text,
        "device": cfg.get("device", "auto"),
        "speed": float(cfg.get("speed", 1.0)),
        "nfe_step": int(cfg.get("nfe_step", 32)),
        "accent": bool(cfg.get("accent", True)),
        "checkpoint": cfg.get("checkpoint", "podcaster"),
        "stress": cfg.get("stress") or {},
        "items": [{"text": t, "out": str(out)} for t, out in items],
    }

    RETRIES["pieces"] += len(items)
    job_file = items[0][1].parent / "_espeech_job.json"
    job_file.parent.mkdir(parents=True, exist_ok=True)
    job_file.write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")

    proc = subprocess.run(
        [_python(cfg), str(SCRIPT), str(job_file)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or "").strip().splitlines()[-20:])
        raise StepFailed(f"ESpeech упал (код {proc.returncode})\n{tail}")

    # QA-строки от проверки синтеза должны доходить до пользователя: именно по
    # ним видно, какой кусок переговаривался и что осталось неисправленным
    unresolved: list[str] = []
    RETRIES["tts"] += sum(1 for line in proc.stdout.splitlines()
                          if line.startswith("QA повтор"))
    for line in proc.stdout.splitlines():
        if line.startswith("QA "):
            body = line[3:]
            print(f"[qa  ] {body}", flush=True)
            # «осталось» — брак, который не ушёл за все попытки: именно он
            # и не должен попадать в готовый ролик
            if body.startswith(("осталось", "ударение-стоп")):
                unresolved.append(body)

    missing = [str(out) for _, out in items if not out.exists()]
    if missing:
        raise StepFailed(f"ESpeech отработал, но файлов нет: {missing}")
    return unresolved
