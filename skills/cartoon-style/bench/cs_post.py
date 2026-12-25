"""Layer 8: compositor chain (Blender 5.x node-group compositor). Order: Kuwahara -> exposure/contrast/saturation/split-tone
-> bloom -> chromatic -> posterize -> paper grain -> vignette -> Group Output. Grain / vignette are procedural numpy images (seeded)."""
import bpy
import numpy as np

import cs_util as U

NAME = "cs_comp"


def clear_post(scene):
    scene.compositing_node_group = None
    for g in [g for g in bpy.data.node_groups if g.name.startswith(NAME)]:
        bpy.data.node_groups.remove(g)
    for i in [i for i in bpy.data.images if i.name.startswith("cs_post_")]:
        bpy.data.images.remove(i)


def _img(name, arr):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True, is_data=True)
    rgba = np.ones((h, w, 4), np.float32)
    rgba[..., :3] = arr[..., None] if arr.ndim == 2 else arr
    im.pixels.foreach_set(rgba.ravel())
    return im


def _blur(a, sigma):
    f = np.fft.fftfreq(a.shape[0])[:, None] ** 2 + np.fft.fftfreq(a.shape[1])[None, :] ** 2
    return np.real(np.fft.ifft2(np.fft.fft2(a) * np.exp(-f * (2 * np.pi * sigma) ** 2 / 2)))


def grain_array(w, h, P, seed=11):
    rng = np.random.default_rng(seed)
    k = P["grain_scale"]
    fine = _blur(rng.standard_normal((h, w)), 0.55 * k)
    fine /= max(fine.std(), 1e-6)
    out = 1.0 + P["grain_amount"] * 0.11 * fine
    if P["grain_blotch"] > 0:
        blot = _blur(rng.standard_normal((h, w)), 14.0 * k)
        blot /= max(blot.std(), 1e-6)
        fibre = _blur(rng.standard_normal((h, w)), 2.2 * k)
        fibre /= max(fibre.std(), 1e-6)
        out = out + P["grain_blotch"] * (0.05 * blot + 0.04 * fibre)
    return np.clip(out, 0.0, 1.6).astype(np.float32)


def vignette_array(w, h, strength):
    y, x = np.mgrid[0:h, 0:w]
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / np.sqrt(2)
    t = np.clip((r - 0.35) / 0.65, 0, 1)
    return (1.0 - strength * 0.55 * t * t * (3 - 2 * t)).astype(np.float32)


def _menu(sock, value):
    try:
        sock.default_value = value
    except Exception as e:  # pragma: no cover
        print("POST menu '%s' <- %r failed: %s" % (sock.name, value, str(e)[:80]))


_EDGE = {}


def edge_darkening(ng, N, L, cur_sock, P):
    """Pigment pooling: E = soft mask of colour-patch edges (|img - blur(img)| thresholded, then blurred by edge_width_px) ; out = img + E * k * (img*img - img)
    (img^2 = deeper, more saturated version of the same colour, so the rim is a darker pigment, never grey). Result socket in _EDGE['out']."""
    w = float(P["edge_width_px"])

    def blur(sock, px):
        b_ = N("CompositorNodeBlur")
        _menu(b_.inputs["Type"], "Gaussian")
        b_.inputs["Size"].default_value = (px, px)
        L(sock, b_.inputs["Image"])
        return b_.outputs["Image"]
    lo = blur(cur_sock, 2.0 * w)
    df = N("ShaderNodeMix")
    df.data_type, df.blend_type = "RGBA", "DIFFERENCE"
    df.inputs[0].default_value = 1.0
    L(cur_sock, df.inputs[6])
    L(lo, df.inputs[7])
    bw = N("CompositorNodeRGBToBW")
    L(df.outputs[2], bw.inputs["Image"])
    mr = N("ShaderNodeMapRange")
    mr.clamp = True
    L(bw.outputs["Val"], mr.inputs["Value"])
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.012, 0.07
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
    em = blur(mr.outputs[0], 0.8 * w)
    sq = N("ShaderNodeMix")
    sq.data_type, sq.blend_type = "RGBA", "MULTIPLY"
    sq.inputs[0].default_value = 1.0
    L(cur_sock, sq.inputs[6])
    L(cur_sock, sq.inputs[7])
    fac = N("ShaderNodeMath")
    fac.operation, fac.use_clamp = "MULTIPLY", True
    L(em, fac.inputs[0])
    fac.inputs[1].default_value = float(P["edge_darkening"])
    out = N("ShaderNodeMix")
    out.data_type, out.blend_type = "RGBA", "MIX"
    L(fac.outputs[0], out.inputs[0])
    L(cur_sock, out.inputs[6])
    L(sq.outputs[2], out.inputs[7])
    _EDGE["out"] = out.outputs[2]


def apply_post(scene, S):
    P = S["post"]
    clear_post(scene)
    scene.view_settings.view_transform = P["view_transform"]
    scene.view_settings.look = "None"
    active = any((P["kuwahara_size"] > 0, P["bloom_strength"] > 0, P["grain_amount"] > 0, P["grain_blotch"] > 0, P["vignette"] > 0,
                  P["chromatic"] > 0, P["posterize"] > 0, abs(P["exposure"]) > 1e-3, abs(P["contrast"]) > 1e-3, abs(P["saturation"] - 1) > 1e-3,
                  P["tint_strength"] > 0, P["edge_darkening"] > 0))
    scene.render.use_compositing = active
    if not active:
        return False
    ng = bpy.data.node_groups.new(NAME, "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = ng
    N, L = ng.nodes.new, ng.links.new
    rl = N("CompositorNodeRLayers")
    cur = rl.outputs["Image"]
    w, h = scene.render.resolution_x, scene.render.resolution_y

    def chain(node, inname="Image", outname="Image"):
        nonlocal cur
        L(cur, node.inputs[inname])
        cur = node.outputs[outname]

    def mulc(colour_sock_or_rgba):
        nonlocal cur
        m = N("ShaderNodeMix")
        m.data_type, m.blend_type = "RGBA", "MULTIPLY"
        m.inputs[0].default_value = 1.0
        L(cur, m.inputs[6])
        if isinstance(colour_sock_or_rgba, tuple):
            m.inputs[7].default_value = colour_sock_or_rgba
        else:
            L(colour_sock_or_rgba, m.inputs[7])
        cur = m.outputs[2]
    if P["kuwahara_size"] > 0:
        k = N("CompositorNodeKuwahara")
        _menu(k.inputs["Type"], "Anisotropic")
        k.inputs["Size"].default_value = float(P["kuwahara_size"])
        chain(k)
    if abs(P["exposure"]) > 1e-3:
        g = 2.0 ** P["exposure"]
        mulc((g, g, g, 1.0))
    if abs(P["contrast"]) > 1e-3:
        bc = N("CompositorNodeBrightContrast")
        bc.inputs["Contrast"].default_value = P["contrast"] * 100.0
        chain(bc)
    if abs(P["saturation"] - 1) > 1e-3:
        hs = N("CompositorNodeHueSat")
        hs.inputs["Saturation"].default_value = P["saturation"]
        chain(hs)
    if P["tint_strength"] > 0:
        cb = N("CompositorNodeColorBalance")
        _menu(cb.inputs["Type"], "Lift/Gamma/Gain")
        sh, hi, t = U.hex_lin(P["shadow_tint"]), U.hex_lin(P["highlight_tint"]), P["tint_strength"]
        for nm, target in (("Lift", U.lerp((1, 1, 1, 1), sh, t)), ("Gain", U.lerp((1, 1, 1, 1), hi, t))):
            for s in cb.inputs:
                if s.name == nm and hasattr(s.default_value, "__len__") and len(s.default_value) == 4:
                    s.default_value = target
        chain(cb)
    if P["bloom_strength"] > 0:
        gl = N("CompositorNodeGlare")
        _menu(gl.inputs["Type"], "Bloom")
        gl.inputs["Threshold"].default_value = P["bloom_threshold"]
        gl.inputs["Strength"].default_value = P["bloom_strength"]
        gl.inputs["Size"].default_value = min(P["bloom_size"] / 9.0, 1.0)
        chain(gl)
    if P["chromatic"] > 0:
        ld = N("CompositorNodeLensdist")
        _menu(ld.inputs["Type"], "Screen")
        ld.inputs["Dispersion"].default_value = 0.06 * P["chromatic"]
        chain(ld)
    if P["posterize"] > 0:
        po = N("CompositorNodePosterize")
        po.inputs["Steps"].default_value = P["posterize"]
        chain(po)
    if P["edge_darkening"] > 0:
        edge_darkening(ng, N, L, cur_sock=cur, P=P)
        cur = _EDGE["out"]
    if P["grain_amount"] > 0 or P["grain_blotch"] > 0:
        im = N("CompositorNodeImage")
        im.image = _img("cs_post_grain", grain_array(w, h, P))
        mulc(im.outputs["Image"])
    if P["vignette"] > 0:
        im = N("CompositorNodeImage")
        im.image = _img("cs_post_vignette", vignette_array(w, h, P["vignette"]))
        mulc(im.outputs["Image"])
    go = N("NodeGroupOutput")
    L(cur, go.inputs[0])
    return True
