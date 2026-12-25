"""Round 4 hands: the CC0 artist hand of Blender Studio "Human Base Meshes" (object "Hand - Stylized ", Julien Kaspar, CC0) replaces the hand that code used to loft from the wrist ring.
Native rest pose: wrist at z = 0 (closed cap, cut here), fingers point to -z, thumb to +x, palm side +y  (= a RIGHT hand). Metres.
Posing is by vertices, no rig: every finger is a swept body around its own centre line; the centre line is bent at three joints (MCP, PIP, DIP) with smooth fall-off (smoothstep over the joint),
the vertex keeps its offset in the finger's own frame; neighbouring fingers share wall vertices, so the displacement is blended across lanes by x. The thumb is bent the same way around its own axis.
Placement: native -> world is  p = c + s * (ux * th + uy * p_ + uz * (-f))  with th = f x p_ (right hand) or p_ x f (left hand): a plain rotation for the right hand, a mirror for the left one
(then the polygon winding is reversed). The open wrist ring is welded to the forearm ring by two lofted rings + a zipper (quads / triangles)."""
import math

import numpy as np

import cf_base as B

S = B.S
OBJ = "Hand - Stylized "
Z_MCP = -0.115               # native z of the finger knuckles (MCP joints)
FINGER_LEN, FINGER_THICK = 0.94, 1.14      # round 5
LEN_REF = 0.205              # native hand length used for scaling: crease (z = -0.03) to the middle fingertip (z = -0.235)
_C = {}


def _unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def _quad(f):
    f = list(f)
    return tuple(f) if len(f) == 4 else (f[0], f[1], f[2], f[2])


# ------------------------------------------------------------------ load + segmentation (once)
def load():
    if "h" in _C:
        return _C["h"]
    import bpy
    with bpy.data.libraries.load(B.BLEND, link=False) as (src, dst):
        dst.objects = [OBJ]
    o = dst.objects[0]
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    V = co.reshape(-1, 3)
    polys = [list(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    cen = V.mean(0)
    sg = 0.0
    for f in polys:                                                       # outward winding (Blender normal of the first 3 verts)
        P = V[f]
        sg += float(np.cross(P[1] - P[0], P[2] - P[0]) @ (P.mean(0) - cen))
    if sg < 0:
        polys = [f[::-1] for f in polys]
    keep = [f for f in polys if V[f, 2].min() < -0.002]                   # drop the flat wrist cap -> open wrist ring at z ~ 0
    used = np.unique(np.concatenate(keep))
    remap = -np.ones(len(V), int)
    remap[used] = np.arange(len(used))
    V = V[used].copy()
    polys = [[int(remap[i]) for i in f] for f in keep]
    cnt = {}
    for f in polys:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            e = (min(a, b), max(a, b))
            cnt[e] = cnt.get(e, 0) + 1
    ring = np.array(sorted({v for e, c in cnt.items() if c == 1 for v in e}), int)
    rc = V[ring].mean(0)
    ring = ring[np.argsort(np.arctan2(V[ring, 1] - rc[1], V[ring, 0] - rc[0]))]    # ascending angle about the ring centre in the (x, y) plane
    # four finger lanes: k-means on x of the finger-only region
    sel = (V[:, 2] < -0.17)
    x = V[sel, 0]
    cx = np.array([0.040, 0.012, -0.016, -0.038])
    for _ in range(30):
        lab = np.abs(x[:, None] - cx[None]).argmin(1)
        cx = np.array([x[lab == k].mean() for k in range(4)])
    lanes = []
    for k in range(4):
        m = (V[:, 2] < -0.14) & (np.abs(V[:, 0] - cx[k]) < 0.0135)
        A = np.polyfit(V[m, 2], V[m, 0], 1)
        yc = 0.5 * (V[m, 1].min() + V[m, 1].max())
        f = _unit([-A[0], 0.0, -1.0])
        O = np.array([np.polyval(A, Z_MCP), yc, Z_MCP])
        lanes.append(dict(O=O, f=f, L=(Z_MCP - float(V[m, 2].min())) / abs(f[2]), A=A))
    # thumb axis: tip = the lowest vertex with x > 0.058; base on the thenar
    tm = (V[:, 0] > 0.058) & (V[:, 2] > -0.16)
    tip = V[tm][V[tm, 2].argmin()]
    tb = np.array([0.043, 0.014, -0.052])
    th = dict(B=tb, f=_unit(tip - tb), L=float(np.linalg.norm(tip - tb)), tip=tip)
    h = dict(V=V, polys=polys, ring=ring, rc=rc, cx=cx, lanes=lanes, thumb=th)
    _C["h"] = h
    return h


# ------------------------------------------------------------------ pose
def _sweep(v, O, f, p, L, ang, joints, deltas, wide=0.0):
    """Bend the swept body around the straight axis (O, f) (palm side p): returns the new positions of all vertices v (those before the knuckle stay)."""
    l = _unit(np.cross(f, p))
    d = v - O
    s = d @ f
    ow, op = d @ l, d @ p
    u = np.linspace(-0.04, L * 1.12, 220)

    def phi(s_):
        r = 0.0
        for j, (sj, dj, aj) in enumerate(zip(joints, deltas, ang)):
            r = r + math.radians(aj) * S(sj - dj, sj + dj, s_)
        return r
    ph = phi(u)
    T = f[None] * np.cos(ph)[:, None] + p[None] * np.sin(ph)[:, None]
    seg = 0.5 * (T[1:] + T[:-1]) * np.diff(u)[:, None]
    C = np.vstack([np.zeros(3), np.cumsum(seg, 0)]) + (O + f * u[0])[None]
    sc = np.clip(s, u[0], u[-1])
    Cs = np.stack([np.interp(sc, u, C[:, k]) for k in range(3)], 1) + f[None] * (s - sc)[:, None]
    ph_v = phi(sc)
    Nv = p[None] * np.cos(ph_v)[:, None] - f[None] * np.sin(ph_v)[:, None]
    return Cs + np.outer(ow, l) + Nv * op[:, None], (u, C, ph)


def pose(spec):
    """spec: fingers = 4 total flexion angles (deg; index .. pinky), thumb = (MCP, IP) deg, split = share of the total at MCP / PIP / DIP. Returns (V posed, info)."""
    h = load()
    V = h["V"]
    tot = np.asarray(spec.get("fingers", [0, 0, 0, 0]), float)
    sh = np.asarray(spec.get("split", (0.36, 0.40, 0.24)), float)
    p = np.array([0.0, 1.0, 0.0])
    # lane weights (softmax on |x - lane centre|)
    cxv = h["cx"]
    gap = float(np.mean(np.abs(np.diff(cxv))))
    xx = V[:, 0]
    lg = -((xx[:, None] - cxv[None]) / (0.42 * gap)) ** 2
    lg -= lg.max(1, keepdims=True)
    wl = np.exp(lg)
    wl /= wl.sum(1, keepdims=True)
    th = h["thumb"]
    ts = (V - th["B"]) @ th["f"]
    dist = np.linalg.norm((V - th["B"]) - np.outer(ts, th["f"]), axis=1)
    wt = (1 - S(0.014, 0.024, dist)) * S(0.0, 0.5 * th["L"], ts) * (V[:, 0] > 0.028)
    V0 = V
    V = V0.copy()                                                     # round 5: fingers a little shorter and thicker (about each finger's own axis, beyond the knuckle line)
    for k, ln in enumerate(h["lanes"]):
        d_ = V0 - ln["O"]
        s_ = d_ @ ln["f"]
        w_ = (wl[:, k] * (1 - wt) * S(0.0, 0.03, s_))[:, None]
        V = V + w_ * ((np.outer(s_, ln["f"]) * FINGER_LEN + (d_ - np.outer(s_, ln["f"])) * FINGER_THICK + ln["O"]) - V0)
    td_ = V0 - th["B"]
    V = V + (wt[:, None] * ((np.outer(ts, th["f"]) * 0.97 + (td_ - np.outer(ts, th["f"])) * 1.10 + th["B"]) - V0))
    new = V.copy()
    acc = np.zeros_like(V)
    ctr = []
    for k, ln in enumerate(h["lanes"]):
        L = ln["L"] * FINGER_LEN
        joints = (0.0, 0.46 * L, 0.73 * L)
        deltas = (0.010, 0.012, 0.010)
        a = tot[k] * sh
        D, (u, C, ph) = _sweep(V, ln["O"], ln["f"], p, L, a, joints, deltas)
        ctr.append((u, C, ph, ln["f"]))
        acc += (wl[:, k] * (1 - wt))[:, None] * (D - V)
    tf = th["f"]
    pt = _unit(np.array([-0.55, 0.83, 0.0]) - tf * (tf @ np.array([-0.55, 0.83, 0.0])))
    ta = spec.get("thumb", (0.0, 0.0))
    Dt, (ut, Ct, pht) = _sweep(V, th["B"] + tf * 0.5 * th["L"], tf, pt, 0.5 * th["L"], ta, (0.0, 0.5 * th["L"]), (0.012, 0.010))
    acc += wt[:, None] * (Dt - V)
    new = V + acc
    return new, dict(centre=ctr, thumb=(ut, Ct, pht, tf, pt))


# ------------------------------------------------------------------ place + weld
def frame(a_f, p_ref, right, pitch=0.0):
    """finger axis f, palm normal p, thumb direction th of a hand whose fingers point along a_f and whose palm faces p_ref; pitch lifts the fingers towards the back of the hand."""
    f = _unit(a_f)
    p = _unit(np.asarray(p_ref, float) - f * (f @ np.asarray(p_ref, float)))
    th = np.cross(f, p) if right else np.cross(p, f)
    if pitch:
        ps = math.radians(pitch)
        f, p = f * math.cos(ps) - p * math.sin(ps), p * math.cos(ps) + f * math.sin(ps)
    return f, p, _unit(th)


def to_world(Vn, o_loc, o_w, f, p, th, s):
    u = Vn - o_loc
    return o_w[None] + s * (np.outer(u[:, 0], th) + np.outer(u[:, 1], p) - np.outer(u[:, 2], f))


def wrist_radius(s):
    """Mean radius of the (scaled) hand's wrist ring."""
    h = load()
    R = h["V"][h["ring"]]
    return float(np.linalg.norm((R - R.mean(0))[:, :2], axis=1).mean()) * s


def palm_native():
    """Centre of the flat of the palm (native): x, y of the palm surface, z."""
    h = load()
    V = h["V"]
    m = (V[:, 0] > -0.012) & (V[:, 0] < 0.026) & (V[:, 2] < -0.062) & (V[:, 2] > -0.092)
    return np.array([float(V[m, 0].mean()), float(V[m, 1].max()), float(V[m, 2].mean())])


def grip_native(info, bar_n):
    """Where a handle bar of radius bar_n (native metres) touches the pads of the bent fingers: on the middle finger's centre line at 55% of its length, on the palm side."""
    h = load()
    ln = h["lanes"][1]
    u, C, ph, f = info["centre"][1]
    s = 0.55 * ln["L"]
    ci = np.array([np.interp(s, u, C[:, k]) for k in range(3)])
    phi = float(np.interp(s, u, ph))
    Nv = np.array([0.0, 1.0, 0.0]) * math.cos(phi) - f * math.sin(phi)
    return ci + Nv * (0.0075 + bar_n)


def weld(Fin, rg, c, a_f, f, p, th, right, base, Lh, spec, g, bar=0.011):
    """Hand placed with its wrist ring g beyond the forearm ring (centre c, ring indices rg into Fin), `Lh` = target hand length (crease -> middle fingertip, metres).
    Returns (new vertices [hand first, then 2 lofted rings], quads (global indices; `base` = first new vertex), info incl. world grip / palm points)."""
    h = load()
    Vp, info = pose(spec)
    s = Lh / LEN_REF
    o_w = c + a_f * g
    Vw = to_world(Vp, h["rc"], o_w, f, p, th, s)
    det = float(np.linalg.det(np.stack([th, p, -f], 1)))
    n, hr = len(rg), h["ring"]
    m = len(hr)
    ang_h = np.arctan2((Vw[hr] - o_w) @ p, (Vw[hr] - o_w) @ th)
    oh = np.argsort(ang_h)
    hr, ang_h = hr[oh], ang_h[oh]
    ang_a = np.arctan2((Fin[rg] - c) @ p, (Fin[rg] - c) @ th)
    oa = np.argsort(ang_a)
    ra, ang_a = rg[oa], ang_a[oa]
    ext = np.concatenate([ang_h - 2 * np.pi, ang_h, ang_h + 2 * np.pi])
    pts = np.vstack([Vw[hr]] * 3)
    Rs = np.stack([np.interp(ang_a, ext, pts[:, k]) for k in range(3)], 1)          # hand ring resampled at the forearm ring's angles
    nh = len(Vw)
    rings, new = [ra], []
    for u in (0.42, 0.78):
        new.append((1 - u) * Fin[ra] + u * Rs)
        i0 = base + nh + sum(len(x) for x in new[:-1])
        rings.append(np.arange(i0, i0 + n))
    Vn = np.vstack([Vw] + new)
    quads = []
    for r0, r1 in zip(rings[:-1], rings[1:]):
        quads += [(r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]) for k in range(n)]
    A = rings[-1]
    j0 = int(np.argmin(np.abs(((ang_h - ang_a[0]) + np.pi) % (2 * np.pi) - np.pi)))
    Bh = np.roll(hr + base, -j0)
    angB = np.roll(ang_h, -j0)
    relA, relB = (ang_a - ang_a[0]) % (2 * np.pi), (angB - ang_a[0]) % (2 * np.pi)
    i = j = 0
    while i < n or j < m:
        ni = relA[i + 1] if i + 1 < n else 2 * np.pi
        nj = relB[j + 1] if j + 1 < m else 2 * np.pi
        if i < n and (j >= m or ni <= nj):
            quads.append(_quad((A[i], A[(i + 1) % n], Bh[j % m])))
            i += 1
        else:
            quads.append(_quad((A[i % n], Bh[(j + 1) % m], Bh[j % m])))
            j += 1
    Pall = np.zeros((base + len(Vn), 3))                                            # loft + zipper: outward from the forearm axis
    Pall[:len(Fin)], Pall[base:] = Fin, Vn
    Pq = Pall[np.array([[q[0], q[1], q[2], q[3]] for q in quads])]
    fn = np.cross(Pq[:, 2] - Pq[:, 0], Pq[:, 3] - Pq[:, 1])
    ax = c + np.outer((Pq.mean(1) - c) @ a_f, a_f)
    if np.einsum("ij,ij->i", fn, Pq.mean(1) - ax).sum() < 0:
        quads = [q[::-1] if len(set(q)) == 4 else (q[2], q[1], q[0], q[0]) for q in quads]
    hq = [_quad(f_ if det > 0 else f_[::-1]) for f_ in h["polys"]]                   # mirror -> reversed winding
    hq = [tuple(base + i_ for i_ in q) for q in hq]
    Ph = Vw[np.array([[q[0] - base, q[1] - base, q[2] - base, q[3] - base] for q in hq])]
    fn = np.cross(Ph[:, 2] - Ph[:, 0], Ph[:, 3] - Ph[:, 1])
    if np.einsum("ij,ij->i", fn, Ph.mean(1) - Vw.mean(0)).sum() < 0:
        print("HAND warning: winding inverted after placement, flipping")
        hq = [tuple(base + i_ for i_ in _quad(q_[::-1])) for q_ in [[x - base for x in q] for q in hq]]
    grip = to_world(grip_native(info, bar / s)[None], h["rc"], o_w, f, p, th, s)[0]
    palm = to_world(palm_native()[None], h["rc"], o_w, f, p, th, s)[0]
    tips = to_world(np.array([[ln["O"][0] + ln["f"][0] * ln["L"], ln["O"][1], ln["O"][2] + ln["f"][2] * ln["L"]] for ln in h["lanes"]]), h["rc"], o_w, f, p, th, s)
    return Vn, quads + hq, dict(grip=grip, palm=palm, scale=s, det=det, o_w=o_w, nh=nh, Vw=Vw, tips=tips)
