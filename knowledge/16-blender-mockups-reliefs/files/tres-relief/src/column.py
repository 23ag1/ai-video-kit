"""All six vignettes in one column, so elements and cast shadows cross the seams exactly.

Tile i (ORDER[i]) is centred at y = -TILE_H * i; each tile is a scene module vig_<name>.py
(PARTS + extras, coordinates local to its tile, x -8..8, y -6..6). The wall wraps: linked
copies of the last tile sit above the first one and of the first below the last.

blender -b --factory-startup -P src/column.py -- OUT.blend [--only eagle,owl]
then: blender -b OUT.blend -P src/bake.py -- --out DIR --tile i
"""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
from build_scene import build_part          # noqa: E402
from scene_common import H, W, finish, new_scene   # noqa: E402

ORDER = ["eagle", "owl", "lion", "crane", "dove", "dog"]
RELIEF_H = 1.30


def build_tile(name, i, coll, root):
    mod = __import__(f"vig_{name}")
    sub = bpy.data.collections.new(f"T_{name}")
    coll.children.link(sub)
    for pname, p in mod.PARTS.items():
        build_part(pname, p, sub)
    mod.extras(sub)
    finish(sub, root)
    gnarl = bpy.data.textures.get("gnarl") or bpy.data.textures.new("gnarl", "CLOUDS")
    gnarl.noise_scale = 0.55
    for o in sub.objects:     # thick trunks get a coarser, knotty bark on top
        if o.name.startswith("trunk") and o.name.count("_") == 1 and o.name.endswith("_stem"):
            d = o.modifiers.new("gnarl", "DISPLACE")
            d.texture, d.strength, d.mid_level = gnarl, 0.14, 0.5
    for o in list(sub.objects):
        o.name = f"{name}.{o.name}"          # later tiles reuse names like "tree"
        o.location.y -= H * i
    print(f"[column] {name}: tile {i}, {len(sub.objects)} objects")
    return sub


def wrap_copy(sub, dy, coll, root):
    """Linked copies (shared mesh) of a tile, shifted by dy, for the seam across the wrap."""
    dup = bpy.data.collections.new(sub.name + "_wrap")
    coll.children.link(dup)
    for o in sub.objects:
        c = o.copy()
        c.location.y += dy
        dup.objects.link(c)
        c.parent = root


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    out = Path(argv[0])
    only = argv[argv.index("--only") + 1].split(",") if "--only" in argv else ORDER
    scene, coll, root = new_scene(relief_h=RELIEF_H)
    wall = bpy.data.objects["WALL"]
    n = len(ORDER)
    wall.scale = (W * 1.6, H * (n + 3), 1)
    wall.location.y = -H * (n - 1) / 2
    subs = {name: build_tile(name, i, coll, root) for i, name in enumerate(ORDER)
            if name in only}
    if ORDER[0] in subs and ORDER[-1] in subs:
        wrap_copy(subs[ORDER[-1]], H * n, coll, root)    # dog above eagle
        wrap_copy(subs[ORDER[0]], -H * n, coll, root)    # eagle below dog
    scene["tiles"] = ",".join(ORDER)
    bpy.ops.wm.save_as_mainfile(filepath=str(out))


main()
