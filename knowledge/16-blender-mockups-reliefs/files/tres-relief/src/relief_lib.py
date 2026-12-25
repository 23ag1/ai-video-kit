"""Procedural plaster relief parts: leaves, stems, buds, flowers.

All parts lie in the wall plane (XY), relief height along +Z (towards camera).
Units: the scene is 16 x 12 units (2048 x 1536 px), so 1 unit = 128 px.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.noise import noise as pnoise


def _link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def _mesh_obj(name, bm, coll=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return _link(bpy.data.objects.new(name, me), coll)


# ---------------------------------------------------------------- leaves

def leaf_bm(length=1.0, width=0.3, thick=0.08, fold=0.25, curl=0.15, twist=0.0,
            tip=1.6, base=0.6, rib=0.35, nu=28, nv=12, wave=0.0, seed=0):
    """Puffy leaf along +X from origin. Closed mesh: domed top, flat-ish back.

    width: half-width at the widest point. fold: V-fold along the midrib
    (share of width). curl: tip lifts (+) or dips (-) by curl*length.
    rib: depth of the midrib groove as a share of thick.
    """
    rnd = random.Random(seed)
    ph = rnd.random() * 10
    bm = bmesh.new()
    top, bot = [], []

    def half_w(t):
        # base^base_exp ... tip taper; asymmetric lanceolate outline
        return width * (math.sin(math.pi * t ** 0.85) ** (1.0 / tip)) * (t ** 0.15 if t > 0 else 0) ** base

    for i in range(nu + 1):
        t = i / nu
        hw = half_w(t)
        row_t, row_b = [], []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            x = t * length
            y = v * hw
            dome = math.sqrt(max(0.0, 1 - abs(v) ** 2.2))
            env = math.sin(math.pi * min(1.0, t * 1.05)) ** 0.5
            groove = rib * math.exp(-(v / 0.12) ** 2) * env
            z = thick * env * (dome - groove)
            z += fold * hw * (1 - abs(v)) * 0.6        # midrib raised, edges drop
            z += curl * length * t ** 2
            z += wave * thick * pnoise(Vector((t * 4 + ph, v * 1.5, 0))) * abs(v)
            # twist around the leaf axis
            if twist:
                a = twist * t
                y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
            row_t.append(bm.verts.new((x, y, z)))
            zb = z - thick * 0.35 * env * dome - 0.004
            row_b.append(bm.verts.new((x, y, zb)))
        top.append(row_t)
        bot.append(row_b)

    for i in range(nu):
        for j in range(nv):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]))
    for i in range(nu):  # rims
        bm.faces.new((top[i][0], bot[i][0], bot[i + 1][0], top[i + 1][0]))
        bm.faces.new((top[i][nv], top[i + 1][nv], bot[i + 1][nv], bot[i][nv]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def leaf(name, at, angle, scale=1.0, lift=0.0, coll=None, **kw):
    """Place a leaf: base at `at` (x, y), pointing along `angle` (deg, CCW from +X)."""
    bm = leaf_bm(**kw)
    m = (Matrix.Translation((at[0], at[1], lift))
         @ Matrix.Rotation(math.radians(angle), 4, "Z")
         @ Matrix.Scale(scale, 4))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, coll)


# ---------------------------------------------------------------- stems

def stem(name, pts, r0=0.08, r1=0.03, coll=None, res=24, knots=0.0):
    """Tapered stem through pts [(x, y, z), ...] (z = lift off the wall).
    knots > 0 makes the radius swell irregularly between points (branch nodes)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = 10 if knots else 6
    cu.use_fill_caps = True
    cu.resolution_u = res
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    n = len(pts) - 1
    for i, (p, bp) in enumerate(zip(pts, sp.bezier_points)):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = "AUTO"
        bp.radius = (r0 + (r1 - r0) * (i / n if n else 0)) * (1 + knots * math.sin(i * 2.7 + 0.6))
    obj = _link(bpy.data.objects.new(name, cu), coll)
    return obj


def stem_points(obj, n=40):
    """Sample a stem curve: list of (pos, tangent) in world space."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = obj.evaluated_get(dg).to_mesh()
    # use spline evaluation instead of mesh: approximate with bezier interpolation
    obj.evaluated_get(dg).to_mesh_clear()
    sp = obj.data.splines[0]
    bps = sp.bezier_points
    out = []
    segs = len(bps) - 1
    for k in range(n + 1):
        u = k / n * segs
        i = min(int(u), segs - 1)
        t = u - i
        a, b = bps[i], bps[i + 1]
        p0, p1, p2, p3 = a.co, a.handle_right, b.handle_left, b.co
        pos = ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3
        d = 3 * ((1 - t) ** 2) * (p1 - p0) + 6 * (1 - t) * t * (p2 - p1) + 3 * t * t * (p3 - p2)
        out.append((obj.matrix_world @ pos, d.normalized()))
    return out


def radius_at(obj, frac):
    bps = obj.data.splines[0].bezier_points
    u = frac * (len(bps) - 1)
    i = min(int(u), len(bps) - 2)
    t = u - i
    return bps[i].radius * (1 - t) + bps[i + 1].radius * t


# ---------------------------------------------------------------- buds / berries

def berry(name, at, r=0.12, elong=1.3, angle=0.0, coll=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=r)
    m = (Matrix.Translation(at) @ Matrix.Rotation(math.radians(angle), 4, "Z")
         @ Matrix.Diagonal((elong, 1, 0.85, 1)))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, coll)


def mound(name, at, half_w, rise, depth, coll=None):
    """A patch of earth rising from below: the top of a squashed ellipsoid centred at
    `at` (x, y; usually below the panel edge), lumpy from two cloud displacements.
    The emblem-book ground an animal stands on instead of a plinth."""
    import bpy
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=48, radius=1.0)
    m = Matrix.Translation((at[0], at[1], 0.0)) @ Matrix.Diagonal((half_w, rise, depth, 1))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    obj = _mesh_obj(name, bm, coll)
    for tag, scale, strength in (("earth", 0.9, 0.22), ("earth_fine", 0.18, 0.06)):
        tex = bpy.data.textures.get(tag) or bpy.data.textures.new(tag, "CLOUDS")
        tex.noise_scale = scale
        d = obj.modifiers.new(tag, "DISPLACE")
        d.texture, d.strength, d.mid_level = tex, strength, 0.5
    return obj


def acorn(name, at, angle, size=0.2, coll=None):
    """Acorn hanging at `at`, pointing along `angle` (deg): smooth nut + rough cap + stalk.
    The cap and stalk names end in _stem so finish() gives them the bark texture."""
    d = Vector((math.cos(math.radians(angle)), math.sin(math.radians(angle)), 0))
    c = Vector(at)
    berry(f"{name}_nut", c, r=size, elong=1.4, angle=angle, coll=coll)
    berry(f"{name}_cap_stem", c - d * size * 0.95 + Vector((0, 0, 0.02)), r=size * 1.08,
          elong=0.8, angle=angle, coll=coll)
    tip = c - d * size * 2.4
    stem(f"{name}_stalk_stem", [tuple(c - d * size * 1.5), tuple(tip)], size * 0.28,
         size * 0.22, coll=coll)


def petal_bm(length, width, cup, thick=0.03, nu=14, nv=10, tip=0.8, flare=0.0):
    """Rounded petal along +X, cupped upwards (+Z) by `cup`."""
    bm = bmesh.new()
    top, bot = [], []
    for i in range(nu + 1):
        t = i / nu
        hw = width * (math.sin(math.pi * (0.15 + 0.85 * t) ** tip) ** 0.6) * (0.35 + 0.65 * t ** 0.5)
        rt, rb = [], []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            x, y = t * length, v * hw
            z = cup * (v * v) * hw + flare * length * t ** 3
            z += thick * math.sqrt(max(0, 1 - v * v))
            rt.append(bm.verts.new((x, y, z)))
            rb.append(bm.verts.new((x, y, z - thick)))
        top.append(rt)
        bot.append(rb)
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
            bm.faces.new((bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]))
    for i in range(nu):
        bm.faces.new((top[i][0], bot[i][0], bot[i + 1][0], top[i + 1][0]))
        bm.faces.new((top[i][nv], top[i + 1][nv], bot[i + 1][nv], bot[i][nv]))
    for j in range(nv):
        bm.faces.new((top[nu][j], bot[nu][j], bot[nu][j + 1], top[nu][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def rose(name, at, r=0.6, layers=5, seed=0, coll=None, tilt=0.0, face_angle=0.0):
    """Open rose seen from the front: spiral of cupped petals, centre higher."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    golden = math.radians(137.5)
    count = layers * 5
    for k in range(count):
        f = k / (count - 1)          # 0 = centre, 1 = outer
        L = r * (0.28 + 0.72 * f)
        W = L * (0.55 + 0.15 * f)
        pb = petal_bm(L, W, cup=0.9 - 0.5 * f, thick=0.03 + 0.03 * f, flare=0.12 * f)
        # stand petals up near the centre, lay them flat outside
        raise_ang = math.radians(70 * (1 - f) ** 1.2 + 8)
        base_r = r * 0.12 * f
        h = r * 0.55 * (1 - f) ** 0.8
        ang = k * golden + rnd.uniform(-0.15, 0.15)
        m = (Matrix.Rotation(ang, 4, "Z")
             @ Matrix.Translation((base_r, 0, h * 0.4))
             @ Matrix.Rotation(-raise_ang, 4, "Y"))
        bmesh.ops.transform(pb, matrix=m, verts=pb.verts)
        tmp = bpy.data.meshes.new("tmp")
        pb.to_mesh(tmp)
        pb.free()
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    m = (Matrix.Translation(at) @ Matrix.Rotation(math.radians(face_angle), 4, "Z")
         @ Matrix.Rotation(math.radians(tilt), 4, "X"))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return _mesh_obj(name, bm, coll)


# ---------------------------------------------------------------- branch builder

def leafy_branch(name, pts, r0, r1, leaf_kw, every=0.08, start=0.12, opposite=True,
                 spread=50, size=(1.0, 0.7), seed=0, coll=None, tip_leaf=True,
                 skip=None, side_bias=0.0):
    """A stem with leaves along it. Returns list of created objects."""
    rnd = random.Random(seed)
    objs = [stem(name + "_stem", pts, r0, r1, coll=coll)]
    samples = stem_points(objs[0], n=200)
    k, frac = 0, start
    while frac < 0.97:
        idx = int(frac * 200)
        pos, tan = samples[idx]
        base_ang = math.degrees(math.atan2(tan.y, tan.x))
        sz = size[0] + (size[1] - size[0]) * frac
        sides = (1, -1) if opposite else ((1,) if k % 2 == 0 else (-1,))
        for s in sides:
            if skip and skip(frac, s):
                continue
            a = base_ang + s * (spread + rnd.uniform(-10, 10)) + side_bias
            rr = radius_at(objs[0], frac)
            kw = dict(leaf_kw)
            kw["seed"] = rnd.randint(0, 9999)
            kw["curl"] = kw.get("curl", 0.1) * rnd.uniform(0.3, 1.4) * rnd.choice((1, 1, -0.6))
            kw["twist"] = rnd.uniform(-0.5, 0.5)
            objs.append(leaf(f"{name}_lf{k}{'ab'[s < 0]}", (pos.x, pos.y), a, scale=sz,
                             lift=pos.z + rr * 0.3, coll=coll, **kw))
        frac += every * rnd.uniform(0.85, 1.15)
        k += 1
    if tip_leaf:
        pos, tan = samples[-1]
        a = math.degrees(math.atan2(tan.y, tan.x))
        kw = dict(leaf_kw, seed=rnd.randint(0, 9999))
        objs.append(leaf(f"{name}_tip", (pos.x, pos.y), a, scale=size[1] * 0.8,
                         lift=pos.z, coll=coll, **kw))
    return objs
