"""v7 sheets (system python3 + PIL): ruler on the ortho front panel, silhouette IoU, 1100 px wide sheet.
usage: /usr/local/bin/python3 v7_sheet.py <workdir> <out.jpg> [numbers.json]"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

wd, outj = sys.argv[1], sys.argv[2]
num_out = sys.argv[3] if len(sys.argv) > 3 else None
NAMES = ("grandpa", "neighbour", "kid")
XPOS = {"grandpa": -1.3, "neighbour": 0.0, "kid": 1.15}
RUL = {"grandpa": 0.70, "neighbour": 0.52, "kid": 0.42}
M = json.load(open(wd + "/_metrics.json"))
P = {k: Image.open("%s/_p%s.png" % (wd, v)).convert("RGB") for k, v in (("f", "1_front"), ("q", "2_q"), ("s", "3_sil"), ("t", "4_story"))}
font = ImageFont.load_default(size=15)
fsm = ImageFont.load_default(size=13)
PXM = 250.0
CZ = PXM * float(np.cos(np.radians(8)))
ypx = lambda z: 250 - (z - 0.85) * CZ
d = ImageDraw.Draw(P["f"])
for n in NAMES:
    H, hh = M[n]["H_m"], M[n]["height_in_H"]
    x = 550 + (XPOS[n] - RUL[n]) * PXM
    d.line([(x, ypx(0)), (x, ypx(hh * H))], fill=(40, 28, 20), width=2)
    for k in range(0, int(hh) + 1):
        y = ypx(k * H)
        d.line([(x - 7, y), (x + 7, y)], fill=(40, 28, 20), width=2)
        d.text((x - 26, y - 9), "%dH" % k if k else "0", fill=(40, 28, 20), font=fsm)
    d.line([(x - 4, ypx(hh * H)), (x + 4, ypx(hh * H))], fill=(180, 40, 30), width=2)
    d.text((x + 8, ypx(hh * H) - 10), "%.2f H" % hh, fill=(180, 40, 30), font=font)
# ---- silhouettes
sil = np.array(P["s"].convert("L")) < 128
cut = [0, int(550 + (XPOS["grandpa"] + XPOS["neighbour"]) / 2 * PXM), int(550 + (XPOS["neighbour"] + XPOS["kid"]) / 2 * PXM), 1100]
crops = {}
for i, n in enumerate(NAMES):
    m = sil[:, cut[i]:cut[i + 1]]
    ys, xs = np.where(m)
    crops[n] = m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
rows = np.where(sil.any(1))[0]
y0, y1 = max(rows.min() - 12, 0), min(rows.max() + 12, sil.shape[0])


def place(mask, W, Hc):
    cx = int(np.average(np.where(mask.any(0))[0], weights=mask.sum(0)[mask.any(0)]))
    c = np.zeros((Hc, W), bool)
    x0 = W // 2 - cx
    h, w = mask.shape
    xa, xb = max(x0, 0), min(x0 + w, W)
    c[Hc - h:, xa:xb] = mask[:, xa - x0:xb - x0]
    return c


def iou(a, b):
    return float((a & b).sum() / max((a | b).sum(), 1))


def norm(mask, h=400):
    im = Image.fromarray(mask.astype(np.uint8) * 255).resize((max(int(mask.shape[1] * h / mask.shape[0]), 1), h), Image.NEAREST)
    return np.array(im) > 127


Wc = 2 * max(c.shape[1] for c in crops.values()) + 20
Hc = max(c.shape[0] for c in crops.values()) + 4
nrm = {n: norm(c) for n, c in crops.items()}
Wn = 2 * max(c.shape[1] for c in nrm.values()) + 20
res_true, res_norm = {}, {}
pairs = [("grandpa", "neighbour"), ("grandpa", "kid"), ("neighbour", "kid")]
for a, b in pairs:
    res_true["%s_%s" % (a, b)] = round(iou(place(crops[a], Wc, Hc), place(crops[b], Wc, Hc)), 3)
    res_norm["%s_%s" % (a, b)] = round(iou(place(nrm[a], Wn, 404), place(nrm[b], Wn, 404)), 3)
print("IOU true scale", res_true, "height-normalised", res_norm)
S = P["s"].crop((0, y0, 1100, y1))
ds = ImageDraw.Draw(S)
ds.text((12, 8), "IoU true scale  " + "  ".join("%s %.2f" % (k.replace("_", "/"), v) for k, v in res_true.items()), fill=(60, 60, 60), font=font)
ds.text((12, 28), "IoU height-normalised  " + "  ".join("%s %.2f" % (k.replace("_", "/"), v) for k, v in res_norm.items()), fill=(60, 60, 60), font=font)
labels = {"f": "A  lineup front, ortho, ruler in head heights H", "q": "B  lineup 3/4", "t": "D  story: greeting / teapot / buns"}
ims = []
for k, im in (("f", P["f"]), ("q", P["q"]), ("s", S), ("t", P["t"])):
    if k in labels:
        dd = ImageDraw.Draw(im)
        dd.rectangle([8, im.height - 28, 8 + 8 * len(labels[k]) + 8, im.height - 8], fill=(238, 228, 212))
        dd.text((14, im.height - 26), labels[k], fill=(50, 40, 30), font=font)
    ims.append(im)
import os
if os.path.exists(wd + "/_p5_close0.png"):
    E = Image.new("RGB", (1100, 520))
    for i in range(3):
        E.paste(Image.open("%s/_p5_close%d.png" % (wd, i)).convert("RGB"), (i * 367, 0))
    dd = ImageDraw.Draw(E)
    dd.rectangle([8, 492, 330, 512], fill=(238, 228, 212))
    dd.text((14, 494), "E  story close-ups (joint deformation check)", fill=(50, 40, 30), font=font)
    ims.append(E)
H = sum(i.height for i in ims)
sheet = Image.new("RGB", (1100, H))
y = 0
for im in ims:
    sheet.paste(im, (0, y))
    y += im.height
sheet.save(outj, quality=90)
print("SHEET", outj, sheet.size)
if num_out:
    out = {"heads": M["heads"], "note": "belly_minus_chest_depth_in_H = front-most depth at the waist band minus at the chest band, profile, rest pose (<= 0 means no belly); shoulder width measured over the shoulder band incl. sleeves; heights from the top of the head objects.",
           "silhouette_iou_true_scale": res_true, "silhouette_iou_height_normalised": res_norm}
    for n in NAMES:
        out[n] = {k: v for k, v in M[n].items()}
    json.dump(out, open(num_out, "w"), indent=1)
