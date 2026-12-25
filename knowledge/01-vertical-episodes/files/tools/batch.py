#!/usr/bin/env python3
"""Очередь эпизодов: собирает манифесты подряд и подводит итог.

Файл называется batch, а не queue, намеренно: `tools/` попадает в пути поиска
модулей, и файл с именем стандартного модуля перекрывает его для всего, что
запускается следом. Так уже сломался синтез речи — torch запросил
`from queue import Queue` и получил эту очередь.

Ради этого всё и делалось — поставить несколько историй и уйти. Эпизоды идут
строго по одному: генерация занимает всю видеопамять, и параллельный запуск
только замедляет обоих.

    python tools/batch.py episodes/*.json
    python tools/batch.py episodes/ --rebuild     # пересобрать даже готовые

Не прошедший приёмку эпизод не останавливает очередь: он помечается в итоге,
остальные продолжают собираться. Разбирать брак удобнее пачкой.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def manifests(paths: list[str]) -> list[Path]:
    out: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            out += sorted(path.glob("*.json"))
        elif path.exists():
            out.append(path)
    return out


def episode_id(path: Path) -> str:
    return json.loads(path.read_text(encoding="utf-8")).get("id", path.stem)


def _target(clock: str) -> datetime:
    hour, minute = (int(x) for x in clock.split(":"))
    now = datetime.now()
    moment = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return moment + timedelta(days=1) if moment <= now else moment


def deadline(clock: str) -> datetime:
    """Ближайшее наступление этого времени в будущем.

    Считается один раз на старте: ночной прогон начинается в два и кончается
    в восемь утра СЛЕДУЮЩЕГО дня по календарю, и сравнивать «час сейчас» с
    «часом границы» на каждом шаге нельзя — через полночь это ломается.
    """
    return _target(clock)


def _sleep_until(clock: str) -> None:
    moment = _target(clock)
    wait = (moment - datetime.now()).total_seconds()
    print(f"жду до {moment:%H:%M} — это через {wait / 3600:.1f} ч")
    time.sleep(max(0, wait))


def main() -> int:
    parser = argparse.ArgumentParser(prog="batch.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", help="манифесты или каталог с ними")
    parser.add_argument("--rebuild", action="store_true",
                        help="собирать и те, у которых mp4 уже есть")
    parser.add_argument("--out", default=".", help="куда складывать готовое")
    parser.add_argument("--at", metavar="ЧЧ:ММ",
                        help="дождаться этого времени и начать (ночной прогон)")
    parser.add_argument("--until", metavar="ЧЧ:ММ",
                        help="после этого времени новые эпизоды не начинать")
    parser.add_argument("--nice", type=int, default=0, metavar="N",
                        help="понизить приоритет: днём, чтобы не мешать работе")
    parser.add_argument("--awake", action="store_true",
                        help="не давать машине уснуть до конца прогона")
    args = parser.parse_args()

    if args.at:
        _sleep_until(args.at)
    stop_at = deadline(args.until) if args.until else None

    jobs = manifests(args.paths)
    if not jobs:
        print("нечего собирать")
        return 1

    results: list[tuple[str, str, float]] = []
    for path in jobs:
        if stop_at and datetime.now() >= stop_at:
            print(f"── {args.until} наступило, оставшиеся эпизоды не начинаю")
            for rest in jobs[jobs.index(path):]:
                results.append((episode_id(rest), "не начат", 0.0))
            break
        name = episode_id(path)
        final = Path(args.out) / f"{name}.mp4"
        if final.exists() and not args.rebuild:
            print(f"── {name}: уже собран, пропускаю")
            results.append((name, "пропущен", 0.0))
            continue

        print(f"\n── {name}: собираю")
        started = time.perf_counter()
        command = [sys.executable, str(ROOT / "build.py"), str(path),
                   "--out", args.out]
        # nice — чтобы дневной прогон не отбирал процессор у пользователя;
        # caffeinate — чтобы ночной не оборвался, когда машина уснёт
        if args.nice:
            command = ["nice", "-n", str(args.nice)] + command
        if args.awake:
            command = ["caffeinate", "-i"] + command
        proc = subprocess.run(command, cwd=ROOT)
        spent = time.perf_counter() - started
        results.append((name, "готов" if proc.returncode == 0 else "БРАК", spent))

    print("\n" + "─" * 52)
    for name, status, spent in results:
        line = f"  {name:<26} {status}"
        if spent:
            line += f"   {spent / 60:.0f} мин"
        print(line)
    failed = sum(1 for _, status, _ in results if status == "БРАК")
    print(f"  итого: {len(results)} эпизод(ов), не прошло приёмку {failed}")
    print("─" * 52)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
