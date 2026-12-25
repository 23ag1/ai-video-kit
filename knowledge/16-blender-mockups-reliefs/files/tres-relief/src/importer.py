"""Import a third-party model and turn it into a relief part.

Every imported part becomes ONE mesh object, cleaned of materials/textures,
oriented by a user rotation so its "front" faces +Z, fitted to a target
width/height in scene units, depth-squashed and cut at the wall.
"""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


def import_any(path):
    path = Path(path)
    before = set(bpy.data.objects)
    ext = path.suffix.lower()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(path))
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=str(path))
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    elif ext == ".stl":
        bpy.ops.wm.stl_import(filepath=str(path))
    elif ext == ".ply":
        bpy.ops.wm.ply_import(filepath=str(path))
    elif ext == ".blend":
        with bpy.data.libraries.load(str(path)) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o:
                bpy.context.scene.collection.objects.link(o)
    else:
        raise SystemExit(f"unsupported: {path}")
    new = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in new if o.type == "MESH"]
    if not meshes:
        raise SystemExit(f"no mesh in {path}")
    return meshes, new


def join_world(meshes, name):
    """Bake world transforms into one mesh object (no parents, no materials)."""
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for o in meshes:
        if len(o.data.vertices) <= 64:      # stray helper cubes / markers in the files
            continue
        me = o.evaluated_get(dg).to_mesh()
        me.transform(o.matrix_world)
        bm.from_mesh(me)
        o.evaluated_get(dg).to_mesh_clear()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.clear()
    # imported custom normals go stale once we squash depth: drop them
    for attr in ("custom_normal", "sharp_face", "sharp_edge"):
        a = me.attributes.get(attr)
        if a:
            me.attributes.remove(a)
    obj = bpy.data.objects.new(name, me)
    return obj


def load_part(path, name, rot=(0, 0, 0), keep=None):
    """Import file -> single clean mesh object (not linked to a collection yet).

    keep: optional predicate on object name to filter sub-meshes (e.g. drop a pedestal).
    """
    meshes, new = import_any(path)
    if keep:
        meshes = [m for m in meshes if keep(m.name)]
    obj = join_world(meshes, name)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    obj.data.transform(Euler([math.radians(a) for a in rot]).to_matrix().to_4x4())
    return obj


def bounds(me):
    co = [v.co for v in me.vertices]
    lo = Vector((min(c.x for c in co), min(c.y for c in co), min(c.z for c in co)))
    hi = Vector((max(c.x for c in co), max(c.y for c in co), max(c.z for c in co)))
    return lo, hi


def to_relief(obj, center, height=None, width=None, depth=0.9, cut=0.5, gamma=1.0,
              lift=0.0, flip_x=False):
    """Fit the part and squash it into a relief.

    center: (x, y) of the bbox centre in the scene; height/width: target size
    (one of them). cut: share of the depth (from the back) sunk into the wall.
    depth: resulting max height above the wall (units). gamma < 1 lifts the
    shallow parts (keeps more modelling on the near surface).
    """
    me = obj.data
    if flip_x:
        me.transform(Matrix.Diagonal((-1, 1, 1, 1)))
        me.flip_normals()
    lo, hi = bounds(me)
    size = hi - lo
    s = height / size.y if height else width / size.x
    zc = lo.z + cut * size.z
    span = hi.z - zc
    for v in me.vertices:
        x = (v.co.x - (lo.x + hi.x) / 2) * s + center[0]
        y = (v.co.y - (lo.y + hi.y) / 2) * s + center[1]
        t = (v.co.z - zc) / span          # 0 at the wall, 1 at the front
        if t > 0:
            z = depth * t ** gamma
        else:
            z = depth * t * 0.3            # the back half dives into the wall
        v.co = (x, y, z + lift)
    me.update()
    return obj


def clip_below_wall(obj, z0=-0.02):
    """Delete geometry fully behind the wall to keep files light."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    dead = [f for f in bm.faces if all(v.co.z < z0 for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = True


def clean(obj, voxel_share=0.004, smooth_iter=8, smooth_factor=0.6, thicken=0.0):
    """Close scan holes and calm noise: voxel remesh + smooth (in model space)."""
    lo, hi = bounds(obj.data)
    diag = (hi - lo).length
    if not obj.users_collection:
        bpy.context.scene.collection.objects.link(obj)
    mods = []
    if thicken:
        so = obj.modifiers.new("so", "SOLIDIFY")
        so.thickness, so.offset = diag * thicken, 0.0
        mods.append("so")
    rm = obj.modifiers.new("rm", "REMESH")
    rm.mode, rm.voxel_size = "VOXEL", diag * voxel_share
    rm.use_smooth_shade = True
    sm = obj.modifiers.new("sm", "SMOOTH")
    sm.factor, sm.iterations = smooth_factor, smooth_iter
    bpy.context.view_layer.objects.active = obj
    for s in bpy.context.selected_objects:
        s.select_set(False)
    obj.select_set(True)
    for m in mods + ["rm", "sm"]:
        bpy.ops.object.modifier_apply(modifier=m)


def keep_largest(obj, n=1, min_share=0.0):
    """Keep the n largest loose parts (by face count); with min_share keep every part
    of at least that share of the largest one instead."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    seen, parts = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, part = [f], []
        while stack:
            g = stack.pop()
            if g.index in seen:
                continue
            seen.add(g.index)
            part.append(g)
            for e in g.edges:
                stack.extend(h for h in e.link_faces if h.index not in seen)
        parts.append(part)
    parts.sort(key=len, reverse=True)
    if min_share and parts:
        n = sum(1 for part in parts if len(part) >= min_share * len(parts[0]))
    dead = [f for part in parts[n:] for f in part]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
