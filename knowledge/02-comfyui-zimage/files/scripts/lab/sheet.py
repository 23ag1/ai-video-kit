#!/usr/bin/env python3
"""Лист сравнения этапа: строки — варианты, колонки — сиды; плюс лист кропов лица.
  python lab/sheet.py lab1  →  ~/Desktop/Z-Image девушка/лаборатория/lab1_*.jpg"""
import os, sys
from glob import glob
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.expanduser("~/comfyui/output")
DEST = os.path.expanduser("~/Desktop/Z-Image девушка/лаборатория")


def font(size):
    for f in ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def main(phase):
    runs = {}
    for d in sorted(glob(f"{OUT}/{phase}/*_s*")):
        name, seed = os.path.basename(d).rsplit("_s", 1)
        files = sorted(glob(f"{d}/*.png"))
        if files:
            runs.setdefault(name, {})[seed] = files[-1]
    seeds = sorted({s for r in runs.values() for s in r})
    os.makedirs(DEST, exist_ok=True)
    first = next(iter(next(iter(runs.values())).values()))
    iw, ih = Image.open(first).size
    W, LBL = 480, 300
    H = int(W * ih / iw)
    face = tuple(float(v) for v in os.environ.get("FACE", ".25,.15,.75,.55").split(","))
    for kind, box in (("целиком", None), ("лицо", face)):
        if box:  # ячейка в пропорциях кропа, а не всего кадра
            H = int(W * (box[3] - box[1]) * ih / ((box[2] - box[0]) * iw))
        else:
            H = int(W * ih / iw)
        sheet = Image.new("RGB", (LBL + W * len(seeds), H * len(runs)), "black")
        dr, f = ImageDraw.Draw(sheet), font(26)
        for i, (name, by_seed) in enumerate(runs.items()):
            dr.text((12, i * H + 20), name.replace("_", "\n"), fill="white", font=f)
            for j, s in enumerate(seeds):
                if s not in by_seed:
                    continue
                im = Image.open(by_seed[s]).convert("RGB")
                if box:
                    w, h = im.size
                    im = im.crop((int(w * box[0]), int(h * box[1]), int(w * box[2]), int(h * box[3])))
                sheet.paste(im.resize((W, H)), (LBL + j * W, i * H))
        path = f"{DEST}/{phase}_{kind}.jpg"
        sheet.save(path, quality=88)
        print(path)


if __name__ == "__main__":
    main(sys.argv[1])
