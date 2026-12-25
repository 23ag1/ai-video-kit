"""Проверка кадров: лица, текст, битая картинка.

Главное правило формата — лиц в кадре нет никогда. Проверять это глазами по
контрольному листу нельзя: конвейер рассчитан на десятки эпизодов и должен
работать без человека. Здесь эта проверка автоматическая.

Детектор — системный Vision из macOS через pyobjc. Он точнее каскадов OpenCV,
не требует скачивания моделей и работает на любом Mac. Заодно им же ловится
текст в кадре: модели любят дорисовывать вывески и подписи, а в этом формате
их быть не должно.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# доля кадра, ниже которой находка считается шумом детектора
MIN_FACE_AREA = 0.0008
MIN_TEXT_CONFIDENCE = 0.45
# сколько символов подряд считаем настоящей надписью, а не артефактом текстуры
MIN_TEXT_LENGTH = 4


@dataclass(frozen=True)
class Finding:
    kind: str
    detail: str

    def __str__(self) -> str:
        return f"{self.kind}: {self.detail}"


def _cg_image(path: Path):
    import Quartz
    from Foundation import NSURL

    source = Quartz.CGImageSourceCreateWithURL(
        NSURL.fileURLWithPath_(str(path)), None
    )
    if source is None:
        raise ValueError(f"не смог открыть картинку: {path}")
    return Quartz.CGImageSourceCreateImageAtIndex(source, 0, None)


def _run(image, request) -> list:
    import Vision

    handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(
        image, None
    )
    handler.performRequests_error_([request], None)
    return list(request.results() or [])


def find_faces(path: Path) -> list[Finding]:
    """Лица в кадре. Находки меньше MIN_FACE_AREA отбрасываются: на зернистой
    картинке детектор изредка принимает пятно за лицо."""
    import Vision

    image = _cg_image(path)
    request = Vision.VNDetectFaceRectanglesRequest.alloc().init()
    out: list[Finding] = []
    for face in _run(image, request):
        box = face.boundingBox()
        area = box.size.width * box.size.height
        if area < MIN_FACE_AREA:
            continue
        out.append(Finding(
            "лицо",
            f"{area * 100:.1f}% кадра, "
            f"позиция {box.origin.x:.2f}/{box.origin.y:.2f}",
        ))
    return out


# Немного коротких надписей — норма: цифры на циферблате, номер дома, номер
# квартиры. А вот простыня текста означает, что модель нарисовала фальшивый
# документ или вывеску: буквы складываются в бессмыслицу вроде
# «Tomas incertiat chamVonic», и это выдаёт генерацию с головой.
TEXT_BLOCKS_LIMIT = 3
TEXT_CHARS_LIMIT = 30


def text_verdict(path: Path) -> tuple[list[Finding], list[Finding]]:
    """Делит надписи на блокирующие и просто заметные.

    Возвращает (блокирующие, к сведению).
    """
    found = find_text(path)
    total = sum(len(f.detail) for f in found)
    if len(found) >= TEXT_BLOCKS_LIMIT or total >= TEXT_CHARS_LIMIT:
        sample = "; ".join(f.detail for f in found[:3])
        return ([Finding("нечитаемая надпись",
                         f"{len(found)} блок(ов) текста в кадре: {sample}")],
                [])
    return ([], found)


def find_text(path: Path) -> list[Finding]:
    """Надписи в кадре: вывески, подписи, водяные знаки."""
    import Vision

    image = _cg_image(path)
    request = Vision.VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
    out: list[Finding] = []
    for block in _run(image, request):
        best = block.topCandidates_(1)
        if not best:
            continue
        candidate = best[0]
        text = str(candidate.string()).strip()
        if (len(text) < MIN_TEXT_LENGTH
                or candidate.confidence() < MIN_TEXT_CONFIDENCE):
            continue
        out.append(Finding("текст в кадре", f"«{text[:40]}»"))
    return out


def find_broken(path: Path) -> list[Finding]:
    """Битая картинка: почти чёрная, почти белая или однотонная заливка."""
    from PIL import Image, ImageStat

    with Image.open(path) as image:
        stat = ImageStat.Stat(image.convert("L"))
    mean, spread = stat.mean[0], stat.stddev[0]

    out: list[Finding] = []
    if mean < 8:
        out.append(Finding("пустой кадр", f"средняя яркость {mean:.0f} из 255"))
    elif mean > 247:
        out.append(Finding("пересвет", f"средняя яркость {mean:.0f} из 255"))
    if spread < 6:
        out.append(Finding("однотонная заливка", f"разброс яркости {spread:.1f}"))
    return out


def inspect(path: Path, *, faces: bool = True, text: bool = True) -> list[Finding]:
    """Все проверки кадра разом."""
    found = find_broken(path)
    if faces:
        found += find_faces(path)
    if text:
        found += find_text(path)
    return found


# --- похожесть кадров --------------------------------------------------------

HASH_SIDE = 12          # кадр ужимается до 12x12 — этого хватает на композицию
SIMILAR_LIMIT = 0.90    # доля совпавших бит, выше которой кадры «одинаковые»


def fingerprint(path: Path) -> int:
    """Отпечаток композиции: кадр в оттенках серого, ужатый до сетки, каждая
    клетка — светлее среднего или темнее. Устойчив к зерну и грейду."""
    from PIL import Image

    with Image.open(path) as image:
        small = image.convert("L").resize((HASH_SIDE, HASH_SIDE))
    pixels = list(small.getdata())
    average = sum(pixels) / len(pixels)
    bits = 0
    for i, value in enumerate(pixels):
        if value > average:
            bits |= 1 << i
    return bits


def similarity(a: int, b: int) -> float:
    same = HASH_SIDE * HASH_SIDE - bin(a ^ b).count("1")
    return same / (HASH_SIDE * HASH_SIDE)


def find_similar(paths: list[Path]) -> list[tuple[Path, Path, float]]:
    """Пары слишком похожих кадров.

    Два почти одинаковых кадра подряд читаются как ошибка монтажа, а
    разбросанные по эпизоду — как бедность материала.
    """
    marks = [(p, fingerprint(p)) for p in paths]
    out = []
    for i, (path_a, hash_a) in enumerate(marks):
        for path_b, hash_b in marks[i + 1:]:
            score = similarity(hash_a, hash_b)
            if score >= SIMILAR_LIMIT:
                out.append((path_a, path_b, score))
    return out
