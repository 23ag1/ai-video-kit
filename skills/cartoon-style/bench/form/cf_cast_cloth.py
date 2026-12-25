"""--bodies, part 2 (used by cf_cast_body.py): numpy mesh helpers, soft clothes as CLOSED thick shells (no open borders -> no dashed freestyle lines at collars and hems),
mitten hands with a separate thumb, shoes (sneakers / boots / flats), skirt, props (basket with buns, teapot).
Units: metres. Every builder returns plain (V, quads) or a Blender object made with cf_base.mk_obj (cs_role 'cloth', colour in cs_ovr)."""
import math

import numpy as np

import cf_base as B

S = B.S


# ------------------------------------------------------------------ graph helpers
def uedges(polys):
    e = set()
    for p in polys:
        for k in range(len(p)):
            a, b = int(p[k]), int(p[(k + 1) % len(p)])
            if a != b:
                e.add((a, b) if a < b else (b, a))
    return np.array(sorted(e), int).reshape(-1, 2)


def boundary_edges(polys):
    d = set()
    for p in polys:
        for k in range(len(p)):
            a, b = int(p[k]), int(p[(k + 1) % len(p)])
            if a != b:
                d.add((a, b))
    return [(a, b) for (a, b) in d if (b, a) not in d]


def taubin(V, E, w, it, lam=0.5, mu=-0.53):
    """Volume-preserving smoothing (Taubin lambda|mu) over the mesh graph; w = per-vertex weight (0 = fixed)."""
    n = len(V)
    degr = np.bincount(E.ravel(), minlength=n)
    deg = np.maximum(degr, 1).astype(float)
    w = np.asarray(w, float) * (degr > 0)
    V = np.array(V, float)
    for _ in range(it):
        for k in (lam, mu):
            acc = np.empty_like(V)
            for c in range(3):
                acc[:, c] = np.bincount(E[:, 0], V[E[:, 1], c], n) + np.bincount(E[:, 1], V[E[:, 0], c], n)
            V += (k * w)[:, None] * (acc / deg[:, None] - V)
    return V


def pnormals(V, P):
    N = np.zeros_like(V)
    for p in P:
        idx = [int(i) for i in p]
        pts = V[idx]
        N[idx] += np.cross(pts, np.roll(pts, -1, 0)).sum(0)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def curvature(V, E, mask):
    """Mean |curvature| (1/m) over the masked vertices: 2 |umbrella Laplacian| / h^2, h = mean edge length at the vertex."""
    n = len(V)
    deg = np.maximum(np.bincount(E.ravel(), minlength=n), 1).astype(float)
    acc, hs = np.zeros_like(V), np.zeros(n)
    ln = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
    for c in range(3):
        acc[:, c] = np.bincount(E[:, 0], V[E[:, 1], c], n) + np.bincount(E[:, 1], V[E[:, 0], c], n)
    hs = (np.bincount(E[:, 0], ln, n) + np.bincount(E[:, 1], ln, n)) / deg
    lap = np.linalg.norm(acc / deg[:, None] - V, axis=1)
    k = 2 * lap / np.maximum(hs, 1e-6) ** 2
    return float(k[mask].mean())


def dedupe(q):
    return tuple(dict.fromkeys(int(i) for i in q))


def mk(name, V, Q, hex_, noline=False):
    F = [d for d in (dedupe(q) for q in Q) if len(d) >= 3]
    o = B.mk_obj(name, V, F, "cloth", (0.5, 0.5, 0.5))
    o["cs_ovr"] = '{"colour": "%s"}' % hex_
    if noline:
        o["cs_noline"] = True
    return o


# ------------------------------------------------------------------ lofting
class Mesh:
    """Rings of vertices bridged by quads (apex ring = one repeated index). Quads are oriented away from the ring centres in finish()."""

    def __init__(self, base=0):
        self.V, self.Q, self.R, self.n = [], [], [], base

    def ring(self, pts):
        pts = np.asarray(pts, float).reshape(-1, 3)
        idx = np.arange(self.n, self.n + len(pts))
        self.V.append(pts)
        self.n += len(pts)
        return idx

    def apex(self, p, n):
        self.V.append(np.asarray(p, float).reshape(1, 3))
        self.n += 1
        return np.full(n, self.n - 1)

    def bridge(self, ia, ib, ca):
        n = len(ia)
        for k in range(n):
            self.Q.append((ia[k], ia[(k + 1) % n], ib[(k + 1) % n], ib[k]))
            self.R.append(ca)

    def verts(self):
        return np.vstack(self.V) if self.V else np.zeros((0, 3))

    def finish(self, Vbase=None):
        Va = self.verts() if Vbase is None else np.vstack([Vbase, self.verts()])
        Qa = np.array(self.Q)
        P = Va[Qa]
        nrm = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1])
        s = np.einsum("ij,ij->i", nrm, P.mean(1) - np.array(self.R)).sum()
        return self.verts(), (self.Q if s >= 0 else [q[::-1] for q in self.Q])


def sq_ring(c, u, v, ru, rv, n=14, p=2.0):
    t = 2 * np.pi * np.arange(n) / n
    ct, st = np.cos(t), np.sin(t)
    e = 2.0 / p
    return c + (np.sign(ct) * np.abs(ct) ** e * ru)[:, None] * u + (np.sign(st) * np.abs(st) ** e * rv)[:, None] * v


def unit(a):
    return a / max(np.linalg.norm(a), 1e-12)


def tube(M, pts, ru, rv=None, up=(0, 0, 1.0), n=12, p=2.0, ushift=None):
    """Tube along the polyline pts with elliptical (superelliptical) sections ru x rv; radius ~0 at an end closes it with an apex."""
    pts = np.asarray(pts, float)
    rv = ru if rv is None else rv
    up = np.asarray(up, float)
    prev = None
    for i, c in enumerate(pts):
        t = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])
        u = np.cross(t, up)
        if np.linalg.norm(u) < 1e-6:
            u = np.cross(t, np.array([1.0, 0, 0]))
        u = unit(u)
        v = unit(np.cross(t, u))
        if ru[i] < 1e-4 and rv[i] < 1e-4:
            cur = M.apex(c, n)
        else:
            cur = M.ring(sq_ring(c, u, v, ru[i], rv[i], n, p))
        if prev is not None and not (prev[0][0] == prev[0][-1] and cur[0] == cur[-1]):
            M.bridge(prev[0], cur, prev[1])
        prev = (cur, c)


def ellipsoid(M, c, axis, L, R, R2=None, nst=9, n=12):
    """Ellipsoid of half-length L along `axis`, radii R (and R2 in the other cross direction)."""
    axis = unit(np.asarray(axis, float))
    s = np.linspace(-1, 1, nst)
    r = np.sqrt(np.clip(1 - s * s, 0, 1))
    pts = np.asarray(c, float) + axis[None] * (s * L)[:, None]
    tube(M, pts, R * r, (R if R2 is None else R2) * r, up=(0, 0, 1.0) if abs(axis[2]) < 0.9 else (0, 1.0, 0), n=n)


def solidify(V, P, N, thick, tw=None, nseg=4):
    """Surface (outer: vertices V, polys P, unit normals N) -> closed thin solid. The open borders are ROLLED (a half-round of radius thick/2 with nseg segments joins the outer layer
    to the inner one tangentially): no sharp creases anywhere, so freestyle draws one clean outline instead of ragged short strokes along hems and collars.
    tw (per-vertex thickness weight, 0 on the border) = alternative knife edge, unused by the clothes."""
    n = len(V)
    if tw is not None:
        inner = np.where(tw > 1e-6, np.arange(n) + n, np.arange(n))
        return np.vstack([V, V - N * (thick * tw)[:, None]]), [tuple(p) for p in P] + [tuple(int(inner[i]) for i in p[::-1]) for p in P]
    be = boundary_edges(P)
    bset = {v for e in be for v in e}
    acc = {v: np.zeros(3) for v in bset}
    for p in P:
        if any(v in bset for v in p):
            cen = V[list(p)].mean(0)
            for v in p:
                if v in bset:
                    acc[v] += cen - V[v]
    ring = {}
    extra = []
    for v in sorted(bset):
        m = acc[v] - N[v] * (acc[v] @ N[v])
        m = m / max(np.linalg.norm(m), 1e-9)
        cc = V[v] - N[v] * (thick / 2)
        idx = [v]
        for k in range(1, nseg):
            th_ = math.pi * k / nseg
            extra.append(cc + N[v] * (thick / 2) * math.cos(th_) - m * (thick / 2) * math.sin(th_))
            idx.append(n * 2 + len(extra) - 1)
        idx.append(v + n)
        ring[v] = idx
    V2 = np.vstack([V, V - N * thick] + ([np.array(extra)] if extra else []))
    P2 = [tuple(p) for p in P] + [tuple(i + n for i in p[::-1]) for p in P]
    for a, b in be:
        for k in range(nseg):
            P2.append((ring[a][k], ring[a][k + 1], ring[b][k + 1], ring[b][k]))
    return V2, P2


def border_weight(P, n, tp):
    """Graph distance (in edges) from the open border of polys P, divided by tp and clipped to 0..1."""
    E = uedges(P)
    hop = np.full(n, 99.0)
    for a, b in boundary_edges(P):
        hop[a] = hop[b] = 0.0
    for _ in range(int(math.ceil(tp)) + 1):
        m = np.full(n, 99.0)
        np.minimum.at(m, E[:, 0], hop[E[:, 1]] + 1)
        np.minimum.at(m, E[:, 1], hop[E[:, 0]] + 1)
        hop = np.minimum(hop, m)
    return np.clip(hop / tp, 0, 1)


# ------------------------------------------------------------------ clothes: shells of the body surface
def shell(V, F, N, f, off, name, hex_, thick=0.007, taper=1.0, smooth=10, noline=False, tp=3.0):
    """Part of the surface where the field f < 0, cut exactly along f = 0 (polygons clipped on their edges -> clean hems / necklines), pushed out along the normals by `off`
    (scalar or per-vertex array), smoothed (Taubin, border fixed) and given a real thickness (closed solid, so freestyle draws a rim instead of dashed border lines).
    Returns (object, dict(V, P, N)) - the dict is the OUTER surface, so another shell (stripes) can be cut from this one."""
    n0 = len(V)
    f = np.asarray(f, float)
    off = np.full(n0, float(off)) if np.isscalar(off) else np.asarray(off, float)
    ins = f < 0
    newV, newN, newO, ekey, polys = [], [], [], {}, []

    def ev(a, b):
        k = (a, b) if a < b else (b, a)
        if k not in ekey:
            t = f[k[0]] / (f[k[0]] - f[k[1]])
            ekey[k] = n0 + len(newV)
            newV.append(V[k[0]] + t * (V[k[1]] - V[k[0]]))
            newN.append(N[k[0]] * (1 - t) + N[k[1]] * t)
            newO.append((off[k[0]] * (1 - t) + off[k[1]] * t) * taper)
        return ekey[k]
    for q in F:
        q = [int(i) for i in q]
        c = sum(bool(ins[v]) for v in q)
        if c == 0:
            continue
        if c == len(q):
            polys.append(dedupe(q))
            continue
        p, m = [], len(q)
        for k in range(m):
            a_, b_ = q[k], q[(k + 1) % m]
            if ins[a_]:
                p.append(a_)
            if ins[a_] != ins[b_]:
                p.append(ev(a_, b_))
        p = [x for i, x in enumerate(p) if x != p[i - 1]]
        if len(p) >= 3:
            polys.append(tuple(p))
    if not polys:
        print("BODY shell empty", name)
        return None, None
    AV = np.vstack([V, np.array(newV).reshape(-1, 3)])
    AN = np.vstack([N, np.array(newN).reshape(-1, 3)])
    AN = AN / np.maximum(np.linalg.norm(AN, axis=1, keepdims=True), 1e-9)
    AO = np.concatenate([off, newO])
    used = np.array(sorted({v for p in polys for v in p}))
    rm = -np.ones(len(AV), int)
    rm[used] = np.arange(len(used))
    P = [tuple(int(rm[v]) for v in p) for p in polys]
    Vo = AV[used] + AN[used] * AO[used, None]
    E = uedges(P)
    w = np.ones(len(Vo))
    for a, b in boundary_edges(P):
        w[a] = w[b] = 0.0
    if smooth:
        Vo = taubin(Vo, E, w, smooth)
    No = pnormals(Vo, P)
    V2, P2 = solidify(Vo, P, No, thick)
    return mk(name, V2, P2, hex_, noline), dict(V=Vo, P=P, N=No)


def torus(c, rx, ry, r, nu=40, nv=10):
    """Closed ring (collar) around an elliptical neck: centre c, half-axes rx, ry of the loop, minor radius r. Closed in both directions -> no open border, no ragged edge strokes."""
    M = Mesh()
    rings = []
    for i in range(nu):
        a = 2 * np.pi * i / nu
        p = np.asarray(c, float) + np.array([rx * math.cos(a), ry * math.sin(a), 0.0])
        e = unit(np.array([math.cos(a) / rx, math.sin(a) / ry, 0.0]))
        b = 2 * np.pi * np.arange(nv) / nv
        rings.append((M.ring(p[None] + e[None] * (r * np.cos(b))[:, None] + np.array([0, 0, 1.0])[None] * (r * 0.9 * np.sin(b))[:, None]), p))
    for i in range(nu):
        M.bridge(rings[i][0], rings[(i + 1) % nu][0], rings[i][1])
    return M.finish()


# ------------------------------------------------------------------ hands: soft mitten + separate thumb, welded to the open wrist ring of the body
def hand_frame(a, sgn, pref, back=None):
    a = unit(a)
    w = pref - a * (pref @ a)
    if np.linalg.norm(w) < 1e-6:
        w = np.array([0.0, -1.0, 0.0]) - a * (a[1] * -1.0)
    w = unit(w)
    t = unit(np.cross(w, a))
    if abs(t[0]) < 1e-3:
        t = t if t[2] >= 0 else -t                                   # horizontal forearm, thumb inward: back of the hand up
    elif t @ np.array([sgn, 0.0, 0.0]) < 0:
        t = -t
    if back is not None and t @ np.asarray(back, float) < 0:         # e.g. palm down on a table: the back of the hand looks up
        t = -t
    return a, t, w


def mitten(ring_pts, a, t, w, Lh, fw, ft, thumb, curl=0.10):
    """Independent smooth mitten (regular 22-vertex sections, so no ragged crease lines): its base starts inside the forearm, the palm widens (fw, ft), the end is rounded off;
    the thumb is a short tapered tube on the w side. Sizes come from the open wrist ring of the arm. Returns (V, Q)."""
    M = Mesh()
    c = ring_pts.mean(0)
    rt, rw = np.abs((ring_pts - c) @ t).max(), np.abs((ring_pts - c) @ w).max()
    ss = np.array([-0.24, -0.10, 0.0, 0.10, 0.22, 0.38, 0.54, 0.70, 0.84, 0.94, 1.0])

    def prof(s, f):
        cap = math.sqrt(max(1 - ((s - 0.54) / 0.46) ** 2, 0.0)) if s > 0.54 else 1.0
        return (0.92 + 0.08 * float(S(-0.10, 0.0, s))) * (1 + (f - 1) * float(S(0.0, 0.36, s))) * cap
    pts = np.array([c + a * (s * Lh) - t * (curl * Lh * max(s, 0.0) ** 2) for s in ss])
    tube(M, pts, np.array([rt * prof(s, ft) for s in ss]), np.array([rw * prof(s, fw) for s in ss]), up=tuple(w), n=22, p=2.0)
    base = c + a * (0.20 * Lh) + w * (rw * fw * 0.55) - t * (0.10 * rw)
    d = unit(a * 0.78 + w * 0.50 - t * 0.12)
    k = np.linspace(0, 1, 7)
    rad = 0.34 * rw * fw * np.array([1.0, 1.0, 0.97, 0.9, 0.78, 0.55, 0.0])
    tube(M, base[None] + d[None] * (k * thumb * Lh)[:, None], rad, rad * 0.9, up=tuple(t), n=14)
    return M.finish()



def hand_weld(Fin, rg, c, a, t, w, base, Lh, pw, pt, thumb, curl=0.10, fist=False):
    """Round-3 hand: the wrist ring itself (indices rg into Fin, sorted by angle) is lofted into a flat mitten -> ONE closed skin surface with the arm (no second object, so no black
    'bracelet' where a separate mitten used to poke out of the forearm). pw / pt = half width (along w) / half thickness (along t) of the palm as fractions of Lh.
    Returns (new vertices, quads indexed from `base`, (thumb + finger bump vertices, quads) as a separate small skin object)."""
    P0 = Fin[rg]
    x0, y0 = (P0 - c) @ t, (P0 - c) @ w
    rt, rw = np.abs(x0).max(), np.abs(y0).max()
    FT, FW = max(pt * Lh / rt, 1.0), max(pw * Lh / rw, 1.0)
    ss = np.array([0.0, 0.07, 0.17, 0.30, 0.45, 0.60, 0.74, 0.86, 0.94, 0.985])

    def cap(s):
        return math.sqrt(max(1 - ((s - 0.62) / 0.38) ** 2, 0.0)) if s > 0.62 else 1.0

    def fct(s):
        g = float(S(0.05, 0.40, s))
        return (1 + (FT - 1) * g) * cap(s), (1 + (FW - 1) * g) * cap(s)
    n = len(rg)
    rings, new = [np.arange(n)], []                                   # local indices: 0..n-1 = the wrist ring, then the new rings
    for k, s in enumerate(ss[1:], 1):
        ft, fw = fct(s)
        cen = c + a * (s * Lh) - t * (curl * Lh * s * s)
        new.append(cen[None] + np.outer(x0 * ft, t) + np.outer(y0 * fw, w))
        rings.append(np.arange(k * n, (k + 1) * n))
    apex = c + a * Lh - t * (curl * Lh)
    ia = len(ss) * n
    new.append(apex[None])
    Vn = np.vstack(new)
    Q = []
    for r0, r1 in zip(rings[:-1], rings[1:]):
        Q += [(r0[k], r0[(k + 1) % n], r1[(k + 1) % n], r1[k]) for k in range(n)]
    r0 = rings[-1]
    Q += [(r0[k], r0[(k + 1) % n], ia, ia) for k in range(n)]
    P = np.vstack([P0, Vn])[np.array(Q)]
    fn = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1])               # orientation: outward from the hand axis (same winding as the body)
    ax = c + np.outer((P.mean(1) - c) @ a, a)
    if np.einsum("ij,ij->i", fn, P.mean(1) - ax).sum() < 0:
        Q = [q[::-1] for q in Q]
    gi = lambda i: int(rg[i]) if i < n else base + i - n  # noqa: E731
    Q = [tuple(gi(i) for i in q) for q in Q]
    M = Mesh()
    hw = pw * Lh
    rad_t = 0.115 * Lh * np.array([0.0, 1.0, 1.0, 0.96, 0.88, 0.74, 0.5, 0.0])      # closed at the root too (an open root ring poked out of the palm = black ring)
    sb = 0.30 if not fist else 0.24
    tb = c + a * (sb * Lh) + w * (hw * 0.66) - t * (0.05 * pt * Lh)
    d = unit(a * 0.62 + w * 0.78 - t * 0.14) if not fist else unit(a * 0.50 + w * 0.78 - t * 0.35)
    kk = np.linspace(0, 1, 8)
    tube(M, tb[None] + d[None] * (kk * thumb * Lh)[:, None], rad_t, rad_t * 0.92, up=tuple(t), n=14)
    if fist:                                                          # four finger ends stacked along w at the curled tip (the grip around the handle bar)
        for i in range(4):
            u = -0.72 + 0.48 * i
            cf = c + a * (0.80 * Lh) - t * (curl * Lh * 0.62 + 0.20 * pt * Lh) + w * (hw * u)
            ellipsoid(M, cf, a, 0.20 * Lh, 0.28 * hw, 0.62 * pt * Lh, 7, 10)
    return Vn, Q, M.finish()


# ------------------------------------------------------------------ shoes
def shoe(ca, r_a, sgn, sh, H):
    """One shoe around the ankle ring centre ca (the open end of the leg ends inside it). Returns (upper V, Q), (sole V, Q)."""
    L = sh["L"] * H
    Wd = max(sh["W"] * L, 3.5 * r_a)
    ts = sh["ts"] * H
    phi = math.radians(sh.get("out", 9.0))
    f = np.array([sgn * math.sin(phi), -math.cos(phi), 0.0])
    zc = max(ca[2], 0.04)
    hb = sh.get("heel", 0.30) * L
    top_a = zc + 0.022 * H / 0.25 + sh.get("shaft", 0.0) * H
    taus = np.concatenate([[0.0], np.linspace(0.04, 0.96, 12), [1.0]])
    o = np.array([ca[0], ca[1], 0.0])

    def cap(t):
        a = math.sqrt(max(1 - ((0.13 - t) / 0.13) ** 2, 0)) if t < 0.13 else 1.0
        b = math.sqrt(max(1 - ((t - 0.78) / 0.22) ** 2, 0)) if t > 0.78 else 1.0
        return a * b
    cp = np.array([cap(t) for t in taus])
    wd = 0.5 * Wd * (0.66 + 0.34 * S(0.05, 0.62, taus)) * cp
    fr = np.interp(taus, [0, 0.12, 0.30, 0.5, 0.72, 0.9, 1.0], sh.get("prof", [0.66, 0.9, 1.0, 0.8, 0.6, 0.5, 0.45]))
    top = ts + (top_a - ts) * fr
    hh = np.maximum(0.5 * (top - ts), 0.002) * cp ** 0.7
    cen = o[None] + f[None] * (taus * L - hb)[:, None] + np.array([0, 0, 1.0])[None] * (ts + hh)[:, None]
    up = np.array([0, 0, 1.0])
    Mu = Mesh()
    tube(Mu, cen, wd, hh, up=tuple(up), n=16, p=2.6)
    Ms = Mesh()
    cs = o[None] + f[None] * (taus * L - hb)[:, None] + np.array([0, 0, 0.5 * ts])[None]
    tube(Ms, cs, wd * 1.05 + 0.002 * cp, np.full(len(taus), 0.5 * ts) * np.where(cp > 0.02, 1.0, 0.0), up=tuple(up), n=16, p=4.0)
    extra = []
    if sh.get("sneaker"):                                                  # round 3: white rubber toe cap + lacing, so that a sneaker does not read as a slipper
        k_ = H / 0.235
        zc_ = lambda tau: ts + float(np.interp(tau, taus, hh))  # noqa: E731     centre height of the upper at tau
        Mt = Mesh()
        t0 = 0.85
        ellipsoid(Mt, o + f * (t0 * L - hb) + up * zc_(t0), f, 0.17 * L, float(np.interp(t0, taus, wd)) * 1.05, float(np.interp(t0, taus, hh)) * 1.10, 9, 14)
        extra.append(("toecaps",) + Mt.finish())
        perp = np.array([-f[1], f[0], 0.0])
        Ml = Mesh()
        tl = np.linspace(0.20, 0.64, 9)
        pl = np.array([o + f * (t * L - hb) + up * (ts + 2 * float(np.interp(t, taus, hh)) + 0.003) for t in tl])
        rl = np.full(len(tl), 0.0055 * k_)
        rl[0] = rl[-1] = 0.0
        tube(Ml, pl, rl, up=tuple(perp), n=8)
        for tb in (0.27, 0.37, 0.47, 0.57):
            uu = np.linspace(-0.62, 0.62, 9)
            wdb, hhb = float(np.interp(tb, taus, wd)), float(np.interp(tb, taus, hh))
            pb = np.array([o + f * (tb * L - hb) + perp * (u_ * wdb) + up * (ts + hhb + hhb * (1 - abs(u_) ** 2.6) ** (1 / 2.6) + 0.003) for u_ in uu])
            rb = np.full(len(uu), 0.0045 * k_)
            rb[0] = rb[-1] = 0.0
            tube(Ml, pb, rb, up=tuple(f), n=8)
        extra.append(("laces",) + Ml.finish())
    return Mu.finish(), Ms.finish(), extra


# ------------------------------------------------------------------ skirt (open loft waist -> hem)
def skirt_surface(c, rx, ry, zs, ph=0.0, n=32):
    """Rings at heights zs (top -> hem) with half-axes rx[k], ry[k] around the centre c (x, y); returns (V, quads) oriented outwards."""
    M = Mesh()
    prev = None
    for k, z in enumerate(zs):
        t = 2 * np.pi * np.arange(n) / n + ph
        ring = np.stack([c[0] + rx[k] * np.cos(t), c[1] + ry[k] * np.sin(t), np.full(n, z) + (0.012 * np.cos(5 * t) if k == len(zs) - 1 else 0.0)], 1)
        cur = M.ring(ring)
        if prev is not None:
            M.bridge(prev[0], cur, prev[1])
        prev = (cur, np.array([c[0], c[1], z]))
    return M.finish()


# ------------------------------------------------------------------ props
def basket(c, rb, hb, col, hcol, bun_cols):
    """Open basket with arched handle and three buns; centre c = rim centre. Returns [(name, V, Q, hex)]."""
    M = Mesh()
    zs = np.linspace(-hb, 0.0, 6)
    cb = c + np.array([0, 0, -hb])
    prev = (M.apex(cb, 20), cb)
    for z in zs:
        r = rb * (0.62 + 0.38 * (1 + z / hb) ** 0.8)
        cur = M.ring(sq_ring(c + np.array([0, 0, z]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), r, r * 0.92, 20, 2.0))
        M.bridge(prev[0], cur, prev[1])
        prev = (cur, c + np.array([0, 0, z]))
    Vb, Qb = M.finish()
    Vo = Vb
    Po = [dedupe(q) for q in Qb]
    No = pnormals(Vo, Po)
    Vs, Ps = solidify(Vo, Po, No, 0.008)
    out = [("basket", Vs, Ps, col)]
    Mh = Mesh()
    th = np.linspace(0, math.pi, 11)
    path = np.array([c + np.array([rb * 0.97 * math.cos(a), 0.0, rb * 1.05 * math.sin(a)]) for a in th])
    rr = np.full(len(th), 0.011)
    rr[0] = rr[-1] = 0.0
    tube(Mh, path, rr, up=(0, 1.0, 0), n=8)
    Vh, Qh = Mh.finish()
    out.append(("basket_handle", Vh, Qh, hcol))
    for i, bc in enumerate(bun_cols):
        a = 2 * math.pi * i / len(bun_cols) + 0.5
        Mb = Mesh()
        ellipsoid(Mb, c + np.array([0.46 * rb * math.cos(a), 0.40 * rb * math.sin(a), 0.07 * rb]), (0, 0, 1.0), 0.34 * rb, 0.40 * rb, 0.40 * rb, 8, 10)
        Vb2, Qb2 = Mb.finish()
        out.append(("bun%d" % i, Vb2, Qb2, bc))
    return out


def teapot(c, fwd, R, col, lid_col):
    """Teapot with its centre at c, spout towards fwd (horizontal unit vector), handle behind. Returns [(name, V, Q, hex)]."""
    fwd = unit(np.array([fwd[0], fwd[1], 0.0]))
    z = np.array([0, 0, 1.0])
    out = []
    M = Mesh()
    ellipsoid(M, c, z, 0.78 * R, R, R, 9, 14)
    V, Q = M.finish()
    out.append(("pot", V, Q, col))
    M = Mesh()
    ellipsoid(M, c + z * 0.74 * R, z, 0.22 * R, 0.52 * R, 0.52 * R, 5, 12)
    ellipsoid(M, c + z * 0.98 * R, z, 0.14 * R, 0.17 * R, 0.17 * R, 5, 8)
    V, Q = M.finish()
    out.append(("pot_lid", V, Q, lid_col))
    M = Mesh()
    ks = np.linspace(0, 1, 7)
    p0, p1, pm = c + fwd * 0.72 * R - z * 0.18 * R, c + fwd * 1.72 * R + z * 0.55 * R, c + fwd * 1.25 * R + z * 0.05 * R
    path = np.array([(1 - k) ** 2 * p0 + 2 * (1 - k) * k * pm + k * k * p1 for k in ks])
    rad = R * np.array([0.30, 0.27, 0.24, 0.21, 0.18, 0.16, 0.0])
    tube(M, path, rad, up=tuple(np.cross(fwd, z)), n=10)
    V, Q = M.finish()
    out.append(("pot_spout", V, Q, col))
    M = Mesh()
    hp = [(0.68, 0.46), (0.95, 0.72), (1.22, 0.78), (1.38, 0.64), (1.42, 0.42), (1.42, 0.15), (1.42, -0.15), (1.42, -0.40), (1.38, -0.62), (1.20, -0.74), (0.95, -0.66), (0.72, -0.38)]   # (behind centre, height) in R: big D with a straight grip bar
    path = np.array([c - fwd * (u_ * R) + z * (v_ * R + 0.06 * R) for u_, v_ in hp])
    rad = np.full(len(hp), 0.10 * R)
    rad[0] = rad[-1] = 0.0
    tube(M, path, rad, up=tuple(np.cross(fwd, z)), n=8)
    V, Q = M.finish()
    out.append(("pot_handle", V, Q, col))
    return out
