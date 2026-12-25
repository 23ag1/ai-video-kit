"""Layers 3-5 (+ haze of 7): rebuild every material of every mesh as a style material that MODULATES the asset's own
albedo (texture or base colour). Originals are kept in bpy.data and restored by restore_materials().
Graph:  albedo -> colour ops -> [role remap] -> [snap] -> x shade ramp (ShaderToRGB of a white Diffuse) -> + rim/spec
        -> [snap] -> overlay -> black lift -> haze -> Emission (+ binary alpha for hair/brows/lashes)."""
import json
import math

import bpy
import numpy as np

import cs_util as U

_AVG = {}


# ---------------------------------------------------------------- node builder
class NB:
    def __init__(self, nt, clear=True):
        self.nt = nt
        if clear:
            nt.nodes.clear()

    def node(self, t, **kw):
        n = self.nt.nodes.new(t)
        for k, v in kw.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v):
        if v is None:
            return
        if hasattr(v, "node"):
            self.nt.links.new(v, sock)
            return
        dv = sock.default_value
        if isinstance(v, (tuple, list)):
            n = len(dv)
            v = tuple(v) + (1.0,) * (n - len(v)) if len(v) < n else tuple(v[:n])
            sock.default_value = v
        else:
            if hasattr(dv, "__len__"):
                sock.default_value = (v,) * len(dv)
            else:
                sock.default_value = v

    def mix(self, a, b, fac=1.0, blend="MIX"):
        m = self.node("ShaderNodeMix", data_type="RGBA", blend_type=blend)
        self.put(m.inputs[0], fac)
        self.put(m.inputs[6], a)
        self.put(m.inputs[7], b)
        return m.outputs[2]

    def math(self, op, a, b=None, clamp=False):
        m = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        self.put(m.inputs[0], a)
        if b is not None:
            self.put(m.inputs[1], b)
        return m.outputs[0]

    def vmath(self, op, a, b=None, scale=None):
        m = self.node("ShaderNodeVectorMath", operation=op)
        self.put(m.inputs[0], a)
        if b is not None:
            self.put(m.inputs[1], b)
        if scale is not None:
            self.put(m.inputs[3], scale)
        return m

    def bw(self, col):
        n = self.node("ShaderNodeRGBToBW")
        self.put(n.inputs[0], col)
        return n.outputs[0]

    def ramp(self, val, stops, interp="LINEAR"):
        """stops: [(pos, rgba)] sorted by pos."""
        r = self.node("ShaderNodeValToRGB")
        r.color_ramp.interpolation = interp
        els = r.color_ramp.elements
        els[0].position, els[0].color = stops[0]
        els[1].position, els[1].color = stops[-1]
        for pos, col in stops[1:-1]:
            e = els.new(pos)
            e.color = col
        self.put(r.inputs[0], val)
        return r.outputs[0]


# ---------------------------------------------------------------- source albedo
def _iter_nodes(nt):
    stack, seen = [nt], set()
    while stack:
        t = stack.pop()
        if t is None or id(t) in seen:
            continue
        seen.add(id(t))
        for n in t.nodes:
            yield n
            if n.type == "GROUP":
                stack.append(n.node_tree)


def find_albedo(mat):
    """(image or None, base rgba) from the asset material. Works on MPFB MakeSkin groups and glTF Principled."""
    img, base = None, (0.8, 0.8, 0.8, 1.0)
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        return None, tuple(mat.diffuse_color) if mat else base
    imgs = [n.image for n in _iter_nodes(mat.node_tree) if n.type == "TEX_IMAGE" and n.image]
    good = [i for i in imgs if any(k in i.name.lower() for k in ("diffuse", "eyebrow", "eyelash", "albedo", "color", "colour"))]
    ok = [i for i in imgs if not any(b in i.name.lower() for b in ("normal", "bump", "_ao", "spec", "rough", "mask", "opacity", "transp"))]
    img = (good or ok or imgs or [None])[0]
    for n in _iter_nodes(mat.node_tree):
        if n.type == "BSDF_PRINCIPLED":
            base = tuple(n.inputs["Base Color"].default_value)
            break
    return img, base


def avg_colour(img):
    """Alpha-weighted mean colour (linear) of an image from a strided sample of its pixels.
    (Never img.copy()+scale(): that left the original's GPU texture black for lazily-loaded images such as MPFB's eye atlas.)"""
    if img.name in _AVG:
        return _AVG[img.name]
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    a = a.reshape(-1, 4)[::max(1, (w * h) // 20000)]
    wt = a[:, 3:4] if img.alpha_mode != "NONE" else np.ones((len(a), 1), np.float32)
    rgb = (a[:, :3] * wt).sum(0) / max(float(wt.sum()), 1e-4)
    res = tuple(float(x) for x in rgb) + (1.0,)
    if img.colorspace_settings.name == "sRGB" and not img.is_float:
        res = tuple(U._s2l(x) for x in res[:3]) + (1.0,)  # byte sRGB buffers return encoded values
    _AVG[img.name] = res
    return res


# ---------------------------------------------------------------- palette snap (node group)
def snap_group(palette):
    name = "cs_snap_" + "".join(p.strip("#") for p in palette)[:48]
    g = bpy.data.node_groups.get(name)
    if g:
        return g
    g = bpy.data.node_groups.new(name, "ShaderNodeTree")
    g.interface.new_socket("In", in_out="INPUT", socket_type="NodeSocketColor")
    g.interface.new_socket("Out", in_out="OUTPUT", socket_type="NodeSocketColor")
    b = NB(g)
    gi, go = b.node("NodeGroupInput"), b.node("NodeGroupOutput")
    best_c, best_d = None, None
    for i, p in enumerate(palette):
        pc = U.hex_lin(p)
        sub = b.vmath("SUBTRACT", gi.outputs[0], pc[:3])
        d = b.vmath("DOT_PRODUCT", sub.outputs[0], sub.outputs[0]).outputs[1]
        if i == 0:
            best_c, best_d = pc, d
        else:
            cond = b.math("LESS_THAN", d, best_d)
            best_c = b.mix(best_c, pc, cond)
            best_d = b.math("MINIMUM", d, best_d)
    b.put(go.inputs[0], best_c)
    return g


def pair_group(pairs):
    """Node group: exact palette colour -> its designated shadow partner (others pass through)."""
    name = "cs_pair_" + "".join(a.strip("#") + b.strip("#") for a, b in pairs.items())[:60]
    g = bpy.data.node_groups.get(name)
    if g:
        return g
    g = bpy.data.node_groups.new(name, "ShaderNodeTree")
    g.interface.new_socket("In", in_out="INPUT", socket_type="NodeSocketColor")
    g.interface.new_socket("Out", in_out="OUTPUT", socket_type="NodeSocketColor")
    b = NB(g)
    gi, go = b.node("NodeGroupInput"), b.node("NodeGroupOutput")
    cur = gi.outputs[0]
    for a, c in pairs.items():
        sub = b.vmath("SUBTRACT", gi.outputs[0], U.hex_lin(a)[:3])
        d = b.vmath("DOT_PRODUCT", sub.outputs[0], sub.outputs[0]).outputs[1]
        cur = b.mix(cur, U.hex_lin(c), b.math("LESS_THAN", d, 0.002))
    b.put(go.inputs[0], cur)
    return g


# ---------------------------------------------------------------- per-zone configuration
def zone_cfg(S, zone, role):
    sh, co, ma, sp = S["shading"], S["colour"], S["materials"], S["space"]
    keep = {"keep": 1.0, "flatten": 0.0, "blend": ma["texture_keep"]}[ma["albedo"]]
    E = dict(model=sh["model"], steps=sh["steps"], sat=co["saturation"], val=co["value"], tint=co["tint"], tint_amt=1.0,
             keep=keep, mottle=0.0, haze=sp["haze_strength"], ground_colour=None)
    if zone == "bg":
        mode = sp["background"]
        if mode in ("simplified", "painted_flat"):
            E.update(steps=sp["bg_steps"], keep=sp["bg_texture_keep"], mottle=sp["bg_mottle"])
            E["sat"] *= sp["bg_saturation"]
            E["val"] *= sp["bg_value"]
            if mode == "painted_flat" and sh["model"] != "pbr":
                E["model"] = "flat"
        if sp["bg_tint_amount"] > 0:
            E["tint"], E["tint_amt"] = sp["bg_tint"], sp["bg_tint_amount"]
        E["haze"] = min(1.0, E["haze"] * sp["bg_haze_boost"])
        if role == "ground":
            E["keep"] = {"keep": 1.0, "flatten": 0.0, "blend": sp["bg_texture_keep"]}[sp["ground_albedo"]] if sp["ground_albedo"] != "keep" else E["keep"]
            E["ground_colour"] = sp["ground_colour"]
    if role == "eye" and E["model"] != "pbr":
        E.update(model="flat", keep=1.0, mottle=0.0)
    return E


def needs_build(E):
    return E["model"] != "pbr"


# ---------------------------------------------------------------- the material

def _obj_noise(b, freq, detail, rough=0.5):
    nz = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = freq, detail, rough
    b.put(nz.inputs["Vector"], b.node("ShaderNodeTexCoord").outputs["Object"])
    return nz.outputs["Fac"]


def _bump_normal(b, ma):
    """Normal output of a Bump node, or None. Legacy (bump_lump = bump_print = 0): fine noise only. Sculpt mode: height field in metres = fine micro relief
    + large soft lumps (low-frequency noise) + sparse finger-print dents (voronoi bowls on ~30 % of the cells), all in OBJECT space."""
    fine, lump, prt = ma["bump_strength"], ma.get("bump_lump", 0.0), ma.get("bump_print", 0.0)
    if fine <= 0 and lump <= 0 and prt <= 0:
        return None
    bump = b.node("ShaderNodeBump")
    if lump <= 0 and prt <= 0:
        bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = fine, 0.02
        b.put(bump.inputs["Height"], _obj_noise(b, ma["bump_scale"], 4.0))
        return bump.outputs[0]
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = 1.0, 1.0
    h = 0.0
    if fine > 0:
        h = b.math("MULTIPLY", b.math("SUBTRACT", _obj_noise(b, ma["bump_scale"], 3.0), 0.5), fine * 0.005)
    if lump > 0:
        hl = b.math("MULTIPLY", b.math("SUBTRACT", _obj_noise(b, ma["bump_lump_scale"], 3.0, 0.55), 0.5), lump * 0.03)
        h = hl if isinstance(h, float) else b.math("ADD", h, hl)
    if prt > 0:
        v = b.node("ShaderNodeTexVoronoi", feature="F1")
        v.inputs["Scale"].default_value, v.inputs["Randomness"].default_value = 100.0 / ma["bump_print_cm"], 1.0
        b.put(v.inputs["Vector"], b.node("ShaderNodeTexCoord").outputs["Object"])
        sep = b.node("ShaderNodeSeparateColor")
        b.put(sep.inputs[0], v.outputs["Color"])
        pick = b.math("GREATER_THAN", sep.outputs[0], 0.7)
        mr = b.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        mr.clamp = True
        b.put(mr.inputs["Value"], v.outputs["Distance"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.0, 0.5
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, 0.0
        dent = b.math("MULTIPLY", b.math("MULTIPLY", mr.outputs[0], pick), -prt * 0.004)
        h = dent if isinstance(h, float) else b.math("ADD", h, dent)
    b.put(bump.inputs["Height"], h)
    return bump.outputs[0]


def _ao_factor(b, dist):
    """1 = open, 0 = fully occluded (EEVEE horizon-scan AO node)."""
    ao = b.node("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = dist
    return ao.outputs["AO"]

def ovr_colour(ovr, S):
    """Per-object colour override: hex, '@ink' (line colour) or '@lip' (second palette colour). Overridden colours bypass palette snapping/pairs."""
    c = (ovr or {}).get("colour")
    if not c:
        return None
    return {"@ink": S["line"]["colour"], "@lip": S["colour"]["palette"][1], "@paper": S["colour"]["palette"][0]}.get(c, c)


def build_decal(orig, S):
    """Texture decal (drawn face features): straight-alpha image -> Emission, no shading, no palette (the PNG is already drawn in style colours)."""
    img = next((n.image for n in _iter_nodes(orig.node_tree) if n.type == "TEX_IMAGE" and n.image), None) if orig.use_nodes else None
    mat = bpy.data.materials.new("cs_%s_decal" % orig.name)
    mat.use_nodes = True
    b = NB(mat.node_tree)
    tex = b.node("ShaderNodeTexImage", image=img, interpolation="Linear", extension="EXTEND")
    em, tr, mx, out = b.node("ShaderNodeEmission"), b.node("ShaderNodeBsdfTransparent"), b.node("ShaderNodeMixShader"), b.node("ShaderNodeOutputMaterial")
    b.put(em.inputs[0], tex.outputs["Color"])
    b.put(mx.inputs[0], tex.outputs["Alpha"])
    b.put(mx.inputs[1], tr.outputs[0])
    b.put(mx.inputs[2], em.outputs[0])
    b.put(out.inputs[0], mx.outputs[0])
    return mat


def build_material(orig, role, zone, S, aspect, ovr=None):
    E = zone_cfg(S, zone, role)
    oc = ovr_colour(ovr, S)
    if ovr and ovr.get("flat"):
        E["model"] = "flat"
    sh, co, ma = S["shading"], S["colour"], S["materials"]
    # Eyes: keep the asset's own node tree (MPFB eye texture does not survive being re-sampled by a fresh Image Texture node)
    # and feed its lit Principled result (ShaderToRGB) into the style pipeline instead of an albedo.
    eye_copy = role == "eye" and orig.use_nodes and orig.node_tree is not None and any(n.type == "BSDF_PRINCIPLED" for n in orig.node_tree.nodes)
    if eye_copy:
        mat = orig.copy()
        mat.name = "cs_%s_%s" % (orig.name, zone)
    else:
        mat = bpy.data.materials.new("cs_%s_%s" % (orig.name, zone))
        mat.use_nodes = True
    mat.use_backface_culling = False
    b = NB(mat.node_tree, clear=not eye_copy)
    out_node = None
    img, base = find_albedo(orig)
    if E["ground_colour"]:
        img, base = None, U.hex_lin(E["ground_colour"])
    alpha_tex = None
    # --- albedo
    if eye_copy:
        nodes = mat.node_tree.nodes
        out_node = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
        pr = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        for l in list(out_node.inputs[0].links):
            mat.node_tree.links.remove(l)
        s2r0 = b.node("ShaderNodeShaderToRGB")
        mat.node_tree.links.new(pr.outputs[0], s2r0.inputs[0])
        col, avg = b.vmath("SCALE", s2r0.outputs[0], scale=1.55).outputs[0], (0.8, 0.8, 0.78, 1.0)  # MPFB sclera is grey: lift to an eye-white
    elif img is not None:
        tex = b.node("ShaderNodeTexImage", image=img)
        avg = avg_colour(img)
        col = tex.outputs["Color"]
        if role in U.ALPHA_ROLES:
            alpha_tex = tex.outputs["Alpha"]
        if E["keep"] <= 0.001:
            col = avg
        elif E["keep"] < 0.999:
            col = b.mix(avg, col, E["keep"])
    else:
        col = avg = base
    # --- colour ops
    if abs(E["sat"] - 1) > 1e-3 or abs(E["val"] - 1) > 1e-3 or abs(co["hue_shift"]) > 1e-3:
        hs = b.node("ShaderNodeHueSaturation")
        hs.inputs["Hue"].default_value, hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = 0.5 + co["hue_shift"], E["sat"], E["val"]
        b.put(hs.inputs["Color"], col)
        col = hs.outputs[0]
    if abs(co["contrast"] - 1) > 1e-3:
        bc = b.node("ShaderNodeBrightContrast")
        bc.inputs["Contrast"].default_value = (co["contrast"] - 1) * 1.5
        b.put(bc.inputs["Color"], col)
        col = bc.outputs[0]
    if E["tint"].upper() != "#FFFFFF":
        col = b.mix(col, U.hex_lin(E["tint"]), 1.0 if E["tint_amt"] >= 1 else E["tint_amt"], "MULTIPLY" if E["tint_amt"] >= 1 else "MIX")
    # --- role remap
    rc = oc or co["role_colours"].get(role) or (co["role_colours"].get("prop") if role in ("foliage", "wood", "stone") else None)
    detail = (ovr or {}).get("detail", co["role_detail"])
    if (oc or co["mode"] == "remap") and rc and role != "eye":
        avg_l = max(U.lum(avg), 0.02)
        ratio = b.math("DIVIDE", b.bw(col), avg_l)
        f = b.math("ADD", b.math("MULTIPLY", b.math("SUBTRACT", ratio, 1.0), detail), 1.0)
        f = b.math("MINIMUM", b.math("MAXIMUM", f, 0.25), 2.5)
        col = b.vmath("SCALE", U.hex_lin(rc)[:3], scale=f).outputs[0]
        remapped = True
    else:
        remapped = False
    use_pair = bool(not oc and co["shadow_rule"] == "palette_pair" and co["shadow_pairs"] and co["mode"] in ("snap", "remap") and E["model"] in ("cel", "smooth_toon", "painterly"))
    keep_native = co["mode"] == "remap" and role in U.CHAR_ROLES  # remap leaves unlisted character roles (eyes, cloth...) native
    do_snap_a = co["mode"] in ("snap", "remap") and ((co["snap_stage"] == "albedo" and not remapped and not keep_native) or use_pair) and not oc
    do_snap_f = co["mode"] in ("snap", "remap") and co["snap_stage"] == "final" and not use_pair and not oc

    def snap(c):
        g = b.node("ShaderNodeGroup", node_tree=snap_group(co["palette"]))
        b.put(g.inputs[0], c)
        return g.outputs[0]
    if do_snap_a:
        col = snap(col)
    if ma.get("wash_unevenness", 0.0) > 0 and role != "eye":  # watercolour: pigment density 1 -> paper (white) .. 1.3 x colour, low-frequency
        d = b.math("ADD", b.math("MULTIPLY", b.math("SUBTRACT", _obj_noise(b, ma["wash_scale"], 2.0, 0.6), 0.5), ma["wash_unevenness"] * 1.1), 1.0)
        wm = b.node("ShaderNodeMix", data_type="RGBA", blend_type="MIX", clamp_factor=False, clamp_result=True)
        b.put(wm.inputs[0], d)
        b.put(wm.inputs[6], (1, 1, 1, 1))
        b.put(wm.inputs[7], col)
        col = wm.outputs[2]
    if E["mottle"] > 0:
        nz = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.6, 3.0
        b.put(nz.inputs["Vector"], b.node("ShaderNodeTexCoord").outputs["Object"])
        m = b.math("ADD", b.math("MULTIPLY", b.math("SUBTRACT", nz.outputs["Fac"], 0.5), E["mottle"] * 1.6), 1.0)
        col = b.mix(col, m, 1.0, "MULTIPLY")
    # --- shading
    shade_depth = 0.0
    model = E["model"]
    c_dark, c_light = U.hex_lin(sh["shadow_multiplier"]), tuple(min(x * sh["light_gain"], 1.6) for x in U.hex_lin(sh["light_multiplier"])[:3]) + (1.0,)
    sss = bool(role in sh.get("sss_roles", ["skin"]) and sh.get("sss_colour"))
    if sss:  # warm sub-surface transfer: skin shadow colour of its own (see schema shading.sss_colour)
        c_dark = U.hex_lin(sh["sss_colour"])
    if model in ("cel", "smooth_toon", "painterly"):
        diff = b.node("ShaderNodeBsdfDiffuse")
        diff.inputs["Color"].default_value = (1, 1, 1, 1)
        bump_n = _bump_normal(b, ma)
        if bump_n is not None:
            b.put(diff.inputs["Normal"], bump_n)
        s2r = b.node("ShaderNodeShaderToRGB")
        b.put(s2r.inputs[0], diff.outputs[0])
        inten = b.bw(s2r.outputs[0])
        if model == "painterly":
            nz = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
            nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 22.0, 4.0
            b.put(nz.inputs["Vector"], b.node("ShaderNodeTexCoord").outputs["Object"])
            inten = b.math("ADD", inten, b.math("MULTIPLY", b.math("SUBTRACT", nz.outputs["Fac"], 0.5), 0.22))
        n, lo, hi = max(E["steps"], 1), sh["threshold_low"], max(sh["threshold_high"], sh["threshold_low"] + 0.05)
        soft = sh["softness"] if model != "cel" else 0.0
        if model == "smooth_toon":
            soft = max(soft, 0.35)
        w = 0.002 + soft * (hi - lo) / (2 * n)
        cols = [U.lerp(c_dark, c_light, i / max(n - 1, 1)) for i in range(n)] if n > 1 else [c_light]
        if sss and n > 1:  # geometric mix, weight of the dark tint (1-t)^2: the upper stops stay on the lit colour (no burnt, over-saturated skin), the warm chroma sits in the lower stops
            cols = [tuple(max(c_dark[k], 1e-3) ** ((1 - i / (n - 1)) ** 2) * max(c_light[k], 1e-3) ** (1 - (1 - i / (n - 1)) ** 2) for k in range(3)) + (1.0,) for i in range(n)]
        stops = [(0.0, cols[0])]
        for k in range(n - 1):
            bnd = lo + (hi - lo) * (k + 1) / n
            stops += [(max(bnd - w, 0.001 + 0.0001 * k), cols[k]), (min(bnd + w, 0.999), cols[k + 1])]
        stops.append((1.0, cols[-1]))
        stops = [stops[0]] + sorted(stops[1:-1], key=lambda s: s[0]) + [stops[-1]]
        shade = b.ramp(inten, stops)
        if ma["overlay_type"] in ("halftone", "hatch") or use_pair:
            den = max(U.lum(c_light) - U.lum(c_dark), 0.02)
            shade_depth = b.math("MULTIPLY", b.math("SUBTRACT", U.lum(c_light), b.bw(shade), True), 1.0 / den, True)
        if use_pair:  # palette pair: lit colour -> its shadow partner by shade depth (strict palette)
            pg = b.node("ShaderNodeGroup", node_tree=pair_group(co["shadow_pairs"]))
            b.put(pg.inputs[0], col)
            col = b.mix(col, pg.outputs[0], shade_depth)
        else:
            if sss and sh.get("sss_hue_shift_deg", 0.0) > 0:  # shadow hue turns toward red by up to sss_hue_shift_deg (weight 1 on light skin, 0.3 on dark skin: deep skins keep a brown, not red, shadow)
                den_s = max(U.lum(c_light) - U.lum(c_dark), 0.02)
                depth_s = b.math("MULTIPLY", b.math("SUBTRACT", U.lum(c_light), b.bw(shade), True), 1.0 / den_s, True)
                hs = b.node("ShaderNodeHueSaturation")
                b.put(hs.inputs["Hue"], b.math("SUBTRACT", 0.5, b.math("MULTIPLY", b.math("MULTIPLY", b.math("POWER", depth_s, 0.45), b.math("MAXIMUM", b.math("MULTIPLY", b.math("SUBTRACT", b.bw(col), 0.08), 2.2, True), 0.2)), sh["sss_hue_shift_deg"] / 360.0)))
                b.put(hs.inputs["Color"], col)
                col = hs.outputs[0]
            col = b.mix(col, shade, 1.0, "MULTIPLY")
    # --- ambient occlusion / contact shading, tinted with the shadow colour
    Lq = S["light"]
    if Lq["ao_strength"] > 0 and model != "flat" and role != "eye":
        occl = b.math("SUBTRACT", 1.0, _ao_factor(b, Lq["ao_bg_distance_m"] if zone == "bg" else Lq["ao_distance_m"]), True)
        col = b.mix(col, b.mix(col, c_dark, 1.0, "MULTIPLY"), b.math("MULTIPLY", occl, Lq["ao_strength"]))
    # --- rim and specular
    if model != "flat" and sh["rim_strength"] > 0:
        lw = b.node("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.5
        r = b.ramp(lw.outputs["Facing"], [(1 - sh["rim_width"], (0, 0, 0, 1)), (min(1 - sh["rim_width"] + 0.06, 0.999), (1, 1, 1, 1))])
        col = b.mix(col, U.hex_lin(sh["rim_colour"]), b.math("MULTIPLY", b.bw(r), sh["rim_strength"]), "ADD")

    def spec(rough, thr, strength, hard):
        g = b.node("ShaderNodeBsdfGlossy")
        g.inputs["Roughness"].default_value = rough
        s = b.node("ShaderNodeShaderToRGB")
        b.put(s.inputs[0], g.outputs[0])
        stops = [(thr, (0, 0, 0, 1)), (thr + (0.02 if hard else thr * 1.2), (1, 1, 1, 1))]
        return b.math("MULTIPLY", b.bw(b.ramp(b.bw(s.outputs[0]), stops)), strength)
    if role == "eye" and ma["eye_highlight"] > 0:
        col = b.mix(col, (1, 1, 1, 1), spec(0.04, 1.2, ma["eye_highlight"], True), "ADD")
    elif model != "flat" and sh["spec_style"] != "none":
        col = b.mix(col, (1, 1, 1, 1), spec(0.12 + 0.5 * sh["spec_size"], 1.0, sh["spec_strength"], sh["spec_style"] == "hard"), "ADD")
    if do_snap_f:
        col = snap(col)
    # --- overlay
    ot, amt = ma["overlay_type"], ma["overlay_amount"]
    if ot != "none" and amt > 0 and role != "eye":
        col = _overlay(b, col, ot, amt, ma, aspect, shade_depth, S)
    if co["black_lift"] > 0:
        col = b.mix(col, (1, 1, 1, 1), co["black_lift"])
    # --- haze by camera distance
    if E["haze"] > 0:
        sp = S["space"]
        cd = b.node("ShaderNodeCameraData")
        f = b.math("MULTIPLY", b.math("DIVIDE", b.math("SUBTRACT", cd.outputs["View Distance"], sp["haze_start_m"]), sp["haze_depth_m"], True), E["haze"], True)
        col = b.mix(col, U.hex_lin(sp["haze_colour"]), f)
    # --- output
    em = b.node("ShaderNodeEmission")
    out = out_node or b.node("ShaderNodeOutputMaterial")
    b.put(em.inputs[0], col)
    if alpha_tex is not None:
        tr, mx = b.node("ShaderNodeBsdfTransparent"), b.node("ShaderNodeMixShader")
        b.put(mx.inputs[0], b.math("GREATER_THAN", alpha_tex, 0.5))
        b.put(mx.inputs[1], tr.outputs[0])
        b.put(mx.inputs[2], em.outputs[0])
        b.put(out.inputs[0], mx.outputs[0])
    else:
        b.put(out.inputs[0], em.outputs[0])
    return mat


def _overlay(b, col, ot, amt, ma, aspect, depth, S):
    res_y = S.get("_res_y", 540)
    sc = ma["overlay_scale"]
    tc = b.node("ShaderNodeTexCoord")
    scr = ma["overlay_space"] == "screen"
    vec = tc.outputs["Window" if scr else "Object"]
    if scr:
        mp = b.node("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (aspect, 1.0, 1.0)
        b.put(mp.inputs[0], vec)
        vec = mp.outputs[0]

    def noise(freq, detail=0.0):
        n = b.node("ShaderNodeTexNoise", noise_dimensions="3D")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = freq, detail
        b.put(n.inputs["Vector"], vec)
        return n.outputs["Fac"]
    fine = (res_y / 1.6 if scr else 220.0) / sc
    if ot == "grain":
        m = b.math("ADD", b.math("MULTIPLY", b.math("SUBTRACT", noise(fine, 1.0), 0.5), 3.0 * amt), 1.0)
    elif ot == "paper":
        blotch = b.math("MULTIPLY", b.math("SUBTRACT", noise(5.0 / sc, 2.0), 0.5), 1.4 * amt)
        fibre = b.math("MULTIPLY", b.math("SUBTRACT", noise(fine * 0.6, 5.0), 0.5), 2.6 * amt)
        m = b.math("ADD", b.math("ADD", blotch, fibre), 1.0)
    elif ot == "canvas":
        ws = []
        for d in ("X", "Y"):
            w = b.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction=d, wave_profile="SIN")
            w.inputs["Scale"].default_value, w.inputs["Distortion"].default_value, w.inputs["Detail"].default_value = (res_y / 9.0 if scr else 160.0) / sc, 1.2, 2.0
            b.put(w.inputs["Vector"], vec)
            ws.append(w.outputs["Fac"])
        weave = b.math("MULTIPLY", b.math("ADD", ws[0], ws[1]), 0.5)
        m = b.math("ADD", b.math("MULTIPLY", b.math("SUBTRACT", weave, 0.5), 1.8 * amt), 1.0)
    else:  # halftone / hatch: ink grows with shadow depth
        if ot == "halftone":
            v = b.node("ShaderNodeTexVoronoi", feature="F1")
            v.inputs["Scale"].default_value = (res_y / 7.0 if scr else 90.0) / sc
            b.put(v.inputs["Vector"], vec)
            dist = v.outputs["Distance"]
            mask = b.math("LESS_THAN", dist, b.math("MULTIPLY", depth, 0.55))
        else:
            mp2 = b.node("ShaderNodeMapping")
            mp2.inputs["Rotation"].default_value = (0, 0, 0.785)
            mp2.inputs["Scale"].default_value = (1, 1, 1)
            b.put(mp2.inputs[0], vec)
            w = b.node("ShaderNodeTexWave", wave_type="BANDS", bands_direction="X", wave_profile="SAW")
            w.inputs["Scale"].default_value = (res_y / 8.0 if scr else 70.0) / sc
            b.put(w.inputs["Vector"], mp2.outputs[0])
            mask = b.math("LESS_THAN", w.outputs["Fac"], b.math("MULTIPLY", depth, 0.7))
        return b.mix(col, U.hex_lin(ma["overlay_colour"]), b.math("MULTIPLY", mask, amt))
    return b.mix(col, m, 1.0, "MULTIPLY")


# ---------------------------------------------------------------- apply / restore
def restore_materials(scene):
    for o in scene.objects:
        orig = o.get("cs_orig")
        if o.type == "MESH" and orig:
            names = json.loads(orig)
            for i, nm in enumerate(names):
                if i < len(o.material_slots):
                    o.material_slots[i].material = bpy.data.materials.get(nm)
    for m in [m for m in bpy.data.materials if m.name.startswith("cs_")]:
        bpy.data.materials.remove(m)
    for g in [g for g in bpy.data.node_groups if g.name.startswith("cs_snap_") and g.users == 0]:
        bpy.data.node_groups.remove(g)


def apply_materials(scene, S):
    """Replace materials on all meshes except cs_hull ink slots. Returns number of materials built."""
    aspect = scene.render.resolution_x / scene.render.resolution_y
    S["_res_y"] = scene.render.resolution_y
    cache, built = {}, 0
    for o in scene.objects:
        if o.type != "MESH" or not len(o.material_slots):
            continue
        if not o.get("cs_orig"):
            o["cs_orig"] = json.dumps([s.material.name if s.material else "" for s in o.material_slots])
        for i, nm in enumerate(json.loads(o["cs_orig"])):
            orig = bpy.data.materials.get(nm)
            if orig is None or i >= len(o.material_slots):
                continue
            role = U.guess_role(o, orig)
            zone = "bg" if role in U.BG_ROLES else "fg"
            ovr = json.loads(o["cs_ovr"]) if o.get("cs_ovr") else None
            if role == "decal":
                key = (nm, "decal")
                if key not in cache:
                    cache[key] = build_decal(orig, S)
                    built += 1
                o.material_slots[i].material = cache[key]
                continue
            if role == "prop":
                img0, base0 = find_albedo(orig)
                role = "prop" if img0 is not None else U.prop_kind(base0)
            if not needs_build(zone_cfg(S, zone, role)):
                continue
            key = (nm, zone, role, o.get("cs_ovr"))
            if key not in cache:
                cache[key] = build_material(orig, role, zone, S, aspect, ovr)
                built += 1
            o.material_slots[i].material = cache[key]
    return built
