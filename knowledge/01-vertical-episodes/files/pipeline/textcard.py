"""Текстовые карточки.

drawtext в ffmpeg отпадает по двум причинам: во-первых, бинарник из
homebrew собран без libfreetype и фильтра там просто нет; во-вторых, даже
там где он есть, кириллица в text= требует ручного экранирования кавычек,
двоеточий и процентов и регулярно ломается.

Поэтому карточка рисуется Pillow в PNG и дальше идёт по общему пути
image-кадра. Pillow уже стоит как зависимость mflux, новых требований нет.
"""

from __future__ import annotations

from pathlib import Path

from .manifest import Episode, Shot, resolve_font
from .shell import StepFailed


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.strip().splitlines() if line.strip()]


def render(ep: Episode, shot: Shot, out: Path) -> Path:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:  # pragma: no cover
        raise StepFailed("для текстовых карточек нужен Pillow (ставится вместе с mflux)") from exc

    style = ep.cfg["text_style"]
    size = int(style["fontsize"])
    spacing = int(style["line_spacing"])

    font = ImageFont.truetype(resolve_font(ep.cfg), size)
    image = Image.new("RGB", (ep.width, ep.height), style["background"])
    draw = ImageDraw.Draw(image)

    lines = _lines(shot.text)
    heights = [draw.textbbox((0, 0), line, font=font)[3] for line in lines]
    widths = [draw.textbbox((0, 0), line, font=font)[2] for line in lines]
    step = max(heights) + spacing
    block = step * len(lines) - spacing

    # Карточка с длинным текстом молча вылезает за кадр — на превью этого не
    # видно, а у зрителя обрезаны слова. Уменьшаем кегль, пока не влезет:
    # лучше мельче, чем за краем.
    margin = float(style.get("safe_margin", 0.86))
    limit_w, limit_h = ep.width * margin, ep.height * margin
    while (max(widths) > limit_w or block > limit_h) and size > 24:
        size = int(size * 0.94)
        font = ImageFont.truetype(resolve_font(ep.cfg), size)
        heights = [draw.textbbox((0, 0), line, font=font)[3] for line in lines]
        widths = [draw.textbbox((0, 0), line, font=font)[2] for line in lines]
        step = max(heights) + spacing
        block = step * len(lines) - spacing
    if size != int(style["fontsize"]):
        print(f"[qa  ] карточка {shot.n:02d}: кегль уменьшен "
              f"{int(style['fontsize'])} → {size}, иначе текст за кадром")

    top = (ep.height - block) / 2

    for i, line in enumerate(lines):
        draw.text(
            (ep.width / 2, top + i * step),
            line,
            font=font,
            fill=style["fontcolor"],
            anchor="ma",
        )

    out.parent.mkdir(parents=True, exist_ok=True)
    image.save(out)
    return out
