"""Sheet + shadow metric for cf_designed2 (system python: /usr/local/bin/python3 cf_designed2_sheet.py [metric-only]).
Writes probe_designed/sheet_r2_1100.jpg (row1 round-1 storybook front cropped from sheet_r1_ref.jpg, row2 storybook front, row3 storybook 3/4, row4 chunky front)
and prints the share of shadow inside the face zone (convex hull of the front-facing head vertices, chin..brow) + shadow pixels inside eye / mouth discs."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull

OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/form/probe_designed")
FR = OUT + "/_work/frames_r2/"
R1 = OUT + "/sheet_r1_ref.jpg"
EM = ("neutral", "surprise", "laugh")
LIT, SHD = np.array([0xF0, 0xB9, 0x8F], float), np.array([0xCF, 0x85, 0x61], float)


def info():
    d = {}
    for f in os.listdir(OUT + "/_work"):
        if f.startswith("info_r2_"):
            d.update(json.load(open(OUT + "/_work/" + f)))
    return d


def metric(name, view, I):
    a = np.asarray(Image.open(FR + "%s_%s_neutral_noface.png" % (name, view)).convert("RGB"), float)
    H, W = a.shape[:2]
    P = np.array(I["hull"])
    hull = P[ConvexHull(P).vertices]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(x) for x in hull], fill=255)
    m = np.asarray(m) > 0
    dl, ds = np.linalg.norm(a - LIT, axis=2), np.linalg.norm(a - SHD, axis=2)
    lit, shd = (dl < ds) & (dl < 45), (ds <= dl) & (ds < 45)
    lit, shd = ndi.binary_opening(lit, np.ones((2, 2))), ndi.binary_opening(shd, np.ones((2, 2)))
    L, S = (lit & m).sum(), (shd & m).sum()
    yy, xx = np.mgrid[:H, :W]
    r = I["eye_r"] * 1.5
    disc = lambda c, rr: (xx - c[0]) ** 2 + (yy - c[1]) ** 2 < rr ** 2  # noqa: E731
    ell = lambda c, a_, b_: ((xx - c[0]) / a_) ** 2 + ((yy - c[1]) / b_) ** 2 < 1  # noqa: E731
    near = {"eyeL": disc(I["eyeL"], r), "eyeR": disc(I["eyeR"], r), "mouth": ell(I["mouth"], 1.7 * r, 0.47 * r)}
    cross = {k: int((shd & v).sum()) for k, v in near.items()}
    lab, n = ndi.label(shd & m)
    sizes = sorted([int((lab == i).sum()) for i in range(1, n + 1)], reverse=True)[:3]
    return dict(shadow_pct=round(100 * S / max(L + S, 1), 1), hull_px=int(m.sum()), shadow_in_eye_mouth_discs=cross, shadow_blobs=sizes)


def tile(path, w):
    im = Image.open(path).convert("RGB")
    return im.resize((w, int(im.height * w / im.width)), Image.LANCZOS)


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 6 * len(text), 14], fill=(20, 20, 20))
    d.text((4, 2), text, fill=(240, 240, 230))
    return im


def sheet(W=1100):
    tw = W // 3
    r1 = Image.open(R1).convert("RGB")
    rows = [label(r1.crop((0, 366, r1.width, 732)).resize((tw * 3, int(366 * tw * 3 / r1.width)), Image.LANCZOS), "round 1: storybook front")]
    for lab, nm, v in [("r2 storybook front", "storybook", "front"), ("r2 storybook 3/4", "storybook", "q3"), ("r2 chunky front", "chunky", "front")]:
        row = Image.new("RGB", (tw * 3, tw))
        for i, e in enumerate(EM):
            row.paste(tile(FR + "%s_%s_%s.png" % (nm, v, e), tw), (i * tw, 0))
        rows.append(label(row, lab))
    S = Image.new("RGB", (tw * 3, sum(r.height for r in rows)))
    y = 0
    for r in rows:
        S.paste(r, (0, y))
        y += r.height
    S.save(OUT + "/sheet_r2_1100.jpg", quality=90)
    return S.size


if __name__ == "__main__":
    I = info()
    for nm, vs in I.items():
        for v, d in vs.items():
            print(nm, v, metric(nm, v, d))
    if "metric-only" not in sys.argv:
        print("sheet", sheet())
