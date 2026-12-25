"""Designed cartoon head + shoulders, built from code (no MPFB). One parameter dict per genre; everything is derived from it.
  /usr/local/bin/python3 cf_designed.py tex                 draw face textures (cf_tex strokes) for both sets  -> probe_designed/_work/tex/<set>/<emo>.png
  Blender -b -P cf_designed.py -- render [sets...]          build + render frames (EEVEE, graphic-flat via apply_style) -> probe_designed/_work/frames
Units inside the builders: head height = 1, origin at the chin (z up, face looks to -y, +x is the character's left). Mesh is scaled to metres at the end.
Head = analytic loft of cross-sections (smooth by construction) + Gaussian volumes (cheeks, chin, nose) -> Subsurf 1. Hair = swept teardrop locks. Ears = flap + C helix."""
import json
import math
import os
import sys

import numpy as np

try:
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
except ImportError:  # system python (textures only)
    bpy = None

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/form/probe_designed")
WORK, TEX, FRAMES = OUT + "/_work", OUT + "/_work/tex", OUT + "/_work/frames"
EMOS = ("neutral", "surprise", "laugh")
STYLE = "graphic-flat"
STYLE_TEX = dict(ink="#1C1B26", lip="#E8442C", paper="#F4E9D2", iris_mix=1.0, brow_mix=1.0)

# ------------------------------------------------------------------ parameters (one dict = one genre)
STORYBOOK = dict(
    name="storybook", head_h=0.29, heads=4.3,
    head_w=0.96, head_d=0.94, front=0.47, tm=0.58, jaw_w=0.76, jaw_d=0.78, nape=0.66,   # skull: width/depth (x head height), widest at t=tm, widths at mouth level
    chin=0.025, chin_t=0.07, cheek=0.022, cheek_t=0.31, cheek_th=0.80, cheek_s=0.22,       # soft volumes
    nose=0.014, nose_t=0.315, nose_w=0.17,
    eye_line=0.59, eye_sep=0.48, eye_gap=0.80, mouth_line=0.805, nose_mark=0.012,           # face rules: eye line = fraction of head height from the top
    ear=1.25, ear_t=0.42, neck_w=0.40, neck_len=0.17, sh_half=0.66, sh_drop=0.26, trunk_d=0.30, arm_r=0.17, stripe_h=0.085,
    hair_off=0.030, hair_h=0.050, hair_w=1.0,
)
CHUNKY = dict(STORYBOOK, name="chunky", head_h=0.36, heads=3.3, head_w=1.04, head_d=1.00, tm=0.55, jaw_w=0.86, jaw_d=0.84, nape=0.74,
              chin=0.020, cheek=0.040, cheek_t=0.31, cheek_s=0.24, nose=0.014, nose_t=0.315, eye_line=0.60, eye_sep=0.54, eye_gap=0.78, mouth_line=0.785,
              ear=1.05, neck_w=0.50, neck_len=0.10, sh_half=0.74, sh_drop=0.24, trunk_d=0.34, arm_r=0.20, stripe_h=0.10, hair_w=1.1)
SETS = {"storybook": STORYBOOK, "chunky": CHUNKY}


def eye_geom(P):
    """Eye radius (cf_tex r) from the rule: gap between the eyes = eye_gap x eye width (eye width = 2.6 r)."""
    return P["eye_sep"] / (2.6 * (1.0 + P["eye_gap"]))


# ------------------------------------------------------------------ head surface (analytic)
def _env(t, tm, a):
    up = np.sqrt(np.clip(1 - ((t - tm) / (1 - tm)) ** 2, 0, 1))
    s = np.clip((tm - t) / tm, 0, 1)
    return np.where(t >= tm, up, np.sqrt(np.clip(1 - s ** a, 0, 1)))


def _expo(tm, ratio, t0=0.25):
    return math.log(1 - ratio ** 2) / math.log((tm - t0) / tm)


def head_pt(P, th, t):
    """Point on the head surface. th: angle round the vertical axis (0 = front, +pi/2 = +x), t: 0 chin .. 1 crown. Units: head height."""
    th, t = np.broadcast_arrays(np.asarray(th, float), np.asarray(t, float))
    tm = P["tm"]
    W = 0.5 * P["head_w"] * _env(t, tm, _expo(tm, P["jaw_w"]))
    Rf = P["head_d"] * P["front"] * _env(t, tm, _expo(tm, P["jaw_d"]))
    Rb = P["head_d"] * (1 - P["front"]) * _env(t, tm, _expo(tm, P["nape"]))
    c, s = np.cos(th), np.sin(th)
    x = W * s
    y = -((Rf + Rb) / 2 + (Rf - Rb) / 2 * c) * c
    g = lambda thc, tc, sth, st: np.exp(-0.5 * ((th - thc) / sth) ** 2 - 0.5 * ((t - tc) / st) ** 2)  # noqa: E731
    d = (P["nose"] * g(0, P["nose_t"], P["nose_w"], 0.045) + P["chin"] * g(0, P["chin_t"], 0.42, 0.06)
         + P["cheek"] * (g(P["cheek_th"], P["cheek_t"], P["cheek_s"] * 2.6, P["cheek_s"] * 0.85) + g(-P["cheek_th"], P["cheek_t"], P["cheek_s"] * 2.6, P["cheek_s"] * 0.85)))
    d = d * np.clip(t / 0.05, 0, 1) * np.clip((1 - t) / 0.05, 0, 1)
    r = np.hypot(x, y)
    k = np.where(r > 1e-6, d / np.maximum(r, 1e-6), 0.0)
    return np.stack([x + x * k, y + y * k, t], axis=-1)


def surf_n(P, th, t, e=1e-3):
    n = np.cross(head_pt(P, th + e, t) - head_pt(P, th - e, t), head_pt(P, th, t + e) - head_pt(P, th, t - e))
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)


# ------------------------------------------------------------------ generic mesh helpers
def catmull(pts, n):
    pts = np.asarray(pts, float)
    m = len(pts)
    Q = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for t in np.linspace(0, m - 1, n):
        i = min(int(t), m - 2)
        u = t - i
        p0, p1, p2, p3 = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        out.append(0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3))
    return np.array(out)


def latlon(first, rings, last):
    """Closed mesh: pole, rings (nr, nk, 3), pole. -> V (n,3), F."""
    nr, nk = rings.shape[:2]
    V = np.vstack([first[None], rings.reshape(-1, 3), last[None]])
    ix = lambda i, k: 1 + i * nk + (k % nk)  # noqa: E731
    F = [(0, ix(0, k + 1), ix(0, k)) for k in range(nk)]
    for i in range(nr - 1):
        F += [(ix(i, k), ix(i, k + 1), ix(i + 1, k + 1), ix(i + 1, k)) for k in range(nk)]
    F += [(len(V) - 1, ix(nr - 1, k), ix(nr - 1, k + 1)) for k in range(nk)]
    return V, F


def tube(rings, cap_end=True):
    """Open tube of rings (nr, nk, 3); optional flat cap at the last ring."""
    nr, nk = rings.shape[:2]
    V = rings.reshape(-1, 3)
    F = [(i * nk + k, i * nk + (k + 1) % nk, (i + 1) * nk + (k + 1) % nk, (i + 1) * nk + k) for i in range(nr - 1) for k in range(nk)]
    if cap_end:
        F.append(tuple((nr - 1) * nk + k for k in range(nk))[::-1])
    return V, F


def sweep(C, hint, w, h, na=14):
    """Teardrop/tube along centreline C (n,3), poles at both ends. hint = thickness direction (n,3)/(3,), w,h = half width/thickness (n,)."""
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    hint = np.broadcast_to(np.asarray(hint, float), C.shape)
    Np = hint - (hint * T).sum(1, keepdims=True) * T
    Np /= np.linalg.norm(Np, axis=1, keepdims=True)
    B = np.cross(T, Np)
    al = np.linspace(0, 2 * np.pi, na, endpoint=False)
    R = C[:, None, :] + B[:, None, :] * (w[:, None, None] * np.cos(al)[None, :, None]) + Np[:, None, :] * (h[:, None, None] * np.sin(al)[None, :, None])
    return latlon(C[0], R[1:-1], C[-1])


def make(name, V, F, scale, z0, role, rgb, closed=True, ref=None, subsurf=0, ovr=None, noshadow=False):
    bm = bmesh.new()
    vs = [bm.verts.new(tuple(v)) for v in V]
    for f in F:
        bm.faces.new([vs[i] for i in f])
    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if ref is not None:  # open meshes: make normals point away from the reference axis
        dots = [f.normal.dot(f.calc_center_median() - Vector(ref(f.calc_center_median()))) for f in bm.faces]
        if np.mean(dots) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for v in me.vertices:
        v.co = (v.co[0] * scale, v.co[1] * scale, v.co[2] * scale + z0)
    for p in me.polygons:
        p.use_smooth = True
    me.update()
    m = bpy.data.materials.new("m_" + name)
    m.use_nodes = True
    m.diffuse_color = (*rgb, 1)
    pb = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    pb.inputs["Base Color"].default_value = (*rgb, 1)
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o["cs_role"] = role
    if noshadow:
        o["cs_noselfshadow"] = True
    if ovr:
        o["cs_ovr"] = json.dumps(ovr)
    if subsurf:
        md = o.modifiers.new("subsurf", "SUBSURF")
        md.levels = md.render_levels = subsurf
    return o


# ------------------------------------------------------------------ parts
def build_head(P, sc, z0):
    nt, nk = 56, 96
    tt = 0.5 * (1 - np.cos(np.pi * np.arange(1, nt) / nt))
    th = np.linspace(0, 2 * np.pi, nk, endpoint=False)
    rings = head_pt(P, th[None, :], tt[:, None])
    V, F = latlon(head_pt(P, 0.0, 0.0), rings, head_pt(P, 0.0, 1.0))
    o = make("head", V, F, sc, z0, "skin", (0.9, 0.7, 0.3), subsurf=1, noshadow=True)
    o["cs_tvals"] = json.dumps([0.0] + [float(x) for x in np.repeat(tt, nk)] + [1.0])
    return o


def build_ears(P, sc, z0):
    out = []
    s, tt = P["ear"], P["ear_t"]
    hg, wd, tk = 0.25 * s, 0.16 * s, 0.050 * s
    na, nl = 18, 12
    lat = np.linspace(0, np.pi, nl + 2)[1:-1]
    lon = np.linspace(0, 2 * np.pi, na, endpoint=False)
    psi = math.radians(22)
    for side in (1, -1):
        def place(u, v, w):  # local (out, back, up) -> unit coords
            u = u + 0.18 * w
            base = head_pt(P, math.pi / 2, tt)
            x = u * math.cos(psi) - v * math.sin(psi)
            y = u * math.sin(psi) + v * math.cos(psi)
            return np.stack([side * (base[0] + 0.012 + x), base[1] + 0.025 + y, base[2] + w], -1)
        R = np.stack([tk * np.cos(lat)[:, None] * np.ones(na), 0.5 * wd * np.sin(lat)[:, None] * np.cos(lon)[None, :], 0.5 * hg * np.sin(lat)[:, None] * np.sin(lon)[None, :]], -1)
        V, F = latlon(place(tk, 0, 0), place(R[..., 0], R[..., 1], R[..., 2]), place(-tk, 0, 0))
        out.append(make("ear_flap_%d" % side, V, F, sc, z0, "skin", (0.9, 0.7, 0.3), noshadow=True))
        b = np.radians(np.linspace(35, 325, 30))
        Cc = place(np.full_like(b, tk * 0.95), -0.5 * wd * 0.78 * np.cos(b), 0.5 * hg * 0.80 * np.sin(b))
        sp = np.linspace(0, 1, 30)
        r = 0.020 * s * np.sin(np.pi * sp) ** 0.5
        V, F = sweep(Cc, np.stack([np.full_like(b, side * 1.0), np.zeros_like(b), np.zeros_like(b)], -1), r, r * 0.8)
        out.append(make("ear_helix_%d" % side, V, F, sc, z0, "skin", (0.9, 0.7, 0.3), noshadow=True))
        out[-1]["cs_noline"] = True
    return out


HAIR_LOCKS = [  # (name, [(theta_deg, t) ...], half-width, half-thickness factor, flare = tip lift off the skull, lift = mid-lock bulge out of the skull -> lumpy silhouette)
    ("back", [(180, 0.985), (180, 0.80), (180, 0.55), (180, 0.36)], 0.30, 1.30, 0.07, 0.00),
    ("side_l", [(-35, 0.99), (-75, 0.90), (-98, 0.74), (-106, 0.55)], 0.19, 1.10, 0.10, 0.03),
    ("side_r", [(35, 0.99), (78, 0.91), (100, 0.80), (108, 0.70)], 0.18, 1.10, 0.07, 0.05),
    ("fringe_a", [(22, 0.985), (0, 0.93), (-30, 0.84), (-68, 0.71)], 0.17, 1.05, 0.05, 0.06),
    ("fringe_b", [(-12, 0.985), (-5, 0.93), (6, 0.88), (14, 0.845)], 0.15, 1.0, 0.04, 0.00),
    ("fringe_c", [(12, 0.985), (28, 0.94), (48, 0.87), (72, 0.80)], 0.15, 1.0, 0.06, 0.045),
]


def build_hair(P, sc, z0):
    out = []
    n = 44
    s = np.linspace(0, 1, n)
    prof = np.clip(s / 0.10, 0, 1) ** 0.5 * np.clip(1 - s ** 2.3, 0, 1) ** 0.8
    for name, ctrl, w0, hk, flare, lift in HAIR_LOCKS:
        c = catmull(ctrl, n)
        th, t = np.radians(c[:, 0]), c[:, 1]
        S, N = head_pt(P, th, t), surf_n(P, th, t)
        h = P["hair_h"] * hk * prof ** 0.7
        C = S + N * (P["hair_off"] + 0.4 * h + flare * s ** 2.0 + lift * np.sin(np.pi * np.clip(s * 1.25, 0, 1)) ** 1.5)[:, None]
        V, F = sweep(C, N, w0 * P["hair_w"] * prof, h)
        out.append(make("hair_" + name, V, F, sc, z0, "hair", (0.05, 0.05, 0.06), noshadow=True))
    p0 = head_pt(P, math.radians(8), 0.975) + np.array([0, 0, 0.0])
    cw = catmull([p0 + [0, 0.02, -0.01], p0 + [0, 0.00, 0.07], p0 + [0.0, -0.04, 0.14], p0 + [0.0, -0.10, 0.18]], n)
    pr = np.clip(s / 0.12, 0, 1) ** 0.5 * (1 - s ** 1.6) ** 0.9
    V, F = sweep(cw, (0, -1, 0), 0.040 * pr, 0.024 * pr)
    out.append(make("hair_cowlick", V, F, sc, z0, "hair", (0.05, 0.05, 0.06), noshadow=True))
    return out


def ring_xy(w, d, y0, z, nk=64, n_exp=2.5):
    a = np.linspace(0, 2 * np.pi, nk, endpoint=False)
    ca, sa = np.cos(a), np.sin(a)
    x = np.sign(ca) * np.abs(ca) ** (2 / n_exp)
    y = np.sign(sa) * np.abs(sa) ** (2 / n_exp)
    return np.stack([w * x, y0 + d * y, np.full_like(a, z)], -1)


def build_body(P, sc, z0):
    out = []
    nr_, nd_ = P["head_w"] * P["neck_w"] / 2, 0.85 * P["head_w"] * P["neck_w"] / 2
    yn = 0.10
    # neck: ellipse tube from inside the head down into the shirt
    zs = np.linspace(0.28, -P["neck_len"] - 0.25, 12)
    rings = np.stack([ring_xy(nr_ * (1 + 0.10 * np.clip((-z) / 0.5, 0, 1)), nd_, yn, z, n_exp=2.0) for z in zs])
    V, F = tube(rings)
    out.append(make("neck", V, F, sc, z0, "skin", (0.9, 0.7, 0.3), ref=lambda c: (0, yn, c[2]), noshadow=True))
    # shirt: collar -> shoulders -> chest (superellipse rings, constant dz so stripes align with ring boundaries)
    zc = -P["neck_len"] + 0.03
    dz = P["stripe_h"] / 4
    nz = int((1.55 + 0.0) / dz)
    zl = zc - dz * np.arange(nz + 1)
    wn, dn = nr_ * 1.18, nd_ * 1.18
    u = np.clip((zc - zl) / P["sh_drop"], 0, 1)
    ease = 1 - (1 - u) ** 3.0
    Wt = wn + (P["sh_half"] - wn) * ease
    Wt = Wt * (1 - 0.05 * np.clip((zc - zl - P["sh_drop"]) / 0.6, 0, 1))
    Dt = dn + (P["trunk_d"] - dn) * ease
    shirt = np.stack([ring_xy(Wt[i], Dt[i], yn, zl[i], nk=72, n_exp=2.4) for i in range(len(zl))])
    V, F = tube(shirt)
    ref = lambda c: (0, yn, c[2])  # noqa: E731
    out.append(make("shirt", V, F, sc, z0, "cloth", (0.9, 0.3, 0.2), ref=ref))
    # sleeves: capsule-like arms hanging from the shoulder tips
    ra = P["arm_r"]
    za = zl[int(P["sh_drop"] / dz) - 1]
    for side in (1, -1):
        xa = side * (P["sh_half"] * 0.955 - ra)
        zz = np.concatenate([za + ra * np.cos(np.linspace(np.pi / 2, 0, 8, endpoint=False)[1:]), za - dz * np.arange(0, int(1.4 / dz))])
        rr = np.concatenate([ra * np.sqrt(np.clip(1 - ((zz[:7] - za) / ra) ** 2, 0, 1)), np.full(len(zz) - 7, ra)])
        a = np.linspace(0, 2 * np.pi, 40, endpoint=False)
        arm = np.stack([np.stack([xa + r * np.cos(a), yn + 0.9 * r * np.sin(a), np.full_like(a, z)], -1) for z, r in zip(zz, rr)])
        V, F = tube(arm)
        out.append(make("sleeve_%d" % side, V, F, sc, z0, "cloth", (0.9, 0.3, 0.2), ref=(lambda xa_: (lambda c: (xa_, yn, c[2])))(xa)))
    # stripes: duplicate every second ring-band of the shirt and sleeves 1.2 mm out, paper colour
    for o in [o for o in out if o.name.startswith(("shirt", "sleeve"))]:
        out.append(stripes(o, P, sc, z0, zc, dz))
    # collar rib (paper) round the neck base
    b = np.linspace(0, 2 * np.pi, 56, endpoint=False)
    Cc = np.stack([wn * np.cos(b), yn + dn * np.sin(b), np.full_like(b, zc)], -1)
    rib = []
    al = np.linspace(0, 2 * np.pi, 10, endpoint=False)
    rr_ = 0.020
    nrm = np.stack([np.cos(b) / wn, np.sin(b) / dn, 0 * b], -1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    for k in range(len(b)):
        rib.append(Cc[k] + nrm[k][None, :] * (rr_ * np.cos(al))[:, None] + np.array([0, 0, 1.0])[None, :] * (rr_ * 0.9 * np.sin(al))[:, None])
    rib = np.array(rib)
    rib = np.concatenate([rib, rib[:1]], 0)
    V, F = tube(rib, cap_end=False)
    out.append(make("collar", V, F, sc, z0, "stone", (0.95, 0.9, 0.8), ref=lambda c: (0, yn, c[2])))
    return out


def stripes(o, P, sc, z0, zc, dz):
    me = o.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    keep = []
    for f in bm.faces:
        zm = (f.calc_center_median().z - z0) / sc
        band = int(math.floor((zc - zm) / P["stripe_h"]))
        if band % 2 == 1:
            keep.append(f)
    idx, V, F = {}, [], []
    for f in keep:
        face = []
        for v in f.verts:
            if v.index not in idx:
                idx[v.index] = len(V)
                V.append(np.array(v.co) + np.array(v.normal) * 0.0014)
            face.append(idx[v.index])
        F.append(face)
    bm.free()
    m = bpy.data.meshes.new(o.name + "_stripes")
    m.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
    for p in m.polygons:
        p.use_smooth = True
    m.update()
    mat = bpy.data.materials.new("m_" + o.name + "_stripes")
    mat.use_nodes = True
    mat.diffuse_color = (0.95, 0.9, 0.8, 1)
    m.materials.append(mat)
    s = bpy.data.objects.new(o.name + "_stripes", m)
    bpy.context.scene.collection.objects.link(s)
    s["cs_role"], s["cs_noline"] = "stone", True
    return s


def build_decal(P, head, sc, z0, img_by_emo):
    """Ray-cast a grid (front plane, x +-0.5 hh, z -0.05..0.80 hh above the chin) onto the head, push out 1.5 mm; UV = planar xz."""
    dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(head, dg)
    NX, NZ = 120, 132
    xs, zs = np.linspace(-0.5, 0.5, NX) * sc, z0 + np.linspace(-0.05, 0.80, NZ) * sc
    idx = -np.ones((NZ, NX), int)
    V, UV = [], []
    for j, z in enumerate(zs):
        for i, x in enumerate(xs):
            h = bvh.ray_cast(Vector((x, -3 * sc, z)), Vector((0, 1, 0)))
            if h[0] is not None:
                idx[j, i] = len(V)
                V.append(np.array(h[0]) + np.array(h[1]) * 0.0015 * sc)
                UV.append(((x / sc + 0.5), (z - z0) / sc / 0.85 + 0.05 / 0.85))
    F = [(idx[j, i], idx[j, i + 1], idx[j + 1, i + 1], idx[j + 1, i]) for j in range(NZ - 1) for i in range(NX - 1)
         if min(idx[j, i], idx[j, i + 1], idx[j + 1, i], idx[j + 1, i + 1]) >= 0]
    me = bpy.data.meshes.new("decal")
    me.from_pydata([tuple(float(c) for c in v) for v in V], [], [tuple(int(v) for v in f) for f in F])
    layer = me.uv_layers.new(name="front")
    vi = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", vi)
    layer.data.foreach_set("uv", np.array(UV)[vi].ravel())
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.new("decal_mat")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img_by_emo["neutral"]
    mat.node_tree.links.new(tex.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    me.materials.append(mat)
    o = bpy.data.objects.new("decal", me)
    bpy.context.scene.collection.objects.link(o)
    o["cs_role"], o["cs_noselfshadow"] = "decal", True
    return o, tex


# ------------------------------------------------------------------ face textures (system python)
def tex_spec(P):
    N, Hp = 1024, 870
    px = lambda x: (x + 0.5) * N  # noqa: E731
    py = lambda t: (1 - (t + 0.05) / 0.85) * Hp  # noqa: E731
    te, r = 1 - P["eye_line"], eye_geom(P)
    sep = P["eye_sep"]
    return dict(W=N, H=Hp, eyes=[[1, px(sep / 2), py(te)], [-1, px(-sep / 2), py(te)]], re=r * N / 0.55, nose=[px(0), py(P["nose_t"] - P["nose_mark"])],
                mouth=[px(0), py(1 - P["mouth_line"])], hh=N, iris=[0.38, 0.22, 0.08], brow=[0.1, 0.1, 0.1])


def draw_eye_big(cv, c, s, kind, r, col):
    """cf_tex.draw_eye with rounder, taller open eyes and a bigger iris (same strokes, other numbers)."""
    import cf_tex as T
    if kind == "happy":
        return T.draw_eye_orig(cv, c, s, kind, r, col)
    ex, ey = c
    t = np.linspace(-1, 1, 40)
    X = ex + s * 1.30 * r * t
    flick = -0.14 * r * np.clip(t, 0, 1) ** 2
    top, bot = (1.00, 0.78) if kind == "open" else (1.12, 0.96)
    almond = np.vstack([np.c_[X, ey - top * r * (1 - t ** 2) ** 0.75 + flick], np.c_[X, ey + bot * r * (1 - t ** 2) ** 0.8 + flick][::-1]])
    cv.poly(almond, col["paper"])
    am = cv.mask_poly(almond)
    ir = (0.80 if kind == "open" else 0.66) * r
    ic = np.array([ex + s * 0.05 * r, ey + 0.02 * r])
    cv.over(cv.disc(ic, ir) * am, col["iris"])
    cv.over(cv.disc(ic, ir * 0.50) * am, col["ink"])
    cv.over(cv.disc(ic + np.array([-0.30 * ir, -0.34 * ir]), 0.30 * ir) * am, col["paper"])
    cv.over(cv.disc(ic + np.array([0.34 * ir, 0.38 * ir]), 0.13 * ir) * am, col["paper"])
    tt = np.linspace(-1.08, 1.16, 40)
    lid = np.c_[ex + s * 1.30 * r * tt, ey - top * r * np.clip(1 - tt ** 2, 0, 1) ** 0.75 - 0.14 * r * np.clip(tt, 0, 2) ** 2]
    cv.stroke(lid, col["ink"], T.press(0.15 * r if kind == "open" else 0.11 * r, 0.12, 0.6, 2.0, 0.85))


def make_textures():
    sys.path.insert(0, HERE)
    import cf_tex  # noqa: E402
    if not hasattr(cf_tex, "draw_eye_orig"):
        cf_tex.draw_eye_orig = cf_tex.draw_eye
        cf_tex.draw_eye = draw_eye_big
    from PIL import Image  # noqa: E402
    for name, P in SETS.items():
        os.makedirs(os.path.join(TEX, name), exist_ok=True)
        for emo in EMOS:
            a = cf_tex.draw(tex_spec(P), STYLE_TEX, emo, name)
            Image.fromarray(a, "RGBA").save(os.path.join(TEX, name, emo + ".png"))
    print("TEX done")


# ------------------------------------------------------------------ scene + render (Blender)
def new_scene(res):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = res[0], res[1], 100
    me = bpy.data.meshes.new("ground")
    me.from_pydata([(-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)], [], [(0, 1, 2, 3)])
    g = bpy.data.objects.new("ground", me)
    g["cs_role"] = "ground"
    sc.collection.objects.link(g)
    m = bpy.data.materials.new("ground_mat")
    m.use_nodes = True
    m.diffuse_color = (0.55, 0.5, 0.42, 1)
    me.materials.append(m)
    cd = bpy.data.cameras.new("cam")
    cd.lens, cd.sensor_fit, cd.clip_end = 85, "HORIZONTAL", 200
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    return sc, cam


def style(U):
    S = U.resolve(STYLE)
    S["form"].update(head_scale=1.0, neck_scale=1.0, eye_scale=1.0, hand_scale=1.0, arm_thickness=1.0, leg_thickness=1.0)
    S["space"].update(haze_strength=0.0, dof_enabled=False)
    return S


def render_set(name, P, views, res=(520, 520)):
    sys.path.insert(0, BENCH)
    import apply_style as A  # noqa: E402
    import cs_materials as CM  # noqa: E402
    import cs_util as U  # noqa: E402
    sc, cam = new_scene(res)
    H = P["head_h"]
    z0 = (P["heads"] - 1) * H
    head = build_head(P, H, z0)
    build_ears(P, H, z0)
    build_hair(P, H, z0)
    build_body(P, H, z0)
    imgs = {}
    for e in EMOS:
        im = bpy.data.images.load(os.path.join(TEX, name, e + ".png"))
        im.alpha_mode = "STRAIGHT"
        im.use_fake_user = True
        imgs[e] = im
    decal, tex = build_decal(P, head, H, z0, imgs)
    bpy.context.view_layer.update()
    S = style(U)
    os.makedirs(FRAMES, exist_ok=True)
    info = {}
    for vname, az, emos, tag in views:
        for emo in emos:
            CM.restore_materials(sc)
            tex.image = imgs[emo]
            decal.hide_render = tag == "noface"
            target = Vector((0, 0.04 * H, z0 + H * 0.32))
            d = 1.9 * H / 0.4234
            a = math.radians(az)
            cam.location = target + Vector((math.sin(a) * d, -math.cos(a) * d, 0.03 * d))
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
            bpy.context.view_layer.update()
            sc.camera = cam
            A.apply_style(sc, S, 24)
            path = "%s/%s_%s_%s%s.png" % (FRAMES, name, vname, emo, "_noface" if tag == "noface" else "")
            sc.render.filepath = path
            bpy.ops.render.render(write_still=True)
            if tag == "noface":
                info[vname] = face_hull(sc, cam, head, res)
    return info


def face_hull(sc, cam, head, res):
    from bpy_extras.object_utils import world_to_camera_view
    tv = json.loads(head["cs_tvals"])
    pts = []
    for i, v in enumerate(head.data.vertices):
        t = tv[i]
        if 0.10 <= t <= 0.72:
            co = head.matrix_world @ v.co
            nrm = head.matrix_world.to_3x3() @ v.normal
            if nrm.dot(cam.location - co) > 0.15:
                u = world_to_camera_view(sc, cam, co)
                pts.append([u.x * res[0], (1 - u.y) * res[1], t, v.co.x])
    return pts


def main(sets):
    views = [("front", 0, EMOS, "face"), ("q3", 35, EMOS, "face")]
    allinfo = {}
    for nm in sets:
        v = views if nm == "storybook" else [("front", 0, EMOS, "face"), ("q3", 35, ("neutral",), "noface"), ("q3", 35, ("neutral",), "face")]
        if nm == "storybook":
            v = views + [("q3", 35, ("neutral",), "noface")]
        allinfo[nm] = render_set(nm, SETS[nm], v)
    os.makedirs(WORK, exist_ok=True)
    json.dump(allinfo, open("%s/hull_%s.json" % (WORK, "_".join(sets)), "w"))
    print("RENDER done", sets)


if __name__ == "__main__":
    if bpy is None:
        {"tex": make_textures}[sys.argv[1]]()
    else:
        a = sys.argv[sys.argv.index("--") + 1:]
        main(a[1:] if a and a[0] == "render" and len(a) > 1 else list(SETS))
