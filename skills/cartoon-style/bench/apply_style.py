"""apply_style(scene, style) - THE hand-off API. Applies all 8 style layers to ANY scene (bench scene or later pipeline stages).
    style: None (neutral) | style name in ../styles | path to a style.json | dict (merged over _neutral, validated by the schema)
Idempotent: re-applying restores the previous state first. Call update_camera(scene) after changing scene.camera (hull lines),
frame_for(scene, f) to honour post.frame_hold. Roles come from obj['cs_role'] (skin hair cloth shoe eye brow lash prop ground),
with name heuristics as fallback."""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cs_line  # noqa: E402
import cs_materials  # noqa: E402
import cs_post  # noqa: E402
import cs_util as U  # noqa: E402

# azimuth deg (0 = from camera side, + toward image right), elevation deg, energy (1 = white surface -> 1.0), colour, source angle deg
PRESETS = {
    "three_point": dict(key=(-42, 42, 0.95, "#FFF2E0", 6), fill=(60, 14, 0.24, "#DDE6FF", 28), rim=(165, 28, 0.85, "#FFFFFF", 4)),
    "soft_wrap": dict(key=(-25, 55, 0.55, "#FFF4EA", 38), fill=(45, 22, 0.42, "#EAF0FF", 50), rim=(170, 35, 0.30, "#FFFFFF", 20)),
    "flat_front": dict(key=(0, 28, 0.92, "#FFFFFF", 10), fill=(0, 0, 0.0, "#FFFFFF", 10), rim=(180, 30, 0.0, "#FFFFFF", 4)),
    "top_noon": dict(key=(0, 76, 1.0, "#FFFFFF", 6), fill=(0, 10, 0.2, "#DDE6FF", 30), rim=(180, 30, 0.0, "#FFFFFF", 4)),
    "golden_hour": dict(key=(-72, 12, 1.0, "#FFC98A", 5), fill=(60, 20, 0.28, "#9BB4E8", 30), rim=(150, 15, 1.0, "#FFD9A8", 4)),
    "overcast": dict(key=(0, 62, 0.35, "#FFFFFF", 70), fill=(40, 30, 0.2, "#EEF2FF", 70), rim=(180, 30, 0.0, "#FFFFFF", 10)),
}
TOD = {"day": ((1, 1, 1), 1.0, 1.0), "morning": ((1.0, 0.93, 0.82), 0.9, 1.0), "dusk": ((1.0, 0.70, 0.55), 0.7, 0.8), "night": ((0.55, 0.66, 1.0), 0.45, 0.6)}


def _clean_modifiers(scene):
    for o in scene.objects:
        if o.type == "MESH":
            for m in [m for m in o.modifiers if m.name.startswith("cs_") and m.name != "cs_hull"]:
                o.modifiers.remove(m)


# ---------------------------------------------------------------- 1 form
def _form(scene, S):
    F = S["form"]
    _clean_modifiers(scene)
    for arm in [o for o in scene.objects if o.type == "ARMATURE"]:
        pbs = arm.pose.bones

        def setb(name, x, y, z):
            pb = pbs.get(name)
            if pb is None:
                return
            if "cs_base" not in pb:
                pb["cs_base"] = tuple(pb.scale)
            b = pb["cs_base"]
            pb.scale = (b[0] * x, b[1] * y, b[2] * z)
        hk, nk, a, t, hs = F["head_scale"], F["neck_scale"], F["arm_thickness"], F["leg_thickness"], F["hand_scale"]
        setb("neck01", nk, 1, nk)
        setb("head", hk / nk, hk, hk / nk)
        for s in "LR":
            setb("eye." + s, F["eye_scale"], F["eye_scale"], F["eye_scale"])
            setb("upperarm01." + s, a, 1, a)
            setb("wrist." + s, hs / a, hs, hs / a)
            setb("upperleg01." + s, t, 1, t)
            setb("foot." + s, 1 / t, 1, 1 / t)
    for o in scene.objects:
        if o.type != "MESH":
            continue
        role = U.guess_role(o)
        if F["shade_smooth"] != "keep":
            (o.data.shade_smooth if F["shade_smooth"] == "smooth" else o.data.shade_flat)()
        if (role in F["soften_roles"] and F["soften_iterations"] > 0) or (role in F["simplify_roles"] and (F["decimate_ratio"] < 0.999 or F["bevel_width"] > 0 or F["subdivide"] > 0)):
            w = o.modifiers.new("cs_weld", "WELD")  # glTF props have split vertices: smoothing / decimation would tear them apart
            w.merge_threshold = 0.0005
        if role in F["soften_roles"] and F["soften_iterations"] > 0:
            m = o.modifiers.new("cs_soften", "SMOOTH")
            m.factor, m.iterations = F["soften_factor"], F["soften_iterations"]
        if role in F["simplify_roles"]:
            if F["decimate_ratio"] < 0.999:
                m = o.modifiers.new("cs_decimate", "DECIMATE")
                m.decimate_type, m.ratio = "COLLAPSE", F["decimate_ratio"]
            if F["bevel_width"] > 0:
                m = o.modifiers.new("cs_bevel", "BEVEL")
                m.width, m.segments, m.limit_method = F["bevel_width"], 2, "ANGLE"
            if F["subdivide"] > 0:
                m = o.modifiers.new("cs_subsurf", "SUBSURF")
                m.levels = m.render_levels = F["subdivide"]


# ---------------------------------------------------------------- 6 light
def _shadow_blockers(scene):
    """Objects flagged cs_noselfshadow (skin, hair, glasses of toon characters) do not block the key/rim lights (shadow linking: all other meshes are the blockers):
    the face is shaded by its edited normals only, so socket/nose/cheek geometry or a big haircut cannot throw a dark mask across the eyes. Clothes, beard, props, ground still cast."""
    if not any(o.get("cs_noselfshadow") for o in scene.objects):
        return None
    old = bpy.data.collections.get("cs_blockers")
    if old:
        bpy.data.collections.remove(old)
    col = bpy.data.collections.new("cs_blockers")
    for o in scene.objects:
        if o.type == "MESH" and not o.get("cs_noselfshadow") and not o.name.startswith("cs_"):
            col.objects.link(o)
    return col


def _light(scene, S):
    Lc = S["light"]
    for o in [o for o in bpy.data.objects if o.name.startswith("cs_") and o.type == "LIGHT"]:
        d = o.data
        bpy.data.objects.remove(o)
        bpy.data.lights.remove(d)
    rig = {k: list(v) for k, v in PRESETS[Lc["preset"]].items()}
    for k, ov in Lc["overrides"].items():
        for j, nm in enumerate(("azimuth", "elevation", "energy", "colour", "softness")):
            if nm in ov:
                rig[k][j] = ov[nm]
    tint, e_mul, amb_mul = TOD[Lc["time_of_day"]]
    gtint = U.hex_lin(S["colour"]["light_tint"])
    blockers = _shadow_blockers(scene)
    for name, (az, el, en, colour, soft) in rig.items():
        if en <= 0:
            continue
        c = U.hex_lin(colour)
        c = tuple(c[i] * tint[i] * gtint[i] for i in range(3))
        ld = bpy.data.lights.new("cs_" + name, "SUN")
        ld.energy, ld.color = en * math.pi * e_mul * (0.6 if name == "key" and Lc["time_of_day"] == "dusk" else 1.0), c
        ld.angle = math.radians(min(max(soft * Lc["shadow_softness"], 0.1), 179))
        ld.use_shadow = Lc["shadows"] and name != "fill"
        o = bpy.data.objects.new("cs_" + name, ld)
        scene.collection.objects.link(o)
        if ld.use_shadow and blockers is not None:
            o.light_linking.blocker_collection = blockers
        a, e = math.radians(az), math.radians(el)
        toward = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))  # direction TO the light
        o.rotation_euler = (-toward).to_track_quat("-Z", "Y").to_euler()
    scene.eevee.use_shadows = Lc["shadows"]
    return amb_mul


# ---------------------------------------------------------------- 7 space
def _world(scene, S, amb_mul):
    sp, Lc = S["space"], S["light"]
    for w in [w for w in bpy.data.worlds if w.name.startswith("cs_")]:
        bpy.data.worlds.remove(w)
    w = bpy.data.worlds.new("cs_world")
    scene.world = w
    w.use_nodes = True
    b = cs_materials.NB(w.node_tree)
    out, lp, mix = b.node("ShaderNodeOutputWorld"), b.node("ShaderNodeLightPath"), b.node("ShaderNodeMixShader")
    cam, amb = b.node("ShaderNodeBackground"), b.node("ShaderNodeBackground")
    amb.inputs["Color"].default_value = U.hex_lin(Lc["ambient_colour"])
    amb.inputs["Strength"].default_value = Lc["ambient"] * amb_mul
    z, h = U.hex_lin(sp["sky_zenith"]), U.hex_lin(sp["sky_horizon"])
    if sp["sky_model"] == "nishita":
        sk = b.node("ShaderNodeTexSky")
        types = [e.identifier for e in sk.bl_rna.properties["sky_type"].enum_items]
        sk.sky_type = "SINGLE_SCATTERING" if "SINGLE_SCATTERING" in types else types[0]
        sk.sun_elevation, sk.sun_rotation = math.radians(sp["sun_elevation_deg"]), math.radians(200)
        sk.sun_disc = False
        cam.inputs["Strength"].default_value = 0.35  # Standard view clips the raw sky; keep it blue
        b.put(cam.inputs["Color"], sk.outputs[0])
    elif sp["sky_model"] == "gradient":
        tc, sep = b.node("ShaderNodeTexCoord"), b.node("ShaderNodeSeparateXYZ")
        b.put(sep.inputs[0], tc.outputs["Generated"])
        b.put(cam.inputs["Color"], b.ramp(sep.outputs["Z"], [(0.0, h), (0.18, h), (0.75, z), (1.0, z)]))
    else:
        cam.inputs["Color"].default_value = z
    b.put(mix.inputs[0], lp.outputs["Is Camera Ray"])
    b.put(mix.inputs[1], amb.outputs[0])
    b.put(mix.inputs[2], cam.outputs[0])
    b.put(out.inputs[0], mix.outputs[0])


def _space(scene, S, amb_mul):
    _world(scene, S, amb_mul)
    sp = S["space"]
    subject = next((o for o in scene.objects if o.get("cs_role") == "subject"), None)
    for c in [o for o in scene.objects if o.type == "CAMERA"]:
        d = c.data.dof
        d.use_dof = sp["dof_enabled"]
        d.aperture_fstop = sp["dof_fstop"]
        if d.focus_object is None and subject is not None:
            d.focus_object = subject


# ---------------------------------------------------------------- orchestration
def apply_style(scene, style=None, samples=None):
    S = U.resolve(style)
    cs_line.clear_lines(scene)
    cs_materials.restore_materials(scene)
    scene.render.engine = "BLENDER_EEVEE"
    scene.view_settings.view_transform = S["post"]["view_transform"]  # Standard by default: palette HEX must survive (AgX shifts colours)
    scene.view_settings.look = "None"
    scene.display_settings.display_device = "sRGB"
    if samples:
        scene.eevee.taa_render_samples = samples
    _form(scene, S)
    amb = _light(scene, S)
    _space(scene, S, amb)
    n = cs_materials.apply_materials(scene, S)
    meth = cs_line.apply_lines(scene, S)
    posted = cs_post.apply_post(scene, S)
    scene["cs_style"] = S["name"]
    scene["cs_frame_hold"] = S["post"]["frame_hold"]
    scene["cs_style_json"] = __import__("json").dumps(S)
    print("APPLY_STYLE %s: materials=%d line=%s post=%s" % (S["name"], n, meth, posted))
    return S


def update_camera(scene):
    """Call after scene.camera changes (re-scales inverted-hull thickness to the new distance)."""
    S = __import__("json").loads(scene.get("cs_style_json", "{}"))
    if S and S["line"]["method"] == "inverted_hull":
        cs_line.update_hull(scene, S)


def frame_for(scene, f):
    """Frame to render for animation frame f under post.frame_hold (on 2s -> 1,1,3,3,5,5 ...)."""
    h = int(scene.get("cs_frame_hold", 1))
    return ((f - scene.frame_start) // h) * h + scene.frame_start
