"""Ink on paper as a post pass over stroke coverage (no simulation, all closed-form fields).

paper height h(x,y): fBm + long fibres          -> granulation: pigment settles in the valleys
edge darkening: pigment drifts to the wet edge  -> darker rim inside the stroke
bleed: the wet edge creeps outward along fibres -> soft, slightly feathered boundary
Run: python ink_paper.py out.png   (reuses the stroke from stroke_field.py)
"""
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

import stroke_field as sf


def paper(shape, seed=3):
    rng = np.random.default_rng(seed)
    h = np.zeros(shape)
    for k, amp in ((48, 0.35), (16, 0.25), (5, 0.25), (1.6, 0.15)):  # fBm octaves (blur radius, weight)
        h += gaussian_filter(rng.standard_normal(shape), k) * amp / gaussian_filter(rng.standard_normal(shape), k).std()
    from scipy.ndimage import rotate
    fib = np.zeros(shape)
    big = (int(max(shape) * 1.5),) * 2
    for ang in rng.uniform(0, 180, 5):                                 # fibres in random directions
        f = gaussian_filter(rng.standard_normal(big), (0.7, 7)) * (rng.random(big) < 0.5)
        f = rotate(f, ang, reshape=False, order=1)
        y0, x0 = (big[0] - shape[0]) // 2, (big[1] - shape[1]) // 2
        fib += f[y0:y0 + shape[0], x0:x0 + shape[1]]
    h += 0.22 * fib / fib.std()
    return (h - h.min()) / (h.max() - h.min())


def ink_on_paper(cov, h, granulate=0.55, rim=0.9, bleed=1.6, body=0.78, tex=None):
    """cov: 0..1 ink coverage from the stroke field. Returns ink density 0..1."""
    wet = gaussian_filter(cov, bleed)
    wet = np.clip((wet - 0.25 + 0.35 * (h - 0.5)) / 0.12, 0, 1)        # boundary feathered by the paper
    wet = np.maximum(wet, cov)
    inner = gaussian_filter(wet, 4.0)
    edge = np.clip(wet - inner, 0, 1) * wet                            # positive just inside the edge
    base = wet * body if tex is None else np.maximum(tex, wet * body * 0.25)  # keep the brush's own density
    dens = base * (1 + rim * edge * 2.2) + rim * edge * 0.3            # body + darker rim
    dens *= 1 - granulate * (h - 0.5) * wet                            # pigment pools in valleys
    return np.clip(dens, 0, 1)


def main(out):
    p, u = sf.centerline()
    length_px = np.sum(np.hypot(*np.diff(p, axis=0).T))
    H, W = sf.H, sf.W
    panel = W // 3
    h = paper((H, W))

    sd, _, _ = sf.field((H, W), p, u, np.array([panel * 0.5, H * 0.5]))
    a_clean = sf.clean(sd)
    sd2, _, _ = sf.field((H, W), p, u, np.array([panel * 1.5, H * 0.5]))
    a_paper = ink_on_paper(sf.clean(sd2), h)
    a_tex = sf.passes((H, W), p, u, np.array([panel * 2.5, H * 0.5]), lambda d, uu, vv: sf.inked(d, uu, vv, length_px))
    a_both = ink_on_paper(a_tex, h, granulate=0.4, rim=0.5, bleed=0.8, tex=a_tex)

    x = np.arange(W)
    alpha = np.where(x < panel, a_clean * 0.9, np.where(x < 2 * panel, a_paper, a_both))
    paper_rgb = sf.PAPER * (1 - 0.06 * (h[..., None] - 0.5))          # the paper itself shows its grain
    rgb = paper_rgb * (1 - alpha[..., None]) + sf.INK * alpha[..., None]
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    for i, label in enumerate(["B: field, clean", "D: + paper (grain, rim, bleed)", "E: ink texture + paper"]):
        dr.text((i * panel + 16, 14), label, fill=(60, 50, 40))
    img.save(out)
    print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ink_paper.png")
