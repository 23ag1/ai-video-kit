"""Генерация кадров с кэшем на диске. Сам синтез делает бэкенд из backend.name."""

from __future__ import annotations

import time
from pathlib import Path

from . import backend_drawthings, backend_dtcli, backend_dtscript, backend_mflux, vision
from .manifest import Episode, Shot
from .shell import StepFailed, Timings

BACKENDS = {
    "dtcli": backend_dtcli,
    "dtscript": backend_dtscript,
    "drawthings": backend_drawthings,
    "mflux": backend_mflux,
}


def _backend(ep: Episode):
    name = ep.cfg["backend"]["name"]
    if name not in BACKENDS:
        raise StepFailed(f"неизвестный backend.name={name!r}; есть: {sorted(BACKENDS)}")
    return BACKENDS[name]


# кадры, где брак не ушёл за все попытки: по ним сборка решает, выпускать ли
IMAGE_DEFECTS: list[str] = []
# сколько лишних заходов стоил брак кадров — это бюджет, его надо считать
RETRIES = {"images": 0, "made": 0}


def _generate_one(ep: Episode, backend, shot: Shot, prompt: str,
                  out: Path, attempt: int) -> None:
    """Одна попытка. На повторе сид смещается — иначе выйдет тот же кадр."""
    if attempt == 0:
        backend.generate(ep, shot, prompt, out)
        return
    shifted = Shot(**{**shot.__dict__, "n": shot.n + 9973 * attempt})
    backend.generate(ep, shifted, prompt, out)


def image_path(work: Path, shot: Shot) -> Path:
    return work / "shots" / f"shot_{shot.n:02d}.png"


def full_prompt(ep: Episode, shot: Shot) -> str:
    return ", ".join(p for p in (shot.prompt, ep.cfg.get("style_suffix", "")) if p.strip())


def generate(ep: Episode, work: Path, timings: Timings, *, only: set[int] | None = None) -> None:
    """Генерит недостающие кадры. Существующие png не трогает, кроме --only:
    там перегенерация принудительная."""
    (work / "shots").mkdir(parents=True, exist_ok=True)

    todo = [s for s in ep.shots if s.type == "image"]
    if only is not None:
        unknown = only - {s.n for s in todo}
        if unknown:
            raise StepFailed(f"--only {sorted(unknown)}: таких image-кадров в манифесте нет")
        todo = [s for s in todo if s.n in only]

    pending = [s for s in todo if only is not None or not image_path(work, s).exists()]
    for shot in todo:
        if shot not in pending:
            print(f"[skip] кадр {shot.n:02d} уже есть")
    if not pending:
        return

    backend = _backend(ep)
    if hasattr(backend, "check"):
        backend.check(ep)

    if hasattr(backend, "generate_batch"):
        # бэкенд генерит всю пачку за один проход
        prompts = {s.n: full_prompt(ep, s) for s in pending}
        targets = {s.n: image_path(work, s) for s in pending}
        with timings.stage("генерация"):
            measured = backend.generate_batch(ep, pending, prompts, targets)
        missing = [s.n for s in pending if not targets[s.n].exists()]
        if missing:
            raise StepFailed(f"бэкенд отработал, но картинок для кадров {missing} нет")
        for n, seconds in measured:
            timings.add_frame(n, seconds)
        return

    attempts = int(ep.cfg.get("image_attempts", 3))
    for shot in pending:
        out = image_path(work, shot)
        prompt = full_prompt(ep, shot)
        started = time.perf_counter()

        # Лицо в кадре — нарушение главного правила формата, и ловить его
        # глазами по контрольному листу в автоматическом конвейере нельзя.
        # Кадр с лицом перегенерируется другим сидом, а не отдаётся дальше.
        for attempt in range(attempts):
            print(f"[gen ] кадр {shot.n:02d}"
                  + (f" (попытка {attempt + 1})" if attempt else "") + " …", flush=True)
            _generate_one(ep, backend, shot, prompt, out, attempt)
            if not out.exists():
                raise StepFailed(f"бэкенд отработал, но файл {out} не появился")

            blocking = list(vision.inspect(out, text=False))
            bad_text, notes = vision.text_verdict(out)
            blocking += bad_text
            for note in notes:
                print(f"[qa  ] кадр {shot.n:02d} | {note}")
            if not blocking:
                break
            RETRIES["images"] += 1
            for note in blocking:
                print(f"[qa  ] кадр {shot.n:02d} | {note} — перегенерирую")
        else:
            IMAGE_DEFECTS.extend(
                f"кадр {shot.n:02d}: {f}"
                for f in list(vision.inspect(out, text=False)) + vision.text_verdict(out)[0]
            )

        RETRIES["made"] += 1
        elapsed = time.perf_counter() - started
        timings.add_frame(shot.n, elapsed)
        print(f"[gen ] кадр {shot.n:02d} — {elapsed:.1f} c")


def audit(ep: Episode, work: Path) -> None:
    """Смотрит ВСЕ кадры эпизода, включая взятые из кэша.

    Кадр, сгенерированный до появления этой проверки, ничем не проверялся —
    а лежит он в work/ и молча уходит в монтаж при каждой пересборке.
    """
    for shot in ep.shots:
        if shot.type != "image":
            continue
        path = image_path(work, shot)
        if not path.exists():
            continue
        bad_text, notes = vision.text_verdict(path)
        for note in list(vision.inspect(path, text=False)) + bad_text:
            IMAGE_DEFECTS.append(f"кадр {shot.n:02d}: {note}")
        for note in notes:
            print(f"[qa  ] кадр {shot.n:02d} | {note}")

    # Два почти одинаковых кадра читаются как ошибка монтажа. Очень похожие
    # блокируют, просто похожие — к сведению: иногда это осознанный повтор.
    shots = [(s.n, image_path(work, s)) for s in ep.shots
             if s.type == "image" and image_path(work, s).exists()]
    for path_a, path_b, score in vision.find_similar([p for _, p in shots]):
        names = {p: n for n, p in shots}
        pair = f"кадры {names[path_a]:02d} и {names[path_b]:02d} совпадают на {score:.0%}"
        if score >= 0.95:
            IMAGE_DEFECTS.append(pair)
        else:
            print(f"[qa  ] {pair}")


def ensure_present(ep: Episode, work: Path) -> None:
    """Проверка перед монтажом: все image-кадры на месте."""
    missing = [s.n for s in ep.shots if s.type == "image" and not image_path(work, s).exists()]
    if missing:
        raise StepFailed(
            f"нет картинок для кадров {missing}. "
            f"Прогони без --skip-gen или сгенери их через --only {','.join(map(str, missing))}"
        )
