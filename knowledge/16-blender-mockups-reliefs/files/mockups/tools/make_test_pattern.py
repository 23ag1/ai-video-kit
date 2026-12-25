"""Generate screen test patterns at each device's native resolution.

    blender --background --python tools/make_test_pattern.py -- --out input

The pattern is deliberately asymmetric in all four corners, so a mirrored or
rotated UV map is obvious at a glance instead of only showing up in the final
render. Run inside Blender so the kit has no third-party image dependency.
"""

import argparse
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import devices  # noqa: E402

CORNERS = {
    "top_left": (0.90, 0.15, 0.15),
    "top_right": (0.15, 0.75, 0.30),
    "bottom_left": (0.20, 0.45, 0.95),
    "bottom_right": (0.95, 0.80, 0.10),
}


def build_pattern(width, height):
    """Return an (H, W, 4) float array with row 0 at the TOP of the screen."""
    image = np.zeros((height, width, 4), dtype=np.float32)
    image[..., 3] = 1.0

    ys = np.linspace(0.0, 1.0, height)[:, None]
    xs = np.linspace(0.0, 1.0, width)[None, :]
    image[..., 0] = 0.06 + 0.10 * xs
    image[..., 1] = 0.07 + 0.10 * ys
    image[..., 2] = 0.10 + 0.12 * (1.0 - ys)

    # Checker grid: 16 cells across, so a stretched UV shows as oblong cells.
    cell = max(8, width // 16)
    checker = (((np.arange(height)[:, None] // cell) + (np.arange(width)[None, :] // cell)) % 2)
    image[..., :3] += checker[..., None] * 0.05

    box_h, box_w = height // 8, width // 4
    for name, color in CORNERS.items():
        y0 = 0 if name.startswith("top") else height - box_h
        x0 = 0 if name.endswith("left") else width - box_w
        image[y0:y0 + box_h, x0:x0 + box_w, :3] = color

    # Up-pointing triangle in the middle: catches a 180° flip.
    cy, cx = height // 2, width // 2
    size = min(height, width) // 4
    for row in range(size):
        half = int(row * 0.6)
        y = cy - size // 2 + row
        image[y, max(0, cx - half):min(width, cx + half + 1), :3] = (0.95, 0.95, 0.95)

    border = max(2, min(width, height) // 200)
    image[:border, :, :3] = image[-border:, :, :3] = (1.0, 1.0, 1.0)
    image[:, :border, :3] = image[:, -border:, :3] = (1.0, 1.0, 1.0)
    return np.clip(image, 0.0, 1.0)


def save(image, path):
    height, width = image.shape[:2]
    datablock = bpy.data.images.new(os.path.basename(path), width=width, height=height,
                                    alpha=True)
    # Blender stores pixels bottom-up; our array is top-down.
    datablock.pixels.foreach_set(np.flipud(image).ravel())
    datablock.filepath_raw = os.path.abspath(path)
    datablock.file_format = "PNG"
    datablock.save()
    print("[pattern] %s  %dx%d" % (path, width, height))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="make_test_pattern.py")
    parser.add_argument("--out", default="input")
    parser.add_argument("--device", choices=sorted(devices.DEVICES),
                        help="Only this device (default: all).")
    args = parser.parse_args(argv)

    os.makedirs(args.out, exist_ok=True)
    keys = [args.device] if args.device else sorted(devices.DEVICES)
    for key in keys:
        width, height = devices.get(key)["screen_px"]
        save(build_pattern(width, height), os.path.join(args.out, "testpattern_%s.png" % key))


if __name__ == "__main__":
    main()
