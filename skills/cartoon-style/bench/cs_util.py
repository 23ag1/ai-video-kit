"""Shared helpers: colour conversion, style loading/merging/validation, role detection. No bpy import at module level
so it also runs in plain python3 (validation of style files)."""
import copy
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
STYLES_DIR = os.path.join(SKILL, "styles")
SCHEMA = os.path.join(SKILL, "schema", "style.schema.json")
OUT_ROOT = os.path.expanduser("~/Desktop/cartoon-pipeline/styles")
CHAR_ROLES = ("skin", "hair", "cloth", "shoe", "eye", "brow", "lash")
BG_ROLES = ("prop", "ground", "foliage", "wood", "stone")
ALPHA_ROLES = ("hair", "brow", "lash")


def hex_srgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_lin(h, a=1.0):
    r, g, b = hex_srgb(h)
    return (_s2l(r), _s2l(g), _s2l(b), a)


def _l2s(c):
    return c * 12.92 if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def prop_kind(rgba):
    """Sub-role of a prop material from its base colour: stone (grey/white/black), foliage (green), wood (the rest)."""
    import colorsys
    r, g, b = (_l2s(max(x, 0.0)) for x in rgba[:3])
    mx, mn = max(r, g, b), min(r, g, b)
    if mx <= 0 or (mx - mn) / mx < 0.15:
        return "stone"
    return "foliage" if 0.17 <= colorsys.rgb_to_hsv(r, g, b)[0] <= 0.50 else "wood"


def lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def lerp(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def deep_merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict) and k not in ("role_colours", "overrides"):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _load(path):
    with open(path) as f:
        return json.load(f)


def validate(node, schema, path="style", errs=None):
    """Tiny JSON-schema subset check (type, enum, min/max, pattern, properties, additionalProperties, items)."""
    errs = [] if errs is None else errs
    t = schema.get("type")
    types = t if isinstance(t, list) else [t] if t else []
    pyt = {"number": (int, float), "integer": (int,), "string": (str,), "boolean": (bool,), "object": (dict,), "array": (list,), "null": (type(None),)}
    if types and not any(isinstance(node, pyt[x]) and not (x in ("number", "integer") and isinstance(node, bool)) for x in types):
        errs.append("%s: expected %s, got %r" % (path, types, node))
        return errs
    if "enum" in schema and node not in schema["enum"]:
        errs.append("%s: %r not in %s" % (path, node, schema["enum"]))
    if isinstance(node, (int, float)) and not isinstance(node, bool):
        if "minimum" in schema and node < schema["minimum"]:
            errs.append("%s: %s < min %s" % (path, node, schema["minimum"]))
        if "maximum" in schema and node > schema["maximum"]:
            errs.append("%s: %s > max %s" % (path, node, schema["maximum"]))
    if isinstance(node, str) and "pattern" in schema and not re.match(schema["pattern"], node):
        errs.append("%s: %r does not match %s" % (path, node, schema["pattern"]))
    if isinstance(node, dict):
        props = schema.get("properties")
        addl = schema.get("additionalProperties", True)
        for k, v in node.items():
            if props is not None and k in props:
                validate(v, props[k], path + "." + k, errs)
            elif isinstance(addl, dict):
                validate(v, addl, path + "." + k, errs)
            elif props is not None and addl is False:
                errs.append("%s: unknown key '%s'" % (path, k))
    if isinstance(node, list):
        if "minItems" in schema and len(node) < schema["minItems"]:
            errs.append("%s: needs >= %d items" % (path, schema["minItems"]))
        if "items" in schema:
            for i, v in enumerate(node):
                validate(v, schema["items"], "%s[%d]" % (path, i), errs)
    return errs


def style_path(name):
    return os.path.join(STYLES_DIR, name, "style.json")


def resolve(style=None):
    """style: None (neutral) | dict | style name | path to a json. Returns neutral-merged, validated dict."""
    neutral = _load(style_path("_neutral"))
    if style is None:
        raw = {}
    elif isinstance(style, dict):
        raw = style
    elif os.path.isfile(str(style)):
        raw = _load(style)
    else:
        raw = _load(style_path(style))
    merged = deep_merge(neutral, raw)
    errs = validate(merged, _load(SCHEMA))
    if errs:
        raise ValueError("style invalid:\n  " + "\n  ".join(errs))
    return merged


def guess_role(obj, mat=None):
    """Role of an object (custom prop cs_role wins), with name heuristics as fallback for foreign scenes."""
    r = obj.get("cs_role") if hasattr(obj, "get") else None
    mname = (mat.name.lower() if mat else "")
    if "teeth" in mname or "eye" in mname and "brow" not in mname and "lash" not in mname:
        return "eye"
    if "tongue" in mname:
        return "skin"
    if r:
        return r
    n = obj.name.lower()
    for key, role in (("brow", "brow"), ("lash", "lash"), ("eye", "eye"), ("hair", "hair"), ("shoe", "shoe"), ("ground", "ground"),
                      ("floor", "ground"), ("cloth", "cloth"), ("suit", "cloth"), ("body", "skin"), ("skin", "skin")):
        if key in n or key in mname:
            return role
    return "prop"
