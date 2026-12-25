"""Variant B: drawn face features as a texture decal. A grid in the front plane (xz) is ray-cast onto skin + eyeballs (so it bridges the eye holes), pushed out 1 mm,
skinned/baked like any head member. UV = planar xz, so textures are drawn in a clean frontal layout (see cf_tex.py). Textures: one per (style, emotion)."""
import json
import os

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

import cf_core as C
import cf_head as H
import cf_parts as P

NX, NZ = 92, 100


def build_decal(base, eyes):
    arm, L, R, t, Pa = H.frame(base)
    U, zc, hh, yc = L["U"], L["z_chin"], L["hh"], L["yc"]
    n = len(Pa)
    body = H.body_mask(base, n)
    me = base.data
    polys, keep = [], []
    for p in me.polygons:
        vs = list(p.vertices)
        if all(body[i] and Pa[i, 2] > zc - 0.14 * hh and Pa[i, 1] < yc + 0.2 * hh for i in vs):
            polys.append(vs)
    Re, te = C.to_arm(eyes, arm)
    E = C.coords(eyes) @ Re.T + te
    off = n
    for p in eyes.data.polygons:
        polys.append([off + i for i in p.vertices])
    bvh = BVHTree.FromPolygons([tuple(v) for v in np.vstack([Pa, E])], polys, epsilon=0.0)
    xm, zlo, zhi = 0.50 * hh, zc - 0.05 * hh, zc + 0.80 * hh
    xs, zs = np.linspace(-xm, xm, NX), np.linspace(zlo, zhi, NZ)
    from mathutils import Vector
    V, idx = [], -np.ones((NZ, NX), int)
    y0 = yc - 3 * hh
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            h = bvh.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))
            if h[0] is not None and h[1].y < -0.25:
                idx[j, i] = len(V)
                V.append(np.array(h[0]) + np.array(h[1]) * 0.0012 * U)
    F = [(idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]) for j in range(NZ - 1) for i in range(NX - 1)
         if min(idx[j, i], idx[j, i + 1], idx[j + 1, i], idx[j + 1, i + 1]) >= 0]
    V = np.array(V)
    uvs = np.array([((x + xm) / (2 * xm), (z - zlo) / (zhi - zlo)) for j, z in enumerate(zs) for i, x in enumerate(xs) if idx[j, i] >= 0])
    mat = bpy.data.materials.new("cf_decal_" + base.name)
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    mat.node_tree.links.new(tex.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    mat.use_fake_user = True
    o = P.mesh_obj("cf_decal", H.to_local(R, t, V).tolist(), [tuple(int(v) for v in f) for f in F], mat, "decal", base)
    o["cf_role"], o["cf_part"], o["cf_mat"] = "decal", "B", mat.name
    layer = o.data.uv_layers.new(name="cf_front")
    vi = np.empty(len(o.data.loops), np.int32)
    o.data.loops.foreach_get("vertex_index", vi)
    layer.data.foreach_set("uv", uvs[vi].ravel())
    o.data.uv_layers.active = layer
    layer.active_render = True
    H.skin_follow(base, o, H.to_local(R, t, V))
    base["cf_decal_box"] = [float(-xm), float(xm), float(zlo), float(zhi)]
    return o


def tex_spec(base):
    """Landmarks in texture pixels (N x N, row 0 = top) for cf_tex.py."""
    arm, L, R, t, Pa = H.frame(base)
    x0, x1, z0, z1 = base["cf_decal_box"]
    N = 1024
    Hp = int(round(N * (z1 - z0) / (x1 - x0)))
    px = lambda x: (x - x0) / (x1 - x0) * N  # noqa: E731
    py = lambda z: (1 - (z - z0) / (z1 - z0)) * Hp  # noqa: E731
    Pm, Pn = Pa[int(base["cf_mouth_i"])], Pa[int(base["cf_nose_i"])]
    nb = np.array(L["nose_base"])
    return dict(W=N, H=Hp, eyes=[[s, px(c[0]), py(c[2])] for s, c in L["eye"]], re=L["re"] / (x1 - x0) * N, nose=[px(nb[0]), py(nb[2])],
                mouth=[px(Pm[0]), py(Pm[2])], hh=L["hh"] / (x1 - x0) * N, iris=list(base["cf_iris"]), brow=list(base["cf_brow_rgb"]), key=base.get("cf_key"))


def load_images(base, style, folder):
    dec = next(o for o in C.family(base)[1] if o.get("cf_role") == "decal")
    for emo in ("neutral", "surprise", "laugh"):
        path = os.path.join(folder, style, "%s_%s.png" % (base["cf_key"], emo))
        nm = "cf_dec_%s_%s_%s" % (base["cf_key"], style, emo)
        img = bpy.data.images.get(nm) or bpy.data.images.load(path)
        img.name = nm
        img.alpha_mode = "STRAIGHT"
        img.reload()
        img.use_fake_user = True
        dec["cf_img_" + emo] = nm
