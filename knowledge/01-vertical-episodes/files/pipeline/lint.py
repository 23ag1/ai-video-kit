"""Проверка сценария до генерации: поймать то, что заведомо сломается.

Смысл. Приёмка ловит брак после того, как он произошёл, и каждая находка
стоит перегенерации: кадр — полторы минуты, кусок озвучки — десять секунд.
Здесь те же самые дефекты ловятся по тексту манифеста за секунду, ещё до
того, как что-то посчиталось.

Все правила выведены из уже случившихся поломок, а не придуманы наперёд.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .prosody import HIATUS, plain, segments

# --- промпты ----------------------------------------------------------------

# Слова, после которых модель дорисовывает людей, а следом лицо. Проверено:
# «crowded table, blurred seated figures» дал лицо в кадре при том, что в
# style_suffix стояло «no people's faces».
PEOPLE_WORDS = (
    "crowd", "crowded", "guests", "figures", "people", "person", "portrait",
    "face", "faces", "man ", "woman ", "men ", "women ", "child ", "children",
    "silhouette", "passersby", "party", "audience", "spectators",
)

# Слова, после которых модель рисует читаемую надпись, и та выходит
# бессмыслицей вида «Tomas incertiat chamVonic».
TEXT_WORDS = (
    "document", "documents", "sign", "signs", "poster", "label", "labels",
    "newspaper", "book", "letter", "note", "notes", "banner", "plaque",
    "receipt", "certificate", "passport", "form", "headline", "inscription",
)

# Оговорки, которыми промпт защищается от людей в кадре
GUARDS = ("nobody", "no people", "no one", "deserted", "empty", "no figures",
          "no faces", "no bodies", "no hands")

# --- текст диктора ----------------------------------------------------------

# Повтор предлога в перечислении синтез проглатывает: «про кладку, про
# рубильник» прочиталось как «прорубильник». Ловим заранее — переписать
# перечисление дешевле, чем ловить это приёмкой после пяти перегенераций.
# От трёх букв: повтор «в» и «с» в русском обычное дело и склейки не даёт.
REPEATED_SHORT = re.compile(
    r"\b([а-яё]{3,4})\b[^.!?]{2,30}?\b\1\b", re.IGNORECASE)

MAX_WORDS_PER_PIECE = 18
MIN_WORDS_PER_PIECE = 5    # на более коротком куске синтез разгоняется
SPEECH_RATE = 2.6      # слов в секунду у подкастера на скорости 0.95


@dataclass(frozen=True)
class Issue:
    where: str
    kind: str
    detail: str
    hard: bool = False

    def __str__(self) -> str:
        mark = "СТОП " if self.hard else "прим."
        return f"  {mark} [{self.where}] {self.kind}: {self.detail}"


def _prompt_issues(shot) -> list[Issue]:
    out: list[Issue] = []
    prompt = shot.prompt.lower()
    where = f"кадр {shot.n:02d}"

    guarded = any(g in prompt for g in GUARDS)
    for word in PEOPLE_WORDS:
        if word in prompt and not guarded:
            out.append(Issue(
                where, "промпт зовёт людей",
                f"«{word.strip()}» без оговорки вроде nobody / deserted — "
                "модель дорисует человека, а следом лицо",
                hard=True,
            ))
            break

    for word in TEXT_WORDS:
        if re.search(rf"\b{word}\b", prompt):
            out.append(Issue(
                where, "промпт зовёт надпись",
                f"«{word}» — текст выйдет бессмыслицей. Просить обратной "
                "стороной: face down, blank reverse side, no writing",
                hard=True,
            ))
            break

    return out


def _vo_issues(shot, stress: dict) -> list[Issue]:
    out: list[Issue] = []
    where = f"кадр {shot.n:02d}"
    body = plain(shot.vo)
    if not body:
        return out

    for match in HIATUS.finditer(body):
        around = body[max(0, match.start() - 20):match.end() + 12].strip()
        out.append(Issue(
            where, "стык гласных",
            f"«…{around}…» — синтез слепит слова в одно",
        ))

    for text, _ in segments(shot.vo):
        count = len(text.split())
        if count < MIN_WORDS_PER_PIECE:
            out.append(Issue(
                where, "короткий кусок",
                f"«{text}» — {count} слов(а), синтез на таких разгоняется; "
                "приклей к соседней фразе",
            ))
        match = REPEATED_SHORT.search(text)
        if match:
            out.append(Issue(
                where, "повтор служебного слова",
                f"«{match.group(0)[:40]}» — синтез склеит повтор в одно слово",
            ))
        if count > MAX_WORDS_PER_PIECE:
            out.append(Issue(
                where, "длинный кусок",
                f"{count} слов подряд — синтез на таких сбивается, разбей паузой",
            ))

    known = {k.lower() for k in stress}
    # Заглавная буква — признак имени только в СЕРЕДИНЕ предложения: в начале
    # с заглавной пишется любое слово, и без этой оговорки правило помечает
    # пол-эпизода.
    for match in re.finditer(r"[А-ЯЁ][а-яё]{2,}", body):
        before = body[:match.start()].rstrip()
        if not before or before[-1] in ".!?…":
            continue
        word = match.group(0)
        if word.lower() not in known:
            out.append(Issue(
                where, "имя без ударения",
                f"«{word}» — ударение будет выведено по общим правилам, "
                "добавь в assets/stress.json",
            ))
    return out


def check_episode(ep) -> list[Issue]:
    """Все правила разом. hard=True — то, что почти наверняка сломается."""
    issues: list[Issue] = []
    stress = ep.cfg["tts"].get("stress") or {}

    for shot in ep.shots:
        if shot.type == "image":
            issues += _prompt_issues(shot)
        if shot.vo.strip():
            issues += _vo_issues(shot, stress)

    spoken = sum(len(plain(s.vo).split()) for s in ep.shots if s.vo.strip())
    silent = sum(s.dur for s in ep.shots if not s.vo.strip())
    estimate = spoken / SPEECH_RATE + silent
    issues.append(Issue(
        "эпизод", "оценка длительности",
        f"~{estimate:.0f} c ({spoken} слов озвучки + {silent:.0f} c карточек)",
    ))
    return issues
