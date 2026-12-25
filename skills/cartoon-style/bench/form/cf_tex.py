"""Face textures for variant B (run with a python that has numpy, scipy, pillow:  /usr/local/bin/python3 cf_tex.py spec.json outdir [preview.png]).
Features are drawn from code: pressed, tapered strokes (stroke_field.py distance field) + flat fills. One PNG per (style, character, emotion): neutral / surprise / laugh.
Layout follows the character's own landmarks (eye centres, eye radius, nose, mouth) in the decal's front-plane UV, so the drawing is warped with the head by apply_genre."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.expanduser("~/Desktop/stroke-lab"))
import stroke_field as SF  # noqa: E402

SS = 2


def hexrgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


class Canvas:
    def __init__(self, W, H):
        self.W, self.H = W, H
        self.rgb, self.a = np.zeros((H, W, 3)), np.zeros((H, W))

    def over(self, cov, rgb):
        a = np.clip(cov, 0, 1)
        oa = a + self.a * (1 - a)
        num = np.asarray(rgb)[None, None, :] * a[..., None] + self.rgb * (self.a * (1 - a))[..., None]
        self.rgb = np.where(oa[..., None] > 1e-6, num / np.maximum(oa, 1e-6)[..., None], 0)
        self.a = oa

    def poly(self, pts, rgb):
        im = Image.new("L", (self.W * SS, self.H * SS), 0)
        ImageDraw.Draw(im).polygon([(float(x) * SS, float(y) * SS) for x, y in pts], fill=255)
        self.over(np.asarray(im.resize((self.W, self.H), Image.BOX), np.float64) / 255, rgb)

    def mask_poly(self, pts):
        im = Image.new("L", (self.W * SS, self.H * SS), 0)
        ImageDraw.Draw(im).polygon([(float(x) * SS, float(y) * SS) for x, y in pts], fill=255)
        return np.asarray(im.resize((self.W, self.H), Image.BOX), np.float64) / 255

    def disc(self, c, r):
        y, x = np.mgrid[0:self.H, 0:self.W] + 0.5
        return np.clip(r - np.hypot(x - c[0], y - c[1]) + 0.5, 0, 1)

    def stroke(self, pts, rgb, wfun, mask=None):
        """Tapered pressure stroke along pts (px). wfun(u) = half width at arc parameter u in 0..1."""
        pts = np.asarray(pts, float)
        seg = np.hypot(*np.diff(pts, axis=0).T)
        s = np.r_[0, np.cumsum(seg)]
        k = max(int(s[-1] / 1.5), 8)
        uu = np.linspace(0, s[-1], k)
        p = np.c_[np.interp(uu, s, pts[:, 0]), np.interp(uu, s, pts[:, 1])]
        SF.width = wfun
        sd, _, _ = SF.field((self.H, self.W), p, uu / s[-1], np.zeros(2))
        cov = SF.clean(sd)
        self.over(cov if mask is None else cov * mask, rgb)


def press(w, entry=0.10, exit_from=0.55, exit_pow=2.0, exit_k=0.9):
    return lambda u: w * (np.clip(u / entry, 0, 1) ** 0.6) * (1 - np.clip((u - exit_from) / (1 - exit_from), 0, 1) ** exit_pow * exit_k) + 0.4


def sym(w, p=1.6):
    return lambda u: w * (1 - np.abs(2 * u - 1) ** p) ** 0.7 + 0.4


def draw_eye(cv, c, s, kind, r, col):
    ex, ey = c
    t = np.linspace(-1, 1, 40)
    X = ex + s * 1.30 * r * t
    flick = -0.14 * r * np.clip(t, 0, 1) ** 2
    if kind == "happy":
        tt = np.linspace(-1.12, 1.12, 40)
        arc = np.c_[ex + s * 1.30 * r * tt, ey - 0.50 * r * np.clip(1 - tt ** 2, 0, 1) ** 0.9 + 0.10 * r]
        cv.stroke(arc, col["ink"], sym(0.17 * r, 1.4))
        return
    top, bot = (0.80, 0.42) if kind == "open" else (1.02, 0.82)
    up = np.c_[X, ey - top * r * (1 - t ** 2) ** 0.85 + flick]
    lo = np.c_[X, ey + bot * r * (1 - t ** 2) ** 0.9 + flick]
    almond = np.vstack([up, lo[::-1]])
    cv.poly(almond, col["paper"])
    am = cv.mask_poly(almond)
    ir = (0.66 if kind == "open" else 0.56) * r
    ic = np.array([ex + s * 0.04 * r, ey + (0.02 if kind == "open" else 0.0) * r])
    cv.over(cv.disc(ic, ir) * am, col["iris"])
    cv.over(cv.disc(ic, ir * 0.48) * am, col["ink"])
    cv.over(cv.disc(ic + np.array([-0.30 * ir, -0.34 * ir]), 0.30 * ir) * am, col["paper"])
    cv.over(cv.disc(ic + np.array([0.34 * ir, 0.38 * ir]), 0.13 * ir) * am, col["paper"])
    tt = np.linspace(-1.08, 1.16, 40)
    lid = np.c_[ex + s * 1.30 * r * tt, ey - top * r * np.clip(1 - tt ** 2, 0, 1) ** 0.85 - 0.14 * r * np.clip(tt, 0, 2) ** 2]
    cv.stroke(lid, col["ink"], press(0.15 * r if kind == "open" else 0.11 * r, 0.12, 0.6, 2.0, 0.85))


def draw_brow(cv, c, s, emo, r, col):
    ex, ey = c
    lift = {"neutral": 0.0, "surprise": 0.95, "laugh": 0.35}[emo] * r
    arch = {"neutral": 0.22, "surprise": 0.40, "laugh": 0.30}[emo] * r
    tilt = {"neutral": 0.10, "surprise": -0.05, "laugh": 0.0}[emo] * r
    u = np.linspace(0, 1, 30)
    x = ex + s * r * (-1.05 + 2.55 * u)
    y = ey - (1.95 * r + lift) - arch * np.sin(np.pi * u) + tilt * (u - 0.2)
    cv.stroke(np.c_[x, y], col["brow"], press(0.30 * r, 0.14, 0.45, 1.5, 0.92))


def draw_nose(cv, N, cx, col):
    t = np.linspace(-1, 1, 30)
    p = np.c_[N[0] + 0.42 * cx * t, N[1] + 0.10 * cx * (1 - t ** 2) - 0.02 * cx]
    cv.stroke(p, col["ink"], sym(0.065 * cx, 2.2))


def draw_mouth(cv, M, cx, hh, emo, col):
    mx, my = M
    t = np.linspace(-1, 1, 40)
    D = 0.060 * hh
    if emo == "neutral":
        W = 0.80 * cx
        p = np.c_[mx + W * t, my - 0.16 * W * t ** 2]
        cv.stroke(p, col["ink"], sym(0.13 * cx, 2.0))
        return
    if emo == "surprise":
        W, h = 0.38 * cx, 0.5 * (D + 0.03 * hh)
        cy = my + 0.5 * D
        th = np.linspace(0, 2 * np.pi, 60)
        ring = np.c_[mx + W * np.cos(th), cy + h * np.sin(th)]
        cv.poly(np.c_[mx + (W + 0.085 * cx) * np.cos(th), cy + (h + 0.085 * cx) * np.sin(th)], col["lip"])
        cv.poly(ring, col["ink"])
        return
    W = 1.0 * cx
    top = np.c_[mx + W * t, my - 0.14 * W * t ** 2]
    bot = np.c_[mx + W * t, my - 0.14 * W * t ** 2 + 2.0 * D * np.clip(1 - np.abs(t) ** 2.2, 0, 1) ** 0.7]
    mouth = np.vstack([top, bot[::-1]])
    k = np.clip(1 - np.abs(t) ** 3, 0, 1)
    lipp = np.vstack([np.c_[mx + (W + 0.09 * cx) * t, top[:, 1] - 0.08 * cx * k], np.c_[mx + (W + 0.09 * cx) * t[::-1], bot[::-1, 1] + 0.10 * cx * k[::-1]]])
    cv.poly(lipp, col["lip"])
    cv.poly(mouth, col["ink"])
    mm = cv.mask_poly(mouth)
    tt = np.abs(t) < 0.85
    teeth = np.vstack([top[tt], (top[tt] + np.c_[0 * t[tt], 0.55 * D * np.clip(1 - (np.abs(t[tt]) / 0.85) ** 4, 0, 1)])[::-1]])
    cv.over(cv.mask_poly(teeth) * mm, col["paper"])
    cy = (bot[:, 1].max()) - 0.22 * D
    tg = np.linspace(0, 2 * np.pi, 50)
    cv.over(cv.mask_poly(np.c_[mx + 0.55 * W * np.cos(tg), cy + 0.62 * D * np.sin(tg)]) * mm, col["lip"])


def draw(spec, style, emo, char):
    W, H = spec["W"], spec["H"]
    cv = Canvas(W, H)
    ink, lip, paper = hexrgb(style["ink"]), hexrgb(style["lip"]), hexrgb(style["paper"])
    iris = np.array(spec["iris"]) * (1 - style["iris_mix"]) + ink * style["iris_mix"]
    col = dict(ink=ink, lip=lip, paper=paper, iris=iris, brow=np.array(spec["brow"]) if spec.get("brow_keep") else np.array(spec["brow"]) * (1 - style["brow_mix"]) + ink * style["brow_mix"])
    r = spec["re"] * 0.55
    cx = abs(spec["eyes"][0][1] - spec["eyes"][1][1]) / 2
    kind = {"neutral": "open", "surprise": "wide", "laugh": "happy"}[emo]
    for s, ex, ey in spec["eyes"]:
        draw_eye(cv, (ex, ey), s, kind, r, col)
        draw_brow(cv, (ex, ey), s, emo, r, col)
    draw_nose(cv, spec["nose"], cx, col)
    draw_mouth(cv, spec["mouth"], cx, spec["hh"], emo, col)
    out = np.concatenate([cv.rgb, cv.a[..., None]], axis=2)
    return (np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8)


def main(spec_path, outdir, preview=None):
    d = json.load(open(spec_path))
    tiles = []
    for sname, st in d["styles"].items():
        os.makedirs(os.path.join(outdir, sname), exist_ok=True)
        for key, spec in d["chars"].items():
            row = []
            for emo in ("neutral", "surprise", "laugh"):
                a = draw(spec, st, emo, key)
                Image.fromarray(a, "RGBA").save(os.path.join(outdir, sname, "%s_%s.png" % (key, emo)))
                bg = np.where(a[..., 3:4] > 0, a[..., :3], np.array([120, 120, 130], np.uint8))
                bg = (a[..., :3] * (a[..., 3:4] / 255.0) + np.array([200, 190, 175]) * (1 - a[..., 3:4] / 255.0)).astype(np.uint8)
                row.append(np.array(Image.fromarray(bg).resize((340, int(340 * spec["H"] / spec["W"])))))
            tiles.append((sname, np.concatenate(row, 1)))
    if preview:
        sn = [t for n, t in tiles if n == list(d["styles"])[0]]
        Image.fromarray(np.concatenate(sn, 0)).save(preview)


if __name__ == "__main__":
    main(*sys.argv[1:4])
