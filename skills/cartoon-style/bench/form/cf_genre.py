"""GENRE renderer for the cast (grandpa, neighbour, grandson): one scene, one style, every layer of the style drives the cast.
  Blender -b -P cf_genre.py -- <style> [--keep] [--shots a,b,c,d] [--samples 32]      (run_genres.sh does all styles)
Pipeline inside one process: build the 3 characters (cf_cast_base.setup/build_char, one scene, shifted to their slots) + background (board wall, window with
sky + garden, table edge) -> geom json -> /usr/local/bin/python3 cf_genre_tex.py (face textures drawn by the STYLE's stroke mode) -> per shot: apply_style (ALL
materials of the cast come from the style: skin via cs_ovr colour + shading/sss/rim/spec/bump of the style, face drawing = texture decal mixed into that
material, eyes = cf_base.eye_mat re-shaded by the style) -> render.
Shots: a trio waist-up in front of the window (9:16), b grandpa 3/4 laughing, c neighbour 3/4, d grandson front, surprised.
Output: ~/Desktop/cartoon-pipeline/styles/<style>/frames/{a_trio,b_grandpa,c_neighbor,d_kid}.png  (540x960)."""
import copy
import json
import math
import os
import random
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cf_base as B  # noqa: E402
import cf_cast_base as C  # noqa: E402
import cf_designed as D  # noqa: E402
import cf_cast_face as FA  # noqa: E402

bpy = D.bpy
sys.path.insert(0, D.BENCH)
import apply_style as A  # noqa: E402
import cs_materials as CM  # noqa: E402
import cs_util as U  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

ROOT = os.path.expanduser("~/Desktop/cartoon-pipeline/styles")
RES = (540, 960)
ORDER = ("grandpa", "neighbor", "kid")
SLOT = {"grandpa": (-0.48, 0.08, 0.0), "neighbor": (0.48, 0.08, 0.0), "kid": (0.0, 0.0, 0.42)}
WIN = dict(x0=-0.55, x1=0.55, z0=1.5, z1=2.9)
KID_CLOTH = {"shirt": "#E8442C", "sleeve_1": "#E8442C", "sleeve_-1": "#E8442C", "collar": "#F2B227", "shirt_stripes": "#F6ECD6", "sleeve_1_stripes": "#F6ECD6", "sleeve_-1_stripes": "#F6ECD6"}
GENRE = {
    "feature-3d": dict(face=dict(mode="soft", sigma=4.5, alpha=0.75, wscale=1.3, lid_wk=1.1), ink_mix=0.5, eye_ink="#17100C", smooth_eye=True, iris_lift=0.42),
    "tv-2d": dict(face=dict(mode="uniform", wscale=1.0), ink={"kid": "#1B1A2B", "grandpa": "#1B1A2B", "neighbor": "#1B1A2B"}, eye_ink="#1B1A2B", smooth_eye=False, sclera="#FFFFFF"),
    "warm-ink": dict(face=dict(mode="tapered"), ink={"kid": "#3B2819", "grandpa": "#3B2819", "neighbor": "#2A1710"}, eye_ink="#2B1A10", smooth_eye=False),
    "soft-clay": dict(face=dict(mode="soft", sigma=3.0, alpha=0.9, wscale=1.4, lid_wk=1.3), ink_mix=0.45, eye_ink="#2B1C16", smooth_eye=True),
}
IRIS_D = dict(kid=0.66, grandpa=0.60, neighbor=0.62)
BODIES = "--bodies" in sys.argv        # full bodies (cf_cast_body.py); without the flag everything below runs exactly as before
if BODIES:
    import cf_cast_body as BD  # noqa: E402
    C.BODIES = True
    SLOT = BD.SLOT


def fdir(style):
    return "%s/%s/%s%s" % (ROOT, style, "frames_bodies" if BODIES else "frames", os.environ.get("CF_SUF", "") if BODIES else "")


_SC = {}
_orig_new_scene = D.new_scene


def new_scene(res):
    if "sc" not in _SC:
        sc, cam = _orig_new_scene(res)
        bpy.data.objects.remove(bpy.data.objects["ground"])
        _SC.update(sc=sc, cam=cam)
    return _SC["sc"], _SC["cam"]


D.new_scene = new_scene


def lift(h, k, tgt="#D9A066"):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)
    t = np.array([int(tgt[i:i + 2], 16) for i in (1, 3, 5)], float)
    return "#%02X%02X%02X" % tuple(int(round(x + (y - x) * k)) for x, y in zip(c, t))


def mixhex(h, k):
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) * (1 - k)
    return "#%02X%02X%02X" % tuple(int(round(x)) for x in c)


# ------------------------------------------------------------------ background: board wall + window (sky behind: the world) + garden + table edge
def mk(name, bm, hexcol, role, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    m = bpy.data.materials.new("bg_" + name)
    m.use_nodes = True
    rgba = U.hex_lin(hexcol)
    m.diffuse_color = rgba
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = rgba
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o["cs_role"] = role
    o["cs_bg"] = True
    return o


def box(name, c, s, hexcol, role):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = (c[0] + v.co.x * s[0], c[1] + v.co.y * s[1], c[2] + v.co.z * s[2])
    return mk(name, bm, hexcol, role)


def blob(name, c, r, hexcol, role):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
    for v in bm.verts:
        v.co = (c[0] + v.co.x * r[0], c[1] + v.co.y * r[1], c[2] + v.co.z * r[2])
    return mk(name, bm, hexcol, role, True)


def make_bg():
    rnd = random.Random(7)
    for nm, c, s in (("bk_l", (-1.8, 0.92, 2.35), (2.5, 0.02, 4.7)), ("bk_r", (1.8, 0.92, 2.35), (2.5, 0.02, 4.7)), ("bk_lo", (0, 0.92, WIN["z0"] / 2), (1.1, 0.02, WIN["z0"])),
                     ("bk_hi", (0, 0.92, (WIN["z1"] + 4.7) / 2), (1.1, 0.02, 4.7 - WIN["z1"]))):
        box(nm, c, s, "#5A4333", "wood")
    for i in range(-12, 12):
        x, w = i * 0.2 + 0.1, 0.188
        base = np.array([0xD4, 0xB4, 0x8A]) * (0.94 + 0.12 * rnd.random())
        hx = "#%02X%02X%02X" % tuple(int(min(255, v)) for v in base)
        if x + w / 2 > WIN["x0"] and x - w / 2 < WIN["x1"]:
            box("pl_lo_%d" % i, (x, 0.85, WIN["z0"] / 2), (w, 0.06, WIN["z0"]), hx, "wood")
            zt = 4.7 - WIN["z1"]
            box("pl_hi_%d" % i, (x, 0.85, WIN["z1"] + zt / 2), (w, 0.06, zt), hx, "wood")
        else:
            box("pl_%d" % i, (x, 0.85, 2.35), (w, 0.06, 4.7), hx, "wood")
    fx, fz, fw, fd = (WIN["x0"] + WIN["x1"]) / 2, (WIN["z0"] + WIN["z1"]) / 2, WIN["x1"] - WIN["x0"], 0.09
    hh = WIN["z1"] - WIN["z0"]
    for nm, c, s in (("fr_l", (WIN["x0"] - 0.03, 0.78, fz), (0.08, fd, hh + 0.16)), ("fr_r", (WIN["x1"] + 0.03, 0.78, fz), (0.08, fd, hh + 0.16)),
                     ("fr_t", (fx, 0.78, WIN["z1"] + 0.03), (fw + 0.16, fd, 0.08)), ("fr_b", (fx, 0.76, WIN["z0"] - 0.03), (fw + 0.26, 0.16, 0.07)),
                     ("mull_v", (fx, 0.80, fz), (0.045, 0.05, hh)), ("mull_h", (fx, 0.80, fz + 0.15), (fw, 0.05, 0.045))):
        box(nm, c, s, "#F1E9D8", "stone")
    for nm, c, r, col, role in (("hill_a", (-0.5, 5.2, 0.9), (2.4, 1.7, 1.0), "#7FB069", "ground"), ("hill_b", (1.3, 6.8, 0.8), (2.8, 1.9, 1.3), "#6CA35C", "ground"),
                                ("hill_far", (-0.2, 10.0, 1.2), (5.0, 2.5, 1.5), "#9CC7A0", "ground"), ("tree_a", (-0.3, 4.1, 1.85), (0.55, 0.5, 0.6), "#4F8F4A", "foliage"),
                                ("tree_b", (0.55, 4.6, 1.75), (0.45, 0.42, 0.5), "#5FA04F", "foliage"), ("bush", (-0.85, 3.2, 1.45), (0.5, 0.4, 0.35), "#5C9A52", "foliage")):
        blob(nm, c, r, col, role)
    box("table_body", (0, -0.31, 0.52), (3.2, 0.38, 1.04), "#9B7552", "wood")
    box("table_top", (0, -0.31, 1.075), (3.3, 0.42, 0.05), "#C4A27A", "wood")


# ------------------------------------------------------------------ characters
def set_ovr(o, hex_, flat=False):
    o["cs_ovr"] = json.dumps(dict(colour=hex_, **({"flat": True} if flat else {})))


def cloth_hex(o, name):
    if name == "kid":
        for k, v in KID_CLOTH.items():
            if o.name == k:
                return v
    c = o.data.materials[0].diffuse_color[:3] if o.data.materials else (0.8, 0.8, 0.8)
    return "#%02X%02X%02X" % tuple(int(round(255 * U._l2s(x))) for x in c)


def build_char(name, ef, gen, geom_dir):
    sc = None
    K = copy.deepcopy(C.CAST[name])
    K["eye_scale"] = K["eye_scale"] * ef
    if BODIES:
        BD.apply_spec(K)
    D2 = C.D2
    D2.SKIN.update(lit=K["skin"][0], shade=K["skin"][1])
    D2.HAIR.update(K["hair"])
    B.EYE_COL["iris"], B.EYE_COL["ink"], B.EYE_COL["sclera"] = K["iris"], gen["eye_ink"], gen.get("sclera", "#FFFDF7")
    c = C.setup(K, RES)
    sc = c["sc"]
    eo = B.eye_openings(c)
    wp = c["wp"]
    ow = float(np.mean([max(e["xs"]) - min(e["xs"]) for e in eo]))
    Rn = float(c["eyes"][0].dimensions.x / 2 / c["H"])
    K["iris_deg"] = float(np.degrees(np.arcsin(min(IRIS_D[name] * ow / (2 * Rn), 0.95)))) - 3.0      # iris (+3 deg ink ring) / visible eye width: round 6, the upper lid covers its top (lid warp in cf_cast_base)
    K["pupil_deg"] = 0.45 * K["iris_deg"]
    Wn_ = (c["hv"][:, 2] - c["z0"]) / c["H"]
    Wf = float(2 * np.abs(c["hv"][(Wn_ > 0.20) & (Wn_ < 0.28), 0]).max() / c["H"])
    json.dump(dict(eyes=eo, wm=float(wp.zmap(B.MOUTH_W0)), eye=wp.eye().tolist(), nose_w=float(wp.zmap(K["warp"]["nose"])), W=Wf), open("%s/%s_geom.json" % (geom_dir, name), "w"))
    ctx = C.build_char(K, c)
    new = [o for o in sc.objects if o.name not in SEEN]
    N_by_emo, nvs = {}, None
    for e in ("neutral", "laugh"):
        N_by_emo[e], nvs = C.flat_normals(ctx, K, e == "laugh")
        N_by_emo[e] = FA.smooth_face(ctx, K, N_by_emo[e])
    N_by_emo["surprise"] = N_by_emo["neutral"]
    for o in new:
        r = o.get("cs_role")
        if o.type != "MESH":
            continue
        if r == "stone":
            o["cs_role"] = r = "cloth"
        if o.get("cs_ovr"):
            continue
        if r == "skin":
            set_ovr(o, K["skin"][0])
        elif r == "hair":
            set_ovr(o, K["hair"]["lit"])
        elif r == "cloth":
            set_ovr(o, cloth_hex(o, name))
    for o in new:                                                                   # round 6: the face is not blotched by the nose, brow and fringe cast shadows: only the toon ramp on the smoothed normals
        if o.type == "MESH" and (o.name == "head" or o.get("cs_role") == "hair"):
            o["cs_noselfshadow"] = True
    ch = dict(name=name, K=K, H=c["H"], z0=c["z0"], head=c["head"], eyes=c["eyes"], lids=c["lids"], beard=next((o for o in ctx["parts"] if o.name == "hair_beard"), None),
              N=N_by_emo, nvs=nvs, objs=new, ctx=ctx)
    dx, dy, dz = SLOT[name]
    for o in new:
        o.name = "%s:%s" % (name, o.name)
        o.location = (o.location.x + dx, o.location.y + dy, o.location.z + dz)
        SEEN.add(o.name)
    ch["slot"] = SLOT[name]
    return ch


SEEN = {"cam"}


def shadow_proxy(ch):
    """Invisible-to-camera ellipsoid inside the head: casts the head's shadow on the wall without shadowing the face itself."""
    H, z0, (dx, dy, dz) = ch["H"], ch["z0"], ch["slot"]
    o = blob("%s:shadow_proxy" % ch["name"], (dx, dy + 0.03 * H, z0 + dz + 0.52 * H), (0.40 * H, 0.38 * H, 0.46 * H), "#808080", "prop")
    o["cs_noline"] = True
    o.visible_camera = False
    ch["objs"].append(o)


# ------------------------------------------------------------------ materials from the style
def decorate(mat, img, ch, normal=None):
    """Face drawing (texture decal, projected from the front in the head's OBJECT space) mixed over the style's own skin shading; optional fixed normal (eyelid caps)."""
    H, z0 = ch["H"], ch["z0"]
    m = mat.copy()
    N, L = m.node_tree.nodes, m.node_tree.links
    em = next(n for n in N if n.type == "EMISSION")
    src = em.inputs[0].links[0].from_socket
    tc, sp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sp.inputs[0])
    mu, mv = N.new("ShaderNodeMath"), N.new("ShaderNodeMath")
    for n_ in (mu, mv):
        n_.operation = "MULTIPLY_ADD"
    mu.inputs[1].default_value, mu.inputs[2].default_value = 1 / (1.10 * H), 0.5
    mv.inputs[1].default_value, mv.inputs[2].default_value = 1 / (1.05 * H), -z0 / (1.05 * H) + 0.05 / 1.05
    L.new(sp.outputs["X"], mu.inputs[0])
    L.new(sp.outputs["Z"], mv.inputs[0])
    cb = N.new("ShaderNodeCombineXYZ")
    L.new(mu.outputs[0], cb.inputs["X"])
    L.new(mv.outputs[0], cb.inputs["Y"])
    tex = N.new("ShaderNodeTexImage")
    tex.image, tex.interpolation, tex.extension = img, "Linear", "CLIP"
    L.new(cb.outputs[0], tex.inputs["Vector"])
    geo, vt, ns = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeVectorTransform"), N.new("ShaderNodeSeparateXYZ")
    vt.vector_type, vt.convert_from, vt.convert_to = "NORMAL", "WORLD", "OBJECT"
    L.new(geo.outputs["Normal"], vt.inputs[0])
    L.new(vt.outputs[0], ns.inputs[0])
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.12, -0.38
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
    mr.clamp = True
    L.new(ns.outputs["Y"], mr.inputs["Value"])
    fac = N.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    L.new(tex.outputs["Alpha"], fac.inputs[0])
    L.new(mr.outputs[0], fac.inputs[1])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    cols = [i for i in mix.inputs if i.type == "RGBA"]
    L.new(fac.outputs[0], mix.inputs[0])
    L.new(src, cols[0])
    L.new(tex.outputs["Color"], cols[1])
    L.new(next(o for o in mix.outputs if o.type == "RGBA"), em.inputs[0])
    if normal is not None:
        cn = N.new("ShaderNodeCombineXYZ")
        for k_, v_ in zip("XYZ", normal):
            cn.inputs[k_].default_value = float(v_)
        for dn in [n for n in N if n.type == "BSDF_DIFFUSE"]:
            L.new(cn.outputs[0], dn.inputs["Normal"])
    return m


def eye_material(name, gen, S, K=None):
    sh = S["shading"]
    thr = sh["threshold_low"] + (max(sh["threshold_high"], sh["threshold_low"] + 0.05) - sh["threshold_low"]) / max(sh["steps"], 1)
    m = B.eye_mat(name, K["pupil_deg"] if K else 14.5, thr, K["iris_deg"] if K else 31.0, glints=1)
    if gen["smooth_eye"]:
        for n in m.node_tree.nodes:
            if n.type == "VALTORGB" and len(n.color_ramp.elements) == 2 and abs(n.color_ramp.elements[0].color[0] - 0.95) < 1e-3:
                n.color_ramp.interpolation = "LINEAR"
                n.color_ramp.elements[0].position, n.color_ramp.elements[1].position = max(thr - 0.30, 0.0), min(thr + 0.30, 0.99)
                n.color_ramp.elements[0].color = (0.78, 0.72, 0.74, 1)
    return m


# ------------------------------------------------------------------ shots
def style_dict(style, kaz=None):
    S = U.resolve(style)
    ef = S["form"]["eye_scale"]
    S["form"].update(head_scale=1.0, neck_scale=1.0, eye_scale=1.0, hand_scale=1.0, arm_thickness=1.0, leg_thickness=1.0, torso_thickness=1.0, soften_iterations=0, subdivide=0,
                     decimate_ratio=1.0, bevel_width=0.0, soften_roles=[], simplify_roles=[], shade_smooth="keep")
    if kaz is not None:
        S["light"]["overrides"].setdefault("key", {})["azimuth"] = kaz
    return S, ef


def place(cam, target, d, az, el=0.03):
    a = math.radians(az)
    cam.location = target + Vector((math.sin(a) * d, -math.cos(a) * d, el * d))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()


def _hand_px(style, sc, cam, chars, who, tag):
    """Pixel boxes of the hands of the visible characters (projection of the hand vertices) -> frames_bodies/hand_px.json (for the hand crops)."""
    from bpy_extras.object_utils import world_to_camera_view
    W, Hh = sc.render.resolution_x, sc.render.resolution_y
    out = {}
    for nm in who:
        bo = next((o for o in chars[nm]["objs"] if o.name.startswith(nm + ":body")), None)
        if bo is None or nm not in BD.HAND_IDX:
            continue
        M = np.array(bo.matrix_world)
        co = np.empty(len(bo.data.vertices) * 3)
        bo.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        for sd, (i0, cnt) in BD.HAND_IDX[nm].items():
            uv = np.array([tuple(world_to_camera_view(sc, cam, Vector(q))[:2]) for q in co[i0:i0 + cnt:5]])
            out["%s%+d" % (nm, sd)] = [float(uv[:, 0].min() * W), float((1 - uv[:, 1].max()) * Hh), float(uv[:, 0].max() * W), float((1 - uv[:, 1].min()) * Hh)]
    path = "%s/hand_px.json" % fdir(style)
    d = json.load(open(path)) if os.path.exists(path) else {}
    d[tag] = out
    json.dump(d, open(path, "w"))


def render_shot(style, gen, chars, imgs, emats, tag, who, emos, az, kaz, gaze, samples):
    sc, cam = _SC["sc"], _SC["cam"]
    S, _ = style_dict(style, kaz)
    for ch in chars.values():
        vis = ch["name"] in who
        for o in ch["objs"]:
            o.hide_render = not vis
        if not vis:
            continue
        e = emos[ch["name"]]
        for o in ch["eyes"]:
            o.hide_render = e == "laugh"
            o.rotation_euler = (0, 0, math.radians(gaze))
        for o in ch["lids"]:
            o.hide_render = e != "laugh"
        C.set_normals(ch["head"], ch["N"][e])
    if BODIES:
        sc.render.resolution_x, sc.render.resolution_y = (BD.LINE if tag.startswith("e_lineup") else BD.WIDE)["res"] if len(who) > 1 else RES
    if len(who) == 1 and BODIES:
        ch = chars[who[0]]
        dx, dy, dz = ch["slot"]
        H = ch["H"]
        zb, F, el = BD.frame(who[0], ch["z0"], H, dz)             # per-character framing (kid: full body; grandpa: head to the table; neighbour: head to the knees)
        target = Vector((dx, dy + 0.04 * H, zb + F / 2)) + Vector((math.cos(math.radians(az)), math.sin(math.radians(az)), 0.0)) * (BD.SHIFT.get(who[0], 0.0) * H)
        place(cam, target, (F * 9 / 16) / 0.4235, az, el)
    elif len(who) == 1:
        ch = chars[who[0]]
        dx, dy, dz = ch["slot"]
        H = ch["H"]
        zb = 1.02                                           # frame bottom just above the table edge (the torso cut hides behind the table)
        F = ch["z0"] + dz + 1.25 * H - zb
        target = Vector((dx, dy + 0.04 * H, zb + F / 2))
        place(cam, target, (F * 9 / 16) / 0.4235, az)
    elif BODIES:
        W_ = BD.LINE if tag.startswith("e_lineup") else BD.WIDE
        target = Vector(W_["target"])
        place(cam, target, W_["d"], az)
    else:
        target = Vector((0, 0, 1.75))
        place(cam, target, 3.45, az)
    sc.camera = cam
    CM.restore_materials(sc)
    A.apply_style(sc, S, samples)
    sc.render.filter_size = 1.0
    cam.data.dof.focus_distance = (target - cam.location).length
    for nm in who:
        ch = chars[nm]
        e = emos[nm]
        hm = ch["head"].material_slots[0].material
        ch["head"].material_slots[0].material = decorate(hm, imgs[(nm, e)], ch)
        for o in ch["eyes"]:
            o.material_slots[0].material = emats[nm]
        for o, nv in zip(ch["lids"], ch["nvs"]):
            if e == "laugh":
                o.material_slots[0].material = decorate(o.material_slots[0].material, imgs[(nm, "laugh")], ch, nv)
        if ch["beard"] is not None:
            bm = ch["beard"].material_slots[0].material
            ch["beard"].material_slots[0].material = decorate(bm, imgs[(nm, e + "_beard")], ch)
    os.makedirs(fdir(style), exist_ok=True)
    sc.render.filepath = "%s/%s.png" % (fdir(style), tag)
    bpy.ops.render.render(write_still=True)
    if BODIES:
        _hand_px(style, sc, cam, chars, who, tag)
    render_mask(sc, cam, chars, who, "%s/%s_mask.png" % (fdir(style), tag))
    print("SHOT", tag, "freestyle", sc.render.use_freestyle, "dof", cam.data.dof.use_dof)


def render_mask(sc, cam, chars, who, path):
    """Skin-only mask (white = skin of the visible characters) with Workbench flat colour: for the numeric checks, not for the film."""
    r = sc.render
    keep = (r.engine, r.use_compositing, r.use_freestyle, r.filepath, cam.data.dof.use_dof)
    r.engine, r.use_compositing, r.use_freestyle, r.filepath = "BLENDER_WORKBENCH", False, False, path
    cam.data.dof.use_dof = False
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_object_outline = "FLAT", "OBJECT", False
    sc.display.render_aa = "OFF"
    sc.world.color = (0, 0, 0)
    for o in sc.objects:
        if o.type == "MESH":
            o.color = (1, 1, 1, 1) if (o.get("cs_role") == "skin" and o.name.split(":")[0] in who and not o.get("cs_bg")) else (0, 0, 0, 1)
    bpy.ops.render.render(write_still=True)
    r.engine, r.use_compositing, r.use_freestyle, r.filepath = keep[:4]
    cam.data.dof.use_dof = keep[4]


def adopt(ch, parts):
    for o in parts:
        if o.get("cs_role") == "skin" and not o.get("cs_ovr"):
            set_ovr(o, ch["K"]["skin"][0])
        o.name = "%s:%s" % (ch["name"], o.name)
        SEEN.add(o.name)
        ch["objs"].append(o)


def lineup_rebuild(chars, tables):
    sc = _SC["sc"]
    for ch_ in chars.values():                                      # every body is rebuilt standing, arms down, no props
        for o in [o for o in ch_["objs"] if o.name.split(":", 1)[1] in BD.BODY_PARTS]:
            ch_["objs"].remove(o)
            bpy.data.objects.remove(o)
    for nm, c_ in chars.items():                                    # everyone to the row: x = LINE_X, y = 0, on the floor
        sx, sy, sz = SLOT[nm]
        for o in c_["objs"]:
            o.location = (o.location.x + BD.LINE_X[nm] - sx, o.location.y - sy, o.location.z - sz)
        c_["slot"] = (BD.LINE_X[nm], 0.0, 0.0)
    for nm, c_ in chars.items():
        BD.lineup_pose(nm)
        new = BD.build(c_["K"], None, c_["ctx"])
        adopt(c_, new)
        for o in new:
            o.location = (BD.LINE_X[nm], 0.0, 0.0)
    for n_ in tables:
        sc.objects[n_].hide_render = True


def bodies_lineup(style, gen, chars, imgs, emats, tables, samples):
    """--bodies: everyone standing in a row (grandpa re-posed standing), front view, + black silhouettes -> heights, pairwise IoU -> info_bodies.json."""
    sc, cam = _SC["sc"], _SC["cam"]
    lineup_rebuild(chars, tables)
    emo_ = dict(grandpa="laugh", neighbor="neutral", kid="neutral")      # round 4: the kid stands at rest (neutral), not in surprise
    render_shot(style, gen, chars, imgs, emats, "e_lineup34", list(ORDER), emo_, 52, None, 0, samples)
    render_shot(style, gen, chars, imgs, emats, "e_lineup", list(ORDER), emo_, 0, None, 0, samples)
    path = "%s/e_sil.png" % fdir(style)
    r = sc.render
    keep = (r.engine, r.use_compositing, r.use_freestyle, r.filepath, cam.data.dof.use_dof, sc.view_settings.view_transform)
    r.engine, r.use_compositing, r.use_freestyle, r.filepath = "BLENDER_WORKBENCH", False, False, path
    cam.data.dof.use_dof = False
    sc.view_settings.view_transform = "Standard"
    sh = sc.display.shading
    sh.light, sh.color_type, sh.show_object_outline = "FLAT", "OBJECT", False
    sc.display.render_aa = "OFF"
    sc.world.color = (1, 1, 1)
    for o in sc.objects:
        if o.type == "MESH":
            o.color = (0, 0, 0, 1)
            if o.get("cs_bg") or o.name.endswith("shadow_proxy"):
                o.hide_render = True
    bpy.ops.render.render(write_still=True)
    rep_ = BD.iou_report(path, list(ORDER), BD.LINE_X, BD.LINE["res"])
    hd = {}
    for nm, ch in chars.items():
        top = max((o.matrix_world @ Vector(c)).z for o in ch["objs"] if not o.name.endswith("shadow_proxy") and o.type == "MESH" for c in o.bound_box)
        hd[nm] = dict(heads_crown=round((ch["z0"] + ch["H"]) / ch["H"], 2), heads_with_hair=round(top / ch["H"], 2), H=ch["H"], total_m=round(top, 3))
    rep_["heads"] = hd
    rep_["curv"] = BD.CURV
    rep_["hands"] = BD.HAND_STAT
    json.dump(rep_, open("%s/info_bodies.json" % fdir(style), "w"), indent=1)
    print("GENRE BODIES", json.dumps(rep_))
    subprocess.run(["/usr/local/bin/python3", os.path.join(HERE, "cf_cast_body_sheet.py"), style])


def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    style = a[0]
    keep = "--keep" in a
    samples = int(a[a.index("--samples") + 1]) if "--samples" in a else 32
    shots = a[a.index("--shots") + 1].split(",") if "--shots" in a else ["a", "b", "c", "d"]
    shots = [k for k in shots if k in "abcd"]
    check_only = "--check-only" in a
    gen = GENRE[style]
    S0, ef = style_dict(style)
    work = "%s/_work/%s%s" % (ROOT, style, "_bodies" if BODIES else "")
    os.makedirs(work + "/tex", exist_ok=True)
    chars = {}
    for nm in ORDER:
        chars[nm] = build_char(nm, ef, gen, work)
    sc = _SC["sc"]
    sc.render.resolution_x, sc.render.resolution_y = RES
    if BODIES:
        WIN.update(BD.WIN)
    make_bg()
    tables = BD.stage(box) if BODIES else []
    for ch in chars.values():
        shadow_proxy(ch)
    print("FLAGGED", [o.name for o in sc.objects if o.get("cs_noselfshadow")][:14], "roles", sorted({str(o.get("cs_role")) for o in sc.objects}))
    cfg_soft = gen["face"]["mode"] == "soft"
    cfg = dict(gen["face"], geom_dir=work, out_dir=work + "/tex",
               ink=gen.get("ink") or {n: mixhex(chars[n]["K"]["skin"][1], gen["ink_mix"]) for n in ORDER}, brow={n: (chars[n]["K"]["hair"]["lit"] if cfg_soft else chars[n]["K"]["hair"]["shade"]) for n in ORDER})
    if not keep or not os.path.exists(work + "/tex/kid/surprise.png"):
        json.dump(cfg, open(work + "/face_cfg.json", "w"))
        r = subprocess.run(["/usr/local/bin/python3", os.path.join(HERE, "cf_genre_tex.py"), work + "/face_cfg.json"], capture_output=True, text=True)
        print(r.stdout[-300:], r.stderr[-600:])
    imgs = {}
    for nm in ORDER:
        for e in C.EMOS + ("surprise",):
            for tag in ("", "_beard"):
                p = "%s/tex/%s/%s%s.png" % (work, nm, e, tag)
                if os.path.exists(p):
                    im = bpy.data.images.load(p)
                    im.alpha_mode = "STRAIGHT"
                    im.use_fake_user = True
                    imgs[(nm, e + tag)] = im
    emats = {}
    for nm in ORDER:
        B.EYE_COL["iris"], B.EYE_COL["ink"], B.EYE_COL["sclera"] = lift(chars[nm]["K"]["iris"], gen.get("iris_lift", 0.0)), gen["eye_ink"], gen.get("sclera", "#FFFDF7")
        emats[nm] = eye_material("eye_" + nm, gen, S0, chars[nm]["K"])
    plan = {"a": ("a_trio", list(ORDER), dict(grandpa="laugh", neighbor="neutral", kid="surprise"), -14 if BODIES else 0, None, 0),
            "b": ("b_grandpa", ["grandpa"], dict(grandpa="laugh"), 35, 20, 20), "c": ("c_neighbor", ["neighbor"], dict(neighbor="neutral"), -32 if BODIES else 35, 20, -20 if BODIES else 20),
            "d": ("d_kid", ["kid"], dict(kid="surprise"), 12, -28, 0)}
    for k in shots:
        tag, who, emos, az, kaz, gaze = plan[k]
        render_shot(style, gen, chars, imgs, emats, tag, who, emos, az, kaz, gaze, samples)
    if BODIES and check_only:
        lineup_rebuild(chars, tables)
    elif BODIES:
        bodies_lineup(style, gen, chars, imgs, emats, tables, samples)
    if BODIES and "--model-check" in a:
        import cf_cast_check as CK  # noqa: E402
        CK.run(sys.modules[__name__], style, chars, imgs, emats, gen, work, max(8, samples // 2))
    json.dump(dict(style=style, eye_factor=ef, eye_scales={n: chars[n]["K"]["eye_scale"] for n in ORDER}), open("%s/info.json" % fdir(style), "w"))
    print("GENRE done", style)


if __name__ == "__main__":
    main()
