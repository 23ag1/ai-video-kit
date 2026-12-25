"""Helpers for the vignette tiles (column.py): explicit, hand-placed elements only, so each
tile reads as a closed oval with bare wall around it (no automatic leaf scatter).

Tile space: x -8..8, y -6..6; keep inside |x| <= 6.8, |y| <= 5.3 except seam crossings.
"""
import math
import random

import bpy

import relief_lib as rl

RELIEF_H = 1.30
ANIMAL = dict(clean=0.0016, smooth=2, thicken=0.004, depth=RELIEF_H, lift=0.12, gamma=0.85)
# the raw sculpt has doubled surfaces that render as fine scratches: voxel remesh fixes it
OAK_LEAF = dict(f="oak_leaf/scene.gltf", rot=(0, 0, 0), clean=0.0018, smooth=3, thicken=0.005)
LAUREL = dict(f="laurel_wreath/scene.gltf", rot=(-90, 0, 0), clean=0.0013, smooth=10,
              thicken=0.02, crop=(0.0, 0.5, 0.0, 0.95), depth=0.45, lift=0.3)
OLIVE_LEAF = dict(length=1.0, width=0.14, thick=0.07, fold=0.2, curl=0.1, tip=1.3, rib=0.3)


def branch(coll, name, pts, r0, r1, knots=0.06, start=None, peak=0.35):
    """Smooth tapered branch through (x, y, z) points; finish() adds the bark.
    start: radius at the first point when the branch should also taper at its start (a
    bough with no root in view): it swells from `start` to r0 at `peak`, then thins to r1."""
    obj = rl.stem(f"{name}_stem", pts, r0, r1, coll=coll, res=40, knots=knots)
    if start is not None:
        bps = obj.data.splines[0].bezier_points
        n = len(bps) - 1
        for i, bp in enumerate(bps):
            t = i / n
            if t <= peak:
                r = start + (r0 - start) * (t / peak) ** 0.6
            else:
                r = r0 + (r1 - r0) * (t - peak) / (1 - peak)
            bp.radius = r * (1 + knots * math.sin(i * 2.7 + 0.6))
    return obj


def smooth_box(obj_name, box, iters):
    import bpy
    from build_scene import smooth_box as sb
    sb(bpy.data.objects[obj_name], box, iters=iters)


def oak_leaf(coll, name, base, ang, size=1.3, z=0.35, flip=False, stalk=True):
    """One big oak leaf whose stalk end sits at `base`, pointing along `ang` degrees.
    stalk=False cuts the thin stalk off (a leaf lying free on the ground, where the stalk
    would stick out as a curl)."""
    from build_scene import build_part
    d = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
    at = (base[0] + d[0] * size * 0.5, base[1] + d[1] * size * 0.5)
    obj = build_part(name, dict(OAK_LEAF, at=at, height=size, depth=0.3, lift=z,
                                spin=ang - 90, flip=flip), coll)
    if not stalk:
        import bmesh
        import importer
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        dead = [v for v in bm.verts
                if (v.co.x - base[0]) * d[0] + (v.co.y - base[1]) * d[1] < STALK * size]
        bmesh.ops.delete(bm, geom=dead, context="VERTS")
        bm.to_mesh(obj.data)
        bm.free()
        importer.keep_largest(obj, min_share=0.12)
    return obj


STALK = 0.08     # share of the leaf length taken by the stalk


def leaves(coll, prefix, specs, z=0.35):
    """specs: [(x, y, ang, size), ...] -> oak leaves, alternately flipped."""
    for i, (x, y, ang, size) in enumerate(specs):
        oak_leaf(coll, f"{prefix}{i}", (x, y), ang, size, z=z, flip=bool(i % 2))


def acorns(coll, prefix, specs, size=0.24):
    """specs: [(x, y, ang), ...]: acorn hanging from (x, y) along ang (deg)."""
    for i, (x, y, ang) in enumerate(specs):
        d = (math.cos(math.radians(ang)), math.sin(math.radians(ang)))
        at = (x + d[0] * size * 2.4, y + d[1] * size * 2.4, 0.42)
        rl.acorn(f"{prefix}{i}", at, ang, size=size, coll=coll)


def olive_branch(coll, name, pts, r0, r1, size=(1.0, 0.7), every=0.05, fruit=6, seed=0):
    """Olive twig: narrow leaves in pairs, olives hanging off the stem."""
    objs = rl.leafy_branch(name, pts, r0, r1, OLIVE_LEAF, every=every, spread=40, size=size,
                           seed=seed, coll=coll, opposite=True)
    if fruit:
        stem_obj = objs[0]
        samples = rl.stem_points(stem_obj, n=60)
        for i in range(8 + seed % 3, 57, fruit):
            pos, tan = samples[i]
            side = 1 if (i // fruit) % 2 else -1
            nx, ny = -tan.y * side, tan.x * side
            at = (pos.x + nx * 0.34, pos.y + ny * 0.34, pos.z + 0.18)
            rl.berry(f"{name}_ol{i}", at, r=0.16, elong=1.35,
                     angle=math.degrees(math.atan2(ny, nx)), coll=coll)
    return objs


def earth(coll, name, bumps, seed=0):
    """Uneven ground from several soft bumps (x, y, sx, sy, h): gaussians summed, so the
    outline fades into the wall with no rim and the top is never one long roll (a single
    elongated mound reads as a log under top light). Put the high bumps at tree feet."""
    import bmesh
    x0 = min(b[0] - 2.6 * b[2] for b in bumps); x1 = max(b[0] + 2.6 * b[2] for b in bumps)
    y0 = min(b[1] - 2.6 * b[3] for b in bumps); y1 = max(b[1] + 2.6 * b[3] for b in bumps)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=int((x1 - x0) * 22), y_segments=int((y1 - y0) * 22),
                          size=1.0)
    gone, wts = [], {}
    for v in bm.verts:
        x = x0 + (v.co.x + 1) / 2 * (x1 - x0)
        y = y0 + (v.co.y + 1) / 2 * (y1 - y0)
        z = sum(h * math.exp(-((x - bx) / sx) ** 2 - ((y - by) / sy) ** 2)
                for bx, by, sx, sy, h in bumps)
        if z < 0.02:
            gone.append(v)
            continue
        v.co = (x, y, z - 0.025)
        wts[(round(x, 4), round(y, 4))] = min(1.0, z / 0.5)
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    obj = rl._mesh_obj(name, bm, coll)
    vg = obj.vertex_groups.new(name="fade")
    for v in obj.data.vertices:
        vg.add([v.index], wts.get((round(v.co.x, 4), round(v.co.y, 4)), 0.0), "REPLACE")
    for tag, scale, strength in (("earth", 0.9, 0.16), ("earth_fine", 0.18, 0.05)):
        tex = bpy.data.textures.get(tag) or bpy.data.textures.new(tag, "CLOUDS")
        tex.noise_scale = scale
        d = obj.modifiers.new(tag, "DISPLACE")
        d.texture, d.strength, d.mid_level, d.direction = tex, strength, 0.5, "Z"
        d.vertex_group = "fade"
    return obj


# ---------------------------------------------------------------- grown branches

LAUREL_LEAF = dict(length=1.0, width=0.24, thick=0.09, fold=0.2, curl=0.12, tip=1.2, rib=0.3)


def _ok(p, oval, avoid):
    if (p[0] / oval[0]) ** 2 + (p[1] / oval[1]) ** 2 > 1:
        return False
    return not any(b[0] <= p[0] <= b[1] and b[2] <= p[1] <= b[3] for b in avoid)


def _length(samples):
    return sum((samples[i + 1][0] - samples[i][0]).length for i in range(len(samples) - 1))


class _Grow:
    """Recursive side branches. Every twig carries smooth laurel-shaped leaves along it
    (terminal twigs densely); twig points stay inside `inner` and off the padded boxes,
    so the leaves, which reach ~1.3 beyond, end at the tile margins."""

    def __init__(self, coll, rnd, avoid, inner, every, leaf_size, acorn_share):
        self.coll, self.rnd, self.inner, self.every = coll, rnd, inner, every
        self.avoid = [(b[0] - 0.6, b[1] + 0.6, b[2] - 0.6, b[3] + 0.6) for b in avoid]
        self.leaf_size, self.acorn_share, self.tips = leaf_size, acorn_share, []

    def children(self, name, obj, depth, every):
        rnd = self.rnd
        samples = rl.stem_points(obj, n=60)
        length = _length(samples)
        frac, side, k = rnd.uniform(0.18, 0.28), rnd.choice((-1, 1)), 0
        while frac < 0.9:
            pos, tan = samples[int(frac * 60)]
            r = rl.radius_at(obj, frac)
            a = math.atan2(tan.y, tan.x) + side * math.radians(rnd.uniform(30, 58))
            seg = length * rnd.uniform(0.36, 0.5) * (1 - frac * 0.4) / 3
            bend = -side * math.radians(rnd.uniform(5, 30)) / 3
            pts, p = [(pos.x, pos.y, pos.z)], (pos.x, pos.y)
            for s in range(3):
                a += bend
                p = (p[0] + math.cos(a) * seg, p[1] + math.sin(a) * seg)
                if not _ok(p, self.inner, self.avoid):
                    break
                pts.append((p[0], p[1], pos.z + 0.03 * (s + 1)))
            if len(pts) >= 3:
                self.twig(f"{name}_{k}", pts, max(r * 0.6, 0.07), depth, seg * 3, every)
            side, k = -side, k + 1
            frac += every * rnd.uniform(0.8, 1.25)

    def twig(self, name, pts, r0, depth, length, every):
        terminal = depth <= 1 or length < 1.3
        objs = rl.leafy_branch(name, pts, r0, 0.03, LAUREL_LEAF,
                               every=0.2 if terminal else 0.34, start=0.25 if terminal else 0.4,
                               spread=42, size=self.leaf_size, seed=self.rnd.randint(0, 9999),
                               coll=self.coll, opposite=False, tip_leaf=True)
        if not terminal:
            self.children(name, objs[0], depth - 1, every * 1.15)
        elif self.rnd.random() < self.acorn_share:
            x, y, z = pts[-2]
            aa = -90 + self.rnd.uniform(-30, 30)
            d = (math.cos(math.radians(aa)), math.sin(math.radians(aa)))
            rl.acorn(f"{name}_acorn", (x + d[0] * 0.5, y + d[1] * 0.5, z + 0.12), aa,
                     size=0.24, coll=self.coll)


def grow(coll, name, pts, r0, r1, seed, avoid=(), depth=2, start=None, peak=0.35,
         every=0.13, leaf=(1.25, 0.95), acorn_share=0.35, oval=(6.6, 5.0), tip=True):
    """A branching bough: main branch through pts, side branches and twigs grown from it
    (seeded, kept in the tile oval and off the `avoid` boxes), laurel-shaped leaves along
    the twigs, acorns hanging from some twig ends."""
    g = _Grow(coll, random.Random(seed), avoid, (oval[0] - 0.7, oval[1] - 0.8), every, leaf,
              acorn_share)
    main = branch(coll, name, pts, r0, r1, start=start, peak=peak)
    g.children(name, main, depth, every)
    p, t = rl.stem_points(main, n=60)[-1]
    if tip and _ok((p.x + t.x * 2.6, p.y + t.y * 2.6), oval, ()):
        rl.leafy_branch(f"{name}_end", [(p.x, p.y, p.z), (p.x + t.x * 0.9, p.y + t.y * 0.9,
                                                          p.z + 0.02),
                                        (p.x + t.x * 1.6, p.y + t.y * 1.6, p.z + 0.04)],
                        0.07, 0.04, LAUREL_LEAF, every=0.3, spread=40, size=leaf,
                        seed=seed, coll=coll, opposite=False)
    else:
        a = math.degrees(math.atan2(t.y, t.x))
        for k, da in enumerate((-35, 0, 35)):
            rl.leaf(f"{name}_endlf{k}", (p.x, p.y), a + da, scale=leaf[1] * 0.9, lift=p.z,
                    coll=coll, **dict(LAUREL_LEAF, seed=seed + k))
    return main


# ---------------------------------------------------------------- richness: layers and forms

LOW_LEAF = dict(length=1.0, width=0.22, thick=0.05, fold=0.12, curl=0.05, tip=1.2, rib=0.25)
BAY = dict(f="laurel_bay/scene.gltf", rot=(-90, 0, 0), clean=0.002, smooth=6, thicken=0.02,
           crop=(0.0, 1.0, 0.0, 0.8), depth=0.5, lift=0.3)


def background(coll, prefix, seed, n=6, avoid=(), oval=(6.2, 4.8)):
    """A faint low-relief layer on the wall: thin curling vines with flat laurel leaves,
    behind everything else (the depth that makes the reference read rich)."""
    rnd = random.Random(seed)
    made = tries = 0
    while made < n and tries < 200:
        tries += 1
        x, y = rnd.uniform(-oval[0], oval[0]), rnd.uniform(-oval[1], oval[1])
        if not _ok((x, y), (oval[0] - 1.2, oval[1] - 1.0), avoid):
            continue
        a, length = rnd.uniform(0, 2 * math.pi), rnd.uniform(2.4, 3.8)
        bend = rnd.choice((-1, 1)) * math.radians(rnd.uniform(25, 55))
        pts, p = [(x, y, 0.03)], (x, y)
        for s in range(4):
            a += bend / 4
            p = (p[0] + math.cos(a) * length / 4, p[1] + math.sin(a) * length / 4)
            pts.append((p[0], p[1], 0.03))
        pad = [(b[0] - 1.0, b[1] + 1.0, b[2] - 1.0, b[3] + 1.0) for b in avoid]
        if not all(_ok(q[:2], oval, pad) for q in pts):
            continue
        objs = rl.leafy_branch(f"{prefix}{made}", pts, 0.02, 0.012, LOW_LEAF, every=0.22, start=0.2,
                        spread=45, size=(1.15, 0.85), seed=rnd.randint(0, 9999), coll=coll,
                        opposite=False)
        for o in objs:
            o.scale.z = 0.4
        made += 1


def roots(coll, name, base, r, angles, length=1.4):
    """Root flares spreading from a trunk foot at base (x, y, z) along angles (deg)."""
    for i, ang in enumerate(angles):
        a = math.radians(ang)
        l = length * (0.75 + 0.25 * (i % 2))
        pts = [base, (base[0] + math.cos(a) * l * 0.5, base[1] + math.sin(a) * l * 0.5 - 0.1,
                      base[2] * 0.7),
               (base[0] + math.cos(a) * l, base[1] + math.sin(a) * l - 0.25, base[2] * 0.4)]
        rl.stem(f"{name}_root{i}_stem", pts, r * 0.55, r * 0.12, coll=coll, res=24)


def acorn_cluster(coll, name, at, ang=-90, n=3, size=0.27):
    """n acorns on short stalks from one point, fanned around ang."""
    for i in range(n):
        aa = ang + (i - (n - 1) / 2) * 32
        d = (math.cos(math.radians(aa)), math.sin(math.radians(aa)))
        c = (at[0] + d[0] * size * 2.6, at[1] + d[1] * size * 2.6, at[2] + 0.05 * i)
        rl.acorn(f"{name}_{i}", c, aa, size=size, coll=coll)


def big_leaf(coll, name, base, ang, size=3.0, z=0.3, flip=False, stalk=True):
    """A large oak leaf as a second-tier form (10-18 % of the tile width)."""
    return oak_leaf(coll, name, base, ang, size=size, z=z, flip=flip, stalk=stalk)


WREATH_LEAF = dict(LAUREL_LEAF, width=0.32, thick=0.1, fold=0.25, curl=0.08)
# left branch of the scanned wreath's U silhouette (tile space, before the tile's own shift):
# crosses its twin at (0, -3.05), flares out to x -4, tips in at the top
WREATH_PATH = [(1.2, -4.2), (0.5, -3.5), (0.0, -3.05), (-1.0, -2.6), (-2.4, -1.7), (-3.4, -0.3),
               (-4.0, 1.2), (-4.05, 2.7), (-3.65, 3.9), (-2.9, 4.75)]


def laurel_wreath(coll, name, z=0.38):
    """Two laurel branches crossing at the bottom and rising in a U: a clean procedural
    wreath in the scanned wreath's shape (the scan had torn double leaf rims)."""
    for side in (1, -1):
        pts = [(side * x, y, z + (0.07 * side if y < -2.5 else 0.0))
               for x, y in WREATH_PATH]
        rl.leafy_branch(f"{name}{'lr'[side < 0]}", pts, 0.15, 0.045, WREATH_LEAF, every=0.085,
                        start=0.2, opposite=True, spread=48, size=(1.9, 1.2),
                        seed=11 if side > 0 else 12, coll=coll)
