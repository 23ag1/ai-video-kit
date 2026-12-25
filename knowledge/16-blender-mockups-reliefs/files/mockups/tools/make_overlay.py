#!/usr/bin/env python3
"""Turn a screen-rect JSON into a ready-to-paste HTML overlay.

    python3 tools/make_overlay.py out/v2_iphone.screen.json --out out/overlay.html
    python3 tools/make_overlay.py out/showcase.screens.json --out out/overlay.html

Handles both shapes: a single-device `.screen.json` from build.py, and the
multi-device `.screens.json` from showcase.py. Orthographic screens get plain
percentage positioning; perspective screens get a matrix3d homography plus the
few lines of JS needed to rescale it responsively — a bounding box would shear
the content on an angled screen.
"""

import argparse
import json
import os


def solve(matrix, vector):
    """Gaussian elimination with partial pivoting. Square system, no deps."""
    size = len(vector)
    rows = [row[:] + [vector[i]] for i, row in enumerate(matrix)]
    for col in range(size):
        pivot = max(range(col, size), key=lambda r: abs(rows[r][col]))
        if abs(rows[pivot][col]) < 1e-12:
            raise ValueError("Degenerate screen quad — corners are collinear.")
        rows[col], rows[pivot] = rows[pivot], rows[col]
        for r in range(size):
            if r == col:
                continue
            factor = rows[r][col] / rows[col][col]
            for c in range(col, size + 1):
                rows[r][c] -= factor * rows[col][c]
    return [rows[i][size] / rows[i][i] for i in range(size)]


def homography(source, destination):
    """3x3 matrix mapping the four `source` points onto `destination`."""
    rows, values = [], []
    for (sx, sy), (dx, dy) in zip(source, destination):
        rows.append([sx, sy, 1, 0, 0, 0, -sx * dx, -sy * dx])
        values.append(dx)
        rows.append([0, 0, 0, sx, sy, 1, -sx * dy, -sy * dy])
        values.append(dy)
    return solve(rows, values)


def load_entries(data):
    """Normalise both JSON shapes into [(key, rect), ...] plus the render size."""
    if "devices" in data:
        return data["render_size"], list(data["devices"].items())
    return data["render_size"], [(data.get("device", "screen"), data)]


def rect_css(key, rect, render_w, render_h):
    box = rect["bbox_px"]
    return """  .mockup > .screen-{key} {{
    left: {left:.4f}%; top: {top:.4f}%;
    width: {width:.4f}%; height: {height:.4f}%;
  }}""".format(key=key,
               left=box["x"] / render_w * 100, top=box["y"] / render_h * 100,
               width=box["w"] / render_w * 100, height=box["h"] / render_h * 100)


def quad_css(key, rect):
    corners = rect["corners_px"]
    order = ("top_left", "top_right", "bottom_right", "bottom_left")
    destination = [corners[name] for name in order]
    width = round(max(abs(destination[1][0] - destination[0][0]),
                      abs(destination[2][0] - destination[3][0])))
    height = round(max(abs(destination[3][1] - destination[0][1]),
                       abs(destination[2][1] - destination[1][1])))
    source = [(0, 0), (width, 0), (width, height), (0, height)]
    matrix = homography(source, destination)
    css = """  .mockup > .screen-{key} {{
    left: 0; top: 0; width: {w}px; height: {h}px; transform-origin: 0 0;
  }}""".format(key=key, w=width, h=height)
    return css, matrix


BASE_CSS = """  .mockup { position: relative; width: 100%; max-width: __W__px; }
  .mockup > img { display: block; width: 100%; }
  .mockup > [class^="screen-"] { position: absolute; overflow: hidden; }
  .mockup > [class^="screen-"] > * { width: 100%; height: 100%; border: 0; display: block; }
  .mockup > [class^="screen-"] > .demo {
    background: linear-gradient(135deg, #12141a, #1d2230);
    color: #e8ecf5; display: grid; place-items: center;
    font: 600 clamp(10px, 1.4vw, 22px)/1.2 system-ui, sans-serif;
  }"""

SCRIPT = """<script>
// Homographies are computed for a %(rw)dpx-wide render; rescale to the element's
// real width so each overlay tracks a responsive image.
(function () {
  var QUADS = %(quads)s;
  var REF = %(rw)d;
  var box = document.currentScript.previousElementSibling;
  function apply() {
    var k = box.clientWidth / REF;
    Object.keys(QUADS).forEach(function (key) {
      var el = box.querySelector('.screen-' + key);
      if (!el) return;
      var H = QUADS[key];
      el.style.transform = 'matrix3d(' +
        H[0] * k + ',' + H[3] * k + ',0,' + H[6] + ',' +
        H[1] * k + ',' + H[4] * k + ',0,' + H[7] + ',' +
        '0,0,1,0,' + H[2] * k + ',' + H[5] * k + ',0,1)';
    });
  }
  apply();
  new ResizeObserver(apply).observe(box);
})();
</script>"""

PAGE = """<!doctype html>
<meta charset="utf-8">
<title>Mockup overlay</title>
<style>
%(css)s
</style>
<div class="mockup">
  <img src="%(image)s" alt="mockup">
%(layers)s
</div>
%(script)s
"""


def main():
    parser = argparse.ArgumentParser(prog="make_overlay.py")
    parser.add_argument("json", help="A .screen.json or .screens.json.")
    parser.add_argument("--image", help="Render path referenced by the page.")
    parser.add_argument("--out", default="overlay.html")
    args = parser.parse_args()

    with open(args.json, encoding="utf-8") as handle:
        data = json.load(handle)
    (render_w, render_h), entries = load_entries(data)

    base = os.path.basename(args.json)
    for suffix in (".screens.json", ".screen.json"):
        if base.endswith(suffix):
            base = base[: -len(suffix)] + ".png"
            break
    image = args.image or base

    blocks, layers, quads = [BASE_CSS.replace("__W__", str(render_w))], [], {}
    for key, rect in entries:
        if rect["quad_is_rect"]:
            blocks.append(rect_css(key, rect, render_w, render_h))
        else:
            css, matrix = quad_css(key, rect)
            blocks.append(css)
            quads[key] = matrix
        layers.append('  <div class="screen-%s"><div class="demo">%s</div></div>'
                      % (key, key))

    script = "" if not quads else SCRIPT % {
        "rw": render_w,
        "quads": "{" + ",".join('"%s":[%s]' % (k, ",".join("%.10g" % v for v in m))
                                for k, m in quads.items()) + "}",
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(PAGE % {"css": "\n".join(blocks), "image": image,
                             "layers": "\n".join(layers), "script": script})
    print("[overlay] %d screen(s), %d needing matrix3d -> %s"
          % (len(entries), len(quads), args.out))


if __name__ == "__main__":
    main()
