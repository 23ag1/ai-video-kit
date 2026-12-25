"""Athena's owl for the relief: body in profile facing right, head turned to the viewer.

Built in owl space (height ~7 units, profile facing +X, viewer on +Z), then
squashed in depth. Body = fused ellipsoids (voxel remesh); feathers = puffy
scales laid on the body by ray casts.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import relief_lib as rl

PARTS = [  # center, radii, rot_z (deg)
    ((0.0, -1.0, 0.0), (1.75, 2.30, 1.55), -10),   # torso
    ((0.25, -2.35, 0.0), (1.55, 1.35, 1.40), 0),    # belly
    ((-0.85, -0.3, -0.05), (1.05, 1.60, 1.25), 15), # back / shoulder
    ((0.25, 0.45, 0.0), (1.45, 1.00, 1.35), 0),     # neck fill
    ((0.35, 1.55, 0.10), (1.62, 1.38, 1.45), 0),    # head
    ((-1.40, -3.65, -0.15), (0.42, 1.05, 0.45), -35),  # tail
]
EYES = ((-0.27, 1.45), (0.97, 1.45))
EYE_R = 0.40


def _ellipsoid(bm, c, r, rz):
    tmp = bmesh.new()
    bmesh.ops.create_uvsphere(tmp, u_segments=48, v_segments=32, radius=1.0)
    m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(rz), 4, "Z") @ Matrix.Diagonal((*r, 1))
    bmesh.ops.transform(tmp, matrix=m, verts=tmp.verts)
    me = bpy.data.meshes.new("t")
    tmp.to_mesh(me)
    tmp.free()
    bm.from_mesh(me)
    bpy.data.meshes.remove(me)


def _apply_mods(obj):
    bpy.context.view_layer.objects.active = obj
    for s in bpy.context.selected_objects:
        s.select_set(False)
    obj.select_set(True)
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def body(coll):
    bm = bmesh.new()
    for c, r, rz in PARTS:
        _ellipsoid(bm, c, r, rz)
    obj = rl._mesh_obj("owl_body", bm, coll)
    rm = obj.modifiers.new("remesh", "REMESH")
    rm.mode, rm.voxel_size = "VOXEL", 0.05
    sm = obj.modifiers.new("smooth", "SMOOTH")
    sm.factor, sm.iterations = 1.0, 40
    _apply_mods(obj)
    _face_dishes(obj)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def _face_dishes(obj):
    """Press two shallow dishes around the eyes (the facial disc)."""
    me = obj.data
    for v in me.vertices:
        if v.normal.z < 0.2:
            continue
        for ex, ey in EYES:
            d = math.hypot(v.co.x - ex, (v.co.y - ey) * 1.1)
            if d < 0.85:
                v.co.z -= 0.30 * (1 - (d / 0.85) ** 2) ** 1.5
        # soften the ridge between the dishes (beak bridge stays a bit higher)
    me.update()


class Surface:
    def __init__(self, obj):
        self.bvh = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())

    def z(self, x, y):
        hit = self.bvh.ray_cast(Vector((x, y, 20)), Vector((0, 0, -1)))
        return (hit[0].z, hit[1]) if hit[0] else (None, None)


def feather(bm_all, surf, at, angle, length, width, lift=0.02, pitch=0.0, rnd=None, **kw):
    """Lay one feather on the body: base at `at`, pointing along `angle` (deg)."""
    a = math.radians(angle)
    tip = (at[0] + length * math.cos(a), at[1] + length * math.sin(a))
    zb, nb = surf.z(*at)
    zt, _ = surf.z(*tip)
    if zb is None or nb.z < 0.15:
        return False
    if zt is None:
        zt = zb - length * 0.5
    slope = math.atan2(zt - zb, length)
    fb = rl.leaf_bm(length=1.0, width=width / length, thick=kw.pop("thick", 0.10) / length,
                    fold=kw.pop("fold", 0.15), curl=kw.pop("curl", 0.0), tip=kw.pop("tip", 2.5),
                    base=kw.pop("base", 0.35), rib=kw.pop("rib", 0.4), nu=kw.pop("nu", 16),
                    nv=kw.pop("nv", 8), seed=rnd.randint(0, 999) if rnd else 0, **kw)
    m = (Matrix.Translation((at[0], at[1], zb + lift))
         @ Matrix.Rotation(a, 4, "Z")
         @ Matrix.Rotation(-(slope + pitch), 4, "Y")
         @ Matrix.Scale(length, 4))
    bmesh.ops.transform(fb, matrix=m, verts=fb.verts)
    me = bpy.data.meshes.new("t")
    fb.to_mesh(me)
    fb.free()
    bm_all.from_mesh(me)
    bpy.data.meshes.remove(me)
    return True


def wing(coll, surf, rnd):
    bm = bmesh.new()
    # primaries: long, bottom layer, tips run past the body towards the tail
    for i in range(6):
        t = i / 5
        base = (-0.15 - 0.55 * t, -1.55 + 0.25 * t)
        feather(bm, surf, base, -118 - 4 * t, 2.9 - 0.25 * t, 0.36, lift=0.05 + 0.03 * i,
                pitch=-0.05, rnd=rnd, tip=1.6, rib=0.6, thick=0.12)
    # secondaries
    for i in range(7):
        t = i / 6
        base = (0.55 - 1.55 * t, -0.75 + 0.35 * t)
        feather(bm, surf, base, -112 - 6 * t, 1.75 - 0.2 * t, 0.42, lift=0.16 + 0.02 * i,
                pitch=-0.06, rnd=rnd, tip=2.0, rib=0.55, thick=0.13)
    # coverts: rows of rounded scales, upper rows on top
    rows = [(-0.45, 7, 0.36), (-0.05, 7, 0.32), (0.32, 6, 0.28), (0.66, 5, 0.25)]
    for r, (y, n, s) in enumerate(rows):
        for j in range(n):
            x = -1.25 + (1.75 - 0.1 * r) * j / (n - 1) + (0.12 if r % 2 else 0)
            x += rnd.uniform(-0.04, 0.04)
            feather(bm, surf, (x, y + 0.08 * math.sin(j)), -100 - 8 * (1 - j / n), s * 2.2, s,
                    lift=0.30 + 0.05 * r, pitch=-0.1, rnd=rnd, tip=3.0, rib=0.25, thick=0.12)
    obj = rl._mesh_obj("owl_wing", bm, coll)
    return obj


def breast(coll, surf, rnd, wing_edge):
    """Chevron scales on the chest, right of the wing edge."""
    bm = bmesh.new()
    y = 0.55
    r = 0
    while y > -3.5:
        s = 0.26 if y > -1.5 else 0.30
        x = wing_edge(y) + 0.05 + (s * 0.9 if r % 2 else 0)
        while x < 2.4:
            ok = feather(bm, surf, (x + rnd.uniform(-0.03, 0.03), y), -92 + rnd.uniform(-6, 6),
                         s * 1.9, s * 0.95, lift=0.02, pitch=-0.12, rnd=rnd, tip=3.2,
                         rib=0.15, thick=0.09, nu=12, nv=8)
            x += s * 1.75
        y -= s * 0.95
        r += 1
    return rl._mesh_obj("owl_breast", bm, coll)


def head_feathers(coll, surf, rnd):
    """Fine radial strokes on the facial disc and small scales on the crown."""
    bm = bmesh.new()
    for ex, ey in EYES:
        for k in range(22):
            a = 2 * math.pi * k / 22
            r0 = EYE_R + 0.12
            at = (ex + r0 * math.cos(a), ey + r0 * math.sin(a) / 1.1)
            if at[1] > ey + 0.45:     # leave the brow area to the brow ridge
                continue
            feather(bm, surf, at, math.degrees(a), 0.42, 0.06, lift=0.0, rnd=rnd,
                    tip=1.2, rib=0.0, thick=0.05, nu=8, nv=4)
    # crown scales
    for row in range(3):
        y = 2.25 + 0.22 * row
        n = 7 - row
        for j in range(n):
            x = -0.75 + 2.2 * j / (n - 1) + (0.12 if row % 2 else 0)
            feather(bm, surf, (x, y), -90 + rnd.uniform(-8, 8), 0.34, 0.15, lift=0.0,
                    pitch=-0.05, rnd=rnd, tip=3.0, rib=0.1, thick=0.06, nu=10, nv=6)
    return rl._mesh_obj("owl_headfeathers", bm, coll)


def eyes(coll, surf):
    objs = []
    for i, (ex, ey) in enumerate(EYES):
        z, _ = surf.z(ex, ey)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=EYE_R)
        for v in bm.verts:                 # pupil: a carved hollow
            d = math.hypot(v.co.x, v.co.y)
            if v.co.z > 0 and d < 0.2:
                v.co.z -= 0.10 * (1 - (d / 0.2) ** 2)
        bmesh.ops.transform(bm, matrix=Matrix.Translation((ex, ey, z - EYE_R * 0.35)), verts=bm.verts)
        objs.append(rl._mesh_obj(f"owl_eye{i}", bm, coll))
        # lid ring
        objs.append(_ring(f"owl_lid{i}", (ex, ey), EYE_R * 1.02, 0.07, surf, coll, lift=-0.02))
    return objs


def _ring(name, c, r, th, surf, coll, lift=0.0, n=32, squash=1.0, arc=(0, 360)):
    pts = []
    a0, a1 = arc
    for k in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * k / n)
        x, y = c[0] + r * math.cos(a), c[1] + r * squash * math.sin(a)
        z, _ = surf.z(x, y)
        pts.append((x, y, (z or 0) + lift))
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth, cu.bevel_resolution = th, 4
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, sp_pt in zip(pts, sp.points):
        sp_pt.co = (*p, 1)
    sp.use_smooth = True
    if arc == (0, 360):
        sp.use_cyclic_u = True
    cu.splines[0].use_smooth = True
    obj = bpy.data.objects.new(name, cu)
    coll.objects.link(obj)
    return obj


def face_parts(coll, surf):
    objs = []
    # facial-disc rim (ruff): wide arc under and around both eyes
    objs.append(_ring("owl_ruff", (0.35, 1.45), 1.55, 0.09, surf, coll, lift=0.02, squash=0.78,
                      arc=(150, 390), n=60))
    # brows: from the beak root over each eye
    zb, _ = surf.z(0.35, 1.75)
    for i, (sx, ex) in enumerate(((-1, -0.95), (1, 1.65))):
        pts = []
        for k in range(9):
            t = k / 8
            x = 0.35 + (ex - 0.35) * t
            y = 1.62 + 0.55 * math.sin(math.pi * t * 0.8) - 0.1 * t
            z, _ = surf.z(x, y)
            pts.append((x, y, (z or zb) + 0.06 * (1 - t) + 0.02))
        objs.append(rl.stem(f"owl_brow{i}", pts, 0.10, 0.04, coll=coll))
    # beak: hooked down and towards the viewer
    z0, _ = surf.z(0.35, 1.3)
    objs.append(rl.stem("owl_beak", [(0.35, 1.5, z0 + 0.05), (0.36, 1.18, z0 + 0.32),
                                      (0.37, 0.92, z0 + 0.26), (0.38, 0.80, z0 + 0.08)],
                        0.17, 0.02, coll=coll))
    return objs


def feet(coll, surf, perch_y):
    objs = []
    for f, fx in enumerate((0.15, 0.95)):
        top_z, _ = surf.z(fx, perch_y + 0.55)
        top_z = top_z or 0.8
        # feathered "trousers"
        bm = bmesh.new()
        _ellipsoid(bm, (fx, perch_y + 0.35, top_z - 0.35), (0.38, 0.45, 0.35), 0)
        objs.append(rl._mesh_obj(f"owl_leg{f}", bm, coll))
        for t, dx in enumerate((-0.22, 0.0, 0.24)):
            x0 = fx + dx * 0.6
            z0 = top_z - 0.25
            pts = [(x0, perch_y + 0.2, z0), (x0 + dx, perch_y - 0.05, z0 + 0.12),
                   (x0 + dx * 1.3, perch_y - 0.3, z0 + 0.05), (x0 + dx * 1.2, perch_y - 0.42, z0 - 0.12)]
            objs.append(rl.stem(f"owl_toe{f}{t}", pts, 0.10, 0.025, coll=coll))
    return objs


def build(coll, perch_y=-3.95, seed=1):
    rnd = random.Random(seed)
    b = body(coll)
    surf = Surface(b)

    def wing_edge(y):  # x of the wing's front edge at height y
        return 0.55 + 0.25 * math.sin(max(-1.0, min(1.0, (y + 0.6) / 1.6)) * math.pi / 2) - 0.35 * max(0, -(y + 1.3))

    objs = [b, wing(coll, surf, rnd), breast(coll, surf, rnd, wing_edge),
            head_feathers(coll, surf, rnd)]
    objs += eyes(coll, surf)
    objs += face_parts(coll, surf)
    objs += feet(coll, surf, perch_y)
    return objs


def place(objs, at, scale, depth):
    """Owl space -> scene: move/scale in XY, squash depth by `depth`, sink back half."""
    m = Matrix.Translation((at[0], at[1], 0)) @ Matrix.Diagonal((scale, scale, scale * depth, 1))
    for o in objs:
        o.matrix_world = m @ o.matrix_world
