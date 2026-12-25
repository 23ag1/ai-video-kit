"""Рисунок -> чистая чёрная линия на прозрачном фоне с «ксероксным» краем.

    ~/ComfyUI/.venv/bin/python xerox.py in.png out.png [--thick 0] [--rough 0.12] [--thr 0.55]

--thick  утолщение линии в px (0 = как есть, 2-3 = маркер)
--rough  сила зерна бумаги перед порогом (рваный край)
--thr    порог яркости: всё темнее — линия
--wobble амплитуда дрожания линии в px (0 = нет, 4-8 = неуверенная рука)
--cell   размер «волны» дрожания в px (меньше = мельче тремор)
"""
import argparse

import numpy as np
from PIL import Image, ImageFilter


def wobble(gray, amp, cell, rng):
    """Плавно смещает пиксели низкочастотным шумом: прямые становятся кривоватыми."""
    w, h = gray.size
    gw, gh = max(2, w // cell), max(2, h // cell)
    def field():
        raw = rng.uniform(0, 255, (gh, gw)).astype(np.uint8)
        big = Image.fromarray(raw, "L").resize((w, h), Image.BICUBIC)
        return (np.asarray(big, dtype=np.float32) - 127.5) / 127.5 * amp
    dx, dy = field(), field()
    yy, xx = np.mgrid[0:h, 0:w]
    sx = np.clip(np.rint(xx + dx), 0, w - 1).astype(np.intp)
    sy = np.clip(np.rint(yy + dy), 0, h - 1).astype(np.intp)
    return Image.fromarray(np.asarray(gray)[sy, sx], "L")


def to_ink(path, thick, rough, thr, seed, amp=0.0, cell=60):
    gray = Image.open(path).convert("L")
    rng = np.random.default_rng(seed)
    if amp > 0:
        gray = wobble(gray, amp, cell, rng)
    if thick > 0:
        gray = gray.filter(ImageFilter.MinFilter(thick * 2 + 1))
    gray = gray.filter(ImageFilter.GaussianBlur(1.0))
    g = np.asarray(gray, dtype=np.float32) / 255.0
    raw = np.clip(128 + rng.normal(0.0, 40.0, g.shape), 0, 255).astype(np.uint8)
    blurred = Image.fromarray(raw, "L").filter(ImageFilter.GaussianBlur(0.8))
    noise = (np.asarray(blurred, dtype=np.float32) - 128.0) / 40.0
    ink = (g + noise * rough) < thr
    alpha = (ink * 255).astype(np.uint8)
    rgba = np.zeros((*g.shape, 4), dtype=np.uint8)
    rgba[..., 3] = alpha
    return Image.fromarray(rgba, "RGBA")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--thick", type=int, default=0)
    ap.add_argument("--rough", type=float, default=0.12)
    ap.add_argument("--thr", type=float, default=0.55)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--wobble", type=float, default=0.0)
    ap.add_argument("--cell", type=int, default=60)
    a = ap.parse_args()
    try:
        to_ink(a.src, a.thick, a.rough, a.thr, a.seed, a.wobble, a.cell).save(a.dst)
    except (OSError, ValueError) as e:
        raise SystemExit(f"xerox: не удалось обработать {a.src}: {e}")


if __name__ == "__main__":
    main()
