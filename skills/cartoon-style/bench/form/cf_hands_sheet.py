"""Round 4 hand crops: r3 (top) vs r4 (bottom) for hanging / on the table / teapot grip / basket -> ~/Desktop/cartoon-pipeline/styles/<style>/hands_r4_1100.jpg  (python3 cf_hands_sheet.py <style>)
Boxes come from frames_bodies/hand_px.json (projection of the hand vertices); the r3 row uses the same boxes on frames_bodies_r3 (same poses, the wrist did not move)."""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.expanduser("~/Desktop/cartoon-pipeline/styles")
style = sys.argv[1]
d4, d3 = "%s/%s/frames_bodies" % (ROOT, style), "%s/%s/frames_bodies_r4" % (ROOT, style)
px = json.load(open(d4 + "/hand_px.json"))
CELL, GAP = 266, 6
COLS = [("hanging", "e_lineup", "grandpa-1"), ("on the table", "b_grandpa", "grandpa+1"), ("teapot grip", "c_neighbor", "neighbor-1"), ("basket", "d_kid", "kid+1")]
try:
    font = ImageFont.load_default(size=14)
except TypeError:
    font = ImageFont.load_default()


def crop(img, box, pad=0.28):
    x0, y0, x1, y1 = box
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    r = 0.5 * max(x1 - x0, y1 - y0) * (1 + 2 * pad)
    r = min(r, 0.5 * min(img.size))
    cx, cy = min(max(cx, r), img.size[0] - r), min(max(cy, r), img.size[1] - r)                # keep the window inside the frame
    return img.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((CELL, CELL), Image.LANCZOS)


W = 4 * CELL + 5 * GAP
sheet = Image.new("RGB", (W, 2 * CELL + 3 * GAP + 24), (20, 20, 24))
dr = ImageDraw.Draw(sheet)
for ci, (lab, tag, key) in enumerate(COLS):
    box = px[tag][key]
    for ri, dd in enumerate((d3, d4)):
        im = Image.open("%s/%s.png" % (dd, tag)).convert("RGB")
        sheet.paste(crop(im, box), (GAP + ci * (CELL + GAP), 24 + GAP + ri * (CELL + GAP)))
    dr.text((GAP + ci * (CELL + GAP) + 4, 4), lab + (" (r4 top, r5 bottom)" if ci == 0 else ""), fill=(235, 235, 235), font=font)
out = "%s/%s/hands_r6_1100.jpg" % (ROOT, style)
sheet.save(out, quality=90)
print("HANDS sheet", out, sheet.size)
