"""v7 heads - parts built as clump masses / tubes: lid margin + lash line, brows, hair (grandpa tufts, neighbour curls, kid locks), beard, moustache, glasses, hoops.
All functions work in the final head space (chin 0, crown 1) and use Surf (BVH of the finished head) to stay on the skin."""
import math

import numpy as np

from v7_common import Pack, mesh_obj, set_colors, sstep, tube


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def bez(p0, q, p1, n):
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * q + t ** 2 * p1


def helix(path, rho, turns, phi0, ref=(0, 0, 1.0)):
    T = unit_rows(np.gradient(path, axis=0))
    N1 = unit_rows(np.cross(T, np.array(ref)))
    N2 = np.cross(T, N1)
    t = np.linspace(0, 1, len(path))
    ph = phi0 + 2 * np.pi * turns * t
    return path + rho[:, None] * (np.cos(ph)[:, None] * N1 + np.sin(ph)[:, None] * N2)


def unit_rows(a):
    return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-12)


# ------------------------------------------------------------------ eyes: lid margin, lash line
def lid_margin(Vh, ce, R):
    d = Vh - ce
    r = np.linalg.norm(d, axis=1)
    idx = np.where((r > 0.96 * R) & (r < 1.22 * R) & (d[:, 1] < -0.15 * R))[0]
    if len(idx) < 8:
        return None
    dd = d[idx]
    th = np.arccos(np.clip(-dd[:, 1] / r[idx], -1, 1))
    phi = np.arctan2(dd[:, 2], dd[:, 0])
    bins = np.linspace(-np.pi, np.pi, 49)
    ring = []
    for a, b in zip(bins[:-1], bins[1:]):
        s = (phi >= a) & (phi < b)
        if s.any():
            ring.append(Vh[idx[s][np.argmin(th[s])]])
    return np.array(ring)


def smooth_pts(P, it=3):
    P = P.copy()
    for _ in range(it):
        P[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
    return P


def resample(P, n):
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, P[:, i]) for i in range(3)], 1)


def upper_arc(ring, ce, R, side):
    up = ring[ring[:, 2] > ce[2] - 0.12 * R]
    up = up[np.argsort(up[:, 0] * side)]          # inner -> outer
    return up


def lash_line(Pk, up, ce, R, side, K):
    """Dark upper lash line (tapered tube on the lid margin) + optional wing and individual lashes."""
    arc = resample(smooth_pts(up, 3), 26)
    out = unit_rows(arc - ce)
    arc = arc + out * K["lash_off"] + np.array([0, -0.0025, 0.0])
    n = len(arc)
    wing = K.get("wing", 0.0)
    if wing > 0:                                     # flick at the outer corner
        e = arc[-1]
        d = unit(np.array([side * 1.0, -0.15, 0.55]))
        extra = np.array([e + d * wing * k for k in (0.4, 0.8, 1.0)])
        arc = np.vstack([arc, extra])
    t = np.linspace(0, 1, len(arc))
    rad = K["lash_r"] * (0.45 + 0.85 * np.sin(np.pi * np.clip(t * 0.9 + 0.08, 0, 1)) ** 0.7)
    rad[-1] *= 0.5
    Pk.add(arc, rad, 8, 0.5, 0, cap_tip=0.6)
    # individual lashes on the outer 60 %
    rng = np.random.default_rng(int(abs(ce[0]) * 1000) + 3)
    for k in range(K.get("n_lash", 0)):
        u = rng.uniform(0.35, 0.98)
        i = int(u * (n - 1))
        p = arc[i]
        o = unit(p - ce) * 0.8 + np.array([side * 0.45 * u, -0.35, 0.0])
        o = unit(o)
        L = K["lash_len"] * rng.uniform(0.7, 1.15) * (0.6 + 0.6 * u)
        q = p + o * L * 0.5 + np.array([0, 0, L * 0.25])
        e = p + o * L + np.array([side * L * 0.15, 0, L * 0.45])
        path = bez(p, q, e, 5)
        Pk.add(path, K["lash_r"] * 0.5 * np.linspace(1, 0.3, 5), 5, 0.5, 0, cap_tip=0.8)


# ------------------------------------------------------------------ brows
def brows(surf, ec, K, seed=5):
    P = Pack()
    rng = np.random.default_rng(seed)
    for side in (1, -1):
        ex, ey, ez = ec[0] * side, ec[1], ec[2]
        for _ in range(K["n"]):
            u = rng.uniform(0, 1)
            v = rng.uniform(-1, 1)
            x0 = ex + side * (K["x0"] + u * (K["x1"] - K["x0"]))
            arch = K["arch"] * (1 - ((u - K["peak"]) / 0.62) ** 2)
            w0 = ez + K["w0"] + arch + v * K["thick"] * 0.5 * (1 - 0.35 * u)
            L = K["L"] * rng.uniform(0.75, 1.2)
            sl = K["slope"] * (1 if u < K["peak"] else -1)
            pts, rad = [], []
            for s in np.linspace(0, 1, 6):
                xs = x0 + side * L * s * (1 - 0.15 * s)
                ws = w0 + (sl * 0.25 + K["lift"]) * L * s - K["droop"] * s * s * (0.4 + 0.6 * u)
                p, n = surf.front(xs, ws)
                if p is None:
                    break
                r = K["r0"] * (1 - 0.65 * s) * rng.uniform(0.9, 1.1)
                pts.append(p + n * (K["clear"] + 0.3 * r) + np.array([0, -K["fwd"] * (1 - s), 0]))
                rad.append(r)
            if len(pts) >= 4:
                P.add(np.array(pts), np.array(rad), 6, rng.uniform(), 0, cap_tip=1.0)
    return P


# ------------------------------------------------------------------ hair
def snap_flow(surf, p0, n0, f0, L, n=9, clear=0.02, droop=0.0, curl=0.0):
    """Strand lying on the head: step along the tangent f0, snap back to the skull from the head centre, clearance along the normal."""
    pts, p, f = [], p0.copy(), f0.copy()
    for i in range(n):
        t = i / (n - 1)
        h, nn = surf.ray(surf.c, p - surf.c)
        if h is None:
            h, nn = p, n0
        c = clear * (0.5 + 1.1 * np.sin(np.pi * min(t * 1.15, 1))) + 0.01
        pts.append(h + nn * c)
        f = unit(f + np.array([0, 0, -droop]) * (0.4 + t) + np.cross(nn, f) * curl * (t - 0.3))
        f = unit(f - nn * (f @ nn) * 0.9)
        p = h + f * L / (n - 1)
    return np.array(pts)


def hair_kid(surf, ec, rng, n_lock=92):
    P = Pack()
    crown = np.array([0.10, 0.05, 0.99])
    k = 0
    tries = 0
    while k < n_lock and tries < 4000:
        tries += 1
        az, el = rng.uniform(-180, 180), rng.uniform(8, 86)
        h, n = surf.polar(az, el, surf.c)
        if h is None:
            continue
        a = math.degrees(math.atan2(h[0] - surf.c[0], -(h[1] - surf.c[1])))
        hl = 0.80 - 0.46 * sstep(35, 150, abs(a))
        if h[2] < hl + rng.uniform(-0.02, 0.05) or h[2] > 1.01:
            continue
        f = h - crown
        f -= n * (f @ n)
        f = unit(f + np.cross(n, unit(f)) * 0.55)          # cowlick swirl
        f = unit(f + np.array([0, 0, -1.0]) * 0.8 * sstep(0.55, 0.95, 1 - h[2]) + np.array([0, 0, -0.5]))
        L = rng.uniform(0.13, 0.26) * (1.0 + 0.4 * (h[2] > 0.9))
        path = snap_flow(surf, h, n, f, L, 9, clear=rng.uniform(0.018, 0.04), droop=0.5, curl=rng.uniform(-1.2, 1.2))
        rad = rng.uniform(0.065, 0.095) * np.linspace(1, 0.4, len(path)) ** 0.8
        P.add(path, rad, 7, rng.uniform(), 0, cap_tip=1.6)
        k += 1
    # fringe: locks from the hairline combed over the forehead, swept to the character's right (-x)
    for i in range(9):
        x = rng.uniform(-0.22, 0.26)
        h, n = surf.front(x, 0.84 - 0.02 * abs(x) / 0.2 + rng.uniform(-0.01, 0.03))
        if h is None:
            continue
        f = unit(np.array([-0.55 + x * 0.6, -0.25, -0.75]))
        path = snap_flow(surf, h + n * 0.02, n, f, rng.uniform(0.10, 0.15), 8, clear=0.03, droop=0.25, curl=1.0)
        rad = rng.uniform(0.06, 0.08) * np.linspace(1, 0.35, len(path))
        P.add(path, rad, 7, rng.uniform(), 0, cap_tip=1.8)
    return P


def hair_curls(surf, rng, puff_c, puff_r, n_root=420, n_puff=520, hl_front=0.84, hl_back=0.40, ps=(1.0, 1.0, 1.0), fine=1.0, temple=0.0):
    P = Pack()
    ps = np.array(ps, float)
    k, tries = 0, 0
    while k < n_root and tries < 6000:
        tries += 1
        az, el = rng.uniform(-180, 180), rng.uniform(-12, 88)
        h, n = surf.polar(az, el, surf.c)
        if h is None:
            continue
        a = math.degrees(math.atan2(h[0] - surf.c[0], -(h[1] - surf.c[1])))
        hl = hl_front - (hl_front - hl_back) * sstep(35, 150, abs(a)) - temple * np.exp(-0.5 * ((abs(a) - 62) / 24) ** 2)
        if h[2] < hl:
            continue
        u = unit(h - puff_c + np.array([0, 0.25, 0.15]) * 0)
        e = puff_c + unit(u + rng.normal(0, 0.45, 3)) * puff_r * rng.uniform(0.75, 1.0) * ps
        q = h + n * 0.14 + np.array([0, 0.03, 0.05])
        path = bez(h - n * 0.01, q, e, 14)
        rho = fine * 0.022 * np.sin(np.pi * np.linspace(0, 1, 14)) ** 0.5 + 0.004
        path = helix(path, rho * rng.uniform(0.8, 1.4), rng.uniform(1.5, 2.6), rng.uniform(0, 6.28))
        rad = fine * rng.uniform(0.026, 0.036) * np.linspace(1, 0.55, len(path))
        P.add(path, rad, 6, rng.uniform(), 0, cap_tip=1.2)
        k += 1
    for _ in range(n_puff):                                       # outer layer of the puff
        u = unit(rng.normal(0, 1, 3) + np.array([0, 0.15, 0.25]))
        p0 = puff_c + u * puff_r * rng.uniform(0.55, 0.85) * ps
        e = puff_c + u * puff_r * rng.uniform(0.98, 1.16) * ps
        q = (p0 + e) / 2 + unit(rng.normal(0, 1, 3)) * 0.05
        path = bez(p0, q, e, 11)
        rho = fine * 0.02 * np.sin(np.pi * np.linspace(0, 1, 11)) ** 0.5 + 0.004
        path = helix(path, rho, rng.uniform(1.3, 2.4), rng.uniform(0, 6.28))
        rad = fine * rng.uniform(0.03, 0.042) * np.linspace(1, 0.6, 11)
        P.add(path, rad, 6, rng.uniform(), 0, cap_tip=1.2)
    return P


def tufts(surf, rng, n=46):
    """Grandpa: white side tufts above the ears + fringe round the back."""
    P = Pack()
    k, tries = 0, 0
    while k < n and tries < 3000:
        tries += 1
        side = rng.choice([-1, 1])
        az = side * rng.uniform(62, 150)
        el = rng.uniform(-16, 26)
        h, nrm = surf.polar(az, el, surf.c)
        if h is None:
            continue
        if not (0.34 < h[2] < 0.66 - 0.18 * sstep(100, 150, abs(az))):
            continue
        out = unit(nrm + np.array([0, 0.35, 0.28]) + np.array([side * 0.45, 0, 0]))
        L = rng.uniform(0.06, 0.11)
        e = h + out * L + np.array([0, 0.02, 0.03])
        q = h + nrm * 0.09 + np.array([0, 0.0, 0.05])
        path = bez(h - nrm * 0.01, q, e, 8)
        path[-3:] += np.array([side * 0.015, 0.01, 0.025]) * np.array([[0.3], [0.7], [1.0]])
        rad = rng.uniform(0.05, 0.07) * np.linspace(1, 0.6, 8)
        P.add(path, rad, 7, rng.uniform(), 0, cap_tip=1.3)
        k += 1
    return P


def beard(surf, rng, x_half=0.37, n=150):
    """Full rounded white beard as overlapping fat clumps with blunt tips (cloud mass), with a free window for the smiling mouth."""
    P = Pack()
    c1 = np.array([0.0, -0.05, 0.30])
    k, tries = 0, 0
    while k < n and tries < 9000:
        tries += 1
        az, el = rng.uniform(-112, 112), rng.uniform(-62, 6)
        h, nrm = surf.polar(az, el, c1)
        if h is None:
            continue
        x, w = h[0], h[2]
        if w > 0.34 or w < -0.06:
            continue
        if abs(x) < 0.185 and w > 0.115:                 # mouth + upper lip window
            continue
        if abs(x) > x_half + 0.02:
            continue
        L = rng.uniform(0.09, 0.2) * (1 - 0.45 * abs(x) / x_half) * (1 + 0.9 * (w < 0.12))
        bulge = 0.10 * (1 - abs(x) / (x_half + 0.05))
        e = h + np.array([x * 0.15, -bulge, -L])
        q = h + nrm * 0.13 + np.array([0, 0, -0.04])
        path = bez(h - nrm * 0.015, q, e, 9)
        path[:, 0] += np.sin(np.linspace(0, 3.2, 9) + rng.uniform(0, 6.28)) * 0.012
        rad = rng.uniform(0.075, 0.105) * np.linspace(1, 0.62, 9)
        P.add(path, rad, 8, rng.uniform(), 0, cap_tip=1.0)
        k += 1
    for side in (1, -1):                                  # moustache: fat clumps over the lip, sweeping out and curling up
        for j in range(7):
            s = j / 6
            h, nrm = surf.front(side * (0.012 + 0.02 * s), 0.292 - 0.012 * s)
            if h is None:
                continue
            e = h + np.array([side * (0.17 + 0.03 * s), -0.012, -0.03 - 0.022 * s])
            q = h + np.array([side * 0.08, -0.07, 0.006])
            path = bez(h + nrm * 0.005, q, e, 9)
            path[-3:, 2] += np.array([0.006, 0.014, 0.024])
            rad = (0.036 - 0.006 * s) * np.linspace(1, 0.5, 9)
            P.add(path, rad, 8, rng.uniform(), 0, cap_tip=1.0)
    return P


# ------------------------------------------------------------------ glasses and jewellery
def circle(c, r, plane_y=True, n=56):
    a = np.linspace(0, 2 * np.pi, n)
    return np.stack([c[0] + r * np.cos(a), np.full(n, c[1]), c[2] + r * np.sin(a)], 1)


def glasses(surf, ec, R, ear_top, rl=0.116, rim=0.0065, coll=None):
    P = Pack()
    y_l = ec[1] - 1.05 * R - 0.045
    for side in (1, -1):
        c = np.array([side * ec[0], y_l, ec[2] + 0.004])
        ring = circle(c, rl)
        for i, p in enumerate(ring):                      # never intersect the cheeks / brow ridge
            h, _ = surf.front(p[0], p[2])
            if h is not None and h[1] - 0.012 < p[1] + rim:
                y_l = min(y_l, h[1] - 0.02 - rim)
        P.add(circle(np.array([c[0], y_l, c[2]]), rl), np.full(56, rim), 6, 0.5, 0, cap_tip=0.2)
    for side in (1, -1):
        xin, xout = side * (ec[0] - rl), side * (ec[0] + rl)
        P.add(np.array([[xin * 0.98, y_l, ec[2] + 0.02], [xin * 0.5, y_l + 0.018, ec[2] + 0.04], [0, y_l + 0.02, ec[2] + 0.042]])[::1], np.full(3, rim * 0.9), 6, 0.5, 0, cap_tip=0.3)
        ex, ey, ez = ear_top
        P.add(np.array([[xout, y_l + 0.004, ec[2] + 0.03], [side * (abs(xout) + 0.01), y_l + 0.12, ec[2] + 0.034], [side * (ex * 0.96), ey - 0.02, ez - 0.02]]), np.full(3, rim * 0.85), 6, 0.5, 0, cap_tip=0.4)
    o = P.build("glasses_frame", coll, subsurf=1)
    lenses = []
    for side in (1, -1):
        c = np.array([side * ec[0], y_l, ec[2] + 0.004])
        ring = circle(c, rl * 0.985, n=40)
        V = np.vstack([ring, c])
        F = [(i, (i + 1) % 40, 40) for i in range(40)]
        lenses.append(mesh_obj("lens_%d" % side, V, F, True, coll))
    return o, lenses


def hoops(lobe, r=0.055, tube_r=0.0062, coll=None):
    P = Pack()
    for side in (1, -1):
        c = np.array([side * lobe[0], lobe[1] + 0.005, lobe[2] - r * 0.92])
        a = np.linspace(0, 2 * np.pi, 40)
        nrm = unit(np.array([1.0 * side, 0.32, 0.0]))
        e1 = unit(np.cross(nrm, [0, 0, 1.0]))
        pts = c + r * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * np.array([0, 0, 1.0]))
        P.add(pts, np.full(40, tube_r), 8, 0.5, 0, cap_tip=0.2)
    return P.build("hoops", coll, subsurf=1)


def brow_band(surf, ec, K):
    """Sculpted brow: one tapered band lying on the brow ridge (thick at the inner end, thin tail) + a few clump tufts on top for hair texture."""
    P = Pack()
    rng = np.random.default_rng(9)
    for side in (1, -1):
        ex, ey, ez = ec[0] * side, ec[1], ec[2]
        rows = K.get("rows", ((0.0, 1.0), (0.35, 0.55), (-0.3, 0.5)))
        for off, rs in rows:
            pts, rad = [], []
            for u in np.linspace(0, 1, 14):
                x = ex + side * (K["x0"] + u * (K["x1"] - K["x0"]))
                w = ez + K["w0"] + K["arch"] * (1 - ((u - K["peak"]) / 0.62) ** 2) + off * K["thick"] - 0.012 * u * u
                p, nrm = surf.front(x, w)
                if p is None:
                    break
                r = K["r0"] * rs * (1.05 - 0.8 * u ** 1.6)
                pts.append(p + nrm * r * K.get("lift", 0.45))
                rad.append(r)
            if len(pts) > 6:
                P.add(np.array(pts), np.array(rad), 8, rng.uniform(), 0, cap_tip=1.0)
    return P


def puffs(specs, rng, surf=None, nseg=22, nring=12):  # noqa: E302
    """Cloud mass = union of overlapping soft ellipsoids (centre, radii, tilt z-rotation deg); snapped just in front of the skin where possible."""
    from v7_common import uv_sphere
    V1, F1 = uv_sphere(nseg, nring)
    Vs, Fs, As, n = [], [], [], 0
    for c, r, rot in specs:
        c = np.array(c, float)
        V = V1 * np.array(r)
        a = np.radians(rot)
        Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        V = V @ Rz.T + c
        # cloud lumps: low-frequency radial wobble
        d = V - c
        V = c + d * (1 + 0.07 * np.sin(d[:, 0] * 41 + rng.uniform(0, 6) + 3 * d[:, 2] * 29))[:, None]
        a4 = np.zeros((len(V), 4), np.float32)
        a4[:, 0] = rng.uniform()
        a4[:, 1] = np.clip(1 - (V[:, 2] + 0.15) / 0.6, 0, 1)
        a4[:, 3] = 1
        Vs.append(V)
        Fs.extend([tuple(i + n for i in f) for f in F1])
        As.append(a4)
        n += len(V)
    from v7_common import set_colors
    o = mesh_obj("puffs", np.vstack(Vs), Fs, True)
    set_colors(o, "c", np.vstack(As))
    md = o.modifiers.new("ss", "SUBSURF")
    md.levels = md.render_levels = 1
    return o


# ------------------------------------------------------------------ v7.1: continuous masses, tapered locks, baby hair
def vnormals(V, F):
    N = np.zeros_like(V)
    for f in F:
        a, b, c = V[f[0]], V[f[1]], V[f[2]]
        n = np.cross(b - a, c - a)
        for i in f:
            N[i] += n
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def lap_smooth(V, F, it, lam=0.5, mu=-0.53):
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))])
    e = np.vstack([e, e[:, ::-1]])
    cnt = np.bincount(e[:, 0], minlength=len(V))[:, None].astype(float) + 1e-9
    for k in range(it):
        for l_ in (lam, mu):
            s = np.zeros_like(V)
            np.add.at(s, e[:, 0], V[e[:, 1]])
            V = V + l_ * (s / cnt - V)
    return V


def solid_mass(specs, voxel=0.011, smooth=10):
    """Union of overlapping ellipsoids -> ONE closed smooth shell (voxel remesh + Taubin smoothing). Returns V, F."""
    from v7_common import uv_sphere, subdiv_eval  # noqa: F401
    V1, F1 = uv_sphere(28, 14)
    Vs, Fs, n = [], [], 0
    for c, r, rot in specs:
        a = np.radians(rot)
        Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
        Vs.append((V1 * np.array(r)) @ Rz.T + np.array(c, float))
        Fs.extend([tuple(i + n for i in f) for f in F1])
        n += len(V1)
    import bpy
    o = mesh_obj("tmp_mass", np.vstack(Vs), Fs, True)
    md = o.modifiers.new("rm", "REMESH")
    md.mode, md.voxel_size = "VOXEL", voxel
    dg = bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    co = np.empty(len(ev.vertices) * 3)
    ev.vertices.foreach_get("co", co)
    F = [tuple(p_.vertices) for p_ in ev.polygons]
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(ev)
    V = co.reshape(-1, 3)
    return lap_smooth(V, F, smooth), F


def grooves(V, F, freq=6.5, amp=0.011, wob=0.25, region=None):
    """A few large flowing grooves running along the flow (vertical): shallow valleys displaced along the normal."""
    N = vnormals(V, F)
    u = V[:, 0] * freq + wob * np.sin(V[:, 2] * 7 + V[:, 0] * 4)
    v = np.cos(2 * np.pi * u)
    d = -amp * sstep(0.35, 1.0, -v)
    if region is not None:
        d = d * region(V)
    return V + N * d[:, None]


def mass_object(name, V, F, rng, coll, subsurf=0):
    o = mesh_obj(name, V, F, True, coll)
    a = np.zeros((len(V), 4), np.float32)
    a[:, 0] = 0.5 + 0.5 * np.sin(V[:, 0] * 31 + V[:, 2] * 9 + V[:, 1] * 17)
    a[:, 1] = np.clip(1 - (V[:, 2] + 0.15) / 0.6, 0, 1)
    a[:, 3] = 1
    set_colors(o, "c", a)
    if subsurf:
        md = o.modifiers.new("ss", "SUBSURF")
        md.levels = md.render_levels = subsurf
    return o


def edge_locks(V, F, rng, n, zmax, zrange, rad, length, down=0.9, side_bias=0.0, ymax=-0.2, sway=0.0):
    """Tapered pointed locks hanging from the lowest vertices of a mass (the only 'hair' detail on its silhouette)."""
    P = Pack()
    N = vnormals(V, F)
    idx = np.where((V[:, 2] < zmax + zrange) & (V[:, 1] < ymax))[0]
    for _ in range(n):
        if len(idx) == 0:
            break
        i = rng.choice(idx)
        p, nn = V[i], N[i]
        d = unit(nn * 0.5 + np.array([side_bias * np.sign(p[0]), 0, -down]))
        L = length * rng.uniform(0.7, 1.2)
        q = p + d * L * 0.5
        e = p + d * L + np.array([np.sign(p[0]) * 0.012 * rng.uniform(-1, 1), -0.01, 0])
        path = bez(p - nn * 0.01, q, e, 8)
        path[:, 0] += sway * np.sin(np.linspace(0, 3.4, 8) + rng.uniform(0, 6)) * np.linspace(0, 1, 8)
        P.add(path, rad * rng.uniform(0.8, 1.15) * np.linspace(1, 0.08, 8) ** 0.55, 7, rng.uniform(), 0, cap_tip=1.4)
    return P


def brow_locks(surf, ec, K, seed=21):
    """Bushy brow: thin base band + tapered locks sweeping outward and up with a clean pointed silhouette."""
    P = Pack()
    rng = np.random.default_rng(seed)
    for side in (1, -1):
        ex, ey, ez = ec[0] * side, ec[1], ec[2]
        for k in range(K["n"]):
            u = (k + rng.uniform(0, 0.8)) / K["n"] * 0.85
            v = rng.uniform(-0.5, 0.5)
            x = ex + side * (K["x0"] + u * (K["x1"] - K["x0"]))
            w = ez + K["w0"] + K["arch"] * (1 - ((u - K["peak"]) / 0.62) ** 2) + v * K["thick"]
            p, nrm = surf.front(x, w)
            if p is None:
                continue
            L = K["L"] * rng.uniform(0.8, 1.25) * (0.7 + 0.6 * u)
            lift = K["lift"] * (0.4 + u) + rng.uniform(-0.1, 0.1)
            base = p + nrm * K["clear"]
            pts = []
            for s in np.linspace(0, 1, 8):
                pts.append(base + np.array([side * L * s, -K["fwd"] * np.sin(np.pi * min(s * 1.2, 1)) - 0.012 * s, lift * L * s * s + 0.15 * L * s * (1 - u)]))
            rad = K["r0"] * rng.uniform(0.85, 1.15) * np.linspace(1, 0.05, 8) ** 0.75
            P.add(np.array(pts), rad, 7, rng.uniform(), 0, cap_tip=1.8)
    return P


def baby_hair(surf, rng, hl_front, n=110, temple=0.0):
    """Fine short curls along the hairline: a soft transition instead of a hard edge."""
    P = Pack()
    k, tries = 0, 0
    while k < n and tries < 4000:
        tries += 1
        az = rng.uniform(-100, 100)
        el = rng.uniform(15, 60)
        h, nn = surf.polar(az, el, surf.c)
        if h is None:
            continue
        a = math.degrees(math.atan2(h[0] - surf.c[0], -(h[1] - surf.c[1])))
        hl = hl_front - (hl_front - 0.40) * sstep(35, 150, abs(a)) - temple * np.exp(-0.5 * ((abs(a) - 62) / 24) ** 2)
        if abs(h[2] - hl) > 0.03:
            continue
        d = unit(nn * 0.7 + np.array([0, 0, -0.5]) + np.array([np.sign(h[0]) * 0.3, 0, 0]))
        L = rng.uniform(0.04, 0.08)
        path = bez(h - nn * 0.004, h + nn * 0.02 + d * L * 0.4, h + d * L, 8)
        rho = 0.007 * np.sin(np.pi * np.linspace(0, 1, 8)) + 0.001
        path = helix(path, rho, rng.uniform(1.5, 2.5), rng.uniform(0, 6.28))
        P.add(path, rng.uniform(0.007, 0.011) * np.linspace(1, 0.3, 8), 5, rng.uniform(), 0, cap_tip=1.2)
        k += 1
    return P
