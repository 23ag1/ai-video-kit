"""Каталог историй и метрики сборок.

Зачем. Конвейер рассчитан на поток, а поток без учёта превращается в кашу:
повторяются сюжеты, непонятно, сколько стоила каждая история, и нечем
объяснить, почему одна зашла, а другая нет. Здесь всё это складывается в одну
базу, из которой потом соберётся панель.

Хранилище — SQLite из стандартной библиотеки: файл, который можно открыть чем
угодно, скопировать и положить в репозиторий. Никаких зависимостей.

Две таблицы:
  episodes — что за история: сюжет, герои, места, часть арки. Пишется один раз.
  builds   — каждая сборка: сколько заняла, сколько было попыток, что нашла
             приёмка. Пишется при каждом запуске, включая неудачный.

Бюджет здесь измеряется в том, что реально тратится: секунды и попытки.
"""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS episodes (
    id           TEXT PRIMARY KEY,
    title        TEXT,
    series       TEXT,              -- арка: истории из нескольких частей
    part         INTEGER,
    manifest     TEXT,
    seed         INTEGER,
    premise      TEXT,              -- завязка: первая карточка и первые реплики
    keywords     TEXT,              -- для проверки на повтор сюжета
    shots        INTEGER,
    images       INTEGER,
    words        INTEGER,
    created_at   TEXT
);

CREATE TABLE IF NOT EXISTS builds (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    episode_id    TEXT,
    started_at    TEXT,
    status        TEXT,             -- ok | blocked | error
    seconds_total REAL,
    seconds_images REAL,
    seconds_tts   REAL,
    seconds_montage REAL,
    images_made   INTEGER,          -- сколько кадров реально сгенерировано
    image_retries INTEGER,          -- перегенераций из-за брака
    tts_pieces    INTEGER,
    tts_retries   INTEGER,
    duration_sec  REAL,
    size_bytes    INTEGER,
    loudness_lufs REAL,
    defects       TEXT,             -- json: что не ушло за все попытки
    notes         TEXT              -- json: наблюдения приёмки
);

CREATE TABLE IF NOT EXISTS results (
    episode_id  TEXT,
    measured_at TEXT,
    platform    TEXT,
    views       INTEGER,
    likes       INTEGER,
    comments    INTEGER,
    retention   REAL                -- доля досмотра, если известна
);
"""

DB_NAME = "catalog.db"
STOP_WORDS = {
    "и", "в", "на", "с", "по", "за", "не", "он", "она", "они", "его", "её",
    "то", "что", "как", "но", "из", "от", "до", "у", "к", "о", "об", "для",
    "это", "был", "была", "было", "были", "часть", "вторая", "третья",
}


def _connect(base: Path) -> sqlite3.Connection:
    path = base / DB_NAME
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def keywords(ep) -> list[str]:
    """Ключевые слова истории — по ним ищется повтор сюжета."""
    import re

    from .prosody import plain

    text = " ".join([ep.title] + [plain(s.vo) for s in ep.shots if s.vo]
                    + [s.text for s in ep.shots if s.text])
    words = [w.lower() for w in re.findall(r"[А-Яа-яЁё]{4,}", text)]
    counts: dict[str, int] = {}
    for word in words:
        if word not in STOP_WORDS:
            counts[word] = counts.get(word, 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:18]
    return [w for w, _ in top]


def _series(ep) -> tuple[str, int]:
    """Арка и номер части выводятся из id вида ep03_olhovaya_p2."""
    import re

    match = re.match(r"ep\d+_(.+?)(?:_p(\d+))?$", ep.id)
    if not match:
        return ep.id, 1
    return match.group(1), int(match.group(2) or 1)


def register(base: Path, ep, manifest: Path) -> None:
    """Записывает историю в каталог. Повторный вызов обновляет запись."""
    from .prosody import plain

    series, part = _series(ep)
    premise = " ".join(
        [s.text.replace("\n", " ") for s in ep.shots if s.type == "text"][:1]
        + [plain(s.vo) for s in ep.shots if s.vo][:2]
    )
    words = sum(len(plain(s.vo).split()) for s in ep.shots if s.vo)

    with closing(_connect(base)) as conn, conn:
        conn.execute(
            """INSERT INTO episodes
               (id, title, series, part, manifest, seed, premise, keywords,
                shots, images, words, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET
                 title=excluded.title, series=excluded.series, part=excluded.part,
                 manifest=excluded.manifest, seed=excluded.seed,
                 premise=excluded.premise, keywords=excluded.keywords,
                 shots=excluded.shots, images=excluded.images, words=excluded.words""",
            (ep.id, ep.title, series, part, str(manifest), int(ep.cfg.get("seed", 0)),
             premise[:400], json.dumps(keywords(ep), ensure_ascii=False),
             len(ep.shots), sum(1 for s in ep.shots if s.type == "image"),
             words, _now()),
        )


def similar_stories(base: Path, ep, limit: int = 3) -> list[tuple[str, str, float]]:
    """Ищет уже записанные истории, похожие на эту.

    Сравнение по пересечению ключевых слов: для потока важно не повториться
    сюжетом, а не совпасть формулировкой.
    """
    mine = set(keywords(ep))
    if not mine:
        return []
    out: list[tuple[str, str, float]] = []
    with closing(_connect(base)) as conn:
        for row in conn.execute(
            "SELECT id, title, keywords FROM episodes WHERE id != ?", (ep.id,)
        ):
            other = set(json.loads(row[2] or "[]"))
            if not other:
                continue
            score = len(mine & other) / len(mine | other)
            if score >= 0.34:
                out.append((row[0], row[1], score))
    return sorted(out, key=lambda item: -item[2])[:limit]


def record_build(base: Path, episode_id: str, **fields) -> None:
    """Метрики одной сборки. Пишется и при удаче, и при отказе приёмки."""
    payload = {
        "episode_id": episode_id,
        "started_at": fields.pop("started_at", _now()),
        "status": fields.pop("status", "ok"),
    }
    for key in ("seconds_total", "seconds_images", "seconds_tts", "seconds_montage",
                "images_made", "image_retries", "tts_pieces", "tts_retries",
                "duration_sec", "size_bytes", "loudness_lufs"):
        payload[key] = fields.pop(key, None)
    payload["defects"] = json.dumps(fields.pop("defects", []), ensure_ascii=False)
    payload["notes"] = json.dumps(fields.pop("notes", []), ensure_ascii=False)

    columns = ", ".join(payload)
    marks = ", ".join("?" * len(payload))
    with closing(_connect(base)) as conn, conn:
        conn.execute(f"INSERT INTO builds ({columns}) VALUES ({marks})",
                     tuple(payload.values()))
