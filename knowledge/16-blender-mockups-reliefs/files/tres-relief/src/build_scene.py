"""Assemble the relief scene "owl": Athena's owl on a branch with magnolia, oak, peony, laurel.

blender -b --factory-startup -P build_scene.py -- OUT.blend [--only name,name]
Scene: 16 x 12 units (x -8..8, y -6..6), relief towards +Z.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).parent))
import importer  # noqa: E402
import relief_lib as rl  # noqa: E402
from scene_common import finish, new_scene  # noqa: E402

M = Path(__file__).parent.parent / "models"
RELIEF_H = 1.30   # 8.1% of the scene width

# name: file, import rotation, crop box in fitted 0..1 coords (x0, x1, y0, y1),
#       placement: centre, height or width, depth, lift, extra z-rotation (deg), flip
MAG = dict(f="magnolia_denudata/scene.gltf", rot=(-90, 0, 0), clean=0.0025, smooth=6,
           thicken=0.012)
KOB = dict(f="magnolia_kobus/scene.gltf", rot=(0, 0, 0), clean=0.0025, smooth=8, thicken=0.012)
import os  # noqa: E402
OWL_POSES = {  # variant -> (import rotation, mirror)
    "a": ((-90, 55, 0), False),
    "b": ((-90, -40, 0), False),
    "c": ((-90, 55, 0), True),
}
OWL_ROT, OWL_FLIP = OWL_POSES[os.environ.get("OWL", "a")]
OAK = dict(f="oak_leaf/scene.gltf", rot=(0, 0, 0))
KOB_A = dict(KOB, crop=(0.6, 1.0, 0.0, 0.5))      # single open flower
KOB_B = dict(KOB, crop=(0.4, 0.75, 0.55, 1.0))    # flower with bud
PARTS = {
    "owl": dict(f="owl_sculpt/scene.gltf", rot=OWL_ROT, largest=1, flip=OWL_FLIP,
                at=(-0.2, -0.47), height=7.5, depth=RELIEF_H, lift=0.0, gamma=0.85),
    "magnolia": dict(MAG, at=(-4.0, -2.2), width=4.3, depth=0.9, lift=0.32, spin=10),
    "magnolia_r": dict(MAG, at=(4.05, -0.3), width=3.3, depth=0.8, lift=0.3, spin=-25,
                       flip=True),
    "kobus2": dict(KOB_B, at=(-5.3, 1.15), width=1.4, depth=0.45, lift=0.26, spin=-35),
    "kobus1": dict(KOB_A, at=(-3.9, -5.1), width=1.5, depth=0.5, lift=0.3, spin=15),
    "kobus3": dict(KOB_A, at=(2.45, 4.75), width=1.0, depth=0.4, lift=0.22, spin=200),
    "kobus4": dict(KOB_B, at=(6.15, -3.65), width=1.25, depth=0.42, lift=0.28, spin=-70),
    "kobus5": dict(KOB_A, at=(-1.25, -5.65), width=1.2, depth=0.42, lift=0.28, spin=-40),
    "oak1": dict(OAK, at=(6.2, -0.75), height=1.7, depth=0.3, lift=0.32, spin=-105),
    "oak3": dict(OAK, at=(5.05, -4.05), height=1.6, depth=0.3, lift=0.3, spin=-160, flip=True),
    "oak4": dict(OAK, at=(4.2, 2.15), height=1.45, depth=0.25, lift=0.24, spin=60),
    "oak2": dict(OAK, at=(3.75, -5.2), height=1.8, depth=0.33, lift=0.3, spin=-140, flip=True),
    "oak5": dict(OAK, at=(-6.3, -2.1), height=1.6, depth=0.3, lift=0.3, spin=110, flip=True),
    "oak6": dict(OAK, at=(-6.3, 0.55), height=1.25, depth=0.25, lift=0.26, spin=40),
    "oak8": dict(OAK, at=(-5.05, -4.4), height=1.5, depth=0.3, lift=0.3, spin=155, flip=True),
    "oak11": dict(OAK, at=(2.85, -2.45), height=1.45, depth=0.3, lift=0.4, spin=20),
    "kobus6": dict(KOB_B, at=(-2.75, -3.3), width=1.1, depth=0.4, lift=0.32, spin=10),
    "peony": dict(f="peony/scene.gltf", rot=(0, 0, 0), crop=(0.4, 1.0, 0.45, 1.0),
                  zcut=0.35, clean=0.004, smooth=10, at=(1.55, -5.25), width=2.9, depth=0.8,
                  lift=0.25),
}

# procedural extras: smooth stems + laurel sprig crossing the top edge
DECIMATE_TO = 220_000


def crop(obj, box, keep=()):
    """Keep vertices inside a box given in bbox fractions (x0, x1, y0, y1).
    keep: extra boxes (same fractions) that survive the crop, e.g. a paw that stands
    lower than the rest of a plinth cut."""
    lo, hi = importer.bounds(obj.data)
    def frac(b):
        return (lo.x + b[0] * (hi.x - lo.x), lo.x + b[1] * (hi.x - lo.x),
                lo.y + b[2] * (hi.y - lo.y), lo.y + b[3] * (hi.y - lo.y))
    boxes = [frac(box)] + [frac(b) for b in keep]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    dead = [v for v in bm.verts
            if not any(b[0] <= v.co.x <= b[1] and b[2] <= v.co.y <= b[3] for b in boxes)]
    bmesh.ops.delete(bm, geom=dead, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()


def zcut(obj, share):
    """Drop the back `share` of the depth (e.g. a pedestal behind flower heads)."""
    lo, hi = importer.bounds(obj.data)
    z0 = lo.z + share * (hi.z - lo.z)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < z0], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()


def erase(obj, box):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    dead = [v for v in bm.verts if box[0] <= v.co.x <= box[1] and box[2] <= v.co.y <= box[3]]
    bmesh.ops.delete(bm, geom=dead, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()


def smooth_box(obj, box, iters=20, factor=0.5):
    """Laplacian-smooth only the vertices inside an xy box (seams, ridges from the scan)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    sel = [v for v in bm.verts if box[0] <= v.co.x <= box[1] and box[2] <= v.co.y <= box[3]]
    for _ in range(iters):
        bmesh.ops.smooth_vert(bm, verts=sel, factor=factor,
                              use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(obj.data)
    bm.free()


def decimate(obj, coll, target):
    n = len(obj.data.vertices)
    if n <= target:
        return
    mod = obj.modifiers.new("dec", "DECIMATE")
    mod.ratio = target / n
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier="dec")


def spin(obj, deg, about):
    if not deg:
        return
    from mathutils import Matrix
    m = (Matrix.Translation((about[0], about[1], 0)) @ Matrix.Rotation(math.radians(deg), 4, "Z")
         @ Matrix.Translation((-about[0], -about[1], 0)))
    obj.data.transform(m)


def build_part(name, p, coll):
    obj = importer.load_part(M / p["f"], name, rot=p["rot"])
    coll.objects.link(obj)
    if "largest" in p:
        importer.keep_largest(obj, p["largest"])
    if "crop" in p:
        crop(obj, p["crop"], p.get("crop_keep", ()))
    if "zcut" in p:
        zcut(obj, p["zcut"])
    if "clean" in p:
        importer.clean(obj, voxel_share=p["clean"], smooth_iter=p.get("smooth", 8),
                       thicken=p.get("thicken", 0.0))
    decimate(obj, coll, DECIMATE_TO)
    importer.keep_largest(obj, min_share=0.12)   # crumbs left by crops
    importer.to_relief(obj, p["at"], height=p.get("height"), width=p.get("width"),
                       depth=p["depth"], cut=p.get("cut", 0.5), gamma=p.get("gamma", 0.9),
                       lift=p["lift"], flip_x=p.get("flip", False))
    spin(obj, p.get("spin", 0), p["at"])
    importer.clip_below_wall(obj)
    if p.get("islands"):          # bits that only hung on below the wall (a buried serpent)
        importer.keep_largest(obj, min_share=p["islands"])
    for box in p.get("erase", ()):    # scene-space (x0, x1, y0, y1): cut a stray limb
        erase(obj, box)
    if p.get("erase"):
        importer.keep_largest(obj, min_share=0.12)   # crumbs left by the cut
    lo, hi = importer.bounds(obj.data)
    print(f"[scene] {name}: x {lo.x:.2f}..{hi.x:.2f} y {lo.y:.2f}..{hi.y:.2f} "
          f"z {lo.z:.2f}..{hi.z:.2f} verts {len(obj.data.vertices)}")
    return obj


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = Path(argv[0])
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else None
    mod = __import__(f"scene_{os.environ['SCENE']}") if os.environ.get("SCENE") else None
    parts = mod.PARTS if mod else PARTS
    scene, coll, root = new_scene(relief_h=mod.RELIEF_H if mod else RELIEF_H)
    for name, p in parts.items():
        if only and name not in only:
            continue
        build_part(name, p, coll)
    if not only or "extras" in only:
        (mod.extras if mod else extras)(coll)
    finish(coll, root, out)


def extras(coll):
    """One living branch: enters at the bottom, runs under the owl's feet and closes the
    oval up the right side; a fork closes it up the left. Small twigs carry leaves/flowers."""
    rl.stem("main_stem", [(-3.1, -6.9, 0.32), (-2.6, -5.6, 0.42), (-1.7, -4.55, 0.42),
                          (-0.2, -4.05, 0.36), (1.6, -3.95, 0.4), (3.3, -3.55, 0.46),
                          (4.7, -2.75, 0.42), (5.6, -1.5, 0.36), (5.95, -0.1, 0.3),
                          (5.6, 1.15, 0.25), (4.9, 1.8, 0.2)], 0.52, 0.08, coll=coll,
            res=40, knots=0.1)
    rl.stem("fork_stem", [(-1.8, -4.5, 0.42), (-3.0, -4.15, 0.45), (-4.4, -3.55, 0.4),
                          (-5.5, -2.5, 0.34), (-6.05, -1.1, 0.28), (-5.85, 0.25, 0.23),
                          (-5.3, 0.95, 0.19)], 0.36, 0.07, coll=coll, res=40, knots=0.1)
    twigs = {
        "oak2": [(3.2, -3.65, 0.44), (3.45, -4.3, 0.38), (3.6, -4.75, 0.32)],
        "kobus1": [(-2.45, -5.35, 0.4), (-3.1, -5.25, 0.36), (-3.6, -5.1, 0.32)],
        "kobus5": [(-1.95, -4.9, 0.4), (-1.6, -5.3, 0.34), (-1.35, -5.5, 0.3)],
        "kobus4": [(5.1, -2.35, 0.4), (5.6, -2.9, 0.35), (6.0, -3.45, 0.3)],
        "magnolia_r": [(5.55, -1.6, 0.36), (5.1, -1.2, 0.34), (4.65, -0.85, 0.32)],
        "oak6": [(-5.95, 0.0, 0.24), (-6.15, 0.3, 0.22)],
        "oak11": [(2.55, -3.6, 0.42), (2.7, -3.25, 0.4)],
        "oak8": [(-4.6, -3.5, 0.38), (-4.8, -3.9, 0.34), (-4.9, -4.1, 0.32)],
        "top": [(3.05, 6.9, 0.2), (2.95, 6.0, 0.23), (2.7, 5.3, 0.24)],
    }
    for name, pts in twigs.items():
        rl.stem(f"twig_{name}_stem", pts, 0.14 if name != "top" else 0.09, 0.05, coll=coll)
    rl.stem("stub_stem", [(1.0, -3.75, 0.42), (1.3, -3.1, 0.42)], 0.17, 0.11, coll=coll)


if __name__ == "__main__":
    main()
