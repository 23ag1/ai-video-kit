"""FORM layer core: genre morph for ANY MPFB human (shared topology).
apply_genre(human, genre) = per-bone affine maps (scale + translation, parent-continuous) blended by each mesh's own vertex-group weights
(= linear blend skinning with scaled bones, baked) + local face-feature warps (eyes, nose, ears, cheeks, squared jaw).
Result is written as ONE shape key per mesh ("cf_<genre>") for every mesh skinned to the rig (skin, eyes, hair, clothes, beard...)
and the armature REST bones are moved with the same maps, so the rig keeps deforming correctly. Switching genre = key values + bones."""
import json
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import genres as GN  # noqa: E402

I3 = np.eye(3)
INHERIT = ("head", "wrist.L", "wrist.R", "foot.L", "foot.R")  # whole subtree follows the root's matrix (face bones, fingers, toes)
FACE_HOOK = None   # set by cf_face: f(base, G) rebuilds eyes/brows for the genre
POSE_HOOK = None   # set by cast: f(arm) re-poses after the rest bones moved


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def falloff(d, r_in, r_out):
    return 1.0 - smooth((d - r_in) / (r_out - r_in))


# ------------------------------------------------------------------ mesh access
def arm_of(base):
    if base.parent is not None and base.parent.type == "ARMATURE":
        return base.parent
    return next(m.object for m in base.modifiers if m.type == "ARMATURE")


def family(base):
    arm = arm_of(base)
    fam = [o for o in bpy.data.objects if o.type == "MESH" and o is not base and any(m.type == "ARMATURE" and m.object == arm for m in o.modifiers)]
    return arm, [base] + fam


def to_arm(obj, arm):
    M = np.array(arm.matrix_world.inverted() @ obj.matrix_world)
    return M[:3, :3], M[:3, 3]


def coords(obj, include=()):
    """Rest coordinates (object space) = Basis + shape keys that are not ours; keys whose name starts with `include` prefixes are added too."""
    me, n = obj.data, len(obj.data.vertices)
    sk = me.shape_keys
    co = np.empty(n * 3, np.float32)
    (sk.reference_key.data if sk else me.vertices).foreach_get("co", co)
    P = co.reshape(n, 3).astype(np.float64)
    if sk:
        for kb in sk.key_blocks:
            if kb.name == sk.reference_key.name or kb.mute or kb.value == 0 or kb.relative_key.name != sk.reference_key.name:
                continue
            if kb.name.startswith(("cf_", "emo_")) and not kb.name.startswith(tuple(include)):
                continue
            a = np.empty(n * 3, np.float32)
            kb.data.foreach_get("co", a)
            P = P + kb.value * (a.reshape(n, 3) - co.reshape(n, 3))
    return P


def weights(obj, names):
    gi = {g.index: g.name for g in obj.vertex_groups if g.name in names}
    d = {}
    for v in obj.data.vertices:
        for g in v.groups:
            nm = gi.get(g.group)
            if nm and g.weight > 1e-4:
                a = d.setdefault(nm, ([], []))
                a[0].append(v.index)
                a[1].append(g.weight)
    return {k: (np.array(a), np.array(b)) for k, (a, b) in d.items()}


def write_key(obj, name, delta_local):
    me, n = obj.data, len(obj.data.vertices)
    if me.shape_keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
    sk = me.shape_keys
    kb = sk.key_blocks.get(name) or obj.shape_key_add(name=name, from_mix=False)
    ref = np.empty(n * 3, np.float32)
    sk.reference_key.data.foreach_get("co", ref)
    kb.data.foreach_set("co", (ref.reshape(n, 3) + delta_local).astype(np.float32).ravel())
    kb.value, kb.slider_min, kb.slider_max = 0.0, 0.0, 1.0


# ------------------------------------------------------------------ rig
def _edit(arm, fn):
    prev = bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        fn(arm.data.edit_bones)
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
    if prev is not None:
        bpy.context.view_layer.objects.active = prev


def ensure_rest0(arm):
    if "cf_rest0" in arm:
        return json.loads(arm["cf_rest0"])
    out = {}

    def grab(eb):
        for b in eb:
            out[b.name] = [list(b.head), list(b.tail), b.roll, b.parent.name if b.parent else None]
    _edit(arm, grab)
    arm["cf_rest0"] = json.dumps(out)
    return out


def set_bones(arm, table):
    """table: name -> (head, tail). Parents first so connected children follow."""
    rest0 = json.loads(arm["cf_rest0"])

    def put(eb):
        for name in order(rest0):
            b = eb.get(name)
            if b is not None and name in table:
                b.head, b.tail = table[name][0], table[name][1]
                b.roll = rest0[name][2]
    _edit(arm, put)


def order(rest0):
    seen, out = set(), []

    def visit(n):
        if n in seen:
            return
        p = rest0[n][3]
        if p:
            visit(p)
        seen.add(n)
        out.append(n)
    for n in rest0:
        visit(n)
    return out


# ------------------------------------------------------------------ landmarks (all armature space)
def landmarks(base, arm, eyes_obj):
    rest0 = json.loads(arm["cf_rest0"])
    R, t = to_arm(base, arm)
    P = coords(base) @ R.T + t
    gi = base.vertex_groups.get("body")
    body = np.zeros(len(P), bool)
    for v in base.data.vertices:
        for g in v.groups:
            if gi is not None and g.group == gi.index and g.weight > 0.5:
                body[v.index] = True
    jaw_t, head_h, head_t = (np.array(rest0["jaw"][1]), np.array(rest0["head"][0]), np.array(rest0["head"][1]))
    cand = np.where(body & (np.abs(P[:, 0]) < 0.01))[0]
    chin = int(cand[np.argmin(np.linalg.norm(P[cand] - jaw_t, axis=1))])   # chin tip = skin vertex nearest the jaw bone tail
    top_m = body & (np.abs(P[:, 0]) < 0.02) & (P[:, 2] > head_h[2])
    top = int(np.where(top_m)[0][np.argmax(P[top_m, 2])])
    sole = int(np.where(body)[0][np.argmin(P[body, 2])])
    zc, zt = P[chin, 2], P[top, 2]
    hh = zt - zc
    U = hh / 0.234
    # eyes: centre + radius per side from the eyeball mesh, else from the eye bone
    eyes = []
    if eyes_obj is not None:
        Re, te = to_arm(eyes_obj, arm)
        E = coords(eyes_obj) @ Re.T + te
        for s in (1, -1):
            m = E[:, 0] * s > 0
            c = E[m].mean(0)
            eyes.append((s, c))
        re = float(np.linalg.norm(E[E[:, 0] > 0] - eyes[0][1], axis=1).max())
    else:
        for s in (1, -1):
            h = np.array(rest0["eye.L"][0])
            eyes.append((s, np.array([h[0] * s, h[1] - 0.008 * U, h[2]])))
        re = 0.0207 * U
    ez = eyes[0][1][2]
    nm = body & (np.abs(P[:, 0]) < 0.012) & (P[:, 2] > ez - 0.07 * U) & (P[:, 2] < ez + 0.0)
    nose = P[np.where(nm)[0][np.argmin(P[nm, 1])]]
    yc_m = body & (P[:, 2] > zc + 0.4 * hh) & (P[:, 2] < zc + 0.9 * hh) & (np.abs(P[:, 0]) < 0.07 * U)
    yc = float((P[yc_m, 1].min() + P[yc_m, 1].max()) / 2)
    ears = []
    for s in (1, -1):
        em = body & (P[:, 0] * s > 0.04 * U) & (np.abs(P[:, 2] - (ez - 0.02 * U)) < 0.035 * U) & (np.abs(P[:, 1] - yc) < 0.05 * U)
        xs = P[em, 0] * s
        sel = em.copy()
        sel[em] = xs > xs.max() - 0.012 * U
        ears.append((s, P[sel].mean(0)))
    wide = float(np.abs(P[yc_m, 0]).max())
    L = dict(chin=chin, top=top, sole=sole, z_chin=float(zc), z_top=float(zt), hh=float(hh), U=float(U), eye=eyes, re=re,
             nose_base=nose + np.array([0, 0.018 * U, 0.004 * U]), ear=ears, yc=yc, hw=wide, hd=float((P[yc_m, 1].max() - P[yc_m, 1].min()) / 2),
             floor=float(P[sole, 2]), nat_heads=float((zt - P[sole, 2]) / hh))
    return L


def feat(P, L, G):
    """Local face-feature warps (additive deltas computed from the original points)."""
    D = np.zeros_like(P)
    U, r = L["U"], L["re"]
    for s, c in L["eye"]:
        w = falloff(np.linalg.norm(P - c, axis=1), 1.3 * r, 4.2 * r)
        # eyeball and lids scale together; the whole patch also sinks back by 0.6*(k-1)*r so a bigger eye does not bulge out of the face
        D += w[:, None] * ((G["eye_k"] - 1) * (P - c) + np.array([s * G["eye_dx"] * r, 0.6 * (G["eye_k"] - 1) * r, -G["eye_dz"] * r]))
    c = L["nose_base"]
    D += falloff(np.linalg.norm(P - c, axis=1), 0.016 * U, 0.036 * U)[:, None] * ((G["nose_k"] - 1) * (P - c))
    for s, c in L["ear"]:
        w = falloff(np.linalg.norm(P - c, axis=1), 0.020 * U, 0.050 * U)
        D += w[:, None] * ((G["ear_k"] - 1) * (P - c) + np.array([-s * G["ear_in"] * 0.03 * U, 0, 0]))
    hz = (P[:, 2] - L["z_chin"]) / L["hh"]
    reg = smooth((hz + 0.05) / 0.15) * (1 - smooth((hz - 1.0) / 0.12)) * (np.abs(P[:, 0]) < 0.12)
    if abs(G["cheek"]) > 1e-6:
        D[:, 0] += P[:, 0] * G["cheek"] * np.exp(-(((hz - 0.35) / 0.25) ** 2)) * reg
    if G["sq"] > 1e-6:
        a, b = L["hw"], L["hd"]
        u, v = P[:, 0] / a, (P[:, 1] - L["yc"]) / b
        r2 = np.hypot(u, v)
        rn = (np.abs(u) ** 4 + np.abs(v) ** 4) ** 0.25
        f = np.where(r2 > 1e-6, r2 / np.maximum(rn, 1e-6), 1.0)
        win = reg * (1 - 0.6 * smooth((hz - 0.55) / 0.45))   # squarest at jaw/cheeks, softer toward the crown
        D[:, 0] += P[:, 0] * (f - 1) * G["sq"] * win
        D[:, 1] += (P[:, 1] - L["yc"]) * (f - 1) * G["sq"] * win
    return P + D


# ------------------------------------------------------------------ bone maps
def own_A(n, d, G, S):
    base = n[:-2] if n.endswith((".L", ".R")) else n

    def ar(a, r):
        return a * np.outer(d, d) + r * (I3 - np.outer(d, d))
    if n == "head":
        return np.diag([G["hs"] * G["hw"], G["hs"] * G["hd"], G["hs"] * G["hh"]])
    if base in ("neck01", "neck02", "neck03"):
        return np.diag([G["neck_w"], G["neck_w"], S["neck"]])
    prof = {"spine05": G["hip_w"], "spine04": (G["hip_w"] + G["waist_w"]) / 2, "spine03": G["waist_w"], "spine02": G["chest_w"], "spine01": (G["chest_w"] + G["sh_w"]) / 2}
    if base in prof:
        return np.diag([prof[base], G["trunk_d"], S["torso"]])
    if base == "pelvis":
        return ar(G["hip_w"], 1.0)
    if base in ("clavicle", "shoulder01"):
        return ar(G["sh_w"], 1.0)
    if base in ("upperarm01", "upperarm02", "lowerarm01", "lowerarm02"):
        return ar(G["arm_len"], G["arm_t"])
    if base in ("upperleg01", "upperleg02", "lowerleg01", "lowerleg02"):
        return ar(S["leg"], G["leg_t"])
    if base == "wrist":
        return G["hand"] * I3
    if base == "foot":
        return G["foot"] * I3
    return None


def build_maps(rest0, G, S, L):
    """name -> (A 3x3, T 3): M(v) = A v + T. Continuity at the bone head with the parent map: T = T_p + (A_p - A) q  (q = pivot, default bone head)."""
    maps = {}
    for n in order(rest0):
        h, tl, _, p = rest0[n]
        h, tl = np.array(h), np.array(tl)
        d = tl - h
        d = d / max(np.linalg.norm(d), 1e-9)
        if p is None:
            maps[n] = (I3.copy(), np.zeros(3))
            continue
        Ap, Tp = maps[p]
        A = own_A(n, d, G, S)
        if A is None:
            root = next((r for r in INHERIT if n == r or _under(rest0, n, r)), None)
            A = maps[p][0] if root else I3
            if n.startswith("breast"):
                A = maps["spine02"][0]
        q = h
        if n == "head":
            q = np.array([0.0, L["yc"], L["z_chin"]])
        elif n.startswith("foot"):
            q = np.array([h[0], h[1], L["floor"]])
        maps[n] = (A, Tp + (Ap - A) @ q)
    return maps


def _under(rest0, n, root):
    p = rest0[n][3]
    while p:
        if p == root:
            return True
        p = rest0[p][3]
    return False


def lbs(P, W, maps):
    out, ws = np.zeros_like(P), np.zeros(len(P))
    for b, (idx, w) in W.items():
        A, T = maps[b]
        out[idx] += w[:, None] * (P[idx] @ A.T + T)
        ws[idx] += w
    m = ws > 1e-6
    out[m] /= ws[m, None]
    out[~m] = P[~m]
    return out


def solve_body(rest0, G, L, Pb, Wb):
    """Find the leg/torso factor c so that chin height = (heads-1) head heights. Returns S and the ground shift."""
    def run(c):
        S = dict(leg=c * G["leg_bias"], torso=c * G["torso_bias"], neck=G["neck_len"])
        maps = build_maps(rest0, G, S, L)
        Q = lbs(feat(Pb, L, G), Wb, maps)
        return S, maps, Q
    if G["heads"] is None:
        S, maps, Q = run(1.0)
    else:
        def chin_h(c):
            _, _, Q = run(c)
            return Q[L["chin"], 2] - Q[L["sole"], 2], Q[L["top"], 2] - Q[L["chin"], 2]
        b1, hh = chin_h(1.0)
        b2, _ = chin_h(0.6)
        target = (G["heads"] - 1) * hh
        c = float(np.clip(1.0 + (target - b1) * 0.4 / (b1 - b2), 0.35, 1.7))
        S, maps, Q = run(c)
    return S, maps, float(Q[L["sole"], 2])


def bucket_of(base, L):
    return base.get("cf_bucket") or ("child" if L["nat_heads"] < 6.9 else "adult")


def apply_genre(human, genre, bucket=None):
    """Switch `human` (the MPFB body mesh, or an object with .base) to a genre preset. Bakes on first use per genre. Returns stats dict."""
    base = human if isinstance(human, bpy.types.Object) else human.base
    arm, fam = family(base)
    rest0 = ensure_rest0(arm)
    eyes_obj = next((o for o in fam if o is not base and o.get("cf_role") == "eyes"), None)
    L = landmarks(base, arm, eyes_obj) if not _cached(base) else _cached(base)
    _store(base, L)
    G = GN.resolve(genre, bucket or bucket_of(base, L))
    for k, v in (json.loads(base["cf_mod"]) if "cf_mod" in base else {}).items():   # per-character signature (multipliers on the genre values)
        if genre != "realistic" and isinstance(G.get(k), (int, float)):
            G[k] = G[k] * v
    for o in fam:
        if o.data.shape_keys:
            for kb in o.data.shape_keys.key_blocks:
                if kb.name.startswith("cf_"):
                    kb.value = 0.0
    key = "cf_" + genre
    if genre == "realistic":
        set_bones(arm, {n: (v[0], v[1]) for n, v in rest0.items()})
    else:
        tab = arm.get("cf_bones_" + genre)
        if tab is None:
            tab = _bake(base, arm, fam, rest0, L, G, key)
            arm["cf_bones_" + genre] = json.dumps(tab)
        else:
            tab = json.loads(tab)
        set_bones(arm, tab)
        for o in fam:
            if o.data.shape_keys and key in o.data.shape_keys.key_blocks:
                o.data.shape_keys.key_blocks[key].value = 1.0
    base["cf_genre"] = genre
    bpy.context.view_layer.update()
    if FACE_HOOK:
        FACE_HOOK(base, G)
    if POSE_HOOK:
        POSE_HOOK(arm)
    return G


def _bake(base, arm, fam, rest0, L, G, key):
    R, t = to_arm(base, arm)
    Pb = coords(base) @ R.T + t
    Wb = weights(base, set(rest0))
    S, maps, zsole = solve_body(rest0, G, L, Pb, Wb)
    g = np.array([0, 0, -zsole])
    maps = {n: (A, T + g) for n, (A, T) in maps.items()}
    nb = 0
    for o in fam:
        if o.get("cf_nobake"):
            continue
        Ro, to = to_arm(o, arm)
        P = coords(o) @ Ro.T + to
        W = weights(o, set(rest0))
        if not W:
            print("CF skip (no rig weights):", o.name)
            continue
        Q = lbs(feat(P, L, G), W, maps)
        delta = (Q - P) @ np.linalg.inv(Ro).T
        write_key(o, key, delta)
        nb += 1
    tab = {}
    for n, (h, tl, _, _) in rest0.items():
        A, T = maps[n]
        h2 = feat(np.array([h]), L, G)[0]
        t2 = feat(np.array([tl]), L, G)[0]
        tab[n] = (list(A @ h2 + T), list(A @ t2 + T))
    print("CF baked %s: %d meshes, leg %.3f torso %.3f" % (key, nb, S["leg"], S["torso"]))
    return tab


def _cached(base):
    s = base.get("cf_L")
    if not s:
        return None
    d = json.loads(s)
    d["eye"] = [(s_, np.array(c)) for s_, c in d["eye"]]
    d["ear"] = [(s_, np.array(c)) for s_, c in d["ear"]]
    d["nose_base"] = np.array(d["nose_base"])
    return d


def _store(base, L):
    d = dict(L)
    d["eye"] = [(s, list(c)) for s, c in L["eye"]]
    d["ear"] = [(s, list(c)) for s, c in L["ear"]]
    d["nose_base"] = list(L["nose_base"])
    base["cf_L"] = json.dumps(d)


def measure(base):
    """Numbers: height in heads (floor to skull top / chin to skull top), height m, head height m, eye radius."""
    arm, fam = family(base)
    L = _cached(base)
    R, t = to_arm(base, arm)
    P = coords(base, include=("cf_",)) @ R.T + t
    rest0 = json.loads(arm["cf_rest0"])
    z0, zc, zt = P[L["sole"], 2], P[L["chin"], 2], P[L["top"], 2]
    return dict(heads=float((zt - z0) / (zt - zc)), height=float(zt - z0), head_h=float(zt - zc))
