"""Check the analytic screen rectangle against a rendered green mask.

    blender --background --python tools/verify_rect.py -- out/hero_ipad.png

Reads `<name>_mask.png` plus `<name>.screen.json` and reports the per-corner
error in pixels. Anything under ~1 px means the JSON can be trusted for the
CSS overlay; a large error means the wrong mesh was picked as the screen.
"""

import argparse
import json
import os
import sys

import bpy
import numpy as np


def load_pixels(path):
    image = bpy.data.images.load(os.path.abspath(path))
    width, height = image.size
    buffer = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(buffer)
    # Blender returns bottom-up rows; flip so row 0 is the top of the image.
    return np.flipud(buffer.reshape(height, width, 4))


def mask_bbox(pixels, threshold=0.35):
    green = (pixels[..., 1] > threshold) & (pixels[..., 3] > 0.5) \
        & (pixels[..., 0] < threshold) & (pixels[..., 2] < threshold)
    if not green.any():
        raise SystemExit("No green pixels in the mask — was --mask rendered?")
    rows, cols = np.where(green)
    return {
        "x": float(cols.min()), "y": float(rows.min()),
        "w": float(cols.max() - cols.min() + 1),
        "h": float(rows.max() - rows.min() + 1),
    }


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="verify_rect.py")
    parser.add_argument("render", help="Path to the beauty render PNG.")
    args = parser.parse_args(argv)

    stem = os.path.splitext(args.render)[0]
    with open(stem + ".screen.json", encoding="utf-8") as handle:
        data = json.load(handle)
    measured = mask_bbox(load_pixels(stem + "_mask.png"))
    expected = data["bbox_px"]

    print("[verify] analytic bbox  x=%.1f y=%.1f w=%.1f h=%.1f"
          % (expected["x"], expected["y"], expected["w"], expected["h"]))
    print("[verify] mask bbox      x=%.1f y=%.1f w=%.1f h=%.1f"
          % (measured["x"], measured["y"], measured["w"], measured["h"]))
    deltas = {k: abs(expected[k] - measured[k]) for k in ("x", "y", "w", "h")}
    worst = max(deltas.values())
    print("[verify] max deviation  %.2f px  (%s)"
          % (worst, ", ".join("%s %.2f" % kv for kv in sorted(deltas.items()))))
    if not data["quad_is_rect"]:
        print("[verify] NOTE: perspective view — the bbox is only the quad's "
              "outer box. Use corners_px with matrix3d for the overlay.")
    print("[verify] %s" % ("OK" if worst <= 2.0 else "MISMATCH — check the screen mesh"))


if __name__ == "__main__":
    main()
