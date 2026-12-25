#!/usr/bin/env python3
"""Сводка по каталогу: что сделано, во что обошлось, где брак.

    python tools/report.py              # общая картина
    python tools/report.py --builds     # каждая сборка отдельно
    python tools/report.py --csv out.csv

Бюджет считается в том, что реально тратится: минуты машины и попытки
перегенерации. Деньги в этом конвейере не тратятся вовсе.
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "catalog.db"


def _rows(conn: sqlite3.Connection, query: str, *args) -> list[sqlite3.Row]:
    conn.row_factory = sqlite3.Row
    return list(conn.execute(query, args))


def overview(conn: sqlite3.Connection) -> None:
    episodes = _rows(conn, """
        SELECT e.id, e.title, e.series, e.part, e.words, e.images,
               b.status, b.seconds_total, b.duration_sec, b.size_bytes,
               b.image_retries, b.tts_retries, b.loudness_lufs, b.defects
        FROM episodes e
        LEFT JOIN builds b ON b.id = (
            SELECT id FROM builds WHERE episode_id = e.id ORDER BY id DESC LIMIT 1
        )
        ORDER BY e.series, e.part
    """)
    if not episodes:
        print("каталог пуст")
        return

    print(f"{'эпизод':<22}{'ч.':<4}{'слов':>5}{'кадр':>5}{'статус':>10}"
          f"{'длина':>8}{'сборка':>9}{'повторы':>9}")
    print("─" * 74)
    series = None
    for row in episodes:
        if row["series"] != series:
            series = row["series"]
            print(f"  арка «{series}»")
        retries = (row["image_retries"] or 0) + (row["tts_retries"] or 0)
        built = f"{row['seconds_total'] / 60:.0f} мин" if row["seconds_total"] else "—"
        length = f"{row['duration_sec']:.0f} c" if row["duration_sec"] else "—"
        print(f"    {row['id']:<18}{row['part'] or '':<4}{row['words'] or 0:>5}"
              f"{row['images'] or 0:>5}{row['status'] or 'не собран':>10}"
              f"{length:>8}{built:>9}{retries:>9}")

    totals = _rows(conn, """
        SELECT count(*) AS builds,
               sum(seconds_total) AS seconds,
               sum(image_retries) AS image_retries,
               sum(tts_retries) AS tts_retries,
               sum(images_made) AS images,
               sum(tts_pieces) AS pieces
        FROM builds
    """)[0]
    print("─" * 74)
    print(f"  историй {len(episodes)}, сборок {totals['builds'] or 0}, "
          f"машинного времени {(totals['seconds'] or 0) / 3600:.1f} ч")
    made = totals["images"] or 0
    retried = totals["image_retries"] or 0
    if made:
        print(f"  кадров сгенерировано {made}, из них перегенераций "
              f"{retried} ({retried / made:.0%})")
    pieces = totals["pieces"] or 0
    if pieces:
        print(f"  кусков озвучки {pieces}, перегенераций "
              f"{totals['tts_retries'] or 0}")

    blocked = _rows(conn, """
        SELECT episode_id, defects FROM builds
        WHERE status != 'ok' ORDER BY id DESC LIMIT 6
    """)
    if blocked:
        print("\n  что не прошло приёмку:")
        for row in blocked:
            for item in json.loads(row["defects"] or "[]")[:2]:
                print(f"    {row['episode_id']}: {item}")


def builds(conn: sqlite3.Connection) -> None:
    rows = _rows(conn, """
        SELECT episode_id, started_at, status, seconds_total, seconds_images,
               seconds_tts, seconds_montage, image_retries, tts_retries
        FROM builds ORDER BY id DESC LIMIT 30
    """)
    print(f"{'когда':<18}{'эпизод':<22}{'статус':<9}"
          f"{'всего':>7}{'кадры':>7}{'голос':>7}{'монтаж':>8}")
    print("─" * 78)
    for row in rows:
        print(f"{row['started_at'][:16]:<18}{row['episode_id']:<22}"
              f"{row['status']:<9}"
              f"{(row['seconds_total'] or 0) / 60:>6.0f}м"
              f"{(row['seconds_images'] or 0) / 60:>6.0f}м"
              f"{(row['seconds_tts'] or 0) / 60:>6.0f}м"
              f"{(row['seconds_montage'] or 0) / 60:>7.0f}м")


def export(conn: sqlite3.Connection, path: Path) -> None:
    """Выгрузка для анализа: признаки эпизода рядом с бюджетом сборки.

    Сюда же потом лягут просмотры и досмотр — тогда станет видно, какие
    признаки с ними связаны.
    """
    rows = _rows(conn, """
        SELECT e.id, e.title, e.series, e.part, e.words, e.shots, e.images,
               e.premise, b.status, b.duration_sec, b.size_bytes,
               b.loudness_lufs, b.seconds_total, b.image_retries, b.tts_retries,
               r.views, r.likes, r.comments, r.retention
        FROM episodes e
        LEFT JOIN builds b ON b.id = (
            SELECT id FROM builds WHERE episode_id = e.id ORDER BY id DESC LIMIT 1)
        LEFT JOIN results r ON r.episode_id = e.id
        ORDER BY e.series, e.part
    """)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(rows[0].keys() if rows else [])
        for row in rows:
            writer.writerow(list(row))
    print(f"выгружено {len(rows)} строк в {path}")


def main() -> int:
    parser = argparse.ArgumentParser(prog="report.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--builds", action="store_true", help="каждая сборка отдельно")
    parser.add_argument("--csv", type=Path, help="выгрузить для анализа")
    args = parser.parse_args()

    if not DB.exists():
        print(f"каталога нет: {DB}")
        return 1

    with closing(sqlite3.connect(DB)) as conn:
        if args.csv:
            export(conn, args.csv)
        elif args.builds:
            builds(conn)
        else:
            overview(conn)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
