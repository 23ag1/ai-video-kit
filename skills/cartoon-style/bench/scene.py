"""Standard bench scene (deterministic). One MPFB human with native MPFB materials, relaxed pose, CC0 Quaternius props,
ground, five cameras (wide / medium / head / prop / motion) and a 3-frame motion strip (camera push + character turn).
No lights, no world styling: apply_style.apply_style() owns light/sky/materials/lines/post.
Run:  Blender -b -P scene.py -- [out.blend]      (default ~/Desktop/cartoon-pipeline/bench_scene.blend)
Import: scene.build() builds in the current file; scene.load_or_build() opens the cached blend."""
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

try:  # import before any factory reset (MPFB lives in a Blender extension)
    from bl_ext.blender_org.mpfb.services.humanservice import HumanService
    from bl_ext.blender_org.mpfb.services.locationservice import LocationService
    from bl_ext.blender_org.mpfb.services.targetservice import TargetService
except Exception as e:  # pragma: no cover - loading a cached blend needs no MPFB
    HumanService = LocationService = TargetService = None
    print('MPFB unavailable:', e)

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
BLEND = os.path.expanduser("~/Desktop/cartoon-pipeline/bench_scene.blend")
RES = (960, 540)
RIG = "default_no_toes"
SKIN = "young_caucasian_male"
CLOTHES = [("clothes", "male_casualsuit03", "cloth"), ("clothes", "shoes02", "shoe")]
HAIR, BROW, LASH = "short02", "eyebrow001", "eyelashes01"
MACRO = dict(gender=1.0, age=0.5, muscle=0.35, weight=0.45, proportions=0.5, height=0.5, cupsize=0.5, firmness=0.5,
             race=dict(asian=0.2, caucasian=0.5, african=0.3))
TARGETS = {"nose/nose-scale-vert-decr": 0.3, "ears/l-ear-scale-incr": 0.4, "ears/r-ear-scale-incr": 0.4}
PROPS = [  # file, name, x, y, height m, rot z deg
    ("CommonTree_1.glb", "tree_a", -3.6, 6.5, 6.5, 20), ("BirchTree_1.glb", "tree_b", 3.8, 5.2, 6.0, -35),
    ("Bush_1.glb", "bush_a", -1.7, 1.9, 0.9, 30), ("Bush_1.glb", "bush_b", 2.3, 2.9, 1.2, -60), ("Rock_1.glb", "rock_a", 1.7, 0.8, 0.75, 70)]


# ---------------------------------------------------------------- pose (code only)
def _rot_axis(pb, axis, deg):
    bpy.context.view_layer.update()
    M = pb.matrix.copy()
    t = M.translation.copy()
    pb.matrix = Matrix.Translation(t) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-t) @ M
    bpy.context.view_layer.update()


def _curl(arm, side, curl=(40, 52, 34), thumb=(10, 14, 10)):
    bpy.context.view_layer.update()
    pbs = arm.pose.bones
    tips = {i: pbs["finger%d-3.%s" % (i, side)].tail.y for i in range(1, 6)}
    th = min(tips, key=tips.get)
    for i in range(1, 6):
        b = pbs["finger%d-1.%s" % (i, side)]
        axis = (b.tail - b.head).normalized().cross(Vector((0, 0, -1)))
        if axis.length < 1e-4:
            continue
        axis.normalize()
        for j, a in enumerate(thumb if i == th else curl, 1):
            _rot_axis(pbs["finger%d-%d.%s" % (i, j, side)], axis, a)


def _arm_down(arm, side, tilt, elbow):
    pb = arm.pose.bones["upperarm01." + side]
    b = pb.bone
    d = (b.tail_local - b.head_local).normalized()
    want = Vector((math.copysign(math.sin(math.radians(tilt)), d.x), 0.0, -math.cos(math.radians(tilt))))
    best = min((Matrix.Rotation(math.radians(a), 3, "Y") for a in range(-180, 180)), key=lambda R: (R @ d - want).length)
    m = b.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ best @ m).to_quaternion()
    bpy.context.view_layer.update()
    _rot_axis(arm.pose.bones["lowerarm01." + side], "X", -elbow)


def relaxed_pose(arm):
    """Contrapposto: hips and shoulders counter-tilted, one knee soft, arms hanging with soft elbows, hands loosely curled."""
    pb = arm.pose.bones
    _curl(arm, "L")
    _curl(arm, "R")
    _arm_down(arm, "L", 4, 10)
    _arm_down(arm, "R", 7, 16)
    _rot_axis(pb["spine05"], "Y", 2.5)
    _rot_axis(pb["spine03"], "Y", -4.0)
    _rot_axis(pb["upperleg01.R"], "Y", -2.0)
    _rot_axis(pb["lowerleg01.L"], "X", 6.0)
    _rot_axis(pb["foot.L"], "X", -6.0)


# ---------------------------------------------------------------- human
def build_human():
    data = LocationService.get_user_data()
    before = set(bpy.data.objects)
    base = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, macro_detail_dict=MACRO)
    base.name = "human_body"
    troot = LocationService.get_mpfb_data("targets")
    for t, w in TARGETS.items():
        for ext in (".target.gz", ".target"):
            p = os.path.join(troot, t + ext)
            if os.path.exists(p):
                TargetService.load_target(base, p, weight=w, name=t.replace("/", "_"))
                break
    HumanService.set_character_skin(os.path.join(data, "skins", SKIN, SKIN + ".mhmat"), base, skin_type="MAKESKIN")
    arm = HumanService.add_builtin_rig(base, RIG)
    arm.name = "human_rig"
    roles = {base: "skin"}

    def add(kind, name, typ, role):
        o = HumanService.add_mhclo_asset(os.path.join(data, kind, name, name + ".mhclo"), base, asset_type=typ, subdiv_levels=0)
        roles[o] = role
        return o
    for kind, name, role in CLOTHES:
        add(kind, name, "Clothes", role)
    add("hair", HAIR, "Hair", "hair")
    add("eyebrows", BROW, "Eyebrows", "brow")
    add("eyelashes", LASH, "Eyelashes", "lash")
    add("eyes", "high-poly", "Eyes", "eye")
    for o, r in roles.items():
        o["cs_role"] = r
    relaxed_pose(arm)
    root = bpy.data.objects.new("char_root", None)
    root["cs_role"] = "subject"
    bpy.context.scene.collection.objects.link(root)
    for o in set(bpy.data.objects) - before - {root}:
        if o.parent is None:
            o.parent = root
    bpy.context.view_layer.update()
    mw = arm.matrix_world
    eye_z = (mw @ arm.pose.bones["eye.L"].head).z
    head_top = (mw @ arm.pose.bones["head"].tail).z
    return root, dict(eye_z=eye_z, head_top=head_top)


# ---------------------------------------------------------------- props, ground
def _bbox(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))), Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))


def add_prop(fname, name, x, y, height, rot_deg):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ASSETS, fname))
    new = set(bpy.data.objects) - before
    wrap = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(wrap)
    for o in new:
        if o.parent is None or o.parent not in new:
            o.parent = wrap
    meshes = [o for o in new if o.type == "MESH"]
    for o in meshes:
        o["cs_role"] = "prop"
    bpy.context.view_layer.update()
    lo, hi = _bbox(meshes)
    s = height / max(hi.z - lo.z, 1e-4)
    c = (lo + hi) * 0.5
    wrap.rotation_euler.z = math.radians(rot_deg)
    wrap.scale = (s, s, s)
    bpy.context.view_layer.update()
    lo2, hi2 = _bbox(meshes)
    wrap.location = (x - (lo2.x + hi2.x) / 2, y - (lo2.y + hi2.y) / 2, -lo2.z)
    return wrap


def _grass_image(n=512, seed=7):
    rng = np.random.default_rng(seed)
    f = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.fftfreq(n)[None, :] ** 2
    acc = 0
    for sig, w in ((0.02, 1.0), (0.06, 0.5), (0.25, 0.25)):
        acc = acc + w * np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * np.exp(-f / (2 * sig * sig))))
    acc = (acc - acc.min()) / (acc.max() - acc.min())
    c1, c2 = np.array([0.20, 0.36, 0.13]), np.array([0.36, 0.52, 0.20])
    rgb = c1 + (c2 - c1) * acc[..., None]
    img = bpy.data.images.new("ground_albedo", n, n, alpha=False)
    px = np.concatenate([rgb, np.ones((n, n, 1))], axis=2).astype(np.float32)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def add_ground():
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(name="UVMap")
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    o = bpy.data.objects.new("ground", me)
    o["cs_role"] = "ground"
    bpy.context.scene.collection.objects.link(o)
    mat = bpy.data.materials.new("ground_mat")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex, mp = nt.nodes.new("ShaderNodeTexImage"), nt.nodes.new("ShaderNodeMapping")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex.image = _grass_image()
    mp.inputs["Scale"].default_value = (24, 24, 24)
    nt.links.new(tc.outputs["UV"], mp.inputs[0])
    nt.links.new(mp.outputs[0], tex.inputs[0])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    me.materials.append(mat)
    return o


# ---------------------------------------------------------------- cameras and shots
def _empty(name, loc):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    bpy.context.scene.collection.objects.link(e)
    return e


def make_cam(name, loc, target, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.sensor_width, cd.clip_end = lens, 36.0, 400.0
    cam = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    tgt = _empty("tgt_" + name[4:], target)
    con = cam.constraints.new("TRACK_TO")
    con.target, con.track_axis, con.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    cd.dof.focus_object = tgt
    return cam, tgt


def build_cameras(root, lm):
    ez = lm["eye_z"]
    make_cam("cam_wide", (0.5, -9.0, 1.55), (0.0, 1.0, 1.15), 35)
    make_cam("cam_medium", (0.7, -3.9, 1.30), (0.0, 0.0, 1.22), 50)
    make_cam("cam_head", (0.35, -1.9, ez + 0.03), (0.0, 0.0, ez + 0.02), 85)
    make_cam("cam_prop", (4.6, -0.8, 0.95), (1.5, 2.1, 0.8), 45)
    cam, tgt = make_cam("cam_motion", (1.00, -4.2, 1.35), (0.0, 0.0, 1.20), 50)
    for f, (loc, rot) in enumerate([((1.00, -4.20, 1.35), 18), ((0.78, -3.95, 1.33), 0), ((0.56, -3.70, 1.31), -18)], 1):
        cam.location = loc
        cam.keyframe_insert("location", frame=f)
        root.rotation_euler = (0, 0, math.radians(rot))
        root.keyframe_insert("rotation_euler", frame=f)
    root.rotation_euler = (0, 0, 0)
    shots = [dict(name="wide", cam="cam_wide", frame=2), dict(name="medium", cam="cam_medium", frame=2),
             dict(name="head", cam="cam_head", frame=2), dict(name="prop", cam="cam_prop", frame=2),
             dict(name="strip1", cam="cam_motion", frame=1), dict(name="strip2", cam="cam_motion", frame=2), dict(name="strip3", cam="cam_motion", frame=3)]
    return shots


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RES[0], RES[1], 100
    sc.frame_start, sc.frame_end = 1, 3
    root, lm = build_human()
    add_ground()
    for p in PROPS:
        add_prop(*p)
    shots = build_cameras(root, lm)
    sc["cs_shots"] = json.dumps(shots)
    sc["cs_bench"] = 1
    sc.camera = bpy.data.objects["cam_medium"]
    print("SCENE objects", len(bpy.data.objects), "eye_z %.3f head_top %.3f" % (lm["eye_z"], lm["head_top"]))
    return sc


def load_or_build(path=BLEND, rebuild=False):
    if os.path.exists(path) and not rebuild:
        bpy.ops.wm.open_mainfile(filepath=path)
        return bpy.context.scene
    sc = build()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return sc


if __name__ == "__main__":
    out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else BLEND
    build()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    for o in bpy.data.objects:
        if o.type == "MESH":
            print("OBJ", o.name, o.get("cs_role"), [m.name for m in o.data.materials][:4])
    print("SAVED", out)
