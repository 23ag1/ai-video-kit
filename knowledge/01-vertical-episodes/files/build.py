#!/usr/bin/env python3
"""Сборка вертикального ролика 1080×1920 из статичных кадров и закадрового голоса.

    python build.py episode_01.json               # всё: картинки, голос, монтаж
    python build.py episode_01.json --skip-gen    # пересобрать монтаж без картинок
    python build.py episode_01.json --only 6      # перегенерить кадр 6 (можно 3,6,8)
    python build.py episode_01.json --no-audio    # немой вариант

Повторный запуск не перегенерирует то, что уже лежит в work/<id>/:
картинки кэшируются по имени файла, реплики — по отпечатку текста и голоса.

Ничего про конкретную историю в этом файле нет и быть не должно — всё в JSON.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from pipeline import (audio, catalog, images, lint, manifest, qa, timeline,
                      tts, tts_espeech, video)
from pipeline.shell import StepFailed, Timings, ToolMissing, probe_duration
from pipeline.tts import synthesize


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="build.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("manifest", type=Path, help="JSON-манифест эпизода")
    parser.add_argument("--check", action="store_true", help="проверить манифест и выйти")
    parser.add_argument("--allow-artifacts", action="store_true",
                        help="выпустить ролик даже с неисправленным браком озвучки")
    parser.add_argument("--skip-gen", action="store_true", help="не трогать генерацию картинок")
    parser.add_argument("--only", metavar="N[,N…]", help="перегенерить только эти кадры")
    parser.add_argument("--skip-tts", action="store_true", help="не синтезировать голос заново")
    parser.add_argument("--no-audio", action="store_true", help="собрать немой ролик")
    parser.add_argument("--no-ambience", action="store_true", help="без фоновой атмосферы")
    parser.add_argument("--work", type=Path, default=Path("work"), help="каталог кэша (по умолчанию work/)")
    parser.add_argument("--out", type=Path, default=Path("."), help="куда положить готовый mp4")
    return parser.parse_args(argv)


def parse_only(raw: str | None) -> set[int] | None:
    if raw is None:
        return None
    try:
        return {int(part) for part in raw.replace(" ", "").split(",") if part}
    except ValueError:
        raise StepFailed(f"--only ждёт номера кадров через запятую, а получил {raw!r}") from None


def check(ep) -> int:
    """Разбор манифеста без генерации: длительность, состав, что смущает."""
    from pipeline.manifest import resolve_font

    counts: dict[str, int] = {}
    for shot in ep.shots:
        counts[shot.type] = counts.get(shot.type, 0) + 1

    planned = sum(s.dur for s in ep.shots)
    voiced = sum(1 for s in ep.shots if s.vo.strip())

    print(f"манифест в порядке: {ep.id} — {ep.title}")
    print(f"  кадров: {len(ep.shots)}  ({', '.join(f'{k} {v}' for k, v in sorted(counts.items()))})")
    print(f"  по манифесту: {planned:.1f} c (реально будет больше — кадры тянутся под голос)")
    print(f"  реплик: {voiced}")
    print(f"  бэкенд: {ep.cfg['backend']['name']}  модель: {ep.cfg['backend'].get('model') or '—'}")
    print(f"  генерация: {ep.gen_size[0]}×{ep.gen_size[1]} → видео {ep.width}×{ep.height} @ {ep.fps}")
    print(f"  шрифт карточек: {resolve_font(ep.cfg)}")

    warnings = []
    if not 30 <= planned <= 40:
        warnings.append(f"по манифесту {planned:.1f} c, а формат — 30–40 c")
    for axis, value in (("gen_width", ep.gen_size[0]), ("gen_height", ep.gen_size[1])):
        if value % 64:
            warnings.append(f"{axis}={value} не кратно 64 — Draw Things такое не возьмёт")
    if ep.cfg.get("negative") and ep.cfg.get("guidance") is None:
        warnings.append("задан negative, но нет guidance — модель без CFG его проигнорирует")
    previous = None
    for shot in ep.shots:
        move = shot.raw.get("move")
        if move and move == previous:
            warnings.append(f"кадр {shot.n}: движение {move!r} второй раз подряд")
        previous = move

    for line in warnings:
        print(f"  [!] {line}")

    # Правила, выведенные из уже случившихся поломок: дешевле поймать их
    # по тексту за секунду, чем перегенерацией через двадцать минут.
    twins = catalog.similar_stories(Path(__file__).parent, ep)
    for other_id, other_title, score in twins:
        print(f"  [!] сюжет пересекается с {other_id} «{other_title}» на {score:.0%}")

    found = lint.check_episode(ep)
    if found:
        print("\nпроверка сценария:")
        for issue in found:
            print(str(issue))
    return 0


def report(ep, slots, timings: Timings, final: Path, wall: float) -> None:
    print("\n" + "─" * 58)
    print(f"эпизод: {ep.id} — {ep.title}")
    print("\nтайминги кадров:")
    for line in timeline.report_lines(slots):
        print(line)

    if timings.frames:
        per = [t for _, t in timings.frames]
        print("\nгенерация картинок:")
        for n, seconds in timings.frames:
            print(f"  кадр {n:2d}: {seconds:6.1f} c")
        print(f"  среднее на кадр: {sum(per) / len(per):.1f} c   всего: {sum(per):.1f} c")
    else:
        print("\nгенерация картинок: пропущена (всё было в кэше)")

    print("\nстадии:")
    for name, seconds in timings.stages.items():
        print(f"  {name:<12} {seconds:7.1f} c")
    print(f"  {'итого':<12} {wall:7.1f} c")

    size_mb = final.stat().st_size / 1024 / 1024
    print(f"\nготово: {final}  ({probe_duration(final):.2f} c, {size_mb:.1f} МБ)")
    print("─" * 58)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    started = time.perf_counter()
    timings = Timings()

    ep = manifest.load(args.manifest)
    base = args.manifest.resolve().parent

    if args.check:
        catalog.register(Path(__file__).parent, ep, args.manifest)
        return check(ep)

    # Детекторы брака сами могут сломаться молча — так уже было: проверка дыр
    # в фразе не срабатывала ни разу, а приёмка рапортовала «чисто». Секунда
    # на старте дешевле выпущенного ролика с браком.
    if not (args.no_audio or args.skip_tts):
        selftest = subprocess.run(
            [sys.executable, str(Path(__file__).parent / "tools" / "selftest.py")],
            capture_output=True, text=True,
        )
        if selftest.returncode != 0:
            raise StepFailed("детекторы брака не прошли самопроверку:\n"
                             + selftest.stdout.strip())
        print(selftest.stdout.strip())

    # Проверка сценария идёт ДО генерации: промпт, зовущий надпись или людей,
    # стоит полторы минуты перегенерации на кадр, и ловить его надо здесь,
    # а не после. В автоматическом конвейере --check руками никто не вызовет.
    work = (args.work / ep.id).resolve()
    work.mkdir(parents=True, exist_ok=True)

    # История уходит в каталог до генерации: даже неудачная сборка должна
    # оставить след, иначе поток невозможно анализировать.
    catalog.register(Path(__file__).parent, ep, args.manifest)
    twins = catalog.similar_stories(Path(__file__).parent, ep)
    for other_id, other_title, score in twins:
        print(f"  прим. [каталог] сюжет пересекается с {other_id} "
              f"«{other_title}» на {score:.0%}")

    script_issues = lint.check_episode(ep)
    # Предупреждение о рискованном промпте относится к тому, что СОБИРАЮТСЯ
    # генерировать. Кадр, который уже готов и прошёл проверку картинок,
    # блокировать по эвристике нельзя — там проверен факт, а не риск.
    ungenerated = {
        s.n for s in ep.shots
        if s.type == "image" and not images.image_path(work, s).exists()
    }
    blocking = [i for i in script_issues if i.hard
                and any(f"кадр {n:02d}" == i.where for n in ungenerated)]
    for issue in script_issues:
        if not issue.hard:
            print(str(issue))
    if blocking and not args.allow_artifacts:
        _record(ep, timings, started, status="blocked",
                defects=[str(i) for i in blocking])
        raise StepFailed(
            "сценарий не прошёл проверку, генерация не начата:\n"
            + "\n".join(str(i) for i in blocking)
        )

    only = parse_only(args.only)
    if not args.skip_gen:
        images.generate(ep, work, timings, only=only)
    images.ensure_present(ep, work)
    images.audit(ep, work)

    voices = {}
    if not (args.no_audio or args.skip_tts):
        voices = synthesize(ep, work, timings)

    slots = timeline.build(ep, voices)
    clips = video.build_clips(ep, slots, work, timings)
    silent = video.concat(clips, work, timings)

    voice_track = amb_track = None
    if not args.no_audio:
        with timings.stage("звук"):
            voice_track = audio.render_voice(ep, slots, work, work / "voice.wav")
            if not args.no_ambience:
                amb_track = audio.render_ambience(ep, slots, base, work / "ambience.wav")

    # Шлюз. Конвейер задуман полностью автоматическим, поэтому брак озвучки
    # должен останавливать выпуск, а не превращаться в предупреждение, которое
    # никто не читает. Снимается осознанно флагом --allow-artifacts.
    defects = images.IMAGE_DEFECTS + tts.UNRESOLVED
    if defects and not args.allow_artifacts:
        report_path = work / "qa_report.json"
        report_path.write_text(
            json.dumps({"episode": ep.id, "кадры": images.IMAGE_DEFECTS,
                        "озвучка": tts.UNRESOLVED}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        _record(ep, timings, started, status="blocked", defects=defects)
        raise StepFailed(
            "эпизод не прошёл приёмку, ролик не собран:\n  "
            + "\n  ".join(defects[:12])
            + f"\nПодробности: {report_path}"
            + "\nПочинить текст в манифесте или выпустить как есть: --allow-artifacts"
        )

    args.out.mkdir(parents=True, exist_ok=True)
    final = (args.out / f"{ep.id}.mp4").resolve()
    audio.mux(ep, silent, voice_track, amb_track, final, timings)

    # Последняя проверка — уже по готовому файлу: на сведении можно потерять
    # дорожку или уехать по громкости, и озвучка тут ни при чём.
    black = sum(s.dur for s in ep.shots if s.type == "black")
    flaws = qa.check_render(final) + qa.check_motion(final, black)
    if flaws and not args.allow_artifacts:
        final.unlink(missing_ok=True)
        raise StepFailed(
            "готовый ролик не прошёл приёмку и удалён:\n"
            + "\n".join(str(f) for f in flaws)
        )
    for flaw in flaws:
        print(f"[qa  ] {flaw}")

    _record(ep, timings, started, status="ok", final=final,
            notes=[str(f) for f in flaws])
    report(ep, slots, timings, final, time.perf_counter() - started)
    return 0


def _record(ep, timings: Timings, started: float, *, status: str,
            final: Path | None = None, defects=(), notes=()) -> None:
    """Метрики сборки в каталог. Бюджет здесь — секунды и попытки."""
    import re
    import subprocess

    duration = size = loudness = None
    if final and final.exists():
        duration = probe_duration(final)
        size = final.stat().st_size
        measured = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(final),
             "-af", "ebur128=framelog=quiet", "-f", "null", "-"],
            capture_output=True, text=True,
        ).stderr
        found = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", measured)
        loudness = float(found.group(1)) if found else None

    catalog.record_build(
        Path(__file__).parent, ep.id,
        status=status,
        seconds_total=round(time.perf_counter() - started, 1),
        seconds_images=round(sum(t for _, t in timings.frames), 1),
        seconds_tts=round(timings.stages.get("tts", 0.0), 1),
        seconds_montage=round(timings.stages.get("клипы", 0.0)
                              + timings.stages.get("сведение", 0.0), 1),
        images_made=images.RETRIES["made"],
        image_retries=images.RETRIES["images"],
        tts_pieces=tts_espeech.RETRIES["pieces"],
        tts_retries=tts_espeech.RETRIES["tts"],
        duration_sec=duration, size_bytes=size, loudness_lufs=loudness,
        defects=list(defects), notes=list(notes),
    )


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (StepFailed, ToolMissing, manifest.ManifestError) as error:
        print(f"\n[error] {error}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nпрервано", file=sys.stderr)
        sys.exit(130)
