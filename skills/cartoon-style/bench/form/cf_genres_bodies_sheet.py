"""4 rows = genres, columns = wide 9:16 | grandpa 3/4 | neighbour 3/4 | grandson full length -> ~/Desktop/cartoon-pipeline/styles/genres_compare_bodies_r6_1100.jpg  (python3 cf_genres_bodies_sheet.py)  [round 3; round 2 sheet is kept]"""
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.expanduser("~/Desktop/cartoon-pipeline/styles")
STY = [("feature-3d", "feature-3d  big 3D film"), ("tv-2d", "tv-2d  TV cartoon"), ("warm-ink", "warm-ink  ink + watercolour book"), ("soft-clay", "soft-clay  clay / stop-motion")]
W, cw = 1100, 275
try:
    font = ImageFont.load_default(size=13)
except TypeError:
    font = ImageFont.load_default()
rows = []
for st, lab in STY:
    fd = "%s/%s/frames_bodies" % (ROOT, st)
    ims = [Image.open("%s/%s.png" % (fd, n)).convert("RGB") for n in ("a_trio", "b_grandpa", "c_neighbor", "d_kid")]
    ims = [im.resize((cw, int(im.height * cw / im.width))) for im in ims]
    row = Image.new("RGB", (W, max(i.height for i in ims)))
    for k, im in enumerate(ims):
        row.paste(im, (k * cw, 0))
    ImageDraw.Draw(row).text((6, 4), lab, fill=(255, 255, 255), font=font)
    rows.append(row)
sheet = Image.new("RGB", (W, sum(r.height for r in rows)))
y = 0
for r in rows:
    sheet.paste(r, (0, y))
    y += r.height
out = ROOT + "/genres_compare_bodies_r6_1100.jpg"
sheet.save(out, quality=88)
print("sheet", out, sheet.size)
