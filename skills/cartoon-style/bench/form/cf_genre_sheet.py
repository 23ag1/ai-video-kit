"""Sheets + numeric checks for the 4 genres (system python: /usr/local/bin/python3 cf_genre_sheet.py).
Reads ~/Desktop/cartoon-pipeline/styles/<style>/frames/{a_trio,b_grandpa,c_neighbor,d_kid}.png (+ _mask.png = skin only).
Writes <style>/cast_sheet_1100.jpg, genres_compare_1100.jpg, genres_thumbs_200.jpg, checks_genres.json."""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.cluster.vq import kmeans2

ROOT = os.path.expanduser("~/Desktop/cartoon-pipeline/styles")
STYLES = ("feature-3d", "tv-2d", "warm-ink", "soft-clay")
TAGS = ("a_trio", "b_grandpa", "c_neighbor", "d_kid")
CAP = {"feature-3d": "feature-3d  big 3D film", "tv-2d": "tv-2d  TV cartoon", "warm-ink": "warm-ink  ink + watercolour book", "soft-clay": "soft-clay  clay / stop-motion"}


def load(st, tag):
    return Image.open("%s/%s/frames/%s.png" % (ROOT, st, tag)).convert("RGB")


def lab(im, t):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 6 * len(t), 14], fill=(20, 20, 20))
    d.text((4, 2), t, fill=(240, 240, 230))
    return im


def sheets():
    W = 275
    rows = []
    for st in STYLES:
        tiles = [lab(load(st, t).resize((W, 489), Image.LANCZOS), (CAP[st] + "  " if i == 0 else "") + t[0]) for i, t in enumerate(TAGS)]
        row = Image.new("RGB", (4 * W, 489))
        for i, t in enumerate(tiles):
            row.paste(t, (i * W, 0))
        row.save("%s/%s/cast_sheet_1100.jpg" % (ROOT, st), quality=90)
        rows.append(row)
    cmp_ = Image.new("RGB", (4 * W, 489 * 4))
    for i, r in enumerate(rows):
        cmp_.paste(r, (0, 489 * i))
    cmp_.save(ROOT + "/genres_compare_1100.jpg", quality=88)
    th = Image.new("RGB", (800, 356 * 2))
    for i, st in enumerate(STYLES):
        for j, t in enumerate(("a_trio", "d_kid")):
            th.paste(load(st, t).resize((200, 356), Image.LANCZOS), (i * 200, j * 356))
    th.save(ROOT + "/genres_thumbs_200.jpg", quality=90)


def hsv(c):
    c = np.asarray(c, float)
    mx, mn = c.max(-1), c.min(-1)
    d = np.where(mx - mn < 1e-9, 1e-9, mx - mn)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return h, np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0), mx


def skin_hue(st, tag):
    a = np.asarray(load(st, tag), float) / 255
    m = np.asarray(Image.open("%s/%s/frames/%s_mask.png" % (ROOT, st, tag)).convert("L")) > 128
    m = ndi.binary_erosion(m, iterations=3)
    px = a[m]
    lum = px @ np.array([0.2126, 0.7152, 0.0722])
    lo = px[(lum >= np.percentile(lum, 8)) & (lum <= np.percentile(lum, 25))].mean(0)
    hi = px[(lum >= np.percentile(lum, 75)) & (lum <= np.percentile(lum, 95))].mean(0)
    (h1, s1, v1), (h0, s0, v0) = hsv(hi), hsv(lo)
    allh, alls, allv = hsv(px)
    return dict(px=int(m.sum()), hue_lit=round(float(h1), 1), hue_shadow=round(float(h0), 1), shift_deg=round(float(min(abs(h1 - h0), 360 - abs(h1 - h0))), 1), sat_shadow=round(float(s0), 2), val_shadow=round(float(v0), 2),
                grey_or_black_share=round(float(np.mean((alls < 0.15) | (allv < 0.12))), 3))


def tones(st, tag):
    """Skin tones (eroded skin mask): greedy dominant colours (within 14 RGB), cumulative coverage after 1/2/3 tones, plus coverage of the 2 dominant tones AND the anti-aliased
    transition between them (pixels within 14 of the segment lit-shadow); the rest = drawn face features (brows, lids, mouth)."""
    a = np.asarray(load(st, tag), float)
    m = ndi.binary_erosion(np.asarray(Image.open("%s/%s/frames/%s_mask.png" % (ROOT, st, tag)).convert("L")) > 128, iterations=3)
    px, cov, cen = a[m], [], []
    left = np.ones(len(px), bool)
    for _ in range(3):
        q = (px[left] // 6).astype(int)
        u, cn = np.unique(q, axis=0, return_counts=True)
        c = u[np.argmax(cn)] * 6 + 3
        near = np.linalg.norm(px - c, axis=1) < 14
        cen.append([int(x) for x in c])
        left &= ~near
        cov.append(round(float(1 - left.mean()), 3))
    p0, p1 = np.array(cen[0], float), np.array(cen[1], float)
    t = np.clip(((px - p0) @ (p1 - p0)) / ((p1 - p0) @ (p1 - p0)), 0, 1)
    seg = np.linalg.norm(px - (p0 + t[:, None] * (p1 - p0)), axis=1) < 14
    return dict(cumulative_coverage=cov, centres=cen, two_tones_plus_transition=round(float(seg.mean()), 3))


def ink_stats(st, tag, ink):
    a = np.asarray(load(st, tag), float)
    ink = np.array([int(ink[i:i + 2], 16) for i in (1, 3, 5)], float)
    m = np.linalg.norm(a - ink, axis=2) < 22
    L = a @ np.array([0.2126, 0.7152, 0.0722]) / 255
    thin = (ndi.grey_closing(L, size=(9, 9)) - L > 0.22) & (L < 0.45)
    edt = ndi.distance_transform_edt(m)
    ridge = m & (edt >= ndi.maximum_filter(edt, size=3)) & (edt >= 1.0)
    w = 2 * edt[ridge]
    wk = w[w >= 0.5 * np.percentile(w, 95)] if len(w) > 20 else w          # outer contour = the thick population (inner lines are intentionally thinner)
    return dict(ink_px=int(m.sum()), thin_dark_per_10k=round(float(10000 * thin.mean()), 1), outer_width_px_median=round(float(np.median(wk)), 2) if len(wk) else None, inner_share=round(float(1 - len(wk) / max(len(w), 1)), 2) if len(w) else None,
                outer_width_cv=round(float(wk.std() / wk.mean()), 3) if len(wk) else None, width_p10_p90=[round(float(np.percentile(wk, 10)), 2), round(float(np.percentile(wk, 90)), 2)] if len(wk) else None)


def main():
    sheets()
    out = {}
    for st in STYLES:
        r = {}
        for tag in TAGS[1:]:
            r["skin_" + tag] = skin_hue(st, tag)
        if st == "tv-2d":
            for tag in TAGS[1:]:
                r["tones_" + tag] = tones(st, tag)
        ink = {"feature-3d": "#17100C", "tv-2d": "#1B1A2B", "warm-ink": "#3B2819", "soft-clay": "#2B1C16"}[st]
        r["ink_a"], r["ink_d"] = ink_stats(st, "a_trio", ink), ink_stats(st, "d_kid", ink)
        out[st] = r
    json.dump(out, open(ROOT + "/checks_genres.json", "w"), indent=1)
    for st in STYLES:
        r = out[st]
        print(st, {t: (r["skin_" + t]["shift_deg"], r["skin_" + t]["sat_shadow"], r["skin_" + t]["grey_or_black_share"]) for t in TAGS[1:]}, "thin_dark/10k", r["ink_d"]["thin_dark_per_10k"], "ink_px", r["ink_d"]["ink_px"], "w", r["ink_d"]["outer_width_px_median"], r["ink_d"]["outer_width_cv"])
        if st == "tv-2d":
            print("  tones", {t: (r["tones_" + t]["cumulative_coverage"], r["tones_" + t]["two_tones_plus_transition"]) for t in TAGS[1:]})


if __name__ == "__main__":
    main()
