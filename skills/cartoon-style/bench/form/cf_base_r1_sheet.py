"""Sheet + checks for cf_base (system python: /usr/local/bin/python3 cf_base_sheet.py).
Writes probe_base/sheet_1100.jpg (row1 current r2 grandson cut from sheet_r2_1100.jpg, row2 artist head as is, row3 kid front/3-4/profile, row4 kid 3/4 calm/surprise/laugh)
and probe_base/metrics.json: profile protrusion peaks (forehead/nose/lips/chin) from the projected mesh contour, 3/4 shadow share inside the face hull and shadow vs eye annulus."""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.signal import find_peaks
from scipy.spatial import ConvexHull

OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/form/probe_base")
FR = OUT + "/_work/frames/"
R2 = os.path.expanduser("~/Desktop/cartoon-pipeline/form/probe_designed/sheet_r2_1100.jpg")
LIT, SHD = np.array([0xF0, 0xB9, 0x8F], float), np.array([0xCF, 0x85, 0x61], float)
TW = 366


def lab(im, t):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 6 * len(t), 14], fill=(20, 20, 20))
    d.text((4, 2), t, fill=(240, 240, 230))
    return im


def tile(name):
    return Image.open(FR + name + ".png").convert("RGB").resize((TW, TW), Image.LANCZOS)


def sheet():
    r2 = Image.open(R2).convert("RGB")
    bg = r2.getpixel((5, 400))
    row = lambda tiles, tags: Image.fromarray(np.concatenate([np.asarray(lab(t.copy(), g) if g else t) for t, g in zip(tiles, tags)], 1))  # noqa: E731
    blank = Image.new("RGB", (TW, TW), bg)
    rows = [row([r2.crop((0, 366, 366, 732)), r2.crop((0, 732, 366, 1098)), blank], ["r2 now: front", "r2 now: 3/4", ""]),
            row([tile("base_front_neutral"), tile("base_q3_neutral"), tile("base_profile_neutral")], ["artist head as is: front", "3/4", "profile"]),
            row([tile("kid_front_neutral"), tile("kid_q3_neutral"), tile("kid_profile_neutral")], ["kid on the base: front", "3/4", "profile"]),
            row([tile("kid_q3_neutral"), tile("kid_q3_surprise"), tile("kid_q3_laugh")], ["kid 3/4: calm", "surprise", "laugh"])]
    S = Image.fromarray(np.concatenate([np.asarray(r) for r in rows], 0))
    S.save(OUT + "/sheet_1100.jpg", quality=90)
    return S.size


def peaks(c, pxH, label):
    c = np.array(c, float)
    r, x = c[:, 0], c[:, 1]
    m = (r >= r.min()) & (r <= r.min() + 1.02 * pxH)
    r, x = r[m], x[m]
    f = ndi.uniform_filter1d(-x, 3)
    pk, pr = find_peaks(f, prominence=0.008 * pxH)
    return dict(n=int(len(pk)), rows_from_crown_H=[round(float((r[i] - r[0]) / pxH), 2) for i in pk], prominence_H=[round(float(p / pxH), 3) for p in pr["prominences"]])


def shadow(view, I, emo="neutral"):
    a = np.asarray(Image.open(FR + "kid_%s_%s.png" % (view, emo)).convert("RGB"), float)
    H, W = a.shape[:2]
    P = np.array(I["hull"])
    hull = P[ConvexHull(P).vertices]
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(x) for x in hull], fill=255)
    m = np.asarray(m) > 0
    dl, ds = np.linalg.norm(a - LIT, axis=2), np.linalg.norm(a - SHD, axis=2)
    lit, shd = (dl < ds) & (dl < 45), (ds <= dl) & (ds < 45)
    lit, shd = ndi.binary_opening(lit, np.ones((2, 2))), ndi.binary_opening(shd, np.ones((2, 2)))
    L, S_ = (lit & m).sum(), (shd & m).sum()
    yy, xx = np.mgrid[:H, :W]
    eyes = []
    for c, r in I["eyes"]:
        d = np.hypot(xx - c[0], yy - c[1])
        ann = (d > 0.9 * r) & (d < 1.7 * r)
        l_, s_ = int((lit & ann).sum()), int((shd & ann).sum())
        eyes.append(dict(shade_share=round(s_ / max(l_ + s_, 1), 2), px=l_ + s_))
    return dict(shadow_pct=round(100 * S_ / max(L + S_, 1), 1), hull_px=int(m.sum()), eye_annulus=eyes)


if __name__ == "__main__":
    out = {"sheet_size": sheet()}
    K = json.load(open(OUT + "/_work/info_kid.json"))
    B = json.load(open(OUT + "/_work/info_base.json"))
    out["profile_kid"] = dict(skin=peaks(K["profile"]["contour_skin"], K["profile"]["px_per_H"], "skin"), with_hair=peaks(K["profile"]["contour_all"], K["profile"]["px_per_H"], "all"))
    out["profile_base"] = dict(skin=peaks(B["profile"]["contour_skin"], B["profile"]["px_per_H"], "skin"))
    out["shadow_kid_q3"] = shadow("q3", K["q3"])
    out["shadow_kid_front"] = shadow("front", K["front"])
    json.dump(out, open(OUT + "/metrics.json", "w"), indent=1)
    print(json.dumps(out))
