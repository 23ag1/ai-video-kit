"""Stylized artist-made head (Blender Studio Human Base Meshes, CC0) as the base of the cartoon head, instead of our primitive loft (cf_designed*.py stay untouched).
  Blender -b -P cf_base.py -- prep                   prints landmarks, writes probe_base/_work/landmarks.json
  /usr/local/bin/python3 cf_base.py tex              brows + mouth (+ laugh eye arcs) textures -> probe_base/_work/tex/<emo>.png   (cf_tex strokes)
  Blender -b -P cf_base.py -- render [base|kid]      frames -> probe_base/_work/frames, info_<mode>.json (hull, eye px, profile contours)
Modes: base = head + 3D eyes as the artist made them (bald, no face drawing). kid = the same head warped to ~8 years in code (smooth analytic warp), + hair masses, brows/mouth decal, shoulders from cf_designed2.
Units: head height = 1 (chin = 0, crown = 1), x = character's left, face looks to -y; scaled to metres at the end like cf_designed."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cf_designed as D  # noqa: E402
import cf_designed2 as D2  # noqa: E402

bpy = D.bpy
if bpy is not None:
    import bmesh  # noqa: E402
    from mathutils import Vector  # noqa: E402
    from mathutils.bvhtree import BVHTree  # noqa: E402

BLEND = os.path.expanduser("~/Desktop/cartoon-pipeline/assets/hbm_download/human-base-meshes-bundle-v1.4.1/human_base_meshes_bundle.blend")
OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/form/probe_base")
WORK, TEXD, FR = OUT + "/_work", OUT + "/_work/tex", OUT + "/_work/frames"
EMOS = ("neutral", "surprise", "laugh")
HS, ZCHIN = 0.313, 0.020                      # head height and chin-bottom z of the raw mesh (local metres)
EYE0 = (0.1409, -0.2914, 0.4891)              # raw eye centre (X, Y, W) in head units, left eye (+x); checked against the mesh in prep
MOUTH_W0 = 0.200                              # raw mouth-line height (W), tuned on the render
FACE_TEX = dict(ink="#1C1B26", lip="#E8442C", paper="#F4E9D2")
EYE_COL = dict(sclera="#F4E9D2", iris="#4A2C17", ink="#1C1B26")
KID = dict(name="kid", eye_scale=1.08, lo=0.85, sx=(0.88, 1.05), sy=(0.90, 1.04), neck=0.70, nose=0.34, sock=(0.07, 0.14), lid_shift=0.12)
RAW = dict(name="base")
P_BODY = dict(D2.STORYBOOK, head_w=0.96, neck_len=0.085, sh_half=0.62)


def S(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ the child warp (pure numpy, shared by Blender and the texture stage)
class Warp:
    def __init__(self, K):
        self.K = K
        Wg = np.linspace(-0.4, 1.3, 1701)
        self.Wg = Wg
        if K is KID or K.get("name") == "kid":
            lo = K["lo"]
            base = 1 + (lo - 1) * S(-0.10, 0.05, Wg)
            up = S(0.25, 0.75, Wg)
            cum = lambda g: np.concatenate([[0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(Wg))])  # noqa: E731
            F0, F1 = cum(base), cum(base + (1 - lo) * 0 + up)   # slope = base + hi_extra*up
            i0, i1 = np.searchsorted(Wg, 0.0), np.searchsorted(Wg, 1.0)
            a0, a1 = F1[i1] - F1[i0] - (F0[i1] - F0[i0]), F0[i1] - F0[i0]
            hi = (1.0 - a1) / a0                    # extra slope above the face so that crown stays at 1
            g = base + hi * up
            F = cum(g)
            self.F = F - F[i0]
            self.hi = hi
        else:
            self.F = Wg.copy()

    def zmap(self, W):
        return np.interp(W, self.Wg, self.F)

    def __call__(self, P):
        X, Y, W = (np.asarray(P, float)[..., i].copy() for i in range(3))
        if self.K.get("name") != "kid":
            return np.stack([X, Y, W], -1)
        K = self.K
        ee_x, ee_w = K["sock"]
        for sgn in (1, -1):                       # enlarge the eye sockets (eyes are bigger)
            dx, dw = X - sgn * EYE0[0], W - EYE0[2]
            g = np.exp(-0.5 * (np.hypot(dx / 0.8, dw) / 0.115) ** 2)
            X, W = X + dx * ee_x * g, W + dw * ee_w * g
        gn = np.exp(-0.5 * ((X / 0.17) ** 2 + ((W - K["nose"]) / 0.12) ** 2))   # smaller nose
        yref = -0.48
        Y = np.where(Y < yref, yref + (Y - yref) * (1 - 0.34 * gn), Y)
        X = X * (1 - 0.14 * gn)
        X = X * (1 + 0.09 * S(0.12, 0.30, np.abs(X)) * np.exp(-0.5 * ((W - 0.28) / 0.14) ** 2) * (1 - S(0.36, 0.46, np.abs(X))))   # fuller cheeks, not the ears
        gch = np.exp(-0.5 * ((X / 0.15) ** 2 + ((W - 0.05) / 0.045) ** 2))    # small round chin that still stands out of the lip line
        Y = Y - 0.024 * gch * (Y < 0)
        Wn = self.zmap(W)
        nk = K["neck"] + (1 - K["neck"]) * S(-0.10, 0.05, Wn)
        X = X * (K["sx"][0] + (K["sx"][1] - K["sx"][0]) * S(0.05, 0.60, Wn)) * nk
        Y = Y * (K["sy"][0] + (K["sy"][1] - K["sy"][0]) * S(0.10, 0.65, Wn)) * nk
        return np.stack([X, Y, Wn], -1)

    def eye(self):
        return self(np.array(EYE0))


# ------------------------------------------------------------------ assets
def load_base():
    names = ["GEO-head_stylized", "GEO-head_stylized.eye.L", "GEO-head_stylized.eye.R"]
    with bpy.data.libraries.load(BLEND, link=False) as (src, dst):
        dst.objects = names
    objs = dict(zip(names, list(dst.objects)))          # same order as requested (names may get a .001 suffix on re-append)

    def arr(o):
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        return co.reshape(-1, 3)
    h = objs[names[0]]
    out = dict(hv=arr(h), hf=[tuple(p.vertices) for p in h.data.polygons], hloc=np.array(h.location))
    eyes = []
    for n in names[1:]:
        o = objs[n]
        v = arr(o)
        c = (v.min(0) + v.max(0)) / 2
        eyes.append(dict(c=np.array(o.location) + c - out["hloc"], v=v - c, f=[tuple(p.vertices) for p in o.data.polygons]))
    out["eyes"] = eyes            # [L(+x), R(-x)]
    for o in objs.values():
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    return out


def orient(V, F):
    """Flip winding if the faces point inward (sum of normal . (centroid - mesh centre))."""
    V = np.asarray(V)
    c = V.mean(0)
    s = 0.0
    for f in F[::7]:
        p = V[list(f)]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        s += n @ (p.mean(0) - c)
    return [tuple(f[::-1]) for f in F] if s < 0 else F


def mk_obj(name, V, F, role, rgb=(0.9, 0.7, 0.3), recalc=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(float(c) for c in v) for v in V], [], [tuple(int(i) for i in f) for f in F])
    me.update()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    for p in me.polygons:
        p.use_smooth = True
    m = bpy.data.materials.new("m_" + name)
    m.use_nodes = True
    m.diffuse_color = (*rgb, 1)
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*rgb, 1)
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o["cs_role"] = role
    return o


def bake(o, levels=2):
    md = o.modifiers.new("ss", "SUBSURF")
    md.levels = md.render_levels = levels
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    if not len(me.materials):
        me.materials.append(o.data.materials[0])
    for p in me.polygons:
        p.use_smooth = True
    old = o.data
    o.modifiers.clear()
    o.data = me
    bpy.data.meshes.remove(old)
    me.update()
    return me


def mesh_arrays(o):
    me = o.data
    n = len(me.vertices)
    co, nm = np.empty(n * 3), np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    me.vertices.foreach_get("normal", nm)
    return co.reshape(-1, 3), nm.reshape(-1, 3), [tuple(p.vertices) for p in me.polygons]


# ------------------------------------------------------------------ eye material: procedural iris/pupil/glints on a sphere, toon-shaded
def eye_mat(name, pupil, thr, iris=25.0):
    import cs_util as U
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes, nt.links
    tc, nrm, sep, neg = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeVectorMath"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeMath")
    nrm.operation = "NORMALIZE"
    neg.operation = "MULTIPLY"
    neg.inputs[1].default_value = -1.0
    L.new(tc.outputs["Object"], nrm.inputs[0])
    L.new(nrm.outputs[0], sep.inputs[0])
    L.new(sep.outputs["Y"], neg.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    c = lambda d: math.cos(math.radians(d))  # noqa: E731
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[0].color = 0.0, U.hex_lin(EYE_COL["sclera"])
    e1 = ramp.color_ramp.elements[1]
    e1.position, e1.color = c(iris + 4.5), U.hex_lin(EYE_COL["ink"])
    for pos, col in ((c(iris), EYE_COL["iris"]), (c(pupil), EYE_COL["ink"])):
        ramp.color_ramp.elements.new(pos).color = U.hex_lin(col)
    L.new(neg.outputs[0], ramp.inputs[0])
    diff, s2r, bw, sh = N.new("ShaderNodeBsdfDiffuse"), N.new("ShaderNodeShaderToRGB"), N.new("ShaderNodeRGBToBW"), N.new("ShaderNodeValToRGB")
    L.new(diff.outputs[0], s2r.inputs[0])
    L.new(s2r.outputs[0], bw.inputs[0])
    L.new(bw.outputs[0], sh.inputs[0])
    sh.color_ramp.interpolation = "CONSTANT"
    sh.color_ramp.elements[0].position, sh.color_ramp.elements[0].color = 0.0, (0.88, 0.80, 0.80, 1)
    sh.color_ramp.elements[1].position, sh.color_ramp.elements[1].color = thr, (1, 1, 1, 1)
    mul = N.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    L.new(ramp.outputs[0], mul.inputs[0])
    L.new(sh.outputs[0], mul.inputs[1])
    last = mul.outputs[0]
    for vec, deg in (((-0.20, -0.93, 0.26), 7.0), ((0.22, -0.95, -0.20), 3.6)):
        v = np.array(vec) / np.linalg.norm(vec)
        dot = N.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        dot.inputs[1].default_value = tuple(float(x) for x in v)
        L.new(nrm.outputs[0], dot.inputs[0])
        g = N.new("ShaderNodeValToRGB")
        g.color_ramp.interpolation = "CONSTANT"
        g.color_ramp.elements[0].color = (0, 0, 0, 1)
        g.color_ramp.elements[1].position, g.color_ramp.elements[1].color = c(deg), (1, 1, 1, 1)
        L.new(dot.outputs["Value"], g.inputs[0])
        ad = N.new("ShaderNodeVectorMath")
        ad.operation = "ADD"
        L.new(last, ad.inputs[0])
        L.new(g.outputs[0], ad.inputs[1])
        last = ad.outputs[0]
    em, out = N.new("ShaderNodeEmission"), N.new("ShaderNodeOutputMaterial")
    L.new(last, em.inputs[0])
    L.new(em.outputs[0], out.inputs[0])
    return m


# ------------------------------------------------------------------ hair: scalp cap + a few swept masses (all on the actual head surface, via ray casts)
D2.HAIR["shade"] = "#3E2420"                  # deep brown shade instead of ink: the hair mass stays a mass


def squash(Q, ec, amount=0.85):
    """Laugh: eyes squeezed shut = the socket region collapses vertically around the eye centre (cheeks push up), so there is no hole and no pasted lid."""
    Q = Q.copy()
    for e in ec:
        dx, dw = Q[:, 0] - e[0], Q[:, 2] - e[2]
        g = np.exp(-0.5 * (np.hypot(dx / 0.9, dw) / 0.12) ** 2)
        Q[:, 2] = e[2] + dw * (1 - amount * g)
        Q[:, 0] = Q[:, 0] + dx * 0.03 * g
    return Q


class Surf:
    def __init__(self, bvh, c, H, z0):
        self.bvh, self.c, self.H, self.z0 = bvh, np.array(c, float), H, z0

    def __call__(self, az, el):
        a, e = math.radians(az), math.radians(el)
        d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
        h = self.bvh.ray_cast(Vector(self.c), d)
        if h[0] is None:
            raise RuntimeError("ray miss %s %s" % (az, el))
        S_ = (np.array(h[0]) - np.array([0, 0, self.z0])) / self.H
        N_ = np.array(h[1])
        return S_, N_ / np.linalg.norm(N_)


HAIRLINE = [(0, 34), (25, 32), (50, 22), (75, 12), (95, 6), (120, -4), (150, -14), (180, -26)]   # (azimuth deg, elevation deg above the ray centre) - above the ears, no side tufts
LOCKS = [  # (name, [(az, el)...], half-width, thickness factor, flare, lift, tip exponent) - fringe sweeps to the character's right (-x)
    ("fr_1", [(34, 70), (22, 52), (8, 36), (-16, 22)], 0.17, 1.15, 0.05, 0.05, 1.6),
    ("fr_2", [(14, 74), (8, 54), (-4, 38), (-30, 24)], 0.16, 1.15, 0.05, 0.05, 1.6),
    ("fr_3", [(-6, 76), (-14, 58), (-30, 42), (-52, 28)], 0.15, 1.10, 0.05, 0.04, 1.6),
    ("fr_4", [(50, 66), (44, 50), (36, 38), (22, 26)], 0.15, 1.05, 0.05, 0.04, 1.6),
]


def build_hair(head, surf, H, z0):
    V, Nv, F = mesh_arrays(head)
    c = surf.c
    az = np.degrees(np.arctan2(V[:, 0] - c[0], -(V[:, 1] - c[1])))
    el = np.degrees(np.arctan2(V[:, 2] - c[2], np.hypot(V[:, 0] - c[0], V[:, 1] - c[1])))
    hl = np.interp(np.abs(az), [a for a, _ in HAIRLINE], [e for _, e in HAIRLINE]) + 2.5 * np.sin(np.radians(az) * 5.0)
    above = el - hl
    cen = np.array([V[list(f)].mean(0) for f in F])
    caz = np.degrees(np.arctan2(cen[:, 0] - c[0], -(cen[:, 1] - c[1])))
    cel = np.degrees(np.arctan2(cen[:, 2] - c[2], np.hypot(cen[:, 0] - c[0], cen[:, 1] - c[1])))
    chl = np.interp(np.abs(caz), [a for a, _ in HAIRLINE], [e for _, e in HAIRLINE]) + 2.5 * np.sin(np.radians(caz) * 5.0)
    keep = [i for i in range(len(F)) if cel[i] - chl[i] > 0 and cen[i, 2] > z0 + 0.30 * H]
    used = sorted({v for i in keep for v in F[i]})
    remap = {v: j for j, v in enumerate(used)}
    d = H * (0.006 + 0.054 * S(0, 1, above[used] / 38.0))
    d = d + H * 0.010 * np.sin(np.radians(az[used]) * 3.0 + 1.0) * S(0, 1, above[used] / 30.0)    # broad clumps
    Vc = V[used] + Nv[used] * d[:, None]
    Fc = [tuple(remap[v] for v in F[i]) for i in keep]
    ecount = {}
    for f in Fc:
        for k in range(len(f)):
            e = (min(f[k], f[(k + 1) % len(f)]), max(f[k], f[(k + 1) % len(f)]))
            ecount[e] = ecount.get(e, 0) + 1
    nb = {}
    for (a_, b_), cnt in ecount.items():
        if cnt == 1:
            nb.setdefault(a_, []).append(b_)
            nb.setdefault(b_, []).append(a_)
    for _ in range(8):                           # smooth the cut edge along itself (no face-staircase)
        Vn = Vc.copy()
        for v_, ns in nb.items():
            if len(ns) == 2:
                Vn[v_] = 0.5 * Vc[v_] + 0.25 * (Vc[ns[0]] + Vc[ns[1]])
        Vc = Vn
    hair = mk_obj("hair_cap", Vc, Fc, "hair", (0.05, 0.05, 0.06))
    out = [hair]
    n = 40
    s = np.linspace(0, 1, n)
    for name, ctrl, w0, hk, flare, lift, q in LOCKS:
        prof = np.clip(s / 0.10, 0, 1) ** 0.5 * np.clip(1 - s ** q, 0, 1) ** 0.9
        cc = D.catmull(ctrl, n)
        SN = [surf(a, e) for a, e in cc]
        Sp, Np = np.array([x[0] for x in SN]), np.array([x[1] for x in SN])
        h = 0.050 * hk * prof ** 0.7
        C = Sp + Np * (0.050 + 0.4 * h + flare * s ** 2.0 + lift * np.sin(np.pi * np.clip(s * 1.25, 0, 1)) ** 1.5)[:, None]
        Vl, Fl = D.sweep(C, Np, w0 * prof, h)
        out.append(mk_obj("hair_" + name, np.array(Vl) * H + np.array([0, 0, z0]), Fl, "hair", (0.05, 0.05, 0.06), recalc=True))
    return out


# ------------------------------------------------------------------ face decal (brows, mouth, laugh arcs) projected on head + closed lids
def build_decal(bvh, H, z0, img):
    NX, NZ = 140, 150
    xs, ws = np.linspace(-0.55, 0.55, NX), np.linspace(-0.05, 1.0, NZ)
    idx = -np.ones((NZ, NX), int)
    V, UV = [], []
    for j, w in enumerate(ws):
        for i, x in enumerate(xs):
            h = bvh.ray_cast(Vector((x * H, -3 * H, z0 + w * H)), Vector((0, 1, 0)))
            if h[0] is not None and -h[1].y >= 0.18:
                idx[j, i] = len(V)
                V.append(np.array(h[0]) + np.array(h[1]) * 0.0015 * H)
                UV.append(((x + 0.55) / 1.10, (w + 0.05) / 1.05))
    F = [(idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]) for j in range(NZ - 1) for i in range(NX - 1)
         if min(idx[j, i], idx[j, i + 1], idx[j + 1, i], idx[j + 1, i + 1]) >= 0]
    me = bpy.data.meshes.new("decal")
    me.from_pydata([tuple(float(c) for c in v) for v in V], [], [tuple(int(v) for v in f) for f in F])
    layer = me.uv_layers.new(name="front")
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    layer.data.foreach_set("uv", np.array(UV)[vi].ravel())
    for p_ in me.polygons:
        p_.use_smooth = True
    mat = bpy.data.materials.new("decal_mat")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(mat)
    o = bpy.data.objects.new("decal", me)
    bpy.context.scene.collection.objects.link(o)
    o["cs_role"], o["cs_noselfshadow"] = "decal", True
    return o, tex


# ------------------------------------------------------------------ scene
def project_np(sc, cam, pts):
    dg = bpy.context.evaluated_depsgraph_get()
    M = np.array(cam.calc_matrix_camera(dg, x=sc.render.resolution_x, y=sc.render.resolution_y) @ cam.matrix_world.inverted())
    p = np.c_[np.asarray(pts, float), np.ones(len(pts))] @ M.T
    return np.c_[(p[:, 0] / p[:, 3] * 0.5 + 0.5) * sc.render.resolution_x, (1 - (p[:, 1] / p[:, 3] * 0.5 + 0.5)) * sc.render.resolution_y]


def contour(px, res):
    """forward-most (left, face looks to image left) silhouette x per pixel row."""
    out = {}
    for x, y in px:
        r = int(y)
        if 0 <= r < res and (r not in out or x < out[r]):
            out[r] = x
    rows = sorted(out)
    return [[r, round(out[r], 2)] for r in rows]


def render_mode(mode, res=(520, 520)):
    sys.path.insert(0, D.BENCH)
    import apply_style as A  # noqa: E402
    import cs_materials as CM  # noqa: E402
    import cs_util as U  # noqa: E402
    kid = mode == "kid"
    K = KID if kid else RAW
    P = dict(P_BODY)
    H = P["head_h"]
    z0 = (P["heads"] - 1) * H
    sc, cam = D.new_scene(res)
    base = load_base()
    wp = Warp(K)
    Pn = np.c_[base["hv"][:, 0] / HS, base["hv"][:, 1] / HS, (base["hv"][:, 2] - ZCHIN) / HS]
    Q = wp(Pn)
    stub = Q[(Q[:, 2] > -0.12) & (Q[:, 2] < -0.04)]
    dy = 0.10 - 0.5 * (stub[:, 1].min() + stub[:, 1].max())
    Q[:, 1] += dy
    rx = np.abs(stub[:, 0]).max()
    ry = 0.5 * (stub[:, 1].max() - stub[:, 1].min())
    P["neck_w"] = 2 * max(rx, ry / 0.85) / 1.15 / P["head_w"]
    V = np.c_[Q[:, 0] * H, Q[:, 1] * H, z0 + Q[:, 2] * H]
    head = mk_obj("head", V, orient(V, base["hf"]), "skin")
    bake(head)
    hv, hn, hfaces = mesh_arrays(head)
    bvh_head = BVHTree.FromPolygons([tuple(v) for v in hv], hfaces)
    # eyes: 3D apples, socket centre warped with the head
    eyes, lids = [], []
    ec = wp(np.array([[e["c"][0] / HS, e["c"][1] / HS, (e["c"][2] - ZCHIN) / HS] for e in base["eyes"]]))
    ec[:, 1] += dy
    es = K.get("eye_scale", 1.0)
    for k, e in enumerate(base["eyes"]):
        Ve = e["v"] / HS * H * es
        Fe = orient(Ve, e["f"])
        o = mk_obj("eye_%d" % k, Ve, Fe, "eye")
        o.location = (ec[k, 0] * H, ec[k, 1] * H, z0 + ec[k, 2] * H)
        eyes.append(o)
        lid = mk_obj("lid_%d" % k, Ve * np.array([1.0, 0.25, 0.30]), Fe, "skin")      # laugh: thin flush lid band that fills the squeezed slit
        lid.location = (ec[k, 0] * H, (ec[k, 1] - K.get("lid_shift", 0.03)) * H, z0 + ec[k, 2] * H)
        lid["cs_noline"] = True
        lid.hide_render = True
        lids.append(lid)
    head_l = None
    if kid:
        Ql = squash(Q, ec)
        Vl = np.c_[Ql[:, 0] * H, Ql[:, 1] * H, z0 + Ql[:, 2] * H]
        head_l = mk_obj("head_l", Vl, orient(Vl, base["hf"]), "skin")
        bake(head_l)
        head_l.hide_render = True
        hvl, _, hfl = mesh_arrays(head_l)
        lvl = [np.array([tuple(v.co + l.location) for v in l.data.vertices]) for l in lids]
        facl, off = list(hfl), len(hvl)
        for l, vv in zip(lids, lvl):
            facl += [tuple(off + i for i in p.vertices) for p in l.data.polygons]
            off += len(vv)
        bvh_l = BVHTree.FromPolygons([tuple(v) for v in np.vstack([hvl] + lvl)], facl)
    bpy.context.view_layer.update()
    # hair, decal, body
    up = hv[((hv[:, 2] - z0) / H > 0.40) & ((hv[:, 2] - z0) / H < 0.90)]
    surf_c = (0.0, float(0.5 * (up[:, 1].min() + up[:, 1].max())), z0 + 0.55 * H)
    surf = Surf(bvh_head, surf_c, H, z0)
    if kid:
        build_hair(head, surf, H, z0)
        tex_dir = TEXD
        imgs = {}
        for e in EMOS:
            im = bpy.data.images.load(os.path.join(tex_dir, e + ".png"))
            im.alpha_mode = "STRAIGHT"
            im.use_fake_user = True
            imgs[e] = im
        lv = [np.array([tuple(v.co + l.location) for v in l.data.vertices]) for l in lids]
        verts = np.vstack([hv] + lv)
        faces = list(hfaces)
        off = len(hv)
        for l, vv in zip(lids, lv):
            faces += [tuple(off + p.vertices[i] for i in range(len(p.vertices))) for p in l.data.polygons]
            off += len(vv)
        bvh_all = BVHTree.FromPolygons([tuple(v) for v in verts], faces)
        decal, dtex = build_decal(bvh_all, H, z0, imgs["neutral"])
        decal_l, _ = build_decal(bvh_l, H, z0, imgs["laugh"])
        decal_l.hide_render = True
        body, zc = D2.build_body2(P, H, z0)
        for o in body:
            if o.name == "neck":
                bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    St = D.style(U)
    thr = St["shading"]["threshold_low"] + (max(St["shading"]["threshold_high"], St["shading"]["threshold_low"] + 0.05) - St["shading"]["threshold_low"]) / max(St["shading"]["steps"], 1)
    emats = {"neutral": eye_mat("eye_n", 12.5, thr), "surprise": eye_mat("eye_s", 8.5, thr), "laugh": eye_mat("eye_l", 12.5, thr)}
    lidmat = bpy.data.materials.new("lid_flat")
    lidmat.use_nodes = True
    lidmat.node_tree.nodes.clear()
    em_ = lidmat.node_tree.nodes.new("ShaderNodeEmission")
    em_.inputs["Color"].default_value = U.hex_lin(D2.SKIN["lit"])
    out_ = lidmat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    lidmat.node_tree.links.new(em_.outputs[0], out_.inputs[0])
    views = [("front", 0.0, -28.0, 0.0), ("q3", 35.0, 12.0, 20.0), ("profile", 90.0, 55.0, 0.0)]
    FH, FZ = (2.25, 0.02) if kid else (1.5, 0.45)
    ground = [o for o in sc.objects if o.name == "ground"][0]
    ground.hide_render = not kid
    os.makedirs(FR, exist_ok=True)
    info = {}
    for vname, caz, kaz, gaze in views:
        a = math.radians(caz)
        target = Vector((0, 0.04 * H, z0 + H * FZ))
        d = FH * H / 0.4234
        cam.location = target + Vector((math.sin(a) * d, -math.cos(a) * d, 0.03 * d))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        sc.camera = cam
        St["light"]["overrides"]["key"].update(azimuth=kaz, elevation=D2.KEY_EL)
        for o in eyes:
            o.rotation_euler = (0, 0, math.radians(gaze))
        for emo in (EMOS if kid else ("neutral",)):
            if vname != "q3" and emo != "neutral":
                continue
            closed = emo == "laugh"
            for o in eyes:
                o.hide_render = closed
            for o in lids:
                o.hide_render = not closed
            if kid:
                dtex.image = imgs[emo]
                head.hide_render, head_l.hide_render = closed, not closed
                decal.hide_render, decal_l.hide_render = closed, not closed
            CM.restore_materials(sc)
            A.apply_style(sc, St, 24)
            D2.patch_materials(sc, St)
            for o in eyes:
                o.material_slots[0].material = emats[emo]
            for o in lids:
                o.material_slots[0].material = lidmat
            sc.render.filepath = "%s/%s_%s_%s.png" % (FR, mode, vname, emo)
            bpy.ops.render.render(write_still=True)
        # metrics: face hull, eye discs, profile contours (projected mesh vertices)
        fz = (hv[:, 2] - z0) / H
        look = np.array(cam.location) - hv
        face = hv[(hn * look).sum(1) / np.linalg.norm(look, axis=1) > 0.15 * 1.0]
        face = face[((face[:, 2] - z0) / H > 0.10) & ((face[:, 2] - z0) / H < 0.72)]
        r_eye = 0.5 * H * es * 0.2438 * 1.0
        er = []
        for o in eyes:
            c0 = np.array(o.location) + np.array([0, -0.012 * H / HS * 0.0, 0])
            p = project_np(sc, cam, [c0, c0 + np.array(cam.matrix_world.to_3x3() @ Vector((r_eye * 2 / 2.0, 0, 0)))])
            er.append([p[0].tolist(), float(abs(p[1][0] - p[0][0]))])
        info[vname] = dict(hull=project_np(sc, cam, face).tolist(), eyes=er, contour_skin=contour(project_np(sc, cam, hv), res[1]),
                           contour_all=contour(project_np(sc, cam, np.vstack([hv] + [mesh_arrays(o)[0] for o in sc.objects if o.name.startswith("hair_")])), res[1]),
                           px_per_H=res[0] / FH)
    json.dump(info, open("%s/info_%s.json" % (WORK, mode), "w"))
    print("RENDER done", mode, "dy", round(dy, 3), "neck_w", round(P["neck_w"], 3), "eye", wp.eye().round(3).tolist())


# ------------------------------------------------------------------ textures (system python)
def make_textures():
    import cf_tex as T
    from PIL import Image
    W = 1024
    Ht = int(round(W * 1.05 / 1.10))
    px, py = (lambda X: (X + 0.55) / 1.10 * W), (lambda w: (1 - (w + 0.05) / 1.05) * Ht)   # noqa: E731
    ppH = W / 1.10
    if not hasattr(T, "draw_mouth_orig"):
        T.draw_eye_orig, T.draw_mouth_orig = T.draw_eye, T.draw_mouth
    wk = Warp(KID)
    ec = wk.eye()
    wm = float(wk.zmap(MOUTH_W0))
    col = dict(ink=T.hexrgb(FACE_TEX["ink"]), lip=T.hexrgb(FACE_TEX["lip"]), paper=T.hexrgb(FACE_TEX["paper"]), iris=T.hexrgb(FACE_TEX["ink"]), brow=T.hexrgb(FACE_TEX["ink"]))
    os.makedirs(TEXD, exist_ok=True)
    r_brow, r_arc = 0.088 * ppH, 0.085 * ppH
    for emo in EMOS:
        cv = T.Canvas(W, Ht)
        for s in (1, -1):
            ex, ey = px(s * ec[0]), py(ec[2])
            T.draw_brow(cv, (ex, ey + 0.025 * ppH), s, emo, r_brow, col)
            if emo == "laugh":
                tt = np.linspace(-1.12, 1.12, 40)
                arc = np.c_[ex + s * 1.30 * r_arc * tt, ey + 0.12 * r_arc - 0.25 * r_arc * np.clip(1 - tt ** 2, 0, 1) ** 0.9]
                cv.stroke(arc, col["ink"], T.sym(0.30 * r_arc, 1.4))
        if emo == "neutral":
            t = np.linspace(-1, 1, 40)
            Wm = 0.85 * 0.165 * ppH
            cv.stroke(np.c_[px(0) + Wm * t, py(wm) - 0.16 * Wm * t ** 2], col["ink"], T.sym(0.080 * 0.165 * ppH, 2.0))
        else:
            D2.draw_mouth2(cv, (px(0), py(wm)), 0.165 * ppH, 0.86 * ppH, emo, col)
        out = np.concatenate([cv.rgb, cv.a[..., None]], axis=2)
        Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(TEXD, emo + ".png"))
    print("TEX done; kid eye", ec.round(3).tolist(), "mouth W", round(wm, 3))


def prep():
    b = load_base()
    wk = Warp(KID)
    print("raw eye (X,Y,W):", [round(float(b["eyes"][0]["c"][0] / HS), 4), round(float(b["eyes"][0]["c"][1] / HS), 4), round(float((b["eyes"][0]["c"][2] - ZCHIN) / HS), 4)], "EYE0", EYE0)
    print("kid zmap: eye", float(wk.zmap(EYE0[2])), "hi slope", round(float(wk.hi), 3), "crown", float(wk.zmap(1.0)), "mouth", float(wk.zmap(MOUTH_W0)))
    v = b["hv"]
    c = v - np.array([0, 0, 0])
    prof = c[(np.abs(c[:, 0]) < 0.003) & (c[:, 1] < 0)]
    for z in np.arange(0.02, 0.14, 0.006):
        q = prof[(prof[:, 2] >= z) & (prof[:, 2] < z + 0.006)]
        if len(q):
            print("z %.3f W %.3f y %.4f" % (z, (z - ZCHIN) / HS, q[:, 1].min()))


if __name__ == "__main__":
    if bpy is None:
        {"tex": make_textures}[sys.argv[1]]()
    else:
        a = sys.argv[sys.argv.index("--") + 1:]
        if a[0] == "prep":
            prep()
        else:
            os.makedirs(WORK, exist_ok=True)
            for m in (a[1:] or ["base", "kid"]):
                render_mode(m)
