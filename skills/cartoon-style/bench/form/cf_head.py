"""Clean cartoon head base shared by both face variants (A sculpted, B drawn).
 - smooth_face: shape key 'sm_face' = Laplacian-smoothed copy of the lower face / cheeks / socket rim (lip relief, nasolabial folds, eye bags). Not 'cf_'/'emo_' prefixed,
   so cf_core.coords() counts it as rest shape and every genre bake sits on top of it.
 - jaw_key: 'emo_jaw-drop' (own morph, replaces the MPFB mouth units whose lips fall apart under cartoon proportions).
 - add_proxy / normals: custom normals transferred (DATA_TRANSFER, face corners) from a head-fitting ellipsoid that is skinned to the head bone and baked by apply_genre like any member.
 - skin_follow / follow_keys: weights + emo_ shape keys of a derived mesh (beard, decal) from its nearest body vertices."""
import bpy
import numpy as np

import cf_core as C
from cf_core import smooth


def frame(base):
    arm = C.arm_of(base)
    L = C._cached(base)
    R, t = C.to_arm(base, arm)
    return arm, L, R, t, C.coords(base) @ R.T + t


def to_local(R, t, Pa):
    return (np.asarray(Pa) - t) @ np.linalg.inv(R).T


def body_mask(base, n):
    W = C.weights(base, {"body"})
    m = np.zeros(n, bool)
    if "body" in W:
        idx, w = W["body"]
        m[idx[w > 0.5]] = True
    return m


def nn_map(src, dst, k=3):
    idx, d = np.empty((len(dst), k), np.int64), np.empty((len(dst), k))
    for a in range(0, len(dst), 300):
        D = np.linalg.norm(dst[a:a + 300, None, :] - src[None, :, :], axis=2)
        ii = np.argpartition(D, k, axis=1)[:, :k]
        idx[a:a + 300], d[a:a + 300] = ii, np.take_along_axis(D, ii, 1)
    w = 1.0 / (d + 1e-4)
    return idx, w / w.sum(1, keepdims=True)


# ------------------------------------------------------------------ smoothing
def smooth_face(base, iters=12, lam=0.5):
    arm, L, R, t, P = frame(base)
    U, r, zc, hh, yc = L["U"], L["re"], L["z_chin"], L["hh"], L["yc"]
    n = len(P)
    body = body_mask(base, n)
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]
    zm = zc + 0.21 * hh
    nb = np.array(L["nose_base"])
    front = 1 - smooth((y - (yc - 0.02 * U)) / (0.03 * U))
    mouth = (1 - smooth((x - 0.06 * U) / (0.03 * U))) * (1 - smooth((np.abs(z - zm) - 0.035 * U) / (0.03 * U)))
    nose_free = smooth((np.linalg.norm(P - nb, axis=1) - 0.030 * U) / (0.02 * U))
    cheek = (1 - smooth((x - 0.12 * U) / (0.03 * U))) * smooth((z - zc) / (0.04 * U)) * (1 - smooth((z - (nb[2] + 0.015 * U)) / (0.02 * U))) * nose_free
    sock = np.zeros(n)
    for s, c in L["eye"]:
        d = np.linalg.norm(P - np.array(c), axis=1)
        sock = np.maximum(sock, smooth((d - 1.6 * r) / (0.8 * r)) * (1 - smooth((d - 3.6 * r) / (1.2 * r))))
    w = np.clip(front * body * np.maximum.reduce([mouth * 1.0, cheek * 0.7, sock * 0.55]), 0, 1)
    me = base.data
    E = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", E)
    a, b = E[0::2], E[1::2]
    deg = np.bincount(np.r_[a, b], minlength=n).astype(float)
    Q = P.copy()
    for _ in range(iters):
        acc = np.zeros_like(Q)
        np.add.at(acc, a, Q[b])
        np.add.at(acc, b, Q[a])
        avg = acc / np.maximum(deg, 1)[:, None]
        Q = Q + lam * w[:, None] * (avg - Q)
    C.write_key(base, "sm_face", to_local(R, 0 * t, Q - P))
    base.data.shape_keys.key_blocks["sm_face"].value = 1.0
    return float(np.abs(Q - P).max()), int((w > 0.05).sum())


# ------------------------------------------------------------------ jaw
def jaw_key(base, drop=0.13):
    arm, L, R, t, P = frame(base)
    zc, hh, yc, hw = L["z_chin"], L["hh"], L["yc"], L["hw"]
    zm = zc + 0.21 * hh
    z, x, y = P[:, 2], np.abs(P[:, 0]), P[:, 1]
    wz = smooth((zm - 0.005 * hh - z) / (0.085 * hh)) * (1 - smooth((zc - 0.03 * hh - z) / (0.12 * hh)))
    wx = 1 - smooth((x - 0.9 * hw) / (0.5 * hw))
    wy = 1 - smooth((y - (yc + 0.2 * L["hd"])) / (0.4 * L["hd"]))
    d = drop * hh * wz * wx * wy
    C.write_key(base, "emo_jaw-drop", to_local(R, 0 * t, np.c_[np.zeros(len(d)), 0.12 * d, -d]))
    k = base.data.shape_keys.key_blocks["emo_jaw-drop"]
    k.value, k.slider_max = 0.0, 2.5


# ------------------------------------------------------------------ followers
def skin_follow(base, obj, Pobj):
    """Rig weights + shape-key follow map for a derived mesh (obj vertex coords Pobj in base object space): 3 nearest body vertices, inverse distance."""
    arm = C.arm_of(base)
    P = C.coords(base)
    src = np.where(body_mask(base, len(P)))[0]
    idx, w = nn_map(P[src], Pobj, 3)
    idx = src[idx]
    W = C.weights(base, set(arm.data.bones.keys()))
    names = list(W)
    dense = np.zeros((len(P), len(names)))
    for j, nm in enumerate(names):
        dense[W[nm][0], j] = W[nm][1]
    Wo = (dense[idx] * w[..., None]).sum(1)
    for vg in list(obj.vertex_groups):
        obj.vertex_groups.remove(vg)
    for j, nm in enumerate(names):
        sel = np.where(Wo[:, j] > 1e-3)[0]
        if len(sel):
            vg = obj.vertex_groups.new(name=nm)
            for i in sel.tolist():
                vg.add([i], float(Wo[i, j]), "REPLACE")
    obj["cf_nn"], obj["cf_nw"] = idx.ravel().tolist(), w.ravel().tolist()


def follow_keys(base, obj):
    nn = np.array(obj["cf_nn"]).reshape(-1, 3)
    w = np.array(obj["cf_nw"]).reshape(-1, 3)
    n = len(base.data.vertices)
    sk = base.data.shape_keys
    ref = np.empty(n * 3, np.float32)
    sk.reference_key.data.foreach_get("co", ref)
    ref = ref.reshape(-1, 3)
    for kb in sk.key_blocks:
        if kb.name.startswith("emo_"):
            a = np.empty(n * 3, np.float32)
            kb.data.foreach_get("co", a)
            dl = a.reshape(-1, 3) - ref
            C.write_key(obj, kb.name, (dl[nn] * w[..., None]).sum(1))


# ------------------------------------------------------------------ normals
def add_proxy(base):
    """Ellipsoid fitted to the skull (armature space), skinned to the head bone; DATA_TRANSFER custom normals on the skin."""
    import cf_parts as PT
    arm, L, R, t, P = frame(base)
    zc, hh, yc = L["z_chin"], L["hh"], L["yc"]
    body = body_mask(base, len(P))
    z = P[:, 2]
    s1 = body & (z > zc + 0.30 * hh) & (z < zc + 0.90 * hh)
    s2 = body & (z > zc + 0.58 * hh) & (z < zc + 0.92 * hh)
    rx = float(np.percentile(np.abs(P[s1, 0]), 90))
    yf, yb = float(np.percentile(P[s2, 1], 5)), float(P[s1, 1].max())
    # wide + tall + centred low: the whole face stays on the slowly turning front of the shape, so the toon terminator runs along the contour and under the chin
    c = np.array([0.0, (yf + yb) / 2, zc + 0.12 * hh])
    rad = np.array([rx * 1.8, (yb - yf) / 2 * 1.02, 0.95 * hh])
    nl, nw = 14, 24
    V = [c + rad * np.array([0, 0, 1.0])]
    for i in range(1, nl):
        th = np.pi * i / nl
        for j in range(nw):
            ph = 2 * np.pi * j / nw
            V.append(c + rad * np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)]))
    V.append(c - rad * np.array([0, 0, 1.0]))
    F = [(0, 1 + j, 1 + (j + 1) % nw) for j in range(nw)]
    for i in range(nl - 2):
        for j in range(nw):
            a, b = 1 + i * nw + j, 1 + i * nw + (j + 1) % nw
            F.append((a, a + nw, b + nw, b))
    last = len(V) - 1
    F += [(last, 1 + (nl - 2) * nw + (j + 1) % nw, 1 + (nl - 2) * nw + j) for j in range(nw)]
    o = PT.mesh_obj("cf_proxy", to_local(R, t, np.array(V)).tolist(), F, PT.flat_material("cf_proxy_mat", (0.5, 0.5, 0.5)), "proxy", base)
    o["cf_nobake"] = False
    o["cf_hide"] = True
    o.hide_render = True
    o.visible_shadow = False
    # head weight group on the skin: 1 above the chin, falling to 0 on the neck
    gz = smooth((z - (zc - 0.10 * hh)) / (0.14 * hh))
    vg = base.vertex_groups.get("cf_headn") or base.vertex_groups.new(name="cf_headn")
    for i in np.where(gz > 0.01)[0].tolist():
        vg.add([i], float(gz[i]), "REPLACE")
    use_normals(base, o, "cf_headn")
    base["cf_proxy"] = o.name
    return o


def use_normals(obj, proxy, group=None):
    m = obj.modifiers.new("cf_normals", "DATA_TRANSFER")
    m.object = proxy
    m.use_loop_data = True
    m.data_types_loops = {"CUSTOM_NORMAL"}
    m.loop_mapping = "POLYINTERP_NEAREST"
    m.mix_mode, m.mix_factor = "REPLACE", 1.0
    if group:
        m.vertex_group = group
    return m
