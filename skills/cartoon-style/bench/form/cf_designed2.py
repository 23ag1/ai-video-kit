"""Round 2 of the designed cartoon head (builds on cf_designed.py, which stays untouched).
  /usr/local/bin/python3 cf_designed2.py tex                  face textures (dark-red mouth cavity, smaller surprise pupils) -> probe_designed/_work/tex_r2
  Blender -b -P cf_designed2.py -- render [sets...]           frames -> probe_designed/_work/frames_r2, info_r2.json (hull + landmarks for the shadow metric)
What changed against round 1 (the five things that made the picture ugly):
  1 shadow   : head surface is baked (subsurf applied) and gets CUSTOM NORMALS: in the face zone the normal comes from a big sphere centred far behind the face
               (flat-ish field -> the terminator is pushed to the far edge of the face), blended back to the true normal towards the sides/back/jaw.
               Key light is attached to the character per view (front: from the left, 3/4: from the camera side so the shadow falls on the far, foreshortened cheek).
               Chin shadow = an invisible shrunk copy of the head that only blocks the key light (shadow linking blocker), so it lands on neck and chest.
  2 skin     : peach lit / terracotta shade, own two-tone material (same Diffuse -> ShaderToRGB -> constant ramp as the style, thresholds read from the style).
  3 hair     : chestnut lit / ink shade (same two-tone), pointed fringe locks with staggered tips, temple tufts that stick out of the silhouette.
  4 body     : short tapering neck, trapezoid shoulders (linear slope), torso narrows towards the waist, angled short sleeves + bare forearms down to the elbow, crew-neck rib collar that dips in front; camera pulled back to show the elbows.
  5 face     : open mouth = dark-red cavity + tongue edge, surprise pupils smaller.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cf_designed as D  # noqa: E402

bpy = D.bpy
if bpy is not None:
    import bmesh  # noqa: F401, E402
    from mathutils import Vector  # noqa: E402
    from mathutils.bvhtree import BVHTree  # noqa: E402

OUT = D.OUT
TEX2, FRAMES2 = OUT + "/_work/tex_r2", OUT + "/_work/frames_r2"
SKIN = dict(lit="#F0B98F", shade="#CF8561")
HAIR = dict(lit="#7A4332", shade="#1C1B26", hi="#B06A44", thr_hi=0.95)
FRAME_H, FRAME_ZC = 2.25, 0.02          # visible height in head heights, centre above the chin

STORYBOOK = dict(D.STORYBOOK, hair_off=0.045, neck_len=0.085, neck_w=0.36, sh_half=0.62, sh_drop=0.30, trunk_d=0.30, arm_r=0.15, sleeve=0.42, slant=0.15, waist=0.24, torso_w=0.88)
CHUNKY = dict(D.CHUNKY, hair_off=0.045, neck_len=0.06, neck_w=0.44, sh_half=0.70, sh_drop=0.28, trunk_d=0.34, arm_r=0.18, sleeve=0.38, slant=0.12, waist=0.20, torso_w=0.90)
SETS = {"storybook": STORYBOOK, "chunky": CHUNKY}
VIEWS = {"storybook": [("front", 0, -28), ("q3", 35, 12)], "chunky": [("front", 0, -28)]}   # (name, camera azimuth, key azimuth)
KEY_EL = 34


# ------------------------------------------------------------------ face textures (system python)
def draw_eye2(cv, c, s, kind, r, col):
    import cf_tex as T
    if kind == "happy":
        return T.draw_eye_orig(cv, c, s, kind, r, col)
    ex, ey = c
    t = np.linspace(-1, 1, 40)
    X = ex + s * 1.30 * r * t
    flick = -0.14 * r * np.clip(t, 0, 1) ** 2
    top, bot = (1.00, 0.78) if kind == "open" else (1.12, 0.96)
    almond = np.vstack([np.c_[X, ey - top * r * (1 - t ** 2) ** 0.75 + flick], np.c_[X, ey + bot * r * (1 - t ** 2) ** 0.8 + flick][::-1]])
    cv.poly(almond, col["paper"])
    am = cv.mask_poly(almond)
    ir = (0.80 if kind == "open" else 0.54) * r       # surprise: smaller pupils
    ic = np.array([ex + s * 0.05 * r, ey + 0.02 * r])
    cv.over(cv.disc(ic, ir) * am, col["iris"])
    cv.over(cv.disc(ic, ir * 0.50) * am, col["ink"])
    cv.over(cv.disc(ic + np.array([-0.30 * ir, -0.34 * ir]), 0.30 * ir) * am, col["paper"])
    cv.over(cv.disc(ic + np.array([0.34 * ir, 0.38 * ir]), 0.13 * ir) * am, col["paper"])
    tt = np.linspace(-1.08, 1.16, 40)
    lid = np.c_[ex + s * 1.30 * r * tt, ey - top * r * np.clip(1 - tt ** 2, 0, 1) ** 0.75 - 0.14 * r * np.clip(tt, 0, 2) ** 2]
    cv.stroke(lid, col["ink"], T.press(0.15 * r if kind == "open" else 0.11 * r, 0.12, 0.6, 2.0, 0.85))


def draw_mouth2(cv, M, cx, hh, emo, col):
    import cf_tex as T
    if emo == "neutral":
        return T.draw_mouth_orig(cv, M, cx, hh, emo, col)
    mx, my = M
    cav = col["lip"] * 0.40                    # dark-red cavity instead of an ink lens
    t = np.linspace(-1, 1, 40)
    D_ = 0.060 * hh
    if emo == "surprise":
        W, h = 0.38 * cx, 0.5 * (D_ + 0.03 * hh)
        cy = my + 0.5 * D_
        th = np.linspace(0, 2 * np.pi, 60)
        cv.poly(np.c_[mx + (W + 0.085 * cx) * np.cos(th), cy + (h + 0.085 * cx) * np.sin(th)], col["lip"])
        ring = np.c_[mx + W * np.cos(th), cy + h * np.sin(th)]
        cv.poly(ring, cav)
        mm = cv.mask_poly(ring)
        tg = np.linspace(0, 2 * np.pi, 50)
        cv.over(cv.mask_poly(np.c_[mx + 0.62 * W * np.cos(tg), cy + 0.95 * h + 0.55 * h * np.sin(tg)]) * mm, col["lip"])   # tongue edge
        return
    W = 1.0 * cx
    top = np.c_[mx + W * t, my - 0.14 * W * t ** 2]
    bot = np.c_[mx + W * t, my - 0.14 * W * t ** 2 + 2.0 * D_ * np.clip(1 - np.abs(t) ** 2.2, 0, 1) ** 0.7]
    mouth = np.vstack([top, bot[::-1]])
    k = np.clip(1 - np.abs(t) ** 3, 0, 1)
    lipp = np.vstack([np.c_[mx + (W + 0.09 * cx) * t, top[:, 1] - 0.08 * cx * k], np.c_[mx + (W + 0.09 * cx) * t[::-1], bot[::-1, 1] + 0.10 * cx * k[::-1]]])
    cv.poly(lipp, col["lip"])
    cv.poly(mouth, cav)
    mm = cv.mask_poly(mouth)
    tt = np.abs(t) < 0.85
    teeth = np.vstack([top[tt], (top[tt] + np.c_[0 * t[tt], 0.55 * D_ * np.clip(1 - (np.abs(t[tt]) / 0.85) ** 4, 0, 1)])[::-1]])
    cv.over(cv.mask_poly(teeth) * mm, col["paper"])
    cy = bot[:, 1].max() - 0.30 * D_
    tg = np.linspace(0, 2 * np.pi, 50)
    cv.over(cv.mask_poly(np.c_[mx + 0.60 * W * np.cos(tg), cy + 0.85 * D_ * np.sin(tg)]) * mm, col["lip"])   # tongue, its upper edge reads against the cavity


def make_textures2():
    import cf_tex
    from PIL import Image
    if not hasattr(cf_tex, "draw_eye_orig"):
        cf_tex.draw_eye_orig, cf_tex.draw_mouth_orig = cf_tex.draw_eye, cf_tex.draw_mouth
    cf_tex.draw_eye, cf_tex.draw_mouth = draw_eye2, draw_mouth2
    for name, P in SETS.items():
        os.makedirs(os.path.join(TEX2, name), exist_ok=True)
        for emo in D.EMOS:
            a = cf_tex.draw(D.tex_spec(P), D.STYLE_TEX, emo, name)
            Image.fromarray(a, "RGBA").save(os.path.join(TEX2, name, emo + ".png"))
    print("TEX2 done")


# ------------------------------------------------------------------ hair
HAIR2 = [  # (name, [(theta_deg, t)...], half-width, thickness factor, flare, lift, tip exponent)
    ("back", [(180, 0.985), (180, 0.80), (180, 0.55), (180, 0.34)], 0.32, 1.30, 0.07, 0.00, 2.3),
    ("side_l", [(-40, 0.99), (-78, 0.91), (-98, 0.76), (-107, 0.57)], 0.19, 1.10, 0.12, 0.03, 2.0),
    ("side_r", [(40, 0.99), (80, 0.92), (100, 0.80), (110, 0.66)], 0.18, 1.10, 0.12, 0.04, 2.0),
    ("tuft_l", [(-72, 0.86), (-90, 0.74), (-100, 0.62), (-103, 0.49)], 0.075, 1.0, 0.17, 0.05, 1.5),
    ("tuft_r", [(74, 0.84), (92, 0.74), (104, 0.64), (108, 0.54)], 0.07, 1.0, 0.16, 0.04, 1.5),
    ("fr_1", [(34, 0.985), (14, 0.93), (-8, 0.85), (-34, 0.775)], 0.15, 1.05, 0.06, 0.05, 1.5),
    ("fr_2", [(22, 0.985), (10, 0.935), (-4, 0.855), (-24, 0.775)], 0.14, 1.0, 0.07, 0.045, 1.5),
    ("fr_3", [(8, 0.985), (8, 0.935), (11, 0.875), (9, 0.805)], 0.12, 1.0, 0.08, 0.04, 1.5),
    ("fr_4", [(-4, 0.985), (-14, 0.935), (-28, 0.89), (-44, 0.835)], 0.13, 1.0, 0.06, 0.04, 1.5),
    ("fr_5", [(42, 0.985), (46, 0.935), (52, 0.88), (58, 0.80)], 0.15, 1.0, 0.06, 0.045, 1.5),
]


def build_hair2(P, sc, z0):
    out = []
    n = 44
    s = np.linspace(0, 1, n)
    for name, ctrl, w0, hk, flare, lift, q in HAIR2:
        if name in os.environ.get("CF_DROP", "").split(","):
            continue
        prof = np.clip(s / 0.10, 0, 1) ** 0.5 * np.clip(1 - s ** q, 0, 1) ** 0.9
        c = D.catmull(ctrl, n)
        th, t = np.radians(c[:, 0]), c[:, 1]
        S, N = D.head_pt(P, th, t), D.surf_n(P, th, t)
        h = P["hair_h"] * hk * prof ** 0.7
        C = S + N * (P["hair_off"] + 0.4 * h + flare * s ** 2.0 + lift * np.sin(np.pi * np.clip(s * 1.25, 0, 1)) ** 1.5)[:, None]
        V, F = D.sweep(C, N, w0 * P["hair_w"] * prof, h)
        out.append(D.make("hair_" + name, V, F, sc, z0, "hair", (0.05, 0.05, 0.06), noshadow=True))
        if name in os.environ.get("CF_NOLINE", "back").split(","):
            out[-1]["cs_noline"] = True
    p0 = D.head_pt(P, math.radians(8), 0.975)
    cw = D.catmull([p0 + [0, 0.02, -0.01], p0 + [0, 0.00, 0.07], p0 + [0.0, -0.04, 0.14], p0 + [0.0, -0.10, 0.18]], n)
    pr = np.clip(s / 0.12, 0, 1) ** 0.5 * (1 - s ** 1.6) ** 0.9
    V, F = D.sweep(cw, (0, -1, 0), 0.040 * pr, 0.024 * pr)
    out.append(D.make("hair_cowlick", V, F, sc, z0, "hair", (0.05, 0.05, 0.06), noshadow=True))
    return out


# ------------------------------------------------------------------ body
def build_body2(P, sc, z0):
    out = []
    nr_, nd_ = P["head_w"] * P["neck_w"] / 2, 0.85 * P["head_w"] * P["neck_w"] / 2
    yn = 0.10
    zc = -P["neck_len"] + 0.03
    ref = lambda c: (0, yn, c[2])  # noqa: E731
    # neck: narrower under the jaw, widening into the shoulders (short neck)
    zs = np.linspace(0.28, zc - 0.30, 14)
    rings = np.stack([D.ring_xy(nr_ * (0.90 + 0.40 * np.clip((-z + 0.05) / 0.30, 0, 1)), nd_ * (0.90 + 0.30 * np.clip((-z + 0.05) / 0.30, 0, 1)), yn, z, n_exp=2.0) for z in zs])
    V, F = D.tube(rings)
    out.append(D.make("neck", V, F, sc, z0, "skin", (0.9, 0.7, 0.3), ref=ref, noshadow=True))
    # shirt: linear-slope trapezoid shoulders, torso narrowing to the waist; neckline dips in front over the first K rings
    dz = P["stripe_h"] / 4
    nz = int(1.60 / dz)
    zl = zc - dz * np.arange(nz + 1)
    wn, dn = nr_ * 1.30, nd_ * 1.30
    u = np.clip((zc - zl) / P["sh_drop"], 0, 1)
    k_ = 0.16
    a_ = u / 0.92
    sm = lambda a: 0.5 * (a + 1 - np.sqrt((a - 1) ** 2 + k_ ** 2))  # noqa: E731  smooth min(a, 1): straight slope, tight round at the shoulder tip
    g = (sm(a_) - sm(0.0)) / (sm(1 / 0.92) - sm(0.0))
    g = np.clip(g, 0, 1)
    Wt = (wn + (P["torso_w"] * P["sh_half"] - wn) * g) * (1 - P["waist"] * np.clip((zc - zl - P["sh_drop"]) / 0.8, 0, 1) ** 0.8)
    Dt = dn + (P["trunk_d"] - dn) * (1 - (1 - u) ** 3.0)
    K, dip = 9, 0.05
    shirt = []
    for i in range(len(zl)):
        r = D.ring_xy(Wt[i], Dt[i], yn, zl[i], nk=72, n_exp=2.4)
        if i < K:
            front = np.clip(-(r[:, 1] - yn) / Dt[i], 0, 1) ** 1.5
            r[:, 2] -= dip * front * (1 - i / K)
        shirt.append(r)
    V, F = D.tube(np.stack(shirt))
    out.append(D.make("shirt", V, F, sc, z0, "cloth", (0.9, 0.3, 0.2), ref=ref))
    # arms: angled sleeve (cloth) + bare arm (skin) from the same centre line
    ra = P["arm_r"]
    za = zc - P["sh_drop"] * 1.10
    xj = P["sh_half"] - ra * 1.04
    nz_a = int(1.30 / dz)
    phi = np.linspace(np.pi / 2, 0.0, 9)[1:]            # closed round shoulder cap (the old open top drew a stray border line)
    zz = np.concatenate([za + ra * np.cos(phi), za - dz * np.arange(1, nz_a)])
    rr = np.concatenate([np.maximum(ra * np.sin(phi), 0.02 * ra), np.full(len(zz) - 8, ra)])
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    z_cuff = za - P["sleeve"]
    for side in (1, -1):
        xc = side * (xj + P["slant"] * np.clip(za - zz, 0, None))
        cuff = [i for i in range(len(zz)) if zz[i] >= z_cuff]
        def arm_rings(idx, k, taper):
            return np.stack([np.stack([xc[i] + k * rr[i] * (1 + taper * (za - zz[i])) * np.cos(a), yn + 0.9 * k * rr[i] * (1 + taper * (za - zz[i])) * np.sin(a), np.full_like(a, zz[i])], -1) for i in idx])
        V, F = D.tube(arm_rings(cuff, 1.04, 0.0))
        out.append(D.make("sleeve_%d" % side, V, F, sc, z0, "cloth", (0.9, 0.3, 0.2), ref=(lambda xs_: (lambda c: (xs_, yn, c[2])))(side * xj)))
        low = [i for i in range(len(zz)) if zz[i] <= z_cuff + 0.06]
        V, F = D.tube(arm_rings(low, 0.80, -0.10))
        out.append(D.make("arm_%d" % side, V, F, sc, z0, "skin", (0.9, 0.7, 0.3), ref=(lambda xs_: (lambda c: (xs_, yn, c[2])))(side * xj), noshadow=True))
    for o in [o for o in out if o.name.startswith(("shirt", "sleeve"))]:
        out.append(D.stripes(o, P, sc, z0, zc, dz))
    # crew-neck rib collar, dipping in front
    b = np.linspace(0, 2 * np.pi, 56, endpoint=False)
    front = np.clip(-np.sin(b), 0, 1) ** 1.5
    Cc = np.stack([wn * np.cos(b), yn + dn * np.sin(b), zc - dip * front], -1)
    nrm = np.stack([np.cos(b) / wn, np.sin(b) / dn, 0 * b], -1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    al = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    rr_ = 0.026
    rib = np.array([Cc[k] + nrm[k][None, :] * (rr_ * np.cos(al))[:, None] + np.array([0, 0, 1.0])[None, :] * (rr_ * 0.9 * np.sin(al))[:, None] for k in range(len(b))])
    V, F = D.tube(np.concatenate([rib, rib[:1]], 0), cap_end=False)
    out.append(D.make("collar", V, F, sc, z0, "stone", (0.95, 0.9, 0.8), ref=ref))
    return out, zc


# ------------------------------------------------------------------ head: bake + custom normals + chin blocker
def _ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def bake_head(head, sc, z0, cy=0.95, th0=42.0, th1=88.0, cz=0.47, flat_z=0.8):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(head.evaluated_get(dg))
    if not len(me.materials):
        me.materials.append(head.data.materials[0])
    for p in me.polygons:
        p.use_smooth = True
    old = head.data
    head.modifiers.clear()
    head.data = me
    bpy.data.meshes.remove(old)
    me.update()
    n = len(me.vertices)
    co, nt = np.empty(n * 3), np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", nt)
    p = (co.reshape(-1, 3) - np.array([0, 0, z0])) / sc
    nt = nt.reshape(-1, 3)
    th = np.degrees(np.abs(np.arctan2(p[:, 0], -p[:, 1])))
    t = p[:, 2]
    nf = p - np.array([0.0, cy, cz])
    nf[:, 2] *= flat_z
    nf /= np.linalg.norm(nf, axis=1, keepdims=True)
    w = ((1 - _ss(th0, th1, th)) * _ss(0.06, 0.20, t) * (1 - _ss(0.86, 0.98, t)))[:, None]
    nn = nt * (1 - w) + nf * w
    nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    me.normals_split_custom_set_from_vertices([tuple(float(c) for c in v) for v in nn])
    return me


def chin_blocker(head, sc, z0, k=0.94):
    cl = head.copy()
    cl.data = head.data.copy()
    cl.name = "chin_blocker"
    for key in ("cs_noselfshadow", "cs_tvals"):
        if key in cl:
            del cl[key]
    c = np.array([0, 0.0, z0 + 0.5 * sc])
    for v in cl.data.vertices:
        v.co = tuple(c + (np.array(v.co) - c) * k)
    cl["cs_noline"] = True
    cl.visible_camera = False
    bpy.context.scene.collection.objects.link(cl)
    return cl


# ------------------------------------------------------------------ two-tone material
def two_tone(name, lit, shade, thr, hi=None, thr_hi=0.95):
    import cs_util as U
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N = nt.nodes
    diff, s2r, bw, ramp, em, out = (N.new("ShaderNodeBsdfDiffuse"), N.new("ShaderNodeShaderToRGB"), N.new("ShaderNodeRGBToBW"),
                                    N.new("ShaderNodeValToRGB"), N.new("ShaderNodeEmission"), N.new("ShaderNodeOutputMaterial"))
    diff.inputs["Color"].default_value = (1, 1, 1, 1)
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = U.hex_lin(shade)
    e = ramp.color_ramp.elements.new(thr)
    e.color = U.hex_lin(lit)
    if hi:
        e2 = ramp.color_ramp.elements.new(thr_hi)
        e2.color = U.hex_lin(hi)
    ramp.color_ramp.elements[-1].color = U.hex_lin(hi or lit)      # the default end stop is white: intensities > 1 would blow out
    L = nt.links
    L.new(diff.outputs[0], s2r.inputs[0])
    L.new(s2r.outputs[0], bw.inputs[0])
    L.new(bw.outputs[0], ramp.inputs[0])
    L.new(ramp.outputs[0], em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    return m


def patch_materials(sc, S):
    thr = S["shading"]["threshold_low"] + (max(S["shading"]["threshold_high"], S["shading"]["threshold_low"] + 0.05) - S["shading"]["threshold_low"]) / max(S["shading"]["steps"], 1)
    mats = {"skin": two_tone("tt_skin", SKIN["lit"], SKIN["shade"], thr), "hair": two_tone("tt_hair", HAIR["lit"], HAIR["shade"], thr, HAIR["hi"], HAIR["thr_hi"])}
    for o in sc.objects:
        r = o.get("cs_role")
        if o.type == "MESH" and r in mats and len(o.material_slots) and o.name != "chin_blocker":
            o.material_slots[0].material = mats[r]


# ------------------------------------------------------------------ render
def project(sc, cam, head, bvh, P, sc_h, z0, x, t):
    from bpy_extras.object_utils import world_to_camera_view
    h = bvh.ray_cast(Vector((x * sc_h, -3 * sc_h, z0 + t * sc_h)), Vector((0, 1, 0)))
    u = world_to_camera_view(sc, cam, h[0])
    return [u.x * sc.render.resolution_x, (1 - u.y) * sc.render.resolution_y]


def build_decal2(P, head, sc, z0, imgs, nmin=0.40):
    """cf_designed.build_decal with a facing mask: no decal sheet near the silhouette (it made the outline beaded at the temples)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(head, dg)
    NX, NZ = 120, 132
    xs, zs = np.linspace(-0.5, 0.5, NX) * sc, z0 + np.linspace(-0.05, 0.80, NZ) * sc
    idx = -np.ones((NZ, NX), int)
    V, UV = [], []
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            h = bvh.ray_cast(Vector((x, -3 * sc, z)), Vector((0, 1, 0)))
            if h[0] is not None and -h[1].y >= nmin:
                idx[j, i] = len(V)
                V.append(np.array(h[0]) + np.array(h[1]) * 0.0015 * sc)
                UV.append(((x / sc + 0.5), (z - z0) / sc / 0.85 + 0.05 / 0.85))
    F = [(idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]) for j in range(NZ - 1) for i in range(NX - 1)
         if min(idx[j, i], idx[j, i + 1], idx[j + 1, i], idx[j + 1, i + 1]) >= 0]
    me = bpy.data.meshes.new("decal")
    me.from_pydata([tuple(float(c) for c in v) for v in V], [], [tuple(int(v) for v in f) for f in F])
    layer = me.uv_layers.new(name="front")
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    layer.data.foreach_set("uv", np.array(UV)[vi].ravel())
    for p_ in me.polygons:
        p_.use_smooth = True
    mat = bpy.data.materials.new("decal_mat")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = imgs["neutral"]
    mat.node_tree.links.new(tex.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(mat)
    o = bpy.data.objects.new("decal", me)
    bpy.context.scene.collection.objects.link(o)
    o["cs_role"], o["cs_noselfshadow"] = "decal", True
    return o, tex


def render_set2(name, P, views, res=(520, 520)):
    sys.path.insert(0, D.BENCH)
    import apply_style as A
    import cs_materials as CM
    import cs_util as U
    sc, cam = D.new_scene(res)
    H = P["head_h"]
    z0 = (P["heads"] - 1) * H
    head = D.build_head(P, H, z0)
    D.build_ears(P, H, z0)
    build_hair2(P, H, z0)
    build_body2(P, H, z0)
    bake_head(head, H, z0)
    chin_blocker(head, H, z0)
    imgs = {}
    for e in D.EMOS:
        im = bpy.data.images.load(os.path.join(TEX2, name, e + ".png"))
        im.alpha_mode = "STRAIGHT"
        im.use_fake_user = True
        imgs[e] = im
    decal, tex = build_decal2(P, head, H, z0, imgs)
    bpy.context.view_layer.update()
    bvh = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())
    S = D.style(U)
    os.makedirs(FRAMES2, exist_ok=True)
    info = {}
    te, tm = 1 - P["eye_line"], 1 - P["mouth_line"]
    for vname, caz, kaz in views:
        a = math.radians(caz)
        target = Vector((0, 0.04 * H, z0 + H * FRAME_ZC))
        d = FRAME_H * H / 0.4234
        cam.location = target + Vector((math.sin(a) * d, -math.cos(a) * d, 0.03 * d))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        sc.camera = cam
        S["light"]["overrides"]["key"].update(azimuth=kaz, elevation=KEY_EL)
        for emo, tag in [(e, "face") for e in D.EMOS] + [("neutral", "noface")]:
            if vname == "q3" and tag == "face" and name != "storybook":
                continue
            CM.restore_materials(sc)
            tex.image = imgs[emo]
            decal.hide_render = tag == "noface"
            A.apply_style(sc, S, 24)
            patch_materials(sc, S)
            path = "%s/%s_%s_%s%s.png" % (FRAMES2, name, vname, emo, "_noface" if tag == "noface" else "")
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
        # metric info: face-zone hull points + landmarks (px)
        from bpy_extras.object_utils import world_to_camera_view
        pts = []
        for v in head.data.vertices:
            t = (v.co.z - z0) / H
            co = head.matrix_world @ v.co
            if 0.10 <= t <= 0.72 and (head.matrix_world.to_3x3() @ v.normal).dot(cam.location - co) > 0.15:
                u = world_to_camera_view(sc, cam, co)
                pts.append([u.x * res[0], (1 - u.y) * res[1]])
        sep = P["eye_sep"] / 2
        info[vname] = dict(hull=pts, eyeL=project(sc, cam, head, bvh, P, H, z0, -sep, te), eyeR=project(sc, cam, head, bvh, P, H, z0, sep, te),
                           mouth=project(sc, cam, head, bvh, P, H, z0, 0, tm), eye_r=D.eye_geom(P) * res[0] * H / (FRAME_H * H) * math.cos(a) * 1.0)
    return info


def main(sets):
    allinfo = {}
    for nm in sets:
        allinfo[nm] = render_set2(nm, SETS[nm], VIEWS[nm])
    json.dump(allinfo, open("%s/info_r2_%s.json" % (D.WORK, "_".join(sets)), "w"))
    print("RENDER2 done", sets)


if __name__ == "__main__":
    if bpy is None:
        {"tex": make_textures2}[sys.argv[1]]()
    else:
        a = sys.argv[sys.argv.index("--") + 1:]
        main(a[1:] if a and a[0] == "render" and len(a) > 1 else list(SETS))
