"""Montage for review: Blender -b -P view.py -- out.jpg W cols file1 file2 ...  (tiles resized to W/cols wide, <=1100 total)."""
import sys
import numpy as np
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__))))
import cs_sheet as SH
a = sys.argv[sys.argv.index("--") + 1:]
out, W, cols, files = a[0], int(a[1]), int(a[2]), a[3:]
tw = W // cols
tiles = [SH.load(f, tw) for f in files]
h = max(t.shape[0] for t in tiles)
rows = []
for i in range(0, len(tiles), cols):
    r = tiles[i:i + cols]
    r = [np.pad(t, ((0, h - t.shape[0]), (0, 0), (0, 0))) for t in r] + [np.zeros((h, tw, 3))] * (cols - len(r))
    rows.append(np.concatenate(r, 1))
SH.save_jpg(np.concatenate(rows, 0), out)
print("VIEW", out)
