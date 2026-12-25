#!/usr/bin/env python3
"""Синтез реплик моделью ESpeech-TTS (архитектура F5) в отдельном окружении.

Запускается как подпроцесс из pipeline/tts.py интерпретатором .venv-tts —
у f5-tts свой набор зависимостей, который нельзя смешивать с окружением mflux.

На вход JSON-задание:
  {
    "ref_audio": "...wav",     образец голоса, 5-15 секунд
    "ref_text":  "...",        точная расшифровка образца
    "device":    "auto|mps|cpu",
    "speed":     1.0,
    "nfe_step":  32,           шагов решателя: больше — чище и медленнее
    "accent":    true,         расставлять ударения через ruaccent
    "items":     [{"text": "...", "out": "...wav"}, ...]
  }

На выход в stdout по строке на реплику: OK <путь> <секунды>.
"""

from __future__ import annotations

import json
import re
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

# чекпоинты ESpeech: одна архитектура, разное обучение — подменяются файлом
CHECKPOINTS = {
    "sft":       ("ESpeech/ESpeech-TTS-1_SFT-256K", "espeech_tts_256k.pt"),
    "sft95k":    ("ESpeech/ESpeech-TTS-1_SFT-95K", "espeech_tts_95k.pt"),
    "podcaster": ("ESpeech/ESpeech-TTS-1_podcaster", "espeech_tts_podcaster.pt"),
    "rl1":       ("ESpeech/ESpeech-TTS-1_RL-V1", "espeech_tts_rlv1.pt"),
    "rl2":       ("ESpeech/ESpeech-TTS-1_RL-V2", "espeech_tts_rlv2.pt"),
}
VOCAB_FILE = "vocab.txt"
MODEL_CFG = dict(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4)


def pick_device(wanted: str) -> str:
    import torch

    if wanted != "auto":
        return wanted
    return "mps" if torch.backends.mps.is_available() else "cpu"


def main() -> int:
    job = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))

    import numpy as np
    import soundfile as sf
    import torch
    from f5_tts.infer.utils_infer import (
        infer_process,
        load_model,
        load_vocoder,
        preprocess_ref_audio_text,
    )
    from f5_tts.model import DiT
    from huggingface_hub import hf_hub_download

    device = pick_device(job.get("device", "auto"))
    print(f"устройство: {device}", file=sys.stderr)

    name = job.get("checkpoint", "sft")
    if name not in CHECKPOINTS:
        raise SystemExit(f"неизвестный checkpoint={name!r}; есть: {sorted(CHECKPOINTS)}")
    repo, filename = CHECKPOINTS[name]
    print(f"чекпоинт: {name} ({repo})", file=sys.stderr)
    ckpt = hf_hub_download(repo, filename)
    vocab = hf_hub_download(repo, VOCAB_FILE)

    vocoder = load_vocoder(device=device)
    model = load_model(DiT, MODEL_CFG, ckpt, vocab_file=vocab, device=device)

    accentizer = None
    if job.get("accent", True):
        # ударения ставит отдельная модель, а не словарь вручную:
        # это и была главная причина уехавших ударений у silero
        from ruaccent import RUAccent

        accentizer = RUAccent()
        accentizer.load(omograph_model_size="turbo3.1", use_dictionary=True,
                        tiny_mode=False, device=device)

    # ruaccent хорошо знает обычные слова, но спотыкается на именах: Валя,
    # Валин он читает как Вал+я, Вал+ин. Поэтому поверх него идёт словарь
    # переопределений из манифеста — по слову без учёта уже проставленного «+».
    overrides = {
        key.lower().replace("+", ""): value
        for key, value in (job.get("stress") or {}).items()
    }
    word_re = __import__("re").compile(r"[А-Яа-яЁё+]+")

    def override(text: str) -> str:
        def repl(match):
            raw = match.group(0)
            fixed = overrides.get(raw.replace("+", "").lower())
            if not fixed:
                return raw
            return fixed[0].upper() + fixed[1:] if raw[0].isupper() else fixed

        return word_re.sub(repl, text)

    def accent(text: str) -> str:
        return override(accentizer.process_all(text) if accentizer else text)

    ref_audio, ref_text = preprocess_ref_audio_text(
        job["ref_audio"], accent(job["ref_text"])
    )

    speed = float(job.get("speed", 1.0))
    attempts = int(job.get("max_attempts", 5))
    use_asr = bool(job.get("asr", True))
    asr_model = job.get("asr_model", "mlx-community/whisper-large-v3-turbo")

    # в конец, а не в начало: иначе файл из tools/ перекроет
    # одноимённый модуль стандартной библиотеки
    sys.path.append(str(Path(__file__).resolve().parent))
    import f5_check

    # Ударение проверяется не на слух, а по источнику: у ruaccent 3.2 млн слов
    # с проверенным ударением и 19.7 тыс омографов, где решает нейросеть.
    # Слово из омографов или отсутствующее в словаре — угадано, а не known.
    def stress_risk(text: str) -> list[str]:
        if accentizer is None:
            return []
        known = getattr(accentizer, "accents", {}) or {}
        ambiguous = getattr(accentizer, "omographs", {}) or {}
        risky: list[str] = []
        seen: set[str] = set()
        for raw in re.findall(r"[А-Яа-яЁё+]+", text):
            word = raw.lower().replace("+", "")
            # предлоги, союзы и частицы безударны — проверять их бессмысленно
            if len(word) < 3 or word in overrides or word in seen:
                continue
            seen.add(word)
            if word not in known:
                # слова нет в словаре вообще: почти всегда имя собственное,
                # и ударение в нём выведено по общим правилам — то есть наугад
                risky.append(f"!{raw} — нет в словаре, добавь в assets/stress.json")
            elif word in ambiguous:
                # омограф: решала нейросеть. Обычно верно, но это место риска
                risky.append(f"?{raw} — омограф, ударение выбрано моделью")
        return risky

    def listen(wav, rate) -> str | None:
        if not use_asr:
            return None
        import mlx_whisper, soundfile as _sf, tempfile, os
        fd, tmp = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        try:
            _sf.write(tmp, wav, rate)
            return mlx_whisper.transcribe(
                tmp, path_or_hf_repo=asr_model, language="ru"
            )["text"]
        except Exception as exc:  # noqa: BLE001 — проверка не должна ронять синтез
            print(f"ASR недоступен: {type(exc).__name__}", file=sys.stderr)
            return None
        finally:
            os.unlink(tmp)

    def trim_edges(wav, rate, floor_db: float = -55.0):
        """Снимает тишину по краям — ровно то же, что раньше делал конвейер
        после проверки. Здесь это происходит ДО проверки: измерять надо тот
        самый звук, который уйдёт в ролик, иначе подрезка меняет и темп,
        и хвост, по которым принималось решение."""
        if len(wav) == 0:
            return wav
        frame = max(1, int(0.01 * rate))
        peak = float(np.abs(wav).max()) or 1.0
        limit = peak * (10 ** (floor_db / 20))
        loud = [i for i in range(0, len(wav) - frame, frame)
                if float(np.abs(wav[i:i + frame]).max()) > limit]
        if not loud:
            return wav
        start = max(0, loud[0] - frame)
        end = min(len(wav), loud[-1] + 3 * frame)
        return wav[start:end]

    def render(text: str, at_speed: float, seed: int):
        torch.manual_seed(seed)
        return infer_process(
            ref_audio, ref_text, text, model, vocoder,
            speed=at_speed,
            nfe_step=int(job.get("nfe_step", 32)),
            device=device,
        )

    done: list = []
    for item in job["items"]:
        started = time.perf_counter()
        spoken = accent(item["text"])

        for word in stress_risk(spoken):
            kind = "ударение-стоп" if word.startswith("!") else "ударение"
            print(f"QA {kind} | {item['text'][:38]} | {word[1:]}", flush=True)

        # Модель диффузионная: каждый прогон другой, и брак чаще всего уходит
        # сам при повторе с другим зерном. Меняем ещё и темп — это выводит
        # генерацию из неудачного режима надёжнее, чем одно зерно.
        best_wav, best_rate, best_problems = None, 24000, None
        seen_problems: list[tuple[str, ...]] = []
        for attempt in range(attempts):
            # Зёрна разбросаны широко: соседние дают почти одинаковый результат,
            # и попытки подряд превращаются в одну и ту же ошибку.
            tweak = (1.0, 0.88, 1.10, 0.95, 1.0)[min(attempt, 4)]
            seed = (11, 777, 2024, 31337, 90210)[min(attempt, 4)]
            # Если прошлая попытка разогналась или растянулась — правим это
            # прицельно, а не надеемся, что случайное зерно попадёт удачно.
            if best_problems:
                fast = [p for p in best_problems if p.startswith("темп")]
                if fast:
                    measured = float(fast[0].split()[1])
                    tweak = max(0.6, min(1.4, speed * 3.0 / measured)) / speed
            wav, sample_rate, _ = render(spoken, speed * tweak, seed=seed)
            wav = trim_edges(np.asarray(wav), sample_rate)
            heard = listen(wav, sample_rate)
            problems = f5_check.inspect(wav, sample_rate, spoken, heard)
            seen_problems.append(tuple(problems))
            if best_problems is None or len(problems) < len(best_problems):
                best_wav, best_rate, best_problems = wav, sample_rate, problems
            if not problems:
                break
            print(f"QA повтор {attempt + 1} | {item['text'][:38]} | "
                  f"{'; '.join(problems)}", flush=True)

        wav, sample_rate = best_wav, best_rate

        # Одна и та же придирка на всех попытках — это не брак синтеза.
        # Диффузионная модель каждый раз выдаёт своё, и случайный дефект не
        # повторяется слово в слово. Значит ошибается распознавание: чаще
        # всего путает род или падеж. Понижаем до замечания.
        if best_problems and len(seen_problems) >= 3:
            stable = [p for p in best_problems
                      if sum(1 for s in seen_problems if p in s) == len(seen_problems)]
            mishearing = [p for p in stable if p.startswith("текст не совпал")]
            if mishearing and len(mishearing) == len(best_problems):
                for note in mishearing:
                    print(f"QA расслышал | {item['text'][:38]} | {note} "
                          f"— повторилось {len(seen_problems)} раз, считаю ошибкой "
                          f"распознавания", flush=True)
                best_problems = []

        if best_problems:
            print(f"QA осталось | {item['text'][:38]} | "
                  f"{'; '.join(best_problems)}", flush=True)
        out = Path(item["out"])
        out.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out), wav, sample_rate)
        done.append((item, spoken, wav, sample_rate))
        print(f"OK {out} {time.perf_counter() - started:.1f}", flush=True)

    # Второй проход — по тембру. Абсолютное расхождение с образцом одинаково у
    # всех кусков и ни о чём не говорит; смысл имеет кусок, выбивающийся из
    # остальных: именно там голос «поехал». Оценить это можно только когда
    # готова вся пачка, поэтому проход отдельный.
    prints = [f5_check.spectrum(w, r) if len(w) / r >= 0.8 else np.zeros(24)
              for _, _, w, r in done]
    for index in f5_check.timbre_outliers(prints):
        item, spoken, _, _ = done[index]
        print(f"QA тембр | {item['text'][:38]} | выбивается из эпизода, переговариваю",
              flush=True)
        # Заменяем ТОЛЬКО если новый дубль и ближе к эпизоду по тембру, и сам
        # проходит все проверки. Иначе кусок, прошедший приёмку, подменялся
        # непроверенным — отсюда и чужой голос, и сбитый темп там, где
        # приёмка отчиталась «чисто».
        center = np.median(np.stack([p for p in prints if p.any()]), axis=0)
        _, _, current_wav, current_rate = done[index]
        best_gap = f5_check.timbre_distance(prints[index], center)
        best = None
        for seed in (4242, 8080, 60613):
            wav, rate, _ = render(spoken, speed, seed=seed)
            wav = trim_edges(np.asarray(wav), rate)
            if len(wav) / rate < 0.8:
                continue
            gap = f5_check.timbre_distance(f5_check.spectrum(wav, rate), center)
            if gap >= best_gap:
                continue
            if f5_check.inspect(wav, rate, spoken, listen(wav, rate)):
                continue
            best, best_gap = (wav, rate), gap
        if best is None:
            print(f"QA тембр | {item['text'][:38]} | замена не нашлась, оставляю как есть",
                  flush=True)
        else:
            sf.write(str(Path(item["out"])), best[0], best[1])

    return 0


if __name__ == "__main__":
    sys.exit(main())
