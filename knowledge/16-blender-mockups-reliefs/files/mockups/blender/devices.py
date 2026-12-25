"""Device specifications used by the mockup pipeline.

Dimensions are in millimetres, screen resolution in pixels.
`screen_aspect` is derived, never hardcoded, so a spec edit stays consistent.
"""

DEVICES = {
    "iphone17pm": {
        "label": "iPhone 17 Pro Max",
        "size_mm": (77.6, 163.4, 8.75),
        "screen_px": (1320, 2868),
        "ppi": 460,
        # Cosmic Orange is the model's own colourway and is kept: only the
        # finish is changed to titanium. "recolor" False means no tinting.
        "body": {"color": None, "metallic": 1.0, "roughness": 0.34,
                 "recolor": False, "bake": False},
        # A real-time shader reads base colour as the reflection tint at
        # metallic 1.0, which drives this orange to crimson at grazing angles.
        "web_body": {"color": None, "metallic": 0.45, "roughness": 0.34,
                     "recolor": False},
        # This model hides its colourway in a metal tint that no glTF field can
        # carry, so the page sets it on untextured parts instead. Cosmic Orange.
        # Cosmic Orange. Apple publishes no albedo; #F77E2D is the quoted
        # spec value and photo sampling gives #E8732A-#EC7A2D, so the
        # photo-sampled value is used directly: the viewer's light rig is
        # calibrated so a mid grey renders as a mid grey, and albedo reads true.
        "web_tint": {"color": "#e8732a"},
        "orientation": "portrait",
        "hinged": False,
    },
    "ipadpro13": {
        "label": "iPad Pro 13 M4",
        "size_mm": (281.6, 215.5, 5.1),
        "screen_px": (2752, 2064),
        "ppi": 264,
        # Space Black, measured off Apple product photography (stored sRGB, no
        # transform): #575558 lit, #464447 mid, #252326 in shade. The bake
        # multiplies this into the map's luminance, so it never brightens a
        # pixel and the engraving and port cutouts survive. The factor is
        # solved, not picked: the untinted bake sits at 0.2777 linear, and
        # 0.0612/0.2777 lands its median exactly on the reference.
        "body": {"color": (0.221, 0.214, 0.247), "metallic": 1.0, "roughness": 0.55},
        "web_body": {"color": (0.40, 0.405, 0.415), "metallic": 0.5, "roughness": 0.52},
        # Space Black, measured off Apple product photography read as stored
        # sRGB: #575558 lit, #464447 mid, #252326 in shade. One value for the
        # whole colourway — the bake multiplies it into the maps it owns, and
        # tint_textures paints the plain-texture panels it does not.
        "web_tint": {"color": "#46454a"},
        "orientation": "landscape",
        "hinged": False,
    },
    "mbp14": {
        "label": "MacBook Pro 14",
        "size_mm": (312.6, 221.2, 15.5),
        "screen_px": (3024, 1964),
        "ppi": 254,
        # Space Black, same measured reference as the iPad. Baking is what keeps
        # the keycap legends: it records what Blender shows, and skipping it
        # for a code-side tint is what wiped the letters off the keyboard.
        "body": {"color": (0.221, 0.214, 0.247), "metallic": 1.0, "roughness": 0.40},
        "web_body": {"color": (0.42, 0.425, 0.435), "metallic": 0.5, "roughness": 0.44},
        # Space Black, measured off Apple product photography read as stored
        # sRGB: #575558 lit, #464447 mid, #252326 in shade. One value for the
        # whole colourway — the bake multiplies it into the maps it owns, and
        # tint_textures paints the plain-texture panels it does not.
        "web_tint": {"color": "#46454a"},
        "orientation": "landscape",
        "hinged": True,
    },
}


def get(key):
    """Return the spec for `key`, failing loudly on an unknown device."""
    if key not in DEVICES:
        raise KeyError(
            "Unknown device %r. Known: %s" % (key, ", ".join(sorted(DEVICES)))
        )
    spec = dict(DEVICES[key])
    w, h = spec["screen_px"]
    spec["screen_aspect"] = w / h
    spec["longest_mm"] = max(spec["size_mm"])
    # Physical active area, derived from resolution and pixel density. Used to
    # tell a display apart from same-shaped parts like a trackpad.
    spec["screen_mm"] = (w / spec["ppi"] * 25.4, h / spec["ppi"] * 25.4)
    spec["screen_diagonal_mm"] = (spec["screen_mm"][0] ** 2
                                  + spec["screen_mm"][1] ** 2) ** 0.5
    return spec
