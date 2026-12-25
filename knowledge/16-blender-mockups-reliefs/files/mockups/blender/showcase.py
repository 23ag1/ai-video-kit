"""Render all three devices in one three-quarter shot.

    blender --background --python blender/showcase.py -- \
        --model-mbp14 models/mbp14.glb --model-iphone17pm models/iphone17.glb \
        --model-ipadpro13 models/ipad13.glb --out out/showcase.png

Layout is MacBook left and near with its lid open, iPad further back on the
right, iPhone in front on the right so it overlaps the iPad. Every position is
a flag, because the right composition depends on the actual models.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import devices  # noqa: E402
import mockup_kit as kit  # noqa: E402

# x, y in metres on the floor; yaw about Z; lean backwards; standing or flat.
LAYOUT = {
    "mbp14": {"x": -0.19, "y": -0.03, "yaw": 14.0, "lean": 0.0, "stand": False},
    "ipadpro13": {"x": 0.21, "y": 0.26, "yaw": -12.0, "lean": 10.0, "stand": True},
    "iphone17pm": {"x": 0.11, "y": -0.11, "yaw": 12.0, "lean": 6.0, "stand": True},
}


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="showcase.py")
    for key in LAYOUT:
        parser.add_argument("--model-%s" % key, dest="model_%s" % key,
                            help="Model for %s. Omit for a proxy." % key)
        parser.add_argument("--screen-%s" % key, dest="screen_%s" % key,
                            help="Screen mesh name for %s." % key)
        parser.add_argument("--shot-%s" % key, dest="shot_%s" % key,
                            help="Screen image for %s." % key)
        parser.add_argument("--pos-%s" % key, dest="pos_%s" % key, type=float, nargs=2,
                            metavar=("X", "Y"), help="Floor position for %s." % key)
        parser.add_argument("--yaw-%s" % key, dest="yaw_%s" % key, type=float)
    parser.add_argument("--lid-angle", type=float, default=105.0)
    parser.add_argument("--azimuth", type=float, default=18.0,
                        help="Camera bearing; 0 is dead ahead, positive swings right.")
    parser.add_argument("--elevation", type=float, default=14.0)
    parser.add_argument("--focal", type=float, default=85.0)
    parser.add_argument("--resolution", type=int, nargs=2, metavar=("W", "H"),
                        default=(2400, 1500))
    parser.add_argument("--samples", type=int, default=256)
    parser.add_argument("--margin", type=float, default=1.14)
    parser.add_argument("--emission", type=float, default=1.0)
    parser.add_argument("--hdri")
    parser.add_argument("--polish", type=float, metavar="ROUGHNESS",
                        help="Clamp metal roughness so it reflects (try 0.2).")
    parser.add_argument("--env", type=float, default=1.0,
                        help="Scale the environment. Dark metal needs a dark room.")
    parser.add_argument("--metal", action="store_true",
                        help="Re-author each chassis as metal from its device spec.")
    parser.add_argument("--view-transform", default="Standard",
                        choices=("Standard", "AgX", "Filmic"))
    parser.add_argument("--no-shadow", action="store_true")
    parser.add_argument("--out", required=True)
    parser.add_argument("--save-blend")
    parser.add_argument("--no-render", action="store_true")
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    return parser.parse_args(argv)


def place(key, args, first):
    """Assemble one device and stand it where the layout says."""
    spec = devices.get(key)
    model = getattr(args, "model_%s" % key)
    if model and not os.path.isfile(model):
        raise SystemExit("Model not found: %s" % model)
    if not model:
        print("[showcase] %s: no model, using a proxy." % key)

    built = kit.assemble_device(
        spec, model=model, screen_name=getattr(args, "screen_%s" % key),
        screenshot=getattr(args, "shot_%s" % key), emission=args.emission,
        hinged=spec["hinged"], rest_angle=args.lid_angle,
        reset=first, studio=False, shadow=False,
    )
    layout = dict(LAYOUT[key])
    override = getattr(args, "pos_%s" % key)
    if override:
        layout["x"], layout["y"] = override
    if getattr(args, "yaw_%s" % key) is not None:
        layout["yaw"] = getattr(args, "yaw_%s" % key)

    if layout["stand"]:
        kit.stand_up(built["root"], built["objects"], built["normal"], built["up"],
                     built["right"], yaw_deg=layout["yaw"], lean_deg=layout["lean"])
    else:
        kit.face_camera_flat(built["root"], built["objects"], built["normal"],
                             extra_yaw_deg=layout["yaw"])
    kit.move_to(built["root"], built["objects"], layout["x"], layout["y"])

    built["spec"] = spec
    built["key"] = key
    print("[showcase] %-11s %-22s at (%+.2f, %+.2f) yaw %+.0f"
          % (key, built["screen"]["object"].name[:22], layout["x"], layout["y"],
             layout["yaw"]))
    return built


def main():
    args = parse_args(sys.argv)
    order = ["mbp14", "ipadpro13", "iphone17pm"]
    placed = [place(key, args, first=(index == 0)) for index, key in enumerate(order)]

    if args.metal:
        for built in placed:
            if built["spec"].get("body"):
                kit.apply_body_metal(built["objects"], built["spec"]["body"],
                                     skip=(built["screen"]["object"].name,))

    if args.polish:
        for built in placed:
            kit.polish_materials(built["objects"], args.polish)

    everything = [obj for built in placed for obj in built["objects"]]
    verts = kit.world_vertices(everything)
    target = verts.mean(axis=0)
    radius = float(np.linalg.norm(verts - target, axis=1).max())

    reference = placed[0]
    kit.build_studio(target, reference["normal"], reference["right"], reference["up"],
                     radius * 0.5, args.hdri, env_scale=args.env)
    if not args.no_shadow:
        kit.add_shadow_catcher(everything, radius)

    resolution = kit.configure_render(tuple(args.resolution), samples=args.samples,
                                      view_transform=args.view_transform)
    cam = kit.aim_camera(target, everything, azimuth_deg=args.azimuth,
                         elevation_deg=args.elevation, focal_mm=args.focal,
                         margin=args.margin)
    print("[showcase] Render %d x %d, azimuth %+.0f, elevation %+.0f."
          % (resolution[0], resolution[1], args.azimuth, args.elevation))

    bounds = kit.measure_ndc(cam, everything)
    if min(bounds[0], bounds[2]) < 0.0 or max(bounds[1], bounds[3]) > 1.0:
        print("[showcase] WARNING: a body is cut off by the frame edge "
              "(x %.3f..%.3f, y %.3f..%.3f). Raise --margin." % bounds)

    screens = {}
    for built in placed:
        moved = kit.refresh_screen(built["screen"]["object"], built["spec"])
        basis = kit.screen_basis(moved, built["objects"], built["spec"])
        rect = kit.screen_rect(basis[0], basis[2], basis[3], basis[4], basis[5],
                               cam, resolution)
        rect["screen_px"] = list(built["spec"]["screen_px"])
        rect["mesh"] = built["screen"]["object"].name
        screens[built["key"]] = rect

    json_path = os.path.splitext(args.out)[0] + ".screens.json"
    os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)
    kit.write_json(json_path, {"render_size": list(resolution), "devices": screens})
    for key, rect in screens.items():
        print("[showcase] %-11s -> %s" % (key, rect["overlay_hint"]))
    print("[showcase] Screen rects -> %s" % json_path)

    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
    if args.no_render:
        return

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    bpy.context.scene.render.filepath = os.path.abspath(args.out)
    bpy.ops.render.render(write_still=True)
    print("[showcase] Rendered %s" % args.out)


if __name__ == "__main__":
    main()
