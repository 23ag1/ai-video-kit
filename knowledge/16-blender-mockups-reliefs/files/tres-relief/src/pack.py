"""Pack baked levels into the two site webps and make preview.png.

blender -b -P pack.py -- DIR NAME [WIDTH]
relief-NAME-a.webp = levels 0,1,2 in R,G,B; -b = levels 3,4,5 (q90, sharp_yuv).
relief-NAME.webp   = level 5 alone, grayscale (q85): the light first-paint map.
WIDTH (default 1440): web size. The site caps DPR at 1.5 and tiles at 900 CSS px,
so 1440 px is the most a tile ever shows; the 2048 PNG levels stay as masters.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
d, name = Path(args[0]), args[1]
WEB_W = int(args[2]) if len(args) > 2 else 1440


def load(p):
    img = bpy.data.images.load(str(p))
    img.colorspace_settings.name = "Non-Color"
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[..., 0], (w, h)


def save_rgb8(chans, size, path):
    w, h = size
    img = bpy.data.images.new(path.stem, w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), np.float32)
    for i, c in enumerate(chans):
        rgba[..., i] = c
    img.pixels.foreach_set(rgba.ravel())
    sc = bpy.context.scene
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth = "PNG", "RGB", "8"
    sc.view_settings.view_transform = "Raw"
    img.save_render(str(path), scene=sc)
    bpy.data.images.remove(img)


lv = [load(d / f"level{i}.png") for i in range(6)]
size = lv[0][1]
web_h = round(WEB_W * size[1] / size[0])


def webp(chans, tag, quality, extra=()):
    tmp = d / f"_pack_{tag or 'gray'}.png"
    save_rgb8(chans, size, tmp)
    out = d / (f"relief-{name}-{tag}.webp" if tag else f"relief-{name}.webp")
    subprocess.run(["cwebp", "-quiet", "-q", str(quality), "-exact", "-sharp_yuv", *extra,
                    "-resize", str(WEB_W), str(web_h), str(tmp), "-o", str(out)], check=True)
    tmp.unlink()
    print(f"[pack] {out.name} {out.stat().st_size // 1024} KB")


for tag, idx in (("a", (0, 1, 2)), ("b", (3, 4, 5))):
    webp([lv[i][0] for i in idx], tag, 90)
webp([lv[5][0]] * 3, "", 85)
shutil.copyfile(d / "level5.png", d / "preview.png")
print("[pack] ok", [p.name for p in sorted(d.iterdir())])
