"""Render a phone swinging left and right, as a PNG sequence.

    blender --background --python blender/orbit_phone.py -- \
        --model models/iphone17.glb --screenshot input/phone.png \
        --out out/phone_orbit --resolution 1200 1600

The device turns, not the camera: that is what makes the glass reflections and
the specular highlight travel across the body instead of sitting still.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

import devices  # noqa: E402
import mockup_kit as kit  # noqa: E402


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="orbit_phone.py")
    parser.add_argument("--device", default="iphone17pm", choices=sorted(devices.DEVICES))
    parser.add_argument("--model")
    parser.add_argument("--screen", help="Exact name of the screen mesh.")
    parser.add_argument("--screenshot")
    parser.add_argument("--emission", type=float, default=1.0)
    parser.add_argument("--frames", type=int, default=90)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--yaw-range", type=float, nargs=2, default=(-10.0, 10.0),
                        metavar=("MIN", "MAX"))
    parser.add_argument("--lean", type=float, default=0.0,
                        help="Backward tilt of the standing device, degrees.")
    parser.add_argument("--elevation", type=float, default=6.0)
    parser.add_argument("--focal", type=float, default=85.0)
    parser.add_argument("--resolution", type=int, nargs=2, metavar=("W", "H"),
                        default=(1200, 1600))
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--margin", type=float, default=1.16)
    parser.add_argument("--hdri")
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--env", type=float, default=1.0,
                        help="Scale the environment. Dark metal needs a dark room.")
    parser.add_argument("--view-transform", default="Standard",
                        choices=("Standard", "AgX", "Filmic"))
    parser.add_argument("--no-shadow", action="store_true")
    parser.add_argument("--out", required=True)
    parser.add_argument("--save-blend")
    parser.add_argument("--no-render", action="store_true")
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    return parser.parse_args(argv)


def rig_turntable(root, objects, name="PhoneTurntable"):
    """Parent the device to an Empty standing on the floor under its centroid."""
    centroid = kit.world_vertices(objects).mean(axis=0)
    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "PLAIN_AXES"
    bpy.context.scene.collection.objects.link(empty)
    empty.location = Vector((float(centroid[0]), float(centroid[1]), 0.0))
    matrix = root.matrix_world.copy()
    root.parent = empty
    root.matrix_world = matrix
    bpy.context.view_layer.update()
    return empty


def animate_swing(empty, yaw_min, yaw_max, frames):
    """Keyframe min -> max -> min, eased at both ends so the turn breathes.

    The closing keyframe sits at `frames`, one past the last rendered frame, so
    a looping video does not hold the same pose twice at the seam.
    """
    scene = bpy.context.scene
    scene.frame_start = 0
    scene.frame_end = frames - 1
    midpoint = frames // 2
    for frame, degrees in ((0, yaw_min), (midpoint, yaw_max), (frames, yaw_min)):
        empty.rotation_euler.z = np.radians(degrees)
        empty.keyframe_insert("rotation_euler", index=2, frame=frame)
    for fcurve in kit.action_fcurves(empty):
        for keyframe in fcurve.keyframe_points:
            keyframe.interpolation = "BEZIER"
            keyframe.handle_left_type = keyframe.handle_right_type = "AUTO_CLAMPED"
    return (0, midpoint, frames - 1)  # frames actually rendered, for fitting


def main():
    args = parse_args(sys.argv)
    spec = devices.get(args.device)
    if args.model and not os.path.isfile(args.model):
        raise SystemExit("Model not found: %s" % args.model)
    if not args.model:
        print("[orbit] No --model given, using a proxy %s." % spec["label"])

    built = kit.assemble_device(
        spec, model=args.model, screen_name=args.screen, screenshot=args.screenshot,
        emission=args.emission, hdri=args.hdri, shadow=not args.no_shadow,
        hinged=False, studio=False,
    )
    root, objects = built["root"], built["objects"]
    if args.metal and spec.get("body"):
        kit.apply_body_metal(objects, spec["body"],
                             skip=(built["screen"]["object"].name,))
    print("[orbit] Screen mesh: %s" % built["screen"]["object"].name)

    kit.stand_up(root, objects, built["normal"], built["up"], built["right"],
                 yaw_deg=0.0, lean_deg=args.lean)
    screen = kit.refresh_screen(built["screen"]["object"], spec)
    center, normal, right, up, half_w, half_h = kit.screen_basis(screen, objects, spec)
    kit.build_studio(center, normal, right, up, max(half_w, half_h), args.hdri,
                     env_scale=args.env)

    empty = rig_turntable(root, objects)
    keyframes = animate_swing(empty, args.yaw_range[0], args.yaw_range[1], args.frames)
    print("[orbit] Yaw %+.0f -> %+.0f -> %+.0f over %d frames @ %d fps."
          % (args.yaw_range[0], args.yaw_range[1], args.yaw_range[0],
             args.frames, args.fps))

    scene = bpy.context.scene
    scene.render.fps = args.fps
    scene.frame_set(0)

    resolution = kit.configure_render(tuple(args.resolution), samples=args.samples,
                                      view_transform=args.view_transform)
    cam = kit.aim_camera(kit.world_vertices(objects).mean(axis=0), objects,
                         azimuth_deg=0.0, elevation_deg=args.elevation,
                         focal_mm=args.focal, margin=args.margin)
    # Fit across the swing's extremes: the widest silhouette is at full yaw.
    kit.fit_camera(cam, objects, margin=args.margin, frames=keyframes)
    print("[orbit] Render %d x %d." % resolution)

    bounds = kit.bounds_over_frames(cam, objects, keyframes)
    if min(bounds[0], bounds[2]) < 0.0 or max(bounds[1], bounds[3]) > 1.0:
        print("[orbit] WARNING: device leaves the frame during the swing "
              "(x %.3f..%.3f, y %.3f..%.3f). Raise --margin." % bounds)

    os.makedirs(os.path.abspath(args.out), exist_ok=True)
    rects = {}
    for frame in keyframes:
        scene.frame_set(frame)
        moved = kit.refresh_screen(built["screen"]["object"], spec)
        basis = kit.screen_basis(moved, objects, spec)
        rects["frame_%04d" % frame] = kit.screen_rect(
            basis[0], basis[2], basis[3], basis[4], basis[5], cam, resolution)
    kit.write_json(os.path.join(args.out, "screen.json"), {
        "device": args.device, "mode": "hero", "fps": args.fps,
        "frames": args.frames, "screen_px": list(spec["screen_px"]),
        "note": "The device turns every frame; overlay live content on a still "
                "frame only, using that frame's corners.",
        "keyframes": rects,
    })
    print("[orbit] Screen rects for frames %s -> %s/screen.json"
          % (", ".join(str(f) for f in keyframes), args.out))

    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
    if args.no_render:
        return

    scene.frame_set(0)
    scene.render.filepath = os.path.join(os.path.abspath(args.out), "frame_")
    bpy.ops.render.render(animation=True)
    print("[orbit] Rendered sequence -> %s/frame_####.png" % args.out)


if __name__ == "__main__":
    main()
