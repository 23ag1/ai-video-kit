"""--bodies sheet (round 6): line-up front + wide shot 9:16 + line-up 3/4 + numbers -> ~/Desktop/cartoon-pipeline/styles/<style>/cast_sheet_bodies_r6_1100.jpg  (python3 cf_cast_body_sheet.py <style>)"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.expanduser("~/Desktop/cartoon-pipeline/styles")
style = sys.argv[1]
SUF = os.environ.get("CF_SUF", "")
fd = "%s/%s/frames_bodies%s" % (ROOT, style, SUF)
W = 1100
try:
    font = ImageFont.load_default(size=13)
except TypeError:
    font = ImageFont.load_default()
info = json.load(open(fd + "/info_bodies.json")) if os.path.exists(fd + "/info_bodies.json") else {}


def open_(n):
    return Image.open("%s/%s.png" % (fd, n)).convert("RGB")


line = open_("e_lineup")
line = line.resize((W, int(line.height * W / line.width)))
wide = open_("a_trio")
wa = 450
wide = wide.resize((wa, int(wide.height * wa / wide.width)))
l34 = open_("e_lineup34")
rw = W - wa
l34 = l34.resize((rw, int(l34.height * rw / l34.width)))
row = Image.new("RGB", (W, wide.height), (20, 20, 24))
row.paste(wide, (0, 0))
row.paste(l34, (wa, 0))
d = ImageDraw.Draw(row)
txt = []
if info:
    hd = info.get("heads", {})
    txt.append("heads, crown/H (with hair): " + "  ".join("%s %.2f (%.2f)" % (k, v["heads_crown"], v["heads_with_hair"]) for k, v in hd.items()))
    txt.append("silhouette IoU, shape (bbox-normalised): " + "  ".join("%s %.2f" % kv for kv in info.get("iou_shape", {}).items()))
    txt.append("silhouette IoU, true size: " + "  ".join("%s %.2f" % kv for kv in info.get("iou_abs", {}).items()))
    txt.append("mean |curvature| 1/m, before -> after smoothing:")
    for k, v in info.get("curv", {}).items():
        txt.append("  %s: torso %.1f -> %.1f   arms %.1f -> %.1f" % (k, v["torso_before"], v["torso_after"], v["arms_before"], v["arms_after"]))
    hs = info.get("hands", {})
    if hs:
        def rr(nm, pose, key):
            v = [h[key] for k, h in hs.items() if k.startswith("%s:%s:" % (nm, pose))]
            return "/".join("%.2f" % x for x in v) if v else "-"
        txt.append("hand reach / face, hanging:  " + "  ".join("%s %s" % (n, rr(n, "stand", "ratio_posed")) for n in ("grandpa", "neighbor", "kid")))
        txt.append("  story pose (table / teapot grip,free / basket):  " + "  ".join("%s %s" % (n, rr(n, p, "ratio_posed")) for n, p in (("grandpa", "sit"), ("neighbor", "teapot"), ("kid", "basket"))))
        import math as _m
        txt.append("palm normal vs inward (thigh) direction, hanging hands, deg: " + "  ".join("%s %.0f" % (n, _m.degrees(_m.acos(min(1.0, abs(hs["%s:stand:-1" % n]["palm_n"][0]))))) for n in ("grandpa", "neighbor", "kid")))
y0 = l34.height + 10
for i, t in enumerate(txt):
    d.text((wa + 8, y0 + 18 * i), t, fill=(235, 235, 235), font=font)
sheet = Image.new("RGB", (W, line.height + row.height))
sheet.paste(line, (0, 0))
sheet.paste(row, (0, line.height))
out = "%s/%s/cast_sheet_bodies_r6%s_1100.jpg" % (ROOT, style, SUF)
sheet.save(out, quality=88)
print("GENRE sheet", out, sheet.size)
