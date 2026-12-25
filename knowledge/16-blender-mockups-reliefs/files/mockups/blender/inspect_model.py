"""Inspect a downloaded model before rendering it.

    blender --background --python blender/inspect_model.py -- \
        --model models/mbp14.glb --device mbp14

Prints every mesh with its size and, for each one, why it did or did not look
like a screen. Run this first on any new model: it is how you find the name to
pass to --screen and the names to pass to --lid.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np  # noqa: E402

import devices  # noqa: E402
import mockup_kit as kit  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="inspect_model.py")
    parser.add_argument("--model", required=True)
    parser.add_argument("--device", required=True, choices=sorted(devices.DEVICES))
    args = parser.parse_args(argv)

    spec = devices.get(args.device)
    kit.reset_scene()
    imported = kit.import_model(args.model)
    root = kit.find_root(imported)
    factor = kit.normalize_scale(root, imported, spec["longest_mm"])
    kit.drop_to_floor(root, imported)

    verts = kit.world_vertices(imported)
    size = (verts.max(axis=0) - verts.min(axis=0)) * 1000
    print("\n%s" % os.path.basename(args.model))
    print("  target %s: %.1f x %.1f x %.1f mm" % ((spec["label"],) + spec["size_mm"]))
    print("  after uniform scale x%.5f: %.1f x %.1f x %.1f mm"
          % (factor, size[0], size[1], size[2]))
    print("  screen resolution %d x %d (aspect %.4f)"
          % (spec["screen_px"][0], spec["screen_px"][1], spec["screen_aspect"]))
    print("  expected display %.1f x %.1f mm, diagonal %.1f mm"
          % (spec["screen_mm"][0], spec["screen_mm"][1], spec["screen_diagonal_mm"]))

    meshes = [o for o in imported if o.type == "MESH"]
    print("\n%d meshes (in-plane size, so a tilted lid still measures true):"
          % len(meshes))
    print("  %-22s %18s %9s %7s  %s"
          % ("name", "plane w x h mm", "diag mm", "score", "note"))
    rows = []
    for obj in meshes:
        candidate = kit.score_screen_candidate(obj, spec["screen_aspect"],
                                               spec["screen_diagonal_mm"])
        rows.append((candidate["score"] if candidate else -1.0, obj.name, candidate))

    for score, name, candidate in sorted(rows, key=lambda r: -r[0])[:18]:
        if candidate:
            width, height = candidate["in_plane_mm"]
            note = "aspect %.4f" % (height / width)
            print("  %-22s %8.1f x %7.1f %9.1f %7.2f  %s"
                  % (name[:22], width, height, candidate["diagonal_mm"], score, note))
        else:
            print("  %-22s %8s   %7s %9s %7s  not planar enough"
                  % (name[:22], "-", "-", "-", "-"))

    chosen = kit.find_screen(imported, spec)
    print("\n  -> screen guess: --screen '%s'  (%.1f x %.1f mm, diag %.1f)"
          % (chosen["object"].name, chosen["in_plane_mm"][0],
             chosen["in_plane_mm"][1], chosen["diagonal_mm"]))
    best = (chosen["score"], chosen["object"].name)
    if True:
        print("     verify with: --mask, then tools/verify_rect.py")
    if spec["hinged"]:
        print("     for the lid, pass the meshes above the hinge as "
              "--lid 'name1,name2'")
    print()


if __name__ == "__main__":
    main()
