"""--bodies (round 2): CARTOON bodies from the CC0 Blender Studio stylised human base meshes (anatomical sculpt -> simplified soft masses).
Used only when cf_genre.py runs with `--bodies` (cf_cast_base.BODIES = True); the default path (cf_cast_base.D2.build_body2) is untouched.
  male body -> grandson, grandpa      female body -> neighbour       (head = our own warped head, cut at the neck; the neck is lofted from the body ring into the head stub)
Pipeline (numpy): load -> cut the native head, hands and feet off -> pose the arms (LBS on 2 bones, per side; arms re-cut into smooth round tubes) -> vertical map (feet / legs / torso /
shoulders get their own scale) -> horizontal scales -> legs re-cut into round tubes -> Taubin smoothing of the whole surface (muscles, abs, joints gone, silhouette kept) -> belly, hunch, sloping
shoulders -> mitten hands with a thumb welded to the wrist rings -> neck tube welded to the cut ring -> loose clothes as closed thick shells (cf_cast_cloth), shoes, skirt, props.
Units: metres; the head height H of the character is the unit of proportion; feet on z = 0, face looks to -y."""
import math

import numpy as np

import cf_base as B
import cf_cast_cloth as CL
import cf_cast_hand as CH

S = B.S

POSES = {   # side +1 = x > 0; (up, fore) = (sideways deg, forward deg) of the upper arm / forearm measured from hanging; roll is the thumb preference
    "stand": dict(arms={1: ((9, 4), (5, 12)), -1: ((9, 4), (5, 12))}, pref=(0.85, -0.7, 0.0)),
    "basket": dict(arms={1: ((15, 30), (-26, 80)), -1: ((15, 30), (-26, 80))}, pref=(0.0, -0.3, 1.0)),
    "sit": dict(arms={1: ((14, 40), (-90, 72)), -1: ((14, 40), (-90, 72))}, pref=(-1.0, 0.0, 0.2), back=(0.0, 0.0, 1.0)),   # forearms lie on the table, angled in: seen in 3/4 they are no longer a tube pointing at the camera
    "teapot": dict(arms={-1: ((0.14, -0.30, -0.94), (-0.50, -0.82, 0.28)), 1: ((0.18, -0.12, -0.97), (-0.30, -0.80, 0.20))}, pref=(0.0, -0.4, 1.0), pref_free=(0.0, 0.0, -1.0)),   # round 6: vectors (mirrored frame, +x outward, -y forward, +z up); the free arm is re-solved by teapot_arms (hand on the lid)   # grip hand: thumb up; the free hand hangs like the line-up hands
}
_RELAX = dict(fingers=[17, 21, 25, 29], thumb=(7, 12))
HANDS = {   # round 4, per pose and side (+1 = x > 0 = the character's left hand): p = where the palm faces, pitch = fingers lifted to the back of the hand (deg), fingers = flexion index..pinky (deg), thumb = (MCP, IP)
    "stand": {sd: dict(p=(-sd, 0.0, 0.0), pitch=0.0, **_RELAX) for sd in (1, -1)},                                        # palm to the thigh, thumb forward, fingers curled 17-29 deg
    "basket": {sd: dict(p=(-sd, 0.0, 0.25), pitch=0.0, fingers=[30, 34, 38, 42], thumb=(8, 14)) for sd in (1, -1)},        # palms against the sides of the basket
    "sit": {sd: dict(p=(0.0, 0.0, -1.0), pitch=10.0, fingers=[24, 29, 34, 39], thumb=(6, 10)) for sd in (1, -1)},          # palm down on the table, relaxed
    "teapot": {-1: dict(p=(0.55, -0.75, 0.25), pitch=0.0, fingers=[72, 78, 84, 88], thumb=(10, 18)), 1: dict(p=(0.0, 0.0, -1.0), pitch=8.0, fingers=[24, 28, 32, 36], thumb=(6, 10))},   # grip hand: thumb up, fingers round the handle
}
HAND_IDX = {}               # name -> {side: (first vertex, count)} of the hand inside the body mesh (for the hand crops)
HAND_STAT = {}              # name -> numbers for the report
SPEC = {
    "kid": dict(gender="male", heads=4.6, head_h=0.235, legs=1.62, leg_k=1.30, arm_k=0.92, sx=0.80, ssh=0.78, sy=0.96, sa=0.74, ks=0.74, belly=0.0, hunch=0.0, slope=0.03, neck=0.20, neck_k=0.84, smooth=46,
                pose="basket", dz=0.0, hand=dict(size=0.92),
                shoe=dict(L=1.02, W=0.42, ts=0.075, shaft=0.0, out=10.0, sneaker=True),
                cloth=dict(shirt="#E8442C", stripe="#F6ECD6", collar="#F2B227", under="#3E5C8A", shoe="#E5A622", sole="#F4EEE0")),
    "grandpa": dict(gender="male", heads=6.4, head_h=0.255, legs=2.8, leg_k=1.0, arm_k=0.98, sx=1.22, ssh=1.10, sy=1.08, sa=1.04, ks=1.05, belly=0.0, hunch=0.08, slope=0.15, neck=0.30, neck_k=1.04, smooth=46,
                    pose="sit", dz=-0.26, hand=dict(size=1.06),
                    shoe=dict(L=1.0, W=0.40, ts=0.07, shaft=0.10, out=8.0, prof=[0.62, 0.95, 1.0, 0.72, 0.52, 0.42, 0.36]),
                    cloth=dict(shirt="#EADFC4", collar="#F2E9D4", vest="#B9772E", under="#6B5B4B", shoe="#4A3326", sole="#2A1E18")),
    "neighbor": dict(gender="female", heads=6.5, head_h=0.245, legs=3.1, leg_k=1.12, arm_k=0.78, sx=1.20, ssh=1.18, sy=1.10, sa=1.0, ks=1.0, belly=0.0, hunch=0.0, slope=0.05, neck=0.27, neck_k=0.90, smooth=46,
                     pose="teapot", dz=0.0, hand=dict(size=1.0),
                     shoe=dict(L=0.92, W=0.36, ts=0.045, shaft=0.0, out=8.0, prof=[0.66, 0.9, 1.0, 0.7, 0.5, 0.42, 0.38]),
                     cloth=dict(top="#7A2E45", apron="#F0E2C4", under="#33384A", skirt="#33384A", shoe="#3A2830", sole="#D8C8B0", pot="#5E9AA0", pot2="#E8DCC0")),
}
SLOT = {"grandpa": (-0.42, 0.36, SPEC["grandpa"]["dz"]), "neighbor": (0.30, 1.45, 0.0), "kid": (0.56, -0.45, 0.0)}
# native-space anchors (metres of the CC0 mesh): cut = where the native head is removed, chest = armpit line, J/E/Wr/T = right shoulder, elbow, wrist, fingertip
NAT = {
    "male": dict(cut=1.445, chest=1.15, crotch=0.76, waist=1.04, J=(0.21, 0.0, 1.30), E=(0.355, 0.0, 1.03), Wr=(0.395, 0.0, 0.90), T=(0.40, 0.0, 0.72), sleeve=(0.17, 0.36, 0.43), HS=0.313, zsh=1.20, tw=([0.70, 0.82, 0.94, 1.02, 1.06, 1.10, 1.14, 1.18], [0.153, 0.145, 0.128, 0.119, 0.120, 0.134, 0.150, 0.162])),
    "female": dict(cut=1.275, chest=1.10, crotch=0.70, waist=1.00, J=(0.15, 0.0, 1.19), E=(0.255, 0.0, 1.00), Wr=(0.325, 0.0, 0.87), T=(0.34, 0.0, 0.72), sleeve=(0.15, 0.30, 0.355), HS=0.313, zsh=1.12, tw=([0.70, 0.82, 0.90, 0.98, 1.06, 1.10], [0.164, 0.153, 0.131, 0.093, 0.094, 0.103])),
}
_CACHE = {}
BODY_PARTS = set()          # names of everything this module creates (filled by build); cf_genre removes them before re-building the line-up
CURV = {}                   # curvature report (before / after smoothing) per character
SHIFT = {"grandpa": -0.6, "neighbor": 0.55}   # single shots: shift of the frame along the camera's right axis, in H (the hands on the table are to the left of the body in 3/4)
FRAME = {"grandpa": (2.75, 4.9, 0.20), "neighbor": (3.7, 5.2, 0.06), "kid": (None, None, 0.03)}   # single shots: (chin to frame bottom in H, frame height in H, camera elevation / distance); None = full body


def apply_spec(K):
    sp = SPEC[K["name"]]
    K["P"] = dict(K["P"], head_h=sp["head_h"], heads=sp["heads"])
    return sp


def frame(name, z0, H, dz):
    """Frame bottom and height (metres) of the single-character shot."""
    dn, fh, el = FRAME[name]
    if dn is None:
        return -0.05, z0 + H + dz + 0.20, el
    return z0 + dz - dn * H, fh * H, el


# ------------------------------------------------------------------ mesh helpers
def load(gender):
    if gender in _CACHE:
        return _CACHE[gender]
    import bpy
    nm = "GEO-body_%s_stylized" % gender
    with bpy.data.libraries.load(B.BLEND, link=False) as (src, dst):
        dst.objects = [nm]
    o = dst.objects[0]
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    V = co.reshape(-1, 3)
    mw = np.array(o.matrix_world)
    V = V @ mw[:3, :3].T + mw[:3, 3]
    F = np.array([list(p.vertices) for p in me.polygons], int)
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    c = V.mean(0)
    p = V[F]
    fn = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    if np.einsum("ij,ij->i", fn, p.mean(1) - c).sum() < 0:
        F = F[:, ::-1].copy()
    _CACHE[gender] = (V, F)
    return V, F


def vnormals(V, F):
    p = V[F]
    fn = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    N = np.zeros_like(V)
    for k in range(4):
        np.add.at(N, F[:, k], fn)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def rot_between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def seg_dist(P, A, Bp):
    ab = Bp - A
    t = np.clip(((P - A) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(P - (A + t[:, None] * ab), axis=1), t


def boundary_ring(F):
    cnt = {}
    for f in F:
        for k in range(4):
            a, b = int(f[k]), int(f[(k + 1) % 4])
            if a == b:
                continue
            e = (min(a, b), max(a, b))
            cnt[e] = cnt.get(e, 0) + 1
    return np.array(sorted({v for e, c in cnt.items() if c == 1 for v in e}), int)


def components(F, verts):
    """Connected loops of the open boundary restricted to `verts` (list of vertex-index arrays)."""
    vs = set(int(v) for v in verts)
    adj = {v: set() for v in vs}
    cnt = {}
    for f in F:
        for k in range(4):
            a, b = int(f[k]), int(f[(k + 1) % 4])
            if a != b:
                e = (min(a, b), max(a, b))
                cnt[e] = cnt.get(e, 0) + 1
    for (a, b), n in cnt.items():
        if n == 1 and a in vs and b in vs:
            adj[a].add(b)
            adj[b].add(a)
    seen, out = set(), []
    for v in vs:
        if v in seen:
            continue
        st, comp = [v], []
        seen.add(v)
        while st:
            u = st.pop()
            comp.append(u)
            for w_ in adj[u]:
                if w_ not in seen:
                    seen.add(w_)
                    st.append(w_)
        out.append(np.array(sorted(comp), int))
    return out


def msmooth(x, w=5):
    k = np.ones(w) / w
    return np.convolve(np.pad(x, w // 2, mode="edge"), k, "valid")


# ------------------------------------------------------------------ simplification: round tubes for arms and legs
def tubeify_arm(P, ws, J, E2, W2, rk=1.0, k=0.9):
    """Arm vertices (posed, mirrored to the right side): cut into slices along the arm; each slice is re-centred on its own centroid and given the (smoothed) MEAN radius of the slice times rk
    -> a smooth round tube, no muscle bulges, centre line straightened."""
    d1, t1 = seg_dist(P, J, E2)
    d2, t2 = seg_dist(P, E2, W2)
    u2 = d2 < d1
    t = np.where(u2, t2, t1)
    L1, L2 = np.linalg.norm(E2 - J), np.linalg.norm(W2 - E2)
    s = np.where(u2, L1 + t * L2, t * L1)
    dirv = np.where(u2[:, None], ((W2 - E2) / L2)[None], ((E2 - J) / L1)[None])
    core = ws > 0.8
    nb = int((L1 + L2) / 0.02) + 1
    b = np.minimum((s / 0.02).astype(int), nb - 1)
    cn = np.bincount(b[core], minlength=nb)
    has, cnt = cn > 0, np.maximum(cn, 1)
    cb = np.stack([np.interp(np.arange(nb), np.where(has)[0], (np.bincount(b[core], P[core, c], nb) / cnt)[has]) for c in range(3)], 1)
    cb = np.stack([msmooth(cb[:, c], 5) for c in range(3)], 1)
    r = P - cb[b]
    ra = np.einsum("ij,ij->i", r, dirv)
    rp = r - dirv * ra[:, None]
    dp = np.linalg.norm(rp, axis=1)
    prof = msmooth(np.interp(np.arange(nb), np.where(has)[0], (np.bincount(b[core], dp[core], nb) / cnt)[has]), 7)
    kw = k * S(0.55, 0.95, ws) * S(0.02, 0.10, s)
    cand = cb[b] + dirv * ra[:, None] + rp * (rk * prof[b] / np.maximum(dp, 1e-6))[:, None]
    return P + kw[:, None] * (cand - P)


def tubeify_legs(Fin, ws, sgn, crot_f, lk=1.0, k=0.85):
    out = Fin.copy()
    z = Fin[:, 2]
    for sd in (-1, 1):
        idx = np.where((ws < 0.1) & (z < crot_f - 0.02) & (sgn == sd))[0]
        b = ((z[idx] - z[idx].min()) / 0.02).astype(int)
        nb = b.max() + 1
        cnt = np.maximum(np.bincount(b, minlength=nb), 1)
        cx, cy = np.bincount(b, Fin[idx, 0], nb) / cnt, np.bincount(b, Fin[idx, 1], nb) / cnt
        r = np.hypot(Fin[idx, 0] - cx[b], Fin[idx, 1] - cy[b])
        rs, cxs, cys = msmooth(np.bincount(b, r, nb) / cnt, 7), msmooth(cx), msmooth(cy)
        kk = k * S(crot_f - 0.02, crot_f - 0.13, z[idx])
        fac = 1 + kk * (lk * rs[b] / np.maximum(r, 1e-6) - 1)
        out[idx, 0] = cxs[b] + (Fin[idx, 0] - cx[b]) * fac
        out[idx, 1] = cys[b] + (Fin[idx, 1] - cy[b]) * fac
    return out


# ------------------------------------------------------------------ the body
def make_body(sp, ov=None):
    """Final body vertices (metres, feet on z=0) + per-vertex data for the clothes (native z, arm weight, distance along the arm chain) + hand frames."""
    nat = NAT[sp["gender"]]
    pose = POSES[sp["pose"]]
    arms = dict(pose["arms"])
    arms.update(ov or {})
    V0, F0 = load(sp["gender"])
    H, su = sp["head_h"], sp["head_h"] / nat["HS"]
    J, E, Wr, T = (np.array(nat[k], float) for k in ("J", "E", "Wr", "T"))
    uax = (Wr - E) / np.linalg.norm(Wr - E)
    A0 = V0.copy()
    A0[:, 0] = np.abs(A0[:, 0])
    hand0 = (np.abs(V0[:, 0]) > 0.22) & (((A0 - Wr) @ uax) > 0.0) & (V0[:, 2] < 0.97)      # hands and feet are rebuilt (mitten, shoes)
    foot0 = V0[:, 2] < 0.085
    fk = (V0[:, 2] <= nat["cut"])[F0].all(1) & ~hand0[F0].all(1) & ~foot0[F0].all(1)
    F1 = F0[fk]
    used = np.unique(F1)
    remap = -np.ones(len(V0), int)
    remap[used] = np.arange(len(used))
    V, F = V0[used].copy(), remap[F1]
    sgn = np.where(V[:, 0] < 0, -1.0, 1.0)
    Vr = V.copy()
    Vr[:, 0] = np.abs(V[:, 0])
    d1, t1 = seg_dist(Vr, J, E)
    d2, t2 = seg_dist(Vr, E, Wr)
    d3, t3 = seg_dist(Vr, Wr, T)
    dd = np.stack([d1, d2, d3])
    seg, dmin = dd.argmin(0), dd.min(0)
    ws = 1 - S(0.062, 0.112, dmin)                               # arm (1) vs body (0): soft around the shoulder ...
    ws[(Vr[:, 2] > J[2] + 0.11) | (Vr[:, 0] < 0.03)] = 0.0
    low = (Vr[:, 2] < nat["zsh"]) & (Vr[:, 2] > 0.62)                                   # ... and exact below it (A-pose: the arm is everything outside the flank, elbow bump included)
    ws[low] = (Vr[low, 0] > np.interp(Vr[low, 2], *nat["tw"]) + 0.02).astype(float)
    ws[(Vr[:, 0] > 0.22) & (Vr[:, 2] < Wr[2] + 0.05)] = 1.0
    L = [np.linalg.norm(E - J), np.linalg.norm(Wr - E), np.linalg.norm(T - Wr)]
    tt = np.choose(seg, [t1, t2, t3])
    s_m = np.choose(seg, [tt * L[0], L[0] + tt * L[1], L[0] + L[1] + tt * L[2]])
    we = S(E[2] + 0.05, E[2] - 0.05, Vr[:, 2])

    def tgt(al, be, ce=None):
        if ce is not None:                                                  # round 6: a direction given as a vector
            v = np.array([al, be, ce], float)
            return v / np.linalg.norm(v)
        a, b = math.radians(al), math.radians(be)
        return np.array([math.sin(a) * math.cos(b), -math.sin(b), -math.cos(a) * math.cos(b)])

    def pose_arm(up, fore):
        R1 = rot_between(E - J, tgt(*up))
        E2 = R1 @ (E - J) + J
        v2 = R1 @ (Wr - E)
        R2 = rot_between(v2, tgt(*fore))
        p1 = (Vr - J) @ R1.T + J
        p2 = (p1 - E2) @ R2.T + E2
        P = (1 - ws)[:, None] * Vr + ws[:, None] * ((1 - we)[:, None] * p1 + we[:, None] * p2)
        return tubeify_arm(P, ws, J, E2, E2 + R2 @ v2, sp["arm_k"])
    PA, PB = pose_arm(*arms[1]), pose_arm(*arms[-1])
    P = np.where((sgn > 0)[:, None], PA, PB)
    P[:, 0] *= sgn
    # vertical anchors: sole 0 | ankle | crotch (legs) | armpit line | neck cut; feet and shoulders keep the head-relative scale
    foot_t, legs_t = 0.10 * su, sp["legs"] * H
    cut_t = (sp["heads"] - 1 - sp["neck"]) * H
    chest_t = cut_t - (nat["cut"] - nat["chest"]) * su * sp["ks"]
    xs = [-1.0, 0.0, 0.10, nat["crotch"], nat["chest"], nat["cut"], 3.0]
    ys = [-su, 0.0, foot_t, legs_t, chest_t, cut_t, cut_t + (3.0 - nat["cut"]) * su]
    fz = lambda z: np.interp(z, xs, ys)  # noqa: E731
    sxf = lambda z: (1.0 + (sp["sx"] - 1.0) * S(0.25, 0.80, z) - (sp["sx"] - sp.get("ssh", sp["sx"])) * S(nat["chest"] - 0.05, nat["chest"] + 0.20, z)) * su  # noqa: E731
    sxl = sxf(Vr[:, 2])
    body_xyz = np.stack([P[:, 0] * sxl, P[:, 1] * su * sp["sy"], fz(P[:, 2])], 1)
    Jv = np.stack([sgn * J[0], np.full(len(V), J[1]), np.full(len(V), J[2])], 1)           # rigid, uniformly scaled arm about its shoulder
    Jt = np.stack([sgn * J[0] * float(sxf(J[2])), np.full(len(V), J[1] * su * sp["sy"]), np.full(len(V), float(fz(J[2])))], 1)
    Fin = (1 - ws)[:, None] * body_xyz + ws[:, None] * (Jt + (P - Jv) * su * sp["sa"])
    # --- simplify: round leg tubes, then smooth the whole surface (muscles, abs, joints go; the open rings at neck / wrists / ankles stay fixed)
    Fraw = Fin.copy()
    Fin = tubeify_legs(Fin, ws, sgn, float(fz(nat["crotch"])), sp["leg_k"])
    Eg = CL.uedges([tuple(f) for f in F])
    wsm = np.ones(len(V))
    bnd = boundary_ring(F)
    wsm[bnd] = 0.0
    Fin = CL.taubin(Fin, Eg, wsm, sp["smooth"])
    zn = V[:, 2]
    torso_m = (ws < 0.2) & (zn > nat["crotch"] + 0.05) & (zn < nat["chest"])
    CURV[sp["_name"]] = dict(torso_before=round(CL.curvature(Fraw, Eg, torso_m), 2), torso_after=round(CL.curvature(Fin, Eg, torso_m), 2),
                             arms_before=round(CL.curvature(Fraw, Eg, ws > 0.8), 2), arms_after=round(CL.curvature(Fin, Eg, ws > 0.8), 2))
    zt = Fin[:, 2]
    if sp["belly"]:                                              # round belly: a gaussian band around the waist, mostly in front
        k = (1 - ws) * np.exp(-(((zt - float(fz(1.0))) / (0.80 * H)) ** 2))
        fr = (Fin[:, 1] < 0).astype(float)
        Fin[:, 0] *= 1 + 0.6 * sp["belly"] * k
        Fin[:, 1] = Fin[:, 1] * (1 + 1.2 * sp["belly"] * k) - sp["belly"] * 0.6 * H * k * fr
    zb0 = float(fz(0.95))
    hz = (1 - ws) * S(zb0, cut_t, zt) + ws * float(S(zb0, cut_t, float(fz(J[2]))))
    if sp["hunch"]:                                              # shoulders and upper back go back (head sits forward), the back rounds more than the chest
        Fin[:, 1] += sp["hunch"] * H * hz * (1.0 + 0.7 * (Fin[:, 1] > 0))
    if sp["slope"]:                                              # sloping shoulders: the outer top of the torso and the arms drop
        u = np.abs(Fin[:, 0]) / max(abs(float(Jt[0, 0])), 1e-3)
        Fin[:, 2] -= sp["slope"] * H * hz * S(0.30, 1.05, u)
    # --- round 4: the CC0 artist hand (cf_cast_hand) is welded to the open wrist ring: forearm ring -> 2 lofted rings -> zipper -> wrist ring of the hand (one closed skin surface)
    ring_all = bnd[(ws[bnd] > 0.5) & (zn[bnd] > 0.6)]
    hands, nb, newV, newQ = {}, len(Fin), [], []
    Lh_ = sp["_face"] * sp["hand"]["size"]
    r_h = CH.wrist_radius(Lh_ / CH.LEN_REF)
    for sd in (1, -1):
        side = ring_all[sgn[ring_all] == sd]
        rg = min(components(F, side), key=lambda r_: abs(s_m[r_].mean() - (L[0] + L[1] + 0.01)))      # the wrist loop (other open loops are ignored)
        c = Fin[rg].mean(0)
        s_r = s_m[rg].mean()
        sel = (ws > 0.8) & (sgn == sd) & (s_m > s_r - 0.10) & (s_m < s_r - 0.05)
        a_f = CL.unit(c - Fin[sel].mean(0))
        near = np.where((ws > 0.8) & (sgn == sd) & (s_m > s_r - 0.12) & (s_m < s_r + 0.05))[0]       # the forearm tapers (or swells) into the hand's wrist
        kend = float(np.clip(r_h / float(np.linalg.norm(Fin[rg] - c, axis=1).mean()), 0.72, 1.25))
        kf = 1 + (kend - 1) * S(s_r - 0.12, s_r - 0.005, s_m[near])
        dv = Fin[near] - c
        ax_ = dv @ a_f
        Fin[near] = c + np.outer(ax_, a_f) + (dv - np.outer(ax_, a_f)) * kf[:, None]
        hs = HANDS[sp["pose"]][sd]
        f, p_, th = CH.frame(a_f, hs["p"], sd == -1, hs.get("pitch", 0.0))
        Vn, Q, hi = CH.weld(Fin, rg, c, a_f, f, p_, th, sd == -1, nb, Lh_, hs, 0.10 * H)
        HAND_STAT["%s:%s:%+d" % (sp["_name"], sp["pose"], sd)] = dict(palm_n=p_.round(3).tolist(), f=f.round(3).tolist(), th=th.round(3).tolist(), kend=round(kend, 3), scale=round(hi["scale"], 3), det=hi["det"])
        hands[sd] = dict(c=hi["o_w"], a=f, t=-p_, w=th, Lh=Lh_, grip=hi["grip"], palm=hi["palm"], tips=hi["tips"], hv=hi["Vw"], fingers=hs["fingers"], first=nb, count=len(Vn), nh=hi["nh"], near=near, s_=hi["scale"])
        nb += len(Vn)
        newV.append(Vn)
        newQ += Q
    hv_all = np.vstack(newV)
    nn = len(hv_all)
    ext = lambda x, v: np.concatenate([x, np.full(nn, v)])  # noqa: E731
    Fin, F = np.vstack([Fin, hv_all]), np.vstack([F, np.array([tuple(q) for q in newQ], int)])
    wz = np.zeros(len(Fin))                                                  # soften the weld: Taubin over the wrist zone only (end of the forearm, the two loft rings, first rows of the hand)
    for hh in hands.values():
        wz[hh["near"]] = 0.8
        wz[hh["first"] + hh["nh"]:hh["first"] + hh["count"]] = 1.0
        rows = ((hh["hv"] - hh["c"]) @ hh["a"]) / hh["s_"] < 0.04
        wz[hh["first"]:hh["first"] + hh["nh"]][rows] = 0.7
    Fin = CL.taubin(Fin, CL.uedges([tuple(int(i) for i in f) for f in F]), wz, 40)
    return dict(V=Fin, F=F, ws=ext(ws, 1.0), s_m=ext(s_m, 9.0), znat=ext(V[:, 2], 9.0), nat=nat, H=H, su=su, cut_t=cut_t, hands=hands, hmesh=[], fz=fz, legs_t=legs_t,
                ik={sd: dict(S=np.array([sd * float(J[0] * sxf(J[2])), float(J[1] * su * sp["sy"]), float(fz(J[2]))]), L0=float(L[0] * su * sp["sa"]), L1=float(L[1] * su * sp["sa"])) for sd in (1, -1)})


def stub_info(ctx):
    hv, H, z0 = ctx["hv"], ctx["H"], ctx["z0"]
    W = (hv[:, 2] - z0) / H
    st = hv[(W > -0.12) & (W < -0.04)]
    cx, cy = 0.5 * (st[:, 0].min() + st[:, 0].max()), 0.5 * (st[:, 1].min() + st[:, 1].max())
    return cx, cy, np.abs(st[:, 0] - cx).max(), 0.5 * (st[:, 1].max() - st[:, 1].min())


def add_neck(bd, ctx, nk):
    """Neck tube welded to the cut ring: rings go from the body ring to nk x the head stub (at the stub rim) and then slip inside the head."""
    V, F = bd["V"], bd["F"]
    H, z0 = ctx["H"], ctx["z0"]
    ring = boundary_ring(F)
    ring = ring[V[ring, 2] > bd["cut_t"] - 0.04]
    cx, cy, rx, ry = stub_info(ctx)
    V = V.copy()
    rc = V[ring].mean(0)
    d_ = V[ring][:, :2] - rc[:2]                                # regularise the cut ring: low harmonics of r(theta), flat (the raw ring is irregular -> crease lines on the neck)
    ph = np.arctan2(d_[:, 1], d_[:, 0])
    Am = np.stack([np.ones_like(ph), np.cos(ph), np.sin(ph), np.cos(2 * ph), np.sin(2 * ph)], 1)
    rf = Am @ np.linalg.lstsq(Am, np.hypot(d_[:, 0], d_[:, 1]), rcond=None)[0]
    V[ring, 0], V[ring, 1], V[ring, 2] = rc[0] + rf * np.cos(ph), rc[1] + rf * np.sin(ph), V[ring, 2].mean()
    rc = V[ring].mean(0)
    shift = np.array([cx - rc[0], cy - rc[1], 0.0])
    V = V + shift                                               # body under the head
    rc = V[ring].mean(0)
    ang = np.arctan2(V[ring, 1] - rc[1], V[ring, 0] - rc[0])
    ring, ang = ring[np.argsort(ang)], np.sort(ang)
    zb, zt, nr = V[ring, 2].mean(), z0 + 0.30 * H, 14
    base = V[ring][:, :2]
    new, rings = [], [ring]
    for i in range(1, nr + 1):
        z = zb + (zt - zb) * i / nr
        W = (z - z0) / H
        m = nk * np.interp(W, [-1.0, -0.20, -0.06, 0.10, 0.4], [1.08, 1.06, 1.03, 0.93, 0.88])
        e = float(S(0.0, 1.0, (W - (zb - z0) / H) / (-0.10 - (zb - z0) / H)))       # 0 at the body ring .. 1 at W = -0.10
        top = np.stack([cx + rx * m * np.cos(ang), cy + ry * m * np.sin(ang)], 1)
        pos = (1 - e) * base + e * top
        idx = len(V) + sum(len(x) for x in new)
        new.append(np.c_[pos, np.full(len(ring), z)])
        rings.append(np.arange(idx, idx + len(ring)))
    V = np.vstack([V] + new)
    Q = np.array([(r0[k], r0[(k + 1) % len(ring)], r1[(k + 1) % len(ring)], r1[k]) for r0, r1 in zip(rings[:-1], rings[1:]) for k in range(len(ring))], int)
    pt = V[Q]
    fn = np.cross(pt[:, 2] - pt[:, 0], pt[:, 3] - pt[:, 1])
    if np.einsum("ij,ij->i", fn[:, :2], pt.mean(1)[:, :2] - np.array([cx, cy])).mean() < 0:
        Q = Q[:, ::-1]
    Fall = np.vstack([F, Q])
    nb_ = len(bd["V"])
    w = np.concatenate([S(bd["cut_t"] - 0.07, bd["cut_t"] - 0.015, V[:nb_, 2]), np.ones(len(V) - nb_)])
    w[len(V) - 2 * len(ring):] = 0.0                            # the top rings slip inside the head: fixed
    loc = (V[Fall, 2] > bd["cut_t"] - 0.08).any(1)
    V = CL.taubin(V, CL.uedges(Fall[loc].tolist()), w, 30)      # local smoothing of shoulders + neck tube (no crease flicker)
    return V, Fall, ring, shift


# ------------------------------------------------------------------ fields (< 0 = inside) for the clothes
def fsmooth(f, E, it):
    """Laplacian smoothing of a per-vertex scalar field over the mesh graph (smooth zero contours -> clean cut lines of the clothes)."""
    n = len(f)
    deg = np.maximum(np.bincount(E.ravel(), minlength=n), 1).astype(float)
    f = np.asarray(f, float).copy()
    for _ in range(it):
        acc = np.bincount(E[:, 0], f[E[:, 1]], n) + np.bincount(E[:, 1], f[E[:, 0]], n)
        f = 0.5 * f + 0.5 * acc / deg
    return f


def band(x, lo, hi):
    return np.maximum(lo - x, x - hi)


FACE_FRAC = {"kid": 0.74, "grandpa": 0.80, "neighbor": 0.78}   # chin -> hairline as a fraction of the head height (crown - chin); nominal: the hair meshes give no clean hairline (fringe, braid, bald scalp)


def smooth_normals(o, it):
    """Custom vertex normals = the surface normals diffused over the mesh graph `it` times (the toon terminator then follows the big form, not the lumps)."""
    me = o.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    V = co.reshape(-1, 3)
    P = [[v for v in p.vertices] for p in me.polygons]
    F4 = np.array([(p + [p[-1]] * 4)[:4] for p in P], int)
    N = vnormals(V, F4)
    E = CL.uedges([tuple(int(i) for i in f) for f in F4])
    deg = np.maximum(np.bincount(E.ravel(), minlength=len(V)), 1).astype(float)
    for _ in range(it):
        acc = np.empty_like(N)
        for c in range(3):
            acc[:, c] = np.bincount(E[:, 0], N[E[:, 1], c], len(V)) + np.bincount(E[:, 1], N[E[:, 0], c], len(V))
        N = 0.5 * N + 0.5 * acc / deg[:, None]
        N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    me.normals_split_custom_set_from_vertices([tuple(float(x) for x in n) for n in N])


def face_length(name, H):
    return FACE_FRAC[name] * H, False


POT_TURN = 20.0           # deg: the spout is turned this much from the forearm's horizontal direction towards the body (the handle's loop plane runs along the forearm, the arm never pierces it)


def pot_place(sp, h):
    f = h["a"]
    fh = np.array([f[0], f[1], 0.0])
    fh /= max(np.linalg.norm(fh), 1e-6)
    th = math.radians(POT_TURN)
    fwd = np.array([fh[0] * math.cos(th) - fh[1] * math.sin(th), fh[0] * math.sin(th) + fh[1] * math.cos(th), 0.0])
    R = 0.46 * sp["head_h"]
    return dict(c=h["grip"] + fwd * (1.40 * R) + np.array([0, 0, -0.065 * R]), fwd=fwd, R=R)


def ik_dirs(S_, T, l0, l1, pole):
    d = T - S_
    dist = float(np.linalg.norm(d))
    u = d / dist
    dc = float(np.clip(dist, abs(l0 - l1) + 1e-3, l0 + l1 - 1e-3))
    a = (l0 * l0 - l1 * l1 + dc * dc) / (2 * dc)
    hh = math.sqrt(max(l0 * l0 - a * a, 0.0))
    pp = pole - float(np.dot(pole, u)) * u
    pp /= np.linalg.norm(pp)
    E_ = S_ + u * a + pp * hh
    return CL.unit(E_ - S_), CL.unit(S_ + u * dc - E_)


def teapot_arms(sp, bd):
    """Round 6: the free (character's left) hand rests on the lid: two-bone IK for the wrist, 3 passes of make_body correct the palm position."""
    pot = pot_place(sp, bd["hands"][-1])
    Pt = pot["c"] + np.array([0.30 * pot["R"], 0.0, 1.0 * pot["R"]])
    ik = bd["ik"][1]
    Lh_ = sp["_face"] * sp["hand"]["size"]
    pole = np.array([0.5, 0.35, -1.0])
    Tw = Pt - CL.unit(Pt - ik["S"]) * 0.45 * Lh_
    for it in range(3):
        d_up, d_fore = ik_dirs(ik["S"], Tw, ik["L0"], ik["L1"], pole)
        bd = make_body(sp, {1: (tuple(d_up), tuple(d_fore))})
        e = Pt - bd["hands"][1]["palm"]
        print("TEAPOT pass", it, "palm error cm", round(100 * float(np.linalg.norm(e)), 2))
        Tw = Tw + e
    return bd, pot


def reroute_braid(ctx, parts):
    """Round 6: the plait lies in FRONT of the character's left shoulder (visible from the front), routed over the finished body and clothes."""
    import bpy
    import cf_cast_parts as PT
    H, z0 = ctx["H"], ctx["z0"]
    for nm_ in ("hair_braid", "braid_tie"):
        o = bpy.data.objects.get(nm_)
        ctx["parts"][:] = [q for q in ctx["parts"] if q is not o]        # in place: cf_cast_base does ctx["parts"] += build(...) on the old list object
        if o is not None:
            bpy.data.objects.remove(o, do_unlink=True)
    Vs = []
    for o in parts:
        if o.type == "MESH":
            co = np.empty(len(o.data.vertices) * 3)
            o.data.vertices.foreach_get("co", co)
            Vs.append(co.reshape(-1, 3))
    Vs = np.vstack(Vs)
    sel = (np.abs(Vs[:, 0] - 0.5 * H) < 0.05 * H) & (Vs[:, 2] < z0 - 0.10 * H)
    zt = float((Vs[sel, 2].max() - z0) / H)

    def yf(x, z):
        s_ = (np.abs(Vs[:, 0] - x * H) < 0.06 * H) & (np.abs(Vs[:, 2] - (z0 + z * H)) < 0.07 * H) & (Vs[:, 1] > -0.50 * H)      # torso and clothes only: arms, hands and the pot are further forward
        return float(Vs[s_, 1].min() / H) if s_.any() else -0.12
    P0, N0 = ctx["surf"](165, -22)
    pts = [P0 + N0 * 0.02, [0.26, 0.20, zt + 0.03], [0.44, 0.02, zt + 0.07]] + [[x_, yf(x_, z_) - 0.06, z_] for x_, z_ in ((0.52, zt - 0.10), (0.47, zt - 0.38), (0.44, zt - 0.66), (0.43, zt - 0.88))]
    n = 60
    C = PT.D.catmull(np.array(pts), n)
    s = np.linspace(0, 1, n)
    r = (0.098 * (1 - 0.38 * s) * np.clip(s / 0.06, 0, 1) ** 0.4 * (1 + 0.13 * np.cos(2 * np.pi * 7 * s)) * np.clip(1 - np.clip((s - 0.965) / 0.035, 0, 1) ** 2, 0.0, 1))
    ob = PT.tube_obj(ctx, "hair_braid", C, np.maximum(r, 0.004), (1, 0, 0), nk=12)
    i_t = int(0.93 * (n - 1))
    ot = PT.tube_obj(ctx, "braid_tie", C[i_t - 2:i_t + 3], 0.070, (1, 0, 0), role="cloth", nk=10, ovr=ctx["K"]["tie"])
    return [ob, ot]


def build(K, c, ctx):
    """Body skin + neck + clothes + shoes + props for one character. Returns the created objects (hair etc. are already in ctx['parts'])."""
    name = K["name"]
    fl, fl_meas = face_length(name, SPEC[name]["head_h"])
    sp = dict(SPEC[name], _name=name, _face=fl)
    cl = sp["cloth"]
    bd = make_body(sp)
    pot = None
    if sp["pose"] == "teapot":
        bd, pot = teapot_arms(sp, bd)
    nv0 = len(bd["V"])
    V, F, ring, shift = add_neck(bd, ctx, sp["neck_k"])
    N = vnormals(V, F)
    nV = len(V)
    nat, H, cut, crot, su = bd["nat"], bd["H"], bd["nat"]["cut"], bd["nat"]["crotch"], bd["su"]
    ext = lambda a, v: np.concatenate([a, np.full(nV - nv0, v)])  # noqa: E731     (neck-tube vertices: never clothed by the body masks)
    ws, s_m, zn = ext(bd["ws"], 0.0), ext(bd["s_m"], 0.0), ext(bd["znat"], 9.0)
    th = 0.0075 * H / 0.25
    xa, ny, zf = np.abs(V[:, 0]), N[:, 1], V[:, 2]
    solid = np.where(zn > 8, 1.0, -1.0)                                        # the neck tube and the mitten are never covered by the body shells
    tube_lo = np.zeros(nV, bool)
    tube_lo[nv0:nv0 + 3 * len(ring)] = True                                    # first rings of the neck tube: collar band, which also hides the weld
    body = B.mk_obj("body", V, [CL.dedupe(f) for f in F], "skin", (0.9, 0.7, 0.3))
    body["cs_noselfshadow"] = True
    parts = [body]
    sl = nat["sleeve"]
    zhem = lambda z0_: z0_ - zn  # noqa: E731     inside above z0_

    def add(o):
        if o is not None:
            BODY_PARTS.add(o.name)
            parts.append(o)

    def sh(f, off, nm, hex_, **kw):
        o, surf = CL.shell(V, F, N, f, off, nm, hex_, **kw)
        add(o)
        return surf

    def collar(hexc, k=1.0):                                                                  # closed torus on the neck-base ring (hides the weld crease and the shirt border)
        tk = V[ring]
        cc = np.array([0.5 * (tk[:, 0].min() + tk[:, 0].max()), 0.5 * (tk[:, 1].min() + tk[:, 1].max()), tk[:, 2].mean() - 0.002])
        vv, qq = CL.torus(cc, 0.5 * np.ptp(tk[:, 0]) + 2.2 * th * k, 0.5 * np.ptp(tk[:, 1]) + 2.2 * th * k, 2.1 * th * k)
        add(CL.mk("collar", vv, qq, hexc, noline=(name == "neighbor")))      # neighbour: the collar outline made short black ticks on the neckline
    shirt_f = lambda hem, send: np.minimum(np.maximum.reduce([ws - 0.5, zhem(hem), solid]), np.maximum.reduce([s_m - send, 0.5 - ws, solid]))  # noqa: E731
    if name == "kid":
        hem = crot + 0.02
        off = np.where(ws > 0.5, (2.4 + 4.2 * S(sl[0] - 0.12, sl[0], s_m)) * th, (2.6 + 1.6 * S(hem + 0.10, hem, zn)) * th)
        shirt = sh(shirt_f(hem, sl[0]), off, "shirt", cl["shirt"], thick=0.008)
        p_ = 0.062 * H / 0.235
        o, _ = CL.shell(shirt["V"], shirt["P"], shirt["N"], 0.16 - np.cos(2 * np.pi * shirt["V"][:, 2] / p_), 0.003, "shirt_stripes", cl["stripe"], thick=0.003, smooth=0, noline=True)
        add(o)
        sh(np.maximum.reduce([zn - (crot + 0.10), 0.50 - zn, ws - 0.5, solid]), (2.0 + 3.6 * S(crot + 0.02, 0.52, zn)) * th, "shorts", cl["under"], thick=0.008)
        collar(cl["collar"])
    elif name == "grandpa":
        hem = crot + 0.02
        off = np.where(ws > 0.5, (2.0 + 1.6 * S(sl[2] - 0.10, sl[2], s_m)) * th, 2.1 * th + 0.0 * zn)
        sh(shirt_f(hem, 0.425), off, "shirt", cl["shirt"], thick=0.007)
        Ea = CL.uedges([tuple(f) for f in F])
        gfr = fsmooth(S(0.35, -0.05, ny), Ea, 4)
        ws_s = fsmooth(ws, Ea, 16)                                                              # the armhole is the 0.4 contour of the SMOOTHED arm weight (the raw one is a per-vertex step)
        vw = 0.02 + 0.115 * np.clip((zn - 1.06) / (cut - 1.06), 0, 1.0)                           # V neck: analytic half-width, tip at native z 1.06
        f_v = np.where(zn > 1.06, gfr * (vw - xa) * 10.0 - (1 - gfr), 1.0)
        f_v = np.where((zn <= 1.06), -1.0, f_v)
        vest_f = np.maximum.reduce([crot + 0.06 - zn, zn - (cut - 0.035), ws_s - 0.40, f_v, solid])
        sh(vest_f, (2.6 + 1.4 * S(0.05, 0.40, ws_s)) * th, "vest", cl["vest"], thick=0.008, smooth=16)
        parts[-1]["cs_noselfshadow"] = True                                                 # no cast shadows from sleeves / arms onto the vest
        smooth_normals(parts[-1], 80)                                                       # round 4: broad, calm shading on the vest (no dark patches that read as holes)
        sh(np.maximum.reduce([zn - (crot + 0.04), 0.075 - zn, ws - 0.5, solid]), 2.6 * th + 0.0 * zn, "trousers", cl["under"], thick=0.007)
        collar(cl["collar"])
    else:
        zw = nat["waist"]
        hem = zw - 0.12
        off = np.where(ws > 0.5, (2.0 + 3.6 * S(sl[1] - 0.14, sl[1], s_m)) * th, 2.2 * th + 0.0 * zn)
        sh(shirt_f(hem, sl[1]), off, "top", cl["top"], thick=0.007, smooth=32)      # smoother: the short black ticks on the shoulder line were crease lines of a noisy surface
        tors = (ws < 0.3) & (zn < 8)
        zwf = float(bd["fz"](zw))
        slc = tors & (np.abs(zf - zwf) < 0.025)
        cx, cy = 0.5 * (V[slc, 0].min() + V[slc, 0].max()), 0.5 * (V[slc, 1].min() + V[slc, 1].max())
        hw = 0.5 * (V[slc, 0].max() - V[slc, 0].min())
        zh = 0.40 * bd["legs_t"]                                                              # hem: just below the knee
        zs = np.linspace(zwf + 0.005, zh, 11)
        rx, ry = [], []
        for k, z in enumerate(zs):
            u = max((zwf - z) / (zwf - zh), 0.0)
            m = tors & (np.abs(zf - z) < 0.03)
            if z < bd["legs_t"]:
                m = (ws < 0.3) & (zn < 8) & (np.abs(zf - z) < 0.03)
            bx = max(np.abs(V[m, 0] - cx).max() if m.any() else 0.0, hw)
            by = np.abs(V[m, 1] - cy).max() if m.any() else hw * 0.8
            mg = 0.004 + 0.026 * min(u * 10, 1.0) + 0.01 * u
            rx.append(max(bx + mg, (hw + 0.004) * (1 + 0.95 * u ** 0.8)))
            ry.append(max(by + mg, (hw + 0.004) * 0.9 * (1 + 0.80 * u ** 0.8)))
        Vs, Qs = CL.skirt_surface((cx, cy), rx, ry, zs)
        Ps = [CL.dedupe(q) for q in Qs]
        Ns = CL.pnormals(Vs, Ps)
        o = B.mk_obj("skirt", *CL.solidify(Vs, Ps, Ns, 0.008, CL.border_weight(Ps, len(Vs), 1.5)), "cloth", (0.5, 0.5, 0.5))
        o["cs_ovr"] = '{"colour": "%s"}' % cl["skirt"]
        add(o)
        wb = lambda z: (0.82 - 0.26 * np.clip((z - zw) / 0.30, 0, 1)) * hw  # noqa: E731    bib half-width
        sh(np.maximum.reduce([zn - (nat["chest"] + 0.10), zw - 0.02 - zn, xa - wb(zn) - 0.0 * zn, ny + 0.05, ws - 0.3, solid]), 2.4 * th, "apron", cl["apron"], thick=0.007)
        zap = zh + 0.10
        wp = 0.84 * hw + 0.16 * (zwf - Vs[:, 2])
        f_ap = np.maximum.reduce([zap - Vs[:, 2], np.abs(Vs[:, 0] - cx) - wp, Ns[:, 1] + 0.05])
        o, _ = CL.shell(Vs, Ps, Ns, f_ap, 0.011, "apron_skirt", cl["apron"], thick=0.006, smooth=6)
        add(o)
        collar(cl["top"], 1.7)                                    # a fuller neckline roll hides the raw top edge (its ticks)
    # --- shoes: around the open ankle rings
    fr = boundary_ring(F)
    fr = fr[V[fr, 2] < 0.25]
    Mu, Ms, Mx = [], [], {}
    for sd in (1, -1):
        rr = fr[np.sign(V[fr, 0]) == sd]
        ca = V[rr].mean(0)
        r_a = float(np.linalg.norm(V[rr, :2] - ca[:2], axis=1).mean())
        (vu, qu), (vs, qs), ex = CL.shoe(ca, r_a, sd, sp["shoe"], H)
        Mu.append((vu, qu))
        Ms.append((vs, qs))
        for nm_, vx, qx in ex:
            Mx.setdefault(nm_, []).append((vx, qx))
    for nm, lst, col in (("shoes", Mu, cl["shoe"]), ("soles", Ms, cl["sole"])):
        n_ = len(lst[0][0])
        vv = np.vstack([lst[0][0], lst[1][0]])
        qq = list(lst[0][1]) + [tuple(i + n_ for i in q) for q in lst[1][1]]
        add(CL.mk(nm, vv, qq, col))
    for nm, lst in Mx.items():                                                         # sneaker toe caps / laces (white)
        n_ = len(lst[0][0])
        add(CL.mk(nm, np.vstack([lst[0][0], lst[1][0]]), list(lst[0][1]) + [tuple(i + n_ for i in q) for q in lst[1][1]], cl["sole"]))
    # --- props held in the hands (positions: wrist ring centre + axis, shifted like the body)
    hd = {k: dict(v, c=v["c"] + shift, grip=v["grip"] + shift, palm=v["palm"] + shift) for k, v in bd["hands"].items()}
    HAND_IDX[name] = {k: (v["first"], v["count"]) for k, v in bd["hands"].items()}
    if sp["pose"] == "basket":
        mid = (hd[1]["palm"] + hd[-1]["palm"]) / 2
        rb = float(np.clip(abs(hd[1]["palm"][0] - hd[-1]["palm"][0]) / 2 - 0.002, 0.06, 0.2))
        for nm, vv, qq, col in CL.basket(mid + np.array([0, 0, 0.04]), rb, 0.55 * rb, "#B9854A", "#9C6B38", ["#D9A25A", "#E6B877", "#CF9448"]):
            add(CL.mk(nm, vv, qq, col))
    elif sp["pose"] == "teapot":
        for nm, vv, qq, col in CL.teapot(pot["c"], pot["fwd"], pot["R"], cl["pot"], cl["pot2"]):
            add(CL.mk(nm, vv, qq, col))
    for k, v in bd["hands"].items():                                           # numbers for the report: hand reach (crease -> farthest hand vertex, posed) / face length
        sc_ = v["Lh"] / CH.LEN_REF
        crease = v["c"] + v["a"] * 0.03 * sc_
        dmax = float(np.linalg.norm(v["hv"] - crease, axis=1).max())
        HAND_STAT["%s:%s:%+d" % (name, sp["pose"], k)].update(face=round(fl, 4), face_measured=fl_meas, Lh=round(v["Lh"], 4), ratio_rest=round(v["Lh"] / fl, 3), ratio_posed=round(dmax / fl, 3), fingers=v["fingers"])
    if name == "neighbor":
        parts += reroute_braid(ctx, parts)
    BODY_PARTS.update(o.name for o in parts)
    wr = {k: (v["c"] + v["a"] * 0.5 * v["Lh"]).round(3).tolist() for k, v in hd.items()}
    print("BODY", name, "verts", nV, "sole", round(float(V[:nv0, 2].min()), 3), "crown/H", round((ctx["z0"] + H - float(V[:nv0, 2].min())) / H, 3), "H", H, "hand centres", wr, "curv", CURV[name])
    return parts


# ------------------------------------------------------------------ stage for --bodies (called by cf_genre.main): deeper room, floor, table that hides the seated grandpa, window lowered
WIN = dict(x0=-0.55, x1=0.55, z0=1.25, z1=2.45)
WALL_DY = 1.6
TABLE = dict(x0=-1.05, x1=0.42, y0=-0.42, y1=0.14, top=0.68)
LINE_X = {"kid": -0.95, "neighbor": 0.0, "grandpa": 0.95}
WIDE = dict(target=(0.02, 0.30, 1.02), d=4.7, res=(540, 960))
LINE = dict(target=(0.0, 0.0, 0.98), d=6.85, res=(1100, 800))


def stage(box):
    """Move the wall back, drop the old long table, add floor + a small table. Returns the names of the table objects (hidden for the line-up)."""
    import bpy
    for o in list(bpy.data.objects):
        if o.name in ("table_body", "table_top"):
            bpy.data.objects.remove(o)
        elif o.name.startswith(("bk_", "pl_", "fr_", "mull_")):
            o.location.y += WALL_DY
    t = TABLE
    cx, cy, w, dpt = 0.5 * (t["x0"] + t["x1"]), 0.5 * (t["y0"] + t["y1"]), t["x1"] - t["x0"], t["y1"] - t["y0"]
    box("floor", (0.0, 1.2, -0.05), (40.0, 8.0, 0.10), "#8C6A4A", "wood")
    rnd = np.random.RandomState(11)
    for i in list(range(-48, -12)) + list(range(12, 48)):                          # planks beyond the original wall (+-2.4 m) -> no sky at the edge of a 3/4 shot
        x, hx = i * 0.2 + 0.1, "#%02X%02X%02X" % tuple(int(min(255, v)) for v in np.array([0xD4, 0xB4, 0x8A]) * (0.94 + 0.12 * rnd.rand()))
        box("pl_x%d" % i, (x, 0.85 + WALL_DY, 2.35), (0.188, 0.06, 4.7), hx, "wood")
    a = box("table_body", (cx, cy, 0.5 * (t["top"] - 0.04)), (w - 0.04, dpt - 0.04, t["top"] - 0.04), "#9B7552", "wood")
    b = box("table_top", (cx, cy, t["top"] - 0.02), (w + 0.04, dpt + 0.04, 0.04), "#C4A27A", "wood")
    return [a.name, b.name]


def lineup_pose(sp_name):
    """Standing, arms-down pose for the line-up (everyone on the floor, no props)."""
    SPEC[sp_name] = dict(SPEC[sp_name], pose="stand", dz=0.0)


def iou_report(path, names, xs, res):
    """Silhouettes (black on white) of the line-up in one image -> per-figure masks -> heights and pairwise IoU (shape: bbox-normalised; abs: true size, feet and axis aligned)."""
    import bpy
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:]).reshape(h, w, 4)[::-1, :, 0] < 0.5
    cols = np.where(a.any(0))[0]
    cuts = [0, w]
    ctr = []
    for nm in names:
        ctr.append(None)
    # split by the gaps between figures: largest empty column runs
    occ = a.any(0)
    runs, st = [], None
    for i, v in enumerate(occ):
        if v and st is None:
            st = i
        if not v and st is not None:
            runs.append((st, i))
            st = None
    if st is not None:
        runs.append((st, w))
    runs = sorted(sorted(runs, key=lambda r: -(r[1] - r[0]))[:len(names)])
    masks = {}
    for nm, (c0, c1) in zip(sorted(names, key=lambda n: xs[n]), runs):
        m = np.zeros_like(a)
        m[:, c0:c1] = a[:, c0:c1]
        masks[nm] = m
    out = dict(heights_px={}, iou_shape={}, iou_abs={})
    box = {}
    for nm, m in masks.items():
        r, c = np.where(m)
        box[nm] = (r.min(), r.max(), c.min(), c.max())
        out["heights_px"][nm] = int(r.max() - r.min() + 1)

    def norm(nm, hh=400, ww=300):
        r0, r1, c0, c1 = box[nm]
        crop = masks[nm][r0:r1 + 1, c0:c1 + 1]
        sc = hh / crop.shape[0]
        ri = (np.arange(hh) / sc).astype(int).clip(0, crop.shape[0] - 1)
        cw = max(int(crop.shape[1] * sc), 1)
        ci = (np.arange(cw) / sc).astype(int).clip(0, crop.shape[1] - 1)
        z = np.zeros((hh, ww), bool)
        s = crop[ri][:, ci]
        o = (ww - cw) // 2
        z[:, max(o, 0):max(o, 0) + min(cw, ww)] = s[:, :min(cw, ww)] if o >= 0 else s[:, -o:-o + ww]
        return z

    def absm(nm):
        r0, r1, c0, c1 = box[nm]
        crop = masks[nm][r0:r1 + 1, c0:c1 + 1]
        z = np.zeros((int(max(v[1] for v in box.values()) - min(v[0] for v in box.values()) + 1), 700), bool)
        cc = (c0 + c1) // 2 - c0
        z[z.shape[0] - crop.shape[0]:, 350 - cc:350 - cc + crop.shape[1]] = crop[:, :min(crop.shape[1], 700 - (350 - cc))]
        return z
    nn = {k: norm(k) for k in masks}
    aa = {k: absm(k) for k in masks}
    ks = sorted(masks)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            p = "%s-%s" % (ks[i], ks[j])
            out["iou_shape"][p] = round(float((nn[ks[i]] & nn[ks[j]]).sum() / max((nn[ks[i]] | nn[ks[j]]).sum(), 1)), 3)
            out["iou_abs"][p] = round(float((aa[ks[i]] & aa[ks[j]]).sum() / max((aa[ks[i]] | aa[ks[j]]).sum(), 1)), 3)
    return out
