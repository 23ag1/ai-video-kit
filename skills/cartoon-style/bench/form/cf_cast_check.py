"""Round 5 model-sheet check (runs inside Blender, called by cf_genre.main with --bodies --model-check).
Mesh numbers for the checks of ~/Desktop/cartoon-pipeline/.planning/ai-research/I-model-sheet.md + the shots for model_check_r5 (cf_model_sheet.py reads them):
  * m_face_<name>_<neutral|laugh|surprise>  front close-ups (540 x 960), m_prof_<name> full-body profile (az 90) -> <fdir>/
  * model_probe.json : face numbers (head width W at the cheekbones, eye opening, eyeball radius, iris angle), mouth-zone pixel scale per face shot,
    profile numbers (front extent at chest / belly height, clothed and nude), cloth offset from the body (cm), shoulder width
  * <fdir>/tex : copy of the face textures of this run (the mouth numbers are measured on them)"""
import json
import os
import shutil

import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

CLOTH = ("shirt", "top", "vest", "apron", "apron_skirt", "skirt", "shorts", "trousers")
LOOSE = ("skirt", "apron_skirt")
CHEST_Z, BELLY_Z = (0.6, 1.2), (1.3, 1.9)   # chest and abdomen bands, in head heights under the chin (same anatomy for the child and the adults); bulge = max front of the abdomen band - max front of the chest band


def wverts(o):
    n = len(o.data.vertices)
    co = np.empty(n * 3)
    o.data.vertices.foreach_get("co", co)
    M = np.array(o.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def base(o):
    return o.name.split(":", 1)[1].split(".")[0]


def strip(V, zc, dz, xc, xw):
    return V[(np.abs(V[:, 2] - zc) < dz) & (np.abs(V[:, 0] - xc) < xw)]


def body_numbers(ch, xc):
    parts = [o for o in ch["objs"] if o.type == "MESH"]
    body = next(o for o in parts if base(o) == "body")
    cloth = [o for o in parts if base(o) in CLOTH]
    Vb = wverts(body)
    Vc = np.vstack([wverts(o) for o in cloth])
    h = ch["z0"] + ch["H"]
    out = dict(height=round(h, 4))
    z0, H = ch["z0"], ch["H"]
    Vcn = np.vstack([wverts(o) for o in cloth if base(o) not in LOOSE])             # flat hanging skirts are not a belly
    for key, V in (("clothed", np.vstack([Vb, Vcn])), ("nude", Vb)):
        def zone(k0, k1):                                                           # max front / max depth of the central strip over a band of head heights under the chin
            fr, dp = [], []
            for z in np.linspace(z0 - k1 * H, z0 - k0 * H, 13):
                s = strip(V, z, 0.03 * H, xc, 0.06)
                if len(s):
                    fr.append(float(-s[:, 1].min()))
                    dp.append(float(s[:, 1].max() - s[:, 1].min()))
            return max(fr), max(dp)
        (fc, dc), (fb, db) = zone(*CHEST_Z), zone(*BELLY_Z)
        out[key] = dict(front_chest=round(fc, 4), front_belly=round(fb, 4), belly_minus_chest_over_h=round((fb - fc) / h, 4), belly_over_chest_depth=round(db / dc, 3), belly_depth_over_h=round(db / h, 4))
    ws_ = [2 * float(np.abs(strip(Vb, z, 0.01 * h, xc, 5.0)[:, 0] - xc).max()) for z in np.linspace(ch["z0"] - 0.9 * ch["H"], ch["z0"] - 0.3 * ch["H"], 7)]
    out["shoulder_w"] = round(max(ws_), 4)                     # widest slice (arms included) between 0.3 and 0.9 head heights under the chin
    bvh = BVHTree.FromPolygons([tuple(v) for v in Vb], [tuple(p.vertices) for p in body.data.polygons])
    off, allv = {}, []
    for o in cloth:
        V = wverts(o)[::3]
        d = np.array([bvh.find_nearest(Vector(v))[3] for v in V])
        d = d[d < 0.06]
        lo = np.sort(d)[:max(len(d) // 2, 1)]                          # inner surface of the shell (the other half is the shell's thickness)
        off[base(o)] = dict(inner_cm=round(100 * float(lo.mean()), 2), mean_cm=round(100 * float(d.mean()), 2), n=int(len(d)))
        if base(o) not in LOOSE:
            allv.append(lo)
    allv = np.concatenate(allv)
    out["cloth_offset_cm"] = off
    out["cloth_offset_mean_cm"] = round(100 * float(allv.mean()), 2)
    return out


def face_numbers(ch, work):
    K, H, z0 = ch["K"], ch["H"], ch["z0"]
    nm = ch["name"]
    Gm = json.load(open("%s/%s_geom.json" % (work, nm)))
    Vh = wverts(ch["head"])
    xc = ch["slot"][0]
    Wn = (Vh[:, 2] - z0) / H
    m = (Wn > 0.20) & (Wn < 0.28)
    W = 2 * float(np.abs(Vh[m, 0] - xc).max()) / H
    eo = Gm["eyes"]
    ow = float(np.mean([max(e["xs"]) - min(e["xs"]) for e in eo]))
    cen = [0.5 * (max(e["xs"]) + min(e["xs"])) for e in eo]
    R = float(ch["eyes"][0].dimensions.x / 2 / H)
    ms = (Wn > 0.60) & (Wn < 0.80)
    tops, bots = [max(e["top"]) for e in eo], [min(e["bot"]) for e in eo]
    return dict(eye_top=round(float(np.mean(tops)), 4), eye_bot=round(float(np.mean(bots)), 4), eye_cw=round(float(np.mean([e["c"][1] for e in eo])), 4), Wskull=round(2 * float(np.abs(Vh[ms, 0] - xc).max()) / H, 4), W=round(W, 4), eye_open_w=round(ow, 4), eye_gap=round(abs(cen[0] - cen[1]) - ow, 4), eyeball_R=round(R, 4), eye_scale=round(K["eye_scale"], 3),
                iris_deg=K.get("iris_deg", 31.0), pupil_deg=K.get("pupil_deg", 14.5), wm=Gm["wm"], ipd=round(2 * abs(eo[0]["c"][0]), 4))


def mouth_scale(G, ch, wm):
    """Pixel position of the mouth centre and pixels per head unit (x, y) in the render just made."""
    sc, cam = G._SC["sc"], G._SC["cam"]
    H, z0 = ch["H"], ch["z0"]
    xc = ch["slot"][0]
    Vh = wverts(ch["head"])
    Wn = (Vh[:, 2] - z0) / H
    near = (np.abs(Vh[:, 0] - xc) < 0.03 * H) & (np.abs(Wn - wm) < 0.04)
    yf = float(Vh[near, 1].min())
    Wp, Hp = sc.render.resolution_x, sc.render.resolution_y

    def pr(dx, dz):
        uv = world_to_camera_view(sc, cam, Vector((xc + dx * H, yf, z0 + (wm + dz) * H)))
        return np.array([uv[0] * Wp, (1 - uv[1]) * Hp])
    p0, px_, pz = pr(0, 0), pr(0.1, 0), pr(0, 0.1)
    return dict(centre=p0.round(1).tolist(), px_per_hu_x=round(float(abs(px_[0] - p0[0]) / 0.1), 1), px_per_hu_y=round(float(abs(pz[1] - p0[1]) / 0.1), 1))


def run(G, style, chars, imgs, emats, gen, work, samples):
    BD = G.BD
    fd = G.fdir(style)
    os.makedirs(fd, exist_ok=True)
    bpy.context.view_layer.update()
    probe = dict(face={}, body={}, mouth_px={}, H={n: chars[n]["H"] for n in G.ORDER})
    for nm in G.ORDER:
        ch = chars[nm]
        probe["face"][nm] = face_numbers(ch, work)
        probe["body"][nm] = body_numbers(ch, ch["slot"][0])
    keep_f, keep_s = dict(BD.FRAME), dict(BD.SHIFT)
    BD.SHIFT.clear()
    if "--no-shots" not in os.sys.argv:
        for nm in G.ORDER:
            for emo in ("neutral", "laugh", "surprise"):
                BD.FRAME[nm] = (0.35, 1.7, 0.03)
                G.render_shot(style, gen, chars, imgs, emats, "m_face_%s_%s" % (nm, emo), [nm], {nm: emo}, 0, None, 0, samples)
                if emo == "neutral":
                    probe["mouth_px"][nm] = mouth_scale(G, chars[nm], probe["face"][nm]["wm"])
            BD.FRAME[nm] = (None, None, 0.03)
            G.render_shot(style, gen, chars, imgs, emats, "m_prof_%s" % nm, [nm], {nm: "neutral"}, 90, None, 0, samples)
    BD.FRAME.clear()
    BD.FRAME.update(keep_f)
    BD.SHIFT.update(keep_s)
    if os.path.isdir(fd + "/tex"):
        shutil.rmtree(fd + "/tex")
    shutil.copytree(work + "/tex", fd + "/tex")
    json.dump(probe, open(fd + "/model_probe.json", "w"), indent=1)
    print("MODELCHECK", json.dumps({n: dict(W=probe["face"][n]["W"], ow=probe["face"][n]["eye_open_w"], b=probe["body"][n]["clothed"]["belly_minus_chest_over_h"], off=probe["body"][n]["cloth_offset_mean_cm"]) for n in G.ORDER}))
