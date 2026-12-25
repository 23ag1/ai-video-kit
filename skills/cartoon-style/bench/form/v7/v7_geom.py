"""v7 geometry helpers (numpy + bpy): lofted tubes along designed paths, lathe, voxel union, Taubin smoothing, procedural tileable textures.
Everything is code; no downloaded art except the CC0 hand (via cf_cast_hand)."""
import math
import os

import numpy as np


def S01(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def srgb_lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hex_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


# ------------------------------------------------------------------ paths and lofts
def catmull(ctrl, n, dense=40):
    C = np.asarray(ctrl, float)
    k = len(C)
    P = np.vstack([2 * C[0] - C[1], C, 2 * C[-1] - C[-2]])
    out = []
    t = np.linspace(0, 1, dense, endpoint=False)[:, None]
    for i in range(k - 1):
        p0, p1, p2, p3 = P[i], P[i + 1], P[i + 2], P[i + 3]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(C[-1][None])
    D = np.vstack(out)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(D[:, :3], axis=0), axis=1))]
    s = np.linspace(0, L[-1], n)
    return np.stack([np.interp(s, L, D[:, j]) for j in range(D.shape[1])], 1), s


class Loft:
    """Closed tube along a Catmull-Rom path; ctrl rows [x, y, z, rx, ry] (metres). Ring point = c + (rx+off) cos(t) a + (ry+off) sin(t) b, b = reference 'front' F projected."""

    def __init__(self, ctrl, F=(0, -1, 0), step=0.01, offs=None, nth=None):
        ctrl = np.asarray(ctrl, float)
        Lc = float(np.linalg.norm(np.diff(ctrl[:, :3], axis=0), axis=1).sum())
        n = max(5, int(Lc / step) + 1)
        D, s = catmull(ctrl, n)
        self.c = D[:, :3]
        self.rx = np.maximum(D[:, 3], 2e-3)
        self.ry = np.maximum(D[:, 4], 2e-3)
        T = np.gradient(self.c, axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-9)
        Fv = np.asarray(F, float)
        b = Fv[None] - (T @ Fv)[:, None] * T
        b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
        self.a = np.cross(b, T)
        self.b, self.T, self.s = b, T, s
        self.L = float(s[-1])
        rmax = float(max(self.rx.max(), self.ry.max()))
        self.nth = nth or int(np.clip(2 * math.pi * rmax / step, 24, 150))
        th = np.linspace(0, 2 * np.pi, self.nth, endpoint=False)
        sn = (s / s[-1])[:, None]
        off = offs(sn, th[None, :]) if offs is not None else 0.0
        X = (self.rx[:, None] + off) * np.cos(th)[None]
        Y = (self.ry[:, None] + off) * np.sin(th)[None]
        P = self.c[:, None, :] + X[..., None] * self.a[:, None, :] + Y[..., None] * self.b[:, None, :]
        nth_ = self.nth
        V = P.reshape(-1, 3)
        i = np.arange(n - 1)[:, None]
        j = np.arange(nth_)[None, :]
        q = np.stack([i * nth_ + j, i * nth_ + (j + 1) % nth_, (i + 1) * nth_ + (j + 1) % nth_, (i + 1) * nth_ + j], -1).reshape(-1, 4)
        tri = [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
        c0, c1 = len(V), len(V) + 1
        ring0 = np.arange(nth_)
        ring1 = (n - 1) * nth_ + ring0
        tri.append(np.stack([np.full(nth_, c0), (ring0 + 1) % nth_, ring0], 1))
        tri.append(np.stack([np.full(nth_, c1), ring1, (ring0 + 1) % nth_ + (n - 1) * nth_], 1))
        self.V = np.vstack([V, self.c[0][None], self.c[-1][None]])
        self.tris = np.vstack(tri).astype(np.int64)

    def uv_param(self, P, chunk=20000):
        """nearest path sample, angle around the path (ellipse-normalised) and arc length for arbitrary points."""
        idx = np.empty(len(P), int)
        for k in range(0, len(P), chunk):
            d = ((P[k:k + chunk, None, :] - self.c[None]) ** 2).sum(-1)
            idx[k:k + chunk] = d.argmin(1)
        d = P - self.c[idx]
        x = (d * self.a[idx]).sum(1) / self.rx[idx]
        y = (d * self.b[idx]).sum(1) / self.ry[idx]
        return np.arctan2(y, x), self.s[idx], idx


def lathe(prof, nth=48, sx=1.0, sy=1.0, cap=True):
    """prof: [(r, z), ...] bottom to top -> closed surface of revolution about z (x scaled by sx, y by sy)."""
    prof = np.asarray(prof, float)
    n = len(prof)
    th = np.linspace(0, 2 * np.pi, nth, endpoint=False)
    V = np.stack([prof[:, 0, None] * np.cos(th)[None] * sx, prof[:, 0, None] * np.sin(th)[None] * sy, np.repeat(prof[:, 1, None], nth, 1)], -1).reshape(-1, 3)
    i = np.arange(n - 1)[:, None]
    j = np.arange(nth)[None, :]
    q = np.stack([i * nth + j, (i + 1) * nth + j, (i + 1) * nth + (j + 1) % nth, i * nth + (j + 1) % nth], -1).reshape(-1, 4)
    tri = [q[:, [0, 1, 2]], q[:, [0, 2, 3]]]
    if cap:
        c0, c1 = len(V), len(V) + 1
        r0 = np.arange(nth)
        r1 = (n - 1) * nth + r0
        tri.append(np.stack([np.full(nth, c0), r0, (r0 + 1) % nth], 1))
        tri.append(np.stack([np.full(nth, c1), (r0 + 1) % nth + (n - 1) * nth, r1], 1))
        V = np.vstack([V, [0, 0, prof[0, 1]], [0, 0, prof[-1, 1]]])
    return V, np.vstack(tri).astype(np.int64)


def orient_outward(V, tris):
    """flip triangles whose normal points to the mesh centre (cheap winding check for convex-ish pieces)."""
    P = V[tris]
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    out = np.einsum("ij,ij->i", n, P.mean(1) - V.mean(0)) < 0
    t = tris.copy()
    t[out] = t[out][:, ::-1]
    return t


# ------------------------------------------------------------------ bpy mesh utilities
def mesh_from(name, V, tris):
    import bpy
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(tris).tolist())
    me.update()
    return me


def voxel_union(V, tris, voxel):
    """closed overlapping pieces -> one remeshed surface (vertices, triangles)."""
    import bpy
    me = mesh_from("v7_union_src", V, tris)
    ob = bpy.data.objects.new("v7_union_src", me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("rm", "REMESH")
    md.mode = "VOXEL"
    md.voxel_size = float(voxel)
    md.adaptivity = 0.0
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    me2.calc_loop_triangles()
    nv = len(me2.vertices)
    co = np.empty(nv * 3)
    me2.vertices.foreach_get("co", co)
    tr = np.empty(len(me2.loop_triangles) * 3, np.int64)
    me2.loop_triangles.foreach_get("vertices", tr)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    bpy.data.meshes.remove(me2)
    return co.reshape(-1, 3), tr.reshape(-1, 3)


def edges_of(tris):
    e = np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    e.sort(1)
    return np.unique(e, axis=0)


def taubin(V, E, it=10, lam=0.55, mu=-0.58):
    n = len(V)
    i0, i1 = E[:, 0], E[:, 1]
    deg = np.maximum(np.bincount(i0, minlength=n) + np.bincount(i1, minlength=n), 1)[:, None]
    V = V.copy()
    for _ in range(it):
        for f in (lam, mu):
            acc = np.stack([np.bincount(i0, V[i1, k], n) + np.bincount(i1, V[i0, k], n) for k in range(3)], 1)
            V += f * (acc / deg - V)
    return V


def smooth_field(W, E, it=4, a=0.5):
    n = len(W)
    i0, i1 = E[:, 0], E[:, 1]
    deg = np.maximum(np.bincount(i0, minlength=n) + np.bincount(i1, minlength=n), 1)[:, None]
    for _ in range(it):
        acc = np.stack([np.bincount(i0, W[i1, k], n) + np.bincount(i1, W[i0, k], n) for k in range(W.shape[1])], 1)
        W = (1 - a) * W + a * acc / deg
    return W


def vertex_normals(V, tris):
    P = V[tris]
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    N = np.zeros_like(V)
    for k in range(3):
        for d in range(3):
            N[:, d] += np.bincount(tris[:, k], fn[:, d], len(V))
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


# ------------------------------------------------------------------ procedural tileable textures (sRGB floats, 256 x 256, u = columns, v = rows)
def _grid(w=256):
    x = np.linspace(0, 1, w, endpoint=False)[None, :]
    y = np.linspace(0, 1, w, endpoint=False)[:, None]
    return x, y


def _noise(w, seed, amp, cells=16):
    r = np.random.RandomState(seed).rand(cells, cells)
    big = np.kron(r, np.ones((w // cells, w // cells)))
    k = np.ones(5) / 5
    for ax in (0, 1):                                              # periodic box blur
        big = sum(np.roll(big, s, ax) * 0.2 for s in (-2, -1, 0, 1, 2))
    return amp * (big - 0.5)


def tex_knit(base):
    x, y = _grid()
    xs = (5 * x) % 1.0
    rib = 0.5 + 0.5 * np.cos(2 * np.pi * 5 * x)
    chev = np.abs(((14 * y + 1.6 * np.abs(xs - 0.5)) % 1.0) - 0.5) * 2
    v = 0.60 + 0.30 * rib ** 0.9 + 0.10 * chev + _noise(256, 3, 0.08)
    return np.clip(base[None, None] * v[..., None], 0, 1)


def tex_cord(base):
    x, y = _grid()
    w = np.abs(((16 * x) % 1.0) - 0.5) * 2
    v = 1.0 - 0.34 * S01(0.55, 1.0, w) + 0.05 * (1 - w) + _noise(256, 5, 0.07)
    return np.clip(base[None, None] * v[..., None], 0, 1)


def tex_plain(base, amp=0.045, weave=True):
    x, y = _grid()
    v = 1.0 + _noise(256, 7, amp)
    if weave:
        v = v + 0.025 * np.cos(2 * np.pi * 32 * x) * np.cos(2 * np.pi * 32 * y)
    return np.clip(base[None, None] * v[..., None], 0, 1)


def tex_denim(base):
    x, y = _grid()
    v = 1.0 + 0.06 * np.cos(2 * np.pi * 24 * (x + y)) + _noise(256, 9, 0.08)
    return np.clip(base[None, None] * v[..., None], 0, 1)


def tex_apron(base):
    x, y = _grid()
    g = 0.5 * (np.cos(2 * np.pi * 6 * x) + np.cos(2 * np.pi * 6 * y))
    v = 1.0 - 0.06 * S01(0.2, 1.0, g) + _noise(256, 11, 0.05)
    out = base[None, None] * v[..., None]
    out[..., 2] *= 1.0 - 0.05 * S01(0.2, 1.0, g)
    return np.clip(out, 0, 1)


def tex_stripe(a, b):
    x, y = _grid()
    m = S01(0.46, 0.54, np.abs(((y * 2) % 1.0) - 0.5) * 2 - 0.0)
    m = S01(0.47, 0.53, (y % 1.0))                                  # first half a, second half b, soft edge
    m = np.minimum(S01(0.0, 0.03, y), 1 - S01(0.5, 0.53, y)) + S01(0.97, 1.0, y) * 0.0
    m = np.clip(m, 0, 1) * np.ones_like(x)
    c = a[None, None] * m[..., None] + b[None, None] * (1 - m[..., None])
    c = c * (1.0 + _noise(256, 13, 0.05) + 0.02 * np.cos(2 * np.pi * 40 * x))[..., None]
    return np.clip(c, 0, 1)


def tex_print(base, motif, dot):
    x, y = _grid()
    out = np.ones((256, 256, 1)) * base[None, None]
    out = out * (1.0 + _noise(256, 15, 0.06))[..., None]
    rs = np.random.RandomState(4)
    pts = [(0.17, 0.12), (0.62, 0.20), (0.40, 0.46), (0.85, 0.55), (0.12, 0.72), (0.58, 0.85), (0.32, 0.95)]
    for (cx, cy) in pts:
        dx = (x - cx + 0.5) % 1.0 - 0.5
        dy = (y - cy + 0.5) % 1.0 - 0.5
        r = np.sqrt(dx * dx + dy * dy)
        ph = np.arctan2(dy, dx) + rs.rand() * 6.28
        R = 0.052 * (0.62 + 0.38 * np.cos(5 * ph))
        m = S01(R + 0.004, R - 0.004, r)[..., None]
        out = out * (1 - m) + motif[None, None] * m
        c = S01(0.016, 0.010, r)[..., None]
        out = out * (1 - c) + dot[None, None] * c
    for (cx, cy) in [(0.5, 0.05), (0.02, 0.4), (0.75, 0.35), (0.25, 0.7), (0.92, 0.9)]:
        dx = (x - cx + 0.5) % 1.0 - 0.5
        dy = (y - cy + 0.5) % 1.0 - 0.5
        m = S01(0.014, 0.010, np.sqrt(dx * dx + dy * dy))[..., None]
        out = out * (1 - m) + motif[None, None] * 0.85 * m
    return np.clip(out, 0, 1)


def make_image(name, arr):
    import bpy
    h, w = arr.shape[:2]
    img = bpy.data.images.new(name + "_gen", w, h, alpha=False)
    rgba = np.concatenate([np.clip(arr, 0, 1), np.ones((h, w, 1))], -1).astype(np.float32)
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    d = os.path.expanduser("~/Desktop/cartoon-pipeline/_work/v7/tex")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, name + ".png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    im2 = bpy.data.images.load(path)
    im2.name = name
    im2.colorspace_settings.name = "sRGB"
    im2.pack()
    return im2


def make_material(name, hexcol, img=None, rough=0.7):
    import bpy
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bs = nt.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = tuple(srgb_lin(hex_rgb(hexcol))) + (1.0,)
    bs.inputs["Roughness"].default_value = rough
    if img is not None:
        tx = nt.nodes.new("ShaderNodeTexImage")
        tx.image = img
        tx.interpolation = "Linear"
        nt.links.new(tx.outputs["Color"], bs.inputs["Base Color"])
    return m
