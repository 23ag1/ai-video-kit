"""Build and render a device mockup.

Usage (always after a bare `--`, so Blender stops parsing the flags itself):

    blender --background --python blender/build.py -- \
        --device iphone17pm --model models/iphone.glb \
        --screenshot input/dash_iphone.png --out out/iphone_flat.png

With no --model a proxy device of the correct dimensions is generated, which is
how the pipeline gets tested before any model is downloaded.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402

import devices  # noqa: E402
import mockup_kit as kit  # noqa: E402


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="build.py")
    parser.add_argument("--device", required=True, choices=sorted(devices.DEVICES))
    parser.add_argument("--model", help="Path to .glb/.gltf/.fbx/.obj. Omit to use a proxy.")
    parser.add_argument("--screen", help="Exact name of the screen mesh (skips detection).")
    parser.add_argument("--screenshot", help="Image shown on the screen.")
    parser.add_argument("--emission", type=float, default=1.0)
    parser.add_argument("--mode", choices=("ortho", "hero"), default="ortho")
    parser.add_argument("--yaw", type=float, default=0.0)
    parser.add_argument("--pitch", type=float, default=0.0)
    parser.add_argument("--focal", type=float, default=80.0)
    parser.add_argument("--long-side", type=int, default=2400)
    parser.add_argument("--resolution", type=int, nargs=2, metavar=("W", "H"),
                        help="Force an exact output size instead of fitting to the device.")
    parser.add_argument("--samples", type=int, default=128)
    parser.add_argument("--margin", type=float, default=1.18)
    parser.add_argument("--hdri", help="Optional .hdr/.exr environment map.")
    parser.add_argument("--view-transform", default="AgX", choices=("AgX", "Standard", "Filmic"))
    parser.add_argument("--env", type=float, default=1.0,
                        help="Scale the environment brightness.")
    parser.add_argument("--keep-color", action="store_true",
                        help="Change only the finish, keep the model's colourway.")
    parser.add_argument("--metal", action="store_true",
                        help="Re-author the chassis as metal using the device spec.")
    parser.add_argument("--no-shadow", action="store_true")
    parser.add_argument("--no-reproject-uv", action="store_true")
    parser.add_argument("--mask", action="store_true",
                        help="Also render a green screen-only mask for verification.")
    parser.add_argument("--out", required=True, help="Output PNG path.")
    parser.add_argument("--json", help="Screen-rect JSON path (defaults next to --out).")
    parser.add_argument("--save-blend", help="Also save the assembled .blend here.")
    parser.add_argument("--no-render", action="store_true", help="Assemble only.")
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    return parser.parse_args(argv)


def main():
    args = parse_args(sys.argv)
    spec = devices.get(args.device)
    if args.model and not os.path.isfile(args.model):
        raise SystemExit("Model not found: %s" % args.model)
    if not args.model:
        print("[build] No --model given, using a proxy %s." % spec["label"])

    built = kit.assemble_device(
        spec, model=args.model, screen_name=args.screen, screenshot=args.screenshot,
        emission=args.emission, hdri=args.hdri, shadow=not args.no_shadow,
        reproject=not args.no_reproject_uv, hinged=spec["hinged"],
        env_scale=args.env,
    )
    objects, screen = built["objects"], built["screen"]
    if args.metal and spec.get("body"):
        body = dict(spec["body"])
        if args.keep_color:
            body["recolor"] = False
        kit.apply_body_metal(objects, body, skip=(screen["object"].name,))
    center, normal = built["center"], built["normal"]
    right, up = built["right"], built["up"]
    half_w, half_h = built["half_w"], built["half_h"]

    print("[build] Scaled by %.6f to %.1f mm longest edge."
          % (built["scale_factor"], spec["longest_mm"]))
    print("[build] Screen mesh: %s (score %.2f)" % (screen["object"].name, screen["score"]))
    print("[build] Screen %.1f x %.1f mm, expected aspect %.4f, measured %.4f"
          % (half_w * 2000, half_h * 2000, spec["screen_aspect"], half_w / half_h))

    cam = kit.place_camera(center, normal, right, up, half_w, half_h, objects,
                           mode=("ortho" if args.mode == "ortho" else "persp"),
                           yaw_deg=args.yaw, pitch_deg=args.pitch,
                           focal_mm=args.focal, margin=args.margin)

    resolution = (tuple(args.resolution) if args.resolution
                  else kit.frame_resolution(cam, objects, args.long_side))
    resolution = kit.configure_render(resolution, samples=args.samples,
                                      view_transform=args.view_transform)
    kit.fit_camera(cam, objects, margin=args.margin)
    print("[build] Render %d x %d, mode %s." % (resolution[0], resolution[1], args.mode))

    kit.check_shadow_catcher(cam, built["catcher"])

    bounds = kit.measure_ndc(cam, objects)
    if min(bounds[0], bounds[2]) < 0.0 or max(bounds[1], bounds[3]) > 1.0:
        print("[build] WARNING: device extends past the frame "
              "(x %.3f..%.3f, y %.3f..%.3f). Raise --margin."
              % bounds)

    rect = kit.screen_rect(center, right, up, half_w, half_h, cam, resolution)
    rect["device"] = args.device
    rect["screen_px"] = list(spec["screen_px"])
    rect["mode"] = args.mode
    json_path = args.json or os.path.splitext(args.out)[0] + ".screen.json"
    os.makedirs(os.path.dirname(os.path.abspath(json_path)), exist_ok=True)
    kit.write_json(json_path, rect)
    print("[build] Screen rect -> %s (%s)" % (json_path, rect["overlay_hint"]))

    if args.save_blend:
        os.makedirs(os.path.dirname(os.path.abspath(args.save_blend)), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save_blend))
        print("[build] Saved %s" % args.save_blend)

    if args.no_render:
        return

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    bpy.context.scene.render.filepath = os.path.abspath(args.out)
    bpy.ops.render.render(write_still=True)
    print("[build] Rendered %s" % args.out)

    if args.mask:
        render_mask(screen["object"], objects, args.out)


def render_mask(screen_obj, objects, out_path):
    """Screen-only green pass, for eyeballing the analytic rect."""
    scene = bpy.context.scene
    hidden = [o for o in objects if o.type == "MESH" and o is not screen_obj]
    previous = [(o, o.hide_render) for o in hidden]
    catcher = bpy.data.objects.get("ShadowCatcher")
    if catcher:
        previous.append((catcher, catcher.hide_render))
    for obj, _ in previous:
        obj.hide_render = True

    original_materials = list(screen_obj.data.materials)
    kit.assign_material(screen_obj, kit.make_mask_material())
    previous_transform = scene.view_settings.view_transform
    previous_samples = scene.cycles.samples
    scene.view_settings.view_transform = "Standard"
    scene.cycles.samples = 16

    mask_path = os.path.splitext(out_path)[0] + "_mask.png"
    scene.render.filepath = os.path.abspath(mask_path)
    bpy.ops.render.render(write_still=True)
    print("[build] Mask -> %s" % mask_path)

    scene.view_settings.view_transform = previous_transform
    scene.cycles.samples = previous_samples
    screen_obj.data.materials.clear()
    for mat in original_materials:
        screen_obj.data.materials.append(mat)
    for obj, state in previous:
        obj.hide_render = state


if __name__ == "__main__":
    main()
