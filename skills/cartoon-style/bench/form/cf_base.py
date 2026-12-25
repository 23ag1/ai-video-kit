"""Stylized artist-made head (Blender Studio Human Base Meshes, CC0) as the base of the cartoon head, instead of our primitive loft (cf_designed*.py stay untouched).
ROUND 2 (round 1 is frozen in cf_base_r1.py): the kid is ~8 years: short lower face (chin->eye line / eye line->crown ~0.75), round jaw, small chin, full cheeks, small upturned nose,
big skull, big iris; mouth ~0.8 of the pupil distance; white sclera + ink upper-lid line; closed laughing eyes = smooth skin cap + one arc (no squashed geometry);
face drawing is projected IN THE SHADER at 2048 px (no decal mesh -> no stair-steps); one solid hair mass that covers the nape.
  Blender -b -P cf_base.py -- prep                   prints landmarks and the age ratio
  Blender -b -P cf_base.py -- geom                   eye openings (exposed eyeball, front plane) -> probe_base/_work/kid_geom.json
  /usr/local/bin/python3 cf_base.py tex              brows + lid lines + mouth (+ laugh arcs) textures -> probe_base/_work/tex/<emo>.png
  Blender -b -P cf_base.py -- render [base|kid]      frames -> probe_base/_work/frames, info_<mode>.json
  run_r2.sh                                          all of the above + sheet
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
TEX_W = 2048                                  # face texture width = 1.10 head heights
FACE_TEX = dict(ink="#1C1B26", lip="#E8442C", paper="#F4E9D2")
EYE_COL = dict(sclera="#FFFDF7", iris="#4A2C17", ink="#1C1B26")
KID = dict(name="kid", eye_scale=1.16, eye_w=0.415, sx=(0.90, 1.09), sy=(0.92, 1.06), neck=0.70, nose=0.34, sock=(0.10, 0.20), cheek=0.12, jaw=0.14, lid_scale=1.03)
RAW = dict(name="base")
P_BODY = dict(D2.STORYBOOK, head_w=0.96, neck_len=0.085, sh_half=0.62)
D2.HAIR["shade"] = "#3E2420"                  # deep brown shade instead of ink: the hair mass stays a mass
D2.HAIR["thr_hi"] = 0.80                      # round 2: the lit crown gets a clear second (lighter) tone


def S(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def G(x, c, s):
    return np.exp(-0.5 * ((np.asarray(x, float) - c) / s) ** 2)


# ------------------------------------------------------------------ the child warp (pure numpy, shared by Blender and the texture stage)
class Warp:
    def __init__(self, K):
        self.K = K
        Wg = np.linspace(-0.4, 1.3, 1701)
        self.Wg = Wg
        if K.get("name") == "kid":
            cum = lambda g: np.concatenate([[0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(Wg))])  # noqa: E731
            ix = lambda w: int(np.argmin(np.abs(Wg - w)))  # noqa: E731
            pre, up = S(-0.10, 0.05, Wg), S(0.35, 0.65, Wg)     # neck(slope 1) -> face ; lower-face slope a -> skull slope b
            A0, A1, A2 = cum(1 - pre), cum(pre * (1 - up)), cum(pre * up)
            i0, ie, ic = ix(0.0), ix(EYE0[2]), ix(1.0)
            M = np.array([[A1[ie] - A1[i0], A2[ie] - A2[i0]], [A1[ic] - A1[i0], A2[ic] - A2[i0]]])
            rhs = np.array([K["eye_w"] - (A0[ie] - A0[i0]), 1.0 - (A0[ic] - A0[i0])])
            self.a, self.b = np.linalg.solve(M, rhs)           # eye line lands on eye_w, crown stays at 1
            F = cum((1 - pre) + pre * (self.a * (1 - up) + self.b * up))
            self.F = F - F[i0]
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
        for sgn in (1, -1):                       # enlarge the eye sockets (eyes are bigger, lids lighter)
            dx, dw = X - sgn * EYE0[0], W - EYE0[2]
            g = np.exp(-0.5 * (np.hypot(dx / 0.8, dw) / 0.115) ** 2)
            X, W = X + dx * ee_x * g, W + dw * ee_w * g
        gn = np.exp(-0.5 * ((X / 0.17) ** 2 + ((W - K["nose"]) / 0.12) ** 2))   # smaller nose ...
        yref = -0.48
        Y = np.where(Y < yref, yref + (Y - yref) * (1 - 0.42 * gn), Y)
        X = X * (1 - 0.20 * gn)
        W = W + 0.34 * np.clip(yref - Y, 0, None) * np.exp(-0.5 * ((X / 0.12) ** 2 + ((W - K["nose"]) / 0.10) ** 2))   # ... with a slightly upturned tip
        ax = np.abs(X)
        cm = S(0.10, 0.26, ax) * (1 - S(0.34, 0.46, ax)) * G(W, 0.26, 0.15)      # fuller cheeks, not the ears
        jm = S(0.06, 0.20, ax) * (1 - S(0.36, 0.48, ax)) * G(W, 0.14, 0.09)      # round, angle-free jaw
        X = X * (1 + K["cheek"] * cm + K["jaw"] * jm - 0.20 * G(W, 0.035, 0.06))  # ... and a narrow chin
        Y = Y - 0.020 * cm
        gch = np.exp(-0.5 * ((X / 0.14) ** 2 + ((W - 0.05) / 0.045) ** 2))      # small round chin that still stands out of the lip line
        Y = Y - 0.020 * gch * (Y < 0)
        Y = Y * (1 + 0.08 * G(W, 0.62, 0.20) * (Y > 0))                         # rounder back of the skull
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


# ------------------------------------------------------------------ eye material: procedural iris/pupil/glints on a sphere, toon-shaded (shade is nearly white: socket shadows must not turn the sclera beige)
def eye_mat(name, pupil, thr, iris=31.0, glints=2):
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
    e1.position, e1.color = c(iris + 3.0), U.hex_lin(EYE_COL["ink"])
    for pos, col in ((c(iris), EYE_COL["iris"]), (c(pupil), EYE_COL["ink"])):
        ramp.color_ramp.elements.new(pos).color = U.hex_lin(col)
    L.new(neg.outputs[0], ramp.inputs[0])
    diff, s2r, bw, sh = N.new("ShaderNodeBsdfDiffuse"), N.new("ShaderNodeShaderToRGB"), N.new("ShaderNodeRGBToBW"), N.new("ShaderNodeValToRGB")
    L.new(diff.outputs[0], s2r.inputs[0])
    L.new(s2r.outputs[0], bw.inputs[0])
    L.new(bw.outputs[0], sh.inputs[0])
    sh.color_ramp.interpolation = "CONSTANT"
    sh.color_ramp.elements[0].position, sh.color_ramp.elements[0].color = 0.0, (0.95, 0.92, 0.92, 1)
    sh.color_ramp.elements[1].position, sh.color_ramp.elements[1].color = thr, (1, 1, 1, 1)
    mul = N.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    L.new(ramp.outputs[0], mul.inputs[0])
    L.new(sh.outputs[0], mul.inputs[1])
    last = mul.outputs[0]
    for vec, deg in (((-0.20, -0.93, 0.26), 7.0), ((0.22, -0.95, -0.20), 3.6)) if glints == 2 else (((-0.15, -0.98, 0.09), 5.0),):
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


# ------------------------------------------------------------------ skin material with the face drawing projected from the front at full texture resolution (no decal mesh)
def face_mat(name, img, H, z0, thr, normal=None):
    m = D2.two_tone(name, D2.SKIN["lit"], D2.SKIN["shade"], thr)
    N, L = m.node_tree.nodes, m.node_tree.links
    if normal is not None:                                  # eyelid cap: shaded with ONE fixed normal (the skin around the eye), so it has no shade crescent of its own
        cn = N.new("ShaderNodeCombineXYZ")
        for k_, v_ in zip("XYZ", normal):
            cn.inputs[k_].default_value = float(v_)
        L.new(cn.outputs[0], next(n for n in N if n.type == "BSDF_DIFFUSE").inputs["Normal"])
    em = next(n for n in N if n.type == "EMISSION")
    ramp = next(n for n in N if n.type == "VALTORGB")
    geo, sp, ns = N.new("ShaderNodeNewGeometry"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sp.inputs[0])
    L.new(geo.outputs["Normal"], ns.inputs[0])
    mu, mv = N.new("ShaderNodeMath"), N.new("ShaderNodeMath")
    for n_ in (mu, mv):
        n_.operation = "MULTIPLY_ADD"
    mu.inputs[1].default_value, mu.inputs[2].default_value = 1 / (1.10 * H), 0.5
    mv.inputs[1].default_value, mv.inputs[2].default_value = 1 / (1.05 * H), -z0 / (1.05 * H) + 0.05 / 1.05
    L.new(sp.outputs["X"], mu.inputs[0])
    L.new(sp.outputs["Z"], mv.inputs[0])
    cb = N.new("ShaderNodeCombineXYZ")
    L.new(mu.outputs[0], cb.inputs["X"])
    L.new(mv.outputs[0], cb.inputs["Y"])
    tex = N.new("ShaderNodeTexImage")
    tex.image, tex.interpolation, tex.extension = img, "Linear", "CLIP"
    L.new(cb.outputs[0], tex.inputs["Vector"])
    mr = N.new("ShaderNodeMapRange")                       # facing the camera-side of the head only (ny from -0.12 to -0.38)
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -0.12, -0.38
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 0.0, 1.0
    mr.clamp = True
    L.new(ns.outputs["Y"], mr.inputs["Value"])
    fac = N.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"
    L.new(tex.outputs["Alpha"], fac.inputs[0])
    L.new(mr.outputs[0], fac.inputs[1])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    cols = [i for i in mix.inputs if i.type == "RGBA"]
    L.new(fac.outputs[0], mix.inputs[0])
    L.new(ramp.outputs[0], cols[0])
    L.new(tex.outputs["Color"], cols[1])
    L.new(next(o for o in mix.outputs if o.type == "RGBA"), em.inputs[0])
    return m


# ------------------------------------------------------------------ hair: one solid cap over the whole skull incl. the nape + a few swept fringe masses (all on the actual head surface, via ray casts)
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


HAIRLINE = [(0, 37), (25, 35), (50, 25), (75, 14), (95, 6), (120, -8), (150, -30), (180, -46)]   # (azimuth deg, elevation deg above the ray centre) - above the ears, down to the nape at the back
LOCKS = [  # (name, [(az, el)...], half-width, thickness factor, flare, lift, tip exponent) - fringe sweeps to the character's right (-x)
    ("fr_1", [(34, 72), (22, 54), (8, 38), (-16, 24)], 0.17, 1.15, 0.05, 0.05, 1.6),
    ("fr_2", [(14, 76), (8, 56), (-4, 40), (-30, 26)], 0.16, 1.15, 0.05, 0.05, 1.6),
    ("fr_3", [(-6, 78), (-14, 60), (-30, 44), (-52, 30)], 0.15, 1.10, 0.05, 0.04, 1.6),
    ("fr_4", [(50, 68), (44, 52), (36, 40), (22, 28)], 0.15, 1.05, 0.05, 0.04, 1.6),
]


def build_hair(head, surf, H, z0):
    V, Nv, F = mesh_arrays(head)
    c = surf.c
    az = np.degrees(np.arctan2(V[:, 0] - c[0], -(V[:, 1] - c[1])))
    el = np.degrees(np.arctan2(V[:, 2] - c[2], np.hypot(V[:, 0] - c[0], V[:, 1] - c[1])))
    hl = np.interp(np.abs(az), [a for a, _ in HAIRLINE], [e for _, e in HAIRLINE]) + 2.0 * np.sin(np.radians(az) * 5.0)
    above = el - hl
    cen = np.array([V[list(f)].mean(0) for f in F])
    caz = np.degrees(np.arctan2(cen[:, 0] - c[0], -(cen[:, 1] - c[1])))
    cel = np.degrees(np.arctan2(cen[:, 2] - c[2], np.hypot(cen[:, 0] - c[0], cen[:, 1] - c[1])))
    chl = np.interp(np.abs(caz), [a for a, _ in HAIRLINE], [e for _, e in HAIRLINE]) + 2.0 * np.sin(np.radians(caz) * 5.0)
    keep = [i for i in range(len(F)) if cel[i] - chl[i] > 0 and cen[i, 2] > z0 + 0.12 * H]
    used = sorted({v for i in keep for v in F[i]})
    remap = {v: j for j, v in enumerate(used)}
    ab = above[used]
    d = H * (0.004 + 0.046 * S(0, 1, ab / 26.0) + 0.016 * S(0, 1, ab / 60.0))                  # thin at the edge, a full mass on the crown
    d = d + H * 0.010 * np.sin(np.radians(az[used]) * 3.0 + 1.0) * S(0, 1, ab / 30.0)            # broad clumps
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
    for _ in range(10):                          # smooth the cut edge along itself (no face-staircase)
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


def setup(kid, res):
    """Scene + warped head (baked) + 3D eyes + closed-eye skin caps; shared by geom and render."""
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
        lid = mk_obj("lid_%d" % k, Ve * K.get("lid_scale", 1.0), Fe, "skin")     # laugh: the eyelid = a smooth skin cap over the eyeball (no squashed geometry)
        lid.location = o.location
        lid["cs_noline"] = True
        lid.hide_render = True
        lids.append(lid)
    bpy.context.view_layer.update()
    return dict(K=K, P=P, H=H, z0=z0, sc=sc, cam=cam, wp=wp, dy=dy, head=head, hv=hv, hn=hn, hfaces=hfaces, eyes=eyes, lids=lids, es=es)


def eye_openings(c):
    """Exposed part of each eyeball seen from the front (ray from the front hits the eyeball before the head) -> per-column top/bottom edge, head units."""
    H, z0 = c["H"], c["z0"]
    bh = BVHTree.FromPolygons([tuple(v) for v in c["hv"]], c["hfaces"])
    out, n, d = [], 121, Vector((0, 1, 0))
    for o in c["eyes"]:
        loc = np.array(o.location)
        ev = [tuple(loc + np.array(v.co)) for v in o.data.vertices]
        be = BVHTree.FromPolygons(ev, [tuple(p.vertices) for p in o.data.polygons])
        xs, zs = loc[0] + np.linspace(-0.2, 0.2, n) * H, loc[2] + np.linspace(-0.2, 0.2, n) * H
        mask = np.zeros((n, n), bool)
        for j, z in enumerate(zs):
            for i, x in enumerate(xs):
                p = Vector((x, -3 * H, z))
                he = be.ray_cast(p, d)
                if he[0] is None:
                    continue
                hh = bh.ray_cast(p, d)
                mask[j, i] = hh[0] is None or he[3] <= hh[3] + 1e-7
        cols = [i for i in range(n) if mask[:, i].any()]
        out.append(dict(c=[float(loc[0] / H), float((loc[2] - z0) / H)], xs=[float(xs[i] / H) for i in cols],
                        top=[float((zs[np.where(mask[:, i])[0].max()] - z0) / H) for i in cols],
                        bot=[float((zs[np.where(mask[:, i])[0].min()] - z0) / H) for i in cols], area=float(mask.sum() * (0.4 / (n - 1)) ** 2)))
    return out


def geom():
    c = setup(True, (520, 520))
    eo = eye_openings(c)
    wp = c["wp"]
    os.makedirs(WORK, exist_ok=True)
    json.dump(dict(eyes=eo, wm=float(wp.zmap(MOUTH_W0)), eye=wp.eye().tolist()), open(WORK + "/kid_geom.json", "w"))
    print("GEOM done; opening half-width", [round((max(e["xs"]) - min(e["xs"])) / 2, 3) for e in eo], "top", [round(max(e["top"]), 3) for e in eo], "centre w", [round(e["c"][1], 3) for e in eo])


def render_mode(mode, res=(520, 520)):
    sys.path.insert(0, D.BENCH)
    import apply_style as A  # noqa: E402
    import cs_materials as CM  # noqa: E402
    import cs_util as U  # noqa: E402
    kid = mode == "kid"
    c = setup(kid, res)
    P, H, z0, sc, cam, wp, dy, head, hv, hn, hfaces, eyes, lids, es = (c[k] for k in ("P", "H", "z0", "sc", "cam", "wp", "dy", "head", "hv", "hn", "hfaces", "eyes", "lids", "es"))
    bvh_head = BVHTree.FromPolygons([tuple(v) for v in hv], hfaces)
    up = hv[((hv[:, 2] - z0) / H > 0.40) & ((hv[:, 2] - z0) / H < 0.90)]
    surf_c = (0.0, float(0.5 * (up[:, 1].min() + up[:, 1].max())), z0 + 0.55 * H)
    surf = Surf(bvh_head, surf_c, H, z0)
    imgs = {}
    if kid:
        build_hair(head, surf, H, z0)
        for e in EMOS:
            im = bpy.data.images.load(os.path.join(TEXD, e + ".png"))
            im.alpha_mode = "STRAIGHT"
            im.use_fake_user = True
            imgs[e] = im
        body, zc = D2.build_body2(P, H, z0)
        for o in body:
            if o.name == "neck":
                bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    St = D.style(U)
    thr = St["shading"]["threshold_low"] + (max(St["shading"]["threshold_high"], St["shading"]["threshold_low"] + 0.05) - St["shading"]["threshold_low"]) / max(St["shading"]["steps"], 1)
    emats = {"neutral": eye_mat("eye_n", 14.5, thr), "surprise": eye_mat("eye_s", 10.0, thr), "laugh": eye_mat("eye_l", 14.5, thr)}
    fmats = {e: face_mat("face_" + e, imgs[e], H, z0, thr) for e in imgs}
    cmats = []
    for k, o in enumerate(eyes):                           # skin normal around each eye (front-facing head vertices within 0.16 H)
        near = (np.abs(hv[:, 0] - o.location[0]) < 0.16 * H) & (np.abs(hv[:, 2] - o.location[2]) < 0.16 * H) & (hn[:, 1] < -0.3)
        nv = hn[near].mean(0) if near.any() else np.array([0, -1.0, 0])
        cmats.append(face_mat("cap_%d" % k, imgs["laugh"], H, z0, thr, nv / np.linalg.norm(nv)) if kid else None)
    views = [("front", 0.0, -28.0, 0.0), ("q3", 35.0, 12.0, 20.0), ("profile", 90.0, 55.0, 42.0), ("back34", 145.0, 12.0, 0.0)]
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
            if vname not in ("front", "q3") and emo != "neutral":
                continue
            closed = emo == "laugh"
            for o in eyes:
                o.hide_render = closed
            for o in lids:
                o.hide_render = not closed
            CM.restore_materials(sc)
            A.apply_style(sc, St, 24)
            D2.patch_materials(sc, St)
            for o in eyes:
                o.material_slots[0].material = emats[emo]
            if kid:
                head.material_slots[0].material = fmats[emo]
                for o, cm in zip(lids, cmats):
                    o.material_slots[0].material = cm
            sc.render.filepath = "%s/%s_%s_%s.png" % (FR, mode, vname, emo)
            bpy.ops.render.render(write_still=True)
        # metrics: face hull, eye discs, mouth row, profile contours (projected mesh vertices)
        look = np.array(cam.location) - hv
        face = hv[(hn * look).sum(1) / np.linalg.norm(look, axis=1) > 0.15 * 1.0]
        face = face[((face[:, 2] - z0) / H > 0.10) & ((face[:, 2] - z0) / H < 0.72)]
        r_eye = 0.5 * H * es * 0.2438 * 1.0
        er = []
        for o in eyes:
            c0 = np.array(o.location)
            p = project_np(sc, cam, [c0, c0 + np.array(cam.matrix_world.to_3x3() @ Vector((r_eye * 2 / 2.0, 0, 0)))])
            er.append([p[0].tolist(), float(abs(p[1][0] - p[0][0]))])
        mrow = project_np(sc, cam, [(0.0, 0.0, z0 + float(wp.zmap(MOUTH_W0)) * H)])[0].tolist()
        info[vname] = dict(hull=project_np(sc, cam, face).tolist(), eyes=er, mouth_px=mrow, contour_skin=contour(project_np(sc, cam, hv), res[1]),
                           contour_all=contour(project_np(sc, cam, np.vstack([hv] + [mesh_arrays(o)[0] for o in sc.objects if o.name.startswith("hair_")])), res[1]),
                           px_per_H=res[0] / FH)
    json.dump(info, open("%s/info_%s.json" % (WORK, mode), "w"))
    print("RENDER done", mode, "dy", round(dy, 3), "neck_w", round(P["neck_w"], 3), "eye", wp.eye().round(3).tolist())


# ------------------------------------------------------------------ textures (system python)
def lid_stroke(cv, T, eg, s, ppH, px, py, col):
    """Ink line along the upper edge of the exposed eyeball: thin at the inner corner, full at the outer one, with a small flick."""
    xs, top = np.array(eg["xs"]), np.array(eg["top"])
    cf = np.polyfit(xs, top, 3)
    x_in, x_out = (xs.min(), xs.max()) if s > 0 else (xs.max(), xs.min())
    xx = np.linspace(x_in, x_out, 36)
    yy = np.polyval(cf, xx)
    fl = np.linspace(0, 1, 8)[1:]
    xx = np.r_[xx, x_out + s * 0.030 * fl]
    yy = np.r_[yy, yy[-1] + 0.014 * fl ** 1.3]
    lift = 0.0075
    cv.stroke(np.c_[px(xx), py(yy + lift)], col["ink"], T.press(0.0085 * ppH, 0.16, 0.72, 1.6, 0.70))


def make_textures():
    import cf_tex as T
    from PIL import Image
    Gm = json.load(open(WORK + "/kid_geom.json"))
    W = TEX_W
    Ht = int(round(W * 1.05 / 1.10))
    px, py = (lambda X: (np.asarray(X) + 0.55) / 1.10 * W), (lambda w: (1 - (np.asarray(w) + 0.05) / 1.05) * Ht)   # noqa: E731
    ppH = W / 1.10
    if not hasattr(T, "draw_mouth_orig"):
        T.draw_eye_orig, T.draw_mouth_orig = T.draw_eye, T.draw_mouth
    wm = Gm["wm"]
    ipd = 2 * abs(Gm["eyes"][0]["c"][0])
    col = dict(ink=T.hexrgb(FACE_TEX["ink"]), lip=T.hexrgb(FACE_TEX["lip"]), paper=T.hexrgb(FACE_TEX["paper"]), iris=T.hexrgb(FACE_TEX["ink"]), brow=T.hexrgb(FACE_TEX["ink"]))
    os.makedirs(TEXD, exist_ok=True)
    r_brow = 0.078 * ppH
    cx = 0.5 * ipd * ppH                                          # half the pupil distance in px: laugh mouth = 1.0 x, calm mouth = 0.8 x
    for emo in EMOS:
        cv = T.Canvas(W, Ht)
        for eg in Gm["eyes"]:
            s = 1 if eg["c"][0] > 0 else -1
            ex, ew = eg["c"]
            top_w = max(eg["top"])
            hw = 0.5 * (max(eg["xs"]) - min(eg["xs"]))
            T.draw_brow(cv, (px(ex), py(top_w + 0.060) + 1.95 * r_brow), s, emo, r_brow, col)
            if emo == "laugh":                                    # closed eye: one clean arc over the smooth skin cap
                tt = np.linspace(-1.15, 1.15, 44)
                arc = np.c_[px(ex + s * 0 + hw * 1.20 * tt), py(ew - 0.012 + 0.55 * hw * np.clip(1 - tt ** 2, 0, 1) ** 0.9)]
                cv.stroke(arc, col["ink"], T.sym(0.0145 * ppH, 1.4))
            else:
                lid_stroke(cv, T, eg, s, ppH, px, py, col)
        if emo == "neutral":
            t = np.linspace(-1, 1, 60)                            # calm mouth: a smile line with a little body under it (a thin crescent), not a hairline
            Wm = 0.86 * cx
            top = np.c_[px(0) + Wm * t, py(wm) - 0.16 * Wm * t ** 2]
            bot = top + np.c_[0 * t, 0.024 * ppH * np.clip(1 - np.abs(t) ** 2.4, 0, 1) ** 0.8]
            cv.poly(np.vstack([top, bot[::-1]]), col["ink"])
            cv.stroke(top, col["ink"], T.sym(0.0110 * ppH, 3.0))
        else:
            D2.draw_mouth2(cv, (px(0), py(wm)), cx * (1.0 if emo == "laugh" else 1.7), 0.86 * ppH, emo, col)
        out = np.concatenate([cv.rgb, cv.a[..., None]], axis=2)
        Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(TEXD, emo + ".png"))
    print("TEX done; ipd", round(ipd, 3), "mouth w/ipd (calm)", 0.8, "mouth W", round(wm, 3))


def prep():
    b = load_base()
    wk = Warp(KID)
    print("raw eye (X,Y,W):", [round(float(b["eyes"][0]["c"][0] / HS), 4), round(float(b["eyes"][0]["c"][1] / HS), 4), round(float((b["eyes"][0]["c"][2] - ZCHIN) / HS), 4)], "EYE0", EYE0)
    we = float(wk.zmap(EYE0[2]))
    print("kid zmap: eye", round(we, 4), "ratio chin->eye / eye->crown", round(we / (1 - we), 3), "slopes a,b", round(float(wk.a), 3), round(float(wk.b), 3), "crown", float(wk.zmap(1.0)), "mouth", float(wk.zmap(MOUTH_W0)))


if __name__ == "__main__":
    if bpy is None:
        {"tex": make_textures}[sys.argv[1]]()
    else:
        a = sys.argv[sys.argv.index("--") + 1:]
        if a[0] == "prep":
            prep()
        elif a[0] == "geom":
            geom()
        else:
            os.makedirs(WORK, exist_ok=True)
            for m in (a[1:] or ["base", "kid"]):
                render_mode(m)
