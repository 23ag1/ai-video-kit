#!/usr/bin/env python3
"""Проверка синтезированной реплики: что не так и стоит ли переговорить.

Живёт рядом с f5_synth.py и работает в его окружении (.venv-tts): нужны numpy
и mlx_whisper. Задача — поймать брак сразу после генерации, чтобы кусок
переговорить, а не отдавать зрителю.

Почему проверок несколько. Модель диффузионная, каждый прогон свой, и портится
она по-разному: то оборвёт слово, то пропустит, то повторит, то зависнет на
середине, то закончит утверждение вопросительной интонацией. Одним измерением
это не поймать, поэтому здесь три слоя:

  по волне       громкость, обрезка краёв, перегруз, дыры, темп
  распознаванием пропущенные, лишние и переврaнные слова
  по тону        восходящая интонация там, где фраза должна закрываться

Ударение сюда не входит: на слух его не измеришь надёжно, оно проверяется
раньше — по словарям ruaccent, см. stress_risk() в f5_synth.py.
"""

from __future__ import annotations

import difflib
import re

import numpy as np

# --- пороги -----------------------------------------------------------------
SILENCE_DBFS = -50.0      # тише — считаем, что генерация пустая
CLIP_RATIO = 0.0005       # доля сэмплов на потолке
HEAD_WINDOW = 0.025       # начало фразы
HEAD_LIMIT_DB = -26.0     # громче — первый звук срезан
TAIL_WINDOW = 0.030
TAIL_LIMIT_DB = -30.0     # громче — оборвано или добавлен призвук
GAP_LIMIT = 0.85          # тишина внутри фразы длиннее — модель зависла
TEMPO_RANGE = (1.5, 4.6)  # слов в секунду
SIMILARITY_MIN = 0.88     # совпадение распознанного с исходным. Порог высокий
                          # намеренно: подмена окончания даёт 0.85, и при более
                          # низком пороге она проходила бы как ошибка ASR
# Абсолютное расхождение с образцом ничего не говорит: у всех кусков оно
# примерно одинаковое и заметное. Смысл имеет ВЫБРОС относительно остальных
# кусков эпизода — это и есть кусок, где голос поехал.
TIMBRE_SIGMAS = 4.0
RISE_LIMIT = 0.06         # наклон тона в конце: выше — фраза «поехала» вверх

HANGING = (":", ",", "—", "-", ";")   # после них тон и должен висеть
VOWELS = "аеёиоуыэюя"


def _db(value: float, reference: float) -> float:
    return 20 * float(np.log10(value / (reference or 1.0) + 1e-9))


# Распознавание пишет числа цифрами: «сорок первой» слышит как «41»,
# «девяносто седьмого» как «97-го». Без приведения к общему виду числительные
# выглядят как пропавшие слова — а в этом жанре даты и числа в каждой реплике.
NUMERALS: tuple[tuple[str, int], ...] = tuple(sorted((
    ("шестьдесят", 60), ("семьдесят", 70), ("восемьдесят", 80), ("девяност", 90),
    ("пятьдесят", 50), ("сорок", 40), ("тридцат", 30), ("двадцат", 20),
    ("одиннадцат", 11), ("двенадцат", 12), ("тринадцат", 13), ("четырнадцат", 14),
    ("пятнадцат", 15), ("шестнадцат", 16), ("семнадцат", 17), ("восемнадцат", 18),
    ("девятнадцат", 19), ("десят", 10),
    ("двест", 200), ("трист", 300), ("четырест", 400), ("пятьсот", 500),
    ("шестьсот", 600), ("семьсот", 700), ("восемьсот", 800), ("девятьсот", 900),
    ("тысяч", 1000), ("ст", 100),
    ("перв", 1), ("втор", 2), ("трет", 3), ("четверт", 4), ("пят", 5),
    ("шест", 6), ("седьм", 7), ("восьм", 8), ("девят", 9),
    ("один", 1), ("одн", 1), ("два", 2), ("две", 2), ("три", 3),
    ("четыр", 4), ("пять", 5), ("шесть", 6), ("семь", 7), ("восемь", 8),
    ("девять", 9),
), key=lambda item: -len(item[0])))


def _numeral(word: str) -> int | None:
    for stem, value in NUMERALS:
        if word.startswith(stem):
            return value
    return None


def _fold_numbers(words: list[str]) -> list[str]:
    """Соседние числительные складывает в одно число: «сорок первой» -> «41».

    Складывать можно только по убыванию разряда — так устроены русские
    числительные. Иначе «первые сорок минут» превращается в 41, и проверка
    считает это расхождением с распознаванием, хотя всё верно.
    """
    out: list[str] = []
    total, last = 0, None

    def flush() -> None:
        nonlocal total, last
        if last is not None:
            out.append(str(total))
        total, last = 0, None

    for word in words:
        value = int(word) if word.isdigit() else _numeral(word)
        if value is None:
            flush()
            out.append(word)
        elif last is None or value < last:
            total, last = total + value, value
        else:
            flush()
            total, last = value, value
    flush()
    return out


def normalize(text: str) -> list[str]:
    """Текст к виду, в котором его можно сравнивать с распознаванием."""
    body = text.replace("+", "").replace("ё", "е").lower()
    body = re.sub(r"(\d)[-–][а-я]+", r"\1", body)      # «97-го» -> «97»
    body = re.sub(r"[^а-я0-9\s]", " ", body)
    return _fold_numbers(body.split())


def _stems(words: list[str]) -> list[str]:
    """Слова до основы. Распознавание регулярно путает падеж и род
    («посуда» слышит как «посуды»), и это ошибка ASR, а не синтеза —
    сравнение по основам такие расхождения не считает браком."""
    return [w[:5] for w in words]


def similarity(expected: str, heard: str) -> float:
    a, b = normalize(expected), normalize(heard)
    if not a:
        return 1.0
    exact = difflib.SequenceMatcher(None, a, b).ratio()
    stem = difflib.SequenceMatcher(None, _stems(a), _stems(b)).ratio()
    # Совпадение основ засчитывается со скидкой, а не наравне: иначе подмена
    # окончания («выключай» -> «выключи») пройдёт как ошибка распознавания.
    # Ложная тревога стоит одной перегенерации, пропущенная ошибка — зрителю.
    return max(exact, 0.85 * stem)


def diff_words(expected: str, heard: str) -> str:
    """Короткое описание расхождения — что пропало, что появилось."""
    a, b = normalize(expected), normalize(heard)
    lost, added = [], []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b).get_opcodes():
        if tag in ("delete", "replace"):
            lost += a[i1:i2]
        if tag in ("insert", "replace"):
            added += b[j1:j2]
    bits = []
    if lost:
        bits.append("пропало: " + " ".join(lost[:4]))
    if added:
        bits.append("лишнее: " + " ".join(added[:4]))
    return "; ".join(bits) or "порядок слов"


def pitch_track(wav: np.ndarray, rate: int,
                low: int = 70, high: int = 320) -> np.ndarray:
    """Основной тон по автокорреляции. Без внешних зависимостей: нам нужна не
    точная частота, а направление её движения."""
    frame = int(0.04 * rate)
    hop = int(0.01 * rate)
    lo, hi = rate // high, rate // low
    out = []
    for start in range(0, max(0, len(wav) - frame), hop):
        chunk = wav[start:start + frame].astype(np.float64)
        chunk = chunk - chunk.mean()
        energy = np.sqrt((chunk ** 2).mean())
        if energy < 1e-3:
            out.append(0.0)
            continue
        corr = np.correlate(chunk, chunk, mode="full")[len(chunk) - 1:]
        window = corr[lo:hi]
        if len(window) == 0 or corr[0] <= 0:
            out.append(0.0)
            continue
        peak = int(np.argmax(window)) + lo
        out.append(rate / peak if window.max() / corr[0] > 0.3 else 0.0)
    return np.array(out)


def _slope(wav: np.ndarray, rate: int, seconds: float) -> float | None:
    tail = wav[-int(seconds * rate):]
    track = pitch_track(tail, rate)
    voiced = np.nonzero(track)[0]
    if len(voiced) < 6:
        return None
    slope = float(np.polyfit(voiced.astype(np.float64), np.log(track[voiced]), 1)[0])
    return slope * len(track)


def final_rise(wav: np.ndarray, rate: int) -> tuple[float, int] | None:
    """Наклон тона в конце фразы: (медиана, сколько окон согласны на подъём).

    Одно окно измерения ненадёжно: на пограничных фразах разброс по разным
    длинам хвоста доходит до 0.9 при пороге 0.06, и вердикт превращается в
    подбрасывание монеты — два прогона по одному файлу дают разные ответы.
    Поэтому меряем тремя окнами и требуем согласия большинства.
    """
    values = [v for v in (_slope(wav, rate, s) for s in (0.35, 0.45, 0.60))
              if v is not None]
    if len(values) < 2:
        return None
    return float(np.median(values)), sum(1 for v in values if v > RISE_LIMIT)


def silence_runs(wav: np.ndarray, rate: int, floor_db: float = -45.0) -> list[float]:
    frame = int(0.02 * rate)
    peak = float(np.abs(wav).max()) or 1.0
    quiet = [
        _db(float(np.sqrt((wav[i:i + frame] ** 2).mean())), peak) < floor_db
        for i in range(0, len(wav) - frame, frame)
    ]
    # Счётчик нельзя обнулять до проверки: именно из-за этого детектор дыр
    # молча не срабатывал ни разу — список пауз всегда оставался пустым.
    runs: list[float] = []
    count = 0
    for q in quiet:
        if q:
            count += 1
            continue
        if count:
            runs.append(count * 0.02)
        count = 0
    if count:
        runs.append(count * 0.02)
    return runs


def spectrum(wav: np.ndarray, rate: int, bands: int = 24) -> np.ndarray:
    """Грубый спектральный отпечаток голоса: средняя энергия по полосам.

    Нужен, чтобы поймать уход тембра — модель иногда «съезжает» с голоса
    образца на чужой. На слух это заметно сразу, а по тексту и уровню — нет.
    """
    frame = 1024
    step = 512
    acc = np.zeros(bands)
    count = 0
    edges = np.geomspace(80, min(7000, rate // 2 - 1), bands + 1)
    freqs = np.fft.rfftfreq(frame, 1 / rate)
    for start in range(0, max(0, len(wav) - frame), step):
        chunk = wav[start:start + frame]
        if np.sqrt((chunk ** 2).mean()) < 1e-3:
            continue
        mag = np.abs(np.fft.rfft(chunk * np.hanning(frame)))
        for i in range(bands):
            sel = (freqs >= edges[i]) & (freqs < edges[i + 1])
            acc[i] += float(mag[sel].mean()) if sel.any() else 0.0
        count += 1
    if not count:
        return acc
    acc /= count
    return np.log(acc + 1e-9)


def timbre_distance(a: np.ndarray, b: np.ndarray) -> float:
    """1 — полное несовпадение тембра, 0 — идентичный."""
    if not a.any() or not b.any():
        return 0.0
    a = a - a.mean()
    b = b - b.mean()
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return 1.0 - float(np.dot(a, b) / denom)


def timbre_outliers(prints: list[np.ndarray]) -> list[int]:
    """Индексы кусков, чей тембр выбивается из остальных.

    Порог считается по самим данным через медиану абсолютных отклонений:
    она устойчива к выбросам, в отличие от среднего и дисперсии, которые
    сам выброс и раздувает.
    """
    valid = [i for i, p in enumerate(prints) if p.any()]
    if len(valid) < 4:
        return []
    center = np.median(np.stack([prints[i] for i in valid]), axis=0)
    dist = np.array([timbre_distance(prints[i], center) for i in valid])
    med = float(np.median(dist))
    mad = float(np.median(np.abs(dist - med))) or 1e-6
    limit = med + TIMBRE_SIGMAS * 1.4826 * mad
    return [valid[k] for k, d in enumerate(dist) if d > limit]


def repeated(expected: str, heard: str) -> bool:
    """Модель иногда проговаривает текст дважды или зацикливает конец."""
    a, b = normalize(expected), normalize(heard)
    if not a or len(b) < len(a) * 1.5:
        return False
    half = len(b) // 2
    return difflib.SequenceMatcher(None, b[:half], b[half:]).ratio() > 0.6


def inspect(wav: np.ndarray, rate: int, text: str, heard: str | None = None) -> list[str]:
    """Возвращает список найденных проблем. Пустой список — кусок годен."""
    problems: list[str] = []
    if len(wav) == 0:
        return ["пустая генерация"]

    peak = float(np.abs(wav).max()) or 1.0
    rms = float(np.sqrt((wav ** 2).mean()))
    seconds = len(wav) / rate

    if _db(rms, 1.0) < SILENCE_DBFS:
        problems.append("тишина вместо речи")
    if float((np.abs(wav) >= 0.995).mean()) > CLIP_RATIO:
        problems.append("перегруз")

    head = wav[:int(HEAD_WINDOW * rate)]
    if _db(float(np.abs(head).mean()), peak) > HEAD_LIMIT_DB:
        problems.append("срезано начало")

    stripped = text.rstrip()
    tail = wav[-int(TAIL_WINDOW * rate):]
    if not stripped.endswith(HANGING):
        if _db(float(np.abs(tail).mean()), peak) > TAIL_LIMIT_DB:
            problems.append("оборван конец или призвук")

    inner = [r for r in silence_runs(wav, rate)[:-1] if r > GAP_LIMIT]
    if inner:
        problems.append(f"дыра внутри фразы {max(inner):.1f} c")

    words = len(normalize(text))
    if words >= 3:
        tempo = words / seconds
        if not TEMPO_RANGE[0] <= tempo <= TEMPO_RANGE[1]:
            problems.append(f"темп {tempo:.1f} слов/с")

    if heard is not None:
        if repeated(text, heard):
            problems.append("текст проговорен дважды")
        else:
            score = similarity(text, heard)
            if score < SIMILARITY_MIN:
                problems.append(f"текст не совпал ({score:.2f}): {diff_words(text, heard)}")



    if stripped.endswith((".", "!")):
        verdict = final_rise(wav, rate)
        if verdict is not None:
            median, agree = verdict
            if median > RISE_LIMIT and agree >= 2:
                problems.append("утверждение с восходящей интонацией")

    return problems
