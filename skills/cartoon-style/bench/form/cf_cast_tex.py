"""Round 3 face textures for the cast (system python: /usr/local/bin/python3 cf_cast_tex.py [kid grandpa neighbor]).
Reads probe_base/_work/cast/<name>_geom.json (eye openings, mouth row) -> probe_base/_work/cast/tex/<name>/<emo>.png  (+ <emo>_beard.png for the grandpa: the mouth is drawn ON the beard).
Face drawing (lids, brows, mouth, wrinkles) is projected in the shader from the front, as in cf_base round 2."""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cf_base as B  # noqa: E402
import cf_cast_base as C  # noqa: E402
import cf_designed2 as D2  # noqa: E402
import cf_tex as T  # noqa: E402

W = B.TEX_W
HT = int(round(W * 1.05 / 1.10))
PPH = W / 1.10
px = lambda X: (np.asarray(X) + 0.55) / 1.10 * W  # noqa: E731
py = lambda w: (1 - (np.asarray(w) + 0.05) / 1.05) * HT  # noqa: E731


def lid_stroke(cv, eg, s, col, wk=1.0, flick=0.030, fl_up=0.014):
    """Ink line along the upper edge of the exposed eyeball (as cf_base.lid_stroke) with width and outer flick as parameters."""
    xs, top = np.array(eg["xs"]), np.array(eg["top"])
    cf = np.polyfit(xs, top, 3)
    x_in, x_out = (xs.min(), xs.max()) if s > 0 else (xs.max(), xs.min())
    xx = np.linspace(x_in, x_out, 36)
    yy = np.polyval(cf, xx)
    fl = np.linspace(0, 1, 8)[1:]
    xx = np.r_[xx, x_out + s * flick * fl]
    yy = np.r_[yy, yy[-1] + fl_up * fl ** 1.3]
    cv.stroke(np.c_[px(xx), py(yy + 0.0075)], col["ink"], T.press(0.0085 * wk * PPH, 0.16, 0.72, 1.6, 0.70))


def stroke_path(cv, pts_hu, rgb, width_px, p=1.8):
    pts = np.array(pts_hu)
    cv.stroke(np.c_[px(pts[:, 0]), py(pts[:, 1])], rgb, T.sym(width_px, p))


def wrinkles_eyes(cv, eg, s, rgb):
    """Two crow's feet fanning out of the outer corner + one soft bag line under the eye (all inside the lens / the front-facing part of the face)."""
    ew = eg["c"][1]
    xo = max(eg["xs"]) if s > 0 else min(eg["xs"])
    for ang, ln in ((24, 0.056), (-14, 0.060)):
        a = np.radians(ang)
        tt = np.linspace(0, 1, 14)
        stroke_path(cv, np.c_[xo + s * (0.002 + ln * tt * np.cos(a)), ew + 0.002 + ln * tt * np.sin(a) - 0.008 * tt ** 2], rgb, 0.0085 * PPH)
    tt = np.linspace(0, 1, 16)
    stroke_path(cv, np.c_[eg["c"][0] + s * (-0.075 + 0.150 * tt), min(eg["bot"]) - 0.030 - 0.014 * np.sin(np.pi * tt)], rgb, 0.0075 * PPH, 2.2)


def mouth_calm_old(cv, wm, cx, col, shade):
    """Grandpa on the beard: a calm smile line with a little lower lip under it + a soft crease beside each corner."""
    t = np.linspace(-1, 1, 60)
    Wm = 0.80 * cx
    top = np.c_[px(0) + Wm * t, py(wm) - 0.20 * Wm * t ** 2]
    bot = top + np.c_[0 * t, 0.034 * PPH * np.clip(1 - np.abs(t) ** 2.2, 0, 1) ** 0.8]
    cv.poly(np.vstack([top, bot[::-1]]), col.get("lipr", col["lip"]))
    cv.stroke(top, col["ink"], T.sym(0.0125 * PPH, 3.0))


def mouth_calm_full(cv, wm, cx, col):
    """Neighbour: fuller lips - upper lip with a cupid's bow over the line, a thicker lower lip, ink line between."""
    t = np.linspace(-1, 1, 60)
    Wm = 0.86 * cx
    line = np.c_[px(0) + Wm * t, py(wm) - 0.20 * Wm * t ** 2]
    env = np.clip(1 - np.abs(t) ** 2.0, 0, 1) ** 0.8
    low = line + np.c_[0 * t, 0.060 * PPH * np.clip(1 - np.abs(t) ** 2.4, 0, 1) ** 0.8]
    upp = line - np.c_[0 * t, 0.036 * PPH * env * (1 - 0.40 * np.exp(-(t / 0.16) ** 2))]
    cv.poly(np.vstack([upp, low[::-1]]), col.get("lipr", col["lip"]))
    cv.stroke(line, col["ink"], T.sym(0.0115 * PPH, 3.0))


def mouth_laugh(cv, M, cx, hh, col, lipk=1.0, hk=1.0):
    """cf_designed2.draw_mouth2 'laugh' with the lip rim scaled by lipk."""
    mx, my = M
    cav = col["lip"] * 0.40
    t = np.linspace(-1, 1, 40)
    D_ = 0.060 * hh * hk
    Wd = 1.0 * cx
    top = np.c_[mx + Wd * t, my - 0.14 * Wd * t ** 2]
    bot = np.c_[mx + Wd * t, my - 0.14 * Wd * t ** 2 + 2.0 * D_ * np.clip(1 - np.abs(t) ** 2.2, 0, 1) ** 0.7]
    mouth = np.vstack([top, bot[::-1]])
    k = np.clip(1 - np.abs(t) ** 3, 0, 1)
    lipp = np.vstack([np.c_[mx + (Wd + 0.09 * lipk * cx) * t, top[:, 1] - 0.08 * lipk * cx * k], np.c_[mx + (Wd + 0.09 * lipk * cx) * t[::-1], bot[::-1, 1] + 0.10 * lipk * cx * k[::-1]]])
    cv.poly(lipp, col.get("lipr", col["lip"]))
    cv.poly(mouth, cav)
    mm = cv.mask_poly(mouth)
    tt = np.abs(t) < 0.85
    teeth = np.vstack([top[tt], (top[tt] + np.c_[0 * t[tt], 0.55 * D_ * np.clip(1 - (np.abs(t[tt]) / 0.85) ** 4, 0, 1)])[::-1]])
    cv.over(cv.mask_poly(teeth) * mm, col["paper"])
    cy = bot[:, 1].max() - 0.30 * D_
    tg = np.linspace(0, 2 * np.pi, 50)
    cv.over(cv.mask_poly(np.c_[mx + 0.60 * Wd * np.cos(tg), cy + 0.85 * D_ * np.sin(tg)]) * mm, col["lip"])


def crease_beside_mouth(cv, wm, rgb, cx_hu):
    for s in (1, -1):
        t = np.linspace(0, 1, 14)
        stroke_path(cv, np.c_[s * (cx_hu * 1.10 + 0.016 * np.sin(np.pi * t)), wm + 0.060 - 0.120 * t], rgb, 0.0075 * PPH)


def make(name):
    K = C.CAST[name]
    Gm = json.load(open("%s/%s_geom.json" % (C.CW, name)))
    wm = Gm["wm"]
    ipd = 2 * abs(Gm["eyes"][0]["c"][0])
    col = dict(ink=T.hexrgb(K["ink"]), lip=T.hexrgb(K["lip"]), paper=T.hexrgb(B.FACE_TEX["paper"]), iris=T.hexrgb(K["ink"]), brow=T.hexrgb(K["ink"]))
    wr = T.hexrgb("#7A3B28")
    r_brow = (0.078 if name == "kid" else 0.070) * PPH
    cx = 0.5 * ipd * PPH
    os.makedirs("%s/%s" % (C.TEXD, name), exist_ok=True)
    for emo in C.EMOS:
        cv, cb = T.Canvas(W, HT), T.Canvas(W, HT)
        for eg in Gm["eyes"]:
            s = 1 if eg["c"][0] > 0 else -1
            ex, ew = eg["c"]
            top_w, hw = max(eg["top"]), 0.5 * (max(eg["xs"]) - min(eg["xs"]))
            if name == "kid":
                T.draw_brow(cv, (px(ex), py(top_w + 0.060) + 1.95 * r_brow), s, emo, r_brow, col)
            elif name == "neighbor":
                T.draw_brow(cv, (px(ex), py(top_w + 0.068) + 1.95 * r_brow), s, emo, r_brow, dict(col, brow=col["ink"]))
            if emo == "laugh":                                    # closed eye: one clean arc over the smooth skin cap
                tt = np.linspace(-1.15, 1.15, 44)
                arc = np.c_[px(ex + hw * 1.20 * tt), py(ew - 0.012 + 0.55 * hw * np.clip(1 - tt ** 2, 0, 1) ** 0.9)]
                cv.stroke(arc, col["ink"], T.sym((0.0145 if name != "neighbor" else 0.0160) * PPH, 1.4))
            elif name == "neighbor":
                lid_stroke(cv, eg, s, col, wk=1.35, flick=0.048, fl_up=0.024)
            else:
                lid_stroke(cv, eg, s, col, wk=0.90 if name == "grandpa" else 1.0)
            if name == "grandpa":
                wrinkles_eyes(cv, eg, s, wr)
        if name == "kid":
            if emo == "neutral":
                t = np.linspace(-1, 1, 60)
                Wm = 0.86 * cx
                top = np.c_[px(0) + Wm * t, py(wm) - 0.16 * Wm * t ** 2]
                cv.stroke(top, col["ink"], T.sym(0.0125 * PPH, 2.6))                      # round 4: one dark line, light smile, no filled lip / red
            else:
                mouth_laugh(cv, (px(0), py(wm)), cx, 0.86 * PPH, col)
        elif name == "neighbor":
            if emo == "neutral":
                mouth_calm_full(cv, wm, cx, col)
            else:
                mouth_laugh(cv, (px(0), py(wm)), cx, 0.86 * PPH, col, lipk=1.9)
        else:                                                      # grandpa: mouth + crease on the beard texture
            if emo == "neutral":
                mouth_calm_old(cb, wm, cx, col, wr)
            else:
                mouth_laugh(cb, (px(0), py(wm)), cx, 0.86 * PPH, col, lipk=1.0)
            crease_beside_mouth(cb, wm, T.hexrgb("#8F8DA0"), 0.5 * ipd)
        for cvx, suf in ((cv, ""), (cb, "_beard")):
            if suf and name != "grandpa":
                continue
            out = np.concatenate([cvx.rgb, cvx.a[..., None]], axis=2)
            Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save("%s/%s/%s%s.png" % (C.TEXD, name, emo, suf))
    print("TEX done", name, "ipd", round(ipd, 3), "mouth W", round(wm, 3))


if __name__ == "__main__":
    for n in (sys.argv[1:] or list(C.CAST)):
        make(n)
