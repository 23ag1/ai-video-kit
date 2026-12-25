"""Просодия закадрового текста: паузы, логические акценты, ударения.

Зачем это в коде, а не в манифесте. Размечать каждую реплику руками — значит
каждый раз заново решать, сколько миллисекунд ставить после запятой, и каждый
раз ошибаться. Здесь правила заданы один раз, а в JSON остаётся читаемый текст
с несколькими пометками.

Разметка в тексте реплики:

    обычная пунктуация  паузы расставляются сами
    |                   короткая пауза там, где её не подсказывает пунктуация
    ||                  длинная пауза
    _слово_             логический акцент: то самое новое, ради чего фраза
    *фраза*             произнести медленнее, для веса

Про акцент. Логическое ударение — это выделение ОДНОГО слова, на котором новая
информация, а не замедление всего предложения: от замедления речь просто тянется.
Поэтому основной инструмент здесь `_слово_` (подъём тона), а `*фраза*` идёт
редко и только там, где нужна тяжесть.

Про паузы. Они стоят на границах синтаксических групп, а не между словами одной
группы: «Валин брат Костя» — одна именная группа, пауза внутри неё разваливает
фразу. Автоматика поэтому опирается только на пунктуацию, а всё остальное
ставится вручную знаком `|`. Наблюдаемая норма закадрового чтения: рабочий
диапазон 0.2–0.6 с, паузы длиннее секунды — только на границах предложений.

Про ударения. `prepare_text_input` у silero возвращает текст без единого знака
ударения: словаря внутри нет, модель угадывает сама и для обычных слов угадывает
верно. Знак `+` полностью перебивает её решение, поэтому словарь `stress` должен
содержать только слова, где она действительно ошибается: омографы, редкие формы,
имена. Помечать всё подряд вредно.

Грамматика SSML снята с самой модели:
    break    time="Nms" | strength=x_weak|weak|medium|strong|x-strong
                                   (25 | 75 | 150 | 300 | 1000 мс)
    prosody  rate=x-slow|slow|medium|fast|x-fast  (0.5 … 1.5)
             pitch=x-low|low|medium|high|x-high   (0.6 … 1.4)
"""

from __future__ import annotations

import re

# знак препинания -> пауза после него, мс
DEFAULT_BREAKS = {
    ",": 110,
    ";": 240,
    ":": 240,
    "—": 220,
    "–": 220,
    ".": 430,
    "!": 430,
    "?": 430,
    "…": 650,
}

DEFAULT_RULES = {
    "breaks": DEFAULT_BREAKS,
    "paragraph": 700,        # пустая строка в тексте
    "pause_short": 240,      # знак |
    "pause_long": 560,       # знак ||
    # логический акцент внутри фразы — подъём тона (интонация незавершённости),
    # в конце повествовательного предложения — понижение (интонация
    # завершённости). Подъём в конце утверждения звучит как вопрос.
    "accent_pitch": "high",
    "accent_final_pitch": "low",
    "accent_rate": None,
    "emphasis_rate": "slow",  # что делает *фраза*
    "emphasis_pitch": None,
    # запятая перед этими словами орфографическая, а не интонационная:
    # в речи придаточное прирастает к главному без паузы
    "no_pause_before": [
        "что", "чтобы", "кто", "кого", "кому", "кем",
        "который", "которая", "которое", "которые", "которого", "которых",
        "чей", "чья", "чьи", "где", "куда", "откуда", "как",
    ],
}

WORD = re.compile(r"[А-Яа-яЁё]+")
EMPHASIS = re.compile(r"\*(.+?)\*", re.DOTALL)
ACCENT = re.compile(r"_([^_\n]+?)_")
RUN_OF_BREAKS = re.compile(r'(?:<break time="\d+ms"/>\s*){2,}')
TRAILING = re.compile(r'(?:\s*<break time="\d+ms"/>)+(?=(?:\s*</prosody>)*\s*$)')


def _tag(inner: str, rate: str | None, pitch: str | None) -> str:
    attrs = "".join(
        f' {name}="{value}"'
        for name, value in (("rate", rate), ("pitch", pitch))
        if value
    )
    return f"<prosody{attrs}>{inner}</prosody>" if attrs else inner


def _apply_stress(text: str, stress: dict[str, str]) -> str:
    """Расставляет `+` по словарю. Только целые слова, регистр сохраняется."""
    if not stress:
        return text
    table = {k.lower().replace("+", ""): v for k, v in stress.items()}

    def repl(match: re.Match) -> str:
        marked = table.get(match.group(0).lower())
        if not marked:
            return match.group(0)
        if match.group(0)[0].isupper():
            marked = marked[0].upper() + marked[1:]
        return marked

    return WORD.sub(repl, text)


SENTENCE_TAIL = re.compile(r'^\s*[*)»"]*\s*[.!?…]')


def _apply_accents(text: str, cfg: dict) -> str:
    """Логический акцент. Направление тона зависит от места в предложении.

    Внутри фразы акцент — подъём (мысль продолжается), в конце
    повествовательного предложения — понижение (мысль закрыта). Подъём
    на последнем слове утверждения слышится как вопрос.
    """
    out: list[str] = []
    position = 0
    for match in ACCENT.finditer(text):
        out.append(text[position:match.start()])
        final = bool(SENTENCE_TAIL.match(text[match.end():]))
        pitch = cfg.get("accent_final_pitch") if final else cfg.get("accent_pitch")
        out.append(_tag(match.group(1), cfg.get("accent_rate"), pitch))
        position = match.end()
    out.append(text[position:])
    return "".join(out)


def _apply_pauses(text: str, short: int, long: int) -> str:
    """Знаки | и || — ручные паузы там, где пунктуация молчит."""
    text = re.sub(r"\s*\|\|\s*", f' <break time="{long}ms"/> ', text)
    return re.sub(r"\s*\|\s*", f' <break time="{short}ms"/> ', text)


def _insert_breaks(text: str, breaks: dict[str, int], skip: frozenset[str]) -> str:
    """Пауза после знака препинания. Внутри уже готовых тегов не трогает.

    Запятая перед придаточным (`кто`, `что`, `который`…) паузы не получает:
    она там орфографическая, в речи придаточное идёт слитно с главным.
    """
    parts = re.split(r"(<[^>]+>)", text)
    for i, part in enumerate(parts):
        if part.startswith("<"):
            continue
        for mark, ms in breaks.items():
            pattern = re.escape(mark)
            if mark == ",":
                pattern += r"(?!\s*(?:<[^>]+>\s*)?(?:" + "|".join(skip) + r")\b)"
            part = re.sub(pattern, f'{mark} <break time="{ms}ms"/>', part,
                          flags=re.IGNORECASE)
        parts[i] = part
    return "".join(parts).strip()


def _collapse_breaks(text: str) -> str:
    """Точка в конце абзаца даёт паузу дважды — за предложение и за абзац.
    Подряд идущие паузы схлопываем в одну, самую длинную."""
    def repl(match: re.Match) -> str:
        longest = max(int(v) for v in re.findall(r'time="(\d+)ms"', match.group(0)))
        return f'<break time="{longest}ms"/> '

    return RUN_OF_BREAKS.sub(repl, text)


VOWELS = "аеёиоуыэюя"
# короткие служебные слова, начинающиеся с гласной: именно на них речь слипается
HIATUS_WORDS = ("и", "а", "о", "у", "их", "им", "он", "она", "они", "его", "ему", "её")
HIATUS = re.compile(
    rf"(?<=[{VOWELS}])(\s+)(?=(?:{'|'.join(HIATUS_WORDS)})\b)",
    re.IGNORECASE,
)


def split_hiatus(text: str) -> list[str]:
    """Разрывает стык «гласная + короткое слово с гласной».

    Синтез читает такой стык одним словом: «слышали голоса и грохот» звучит
    как «голосай грохот», «спектакли и соседей» — как «спектаклии». Ставим на
    стыке границу куска, между кусками пойдёт очень короткая тишина — ровно
    так же этот стык разводит и живая речь.
    """
    parts = HIATUS.split(text)
    if len(parts) == 1:
        return [text.strip()]
    out = [parts[0]]
    for i in range(1, len(parts), 2):
        out.append(parts[i + 1] if i + 1 < len(parts) else "")
    return [p.strip() for p in out if p.strip()]


def segments(text: str, rules: dict | None = None) -> list[tuple[str, float]]:
    """Режет реплику по меткам пауз: [(кусок текста, пауза после, с), ...].

    Для движков, которые не понимают разметку: паузы им нельзя задать тегом,
    зато можно вставить настоящей тишиной между кусками. Так расстановка пауз
    из манифеста работает на любом движке, а не только на silero.
    """
    cfg = {**DEFAULT_RULES, **(rules or {})}
    short = int(cfg["pause_short"]) / 1000
    long = int(cfg["pause_long"]) / 1000
    paragraph = int(cfg.get("paragraph") or 0) / 1000

    out: list[tuple[str, float]] = []
    for block in re.split(r"\n\s*\n", text.strip()):
        parts = re.split(r"(\|\|?)", block.replace("\n", " "))
        chunks = [(parts[i], parts[i + 1] if i + 1 < len(parts) else "")
                  for i in range(0, len(parts), 2)]
        for body, mark in chunks:
            body = plain(body)
            if not body:
                continue
            out.append((body, long if mark == "||" else short if mark == "|" else 0.0))
        if out:
            out[-1] = (out[-1][0], paragraph)
    if out:
        out[-1] = (out[-1][0], 0.0)
    return _merge_short(out, int(cfg.get("min_words", 4)))


def _merge_short(pieces: list[tuple[str, float]], min_words: int) -> list[tuple[str, float]]:
    """Приклеивает короткие огрызки к следующему куску.

    Синтез оценивает длительность по отношению длины текста к образцу, и на
    фрагменте в два-три слова промахивается сильнее всего: то обрывает, то
    разгоняет, то добивает придуманным звуком. Целая фраза для него — рабочий
    случай, огрызок — нет. Пауза огрызка при склейке пропадает: рвать фразу
    ради неё дороже, чем её потерять.
    """
    out: list[tuple[str, float]] = []
    carry = ""
    for text, pause in pieces:
        body = f"{carry} {text}".strip() if carry else text
        carry = ""
        if len(body.split()) < min_words and pause > 0:
            carry = body
            continue
        out.append((body, pause))
    if carry:
        if out:
            out[-1] = (f"{out[-1][0]} {carry}".strip(), out[-1][1])
        else:
            out.append((carry, 0.0))
    # последний кусок тоже не должен быть огрызком: на двух словах синтез
    # ошибается чаще всего — обрывает, подменяет слово или выдаёт кашу
    if len(out) > 1 and len(out[-1][0].split()) < min_words:
        tail_text, _ = out.pop()
        out[-1] = (f"{out[-1][0]} {tail_text}".strip(), 0.0)
    return out


def plain(text: str) -> str:
    """Текст без служебных знаков разметки.

    Для движков, которые интонацию берут не из тегов, а из образца голоса:
    им нужна чистая реплика, а `_`, `*` и `|` они прочитают как символы.
    """
    body = re.sub(r"\s*\|\|?\s*", " ", text)
    body = ACCENT.sub(r"\1", body)
    body = EMPHASIS.sub(r"\1", body)
    return re.sub(r"\s+", " ", body).strip()


def to_ssml(text: str, rules: dict | None = None, stress: dict | None = None) -> str:
    cfg = {**DEFAULT_RULES, **(rules or {})}
    breaks = {**DEFAULT_BREAKS, **(cfg.get("breaks") or {})}
    skip = frozenset(w.lower() for w in (cfg.get("no_pause_before") or ()))

    body = text.strip()
    if body.startswith("<speak"):
        return body  # готовая разметка из манифеста идёт как есть

    body = _apply_stress(body, stress or {})
    body = _apply_accents(body, cfg)
    body = EMPHASIS.sub(
        lambda m: _tag(m.group(1), cfg.get("emphasis_rate"), cfg.get("emphasis_pitch")),
        body,
    )
    body = _apply_pauses(body, int(cfg["pause_short"]), int(cfg["pause_long"]))

    paragraph = int(cfg.get("paragraph") or 0)
    chunks = [c.strip() for c in re.split(r"\n\s*\n", body) if c.strip()]
    joiner = f' <break time="{paragraph}ms"/> ' if paragraph else " "
    body = joiner.join(_insert_breaks(c.replace("\n", " "), breaks, skip) for c in chunks)

    body = TRAILING.sub("", _collapse_breaks(body)).strip()
    return f"<speak>{body}</speak>"
