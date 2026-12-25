"""Procedural attachments for the cast (no asset exists for them): beard, glasses, cowlick tuft, hair tint and bald-crown cut.
All are skinned to the MPFB rig (weights copied from / assigned to bones) so cf_core.apply_genre morphs and poses them with the body."""
import json

import bmesh
import bpy
import numpy as np

import cf_core as C


def iter_nodes(nt):
    for n in nt.nodes:
        yield n
        if n.type == "GROUP" and n.node_tree:
            yield from iter_nodes(n.node_tree)


def flat_material(name, rgb, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    p.inputs["Base Color"].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
    p.inputs["Roughness"].default_value = rough
    m.diffuse_color = (rgb[0], rgb[1], rgb[2], 1.0)
    return m


def tint_hair(obj, name, rgb, lift=0.55):
    """Own copy of the hair albedo: tint * (lift + (1-lift) * strand luminance), original alpha. Material copy points at it."""
    mat = obj.material_slots[0].material.copy()
    mat.name = "cf_hair_" + name
    for n in iter_nodes(mat.node_tree):
        if n.type == "TEX_IMAGE" and n.image and any(k in n.image.name.lower() for k in ("diffuse", "hair", "color")) and "normal" not in n.image.name.lower():
            src = n.image
            w, h = src.size
            a = np.empty(w * h * 4, np.float32)
            src.pixels.foreach_get(a)
            a = a.reshape(-1, 4)
            lum = a[:, :3] @ np.array([0.3, 0.6, 0.1], np.float32)
            p95 = max(float(np.percentile(lum, 95)), 1e-3)
            k = np.clip(lift + (1 - lift) * lum / p95, 0, 1.3)
            out = np.empty_like(a)
            out[:, :3] = np.clip(np.array(rgb, np.float32)[None, :] * k[:, None], 0, 1)
            out[:, 3] = a[:, 3]
            img = bpy.data.images.new("cf_%s_hair_diffuse" % name, w, h, alpha=True)
            img.pixels.foreach_set(out.ravel())
            img.alpha_mode = src.alpha_mode
            img.update()
            n.image = img
            break
    obj.material_slots[0].material = mat


def cut_crown(obj, L, zfrac=0.60, xhalf=0.055, ydepth=0.115):
    """Bald crown: delete hair faces above zfrac of head height, near the sagittal plane, except the back fringe (y behind yc+ydepth)."""
    U = L["U"]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    kill = [f for f in bm.faces if (lambda c: c.z > L["z_chin"] + zfrac * L["hh"] and abs(c.x) < xhalf * U and c.y > L["yc"] - ydepth * U and c.y < L["yc"] + 0.075 * U)(f.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    return len(kill)


def _skin_to(obj, base, group_weights):
    """Make obj a rig child like base. group_weights: {bone: (idx array, w array)} over obj vertices."""
    obj.parent = base.parent
    obj.matrix_parent_inverse = base.matrix_parent_inverse.copy()
    obj.matrix_basis = base.matrix_basis.copy()
    for b, (idx, w) in group_weights.items():
        vg = obj.vertex_groups.new(name=b)
        for i, ww in zip(idx.tolist(), w.tolist()):
            vg.add([i], float(ww), "REPLACE")
    m = obj.modifiers.new("Armature", "ARMATURE")
    m.object = base.parent


def _link(obj):
    bpy.context.scene.collection.objects.link(obj)


def make_tube_mesh(name, pts, radii, sides=6):
    """Tapered tube along a polyline (local = base space). Returns object (not yet skinned)."""
    pts, radii = np.asarray(pts, float), np.asarray(radii, float)
    n = len(pts)
    tg = np.gradient(pts, axis=0)
    tg /= np.linalg.norm(tg, axis=1, keepdims=True)
    up = np.array([0, 0, 1.0])
    V, F = [], []
    for i in range(n):
        a = np.cross(tg[i], up)
        a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0])
        b = np.cross(tg[i], a)
        for k in range(sides):
            th = 2 * np.pi * k / sides
            V.append(pts[i] + radii[i] * (np.cos(th) * a + np.sin(th) * b))
    for i in range(n - 1):
        for k in range(sides):
            F.append((i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k))
    return V, F


def mesh_obj(name, V, F, mat, role, base, bone="head"):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], F)
    me.update()
    o = bpy.data.objects.new(name, me)
    _link(o)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    o["cs_role"] = role
    o["cf_role"] = name
    n = len(V)
    _skin_to(o, base, {bone: (np.arange(n), np.ones(n))})
    return o


def make_glasses(base, L, rgb=(0.06, 0.05, 0.05)):
    """Round frames: two torus rings, bridge, two temple arms - sized from the eye radius, placed in front of the eyes (neutral rest)."""
    r = L["re"]
    R_out, rr = 0.64 * L['eye'][0][1][0], 0.09 * r
    ez, ey = L["eye"][0][1][2], L["eye"][0][1][1]
    ylens = ey - 1.30 * r
    V, F = [], []

    def add(v, f):
        off = len(V)
        V.extend(v)
        F.extend([tuple(i + off for i in q) for q in f])
    for s, c in L["eye"]:
        ring = [np.array([c[0] + R_out * np.cos(t), ylens, ez + R_out * np.sin(t)]) for t in np.linspace(0, 2 * np.pi, 33)[:-1]]
        pts = ring + ring[:1]
        v, f = make_tube_mesh("ring", pts, [rr] * len(pts), 6)
        add(v, f)
        ear = np.array([s * (L["hw"] * 0.98), L["yc"] + 0.01, ez + 0.1 * r])
        v, f = make_tube_mesh("temple", [np.array([c[0] + s * R_out, ylens, ez + 0.1 * r]), ear], [rr * 0.8] * 2, 6)
        add(v, f)
    xin = L["eye"][0][1][0] - R_out
    v, f = make_tube_mesh("bridge", [np.array([xin, ylens, ez + 0.2 * r]), np.array([-xin, ylens, ez + 0.2 * r])], [rr] * 2, 6)
    add(v, f)
    return mesh_obj("cf_glasses", V, F, flat_material("cf_glasses_mat", rgb), "brow", base)


def make_tuft(base, L, hair_top_z, rgb, n=3):
    """Cowlick: n curved tapered spikes rising from the crown, leaning forward."""
    U = L["U"]
    V, F = [], []
    for i in range(n):
        x0 = (i - (n - 1) / 2) * 0.012 * U
        s = np.linspace(0, 1, 7)
        pts = [np.array([x0 + 0.004 * U * (i - 1) * k, L["yc"] - 0.01 * U - 0.03 * U * k ** 1.5, hair_top_z - 0.012 * U + 0.07 * U * k * (1 - 0.15 * i)]) for k in s]
        v, f = make_tube_mesh("tuft", pts, [0.0085 * U * (1 - 0.9 * k) + 0.0006 for k in s], 6)
        off = len(V)
        V.extend(v)
        F.extend([tuple(j + off for j in q) for q in f])
    return mesh_obj("cf_tuft", V, F, flat_material("cf_tuft_mat", rgb), "hair", base)


def _poly_sdf(pts, poly):
    """Signed distance (inside > 0) of 2D points to a closed polygon."""
    a, b = poly, np.roll(poly, -1, axis=0)
    ab = b - a
    ap = pts[:, None, :] - a[None]
    t = np.clip((ap * ab[None]).sum(2) / (ab ** 2).sum(1)[None], 0, 1)
    d = np.linalg.norm(ap - t[..., None] * ab[None], axis=2).min(1)
    x, y = pts[:, 0:1], pts[:, 1:2]
    cond = (a[:, 1][None] > y) != (b[:, 1][None] > y)
    xi = a[:, 0][None] + (y - a[:, 1][None]) * (b[:, 0] - a[:, 0])[None] / (b[:, 1] - a[:, 1] + 1e-12)[None]
    inside = (cond & (x < xi)).sum(1) % 2 == 1
    return np.where(inside, d, -d)


# beard outline in face-plane units (a = x / head height, b = (z - chin) / head height); mouth window and moustache are part of the design
_R = [(0.30, 0.52), (0.335, 0.40), (0.33, 0.22), (0.27, 0.07), (0.17, -0.06), (0.07, -0.13), (0.0, -0.145)]
_TOP = [(-0.22, 0.38), (-0.17, 0.35), (-0.12, 0.325), (-0.06, 0.315), (0.0, 0.312), (0.06, 0.315), (0.12, 0.325), (0.17, 0.35), (0.22, 0.38)]
BEARD_POLY = np.array(_R + [(-a, b) for a, b in _R[-2::-1]] + _TOP)
MOUTH_WIN = (0.0, 0.205, 0.135, 0.040)   # centre a, b and half axes of the lip window


def make_beard(base, arm, L, hexcol, thick=0.055):
    """Designed solid beard + moustache: skin faces of the lower face, subdivided once, clipped to BEARD_POLY minus the lip window, pushed out along the normals with a
    steep rounded edge (plateau `thick` head heights), chin pushed forward. Open shell: Freestyle 'border' draws its outline. Role 'skin' (lines, custom normals), grey colour override."""
    import cf_head as H
    hh, zc, yc = L["hh"], L["z_chin"], L["yc"]
    R, t = C.to_arm(base, arm)
    P = C.coords(base)
    Pa = P @ R.T + t
    me = base.data
    body = H.body_mask(base, len(P))
    nrm = np.empty(len(P) * 3, np.float32)
    me.vertex_normals.foreach_get("vector", nrm)
    nrm = nrm.reshape(-1, 3)
    keep = []
    for p in me.polygons:
        vs = list(p.vertices)
        if not all(body[i] for i in vs):
            continue
        c = Pa[vs].mean(0)
        a, b = c[0] / hh, (c[2] - zc) / hh
        if abs(a) < 0.42 and -0.22 < b < 0.62 and c[1] < yc + 0.02 * hh:
            keep.append(p.index)
    bm = bmesh.new()
    ny = bm.verts.layers.float_vector.new("n0")   # per-vertex normals as a custom layer so they survive subdivision
    vmap = {}
    for pi in keep:
        vs = []
        for i in me.polygons[pi].vertices:
            if i not in vmap:
                v = bm.verts.new(P[i])
                v[ny] = nrm[i]
                vmap[i] = v
            vs.append(vmap[i])
        bm.faces.new(vs)
    bm.verts.ensure_lookup_table()
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    bm.verts.ensure_lookup_table()
    vl = list(bm.verts)
    V = np.array([v.co[:] for v in vl])
    N = np.array([v[ny][:] for v in vl])
    N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    Va = V @ R.T + t
    uv = np.c_[Va[:, 0] / hh, (Va[:, 2] - zc) / hh]
    sd = _poly_sdf(uv, BEARD_POLY)
    ca, cb, ha, hb = MOUTH_WIN
    q = np.sqrt(((uv[:, 0] - ca) / ha) ** 2 + ((uv[:, 1] - cb) / hb) ** 2)
    sd = np.minimum(sd, (q - 1.0) * hb)
    dead = [f for f in bm.faces if min(sd[v.index] for v in f.verts) < 0.0]
    bmesh.ops.delete(bm, geom=dead, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    old = np.array([i for i, v in enumerate(vl) if v.is_valid])
    pos = {v: k for k, v in enumerate(v for v in vl if v.is_valid)}
    F = [tuple(pos[v] for v in f.verts) for f in bm.faces]
    bm.free()
    d = np.clip(sd[old] / (0.022 * hh), 0, 1)
    prof = 0.0004 + thick * hh * (d * d * (3 - 2 * d))
    chin = np.exp(-(uv[old, 0] / 0.17) ** 2) * C.smooth((0.26 - uv[old, 1]) / 0.30)
    Vn = V[old] + N[old] * prof[:, None]
    Vn[:, 1] -= 0.05 * hh * chin * d
    Vn[:, 2] -= 0.02 * hh * chin * d
    cnt = {}
    for f in F:   # straighten the staircase contour: smooth boundary vertices along the boundary chain only
        for i in range(len(f)):
            e = tuple(sorted((f[i], f[(i + 1) % len(f)])))
            cnt[e] = cnt.get(e, 0) + 1
    bd = np.array([e for e, c in cnt.items() if c == 1])
    ea, eb = bd[:, 0], bd[:, 1]
    deg = np.bincount(np.r_[ea, eb], minlength=len(Vn)).astype(float)
    for _ in range(14):
        acc = np.zeros_like(Vn)
        np.add.at(acc, ea, Vn[eb])
        np.add.at(acc, eb, Vn[ea])
        mv = deg > 0
        Vn[mv] += 0.5 * (acc[mv] / deg[mv, None] - Vn[mv])
    rgb = tuple((int(hexcol[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5))
    o = mesh_obj("cf_beard", Vn.tolist(), F, flat_material("cf_beard_mat", rgb, 0.9), "skin", base)
    o["cs_ovr"] = json.dumps({"colour": hexcol, "detail": 0.0})
    H.skin_follow(base, o, Vn)
    if "cf_proxy" in base:
        H.use_normals(o, bpy.data.objects[base["cf_proxy"]])
    return o
