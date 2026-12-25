"""Stroke as a field vs stroke as offset rails — same centerline, same pressure.

Field method: for every pixel find the nearest point of the centerline (arc length u, signed offset v).
The pixel is ink where |v| < width(u). Within a stroke coverage is united by MAX, the stroke is composited
once. Ink texture is a function of (u, v), so it needs no extra geometry.
Run: python stroke_field.py out.png
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

W, H = 1500, 560
PAPER = np.array([0.96, 0.94, 0.89])
INK = np.array([0.10, 0.09, 0.08])


# ---------- centerline + pressure (shared by both methods) ----------
def centerline(n=900):
    """A trochoid: two tight loops where the width exceeds the turning radius."""
    t = np.linspace(0.6, 4 * np.pi - 0.6, n)
    a, b = 30.0, 84.0
    p = np.c_[a * t - b * np.sin(t), -b * np.cos(t)]
    p -= p.mean(0)
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    return p, s / s[-1]


def width(u):
    """Pressed entry, full body, lifted tapered exit (same profile family as inkLine's press)."""
    entry = np.clip(u / 0.08, 0, 1) ** 0.6
    lift = 1 - np.clip((u - 0.55) / 0.45, 0, 1) ** 2.2 * 0.92
    return 2.0 + 20.0 * entry * lift


# ---------- smooth value noise (for ink texture) ----------
_rng = np.random.default_rng(7)
_PERM = _rng.random(4096)


def vnoise(x, y):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    cell = lambda i, j: _PERM[((i * 374761393) ^ (j * 668265263)) % 4096]
    a, b, c, d = cell(xi, yi), cell(xi + 1, yi), cell(xi, yi + 1), cell(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


# ---------- method A: offset rails (what both skills do now) ----------
def rails(img, p, u, offset):
    d = np.gradient(p, axis=0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    nrm = np.c_[-d[:, 1], d[:, 0]]
    w = width(u)[:, None]
    q = p + offset
    left, right = q + nrm * w, q - nrm * w
    poly = [tuple(x) for x in np.vstack([left, right[::-1]])]
    body = Image.new("L", img.size, 0)
    ImageDraw.Draw(body).polygon(poly, fill=150)  # pale body, like ink.js ramp(.6)
    core = Image.new("L", img.size, 0)
    cl, cr = q + nrm * w * 0.35 + nrm * w * 0.1, q - nrm * w * 0.15
    ImageDraw.Draw(core).polygon([tuple(x) for x in np.vstack([cl, cr[::-1]])], fill=120)
    a = 1 - (1 - np.asarray(body) / 255) * (1 - np.asarray(core) / 255)  # two alpha layers stack
    return a


# ---------- method B: the stroke as a field ----------
def field(shape, p, u, offset, shade=None):
    """Signed distance to a chain of tapered capsules, plus (u, v) of the nearest point.
    With `shade(d, u, v) -> alpha`, every capsule shades its own pixels and the stroke is their MAX:
    overlaps never switch texture abruptly, the wetter layer simply shows through (as real ink does)."""
    acc = np.zeros(shape)
    h, w_ = shape
    sd = np.full(shape, 1e9)
    uu = np.zeros(shape)
    vv = np.zeros(shape)
    r = width(u)
    q = p + offset
    for i in range(len(q) - 1):
        a, b = q[i], q[i + 1]
        r0, r1 = r[i], r[i + 1]
        pad = max(r0, r1) + 2
        x0, x1 = int(max(0, min(a[0], b[0]) - pad)), int(min(w_, max(a[0], b[0]) + pad + 1))
        y0, y1 = int(max(0, min(a[1], b[1]) - pad)), int(min(h, max(a[1], b[1]) + pad + 1))
        if x0 >= x1 or y0 >= y1:
            continue
        ys, xs = np.mgrid[y0:y1, x0:x1] + 0.5
        ab = b - a
        L2 = ab @ ab + 1e-12
        t = np.clip(((xs - a[0]) * ab[0] + (ys - a[1]) * ab[1]) / L2, 0, 1)
        cx, cy = a[0] + t * ab[0], a[1] + t * ab[1]
        dist = np.hypot(xs - cx, ys - cy)
        d = dist - (r0 + (r1 - r0) * t)
        side = np.sign(ab[0] * (ys - a[1]) - ab[1] * (xs - a[0]))
        if shade is not None:
            uloc = u[i] + (u[i + 1] - u[i]) * t
            vloc = side * dist / np.maximum(r0 + (r1 - r0) * t, 1e-6)
            np.maximum(acc[y0:y1, x0:x1], shade(d, uloc, vloc), out=acc[y0:y1, x0:x1])
        sub = sd[y0:y1, x0:x1]
        better = d < sub
        sub[better] = d[better]
        uu[y0:y1, x0:x1][better] = (u[i] + (u[i + 1] - u[i]) * t)[better]
        vv[y0:y1, x0:x1][better] = (side * dist / np.maximum(r0 + (r1 - r0) * t, 1e-6))[better]
    return (sd, uu, vv) if shade is None else acc


def passes(shape, p, u, offset, shade, chunk_widths=3.0):
    """Texture per pass: inside a chunk the nearest point wins (no fill-in between neighbours), across chunks
    the max wins (a crossing shows both passes, no switch seam). A chunk is a few widths long, too short to
    cover itself, and texture is continuous in u, so chunk borders don't show."""
    seg = np.hypot(*np.diff(p, axis=0).T)
    s = np.r_[0, np.cumsum(seg)]
    step = chunk_widths * 2 * width(u).max()
    cuts = np.searchsorted(s, np.arange(0, s[-1], step))
    acc = np.zeros(shape)
    for a, b in zip(cuts, list(cuts[1:]) + [len(p) - 1]):
        lo, hi = max(a - 1, 0), min(b + 2, len(p))  # one shared segment so chunks meet without a gap
        sd, uu, vv = field(shape, p[lo:hi], u[lo:hi], offset)
        np.maximum(acc, shade(sd, uu, vv), out=acc)
    return acc


def clean(sd):
    return np.clip(0.5 - sd, 0, 1)  # 1-px analytic antialiasing from the distance


def inked(sd, uu, vv, length_px):
    """Ink texture as a function of stroke coordinates: core toward the tip side, dry streaks at the exit."""
    cov = clean(sd)
    tip = 1 - np.clip((vv + 0.2) / 1.2, 0, 1) ** 1.5          # darker core shifted to one side
    density = 0.55 + 0.45 * tip
    dry = np.clip((uu - 0.45) / 0.5, 0, 1) ** 1.3 * 0.85       # the brush runs dry toward the exit
    streak = vnoise(uu * length_px / 90.0, vv * 9.0 + 50) * 0.85 + vnoise(uu * length_px / 14.0, vv * 9.0 + 90) * 0.15
    hairs = np.clip((streak - dry * 0.8) / 0.06, 0, 1)         # soft rim on every streak
    edge = np.clip(0.5 - (np.abs(vv) - 1) * 12, 0, 1)          # (vv is in width units)
    return cov * density * np.where(dry > 0, hairs, 1.0) * np.maximum(edge, 0)


def composite(alpha):
    return PAPER * (1 - alpha[..., None]) + INK * alpha[..., None]


def main(out):
    p, u = centerline()
    length_px = np.sum(np.hypot(*np.diff(p, axis=0).T))
    panel = W // 3
    alphas = np.zeros((H, W))

    alphas = np.maximum(alphas, rails(Image.new("L", (W, H)), p, u, np.array([panel * 0.5, H * 0.5])))
    sd, uu, vv = field((H, W), p, u, np.array([panel * 1.5, H * 0.5]))
    mid = (np.arange(W) >= panel) & (np.arange(W) < 2 * panel)
    alphas[:, mid] = np.maximum(alphas[:, mid], clean(sd)[:, mid] * 0.9)
    acc = passes((H, W), p, u, np.array([panel * 2.5, H * 0.5]), lambda d, uu_, vv_: inked(d, uu_, vv_, length_px))
    right = np.arange(W) >= 2 * panel
    alphas[:, right] = np.maximum(alphas[:, right], acc[:, right])

    img = Image.fromarray((composite(alphas) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    for i, label in enumerate(["A: offset rails (now)", "B: field, clean", "C: field + ink texture"]):
        dr.text((i * panel + 16, 14), label, fill=(60, 50, 40))
        if i:
            dr.line([(i * panel, 0), (i * panel, H)], fill=(200, 190, 175), width=1)
    img.save(out)
    print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stroke_field.png")
