"""Pen, letter layout and output. Page space: y down, baseline at y=0, x-height 100."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline
from scipy.linalg import solve_banded
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
from letters2 import L
from caps2 import CAPS2

XH, SLANT, STRETCH, GAP = 100.0, 1.55, 1.12, .14
HAIR, SHADE, COLOR, STEP = .7, 5.0, "#A6192E", 2.0
CAP_WEIGHT = 1.1
CAP_HAIR = 1.8
TAPER, TIP = 90, .1  # samples over which a free end fades, and its final half-width
CUT_ZONE, SOFT = 24, 1.6  # rail samples rebuilt at a flat cut, and how much its corners are eased
U = np.array([-SLANT, 1.0]) / np.hypot(SLANT, 1.0)  # pressed downstroke direction
ATTACK = 1 / 34  # how fast pressure can grow per sample: a nib opens gradually, it never starts at full width
CUT_EDGE = .7  # how far the edge of a flat cut strays from straight
INK_ZONE, INK_AMP = 34, .13  # samples from a stroke end where the ink is uneven, and its size against the width


def to_page(p):
    p = np.asarray(p, float)
    return np.c_[(p[:, 0] * STRETCH + p[:, 1] * SLANT) * XH, -p[:, 1] * XH]


def spline(pts):
    p = np.array(pts, float)
    p = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-6]]
    t = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T) ** .5)]
    return CubicSpline(t, p, bc_type="natural")(np.linspace(0, t[-1], max(len(p) * 40, 80)))


def resample(p):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    keep = np.r_[True, np.diff(s) > 1e-9]
    q = np.arange(0, s[keep][-1], STEP)
    return np.c_[np.interp(q, s[keep], p[keep, 0]), np.interp(q, s[keep], p[keep, 1])]


def curvature(p, sigma=3):
    d = np.gradient(gaussian_filter1d(p, sigma, axis=0, mode="nearest"), axis=0)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    return np.gradient(a) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)


def fair(p, lam=2e8, r0=60.0):
    """Minimum-variation curve: penalises change of curvature, so long lines become Euler-spiral-like
    and wobbles vanish. Tight turns and both ends are held in place. Weight is per-point."""
    n = len(p)
    if n < 12:
        return p
    r = 1 / np.maximum(np.abs(curvature(p)), 1e-5)
    w = 1 + 200 * np.clip(r0 / r, 0, 3) ** 4 if r0 else np.ones(n)
    w[[0, -1]] = 1e9
    c = np.array([1.0, -3.0, 3.0, -1.0])
    ab = np.zeros((7, n))
    for a in range(4):
        for b in range(4):
            ab[3 + a - b, b:n - 3 + b] += lam * c[a] * c[b]
    ab[3] += w
    return solve_banded((3, 3), ab, w[:, None] * p)


def _attack(press):
    """Pressure may fall at once but grows only at ATTACK per sample. A cut start keeps its full width."""
    out = press.copy()
    for i in range(1, len(out)):
        out[i] = min(out[i], out[i - 1] + ATTACK)
    return gaussian_filter1d(out, 4, mode="nearest")


def _ink_noise(n, seed):
    """Smooth unevenness in -1..1, fading to nothing INK_ZONE samples from either end."""
    rng = np.random.default_rng(seed)
    raw = gaussian_filter1d(rng.normal(size=n), 5, mode="nearest") * 4 + gaussian_filter1d(rng.normal(size=n), 2, mode="nearest") * 1.2
    dist = np.minimum(np.arange(n), np.arange(n)[::-1]) / INK_ZONE
    return np.clip(raw, -1, 1) * np.clip(1 - dist, 0, 1) ** 2


class Stroke:
    def __init__(self, page, weight=1.0, taper=(False, False)):
        self.p = resample(page)
        self.k = np.full(len(self.p), float(weight))
        self.taper = taper
        self.hair = HAIR
        self.lift = 0.0  # extra width on the way up: a heavier hairline, for arms that must carry

    def copy(self):
        c = Stroke.__new__(Stroke)
        c.p, c.k, c.taper, c.hair, c.lift = self.p.copy(), self.k.copy(), self.taper, self.hair, self.lift
        return c

    def extended(self, pts, weight, at_start=False):
        """New stroke with pts appended (or, reversed, prepended); its free end tapers."""
        c = self.copy()
        extra = resample(pts)[1:]
        ks = np.full(len(extra), float(weight))
        if at_start:
            c.p, c.k = np.vstack([extra[::-1], c.p]), np.r_[ks, c.k]
            c.taper = (True, c.taper[1])
        else:
            c.p, c.k = np.vstack([c.p, extra]), np.r_[c.k, ks]
            c.taper = (c.taper[0], True)
        return c

    def tangent(self, at_start=False, n=14):
        q = self.p[:n] if at_start else self.p[-n:]
        d = (q[0] - q[-1]) if at_start else (q[-1] - q[0])
        return d / np.linalg.norm(d)

    def ink(self):
        d = np.gradient(self.p, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        press = gaussian_filter1d(np.clip(d @ U, 0, 1) ** 3, 5, mode="nearest")
        press = _attack(press)
        w = self.hair + SHADE * gaussian_filter1d(self.k, 20, mode="nearest") * press
        if self.lift:
            w = w + self.lift * gaussian_filter1d(np.clip(-d @ U, 0, 1) ** 2, 30, mode="nearest")
        limit = .75 / np.maximum(np.abs(curvature(self.p)), 1e-4)  # a pen cannot press through a tight turn
        limit = gaussian_filter1d(minimum_filter1d(limit, 15, mode="nearest"), 6, mode="nearest")
        w = np.minimum(w, np.maximum(limit, self.hair * .6))
        n = min(TAPER, len(w) // (3 if len(w) > 150 else 5))  # a short bar keeps its body
        fade = lambda x: x ** 3 * (x * (6 * x - 15) + 10)
        if self.taper[0]:
            w[:n] = TIP + (w[:n] - TIP) * fade(np.linspace(0, 1, n))
        if self.taper[1]:
            w[-n:] = TIP + (w[-n:] - TIP) * fade(np.linspace(1, 0, n))
        return self.p, d, w


def _page_stroke(pts, weight, taper_start, taper_end, lift=0.0):
    q = spline(pts) * XH
    s = Stroke(np.c_[q[:, 0], -q[:, 1]], weight, (taper_start, taper_end))
    s.hair = HAIR * CAP_HAIR  # a capital's thin strokes are part of the letter: they must carry at a glance
    s.lift = lift
    return s


def layout(word):
    """Letters on the page as strokes. Returns strokes, dots and how many strokes the capital has."""
    out, dots, x, cur, ncap = [], [], 0.0, None, 0
    drawn = []
    if not word or not all(ch in L for ch in word):
        bad = sorted({ch for ch in word if ch not in L})
        raise SystemExit(f"Only one Latin word is supported; cannot write {bad or word!r}")
    for ch in word:
        if ch in CAPS2:
            drawn = [_page_stroke(*st) for st in CAPS2[ch]["strokes"]]
            x = CAPS2[ch]["adv"] / STRETCH
            continue
        if ch not in L:
            raise SystemExit(f"no letter '{ch}' yet")
        e = L[ch]
        sts = [[(x + a, b) for a, b in st] for st in e[0]]
        if len(e) > 3 and e[3]:
            dots += [(x + a, b) for a, b in e[3]]
        if e[2] == "cap":
            out += sts
            ncap = len(sts)
        else:
            if cur is not None and e[2] == "cusp":
                out.append(cur + [sts[0][0]])
            elif cur is not None:
                sts[0] = cur + sts[0]
            out += sts[:-1]
            cur = sts[-1]
        if len(e) > 4:
            out.append(("thin", [(x + a, b) for a, b in e[4]]))
        x += e[1] + GAP
    if cur is not None:
        if word[-1] in "gjpqyfz":  # a final descender stays open, so the tail can leave from it
            own = len(cur) - len(L[word[-1]][0][-1])
            low = next((i for i, q in enumerate(cur) if i >= own and q[1] < -1), None)
            cur = cur[:low + 1] if low is not None else cur
        out.append(cur)
    strokes = list(drawn)
    ncap = ncap or 0
    for i, st in enumerate(out):
        thin = isinstance(st, tuple)
        taper = (True, True) if thin else (False, False)
        strokes.append(Stroke(to_page(spline(st[1] if thin else st)), 0 if thin else (1 if i >= ncap else (CAP_WEIGHT if i == ncap - 1 else .45)), taper))
        strokes[-1].p = fair(strokes[-1].p, 3e3, 0)  # eases the tight turns a steep slant makes at the baseline
        if not thin:  # a hairline running into a stem stops inside it, so nothing pokes past the stem's clean cut
            _, _, w = strokes[-1].ink()
            strokes[-1].p = strokes[-1].p[(3 if w[0] < 1.6 else 0):(-3 if w[-1] < 1.6 else None)]
            strokes[-1].k = np.full(len(strokes[-1].p), strokes[-1].k[0])
            if i == 0 and w[0] < 1.6:  # the word's first hairline starts free, so it fades in
                strokes[-1].taper = (True, False)
    if len(strokes) > len(drawn):
        strokes[-1].taper = (strokes[-1].taper[0], True)
    return strokes, dots, (len(drawn) if drawn else ncap), bool(drawn)


def _trim(rail, d, y):
    """Run a rail's end straight along d up to the horizontal line at y, keeping its sample count."""
    z = rail[-CUT_ZONE:]
    keep = z[np.sign(d[1]) * (z[:, 1] - y) < 0]
    if not len(keep):
        return rail
    hit = keep[-1] + d * (y - keep[-1, 1]) / d[1]
    z2 = np.vstack([keep, hit])
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(z2, axis=0).T))]
    q = np.linspace(0, s[-1], len(z))
    return np.vstack([rail[:-CUT_ZONE], np.c_[np.interp(q, s, z2[:, 0]), np.interp(q, s, z2[:, 1])]])


def outline(s):
    """Both rails plus (flat at start, flat at end). A pressed end is cut cleanly along a horizontal."""
    p, d, w = s.ink()
    n = np.c_[-d[:, 1], d[:, 0]]
    seed = int(abs(p[0, 0] * 7 + p[0, 1] * 13)) % 2 ** 31
    amp = INK_AMP * w[:, None]
    left = p + n * (w[:, None] + amp * _ink_noise(len(p), seed)[:, None])
    right = p - n * (w[:, None] + amp * _ink_noise(len(p), seed + 1)[:, None])
    big = len(p) > CUT_ZONE * 2
    flat_a = big and w[0] > 1.6 and abs(d[0, 1]) > .2
    flat_b = big and w[-1] > 1.6 and abs(d[-1, 1]) > .2
    if flat_b:
        left, right = _trim(left, d[-1], p[-1, 1]), _trim(right, d[-1], p[-1, 1])
    if flat_a:
        left, right = _trim(left[::-1], -d[0], p[0, 1])[::-1], _trim(right[::-1], -d[0], p[0, 1])[::-1]
    return left, right, flat_a, flat_b


def _cap(a, b, flat):
    """Across the end of a stroke, from rail end a to rail end b; flat cuts get eased corners."""
    f = lambda q: f"{q[0]:.2f} {q[1]:.2f}"
    if not flat:
        return "L" + f(b)
    t = min(.2, SOFT / (np.linalg.norm(b - a) + 1e-9))
    v = b - a
    out = np.array([v[1], -v[0]]) / (np.linalg.norm(v) + 1e-9)
    rng = np.random.default_rng(int(abs(a[0] * 7 + a[1] * 13)) % 2 ** 31)
    m1, m2 = rng.uniform(-CUT_EDGE, CUT_EDGE, 2)  # the nib never leaves a ruler-straight edge
    return ("Q" + f(a) + " " + f(a + v * t) + "C" + f(a + v * .36 + out * m1) + " " + f(a + v * .66 + out * m2) + " " + f(b - v * t)
            + "Q" + f(b) + " " + f(b))


def _curve(l):
    f = lambda q: f"{q[0]:.2f} {q[1]:.2f}"
    s = ""
    for i in range(len(l) - 1):
        a, b, c, e = l[max(i - 1, 0)], l[i], l[i + 1], l[min(i + 2, len(l) - 1)]
        s += "C" + f(b + (c - a) / 6) + " " + f(c - (e - b) / 6) + " " + f(c)
    return s


def render(strokes, dots, out, png_scale=1.0):
    """Writes OUT.svg and OUT.png."""
    sides = [outline(s) for s in strokes]
    pts = np.vstack([np.vstack(x[:2]) for x in sides])
    lo, hi = pts.min(0) - 10, pts.max(0) + 10
    size = hi - lo
    paths = []
    for l, r, fa, fb in sides:
        rr = r[::-1]
        paths.append(f'<path d="M{l[0][0]:.2f} {l[0][1]:.2f}{_curve(l)}{_cap(l[-1], r[-1], fb)}{_curve(rr)}{_cap(r[0], l[0], fa)}Z"/>')
    dp = to_page(dots) if dots else []
    dd = "".join(f'<ellipse cx="{p[0]:.1f}" cy="{p[1]:.1f}" rx="6.5" ry="4" transform="rotate(-26 {p[0]:.1f} {p[1]:.1f})"/>' for p in dp)
    with open(out + ".svg", "w") as fh:
        fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{size[0]:.0f}" height="{size[1]:.0f}" '
                 f'viewBox="{lo[0]:.1f} {lo[1]:.1f} {size[0]:.1f} {size[1]:.1f}">\n<g fill="{COLOR}">\n' + "\n".join(paths) + dd + "\n</g>\n</svg>\n")
    R = 3
    im = Image.new("L", tuple((size * R).astype(int)), 255)
    dr = ImageDraw.Draw(im)
    for l, r, *_ in sides:
        for i in range(len(l) - 1):
            dr.polygon([tuple((q - lo) * R) for q in (l[i], l[i + 1], r[i + 1], r[i])], fill=0)
    for p in dp:
        dr.ellipse([(p[0] - lo[0] - 6) * R, (p[1] - lo[1] - 4) * R, (p[0] - lo[0] + 6) * R, (p[1] - lo[1] + 4) * R], fill=0)
    im = im.resize((int(size[0] * png_scale), int(size[1] * png_scale)), Image.LANCZOS)
    im.save(out + ".png")
    return im
