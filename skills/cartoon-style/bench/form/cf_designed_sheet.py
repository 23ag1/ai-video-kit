"""Sheet + checks for cf_designed (system python: /usr/local/bin/python3 cf_designed_sheet.py).
Writes probe_designed/sheet_1100.jpg (row1 current boy B, row2 storybook front, row3 storybook 3/4, row4 chunky front), readability_200.jpg and prints shadow-island counts."""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull

OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/form/probe_designed")
FR = OUT + "/_work/frames/"
OLD = os.path.expanduser("~/Desktop/cartoon-pipeline/form/faces_A_vs_B_graphic-flat.jpg")
EM = ("neutral", "surprise", "laugh")
PAL = {"paper": "#F4E9D2", "red": "#E8442C", "yellow": "#F2B227", "teal": "#1F6E78", "ink": "#1C1B26"}


def hexrgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def islands(img_path, pts, min_frac=0.004):
    a = np.asarray(Image.open(img_path).convert("RGB"), float)
    H, W = a.shape[:2]
    P = np.array([[p[0], p[1]] for p in pts])
    hull = P[ConvexHull(P).vertices]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(x) for x in hull], fill=255)
    m = np.asarray(m) > 0
    keys = list(PAL)
    d = np.stack([np.linalg.norm(a - hexrgb(PAL[k]), axis=2) for k in keys], 0)
    cls = np.array(keys)[d.argmin(0)]
    res = {}
    for name in ("red", "yellow"):
        mk = (cls == name) & m
        mk = ndi.binary_opening(mk, np.ones((3, 3)))
        lab, n = ndi.label(mk)
        big = [(int((lab == i).sum()), tuple(int(v) for v in ndi.center_of_mass(lab == i))) for i in range(1, n + 1)]
        big = [b for b in big if b[0] >= min_frac * m.sum()]
        res[name] = big
    res["hull_px"] = int(m.sum())
    return res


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
    old = Image.open(OLD).convert("RGB")
    ow, oh = old.size
    cw, ch = ow // 6, oh // 4
    ref = old.crop((3 * cw, 3 * ch, 6 * cw, 4 * ch)).resize((tw * 3, int(tw * 3 * ch / (3 * cw))), Image.LANCZOS)
    rows = [label(ref, "A: current boy (MPFB), variant B")]
    spec = [("storybook front", "storybook", "front"), ("storybook 3/4", "storybook", "q3"), ("chunky front", "chunky", "front")]
    for lab, nm, v in spec:
        row = Image.new("RGB", (tw * 3, tw))
        for i, e in enumerate(EM):
            row.paste(tile(FR + "%s_%s_%s.png" % (nm, v, e), tw), (i * tw, 0))
        rows.append(label(row, lab))
    H = sum(r.height for r in rows)
    S = Image.new("RGB", (tw * 3, H))
    y = 0
    for r in rows:
        S.paste(r, (0, y))
        y += r.height
    S.save(OUT + "/sheet_1100.jpg", quality=90)
    # readability: 200 px per frame, 3 x 4
    ims = [tile(FR + "%s_%s_%s.png" % (nm, v, e), 200) for _, nm, v in spec for e in EM]
    R = Image.new("RGB", (600, 800))
    for k, im in enumerate(ims):
        R.paste(im, ((k % 3) * 200, (k // 3) * 200))
    R.save(OUT + "/_work/readability_200.jpg", quality=92)
    print("SHEET", S.size)


if __name__ == "__main__":
    for nm in ("storybook", "chunky"):
        f = OUT + "/_work/hull_%s.json" % nm
        if not os.path.exists(f):
            f = OUT + "/_work/hull_storybook_chunky.json"
        info = json.load(open(f))[nm]
        r = islands(FR + "%s_q3_neutral_noface.png" % nm, info["q3"])
        print(nm, "hull px", r["hull_px"], "SHADOW islands (red):", len(r["red"]), r["red"], "| LIT islands (yellow):", len(r["yellow"]), r["yellow"])
    sheet()
