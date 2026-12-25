"""v7.2 assemble (cooler set, arm/posture metrics): bodies.blend (+ heads.blend if given) -> poses, set, style render panels, metrics.
Run: Blender -b <bodies.blend> -P v72_assemble.py -- <heads.blend|none> <out_dir> [style] [samples]
Writes out_dir/_p1_front.png (ortho), _p2_q.png (3/4), _p4_story.png, _p3_sil.png and out_dir/_metrics.json. v7_sheet.py (system python + PIL) builds the sheets."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.dirname(HERE)
BENCH = os.path.dirname(FORM)
for p in (HERE, FORM, BENCH):
    if p not in sys.path:
        sys.path.insert(0, p)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import v7_geom as G  # noqa: E402
import v72_pose as PZ  # noqa: E402

NAMES = ("grandpa", "neighbour", "kid")
XPOS = {"grandpa": -1.3, "neighbour": 0.0, "kid": 1.15}
NECK_R = {"grandpa": 0.27, "neighbour": 0.155, "kid": 0.125}
NECK_SINK = -0.16 if False else 0.0
SKIN = {"grandpa": "g_skin", "neighbour": "n_skin", "kid": "k_skin"}
sc = bpy.context.scene


def verts_world(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mw = np.array(ev.matrix_world)
    ev.to_mesh_clear()
    return co @ mw[:3, :3].T + mw[:3, 3]


# ------------------------------------------------------------------ heads
def placeholder_head(name, W):
    col = bpy.data.collections.new("HEAD_" + name)
    sc.collection.children.link(col)
    t = np.linspace(0.0, 1.0, 22)
    prof = [(max(0.5 * math.sin(math.pi * x ** 0.8) ** 0.6, 0.01), x) for x in t]
    V, T = G.lathe(prof, 40, sx=W, sy=W * 0.93)
    T = G.orient_outward(V, T)
    nv, nt = G.lathe([(0.001, -0.16), (NECK_R[name], -0.15), (NECK_R[name], 0.06), (0.001, 0.07)], 24)
    nt = G.orient_outward(nv, nt)
    nose, ntt = G.lathe([(0.001, -0.05), (0.07, -0.02), (0.06, 0.05), (0.001, 0.08)], 16)
    nose = nose + np.array([0, -0.46 * W, 0.42])
    me = G.mesh_from("head_" + name, np.vstack([V, nv, nose]), np.vstack([T, nt + len(V), G.orient_outward(nose, ntt) + len(V) + len(nv)]))
    me.shade_smooth()
    me.materials.append(bpy.data.materials[SKIN[name]])
    o = bpy.data.objects.new("headph_" + name, me)
    o["cs_role"] = "skin"
    col.objects.link(o)
    e = bpy.data.objects.new("NECK_" + name, None)
    e.location = (0, 0, -0.12)
    col.objects.link(e)
    return [o], e


def load_heads(path):
    out = {}
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = [c for c in src.collections if c.startswith("HEAD_")]
        dst.objects = [o for o in src.objects if o.startswith("NECK_")]
    for c in dst.collections:
        if c is not None and c.name not in [x.name for x in sc.collection.children]:
            sc.collection.children.link(c)
    for o in dst.objects:
        if o is not None and not o.users_collection:
            sc.collection.objects.link(o)
    for n in NAMES:
        c = bpy.data.collections.get("HEAD_" + n)
        e = bpy.data.objects.get("NECK_" + n)
        if c is None or e is None:
            continue
        roots = [o for o in c.all_objects if o.parent is None]
        out[n] = (roots, e)
    return out


def attach(name, roots, neck_e, rig, sink=0.0):
    global NECK_SINK
    NECK_SINK = sink
    arm = rig.arm
    H = float(arm["H"])
    neck = Vector(arm["neck"])
    ew = neck_e.matrix_world.translation.copy()
    M = Matrix.Translation(neck + Vector((0, 0, NECK_SINK * H))) @ Matrix.Diagonal((H, H, H, 1.0)) @ Matrix.Translation(-ew)
    bone = arm.data.bones["head"]
    pm = arm.matrix_world @ rig.rest["head"] @ Matrix.Translation((0, bone.length, 0))
    for o in roots:
        o.matrix_world = M @ o.matrix_world
        o.parent = arm
        o.parent_type = "BONE"
        o.parent_bone = "head"
        o.matrix_parent_inverse = pm.inverted()
    neck_e.hide_render = True
    neck_e.hide_viewport = True


# ------------------------------------------------------------------ set, camera
def quad_obj(name, corners, hexcol):
    V = np.array(corners, float)
    me = G.mesh_from(name, V, np.array([[0, 1, 2], [0, 2, 3]]))
    me.materials.append(G.make_material("set_" + name, hexcol, None, 0.9))
    o = bpy.data.objects.new(name, me)
    o["cs_role"] = "ground"
    sc.collection.objects.link(o)
    return o


def make_cam(name):
    cd = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(o)
    return o


def aim(cam, loc, tgt, lens=None, ortho=None):
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    if ortho:
        cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
    else:
        cam.data.type, cam.data.lens = "PERSP", lens
    cam.data.clip_start, cam.data.clip_end = 0.1, 100.0
    cam.data.dof.use_dof = False


def ground(rig, x):
    rig.arm.location = (x, 0, 0)
    bpy.context.view_layer.update()
    z = min(verts_world(bpy.data.objects[rig.arm.name.replace("RIG_", "") + "_shoe"])[:, 2])
    rig.arm.location = (x, 0, -z)
    bpy.context.view_layer.update()


def place(rig, name, spec, regrip=True):
    rig.arm.location = (XPOS[name], 0, rig.arm.location.z)
    rig.pose(spec)
    if regrip:
        ground(rig, XPOS[name])
    bpy.context.view_layer.update()


# ------------------------------------------------------------------ metrics
def rest_metrics(name, rig, head_objs):
    H = float(rig.arm["H"])
    arm = rig.arm
    body = [bpy.data.objects[name + "_skin"], bpy.data.objects[name + "_cloth"]]
    P = np.vstack([verts_world(o) for o in body])
    cz, wz, shz = float(arm["chest_z"]), float(arm["waist_z"]), float(arm["sh_z"])

    def front(z0, z1):
        m = (P[:, 2] > z0) & (P[:, 2] < z1) & (np.abs(P[:, 0]) < 0.3 * H)
        return -float(P[m, 1].min())                               # depth of the front-most point behind y = 0 plane (front is -Y)
    chest = front(cz - 0.08 * H, cz + 0.08 * H)
    belly = front(wz - 0.10 * H, wz + 0.10 * H)
    m = (P[:, 2] > shz - 0.04 * H) & (P[:, 2] < shz + 0.06 * H)
    shw = float(P[m, 0].max() - P[m, 0].min())
    hv = np.vstack([verts_world(o) for o in head_objs if o.type == "MESH" and not any(k in o.name.lower() for k in ("hair", "beard", "brow", "lash", "eye", "glass"))] or [verts_world(o) for o in head_objs if o.type == "MESH"])
    hw = float(hv[:, 0].max() - hv[:, 0].min())
    crown = float(hv[:, 2].max())
    return dict(H_m=H, height_in_H=round(crown / H, 3), belly_minus_chest_depth_in_H=round((belly - chest) / H, 3), chest_depth_in_H=round(chest / H, 3), belly_depth_in_H=round(belly / H, 3),
                shoulder_width_in_H=round(shw / H, 3), head_width_in_H=round(hw / H, 3), shoulder_over_head_width=round(shw / hw, 3))


def arm_metrics(name, rig):
    """neutral arms-down pose: signed wrist_z - crotch_z, fingertip and knee heights, all in H (heads)."""
    spec = {}
    for sd, px in (("L", 1.0), ("R", -1.0)):
        spec.update({"upper_arm." + sd: ("d", (0, 0, -1)), "forearm." + sd: ("d", (0, 0, -1)), "hand." + sd: ("f", (0, 0, -1), (px, 0, 0))})
    rig.pose(spec)
    H = float(rig.arm["H"])
    wz = rig.P["hand.L"].translation.z
    tip = wz - float(rig.arm["hand_len"])
    sole = float(min(verts_world(bpy.data.objects[name + "_shoe"])[:, 2]) - rig.arm.location.z)
    kz = rig.P["shin.L"].translation.z
    return dict(wrist_z_minus_crotch_z_in_H=round((wz - float(rig.arm["crotch_z"])) / H, 3), wrist_height_in_H=round((wz - sole) / H, 3),
                fingertip_height_in_H=round((tip - sole) / H, 3), knee_height_in_H=round((kz - sole) / H, 3), crotch_height_in_H=round((float(rig.arm["crotch_z"]) - sole) / H, 3),
                fingertip_minus_knee_in_H=round((tip - kz) / H, 3))


def posture_metrics(name, rig, head_objs):
    """lineup pose: head centre ahead of the chest centre (front = -Y), in H."""
    H = float(rig.arm["H"])
    body = np.vstack([verts_world(bpy.data.objects[name + "_skin"]), verts_world(bpy.data.objects[name + "_cloth"])])
    cz = float(rig.arm["chest_z"]) + rig.arm.location.z
    m = (body[:, 2] > cz - 0.1 * H) & (body[:, 2] < cz + 0.1 * H) & (np.abs(body[:, 0] - rig.arm.location.x) < 0.45 * H)
    hv = np.vstack([verts_world(o) for o in head_objs if o.type == "MESH" and not any(k in o.name.lower() for k in ("hair", "beard", "brow", "lash", "eye", "glass"))] or [verts_world(o) for o in head_objs if o.type == "MESH"])
    gaps = []
    for sgn in (1, -1):                                                 # front-view gap between torso edge and arm at the waist band (largest empty x run after the torso)
        zz = float(rig.arm["waist_z"]) + rig.arm.location.z
        mb = (body[:, 2] > zz - 0.1 * H) & (body[:, 2] < zz + 0.1 * H)
        xs = np.sort(sgn * (body[mb, 0] - rig.arm.location.x))
        xs = xs[xs > 0]
        d = np.diff(xs)
        gaps.append(float(d[d > 0.004 * 1].max()) / H if (d > 0.004).any() else 0.0)
    return dict(arm_gap_to_torso_in_H=round(max(gaps), 3), head_forward_of_chest_in_H=round(float((body[m, 1].min() + body[m, 1].max()) / 2 - (hv[:, 1].min() + hv[:, 1].max()) / 2) / H, 3))


# ------------------------------------------------------------------ story props
def story_poses(rigs):
    props = {"pot": bpy.data.objects["PROP_teapot"], "basket": bpy.data.objects["PROP_basket"]}
    out = {}
    for n in NAMES:
        out[n] = PZ.story(n)
    # neighbour: right hand grips the teapot handle, left hand cups under the pot
    rig = rigs["neighbour"]
    s = out["neighbour"]
    s.update({"upper_arm.R": ("d", (-0.20, -0.25, -1)), "forearm.R": ("d", (0.75, -0.55, -0.35)), "hand.R": ("f", (0.85, -0.30, -0.10), (0.2, 0.95, 0.0)),
              "keys": {"hand.R": "grip", "hand.L": "cup"}, "head": ("e", (4, 6, -8))})
    place(rig, "neighbour", s)
    hR, hL = bpy.data.objects["neighbour_hand_R"], bpy.data.objects["neighbour_hand_L"]
    grip = rig.world_pt("hand.R", hR["grip_rest"])
    Rz = Matrix.Rotation(-math.pi / 2, 3, "Z")
    props["pot"].rotation_euler = (0, 0, -math.pi / 2)
    props["pot"].scale = (1.3, 1.3, 1.3)
    props["pot"].location = grip - Rz @ (Vector(props["pot"]["bar_local"]) * 1.3)
    props["pot"].hide_render = False
    palm_t = props["pot"].location + Vector((0, 0, -0.004))
    f = Vector((-0.45, -0.89, 0.0)).normalized()
    p = Vector((0, 0, 1.0))
    f0, p0 = rig.hand_rest_frame("L")
    off = np.array(hL["palm_rest"]) - np.array(rig.rest["hand.L"].translation)
    wrist_w = palm_t - (f * float(off @ f0) + p * float(off @ p0))
    mi = rig.arm.matrix_world.inverted()
    wr = mi @ wrist_w
    sh = rig.P["upper_arm.L"].translation
    el = PZ.ik2(sh, wr, rig.bone_len("upper_arm.L"), rig.bone_len("forearm.L"), Vector((0.6, 0.5, -0.4)))
    s.update({"upper_arm.L": ("d", tuple(el - sh)), "forearm.L": ("d", tuple(wr - el)), "hand.L": ("f", tuple(f), tuple(p))})
    out["neighbour"] = s
    return out, props


def place_basket(rig, props):
    kL, kR = bpy.data.objects["kid_hand_L"], bpy.data.objects["kid_hand_R"]
    a, b = rig.world_pt("hand.L", kL["palm_rest"]), rig.world_pt("hand.R", kR["palm_rest"])
    mid, dist = (a + b) / 2, (a - b).length
    k = max(dist / (2 * 0.098), 0.5)
    props["basket"].scale = (k, k, k)
    props["basket"].location = mid + Vector((0, 0, -0.05 * k))
    props["basket"].hide_render = False
    return dict(palm_dist=round(dist, 3), basket_scale=round(k, 3))


# ------------------------------------------------------------------ rendering
def render(path, cam, w, h):
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    heads_path, out = argv[0], os.path.expanduser(argv[1])
    style = argv[2] if len(argv) > 2 else "feature-3d"
    samples = int(argv[3]) if len(argv) > 3 else 24
    os.makedirs(out, exist_ok=True)
    rigs = {n: PZ.Rig(bpy.data.objects["RIG_" + n]) for n in NAMES}
    have = load_heads(heads_path) if heads_path != "none" and os.path.exists(heads_path) else {}
    heads = {}
    for n in NAMES:
        roots, e = have[n] if n in have else placeholder_head(n, float(rigs[n].arm["head_w"]))
        heads[n] = (roots, e)
        attach(n, roots, e, rigs[n], {"grandpa": -0.15, "neighbour": -0.06, "kid": -0.05}[n] if n in have else 0.0)
    metrics = {"heads": "real" if have else "placeholder"}
    for n in NAMES:
        allh = [o for o in bpy.data.collections["HEAD_" + n].all_objects]
        metrics[n] = rest_metrics(n, rigs[n], allh)
        print("METRICS", n, metrics[n])
    # set
    quad_obj("floor", [(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], "#C1D4E8")
    quad_obj("wall", [(-14, 3.4, 0), (14, 3.4, 0), (14, 3.4, 7), (-14, 3.4, 7)], "#A7D4FE")
    for o in sc.objects:
        if o.name.startswith("PROP_"):
            o.hide_render = True
    import apply_style as A
    S = A.apply_style(sc, style, samples)
    cF, cQ, cS = make_cam("v7camF"), make_cam("v7camQ"), make_cam("v7camS")
    aim(cF, (0, -13.86, 0.85 + 1.95), (0, 0, 0.85), ortho=4.4)
    aim(cQ, (4.6, -7.9, 1.15), (0.0, 0, 0.85), lens=62)
    aim(cS, (-3.4, -8.3, 1.1), (0.0, 0, 0.85), lens=62)
    sc.render.resolution_percentage = 100
    for n in NAMES:                                                    # neutral-arm numbers (before posing)
        metrics[n].update(arm_metrics(n, rigs[n]))
    for n in NAMES:                                                    # lineup
        place(rigs[n], n, PZ.lineup(n))
    for n in NAMES:
        metrics[n].update(posture_metrics(n, rigs[n], list(bpy.data.collections["HEAD_" + n].all_objects)))
        print("POSE", n, {k: metrics[n][k] for k in ("wrist_z_minus_crotch_z_in_H", "fingertip_minus_knee_in_H", "head_forward_of_chest_in_H")})
    render(out + "/_p1_front.png", cF, 1100, 500)
    render(out + "/_p2_q.png", cQ, 1100, 560)
    sc.render.filepath = out + "/_p2_q.png"
    # story
    specs, props = story_poses(rigs)
    for n in NAMES:
        place(rigs[n], n, specs[n], regrip=(n != "neighbour"))
    metrics["basket"] = place_basket(rigs["kid"], props)
    # kid moved? re-place basket already; render
    render(out + "/_p4_story.png", cS, 1100, 560)
    for i, n in enumerate(NAMES):                                      # story close-ups (full figure, longer lens)
        cc = make_cam("v7camC%d" % i)
        aim(cc, (XPOS[n] + 1.9, -5.2, 0.95), (XPOS[n] + (0.12 if n == "grandpa" else 0.0), 0, 0.90), lens=75)
        render(out + "/_p5_close%d.png" % i, cc, 367, 520)
    # silhouettes in the lineup pose
    for o in sc.objects:
        if o.name.startswith("PROP_") or o.name in ("floor", "wall"):
            o.hide_render = True
    for n in NAMES:
        place(rigs[n], n, PZ.lineup(n))
    w = bpy.data.worlds.new("sil")
    w.color = (1, 1, 1)
    sc.world = w
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.use_compositing = False
    sc.render.use_freestyle = False
    sd = sc.display.shading
    sd.light, sd.color_type, sd.single_color, sd.show_object_outline = "FLAT", "SINGLE", (0, 0, 0), False
    sc.view_settings.view_transform = "Standard"
    render(out + "/_p3_sil.png", cF, 1100, 500)
    with open(out + "/_metrics.json", "w") as f:
        json.dump(metrics, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.expanduser("~/Desktop/cartoon-pipeline/_work/v7/scene72_%s.blend" % os.path.basename(out)))
    print("DONE", out)


main()
