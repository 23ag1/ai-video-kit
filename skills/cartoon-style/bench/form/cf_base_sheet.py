"""Round-2 sheet + checks for cf_base (system python: /usr/local/bin/python3 cf_base_sheet.py).
Writes probe_base/sheet_r2_1100.jpg  (row1 round-1 kid front/3-4/profile (frozen frames in _work/r1), row2 new kid front/3-4/profile,
row3 new 3/4 calm/surprise/laugh, row4 new front calm/surprise/laugh), probe_base/dbg_r2.jpg (face zooms + rear 3/4) and probe_base/metrics_r2.json:
age ratio before/after, mouth width / pupil distance (pixels of the front frame), sclera whiteness and iris share, profile protrusion peaks, 3/4 shadow share."""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.signal import find_peaks
from scipy.spatial import ConvexHull

import cf_base as B
import cf_base_r1 as R1

OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/form/probe_base")
FR, R1D = OUT + "/_work/frames/", OUT + "/_work/r1/"
LIT, SHD = np.array([0xF0, 0xB9, 0x8F], float), np.array([0xCF, 0x85, 0x61], float)
INK = np.array([0x1C, 0x1B, 0x26], float)
TW = 366


def lab(im, t):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 6 * len(t), 14], fill=(20, 20, 20))
    d.text((4, 2), t, fill=(240, 240, 230))
    return im


def tile(path):
    return Image.open(path).convert("RGB").resize((TW, TW), Image.LANCZOS)


def row(tiles, tags):
    return Image.fromarray(np.concatenate([np.asarray(lab(t.copy(), g) if g else t) for t, g in zip(tiles, tags)], 1))


def sheet():
    f = lambda n: tile(FR + n + ".png")  # noqa: E731
    r1 = lambda n: tile(R1D + n + ".png")  # noqa: E731
    rows = [row([r1("kid_front_neutral"), r1("kid_q3_neutral"), r1("kid_profile_neutral")], ["round 1: front", "3/4", "profile"]),
            row([f("kid_front_neutral"), f("kid_q3_neutral"), f("kid_profile_neutral")], ["round 2: front", "3/4", "profile"]),
            row([f("kid_q3_neutral"), f("kid_q3_surprise"), f("kid_q3_laugh")], ["3/4: calm", "surprise", "laugh"]),
            row([f("kid_front_neutral"), f("kid_front_surprise"), f("kid_front_laugh")], ["front: calm", "surprise", "laugh"])]
    S_ = Image.fromarray(np.concatenate([np.asarray(r) for r in rows], 0))
    S_.save(OUT + "/sheet_r2_1100.jpg", quality=90)
    return S_.size


def zoom(path, info, view, half=130, out=520):
    im = Image.open(path).convert("RGB")
    (x0, y0), _ = info[view]["eyes"][0][0], 0
    x1 = info[view]["eyes"][1][0][0]
    my = info[view]["mouth_px"][1]
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + my)
    return im.crop((int(cx - half), int(cy - half), int(cx + half), int(cy + half))).resize((out, out), Image.LANCZOS)


def debug(K):
    t = [zoom(FR + "kid_front_neutral.png", K, "front"), zoom(FR + "kid_q3_neutral.png", K, "q3"),
         zoom(FR + "kid_q3_laugh.png", K, "q3"), Image.open(FR + "kid_back34_neutral.png").convert("RGB").resize((520, 520), Image.LANCZOS)]
    D_ = Image.new("RGB", (1040, 1040))
    for i, im in enumerate(t):
        D_.paste(im, ((i % 2) * 520, (i // 2) * 520))
    D_.save(OUT + "/dbg_r2.jpg", quality=88)


def peaks(c, pxH):
    c = np.array(c, float)
    r, x = c[:, 0], c[:, 1]
    m = (r >= r.min()) & (r <= r.min() + 1.02 * pxH)
    r, x = r[m], x[m]
    f = ndi.uniform_filter1d(-x, 3)
    pk, pr = find_peaks(f, prominence=0.008 * pxH)
    return dict(n=int(len(pk)), rows_from_crown_H=[round(float((r[i] - r[0]) / pxH), 2) for i in pk], prominence_H=[round(float(p / pxH), 3) for p in pr["prominences"]])


def shadow(path, I):
    a = np.asarray(Image.open(path).convert("RGB"), float)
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
    return dict(shadow_pct=round(100 * S_ / max(L + S_, 1), 1), hull_px=int(m.sum()))


def eye_stats(path, I):
    """sclera = bright low-saturation pixels in the eye disc; iris share = dark/brown pixels / (iris + sclera)."""
    a = np.asarray(Image.open(path).convert("RGB"), float)
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    out = []
    for c, r in I["eyes"]:
        disc = np.hypot(xx - c[0], yy - c[1]) < 0.95 * r
        p = a[disc]
        white = p[(p.min(1) > 150) & ((p.max(1) - p.min(1)) < 70)]
        dark = (p.max(1) < 120).sum()
        out.append(dict(white_px=int(len(white)), white_rgb=[int(v) for v in np.median(white, 0)] if len(white) else None, iris_share=round(float(dark / max(dark + len(white), 1)), 2)))
    return out


def mouth_ratio(path, I, mrow=None):
    a = np.asarray(Image.open(path).convert("RGB"), float)
    (x0, y0), (x1, y1) = I["eyes"][0][0], I["eyes"][1][0]
    ipd = abs(x1 - x0)
    cx, ppH = 0.5 * (x0 + x1), I["px_per_H"]
    my = I["mouth_px"][1] if mrow is None else mrow
    band = slice(int(my - 0.03 * ppH), int(my + 0.03 * ppH))
    cols = slice(int(cx - 0.8 * ipd), int(cx + 0.8 * ipd))
    m = np.zeros(a.shape[:2], bool)
    m[band, cols] = np.linalg.norm(a[band, cols] - INK, axis=2) < 110
    m = ndi.binary_closing(m, np.ones((3, 7)))
    lab_, n = ndi.label(m)
    best = max(((np.ptp(np.where(lab_ == i)[1]) + 1, i) for i in range(1, n + 1)), default=(0, 0))
    return dict(ipd_px=round(float(ipd), 1), mouth_px=int(best[0]), ratio=round(float(best[0] / ipd), 2))


if __name__ == "__main__":
    out = {"sheet_size": sheet()}
    K = json.load(open(OUT + "/_work/info_kid.json"))
    debug(K)
    we = float(B.Warp(B.KID).zmap(B.EYE0[2]))
    w1 = float(R1.Warp(R1.KID).zmap(R1.EYE0[2]))
    out["age_ratio_chin_eye_over_eye_crown"] = dict(adult_raw=round(B.EYE0[2] / (1 - B.EYE0[2]), 3), round1=round(w1 / (1 - w1), 3), round2=round(we / (1 - we), 3), eye_w_r1=round(w1, 3), eye_w_r2=round(we, 3))
    out["profile_kid"] = dict(skin=peaks(K["profile"]["contour_skin"], K["profile"]["px_per_H"]), with_hair=peaks(K["profile"]["contour_all"], K["profile"]["px_per_H"]))
    out["shadow_kid_q3"] = shadow(FR + "kid_q3_neutral.png", K["q3"])
    out["shadow_kid_front"] = shadow(FR + "kid_front_neutral.png", K["front"])
    out["mouth_vs_pupil_distance_front"] = mouth_ratio(FR + "kid_front_neutral.png", K["front"])
    out["eye_front_r2"] = eye_stats(FR + "kid_front_neutral.png", K["front"])
    w1_m = float(R1.Warp(R1.KID).zmap(R1.MOUTH_W0))
    if os.path.exists(OUT + "/_work/r1/info_kid.json"):
        K1 = json.load(open(OUT + "/_work/r1/info_kid.json"))
        out["mouth_vs_pupil_distance_front_r1"] = mouth_ratio(R1D + "kid_front_neutral.png", K1["front"], K["front"]["mouth_px"][1] - (w1_m - float(B.Warp(B.KID).zmap(B.MOUTH_W0))) * K["front"]["px_per_H"])
        out["eye_front_r1"] = eye_stats(R1D + "kid_front_neutral.png", K1["front"])
    json.dump(out, open(OUT + "/metrics_r2.json", "w"), indent=1)
    print(json.dumps(out))
