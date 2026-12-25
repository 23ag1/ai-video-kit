"""Compare the screen's brightness in a render against the source screenshot.

    blender --background --python tools/check_screen.py -- out/metal_test.png input/mac-engine.png

Reads `<render>_mask.png` to select exactly the screen pixels, then reports the
ratio of mean brightness. A view transform like AgX or Filmic pulls this well
below 1.0 — that is the number to watch when the brief says the interface must
not wash out.
"""

import argparse
import os
import sys

import bpy
import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722])


def load(path):
    image = bpy.data.images.load(os.path.abspath(path))
    width, height = image.size
    buffer = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(buffer)
    return buffer.reshape(height, width, 4)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="check_screen.py")
    parser.add_argument("render")
    parser.add_argument("source", help="The screenshot that was put on the screen.")
    parser.add_argument("--min-ratio", type=float, default=0.95)
    args = parser.parse_args(argv)

    mask_path = os.path.splitext(args.render)[0] + "_mask.png"
    if not os.path.isfile(mask_path):
        raise SystemExit("No mask next to the render — re-render with --mask.\n%s"
                         % mask_path)

    render = load(args.render)
    mask = load(mask_path)
    if render.shape[:2] != mask.shape[:2]:
        raise SystemExit("Render and mask differ in size.")

    green = (mask[..., 1] > 0.35) & (mask[..., 0] < 0.35) & (mask[..., 2] < 0.35) \
        & (mask[..., 3] > 0.5)
    # Pull in from the edge so antialiased border pixels do not drag the mean down.
    inner = green.copy()
    for shift in (1, -1):
        inner &= np.roll(green, shift, axis=0) & np.roll(green, shift, axis=1)
    if inner.sum() < 100:
        raise SystemExit("Mask has too few screen pixels.")

    rendered = float((render[..., :3][inner] @ LUMA).mean())
    source = float((load(args.source)[..., :3] @ LUMA).mean())
    ratio = rendered / source if source else 0.0

    print("[screen] source mean luma  %.4f" % source)
    print("[screen] render mean luma  %.4f  (%d px)" % (rendered, int(inner.sum())))
    print("[screen] ratio             %.4f  (need >= %.2f)" % (ratio, args.min_ratio))
    print("[screen] %s" % ("OK" if ratio >= args.min_ratio else "TOO DARK"))


if __name__ == "__main__":
    main()
