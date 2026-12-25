"""Montage: python3 sheet_v7.py out.jpg COLS CELLW file1 file2 ...  (rows fill left to right). Final sheet: python3 sheet_v7.py --final [tag]"""
import sys, os
from PIL import Image, ImageDraw
FR = os.path.expanduser("~/Desktop/cartoon-pipeline/_work/v7/frames")
if sys.argv[1] == "--final":
    tag = sys.argv[2] if len(sys.argv) > 2 else "heads_v7"
    files = ["%s/%s_%s_%s.png" % (FR, tag, n, v) for n in ("grandpa", "neighbour", "kid") for v in ("front", "q3", "profile", "q3s")]
    out, cols, cw = os.path.expanduser(sys.argv[3] if len(sys.argv) > 3 else "~/Desktop/cartoon-pipeline/cast_v7/heads_v7_1100.jpg"), 4, int(os.environ.get("CELLW", 270))
else:
    out, cols, cw = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); files = sys.argv[4:]
ims = [Image.open(f).convert("RGB") for f in files]
ch = int(cw * ims[0].height / ims[0].width)
gap = 4
rows = (len(ims) + cols - 1) // cols
M = Image.new("RGB", (cols * cw + (cols + 1) * gap, rows * ch + (rows + 1) * gap), (40, 38, 36))
for i, im in enumerate(ims):
    r, c = divmod(i, cols)
    M.paste(im.resize((cw, ch), Image.LANCZOS), (gap + c * (cw + gap), gap + r * (ch + gap)))
os.makedirs(os.path.dirname(out), exist_ok=True)
M.save(out, quality=92)
print(out, M.size)
