"""Render the MacBook lid-opening animation as a PNG sequence.

    blender --background --python blender/animate_lid.py -- \
        --model models/mbp14.glb --lid Lid,Screen,Glass \
        --screenshot input/testpattern_mbp14.png --out out/lid

The screen content is baked into the render on purpose: overlaying live HTML on
a moving, perspective-distorted screen cannot stay in sync. Use the final frame
as the poster and hand the live overlay to that still instead.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import devices  # noqa: E402
import mockup_kit as kit  # noqa: E402


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="animate_lid.py")
    parser.add_argument("--device", default="mbp14", choices=sorted(devices.DEVICES))
    parser.add_argument("--model", help="Path to the laptop model. Omit for a proxy.")
    parser.add_argument("--screen", help="Exact name of the screen mesh.")
    parser.add_argument("--lid", help="Comma-separated lid meshes. Omit to auto-detect.")
    parser.add_argument("--screenshot", help="Still image for the screen.")
    parser.add_argument("--sequence", help="First frame of a PNG sequence, e.g. dash_0001.png.")
    parser.add_argument("--sequence-length", type=int, default=72)
    parser.add_argument("--frames", type=int, default=72)
    parser.add_argument("--hold", type=int, default=12, help="Still frames after opening.")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--rest-angle", type=float, default=105.0)
    parser.add_argument("--start-angle", type=float, default=0.0,
                        help="Lid angle on frame 0 (0 = fully closed).")
    parser.add_argument("--emission", type=float, default=1.0)
    parser.add_argument("--power-on", type=float, nargs=2, default=None,
                        metavar=("OFF", "ON"), help="Travel fractions for the screen fade-in.")
    parser.add_argument("--power-on-deg", type=float, nargs=2, default=None,
                        metavar=("OFF", "ON"),
                        help="Absolute lid angles for the screen fade-in, e.g. 35 55.")
    parser.add_argument("--mode", choices=("ortho", "hero"), default="hero")
    parser.add_argument("--yaw", type=float, default=18.0)
    parser.add_argument("--pitch", type=float, default=24.0)
    parser.add_argument("--focal", type=float, default=80.0)
    parser.add_argument("--long-side", type=int, default=1600)
    parser.add_argument("--resolution", type=int, nargs=2, metavar=("W", "H"),
                        help="Force an exact output size.")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--margin", type=float, default=1.25)
    parser.add_argument("--hdri")
    parser.add_argument("--metal", action="store_true")
    parser.add_argument("--env", type=float, default=1.0,
                        help="Scale the environment. Dark metal needs a dark room.")
    parser.add_argument("--view-transform", default="Standard",
                        choices=("Standard", "AgX", "Filmic"))
    parser.add_argument("--no-shadow", action="store_true")
    parser.add_argument("--out", required=True, help="Output directory for the PNG sequence.")
    parser.add_argument("--save-blend")
    parser.add_argument("--no-render", action="store_true")
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    return parser.parse_args(argv)


def resolve_lid(built, explicit):
    """Work out which meshes belong to the lid."""
    objects = built["objects"]
    if explicit:
        wanted = [n.strip() for n in explicit.split(",") if n.strip()]
        found = [o for o in objects if o.name in wanted]
        missing = set(wanted) - {o.name for o in found}
        if missing:
            raise SystemExit(
                "Unknown lid meshes: %s\nMeshes in scene: %s"
                % (", ".join(sorted(missing)),
                   ", ".join(o.name for o in objects if o.type == "MESH"))
            )
        return found
    if built["lid_objects"]:
        return built["lid_objects"]

    # Auto: the screen's outermost ancestor below the root, plus its subtree.
    screen_obj = built["screen"]["object"]
    root = built["root"]
    node = screen_obj
    while node.parent is not None and node.parent is not root:
        node = node.parent
    group = [o for o in objects if _is_descendant(o, node)] + [node]
    meshes = [o for o in objects if o.type == "MESH"]
    if len([o for o in group if o.type == "MESH"]) < len(meshes):
        return group
    return lid_by_height(built, meshes)


def lid_by_height(built, meshes):
    """Split an open laptop by height: the base is the slab on the table.

    Exported models often have a flat hierarchy with hashed names, so there is
    no grouping to read. An open laptop is unambiguous geometrically, though —
    everything above the base's own thickness belongs to the lid.
    """
    verts = kit.world_vertices(built["objects"])
    top = float(verts[:, 2].max())
    cut = top * 0.25
    lid = [o for o in meshes if float(kit.world_vertices([o])[:, 2].mean()) > cut]
    base = [o for o in meshes if o not in lid]
    if not lid or not base:
        raise SystemExit(
            "Could not separate lid from base — pass --lid explicitly.\nMeshes: %s"
            % ", ".join(o.name for o in meshes)
        )
    print("[lid] Split by height at z=%.1f mm: %d lid / %d base meshes."
          % (cut * 1000, len(lid), len(base)))
    return lid


def resolve_power_fractions(args):
    """Screen fade-in window as fractions of the lid's travel.

    Absolute angles are the natural way to say it ("on between 35 and 55
    degrees"), so convert them against the animated range rather than making
    the caller do the arithmetic.
    """
    if args.power_on_deg:
        span = args.rest_angle - args.start_angle
        if span <= 0:
            raise SystemExit("--rest-angle must exceed --start-angle.")
        fractions = tuple((a - args.start_angle) / span for a in args.power_on_deg)
        if not all(0.0 <= f <= 1.0 for f in fractions):
            raise SystemExit(
                "--power-on-deg %s falls outside the %.0f..%.0f travel."
                % (args.power_on_deg, args.start_angle, args.rest_angle))
        return fractions
    return tuple(args.power_on or (0.2, 0.4))


def _is_descendant(obj, ancestor):
    node = obj.parent
    while node is not None:
        if node is ancestor:
            return True
        node = node.parent
    return False


def main():
    args = parse_args(sys.argv)
    spec = devices.get(args.device)
    if args.model and not os.path.isfile(args.model):
        raise SystemExit("Model not found: %s" % args.model)
    if not args.model:
        print("[lid] No --model given, using a proxy %s." % spec["label"])

    built = kit.assemble_device(
        spec, model=args.model, screen_name=args.screen, screenshot=args.screenshot,
        emission=args.emission, hdri=args.hdri, shadow=not args.no_shadow,
        hinged=True, rest_angle=args.rest_angle, env_scale=args.env,
    )
    objects, screen = built["objects"], built["screen"]
    if args.metal and spec.get("body"):
        kit.apply_body_metal(objects, spec["body"], skip=(screen["object"].name,))
    print("[lid] Screen mesh: %s" % screen["object"].name)

    lid_objects = resolve_lid(built, args.lid)
    base_objects = [o for o in objects if o.type == "MESH" and o not in lid_objects]
    if not base_objects:
        raise SystemExit("Everything was classified as lid — pass --lid explicitly.")
    print("[lid] Lid: %s" % ", ".join(o.name for o in lid_objects if o.type == "MESH"))
    print("[lid] Base: %s" % ", ".join(o.name for o in base_objects))

    pivot = kit.detect_hinge(lid_objects, base_objects, built["right"])
    lid_objects, base_objects, moved = kit.refine_lid_by_hinge(
        lid_objects, base_objects, pivot, built["right"])
    if moved:
        print("[lid] Moved behind-hinge parts into the lid: %s" % ", ".join(moved))
        pivot = kit.detect_hinge(lid_objects, base_objects, built["right"])
    empty = kit.rig_lid(lid_objects, pivot, built["right"])
    sign = kit.resolve_open_direction(empty, lid_objects, base_objects, args.rest_angle)
    closed_x, open_x = kit.animate_lid(empty, sign, args.rest_angle, args.frames,
                                       args.hold, args.start_angle)
    print("[lid] Hinge at (%.4f, %.4f, %.4f), closing sign %+d."
          % (pivot[0], pivot[1], pivot[2], sign))

    fractions = resolve_power_fractions(args)
    crossings = kit.frames_at_angles(empty, closed_x, open_x, fractions,
                                     (0, args.frames - 1))
    off_frame, on_frame = crossings[fractions[0]], crossings[fractions[1]]
    if args.sequence:
        kit.use_image_sequence(built["material"], args.sequence, args.sequence_length,
                               start_frame=on_frame, total_frames=args.frames)
    kit.animate_screen_power(built["material"], off_frame, on_frame, args.emission)
    print("[lid] Screen fades in over frames %d..%d." % (off_frame, on_frame))

    scene = bpy.context.scene
    scene.render.fps = args.fps
    scene.frame_set(args.frames - 1)  # frame the camera on the fully open pose

    cam = kit.place_camera(built["center"], built["normal"], built["right"], built["up"],
                           built["half_w"], built["half_h"], objects,
                           mode=("ortho" if args.mode == "ortho" else "persp"),
                           yaw_deg=args.yaw, pitch_deg=args.pitch,
                           focal_mm=args.focal, margin=args.margin)
    resolution = (tuple(args.resolution) if args.resolution
                  else kit.frame_resolution(cam, objects, args.long_side))
    resolution = kit.configure_render(resolution, samples=args.samples,
                                      view_transform=args.view_transform)
    kit.fit_camera(cam, objects, margin=args.margin)
    print("[lid] Render %d x %d, frames 0..%d @ %d fps."
          % (resolution[0], resolution[1], args.frames - 1 + args.hold, args.fps))

    # The closed pose is the widest silhouette from some angles — check it too.
    for probe in (0, args.frames - 1):
        scene.frame_set(probe)
        bounds = kit.measure_ndc(cam, objects)
        if min(bounds[0], bounds[2]) < 0.0 or max(bounds[1], bounds[3]) > 1.0:
            print("[lid] WARNING: frame %d extends past the frame "
                  "(x %.3f..%.3f, y %.3f..%.3f). Raise --margin." % ((probe,) + bounds))
    scene.frame_set(args.frames - 1)

    rect = kit.screen_rect(built["center"], built["right"], built["up"],
                           built["half_w"], built["half_h"], cam, resolution)
    rect.update({"device": args.device, "mode": args.mode,
                 "screen_px": list(spec["screen_px"]),
                 "poster_frame": args.frames - 1 + args.hold,
                 "fps": args.fps})
    os.makedirs(os.path.abspath(args.out), exist_ok=True)
    kit.write_json(os.path.join(args.out, "screen.json"), rect)
    print("[lid] Final-frame screen rect -> %s/screen.json (%s)"
          % (args.out, rect["overlay_hint"]))

    if args.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
        print("[lid] Saved %s" % args.save_blend)
    if args.no_render:
        return

    stale = [f for f in os.listdir(args.out)
             if f.startswith("frame_") and f.endswith(".png")]
    if len(stale) > args.frames + args.hold:
        print("[lid] WARNING: %d frames already in %s. Anything past frame %d is left "
              "over from a longer render and will break tools/encode.sh — clear the "
              "folder first." % (len(stale), args.out, args.frames + args.hold))

    scene.render.filepath = os.path.join(os.path.abspath(args.out), "frame_")
    bpy.ops.render.render(animation=True)
    print("[lid] Rendered sequence -> %s/frame_####.png" % args.out)


if __name__ == "__main__":
    main()
