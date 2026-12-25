"""Round 6 model check: numbers of I-model-sheet.md (before / after) + the sheet  styles/<style>/model_check_r6_1100.jpg
python3 cf_model_sheet.py <style> [--nosheet]     before = frames_bodies_r5 (cf_genre --bodies --check-only --model-check run on the r4 code), after = frames_bodies.
Reads model_probe.json, tex/<name>/*.png (mouth drawn), m_face_*.png, m_prof_*.png of both dirs."""
import colorsys
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

ROOT = os.path.expanduser("~/Desktop/cartoon-pipeline/styles")
style = sys.argv[1]
ORDER = ("grandpa", "neighbor", "kid")
RU = dict(grandpa="дед", neighbor="соседка", kid="внук")
DIRS = dict(before="%s/%s/frames_bodies_r5" % (ROOT, style), after="%s/%s/frames_bodies" % (ROOT, style))
TARGET = dict(eye=(0.19, 0.22), eye_kid=(0.22, 0.24), iris=(0.45, 0.55), iris_kid=(0.45, 0.58), mouth=(0.34, 0.40), mouth_kid=(0.32, 0.36), ratio=4.0)


def comp_bbox(rgba, wm, cx_hu=0.0, pph=None):
    """Bounding box (head units) of the opaque component of the mouth drawing that contains the pixel at the mouth row/centre."""
    a = rgba[..., 3] / 255.0
    Wd, Ht = a.shape[1], a.shape[0]
    pph = Wd / 1.10
    r0 = int((1 - (wm + 0.05) / 1.05) * Ht)
    lo, hi = max(r0 - int(0.12 * pph), 0), min(r0 + int(0.30 * pph), Ht)
    m = np.zeros_like(a, bool)
    m[lo:hi] = a[lo:hi] > 0.5
    lab, n = ndi.label(m)
    if n == 0:
        return None
    cx = int((cx_hu + 0.55) / 1.10 * Wd)
    cand = lab[lo:hi, cx - 6:cx + 6]
    ids = np.unique(cand[cand > 0])
    if len(ids) == 0:
        ids = np.arange(1, n + 1)
    sel = np.isin(lab, ids)
    r, c = np.where(sel)
    return dict(w=(c.max() - c.min() + 1) / pph, h=(r.max() - r.min() + 1) / pph, cx=((c.max() + c.min()) / 2 / Wd * 1.10 - 0.55), cy=(1 - (r.max() + r.min()) / 2 / Ht) * 1.05 - 0.05)


def red_frac(img, box):
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    a = np.asarray(img.convert("RGB"), float)[max(y0, 0):y1, max(x0, 0):x1] / 255.0
    if a.size == 0:
        return float("nan")
    mx, mn = a.max(2), a.min(2)
    d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0)
    h = np.zeros_like(mx)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    dm = np.maximum(d, 1e-6)
    h = np.where(mx == r, ((g - b) / dm) % 6, np.where(mx == g, (b - r) / dm + 2, (r - g) / dm + 4)) * 60
    red = ((h >= 340) | (h <= 20)) & (s > 0.45) & (d > 0.02)
    return float(red.mean())


def shade_islands(img, mp, f):
    """Shadow islands on the front face (neutral): skin pixels clearly darker than the lit skin tone, connected components of >= 0.4 % of the skin area; returns (count, share of the skin area)."""
    a = np.asarray(img.convert("RGB"), float) / 255.0
    u0, v0, sx, sy, wm = mp["centre"][0], mp["centre"][1], mp["px_per_hu_x"], mp["px_per_hu_y"], f["wm"]
    x0, x1, y0, y1 = int(u0 - 0.27 * sx), int(u0 + 0.27 * sx), int(v0 - (0.78 - wm) * sy), int(v0 + wm * sy)
    a = a[max(y0, 0):y1, max(x0, 0):x1]
    mx, mn = a.max(2), a.min(2)
    lum = 0.30 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2]
    sat = (mx - mn) / np.maximum(mx, 1e-6)
    pre = (sat > 0.22) & (lum > 0.25)
    lit = float(np.percentile(lum[pre], 85))
    skin = ndi.binary_opening((sat > 0.18) & (lum >= 0.58 * lit) & (lum <= 1.06 * lit), iterations=1)
    shade = ndi.binary_opening(skin & (lum < 0.93 * lit), iterations=1)
    lab, n = ndi.label(shade)
    areas = ndi.sum(shade, lab, range(1, n + 1)) if n else []
    keep = [x for x in areas if x >= 0.004 * skin.sum()]
    return len(keep), float(shade.sum() / max(skin.sum(), 1))


def numbers(tag):
    d = DIRS[tag]
    P = json.load(open(d + "/model_probe.json"))
    out = {}
    for nm in ORDER:
        f, b, mp = P["face"][nm], P["body"][nm], P["mouth_px"][nm]
        W = f["W"]
        n = dict(W=W, eye_over_W=f["eye_open_w"] / W, apple=f["eye_scale"], eye_gap_over_eye=f["eye_gap"] / f["eye_open_w"])
        th = math.radians(f["iris_deg"] + 3.0)
        n["iris_over_eye"] = 2 * f["eyeball_R"] * math.sin(th) / f["eye_open_w"]
        dd_ = 2 * f["eyeball_R"] * math.sin(th)
        n["slit_hw"] = (f["eye_top"] - f["eye_bot"]) / f["eye_open_w"]
        n["iris_cover"] = (f["eye_cw"] + dd_ / 2 - f["eye_top"]) / dd_
        n["iris_low"] = (f["eye_cw"] - dd_ / 2 - f["eye_bot"]) / f["eye_open_w"]
        for emo in ("neutral", "laugh", "surprise"):
            tex = d + "/tex/%s/%s%s.png" % (nm, emo, "_beard" if nm == "grandpa" else "")
            bb = comp_bbox(np.asarray(Image.open(tex).convert("RGBA")), f["wm"])
            if emo != "neutral" and nm == "grandpa":
                bb2 = comp_bbox(np.asarray(Image.open(d + "/tex/%s/%s.png" % (nm, emo)).convert("RGBA")), f["wm"])
                bb = bb or bb2
            n["mouth_%s" % emo] = None if bb is None else dict(w_over_W=bb["w"] / W, ratio=bb["w"] / bb["h"], w=bb["w"], h=bb["h"], cx=bb["cx"], cy=bb["cy"])
        mb = n["mouth_neutral"]
        img = Image.open(d + "/m_face_%s_neutral.png" % nm)
        sx, sy = mp["px_per_hu_x"], mp["px_per_hu_y"]
        u0, v0 = mp["centre"]
        hw, hh = 0.6 * mb["w"], 0.65 * mb["h"] + 0.012
        for key, dx in (("red_mouth", 0.0), ("red_cheek", 0.20)):
            cx, cy = mb["cx"] + dx, mb["cy"] - f["wm"]
            n[key] = red_frac(img, (u0 + (cx - hw) * sx, v0 - (cy + hh) * sy, u0 + (cx + hw) * sx, v0 - (cy - hh) * sy))
        n["shadow_islands"], n["shadow_area"] = shade_islands(img, mp, f)
        n["belly_minus_chest_clothed"] = b["clothed"]["belly_minus_chest_over_h"]
        n["belly_minus_chest_nude"] = b["nude"]["belly_minus_chest_over_h"]
        n["belly_over_chest_depth_clothed"] = b["clothed"]["belly_over_chest_depth"]
        n["cloth_offset_cm"] = b["cloth_offset_mean_cm"]
        n["cloth_by_garment_cm"] = {k: v["inner_cm"] for k, v in b["cloth_offset_cm"].items()}
        n["shoulder_over_W"] = b["shoulder_w"] / (W * P["H"][nm])
        n["height_m"] = b["height"]
        out[nm] = n
    return out


def fmt(x, k=2):
    return "-" if x is None else ("%.*f" % (k, x))


def sheet(num, sty):
    Wd = 1100
    try:
        FP = "/System/Library/Fonts/Supplemental/Arial.ttf"
        font, fs = ImageFont.truetype(FP, 14), ImageFont.truetype(FP, 12)
    except (TypeError, OSError):
        font = fs = ImageFont.load_default()
    BG, FG = (20, 20, 24), (235, 235, 235)
    cells = []

    def face(tag, nm, emo, size):
        P = json.load(open(DIRS[tag] + "/model_probe.json"))
        mp, f = P["mouth_px"][nm], P["face"][nm]
        u0, v0 = mp["centre"]
        cy = v0 - (0.5 - f["wm"]) * mp["px_per_hu_y"]
        im = Image.open(DIRS[tag] + "/m_face_%s_%s.png" % (nm, emo)).convert("RGB")
        r = 262
        return im.crop((int(270 - r), int(cy - r), int(270 + r), int(cy + r))).resize((size, size), Image.LANCZOS)

    def prof(tag, nm, h):
        im = Image.open(DIRS[tag] + "/m_prof_%s.png" % nm).convert("RGB").crop((130, 0, 410, 960))
        return im.resize((int(280 * h / 960), h), Image.LANCZOS)
    rows = []
    # A: faces, neutral, before / after
    A = Image.new("RGB", (Wd, 24 + 2 * (366 + 52)), BG)
    dr = ImageDraw.Draw(A)
    dr.text((6, 4), "лица анфас, покой, ДО = r5.  глаз/W (0.19-0.22, внук 0.22-0.24)  радужка/глаз (r6: 0.60-0.66, веко её прикрывает)  рот/W (0.34-0.40, внук 0.32-0.36)  рот ш:в (>=4)  красное в зоне рта", fill=FG, font=fs)
    for ri, tag in enumerate(("before", "after")):
        for ci, nm in enumerate(ORDER):
            x, y = ci * 366, 24 + ri * 418
            A.paste(face(tag, nm, "neutral", 366), (x, y))
            n = num[tag][nm]
            mn = n["mouth_neutral"]
            dr.text((x + 4, y + 2), "%s %s" % ("ДО" if tag == "before" else "ПОСЛЕ", RU[nm]), fill=(255, 220, 120), font=font)
            dr.text((x + 3, y + 382), "щель в:ш %s  век на рад. %s%%  зазор/глаз %s  тени: %d ост., %s%%" % (fmt(n["slit_hw"]), fmt(100 * n["iris_cover"], 0), fmt(n["eye_gap_over_eye"]), n["shadow_islands"], fmt(100 * n["shadow_area"], 0)), fill=FG, font=fs)
            dr.text((x + 3, y + 368), "глаз %s  рад. %s  рот %s  ш:в %s  красн. %s" % (fmt(n["eye_over_W"]), fmt(n["iris_over_eye"]), fmt(mn["w_over_W"]), fmt(mn["ratio"], 1), fmt(n["red_mouth"], 3)), fill=FG, font=fs)
    rows.append(A)
    # B: laugh + surprise, before / after
    cs = Wd // 6
    B = Image.new("RGB", (Wd, 2 * (cs + 30) + 20), BG)
    dr = ImageDraw.Draw(B)
    dr.text((6, 3), "смех (ш:в 1.4-2.0)  и удивление (<=0.22 W, ш:в 0.8-1.0): до / после", fill=FG, font=fs)
    for ri, tag in enumerate(("before", "after")):
        for ci, (nm, emo) in enumerate([(n_, e_) for n_ in ORDER for e_ in ("laugh", "surprise")]):
            x, y = ci * cs, 20 + ri * (cs + 30)
            B.paste(face(tag, nm, emo, cs), (x, y))
            mm = num[tag][nm]["mouth_" + emo]
            dr.text((x + 3, y + cs + 2), "%s %s %s: %s/W %s  ш:в %s" % ("до" if tag == "before" else "после", RU[nm], emo[:4], fmt(mm["w_over_W"]), "", fmt(mm["ratio"], 1)) if mm else "-", fill=FG, font=fs)
    rows.append(B)
    # C: profiles
    ph = 560
    C = Image.new("RGB", (Wd, ph + 70), BG)
    dr = ImageDraw.Draw(C)
    dr.text((6, 3), "профиль во весь рост: до | после. (выступ живота - выступ груди)/рост, в одежде (норма <= 0); одежда от тела, см (0.5-1.5)", fill=FG, font=fs)
    cw = Wd // 6
    for ci, nm in enumerate(ORDER):
        for ri, tag in enumerate(("before", "after")):
            x = (ci * 2 + ri) * cw
            im = prof(tag, nm, ph)
            C.paste(im, (x + (cw - im.width) // 2, 20))
            n = num[tag][nm]
            dr.text((x + 3, ph + 22), "%s %s" % ("до" if tag == "before" else "после", RU[nm]), fill=(255, 220, 120), font=fs)
            dr.text((x + 3, ph + 36), "жив-груд %+.3f" % n["belly_minus_chest_clothed"], fill=FG, font=fs)
            dr.text((x + 3, ph + 50), "одежда %.2f см" % n["cloth_offset_cm"], fill=FG, font=fs)
    rows.append(C)
    H = sum(r.height for r in rows)
    out = Image.new("RGB", (Wd, H), BG)
    y = 0
    for r in rows:
        out.paste(r, (0, y))
        y += r.height
    path = "%s/%s/model_check_r6_1100.jpg" % (ROOT, sty)
    out.save(path, quality=88)
    print("SHEET", path, out.size)


if __name__ == "__main__":
    tags = [t for t in ("before", "after") if os.path.exists(DIRS[t] + "/model_probe.json")]
    num = {t: numbers(t) for t in tags}
    json.dump(num, open("%s/%s/model_numbers_r6.json" % (ROOT, style), "w"), indent=1)
    for nm in ORDER:
        for t in tags:
            n = num[t][nm]
            print(nm[:4], t[:3], "eye/W %.3f apple %.2f iris/eye %.2f gap/eye %.2f | mouth/W %.3f w:h %.1f | laugh w:h %.2f surp %.2f w/W %.2f | red mouth %.3f cheek %.3f | belly-chest %+.3f (nude %+.3f) depth x%.2f | cloth %.2f cm sh/W %.2f" % (
                n["eye_over_W"], n["apple"], n["iris_over_eye"], n["eye_gap_over_eye"], n["mouth_neutral"]["w_over_W"], n["mouth_neutral"]["ratio"], n["mouth_laugh"]["ratio"], n["mouth_surprise"]["ratio"], n["mouth_surprise"]["w_over_W"],
                n["red_mouth"], n["red_cheek"], n["belly_minus_chest_clothed"], n["belly_minus_chest_nude"], n["belly_over_chest_depth_clothed"], n["cloth_offset_cm"], n["shoulder_over_W"]))
    if "--nosheet" not in sys.argv and "after" in tags:
        sheet(num, style)
