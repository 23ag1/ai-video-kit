"""Genre face textures for the cast (system python: /usr/local/bin/python3 cf_genre_tex.py face_cfg.json).
Same drawing as cf_cast_tex.make (lids, brows, mouth, wrinkles) but the STYLE decides how a stroke is made:
  mode "tapered": pressed, tapered ink strokes (warm-ink)
  mode "uniform": every stroke one constant width (tv-2d: even contour)
  mode "soft"   : no ink at all - strokes are painted as blurred pigment in a dark skin/hair tone (feature-3d, soft-clay)
Emotions: neutral, laugh, surprise (raised brows + round open mouth).
face_cfg.json: mode, sigma, alpha, wscale, lid_wk, ink{name:hex}, brow{name:hex}, geom_dir, out_dir"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cf_cast_tex as X  # noqa: E402

T, B, C = X.T, X.B, X.C
W, HT, PPH, px, py = X.W, X.HT, X.PPH, X.px, X.py
EMOS = ("neutral", "laugh", "surprise")


class StyleCanvas(T.Canvas):
    cfg = {}

    def stroke(self, pts, rgb, wfun, mask=None):
        m = self.cfg.get("mode", "tapered")
        ws = self.cfg.get("wscale", 1.0)
        if m == "uniform":
            peak = float(max(np.max(wfun(np.linspace(0, 1, 41))), 1.0)) * ws
            return T.Canvas.stroke(self, pts, rgb, lambda u, w=peak: w * np.ones_like(np.asarray(u, float)), mask)
        if m == "soft":
            tmp = T.Canvas(self.W, self.H)
            T.Canvas.stroke(tmp, pts, rgb, lambda u, f=wfun: f(u) * ws, mask)
            a = ndi.gaussian_filter(tmp.a, self.cfg.get("sigma", 5.0)) * self.cfg.get("alpha", 0.8) * 1.6
            return self.over(np.clip(a, 0, 1), rgb)
        return T.Canvas.stroke(self, pts, rgb, wfun, mask)

    def poly(self, pts, rgb):
        if self.cfg.get("mode") == "soft":
            a = ndi.gaussian_filter(self.mask_poly(pts), self.cfg.get("sigma", 5.0) * 0.35)
            return self.over(a, rgb)
        return T.Canvas.poly(self, pts, rgb)


def ellipse(cx, cy, rx, ry, n=48):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.c_[cx + rx * np.cos(t), cy + ry * np.sin(t)]


def mouth_o(cv, M, Wpx, col, lipk=1.0):
    """Surprise (round 5): a small, almost round O - width <= 0.22 W, width:height ~0.95; dark cavity, muted tongue, skin-tone rim (no red rim)."""
    mx, my = M
    rx, ry, rim = 0.082 * Wpx, 0.088 * Wpx, 0.012 * PPH * lipk
    cy = my + 0.5 * ry
    cv.poly(ellipse(mx, cy, rx + rim, ry + rim), col["lipr"])
    cav = ellipse(mx, cy, rx, ry)
    cv.poly(cav, col["lip"] * 0.40)
    mm = cv.mask_poly(cav)
    cv.over(cv.mask_poly(ellipse(mx, cy + 0.55 * ry, 0.70 * rx, 0.45 * ry)) * mm, col["lip"])


LAUGH_K = dict(kid=0.1850, grandpa=0.2350, neighbor=0.2370)   # half laugh-mouth width / W
MOUTH_W = dict(kid=0.34, grandpa=0.37, neighbor=0.37)                         # rest mouth width / W (model sheet 0.32-0.36 child, 0.34-0.40 adult)
MOUTH_LIP = dict(kid=(0.0, 0.016, 0.0100), grandpa=(0.0, 0.016, 0.0100), neighbor=(0.010, 0.020, 0.0095))   # upper lip, lower lip (head units), line width


def mouth_rest(cv, wm, hw, col, lips):
    """Rest mouth (round 5): a thin dark line, slight smile, a lower lip in a skin tone (darker than the skin, not red); width:height >= 4."""
    up_k, low_k, wl = lips
    t = np.linspace(-1, 1, 60)
    line = np.c_[px(0) + hw * t, py(wm) - 0.10 * hw * t ** 2]
    env = np.clip(1 - np.abs(t) ** 2.4, 0, 1) ** 0.8
    if low_k:
        cv.poly(np.vstack([line, (line + np.c_[0 * t, low_k * PPH * env])[::-1]]), col["lipr"])
    if up_k:
        cv.poly(np.vstack([line - np.c_[0 * t, up_k * PPH * env * (1 - 0.4 * np.exp(-(t / 0.16) ** 2))], line[::-1]]), col["lipr"])
    cv.stroke(line, col["ink"], T.sym(wl * PPH, 3.0))


def brow(cv, c, s, emo, r, col, wk=0.6):
    """cf_tex.draw_brow with a thinner stroke (model sheet: <= 0.25 of the eye height, tapering end)."""
    ex, ey = c
    lift = {"neutral": 0.0, "surprise": 0.95, "laugh": 0.35}[emo] * r
    arch = {"neutral": 0.22, "surprise": 0.40, "laugh": 0.30}[emo] * r
    tilt = {"neutral": 0.10, "surprise": -0.05, "laugh": 0.0}[emo] * r
    u = np.linspace(0, 1, 30)
    x = ex + s * r * (-1.05 + 2.55 * u)
    y = ey - (1.95 * r + lift) - arch * np.sin(np.pi * u) + tilt * (u - 0.2)
    cv.stroke(np.c_[x, y], col["brow"], T.press(0.30 * r * wk, 0.14, 0.45, 1.5, 0.92))


LID = dict(kid=(0.60, 0.004, 0.0), grandpa=(0.50, 0.004, 0.0), neighbor=(0.80, 0.012, 0.006))   # lid line: width k, outer flick, flick lift (kid: no eyeliner)


def draw_mouth(cv, cb, name, emo, wm, cx, ipd, col, wr, Wpx, creases=True):
    """Mouth of one character / emotion: the face canvas cv (kid, neighbour) or the beard canvas cb (grandpa)."""
    M = (px(0), py(wm))
    tgt = cb if name == "grandpa" else cv
    if emo == "neutral":
        mouth_rest(tgt, wm, 0.5 * MOUTH_W[name] * Wpx - 0.004 * PPH, col, MOUTH_LIP[name])
    elif emo == "surprise":
        mouth_o(tgt, M, Wpx, col, 1.0)
    else:
        X.mouth_laugh(tgt, M, cx, 0.86 * PPH, col, lipk={"kid": 1.0, "neighbor": 1.9, "grandpa": 1.0}[name], hk=1.45)
    if name == "grandpa" and creases:
        X.crease_beside_mouth(cb, wm, T.hexrgb("#8F8DA0"), 0.5 * ipd)


def make(name, cfg):
    K = C.CAST[name]
    Gm = json.load(open("%s/%s_geom.json" % (cfg["geom_dir"], name)))
    wm = Gm["wm"]
    ipd = 2 * LAUGH_K[name] * Gm["W"]                                    # round 6: the eyes moved inward; the laugh mouth and the grandpa's creases keep their old width (= the old pupil distance)
    Wpx = Gm["W"] * PPH
    skin = T.hexrgb(K["skin"][0])
    lipt = T.hexrgb("#96584C") if name == "neighbor" else 0.87 * skin                 # lips: skin tone 13 % darker (neighbour: muted rose-brown), never red
    col = dict(ink=T.hexrgb(cfg["ink"][name]), lip=T.hexrgb(K["lip"]), lipr=lipt, paper=T.hexrgb(B.FACE_TEX["paper"]), iris=T.hexrgb(cfg["ink"][name]), brow=T.hexrgb(cfg["brow"][name]))
    wr = T.hexrgb(cfg.get("wrinkle", "#7A3B28"))
    r_brow = (0.078 if name == "kid" else 0.070) * PPH
    cx = 0.5 * ipd * PPH
    wk = cfg.get("lid_wk", 1.0)
    out_dir = "%s/%s" % (cfg["out_dir"], name)
    os.makedirs(out_dir, exist_ok=True)
    StyleCanvas.cfg = cfg
    lk, lf, lu = LID[name]
    for emo in EMOS:
        cv, cb = StyleCanvas(W, HT), StyleCanvas(W, HT)
        for eg in Gm["eyes"]:
            s = 1 if eg["c"][0] > 0 else -1
            ex, ew = eg["c"]
            top_w, hw = max(eg["top"]), 0.5 * (max(eg["xs"]) - min(eg["xs"]))
            if name in ("kid", "neighbor"):
                brow(cv, (px(ex), py(top_w + 0.048) + 1.95 * r_brow), s, emo, r_brow, col)
            if emo == "laugh":
                tt = np.linspace(-1.15, 1.15, 44)
                arc = np.c_[px(ex + hw * 1.20 * tt), py(ew - 0.012 + 0.55 * hw * np.clip(1 - tt ** 2, 0, 1) ** 0.9)]
                cv.stroke(arc, col["ink"], T.sym((0.0115 if name != "neighbor" else 0.0130) * PPH * (1.0 if cfg["mode"] != "soft" else 1.15), 1.4))
            else:
                X.lid_stroke(cv, eg, s, col, wk=lk * wk, flick=lf, fl_up=lu)
            if name == "grandpa":
                X.wrinkles_eyes(cv, eg, s, wr)
        draw_mouth(cv, cb, name, emo, wm, cx, ipd, col, wr, Wpx)
        for cvx, suf in ((cv, ""), (cb, "_beard")):
            if suf and name != "grandpa":
                continue
            o = np.concatenate([cvx.rgb, cvx.a[..., None]], axis=2)
            Image.fromarray((np.clip(o, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save("%s/%s%s.png" % (out_dir, emo, suf))
    print("GTEX", cfg["mode"], name)


if __name__ == "__main__":
    cfg = json.load(open(sys.argv[1]))
    for n in cfg["ink"]:
        make(n, cfg)
