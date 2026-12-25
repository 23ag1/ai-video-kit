"""Coverage of a baked tile: share of relief pixels per cell inside the vignette oval.

blender -b -P src/density.py -- height.png [height2.png ...]
Prints the total share inside the oval and a grid (2 x 2 units per cell) with
coverage in percent; '.' marks cells outside the oval. Low cells inside = holes.
"""
import sys
import bpy
import numpy as np

W, H = 16.0, 12.0
OVAL = (6.6, 5.0)          # half-axes of the vignette interior
THR = 0.02                 # height above the wall that counts as relief


def load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[::-1, :, 0]          # row 0 = top


def report(path):
    hmap = load(path)
    h, w = hmap.shape
    ys, xs = np.mgrid[0:h, 0:w]
    x = (xs + 0.5) / w * W - W / 2
    y = H / 2 - (ys + 0.5) / h * H
    inside = (x / OVAL[0]) ** 2 + (y / OVAL[1]) ** 2 <= 1
    rel = hmap > THR
    print(f"{path}: oval cover {100 * rel[inside].mean():.0f}%  "
          f"outside {100 * rel[~inside].mean():.1f}%")
    for gy in np.arange(5, -6, -2):                   # cell centres y = 5..-5
        row = []
        for gx in np.arange(-7, 8, 2):                # x = -7..7
            cell = (abs(x - gx) < 1) & (abs(y - gy) < 1)
            m = cell & inside
            row.append("  . " if m.sum() < cell.sum() * 0.5 else f"{100 * rel[m].mean():3.0f} ")
        print(f"  y{gy:+.0f} " + "".join(row))


for p in sys.argv[sys.argv.index("--") + 1:]:
    report(p)
