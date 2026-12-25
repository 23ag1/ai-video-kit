"""Layer 2: outlines. Freestyle (screen-space px widths, taper, distance, pressure, wobble) or inverted hull (world-space shell,
re-scaled per camera by update_hull). Line Art / 2D stroke are TODO and fall back to Freestyle."""
import json
import math

import bpy

import cs_util as U

LINE_ROLES = ("skin", "cloth", "shoe", "hair")
HULL_ROLES = ("skin", "cloth", "shoe")  # alpha-card meshes (hair/brow/lash) cannot take a hull


def _targets(scene, S, roles):
    bg = S["line"]["background_lines"]
    out = []
    for o in scene.objects:
        if o.type != "MESH" or o.hide_render or o.get("cs_noline"):
            continue
        r = U.guess_role(o)
        if r in roles or (bg and r in U.BG_ROLES):
            out.append(o)
    return out


def clear_lines(scene):
    scene.render.use_freestyle = False
    for vl in scene.view_layers:
        vl.use_freestyle = False
        for ls in list(vl.freestyle_settings.linesets):
            vl.freestyle_settings.linesets.remove(ls)
    for c in [c for c in bpy.data.collections if c.name.startswith("cs_lines")]:
        bpy.data.collections.remove(c)
    for ls in [x for x in bpy.data.linestyles if x.name.startswith("cs_")]:
        bpy.data.linestyles.remove(ls)
    for o in scene.objects:
        if o.type != "MESH":
            continue
        for m in [m for m in o.modifiers if m.name == "cs_hull"]:
            o.modifiers.remove(m)
        n = len(json.loads(o["cs_orig"])) if o.get("cs_orig") else None
        while n is not None and len(o.data.materials) > n:
            o.data.materials.pop()
    for m in [m for m in bpy.data.materials if m.name.startswith("cs_ink")]:
        bpy.data.materials.remove(m)


def apply_lines(scene, S):
    L = S["line"]
    if L["method"] == "none":
        return "none"
    if L["method"] == "inverted_hull":
        _hull(scene, S)
        return "inverted_hull"
    _freestyle(scene, S)
    return "freestyle"


def _lineset(fs, name, col, natures, width, S, scene):  # pressure modifier first (MIX replaces width), then multipliers
    L = S["line"]
    ls = fs.linesets.new("cs_" + name)
    ls.select_by_visibility, ls.select_by_collection, ls.collection = True, True, col
    for k in ("silhouette", "border", "crease", "ridge_valley", "suggestive_contour", "material_boundary", "contour", "external_contour", "edge_mark"):
        setattr(ls, "select_" + k, k in natures)
    st = bpy.data.linestyles.new("cs_" + name)
    ls.linestyle = st
    st.color = U.hex_lin(L["colour"])[:3]
    st.alpha = L["alpha"]
    st.thickness = width
    st.caps = "ROUND"
    st.use_chaining, st.chaining = True, "PLAIN"
    res_k = scene.render.resolution_y / 1080.0
    a = L["pressure_amount"]
    if L["pressure"] == "curvature" and a > 0:
        m = st.thickness_modifiers.new("curv", "CURVATURE_3D")
        m.blend, m.thickness_min, m.thickness_max = "MIX", width * (1.0 - 0.6 * a), width * (1.0 + 0.7 * a)
        m.curvature_min, m.curvature_max = 0.0, 0.6
    elif L["pressure"] == "shadow_side" and a > 0:
        m = st.thickness_modifiers.new("nib", "CALLIGRAPHY")
        m.blend, m.thickness_min, m.thickness_max = "MIX", width * (1.0 - 0.7 * a), width * (1.0 + 0.3 * a)
        key = next((o for o in scene.objects if o.name == "cs_key"), None)
        ang = 0.0
        if key:
            d = key.matrix_world.to_quaternion() @ __import__("mathutils").Vector((0, 0, -1))
            ang = math.atan2(d.z, d.x) + math.pi / 2
        m.orientation = ang
    if L["far_ratio"] < 0.999:
        m = st.thickness_modifiers.new("dist", "DISTANCE_FROM_CAMERA")
        m.blend, m.range_min, m.range_max, m.value_min, m.value_max = "MULTIPLY", L["near_m"], L["far_m"], 1.0, L["far_ratio"]
    if L["taper"] > 0:
        tp = st.thickness_modifiers.new("taper", "ALONG_STROKE")
        tp.mapping, tp.blend, tp.value_min, tp.value_max = "CURVE", "MULTIPLY", max(1.0 - L["taper"], 0.02), 1.0
        pts = tp.curve.curves[0].points
        pts[0].location, pts[1].location = (0.0, 0.0), (1.0, 0.0)
        pts.new(0.18, 1.0)
        pts.new(0.82, 1.0)
        tp.curve.update()
    if L["jitter_px"] > 0:
        g = st.geometry_modifiers.new("wobble", "SPATIAL_NOISE")
        g.amplitude, g.scale, g.octaves, g.smooth, g.use_pure_random = L["jitter_px"] * res_k, L["jitter_scale"] * res_k, 2, True, False
    return ls


def _freestyle(scene, S):
    L = S["line"]
    objs = _targets(scene, S, LINE_ROLES)
    col = bpy.data.collections.new("cs_lines")
    colh = bpy.data.collections.new("cs_lines_hair")  # hair cards get silhouette only (their borders are junk lines)
    for c in (col, colh):
        scene.collection.children.link(c)
    for o in objs:
        (colh if U.guess_role(o) == "hair" else col).objects.link(o)
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    vl = scene.view_layers[0]
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(L["crease_angle_deg"])
    w = L["width_px"] * scene.render.resolution_y / 1080.0
    _lineset(fs, "outer", col, {"external_contour", "border"}, w, S, scene)
    if len(colh.objects):
        _lineset(fs, "outer_hair", colh, {"external_contour"}, w, S, scene)
    if L["extent"] == "full":
        _lineset(fs, "inner", col, {"silhouette", "crease", "material_boundary"}, max(w * L["inner_ratio"], 0.5), S, scene)


# ---- inverted hull
def _hull(scene, S):
    L = S["line"]
    mat = bpy.data.materials.new("cs_ink")
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs[0].default_value = U.hex_lin(L["colour"])
    nt.links.new(em.outputs[0], out.inputs[0])
    for o in [o for o in _targets(scene, S, HULL_ROLES) if U.guess_role(o) != "ground"]:
        n = len(o.data.materials)
        for _ in range(max(n, 1)):
            o.data.materials.append(mat)
        m = o.modifiers.new("cs_hull", "SOLIDIFY")
        m.use_flip_normals, m.offset, m.use_rim, m.material_offset = False, 1.0, False, max(n, 1)
        m.thickness = -0.004
    update_hull(scene, S)


def update_hull(scene, S):
    cam = scene.camera
    if cam is None:
        return
    L = S["line"]
    px = L["width_px"] * scene.render.resolution_y / 1080.0
    for o in scene.objects:
        m = o.modifiers.get("cs_hull") if o.type == "MESH" else None
        if not m:
            continue
        d = max((o.matrix_world.translation - cam.matrix_world.translation).length, 0.1)
        world_px = d * cam.data.sensor_width / (cam.data.lens * scene.render.resolution_x)
        k = 1.0 + (L["far_ratio"] - 1.0) * min(max((d - L["near_m"]) / max(L["far_m"] - L["near_m"], 0.1), 0.0), 1.0)
        sc = max(sum(o.matrix_world.to_scale()) / 3.0, 1e-4)
        m.thickness = -px * world_px * k / sc  # negative: shell grows outward, its (default-flipped) faces are culled from the front
