"""Put leaves on a scanned tree automatically: pick twig tips spread over a region of the
crown (farthest-point sampling) and attach an oak leaf at each, pointing away from a centre.
"""
import math
import random

from mathutils import Vector


def _inside(co, box):
    return box[0] <= co.x <= box[1] and box[2] <= co.y <= box[3]


def crown_points(obj, region, n, seed=1, min_z=0.15, sample=6000, avoid=()):
    """n well-spread vertices of obj inside region (x0, x1, y0, y1), z above min_z,
    outside every `avoid` box."""
    vs = [v.co.copy() for v in obj.data.vertices
          if _inside(v.co, region) and v.co.z >= min_z
          and not any(_inside(v.co, b) for b in avoid)]
    if not vs:
        return []
    rnd = random.Random(seed)
    vs = rnd.sample(vs, min(sample, len(vs)))
    picked = [max(vs, key=lambda v: v.y)]
    dist = [(v - picked[0]).length for v in vs]
    while len(picked) < n:
        i = max(range(len(vs)), key=dist.__getitem__)
        picked.append(vs[i])
        dist = [min(d, (v - vs[i]).length) for d, v in zip(dist, vs)]
    return picked


def leaves(build_part, coll, obj, region, n, centre, size=(1.4, 2.0), seed=1,
           prefix="leaf", leaf=None, lift=0.06, avoid=()):
    """Oak leaves at crown points of obj, each pointing away from centre (x, y)."""
    leaf = leaf or dict(f="oak_leaf/scene.gltf", rot=(0, 0, 0))
    rnd = random.Random(seed)
    for i, p in enumerate(crown_points(obj, region, n, seed=seed, avoid=avoid)):
        ang = math.atan2(p.y - centre[1], p.x - centre[0]) + rnd.uniform(-0.45, 0.45)
        h = rnd.uniform(*size)
        d = Vector((math.cos(ang), math.sin(ang)))
        at = (p.x + d.x * h * 0.45, p.y + d.y * h * 0.45)
        build_part(f"{prefix}{i}", dict(leaf, at=at, height=h, depth=0.3, lift=p.z + lift,
                                        spin=math.degrees(ang) - 90, flip=bool(i % 2)), coll)


def boughs(coll, stems, leaf_region, n_leaves, centre, avoid=(), n_acorns=6, seed=7,
           size=(0.9, 1.3)):
    """Procedural oak boughs: stems {name: (points, r0, r1)}, oak leaves on their twig ends,
    acorns among them. Thick stems (r0 > 0.3) get knots."""
    import bpy
    import relief_lib as rl
    from build_scene import build_part
    meshes = []
    for name, (pts, r0, r1) in stems.items():
        knots = 0.12 if r0 > 0.3 else 0.0
        obj = rl.stem(f"{name}_stem", pts, r0, r1, coll=coll, res=40 if knots else 24,
                      knots=knots)
        meshes.append(_mesh_of(obj))
    joined = _join(meshes)
    leaves(build_part, coll, joined, leaf_region, n_leaves, centre=centre, size=size,
           seed=seed, avoid=avoid)
    for i, p in enumerate(crown_points(joined, leaf_region, n_acorns, seed=seed + 14,
                                       avoid=avoid)):
        rl.acorn(f"acorn{i}", (p.x, p.y - 0.3, p.z + 0.12), -90 + (i % 3 - 1) * 25,
                 size=0.21, coll=coll)
    bpy.data.objects.remove(joined)


def _mesh_of(obj):
    """Evaluated mesh of a curve object (not linked anywhere)."""
    import bpy
    dg = bpy.context.evaluated_depsgraph_get()
    return bpy.data.meshes.new_from_object(obj.evaluated_get(dg))


def _join(meshes):
    import bmesh
    import bpy
    bm = bmesh.new()
    for me in meshes:
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new("stems_tmp")
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new("stems_tmp", me)


ANIMALS = {"owl", "lion", "eagle", "crane", "dove", "dog"}


def _occupied_points(coll, step=3, skip=()):
    """xy of (a sample of) every evaluated vertex in the collection, objects in skip left out."""
    import bpy
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in coll.objects:
        if o.type not in {"MESH", "CURVE"} or o.name in skip:
            continue
        eo = o.evaluated_get(dg)
        me = eo.to_mesh()
        n = len(me.vertices)
        if n:
            co = np.empty(n * 3, np.float32)
            me.vertices.foreach_get("co", co)
            co = co.reshape(-1, 3)[::max(1, n // 4000 if n > 4000 else step)]
            mw = np.array(eo.matrix_world, np.float32)
            pts.append(co[:, :2] @ mw[:2, :2].T + mw[:2, 3])
        eo.to_mesh_clear()
    return np.concatenate(pts) if pts else np.zeros((0, 2), np.float32)


def oak_sprig(build_part, coll, name, base, tip, rnd):
    """A thin twig from `base` (on the mass) to `tip` (in the gap) with two oak leaves."""
    import relief_lib as rl
    bx, by = base
    tx, ty = tip
    mx, my = (bx + tx) / 2 + (ty - by) * 0.15, (by + ty) / 2 - (tx - bx) * 0.15
    rl.stem(f"{name}_stem", [(bx, by, 0.3), (mx, my, 0.27), (tx, ty, 0.25)], 0.07, 0.03,
            coll=coll)
    ang = math.atan2(ty - by, tx - bx)
    leaf = dict(f="oak_leaf/scene.gltf", rot=(0, 0, 0))
    for k, (frac, off, h) in enumerate(((1.0, 0.0, 1.15), (0.6, 0.75, 0.85))):
        a = ang + off * (1 if rnd.random() < 0.5 else -1)
        px, py = bx + (tx - bx) * frac, by + (ty - by) * frac
        build_part(f"{name}_lf{k}", dict(leaf, at=(px + math.cos(a) * h * 0.45,
                                                   py + math.sin(a) * h * 0.45),
                                         height=h, depth=0.28, lift=0.3,
                                         spin=math.degrees(a) - 90, flip=bool(k)), coll)


def fill_gaps(coll, max_n=10, min_gap=1.0, reach=1.8, seed=5, sprig=None,
              bounds=(-7.4, 7.4, -5.6, 5.7), cell=0.25):
    """Grow small sprigs into the emptiest spots of the panel: each starts on the nearest
    existing mass (or `reach` away from the gap when that mass is far) and ends in the gap."""
    import numpy as np
    from build_scene import build_part
    rnd = random.Random(seed)
    sprig = sprig or (lambda c, name, b, t, r: oak_sprig(build_part, c, name, b, t, r))
    occ = _occupied_points(coll)
    plants = _occupied_points(coll, skip=ANIMALS)   # sprigs never grow out of an animal
    xs = np.arange(bounds[0], bounds[1], cell) + cell / 2
    ys = np.arange(bounds[2], bounds[3], cell) + cell / 2
    grid = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2)
    # thin the occupied cloud to one point per cell
    def cells(pts):
        keys = np.unique(np.floor(pts / cell).astype(np.int32), axis=0)
        return (keys + 0.5) * cell

    def dists(mass):
        return np.sqrt(((grid[:, None, :] - mass[None, :, :]) ** 2).sum(-1))

    gap = dists(cells(occ)).min(1)
    mass = cells(plants)
    near = dists(mass).argmin(1)
    placed = 0
    for i in range(max_n):
        j = int(gap.argmax())
        if gap[j] < min_gap:
            break
        tip = grid[j]
        base = mass[near[j]]
        d = base - tip
        length = float(np.hypot(*d))
        if length > reach:
            base = tip + d / length * reach
        sprig(coll, f"gap{i}", tuple(map(float, base)), tuple(map(float, tip)), rnd)
        placed += 1
        # the sprig now fills its surroundings
        for p in (tip, (tip + base) / 2, base):
            gap = np.minimum(gap, np.hypot(*(grid - p).T))
    print(f"[gaps] {placed} sprigs")
