"""Round 3 cast parts (Blender side only): shells on the head surface (hair caps, grandpa wreath, beard), swept locks, free tubes (braid, glasses, straps), clothes.
Every part is placed by head units (chin = 0, crown = 1, x = character's left, face looks to -y) and ray casts on the real head, so it follows the aged/warped head.
`ctx` (built in cf_cast_base.build_char) carries: H, z0, K, head, hv, hn, hfaces, bvh, surf, wp, eyes (objects), c (ray centre of the skull)."""
import math

import numpy as np
import bmesh  # noqa: F401
import bpy  # noqa: F401
from mathutils import Vector

import cf_base as B
import cf_designed as D

S, G = B.S, B.G


# ------------------------------------------------------------------ coordinates
def coords(V, c, H, z0):
    az = np.degrees(np.arctan2(V[:, 0] - c[0], -(V[:, 1] - c[1])))
    el = np.degrees(np.arctan2(V[:, 2] - c[2], np.hypot(V[:, 0] - c[0], V[:, 1] - c[1])))
    return dict(X=V[:, 0] / H, Y=V[:, 1] / H, W=(V[:, 2] - z0) / H, az=az, el=el, aaz=np.abs(az))


def smooth_border(Vc, Fc, iters=10):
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
    for _ in range(iters):
        Vn = Vc.copy()
        for v_, ns in nb.items():
            if len(ns) == 2:
                Vn[v_] = 0.5 * Vc[v_] + 0.25 * (Vc[ns[0]] + Vc[ns[1]])
        Vc = Vn
    return Vc


def shell(ctx, sdf, tmin, tmax, ramp, name, role="hair", rgb=(0.05, 0.05, 0.06), bump=None):
    """Thin skin-following shell on the head where sdf(coords) > 0. Thickness (head units) tmin at the border -> tmax `ramp` (sdf units) inside; optional multiplicative bump(coords)."""
    V, Nv, F = ctx["hv"], ctx["hn"], ctx["hfaces"]
    H, z0, c = ctx["H"], ctx["z0"], ctx["c"]
    cen = np.array([V[list(f)].mean(0) for f in F])
    keep = np.where(sdf(coords(cen, c, H, z0)) > 0)[0]
    used = sorted({v for i in keep for v in F[i]})
    remap = {v: j for j, v in enumerate(used)}
    kv = coords(V[used], c, H, z0)
    t = tmin + (tmax - tmin) * S(0.0, ramp, sdf(kv))
    if bump is not None:
        t = t * bump(kv)
    Vc = V[used] + Nv[used] * (t * H)[:, None]
    Fc = [tuple(remap[v] for v in F[i]) for i in keep]
    Vc = smooth_border(Vc, Fc)
    return B.mk_obj(name, Vc, Fc, role, rgb)


# ------------------------------------------------------------------ swept locks and free tubes
def lock(ctx, name, ctrl, w0, hk, flare, lift, q, off=0.050, n=40, rgb=(0.05, 0.05, 0.06), tip=0.0):
    """Teardrop lock on the head surface, control points = (azimuth, elevation) of the skull ray (like cf_base.LOCKS)."""
    s = np.linspace(0, 1, n)
    prof = np.clip(s / 0.10, 0, 1) ** 0.5 * (tip + (1 - tip) * np.clip(1 - s ** q, 0, 1) ** 0.9)      # tip > 0: blunt, rounded end instead of a point
    SN = [ctx["surf"](a, e) for a, e in D.catmull(ctrl, n)]
    Sp, Np = np.array([x[0] for x in SN]), np.array([x[1] for x in SN])
    h = 0.050 * hk * prof ** 0.7
    C = Sp + Np * (off + 0.4 * h + flare * s ** 2.0 + lift * np.sin(np.pi * np.clip(s * 1.25, 0, 1)) ** 1.5)[:, None]
    Vl, Fl = D.sweep(C, Np, w0 * prof, h)
    return B.mk_obj(name, np.array(Vl) * ctx["H"] + np.array([0, 0, ctx["z0"]]), Fl, "hair", rgb, recalc=True)


def tube_mesh(C, r, hint, nk=10, closed=False):
    C = np.asarray(C, float)
    r = np.broadcast_to(np.asarray(r, float), (len(C),))
    T = np.gradient(C, axis=0) if not closed else np.roll(C, -1, 0) - np.roll(C, 1, 0)
    T = T / np.linalg.norm(T, axis=1, keepdims=True)
    hint = np.broadcast_to(np.asarray(hint, float), C.shape)
    N = hint - (hint * T).sum(1, keepdims=True) * T
    N = N / np.linalg.norm(N, axis=1, keepdims=True)
    Bn = np.cross(T, N)
    al = np.linspace(0, 2 * np.pi, nk, endpoint=False)
    R = C[:, None, :] + r[:, None, None] * (np.cos(al)[None, :, None] * N[:, None, :] + np.sin(al)[None, :, None] * Bn[:, None, :])
    if closed:
        return D.tube(np.concatenate([R, R[:1]], 0), cap_end=False)
    return D.latlon(C[0], R[1:-1], C[-1])


def set_ovr(o, hex_, flat=False):
    """Per-object colour override of the style (cs_materials.ovr_colour): bypasses the cloth role colour; flat = no shading (thin frames)."""
    import json
    o["cs_ovr"] = json.dumps(dict(colour=hex_, **({"flat": True} if flat else {})))
    return o


def tube_obj(ctx, name, C, r, hint, role="hair", rgb=(0.05, 0.05, 0.06), nk=10, closed=False, noline=False, ovr=None, flat=False):
    V, F = tube_mesh(C, r, hint, nk, closed)
    o = B.mk_obj(name, np.array(V) * ctx["H"] + np.array([0, 0, ctx["z0"]]), F, role, rgb, recalc=True)
    if noline:
        o["cs_noline"] = True
    if ovr:
        set_ovr(o, ovr, flat)
    return o


def front_patch(ctx, bvh, hw, z_top, z_bot, off, name, hex_, nu=22, nv=40):
    """Smooth cloth patch on the camera-side of the torso (ray casts), half-width hw(z) (head units), z_top -> z_bot; crisp straight/curved edges instead of face staircases."""
    zs, us = np.linspace(z_top, z_bot, nv + 1), np.linspace(-1, 1, nu + 1)
    P = np.zeros((nv + 1, nu + 1, 3))
    for j, z in enumerate(zs):
        for i, u in enumerate(us):
            p, n = front_hit(ctx, bvh, u * max(hw(z), 1e-4), z)
            P[j, i] = p + n * off if p is not None else (u * hw(z), -0.2, z)
    F = [(j * (nu + 1) + i, (j + 1) * (nu + 1) + i, (j + 1) * (nu + 1) + i + 1, j * (nu + 1) + i + 1) for j in range(nv) for i in range(nu)]
    o = B.mk_obj(name, P.reshape(-1, 3) * ctx["H"] + np.array([0, 0, ctx["z0"]]), F, "cloth", (0.5, 0.5, 0.5))
    return set_ovr(o, hex_)


def front_hit(ctx, bvh, x, z):
    """Front surface point (head units) and normal at head-unit (x, z), ray from the camera side."""
    H, z0 = ctx["H"], ctx["z0"]
    h = bvh.ray_cast(Vector((x * H, -3 * H, z0 + z * H)), Vector((0, 1, 0)))
    if h[0] is None:
        return None, None
    n = np.array(h[1])
    return (np.array(h[0]) - np.array([0, 0, z0])) / H, n / np.linalg.norm(n)


def eye_info(ctx):
    """[(sign, ex, ez, R)] in head units for each eyeball."""
    H, z0, out = ctx["H"], ctx["z0"], []
    for o in ctx["eyes"]:
        R = max(np.linalg.norm(np.array(v.co)) for v in o.data.vertices) / H
        out.append((1 if o.location[0] > 0 else -1, o.location[0] / H, (o.location[2] - z0) / H, R))
    return out


def ear_center(ctx):
    p = ctx["wp"](np.array([[0.37, -0.02, 0.45]]))[0]
    return np.array([p[0], p[1] + ctx["dy"], p[2]])


# ------------------------------------------------------------------ hair
HL_KID = [(0, 36), (25, 34), (50, 26), (72, 12), (95, -1), (120, -13), (150, -32), (180, -46)]
HL_NB = [(0, 37), (18, 35), (40, 28), (65, 17), (95, 8), (115, -8), (140, -30), (180, -46)]


def hair_kid(ctx):
    hl = lambda k: np.interp(k["aaz"], [a for a, _ in HL_KID], [e for _, e in HL_KID]) + 2.0 * np.sin(np.radians(k["az"]) * 5.0)  # noqa: E731
    out = [shell(ctx, lambda k: np.minimum(k["el"] - hl(k), (k["W"] - 0.12) * 120), 0.006, 0.058, 20.0, "hair_cap",
                 bump=lambda k: 1.0 + 0.10 * np.sin(np.radians(k["az"]) * 3.0 + 1.0) * S(0, 1, (k["el"] - hl(k)) / 30.0) + 0.22 * S(0, 1, (k["el"] - 55) / 30.0))]
    bangs = [("b1", [(-42, 72), (-43, 58), (-42, 44), (-40, 30)], 0.15), ("b2", [(-20, 78), (-21, 64), (-20, 48), (-18, 25)], 0.15),
             ("b3", [(4, 82), (3, 68), (4, 52), (5, 22)], 0.15), ("b4", [(26, 78), (27, 64), (26, 49), (25, 26)], 0.15),
             ("b5", [(46, 68), (47, 57), (46, 46), (44, 29)], 0.14)]
    for nm, ctrl, w0 in bangs:
        out.append(lock(ctx, "hair_" + nm, ctrl, w0, 1.0, 0.035, 0.015, 2.3, off=0.034, tip=0.42))
    # cowlick: a fat curled tuft standing up from the front of the crown, bent to the character's right
    P0, N0 = ctx["surf"](8, 80)
    t = np.linspace(0, 1, 26)
    C = P0[None, :] + N0[None, :] * 0.02 + np.c_[-0.11 * t ** 1.7, -0.06 * np.sin(np.pi * t * 0.8) - 0.03 * t, 0.105 * np.sin(np.pi * t * 0.62)]
    r = 0.064 * np.clip(t / 0.18, 0, 1) ** 0.5 * (1 - 0.85 * t ** 2.2)
    out.append(tube_obj(ctx, "hair_cowlick", C, np.maximum(r, 0.006), (0, -1, 0), nk=10))
    return out


def hair_grandpa(ctx):
    xe, ye, we = ear_center(ctx)
    e_lo = lambda a: np.interp(a, [58, 85, 106, 120, 140, 160, 180], [14, 12, 10, 2, -16, -28, -34])  # noqa: E731
    e_hi = lambda a: np.interp(a, [58, 85, 106, 120, 140, 160, 180], [20, 23, 25, 26, 26, 26, 26])  # noqa: E731

    def sdf(k):
        ed = np.hypot(np.abs(k["X"]) - abs(xe), np.hypot(k["Y"] - ye, k["W"] - we)) - 0.19
        return np.minimum.reduce([k["el"] - e_lo(k["aaz"]), e_hi(k["aaz"]) - k["el"], k["aaz"] - 58.0, ed * 115.0])
    return [shell(ctx, sdf, 0.008, 0.040, 6.0, "hair_wreath", bump=lambda k: 1.0 + 0.26 * np.sin(np.radians(k["az"]) * 7.0 + 0.5))]


def hair_neighbor(ctx):
    hl = lambda k: np.interp(k["aaz"], [a for a, _ in HL_NB], [e for _, e in HL_NB]) + 1.2 * np.sin(np.radians(k["az"]) * 4.0)  # noqa: E731
    out = [shell(ctx, lambda k: np.minimum(k["el"] - hl(k), (k["W"] - 0.12) * 120), 0.012, 0.100, 22.0, "hair_cap",
                 bump=lambda k: (1.0 + 0.30 * S(0, 1, (k["el"] - 35) / 35.0)) * (1 - 0.55 * G(k["X"], 0.0, 0.016) * S(0, 1, (k["el"] - 30) / 8.0) * S(100, 80, k["aaz"])))]   # round 6: volume + centre part
    for sgn in (-1, 1):                                                       # side-swept locks from the part to the temples (the cap alone read as a bald head)
        for nm_, ctrl, w0 in (("a", [(3, 84), (9, 68), (20, 52), (34, 41)], 0.17), ("b", [(8, 87), (20, 71), (36, 57), (52, 46)], 0.17)):
            out.append(lock(ctx, "hair_s%s%d" % (nm_, sgn), [(sgn * a_, e_) for a_, e_ in ctrl], w0, 1.0, 0.03, 0.012, 2.3, off=0.052, tip=0.35))
    # braid: one tapered mass from the nape over the character's left (+x) shoulder down the chest, plait bumps, tied end
    P0, N0 = ctx["surf"](165, -22)
    zc = -ctx["K"]["P"]["neck_len"] + 0.03
    pts = np.array([P0 + N0 * 0.02, [0.26, 0.27, zc + 0.10], [0.48, 0.12, zc - 0.02], [0.60, -0.04, zc - 0.16], [0.60, -0.13, zc - 0.40], [0.58, -0.17, zc - 0.68], [0.57, -0.18, zc - 0.84]])
    n = 60
    C = D.catmull(pts, n)
    s = np.linspace(0, 1, n)
    r = (0.098 * (1 - 0.38 * s) * np.clip(s / 0.06, 0, 1) ** 0.4 * (1 + 0.13 * np.cos(2 * np.pi * 7 * s)) * np.clip(1 - np.clip((s - 0.965) / 0.035, 0, 1) ** 2, 0.0, 1))
    out.append(tube_obj(ctx, "hair_braid", C, np.maximum(r, 0.004), (1, 0, 0), nk=12))
    i_t = int(0.93 * (n - 1))
    out.append(tube_obj(ctx, "braid_tie", C[i_t - 2:i_t + 3], 0.070, (1, 0, 0), role="cloth", nk=10, ovr=ctx["K"]["tie"]))
    return out


# ------------------------------------------------------------------ grandpa: bushy brows, short beard mass, thin round glasses
def brows_bushy(ctx):
    out = []
    for sgn, ex, ez, R in eye_info(ctx):
        xin, xout = abs(ex) - 0.105, abs(ex) + 0.105
        t = np.linspace(0, 1, 16)
        xs = xin + (xout - xin) * t
        zs = ez + 0.185 + 0.045 * np.sin(np.pi * t * 0.85) - 0.060 * t ** 1.5
        P, Nn = [], []
        for x, z in zip(xs, zs):
            p, nn = front_hit(ctx, ctx["bvh"], sgn * x, z)
            if p is None:
                p, nn = P[-1], Nn[-1]
            P.append(p)
            Nn.append(nn)
        P, Nn = np.array(P), np.array(Nn)
        prof = np.clip(t / 0.10, 0, 1) ** 0.5 * (1 - np.clip((t - 0.55) / 0.45, 0, 1) ** 1.6 * 0.9)
        C = P + Nn * (0.026 + 0.016 * prof[:, None])
        w, h = 0.046 * prof + 0.004, 0.044 * prof + 0.004
        Vl, Fl = D.sweep(C, Nn, w, h)
        out.append(B.mk_obj("hair_brow_%d" % sgn, np.array(Vl) * ctx["H"] + np.array([0, 0, ctx["z0"]]), Fl, "hair", (0.9, 0.9, 0.9), recalc=True))
    return out


def beard(ctx):
    wm = float(ctx["wp"].zmap(B.MOUTH_W0))
    xs = [0.0, 0.07, 0.12, 0.18, 0.26, 0.31]
    tops = [wm + 0.050, wm + 0.060, wm + 0.085, wm + 0.125, wm + 0.215, wm + 0.270]

    def sdf(k):
        ax = np.abs(k["X"])
        lo = -0.07 + 0.13 * S(0.04, 0.30, ax)                      # the lower edge follows the jaw instead of a flat cut at the neck
        return np.minimum.reduce([np.interp(ax, xs, tops) - k["W"], k["W"] - lo, 0.345 - ax, (0.09 - k["Y"]) * 1.0])
    thick = lambda k: 1.0 + 0.55 * G(k["W"], 0.03, 0.10) - 0.25 * S(0.28, 0.42, np.abs(k["X"]))  # noqa: E731
    return [shell(ctx, sdf, 0.008, 0.044, 0.07, "hair_beard", rgb=(0.9, 0.9, 0.9), bump=thick)]


def glasses(ctx):
    """Thin round frames (flat ink), lens highlight, bridge and temple arms to the ears; the eyes stay visible through the open lenses."""
    H = ctx["H"]
    ei = eye_info(ctx)
    rl, r_t = 0.108, 0.0068                                  # round 6: smaller lenses, the eyes moved towards the nose (the rims touched)
    ys = []
    for sgn, ex, ez, R in ei:
        for a in np.linspace(0, 2 * np.pi, 16, endpoint=False):
            p, _ = front_hit(ctx, ctx["bvh"], ex + rl * 0.85 * math.cos(a), ez + rl * 0.85 * math.sin(a))
            if p is not None:
                ys.append(p[1])
        ys.append(float(ctx["eyes"][0].location[1] / H - R))
    yf = min(ys) - 0.028
    ctx["glass_y"] = yf
    ink, out = "#1C1B26", []
    for sgn, ex, ez, R in ei:
        a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        out.append(tube_obj(ctx, "glass_ring_%d" % sgn, np.c_[ex + rl * np.cos(a), np.full_like(a, yf), ez + rl * np.sin(a)], r_t, (0, -1, 0), role="cloth", nk=8, closed=True, noline=True, ovr=ink, flat=True))
        t = np.linspace(0, 1, 5)
        C2 = np.c_[ex + sgn * rl * (0.50 - 0.34 * t), np.full(5, yf - 0.003), ez + rl * (0.42 + 0.34 * t)]
        out.append(tube_obj(ctx, "glass_glint_%d" % sgn, C2, 0.0042, (0, -1, 0), role="cloth", nk=6, noline=True, ovr="#F4E9D2", flat=True))
    xe, ez0 = abs(ei[0][1]), ei[0][2]
    br = np.array([[xe - rl, yf, ez0 + 0.01], [0.55 * (xe - rl), yf + 0.022, ez0 + 0.04], [0.0, yf + 0.030, ez0 + 0.048], [-0.55 * (xe - rl), yf + 0.022, ez0 + 0.04], [-(xe - rl), yf, ez0 + 0.01]])
    out.append(tube_obj(ctx, "glass_bridge", D.catmull(br, 20), r_t, (0, 0, 1), role="cloth", nk=8, noline=True, ovr=ink, flat=True))
    xc, yc, wc = ear_center(ctx)
    for sgn, ex, ez, R in ei:
        p0 = np.array([sgn * (abs(ex) + rl), yf, ez + 0.012])
        p2 = np.array([sgn * (abs(xc) - 0.060), yc - 0.02, ez + 0.012])
        pm = 0.5 * (p0 + p2) + np.array([sgn * 0.01, 0, 0])
        out.append(tube_obj(ctx, "glass_arm_%d" % sgn, D.catmull(np.array([p0, pm, p2]), 16), r_t, (0, 0, 1), role="cloth", nk=8, noline=True, ovr=ink, flat=True))
    return out


# ------------------------------------------------------------------ clothes
def recolor(o, hex_):
    set_ovr(o, hex_)


def _torso_bvh(shirt):
    V, _, F = B.mesh_arrays(shirt)
    return B.BVHTree.FromPolygons([tuple(v) for v in V], F)


def inflate(o, grow, H, name, hex_):
    """Closed copy of body object `o` pushed out along its vertex normals (vest over the shirt)."""
    V, Nv, F = B.mesh_arrays(o)
    c = B.mk_obj(name, V + Nv * (grow * H), F, "cloth", (0.5, 0.5, 0.5))
    return set_ovr(c, hex_)


def vest(ctx, shirt, zc, hex_vest, hex_shirt):
    """Plain warm vest = inflated torso; the shirt shows in a crisp V at the front (a smooth patch on the torso, slightly above the vest)."""
    H = ctx["H"]
    v = inflate(shirt, 0.016, H, "vest", hex_vest)
    hw = lambda w: 0.25 * np.clip(1 - (zc - w) / 0.55, 0, 1)  # noqa: E731
    return [v, front_patch(ctx, _torso_bvh(shirt), hw, zc + 0.01, zc - 0.55, 0.024, "vest_v", hex_shirt, nu=18, nv=30)]


def apron(ctx, shirt, zc, hex_apron):
    zb = zc - 0.30
    bw = lambda z: 0.19 + 0.17 * S(0.0, 0.55, zb - z)  # noqa: E731
    bv = _torso_bvh(shirt)
    out = [front_patch(ctx, bv, bw, zb, zb - 1.3, 0.020, "apron", hex_apron)]
    for sgn in (1, -1):
        pts = []
        for x, z in ((0.19, zb - 0.01), (0.18, 0.5 * (zb + zc)), (0.15, zc + 0.01)):
            p, nn = front_hit(ctx, bv, sgn * x, z)
            pts.append(p + nn * 0.024 if p is not None else np.array([sgn * x, -0.1, z]))
        out.append(tube_obj(ctx, "apron_strap_%d" % sgn, D.catmull(np.array(pts), 14), 0.020, (0, -1, 0), role="cloth", nk=8, ovr=hex_apron))
    return out
