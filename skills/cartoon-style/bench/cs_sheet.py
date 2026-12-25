"""Contact-sheet helpers (numpy + Blender image IO, no PIL needed): tiles, 5x7 bitmap labels, JPEG output."""
import os

import bpy
import numpy as np

FONT_SRC = {
    'A': '.###. #...# #...# ##### #...# #...# #...#',
    'B': '####. #...# #...# ####. #...# #...# ####.',
    'C': '.###. #...# #.... #.... #.... #...# .###.',
    'D': '####. #...# #...# #...# #...# #...# ####.',
    'E': '##### #.... #.... ####. #.... #.... #####',
    'F': '##### #.... #.... ####. #.... #.... #....',
    'G': '.###. #...# #.... #.### #...# #...# .###.',
    'H': '#...# #...# #...# ##### #...# #...# #...#',
    'I': '.###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.',
    'J': '..### ...#. ...#. ...#. ...#. #..#. .##..',
    'K': '#...# #..#. #.#.. ##... #.#.. #..#. #...#',
    'L': '#.... #.... #.... #.... #.... #.... #####',
    'M': '#...# ##.## #.#.# #.#.# #...# #...# #...#',
    'N': '#...# ##..# #.#.# #..## #...# #...# #...#',
    'O': '.###. #...# #...# #...# #...# #...# .###.',
    'P': '####. #...# #...# ####. #.... #.... #....',
    'Q': '.###. #...# #...# #...# #.#.# #..#. .##.#',
    'R': '####. #...# #...# ####. #.#.. #..#. #...#',
    'S': '.#### #.... #.... .###. ....# ....# ####.',
    'T': '##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..',
    'U': '#...# #...# #...# #...# #...# #...# .###.',
    'V': '#...# #...# #...# #...# #...# .#.#. ..#..',
    'W': '#...# #...# #...# #.#.# #.#.# ##.## #...#',
    'X': '#...# #...# .#.#. ..#.. .#.#. #...# #...#',
    'Y': '#...# #...# .#.#. ..#.. ..#.. ..#.. ..#..',
    'Z': '##### ....# ...#. ..#.. .#... #.... #####',
    '0': '.###. #...# #..## #.#.# ##..# #...# .###.',
    '1': '..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.',
    '2': '.###. #...# ....# ...#. ..#.. .#... #####',
    '3': '.###. #...# ....# ..##. ....# #...# .###.',
    '4': '...#. ..##. .#.#. #..#. ##### ...#. ...#.',
    '5': '##### #.... ####. ....# ....# #...# .###.',
    '6': '.###. #.... #.... ####. #...# #...# .###.',
    '7': '##### ....# ...#. ..#.. .#... .#... .#...',
    '8': '.###. #...# #...# .###. #...# #...# .###.',
    '9': '.###. #...# #...# .#### ....# ....# .###.',
    '-': '..... ..... ..... ##### ..... ..... .....',
    '_': '..... ..... ..... ..... ..... ..... #####',
    '.': '..... ..... ..... ..... ..... .##.. .##..',
    ':': '..... .##.. .##.. ..... .##.. .##.. .....',
    '/': '....# ....# ...#. ..#.. .#... #.... #....',
    '+': '..... ..#.. ..#.. ##### ..#.. ..#.. .....',
    ',': '..... ..... ..... ..... .##.. ..#.. .#...',
    '%': '##..# ##..# ...#. ..#.. .#... #..## #..##',
    ' ': '..... ..... ..... ..... ..... ..... .....',
    '(': '...#. ..#.. .#... .#... .#... ..#.. ...#.',
    ')': '.#... ..#.. ...#. ...#. ...#. ..#.. .#...',
    '=': '..... ..... ##### ..... ##### ..... .....',
}
FONT = {k: np.array([[c == "#" for c in row] for row in v.split()], bool) for k, v in FONT_SRC.items()}
BG = (0.10, 0.10, 0.11)
FG = (0.92, 0.92, 0.90)


def load(path, width):
    """PNG -> float array (h, w, 3), top-down, resized to `width` (display values, no colour transform)."""
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    w, h = im.size
    nh = max(1, round(h * width / w))
    im.scale(width, nh)
    a = np.empty(width * nh * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(nh, width, 4)[::-1, :, :3].copy()


def text(canvas, x, y, s, scale=2, col=FG):
    """Draw uppercase text; (x, y) is the top-left corner. Unknown characters are skipped."""
    for ch in str(s).upper():
        g = FONT.get(ch)
        if g is not None:
            ys, xs = np.nonzero(g)
            for dy, dx in zip(ys, xs):
                y0, x0 = y + dy * scale, x + dx * scale
                if 0 <= y0 and y0 + scale <= canvas.shape[0] and 0 <= x0 and x0 + scale <= canvas.shape[1]:
                    canvas[y0:y0 + scale, x0:x0 + scale] = col
        x += 6 * scale
    return x


def blank(w, h):
    c = np.empty((h, w, 3), np.float32)
    c[:] = BG
    return c


def paste(canvas, tile, x, y):
    h, w = tile.shape[:2]
    canvas[y:y + h, x:x + w] = tile


def swatches(canvas, x, y, hexes, size=14):
    from cs_util import hex_srgb
    for i, h in enumerate(hexes[:12]):
        canvas[y:y + size, x + i * (size + 3):x + i * (size + 3) + size] = hex_srgb(h)


def save_jpg(canvas, path, quality=88):
    h, w = canvas.shape[:2]
    im = bpy.data.images.new("cs_sheet", w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = np.clip(canvas[::-1], 0, 1)
    im.pixels.foreach_set(rgba.ravel())
    im.file_format = "JPEG"
    im.filepath_raw = path
    im.save()
    bpy.data.images.remove(im)
    return path


def style_lines(S):
    """Short legend of the style values (what the sheet was rendered with)."""
    L, sh, co, ma, li, sp, po = S["line"], S["shading"], S["colour"], S["materials"], S["light"], S["space"], S["post"]
    return [
        "LINE %s %s %.1fPX TAPER %.1f" % (L["method"], L["extent"], L["width_px"], L["taper"]),
        "SHADE %s STEPS %d SOFT %.2f" % (sh["model"], sh["steps"], sh["softness"]),
        "COLOUR %s SAT %.2f %d PAL" % (co["mode"], co["saturation"], len(co["palette"]) if co["mode"] != "keep" else 0),
        "TEXTURE %s %s %.2f" % (ma["albedo"], ma["overlay_type"], ma["overlay_amount"]),
        "LIGHT %s AMB %.2f SHADOW %s" % (li["preset"], li["ambient"], "ON" if li["shadows"] else "OFF"),
        "SPACE %s BG %s HAZE %.2f" % (sp["sky_model"], sp["background"], sp["haze_strength"]),
        "POST KUW %d GRAIN %.2f VIG %.2f" % (po["kuwahara_size"], po["grain_amount"], po["vignette"]),
    ]


def make_sheet(out_dir, S, shots, width=1400):
    """3 columns: wide medium head / prop + thumbs + legend / strip x3. Returns path of sheet.jpg."""
    tw, gap = (width - 4 * 8) // 3, 8
    th = round(tw * 9 / 16)
    img = {s["name"]: load(os.path.join(out_dir, s["name"] + ".png"), tw) for s in shots if os.path.exists(os.path.join(out_dir, s["name"] + ".png"))}
    head_h, lab = 34, 12
    rows = 3
    H = head_h + rows * (th + lab + gap) + gap
    c = blank(width, H)
    text(c, gap, 8, S["name"], 3)
    swatches(c, width - 12 * 17 - gap, 10, S["colour"]["palette"] if S["colour"]["mode"] != "keep" else [])

    def put(name, col, row, label=None):
        if name in img:
            x, y = gap + col * (tw + gap), head_h + row * (th + lab + gap)
            paste(c, img[name], x, y)
            text(c, x, y + th + 3, label or name, 1)
    for i, n in enumerate(("wide", "medium", "head")):
        put(n, i, 0)
    put("prop", 0, 1)
    if "wide" in img and "head" in img:  # 200 px thumbnails = the taste check
        x0, y0 = gap + (tw + gap), head_h + (th + lab + gap)
        for j, n in enumerate(("wide", "head")):
            t = load(os.path.join(out_dir, n + ".png"), 200)
            paste(c, t, x0 + j * 208, y0)
        text(c, x0, y0 + 116 + 4, "200PX THUMBS", 1)
    x0, y0 = gap + 2 * (tw + gap), head_h + (th + lab + gap)
    for i, ln in enumerate(style_lines(S)):
        text(c, x0 + 4, y0 + 6 + i * 20, ln, 1 if len(ln) > 40 else 2)
    for i, n in enumerate(("strip1", "strip2", "strip3")):
        put(n, i, 2, "motion " + n[-1])
    return save_jpg(c, os.path.join(out_dir, "sheet.jpg"))
