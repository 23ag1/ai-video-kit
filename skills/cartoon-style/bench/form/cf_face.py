"""Face layer: cartoon eyes (MPFB eyeball mesh, re-UV'd polar around the gaze axis + procedural iris/pupil/highlight image + own material),
simplified brows (two tapered bars shrink-wrapped to the skin), and expressions (MPFB expression units as shape keys + brow bar keys).
refresh(base, G) is called by cf_core.apply_genre after every genre switch."""
import json
import os

import bpy
import numpy as np

import cf_core as C
import cf_head as H
import cf_parts as P

THETA_MAX = 1.25   # rad of eyeball (from the gaze axis) covered by the polar texture disc
UNITS = ["eye-left-closure", "eye-right-closure", "eye-left-opened-up", "eye-right-opened-up", "eyebrows-left-up", "eyebrows-right-up",
         "eyebrows-left-inner-up", "eyebrows-right-inner-up", "eyebrows-left-down", "eyebrows-right-down"]   # MPFB units; mouth units are NOT used (own jaw key + drawn mouth)
EMO = {
    "neutral": {},
    "surprise": {"eyebrows-left-up": 1.0, "eyebrows-right-up": 1.0, "eyebrows-left-inner-up": 0.4,
                 "eyebrows-right-inner-up": 0.4, "jaw-drop": 0.8},
    "laugh": {"jaw-drop": 1.0, "eye-left-closure": 0.5, "eye-right-closure": 0.5, "eyebrows-left-up": 0.35, "eyebrows-right-up": 0.35},
}
BROW_EMO = {"neutral": (0.0, 0.0, 0.0), "surprise": (0.40, 0.20, -0.10), "laugh": (0.15, 0.15, 0.10)}   # lift, arch, tilt (in eye radii)


def member(base, role):
    arm, fam = C.family(base)
    return next((o for o in fam if o.get("cf_role") == role), None)


# ------------------------------------------------------------------ eyes
def _paint(size, iris_r, pupil, rgb):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    x, y = (x + 0.5) / size * 2 - 1, (y + 0.5) / size * 2 - 1
    rho = np.hypot(x, y)
    ri = iris_r / THETA_MAX
    sm = lambda e0, e1, v: np.clip((v - e0) / (e1 - e0), 0, 1)  # noqa: E731
    img = np.ones((size, size, 4), np.float32)
    sclera = np.array([0.97, 0.96, 0.93])
    col = np.broadcast_to(sclera, (size, size, 3)).copy()
    col *= (1 - 0.18 * sm(0.75, 1.0, rho))[..., None]
    ir = np.array(rgb, np.float32)
    t = rho / max(ri, 1e-4)
    iris = ir[None, None, :] * (1.15 - 0.45 * sm(0.55, 0.98, t))[..., None]
    mask = 1 - sm(0.97, 1.0, t)
    col = col * (1 - mask[..., None]) + iris * mask[..., None]
    pm = 1 - sm(pupil - 0.03, pupil + 0.03, t)
    col = col * (1 - pm[..., None]) + np.array([0.015, 0.012, 0.014]) * pm[..., None]
    for (cx, cy, rad, a) in ((-0.36, 0.36, 0.25, 1.0), (0.42, -0.34, 0.11, 0.9)):
        d = np.hypot(x - cx * ri, y - cy * ri)
        hm = (1 - sm(rad * ri * 0.85, rad * ri, d)) * a
        col = col * (1 - hm[..., None]) + hm[..., None]
    img[..., :3] = np.clip(col, 0, 1)
    return img


def _uv_polar(eyes):
    me = eyes.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    uv = np.zeros((n, 2), np.float32)
    for s in (1, -1):
        m = co[:, 0] * s > 0
        d = co[m] - co[m].mean(0)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        th = np.arccos(np.clip(-d[:, 1], -1, 1))
        ph = np.arctan2(d[:, 2], d[:, 0])
        rho = np.clip(th / THETA_MAX, 0, 1)
        uv[m, 0] = 0.5 + 0.5 * rho * np.cos(ph)
        uv[m, 1] = 0.5 + 0.5 * rho * np.sin(ph)
    layer = me.uv_layers.new(name="cf_polar") if "cf_polar" not in me.uv_layers else me.uv_layers["cf_polar"]
    me.uv_layers.active = layer
    layer.active_render = True   # an Image Texture node without a UV Map node samples the ACTIVE RENDER layer
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    layer.data.foreach_set("uv", uv[vi].ravel())


def _eye_material(name, img):
    m = bpy.data.materials.new("cf_eye_" + name)
    m.use_nodes = True
    nt = m.node_tree
    p = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Linear"
    tex.extension = "EXTEND"
    nt.links.new(tex.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(tex.outputs["Color"], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 0.55
    p.inputs["Roughness"].default_value = 0.4
    m.diffuse_color = (0.9, 0.9, 0.9, 1)
    m.use_fake_user = True
    return m


def cartoon_eyes(base, G, on=True):
    eyes = member(base, "eyes")
    if eyes is None:
        return
    eyes.pop("cs_orig", None)   # apply_style records the CURRENT slot material as the original: it must see ours
    nm = base.name
    if "cf_native_mat" not in eyes:
        eyes["cf_native_mat"] = eyes.material_slots[0].material.name
        _uv_polar(eyes)
        size = 512
        img = bpy.data.images.new("cf_eye_img_" + nm, size, size, alpha=True)
        img.use_fake_user = True
        eyes["cf_img"] = img.name
        eyes["cf_mat"] = _eye_material(nm, img).name
    if not on:
        eyes.data.uv_layers.active = eyes.data.uv_layers[0]
        eyes.data.uv_layers[0].active_render = True
        eyes.material_slots[0].material = bpy.data.materials[eyes["cf_native_mat"]]
        return
    eyes.pop("cs_noline", None)
    eyes.pop("cs_ovr", None)
    eyes.data.uv_layers.active = eyes.data.uv_layers["cf_polar"]
    eyes.data.uv_layers["cf_polar"].active_render = True
    rgb = base.get("cf_iris", [0.30, 0.17, 0.08])
    arr = _paint(512, G["iris"], G["pupil"], rgb)
    img = bpy.data.images[eyes["cf_img"]]
    img.pixels.foreach_set(arr.ravel())
    img.update()
    eyes.material_slots[0].material = bpy.data.materials[eyes["cf_mat"]]
    eyes["cs_role"] = "eye"


def eye_state(base):
    """Current eye centres and radius (armature space) from the live rest coordinates of the eyeball mesh."""
    arm, _ = C.family(base)
    eyes = member(base, "eyes")
    R, t = C.to_arm(eyes, arm)
    E = C.coords(eyes, include=("cf_",)) @ R.T + t
    out = []
    for s in (1, -1):
        m = E[:, 0] * s > 0
        c = E[m].mean(0)
        out.append((s, c, float(np.linalg.norm(E[m] - c, axis=1).max())))
    return out


# ------------------------------------------------------------------ brows
def rebuild_brows(base, G, on=True):
    arm, fam = C.family(base)
    for o in [o for o in fam if o.get("cf_role") == "brow_bar"]:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    arm, fam = C.family(base)
    for o in fam:
        if o.get("cf_role") == "native_brow":
            o.hide_render = o.hide_viewport = on
    if not on or member(base, "eyes") is None:
        return
    rgb = base.get("cf_brow_rgb", [0.05, 0.04, 0.04])
    n = 9
    ts = np.linspace(0, 1, n)
    V, F, keys = [], [], {k: [] for k in BROW_EMO}
    for s, c, r in eye_state(base):
        w = 0.20 * r * G["brow_t"] * (1.0 - 0.40 * ts)
        xs = c[0] + s * r * (-0.85 + 1.4 * G["brow_w"] * ts)
        zs = c[2] + G["brow_gap"] * r + 0.30 * r * np.sin(np.pi * ts) - 0.30 * r * ts
        ys = np.full(n, c[1] - 1.8 * r)
        off = len(V)
        for i in range(n):
            V.append((xs[i], ys[i], zs[i] + w[i]))
            V.append((xs[i], ys[i], zs[i] - w[i]))
        for i in range(n - 1):
            F.append((off + 2 * i, off + 2 * i + 1, off + 2 * i + 3, off + 2 * i + 2))
        for k, (lift, arch, tilt) in BROW_EMO.items():
            g = G["expr_gain"]
            for i in range(n):
                dz = r * g * (lift + arch * np.sin(np.pi * ts[i]) + tilt * (ts[i] - 0.5) * 2)
                keys[k] += [(0, 0, dz), (0, 0, dz)]
    mat = P.flat_material("cf_brow_mat_" + base.name, rgb)
    o = P.mesh_obj("cf_brow_bar", V, F, mat, "brow", base)
    o["cf_role"] = "brow_bar"
    o["cf_nobake"], o["cf_emo"], o["cf_part"] = True, 1, "A"
    if base.get("cf_brow_ovr"):
        o["cs_ovr"] = base["cf_brow_ovr"]
    base_co = np.array(V)
    for k, d in keys.items():
        if k != "neutral":
            C.write_key(o, "emo_" + k, np.array(d))
    sw = o.modifiers.new("cf_wrap", "SHRINKWRAP")
    sw.target, sw.wrap_method = base, "NEAREST_SURFACEPOINT"   # always lands on the skin, also when an expression key lifts the bar off the face
    sw.offset = 0.0015
    o.hide_render = False
    return o


# ------------------------------------------------------------------ landmarks on the skin (vertex ids; live positions follow the genre)
def mark_landmarks(base):
    arm, L, R, t, P_ = H.frame(base)
    U, zc, hh = L["U"], L["z_chin"], L["hh"]
    ez = L["eye"][0][1][2]
    mid = np.where(H.body_mask(base, len(P_)) & (np.abs(P_[:, 0]) < 0.004 * U) & (P_[:, 2] > zc) & (P_[:, 2] < ez) & (P_[:, 1] < L["yc"]))[0]
    near = mid[np.abs(P_[mid, 2] - (zc + 0.21 * hh)) < 0.02 * hh]
    base["cf_mouth_i"] = int(near[np.argmin(P_[near, 1])])
    nz = mid[P_[mid, 2] > ez - 0.07 * U]
    base["cf_nose_i"] = int(nz[np.argmin(P_[nz, 1])])


def live(base):
    arm, L, R, t, _ = H.frame(base)
    Pl = C.coords(base, include=("cf_",)) @ R.T + t
    return L, R, t, Pl[int(base["cf_mouth_i"])], Pl[int(base["cf_nose_i"])]


# ------------------------------------------------------------------ A parts: lids, nose arc, mouth layers (flat shapes shrink-wrapped to the skin, one key per emotion)
EMOS = ("neutral", "surprise", "laugh")


def _strip(top, bot):
    n = len(top)
    return np.vstack([top, bot]), [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)]


def _part(base, name, shapes, ovr, offset, R, t):
    V0, F = _strip(*shapes["neutral"])
    o = P.mesh_obj(name, H.to_local(R, t, V0).tolist(), F, P.flat_material("cf_" + name + "_mat", (0.1, 0.1, 0.1)), "brow", base)
    o["cf_role"], o["cf_part"], o["cf_emo"], o["cf_nobake"] = "a_part", "A", 1, True
    o["cs_ovr"] = json.dumps(dict(ovr, flat=True))
    for e in ("surprise", "laugh"):
        V, _ = _strip(*shapes[e])
        C.write_key(o, "emo_" + e, H.to_local(R, 0 * t, V - V0))
    sw = o.modifiers.new("cf_wrap", "SHRINKWRAP")
    sw.target, sw.wrap_method, sw.offset = base, "NEAREST_SURFACEPOINT", offset
    sm = o.modifiers.new("cf_smooth", "SMOOTH")   # undo the polygon facets of the skin the layers were snapped to
    sm.factor, sm.iterations = 0.6, 8
    return o


def mouth_shapes(emo, m):
    """layer -> (X, Ztop, Zbot) offsets from the mouth anchor; m = mouth half-width unit. Same sample count for every emotion."""
    x = np.linspace(-1, 1, 21)
    ax = np.abs(x)
    tp = lambda p, q=0.8: np.clip(1 - ax ** p, 0, 1) ** q  # noqa: E731
    z0 = 0 * x
    if emo == "neutral":
        W = 0.80 * m
        mid = 0.15 * W * x ** 2
        return {"lip": (W * x, mid + 0.36 * m * tp(3), mid - 0.44 * m * tp(3)), "open": (W * x, mid + 0.15 * m * tp(2.2), mid - 0.15 * m * tp(2.2)),
                "tongue": (W * x, mid, mid), "teeth": (W * x, mid, mid)}
    if emo == "surprise":
        W, h, c = 0.36 * m, 0.58 * m, -0.50 * m
        e = np.sqrt(np.clip(1 - x ** 2, 0, 1))
        return {"lip": ((W + 0.16 * m) * x, c + (h + 0.16 * m) * e, c - (h + 0.17 * m) * e), "open": (W * x, c + h * e, c - h * e),
                "tongue": (W * x, c - h * e, c - h * e), "teeth": (W * x, c + h * e, c + h * e - 0.01 * m * e)}
    W = 1.0 * m
    top = 0.14 * W * x ** 2 - 0.02 * m
    bot = top - 1.05 * W * np.clip(1 - ax ** 2.2, 0, 1) ** 0.7
    teeth_b = top - 0.30 * W * np.clip(1 - (ax / 0.85) ** 4, 0, 1)
    tongue_t = bot + 0.30 * W * np.clip(1 - (ax / 0.70) ** 2, 0, 1) ** 0.8
    return {"lip": (1.07 * W * x, top + 0.15 * W * tp(3), bot - 0.17 * W * tp(3)), "open": (W * x, top, bot), "tongue": (W * x, np.maximum(tongue_t, bot), bot),
            "teeth": (W * x, top, np.minimum(np.maximum(teeth_b, bot), top))}


def rebuild_parts(base, G, on=True):
    arm, fam = C.family(base)
    for o in [o for o in fam if o.get("cf_role") == "a_part"]:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    if not on or member(base, "eyes") is None or "cf_mouth_i" not in base:
        return
    L, R, t, M, N = live(base)
    U = L["U"]
    es = eye_state(base)
    cx = abs(es[0][1][0])
    ylift = -0.012 * U
    # lids
    for s, c, r in es:
        th = np.linspace(np.pi * 0.96, -0.20, 15)
        shapes = {}
        for e, (k, dz, wm) in {"neutral": (0.62, 0.04, 0.0), "surprise": (0.85, 0.10, 0.0), "laugh": (0.40, -0.05, 1.6)}.items():
            ctr = np.c_[c[0] + s * 1.18 * r * np.cos(th), np.full(15, c[1] + ylift - 1.2 * r), c[2] + (k * np.sin(th) + dz) * r]
            w = 0.20 * r * wm * (0.25 + 0.75 * np.clip(np.sin(th), 0, 1) ** 0.6)
            shapes[e] = (ctr + np.c_[0 * w, 0 * w, w], ctr - np.c_[0 * w, 0 * w, w])
        _part(base, "lid_%s" % ("L" if s > 0 else "R"), shapes, {"colour": "@ink"}, 0.0018 * U, R, t)
    # nose arc
    tt = np.linspace(-1, 1, 15)
    ctr = np.c_[N[0] + 0.46 * cx * tt, np.full(15, N[1] + ylift), N[2] - 0.20 * cx * (1 - tt ** 2) - 0.05 * cx]
    w = 0.075 * cx * np.clip(1 - np.abs(tt) ** 2.5, 0, 1) ** 0.8
    sh = (ctr + np.c_[0 * w, 0 * w, w], ctr - np.c_[0 * w, 0 * w, w])
    _part(base, "nose", {e: sh for e in EMOS}, {"colour": "@ink"}, 0.0020 * U, R, t)
    # mouth layers
    m = 1.3 * cx
    ms = {e: mouth_shapes(e, m) for e in EMOS}
    cols = {"lip": {"colour": "@lip"}, "open": {"colour": "@ink"}, "tongue": {"colour": "@lip"}, "teeth": {"colour": "@paper"}}
    for k, off in (("lip", 0.0022), ("open", 0.0030), ("tongue", 0.0038), ("teeth", 0.0046)):
        sh = {e: (np.c_[M[0] + ms[e][k][0], np.full(21, M[1] + ylift), M[2] + ms[e][k][1]], np.c_[M[0] + ms[e][k][0], np.full(21, M[1] + ylift), M[2] + ms[e][k][2]]) for e in EMOS}
        _part(base, "mouth_" + k, sh, cols[k], off * U, R, t)


# ------------------------------------------------------------------ variants + expressions
def ball_material(base, eyes):
    nm = "cf_ball_" + base.name
    if nm not in bpy.data.materials:
        bpy.data.materials.new(nm)
        m = bpy.data.materials[nm]
        m.use_nodes = True
        m.diffuse_color = (0.8, 0.6, 0.5, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.8, 0.6, 0.5, 1)
        m.use_fake_user = True
    return bpy.data.materials[nm]


def apply_variant(base, variant=None):
    """A = sculpted parts (cartoon eyeballs, lids, brow bars, nose arc, mouth layers); B = drawn decal over skin-coloured eyeballs."""
    variant = variant or base.get("cf_variant", "A")
    base["cf_variant"] = variant
    cart = base.get("cf_genre", "realistic") != "realistic"
    arm, fam = C.family(base)
    for o in fam:
        part = o.get("cf_part")
        if part:
            o["cf_hide"] = (part != variant) or not cart
        if part or o.get("cf_role") in ("brow_bar", "eyes"):
            o.visible_shadow = not cart   # features must not cast shadows onto the face (eyeball bulge made the 'dark mask' under the eyes)
    eyes = member(base, "eyes")
    if eyes is not None and cart and variant == "B":
        eyes.pop("cs_orig", None)
        eyes.material_slots[0].material = ball_material(base, eyes)
        eyes["cs_role"], eyes["cs_noline"] = "skin", 1
        if base.get("cs_ovr"):
            eyes["cs_ovr"] = base["cs_ovr"]
    elif eyes is not None and cart:
        cartoon_eyes(base, GN_current(base), True)


def GN_current(base):
    import genres as GN
    return GN.resolve(base.get("cf_genre", "realistic"), C._cached(base) and C.bucket_of(base, C._cached(base)) or "adult")


def set_emotion(base, name, gain=None):
    G = GN_current(base)
    variant = base.get("cf_variant", "A")
    g = gain if gain is not None else G["expr_gain"] * max(1.0, G["hs"]) ** 0.7
    table = EMO[name] if variant == "A" else {k: v for k, v in EMO[name].items() if k == "jaw-drop"}
    for o in C.family(base)[1]:
        sk = o.data.shape_keys
        if not sk:
            continue
        for kb in sk.key_blocks:
            if not kb.name.startswith("emo_"):
                continue
            u = kb.name[4:]
            if o.get("cf_emo"):
                kb.value = 1.0 if u == name else 0.0
            elif u == "jaw-drop":
                kb.value = table.get(u, 0.0)
            elif "opened" in u:   # cartoon eyes sit wide open (the MPFB lid slit made them read bored)
                kb.value = 0.0 if (name == "laugh" or variant != "A") else (2.2 if name == "surprise" else 1.7 * G["eye_open"])
            else:
                kb.value = table.get(u, 0.0) * g
    dec = member(base, "decal")
    if dec is not None and dec.get("cf_img_" + name):
        mat = bpy.data.materials[dec["cf_mat"]]
        node = next(n for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
        node.image = bpy.data.images[dec["cf_img_" + name]]


def load_expressions(base, race="caucasian"):
    from bl_ext.blender_org.mpfb.services.locationservice import LocationService
    from bl_ext.blender_org.mpfb.services.targetservice import TargetService
    root = LocationService.get_mpfb_data("targets")
    have = base.data.shape_keys.key_blocks if base.data.shape_keys else {}
    for u in UNITS:
        nm = "emo_" + u
        if nm in have:
            continue
        for ext in (".target.gz", ".target"):
            p = os.path.join(root, "expression", "units", race, u + ext)
            if os.path.exists(p):
                TargetService.load_target(base, p, weight=0.0, name=nm)
                break
    if "emo_jaw-drop" not in base.data.shape_keys.key_blocks:
        H.jaw_key(base)
    for o in C.family(base)[1]:
        if o.get("cf_nn") is not None:
            H.follow_keys(base, o)
    for k in base.data.shape_keys.key_blocks:
        if k.name.startswith("emo_"):
            k.slider_max = 2.5
            k.value = 0.0


def refresh(base, G):
    on = bool(G["cartoon_eyes"])
    cartoon_eyes(base, G, on)
    rebuild_brows(base, G, on)
    rebuild_parts(base, G, on)
    base["cf_genre_hook"] = G["genre"]
    apply_variant(base)


C.FACE_HOOK = refresh
