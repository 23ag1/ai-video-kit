"""Render + check driver for the FORM layer (faces round).
  Blender -b -P sheets.py -- build    build cast, write texture spec + cast_faces.blend      (then: /usr/local/bin/python3 cf_tex.py <spec> <texdir> [preview.png])
  Blender -b -P sheets.py -- faces    open cast_faces.blend, render A-vs-B face sheets + before/after   (also: smoke | lineup)
Output: ~/Desktop/cartoon-pipeline/form/ ; frames in _frames/ ; working files in _work/."""
import json
import math
import os
import subprocess
import sys

import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, BENCH)
import cast  # noqa: E402  (imports MPFB before any factory reset)
import apply_style as A  # noqa: E402
import cf_core as C  # noqa: E402
import cf_decal as D  # noqa: E402
import cf_face as F  # noqa: E402
import cs_materials as CM  # noqa: E402
import cs_sheet as SH  # noqa: E402
import cs_util as U  # noqa: E402

OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/form")
WORK, FR, TEX = OUT + "/_work", OUT + "/_frames/", OUT + "/_work/tex"
BLEND = WORK + "/cast_faces.blend"
PYTHON3 = "/usr/local/bin/python3"
GENRES = ("storybook", "chunky", "graphic")
STYLES = ("warm-ink", "graphic-flat")
STYLE_TEX = {"warm-ink": dict(iris_mix=0.6, brow_mix=0.4), "graphic-flat": dict(iris_mix=1.0, brow_mix=1.0)}
EMOS = ("neutral", "surprise", "laugh")
SAMPLES = 24


def style(name, **space):
    S = U.resolve(name)
    S["form"].update(head_scale=1.0, neck_scale=1.0, eye_scale=1.0, hand_scale=1.0, arm_thickness=1.0, leg_thickness=1.0)
    S["space"].update(haze_strength=0.0, dof_enabled=False, **space)
    if os.environ.get("CF_NOSHADOW"):
        S["light"]["shadows"] = False
    return S


def setup(res):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = res[0], res[1], 100
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("ground", me)
    g["cs_role"] = "ground"
    sc.collection.objects.link(g)
    m = bpy.data.materials.new("ground_mat")
    m.use_nodes = True
    m.diffuse_color = (0.55, 0.5, 0.42, 1)
    me.materials.append(m)
    return sc


def camera(name, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_fit, cd.clip_end = lens, "HORIZONTAL", 200
    o = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(o)
    return o


def aim(cam, pos, target):
    cam.location = pos
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def visibility(cs, keys):
    for k, b in cs.items():
        arm, fam = C.family(b)
        cart = b.get("cf_genre", "realistic") != "realistic"
        for o in fam:
            hide = k not in keys or bool(o.get("cf_hide"))
            if o.get("cf_role") == "native_brow" and cart:
                hide = True
            if o.get("cf_role") == "brow_bar" and not cart:
                hide = True
            o.hide_render = hide


def state(cs, genre, emotion="neutral", variant="A"):
    """restore original materials -> morph -> variant -> emotion (apply_style then rebuilds the look on the current state)."""
    CM.restore_materials(bpy.context.scene)
    for b in cs.values():
        b["cf_variant"] = variant
        C.apply_genre(b, genre)
        F.set_emotion(b, emotion)
    bpy.context.view_layer.update()


def render(path, cam, S):
    sc = bpy.context.scene
    sc.camera = cam
    A.apply_style(sc, S, SAMPLES)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path


def head_info(b):
    arm, _ = C.family(b)
    R, t = C.to_arm(b, arm)
    P = C.coords(b, include=("cf_",)) @ R.T + t
    L = C._cached(b)
    mid = (P[L["chin"]] + P[L["top"]]) / 2
    w = arm.matrix_world @ Vector((0, F.eye_state(b)[0][1][1], mid[2]))
    return w, float(P[L["top"], 2] - P[L["chin"], 2])


def lineup(cs, genre, sty, path, cam, res=(1200, 600)):
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = res
    state(cs, genre)
    visibility(cs, set(cs))
    aim(cam, (0, -12.2, 0.95), (0, 0, 0.95))
    return render(path, cam, style(sty))


def head(cs, key, genre, emo, variant, sty, path, cam, res=(520, 520), az=35, zoom=1.75):
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = res
    state(cs, genre, emo, variant)
    visibility(cs, {key})
    w, hh = head_info(cs[key])
    d = zoom * hh / 0.4234
    a = math.radians(az)
    aim(cam, w + Vector((math.sin(a) * d, -math.cos(a) * d, 0.03 * d)), w)
    return render(path, cam, style(sty))


def small(path, out, mx=1100):
    os.system("sips -Z %d '%s' --out '%s' >/dev/null 2>&1" % (mx, path, out))


def tile(path, w):
    return SH.load(path, w)


# ------------------------------------------------------------------ build
def build():
    os.makedirs(WORK, exist_ok=True)
    sc = setup((1200, 600))
    cs = cast.build_cast()
    camera("cam_line", 100)
    camera("cam_head", 85)
    spec = {"chars": {}, "styles": {}}
    for k, b in cs.items():
        d = D.tex_spec(b)
        d["brow_keep"] = bool(b.get("cf_brow_ovr"))
        spec["chars"][k] = d
    for sn in STYLES:
        S = U.resolve(sn)
        spec["styles"][sn] = dict(ink=S["line"]["colour"], lip=S["colour"]["palette"][1], paper=S["colour"]["palette"][0], **STYLE_TEX[sn])
    json.dump(spec, open(WORK + "/tex_spec.json", "w"), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND, compress=True)
    print("BUILD saved", BLEND)


def open_cast():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    cs = {k: bpy.data.objects[k + "_body"] for k in ("grandpa", "boy", "woman")}
    return cs, bpy.data.objects["cam_head"], bpy.data.objects["cam_line"]


# ------------------------------------------------------------------ face sheets
def label(t, text):
    t = t.copy()
    SH.text(t, 8, 8, text, scale=2)
    return t


def faces(mode):
    cs, hcam, lcam = open_cast()
    os.makedirs(FR, exist_ok=True)
    if mode == "smoke":
        sty = "warm-ink"
        D.load_images(cs["boy"], sty, TEX)
        D.load_images(cs["grandpa"], sty, TEX)
        for tag, k, v, e in (("A", "boy", "A", "neutral"), ("B", "boy", "B", "neutral"), ("C", "boy", "A", "laugh"), ("D", "grandpa", "A", "neutral")):
            head(cs, k, "chunky", e, v, sty, FR + "smoke%s_%s.png" % (os.environ.get("CF_TAG", ""), tag), hcam, zoom=1.2)
        return
    old = OUT + "/_before"
    os.makedirs(old, exist_ok=True)
    for sty in STYLES:
        if not os.path.exists(old + "/heads_%s.jpg" % sty) and os.path.exists(OUT + "/heads_%s.jpg" % sty):
            os.system("cp '%s/heads_%s.jpg' '%s/'" % (OUT, sty, old))
    for sty in STYLES:
        for k in cs:
            D.load_images(cs[k], sty, TEX)
        T = {}
        for k in ("grandpa", "boy", "woman"):
            for v in "AB":
                for e in EMOS:
                    T[(k, v, e)] = head(cs, k, "chunky", e, v, sty, FR + "face_%s_%s_%s_%s.png" % (sty, k, v, e), hcam)
        for v in "AB":
            for e in EMOS:
                T[("boy_story", v, e)] = head(cs, "boy", "storybook", e, v, sty, FR + "face_%s_boy-storybook_%s_%s.png" % (sty, v, e), hcam)
        rows = []
        for k in ("grandpa", "boy", "woman", "boy_story"):
            rows.append(np.concatenate([label(tile(T[(k, v, e)], 520), "%s %s %s" % (k.replace("_story", " storybook"), v, e)) for v in "AB" for e in EMOS], 1))
        SH.save_jpg(np.concatenate(rows, 0), OUT + "/faces_A_vs_B_%s.jpg" % sty)
        for v in "AB":   # readable halves (<= 1100 px) for review
            half = [np.concatenate([tile(T[(k, v, e)], 270) for e in EMOS], 1) for k in ("grandpa", "boy", "woman", "boy_story")]
            SH.save_jpg(np.concatenate(half, 0), WORK + "/view_%s_%s.jpg" % (v, sty))
        small(OUT + "/faces_A_vs_B_%s.jpg" % sty, WORK + "/view_all_%s.jpg" % sty)
        # before / after: old sheet tile (cropped to the face) vs A vs B, chunky 3/4, neutral + laugh
        oldp = old + "/heads_%s.jpg" % sty
        if os.path.exists(oldp):
            big = SH.load(oldp, 1800)
            rows = []
            for ri, k in enumerate(("grandpa", "boy")):
                cells = []
                for e in ("neutral", "laugh"):
                    ci = EMOS.index(e)
                    crop = big[ri * 600 + 70:ri * 600 + 470, ci * 600 + 100:ci * 600 + 500]
                    SH.save_jpg(crop, WORK + "/_crop.jpg")
                    bt = tile(WORK + "/_crop.jpg", 520)
                    cells += [label(bt, "%s BEFORE %s" % (k, e)), label(tile(T[(k, "A", e)], 520), "AFTER A"), label(tile(T[(k, "B", e)], 520), "AFTER B")]
                rows.append(np.concatenate(cells, 1))
            SH.save_jpg(np.concatenate(rows, 0), OUT + "/before_after_faces_%s.jpg" % sty)
            small(OUT + "/before_after_faces_%s.jpg" % sty, WORK + "/view_ba_%s.jpg" % sty)
    print("FACES done")


def lineups():
    cs, hcam, lcam = open_cast()
    for sty in STYLES:
        for k in cs:
            D.load_images(cs[k], sty, TEX)
        ps = [lineup(cs, g, sty, FR + "line_%s_%s.png" % (sty, g), lcam) for g in GENRES]
        rows = []
        for g, p in zip(GENRES, ps):
            t = tile(p, 1200).copy()
            SH.text(t, 14, 12, g.upper(), scale=4)
            rows.append(t)
        SH.save_jpg(np.concatenate(rows, 0), OUT + "/lineup_%s.jpg" % sty)


if __name__ == "__main__":
    mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "smoke"
    {"build": build, "lineup": lineups}.get(mode, lambda: faces(mode))()
