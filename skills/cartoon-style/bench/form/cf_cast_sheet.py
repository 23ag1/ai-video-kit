"""Round 3 sheet + checks (system python: /usr/local/bin/python3 cf_cast_sheet.py).
probe_base/cast_r3_1100.jpg  rows = kid, grandpa, neighbour; columns = front calm, 3/4 calm, profile, 3/4 laugh (1100 px wide)
probe_base/cast_r3_silhouettes.jpg  three silhouettes (front view) filled black
probe_base/metrics_r3.json  3/4 shade share, profile protrusions, pairwise silhouette IoU, grandpa eyes behind the lenses, kid cheek patches / laugh-eye tone purity vs round 2."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.signal import find_peaks
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cf_cast_base as C  # noqa: E402

OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/form/probe_base")
FR, CW = C.FR + "/", C.CW
NAMES = ("kid", "grandpa", "neighbor")
TW = 275


def hexv(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)


def lab(im, t):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 6 * len(t), 14], fill=(20, 20, 20))
    d.text((4, 2), t, fill=(240, 240, 230))
    return im


def tile(path, size=TW):
    return Image.open(path).convert("RGB").resize((size, size), Image.LANCZOS)


def sheets():
    cols = [("front", "neutral", "front calm"), ("q3", "neutral", "3/4 calm"), ("profile", "neutral", "profile"), ("q3", "laugh", "3/4 laugh")]
    rows = []
    for n in NAMES:
        rows.append(np.concatenate([np.asarray(lab(tile("%s%s_%s_%s.png" % (FR, n, v, e)), (n + ": " if i == 0 else "") + t)) for i, (v, e, t) in enumerate(cols)], 1))
    Image.fromarray(np.concatenate(rows, 0)).save(OUT + "/cast_r3_1100.jpg", quality=90)
    sil = [np.asarray(tile("%ssilabs_%s_front.png" % (FR, n), 366)) for n in NAMES]
    Image.fromarray(np.concatenate(sil, 1)).save(OUT + "/cast_r3_silhouettes.jpg", quality=92)


def peaks(c, pxH):
    c = np.array(c, float)
    r, x = c[:, 0], c[:, 1]
    m = (r >= r.min()) & (r <= r.min() + 1.02 * pxH)
    r, x = r[m], x[m]
    f = ndi.uniform_filter1d(-x, 3)
    pk, pr = find_peaks(f, prominence=0.008 * pxH)
    return dict(n=int(len(pk)), rows_from_crown_H=[round(float((r[i] - r[0]) / pxH), 2) for i in pk], prominence_H=[round(float(p / pxH), 3) for p in pr["prominences"]])


def tones(a, lit, shd):
    d = 0.45 * np.linalg.norm(lit - shd)
    dl, ds = np.linalg.norm(a - lit, axis=2), np.linalg.norm(a - shd, axis=2)
    L, S_ = (dl < ds) & (dl < d), (ds <= dl) & (ds < d)
    return ndi.binary_opening(L, np.ones((2, 2))), ndi.binary_opening(S_, np.ones((2, 2)))


def hull_mask(I, shape):
    P = np.array(I["hull"])
    hull = P[ConvexHull(P).vertices]
    m = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(m).polygon([tuple(x) for x in hull], fill=255)
    return np.asarray(m) > 0


def shadow(path, I, skin):
    a = np.asarray(Image.open(path).convert("RGB"), float)
    m = hull_mask(I, a.shape[:2])
    lit, shd = tones(a, hexv(skin[0]), hexv(skin[1]))
    L, S_ = (lit & m).sum(), (shd & m).sum()
    lab_, n = ndi.label(shd & m)
    big = [int((lab_ == i).sum()) for i in range(1, n + 1) if (lab_ == i).sum() > 60]
    return dict(shadow_pct=round(100 * S_ / max(L + S_, 1), 1), shade_blobs_gt60px=len(big))


def laugh_purity(path, I, skin):
    """Tone purity of the skin inside a disc around each closed eye (ink arc excluded): 1.0 = one clean tone, 0.5 = half light, half dark smears."""
    a = np.asarray(Image.open(path).convert("RGB"), float)
    lit, shd = tones(a, hexv(skin[0]), hexv(skin[1]))
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    out = []
    for c, r in I["eyes"]:
        disc = np.hypot(xx - c[0], yy - c[1]) < 1.35 * r
        nl, ns = (lit & disc).sum(), (shd & disc).sum()
        out.append(round(float(max(nl, ns) / max(nl + ns, 1)), 2))
    return out


def eye_contrast(path, I):
    """Michelson contrast sclera vs iris inside each eye disc (grandpa: the eyes behind the lenses) + share of dark iris pixels."""
    a = np.asarray(Image.open(path).convert("RGB"), float)
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    out = []
    for c, r in I["eyes"]:
        p = a[np.hypot(xx - c[0], yy - c[1]) < 0.95 * r]
        lum = p @ np.array([0.2126, 0.7152, 0.0722])
        white, dark = lum[(p.min(1) > 150)], lum[p.max(1) < 120]
        out.append(dict(white_px=int(len(white)), iris_px=int(len(dark)), contrast=round(float((white.mean() - dark.mean()) / (white.mean() + dark.mean())), 2) if len(white) and len(dark) else None))
    return out


def iou(a, b):
    return round(float((a & b).sum() / max((a | b).sum(), 1)), 3)


def main():
    sheets()
    out, info, sil = {}, {n: json.load(open("%s/info_%s.json" % (CW, n))) for n in NAMES}, {}
    for n in NAMES:
        K = C.CAST[n]
        sk = K["skin"]
        out[n] = dict(shadow_q3=shadow("%s%s_q3_neutral.png" % (FR, n), info[n]["q3"], sk), shadow_front=shadow("%s%s_front_neutral.png" % (FR, n), info[n]["front"], sk),
                      profile_skin=peaks(info[n]["profile"]["contour_skin"], info[n]["profile"]["px_per_H"]), profile_all=peaks(info[n]["profile"]["contour_all"], info[n]["profile"]["px_per_H"]),
                      laugh_eye_tone_purity_front=laugh_purity("%s%s_front_laugh.png" % (FR, n), info[n]["front"], sk), laugh_eye_tone_purity_q3=laugh_purity("%s%s_q3_laugh.png" % (FR, n), info[n]["q3"], sk))
        for v in ("front", "q3"):
            sil[(n, v)] = np.asarray(Image.open("%ssil_%s_%s.png" % (FR, n, v)).convert("L")) < 128
            sil[(n, v + "_abs")] = np.asarray(Image.open("%ssilabs_%s_%s.png" % (FR, n, v)).convert("L")) < 128
    out["iou"] = {v: {"%s-%s" % (a, b): iou(sil[(a, v)], sil[(b, v)]) for i, a in enumerate(NAMES) for b in NAMES[i + 1:]} for v in ("front", "q3", "front_abs", "q3_abs")}
    out["iou_head_rows_front"] = {"%s-%s" % (a, b): iou(sil[(a, "front")][:260], sil[(b, "front")][:260]) for i, a in enumerate(NAMES) for b in NAMES[i + 1:]}
    out["grandpa_eyes_front"] = eye_contrast(FR + "grandpa_front_neutral.png", info["grandpa"]["front"])
    old = os.path.join(OUT, "_work/frames/kid_front_neutral.png")
    if os.path.exists(old) and os.path.exists(OUT + "/_work/info_kid.json"):
        out["kid_r2_front"] = shadow(old, json.load(open(OUT + "/_work/info_kid.json"))["front"], C.CAST["kid"]["skin"])
        out["kid_r2_laugh_purity_front"] = laugh_purity(os.path.join(OUT, "_work/frames/kid_front_laugh.png"), json.load(open(OUT + "/_work/info_kid.json"))["front"], C.CAST["kid"]["skin"])
    json.dump(out, open(OUT + "/metrics_r3.json", "w"), indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    main()
