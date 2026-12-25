"""v7 heads - shared helpers: soft warps, subsurf evaluation, tube meshes, materials (skin SSS, eyes with numpy iris, hair), scene/camera.
Units: head height = 1 (chin 0, crown 1), x = character's left, face looks to -y, z up."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.expanduser("~/.claude/skills/cartoon-style/bench"))
import cf_base as B  # noqa: E402  (load_base only; frozen file, not edited)

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

HS, ZC = B.HS, B.ZCHIN


def sstep(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


# ------------------------------------------------------------------ soft warps (symmetric in x)
def g(c, r, d, e=2):
    return dict(k="g", c=c, r=(r,) * 3 if np.isscalar(r) else r, d=d, e=e)


def sc(c, r, s, e=2):
    return dict(k="s", c=c, r=(r,) * 3 if np.isscalar(r) else r, s=(s,) * 3 if np.isscalar(s) else s, e=e)


def bend(amp, dy, c=(0, -0.5, 0.213), sw=0.06, xr=0.12):
    """Smile bend: the whole lip complex curves up toward the corners (parabola in |x|), corners sink back into the cheeks."""
    return dict(k="b", c=c, sw=sw, xr=xr, amp=amp, dy=dy)


def gauss(P, c, r, e=2):
    d = (P - np.asarray(c, float)) / np.asarray(r, float)
    q = (d * d).sum(1)
    return np.exp(-0.5 * q) if e == 2 else np.exp(-0.5 * q ** (e / 2))


def apply_ops(P, ops):
    """All weights come from the ORIGINAL positions (order independent); every op with |cx|>0.02 is mirrored."""
    Q = P.copy()
    for op in ops:
        if op["k"] == "b":
            ax = np.abs(P[:, 0])
            wgt = np.exp(-0.5 * ((P[:, 2] - op["c"][2]) / op["sw"]) ** 2) * np.exp(-0.5 * (ax / 0.2) ** 4) * (P[:, 1] < -0.35) * np.minimum(ax / op["xr"], 1.3) ** 2
            Q[:, 2] += op["amp"] * wgt
            Q[:, 1] += op["dy"] * wgt
            continue
        cs = [tuple(op["c"])]
        if abs(op["c"][0]) > 0.02:
            cs.append((-op["c"][0],) + tuple(op["c"][1:]))
        for j, c in enumerate(cs):
            w = gauss(P, c, op["r"], op.get("e", 2))[:, None]
            if op["k"] == "g":
                d = np.array(op["d"], float)
                Q += w * (d * np.array([-1, 1, 1]) if j else d)
            else:
                Q += w * (P - np.array(c)) * (np.array(op["s"], float) - 1)
    return Q


# ------------------------------------------------------------------ mesh helpers
def mesh_obj(name, V, F, smooth=True, collection=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(o)
    return o


def subdiv_eval(V, F, levels=2):
    """Catmull-Clark by Blender (linear in the vertex positions: subdiv(a)-subdiv(b) = subdiv(a-b), so shape keys and masks can be evaluated separately)."""
    me = bpy.data.meshes.new("tmp_sd")
    me.from_pydata([tuple(map(float, v)) for v in V], [], [tuple(int(i) for i in f) for f in F])
    me.update()
    o = bpy.data.objects.new("tmp_sd", me)
    bpy.context.scene.collection.objects.link(o)
    md = o.modifiers.new("s", "SUBSURF")
    md.levels = md.render_levels = levels
    dg = bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    co = np.empty(len(ev.vertices) * 3)
    ev.vertices.foreach_get("co", co)
    faces = [tuple(p.vertices) for p in ev.polygons]
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    bpy.data.meshes.remove(ev)
    return co.reshape(-1, 3), faces


def set_colors(o, name, arr):
    me = o.data
    at = me.color_attributes.new(name, "FLOAT_COLOR", "POINT")
    a = np.ones((len(me.vertices), 4), np.float32)
    a[:, : arr.shape[1]] = arr
    at.data.foreach_set("color", a.ravel())


def tube(path, rad, segs=8, cap_tip=0.7):
    """Tapered tube along a polyline. Returns V (n*segs+2,3), F, t (0 root .. 1 tip per vertex). Faces point outwards."""
    path = np.asarray(path, float)
    n = len(path)
    T = np.gradient(path, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    ref = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
    N = np.empty_like(T)
    v = np.cross(T[0], ref)
    N[0] = v / np.linalg.norm(v)
    for i in range(1, n):
        v = N[i - 1] - T[i] * (N[i - 1] @ T[i])
        N[i] = v / (np.linalg.norm(v) + 1e-12)
    Bn = np.cross(T, N)
    ang = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    ring = path[:, None, :] + rad[:, None, None] * (np.cos(ang)[None, :, None] * N[:, None, :] + np.sin(ang)[None, :, None] * Bn[:, None, :])
    V = ring.reshape(-1, 3)
    tip = path[-1] + T[-1] * rad[-1] * cap_tip
    root = path[0] - T[0] * rad[0] * 0.3
    V = np.vstack([V, tip, root])
    F = []
    for i in range(n - 1):
        for j in range(segs):
            a, b = i * segs + j, i * segs + (j + 1) % segs
            F.append((a, b, b + segs, a + segs))
    it, ir = n * segs, n * segs + 1
    for j in range(segs):
        a, b = (n - 1) * segs + j, (n - 1) * segs + (j + 1) % segs
        F.append((a, b, it))
        F.append((j + 0, ir, (j + 1) % segs) if False else ((j + 1) % segs, j, ir))
    tt = np.repeat(np.linspace(0, 1, n), segs)
    return V, F, np.concatenate([tt, [1.0, 0.0]])


class Pack:
    """Collects many tubes into one mesh with per-vertex attribute colour (r = clump random, g = t along strand, b = aux)."""

    def __init__(self):
        self.V, self.F, self.A, self.n = [], [], [], 0

    def add(self, path, rad, segs=8, rnd=0.0, aux=0.0, cap_tip=0.7):
        V, F, t = tube(path, np.asarray(rad, float), segs, cap_tip)
        self.V.append(V)
        self.F.extend([tuple(i + self.n for i in f) for f in F])
        a = np.zeros((len(V), 4), np.float32)
        a[:, 0], a[:, 1], a[:, 2], a[:, 3] = rnd, t, aux, 1
        self.A.append(a)
        self.n += len(V)

    def build(self, name, collection=None, subsurf=1):
        o = mesh_obj(name, np.vstack(self.V), self.F, True, collection)
        set_colors(o, "c", np.vstack(self.A))
        if subsurf:
            md = o.modifiers.new("ss", "SUBSURF")
            md.levels = md.render_levels = subsurf
        return o


class Surf:
    """BVH of the final head: front rays (x, w) and rays from the head centre."""

    def __init__(self, V, F, centre):
        self.t = BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(f) for f in F])
        self.c = np.asarray(centre, float)

    def front(self, x, w, y0=-3.0):
        h = self.t.ray_cast(Vector((x, y0, w)), Vector((0, 1, 0)))
        return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (None, None)

    def ray(self, origin, d):
        h = self.t.ray_cast(Vector(origin), Vector(d / np.linalg.norm(d)))
        return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (None, None)

    def polar(self, az, el, centre=None):
        """az 0 = face (-y), +az toward +x; el up."""
        a, e = math.radians(az), math.radians(el)
        d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        return self.ray(self.c if centre is None else centre, d)


# ------------------------------------------------------------------ materials
def _inp(node, name, val):
    try:
        node.inputs[name].default_value = val
    except Exception:  # noqa: BLE001  (input renamed between Blender versions)
        pass


class Mat:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        for n in list(self.t.nodes):
            self.t.nodes.remove(n)
        self.out = self.t.nodes.new("ShaderNodeOutputMaterial")

    def n(self, kind, **kw):
        nd = self.t.nodes.new(kind)
        for k, v in kw.items():
            setattr(nd, k, v)
        return nd

    def link(self, a, b):
        self.t.links.new(a, b)

    def principled(self, **inp):
        p = self.n("ShaderNodeBsdfPrincipled")
        for k, v in inp.items():
            _inp(p, k.replace("_", " "), v)
        self.link(p.outputs[0], self.out.inputs[0])
        return p

    def attr(self, name):
        a = self.n("ShaderNodeAttribute", attribute_name=name)
        s = self.n("ShaderNodeSeparateColor")
        self.link(a.outputs["Color"], s.inputs[0])
        return a, s

    def mix(self, fac, a, b):
        mx = self.n("ShaderNodeMix", data_type="RGBA")
        for idx, v in ((6, a), (7, b)):
            if isinstance(v, (tuple, list)):
                mx.inputs[idx].default_value = (*v[:3], 1.0)
            else:
                self.link(v, mx.inputs[idx])
        if isinstance(fac, (int, float)):
            mx.inputs[0].default_value = fac
        else:
            self.link(fac, mx.inputs[0])
        return mx.outputs[2]

    def math(self, op, a, b=None, clamp=False):
        m = self.n("ShaderNodeMath", operation=op)
        m.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                m.inputs[i].default_value = v
            else:
                self.link(v, m.inputs[i])
        return m.outputs[0]


def lin(hexs):
    h = hexs.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def skin_material(name, K):
    """Principled skin with subsurface; vertex masks m1 = (cheek, nose, ear), m2 = (lip, lid, brow), m3 = (scalp, -, -)."""
    M = Mat(name)
    base, rosy, lipc, lidc = lin(K["skin"]), lin(K["rosy"]), lin(K["lip"]), lin(K["lid"])
    _, s1 = M.attr("m1")
    _, s2 = M.attr("m2")
    _, s3 = M.attr("m3")
    face = M.math("ADD", M.math("MULTIPLY", s1.outputs[0], K["k_cheek"]), M.math("ADD", M.math("MULTIPLY", s1.outputs[1], K["k_nose"]), M.math("MULTIPLY", s1.outputs[2], K["k_ear"])), clamp=True)
    col = M.mix(face, base, rosy)
    col = M.mix(M.math("MULTIPLY", s2.outputs[1], K["k_lid"]), col, lidc)
    col = M.mix(M.math("MULTIPLY", s2.outputs[0], K["k_lip"]), col, lipc)
    col = M.mix(M.math("MULTIPLY", s2.outputs[2], K.get("k_line", 1.0)), col, tuple(c * 0.30 for c in lipc))
    if K.get("k_jaw"):
        cool = tuple(c * f for c, f in zip(base, (0.93, 0.98, 1.06)))
        col = M.mix(M.math("MULTIPLY", s3.outputs[1], K["k_jaw"]), col, cool)
    ao = M.n("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = K.get("ao_d", 0.03)
    dark = tuple(c * f for c, f in zip(base, (0.42, 0.26, 0.24)))
    col = M.mix(ao.outputs["AO"], dark, col)
    if K.get("scalp"):
        col = M.mix(M.math("MULTIPLY", s3.outputs[0], 1.0), col, lin(K["scalp"]))
    p = M.principled(Roughness=K.get("rough", 0.52), Subsurface_Weight=K.get("sss", 0.5), Subsurface_Scale=K.get("sss_scale", 0.05),
                     Specular_IOR_Level=0.32, Sheen_Weight=0.12, Coat_Weight=0.0)
    try:
        p.inputs["Subsurface Radius"].default_value = K.get("sss_radius", (1.0, 0.42, 0.25))
    except Exception:  # noqa: BLE001
        pass
    M.link(col, p.inputs["Base Color"])
    if K.get("sss_ear"):
        M.link(M.math("ADD", K.get("sss", 0.5), M.math("MULTIPLY", s1.outputs[2], K["sss_ear"])), p.inputs["Subsurface Weight"])
    return M.m


def hair_material(name, root, tip, rough=0.42, sheen=0.3, sss=0.0, var=0.25, fibre=0.0):
    M = Mat(name)
    a, s = M.attr("c")
    r, t = s.outputs[0], s.outputs[1]
    col = M.mix(t, lin(root), lin(tip))
    shade = M.math("ADD", 1.0 - var * 0.5, M.math("MULTIPLY", r, var))
    vec = M.n("ShaderNodeVectorMath", operation="SCALE")
    M.link(col, vec.inputs[0])
    M.link(shade, vec.inputs[3])
    p = M.principled(Roughness=rough, Specular_IOR_Level=0.5, Sheen_Weight=sheen, Subsurface_Weight=sss, Subsurface_Scale=0.03)
    M.link(vec.outputs[0], p.inputs["Base Color"])
    if fibre > 0:
        tc = M.n("ShaderNodeTexCoord")
        mp = M.n("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1.0, 1.0, 0.22)
        M.link(tc.outputs["Object"], mp.inputs["Vector"])
        nz = M.n("ShaderNodeTexNoise", noise_dimensions="3D")
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value, nz.inputs["Roughness"].default_value = 85.0, 6.0, 0.62
        M.link(mp.outputs[0], nz.inputs["Vector"])
        bm = M.n("ShaderNodeBump")
        bm.inputs["Strength"].default_value, bm.inputs["Distance"].default_value = fibre, 0.01
        M.link(nz.outputs["Fac"], bm.inputs["Height"])
        M.link(bm.outputs[0], p.inputs["Normal"])
    return M.m


def plain_material(name, colour, rough=0.5, metallic=0.0, sheen=0.0):
    M = Mat(name)
    M.principled(Base_Color=(*lin(colour), 1.0), Roughness=rough, Metallic=metallic, Sheen_Weight=sheen)
    return M.m


# ------------------------------------------------------------------ eyes
def iris_pixels(N, ri, pupil, c_in, c_out, seed=1, limbal=0.6):
    """Image for planar projection on the eyeball (|x|,|z| <= 1 = ball radius). Returns (N,N,4) display-referred RGB."""
    rng = np.random.default_rng(seed)
    ax = (np.arange(N) + 0.5) / N * 2 - 1
    x, z = np.meshgrid(ax, ax)
    r = np.hypot(x, z)
    ang = np.arctan2(z, x)
    t = r / ri
    fib = np.zeros_like(t)
    for k, a in ((14, 0.34), (23, 0.26), (41, 0.2), (67, 0.14), (101, 0.1)):
        ph = rng.uniform(0, 6.283)
        fib += a * np.sin(k * ang + ph + 2.2 * np.sin(t * 5 + ph))
    fib = 0.5 + fib / 1.05
    cin, cout = np.array(c_in), np.array(c_out)
    grad = sstep(0.1, 0.95, t)[..., None]
    iris = cin * (1 - grad) + cout * grad
    iris = iris * (0.74 + 0.46 * fib[..., None])
    iris += 0.3 * np.exp(-(((t - 0.36) / 0.08) ** 2))[..., None] * cin           # collarette
    iris *= (1 - limbal * sstep(0.74, 1.0, t))[..., None]                         # dark limbal ring
    pm = sstep(pupil + 0.025, pupil - 0.01, t)[..., None]
    iris = iris * (1 - pm) + np.array([0.012, 0.01, 0.012]) * pm                  # pupil
    scl = np.array([0.95, 0.93, 0.90]) * (1 - 0.2 * sstep(0.55, 1.0, r))[..., None]
    scl = scl + np.array([0.05, -0.04, -0.04]) * sstep(0.7, 1.0, r)[..., None] * (0.5 + 0.5 * np.sin(ang * 9 + 4 * r))[..., None] ** 2
    edge = sstep(1.012, 0.985, t)[..., None]
    img = scl * (1 - edge) + iris * edge
    out = np.ones((N, N, 4), np.float32)
    out[..., :3] = np.clip(img, 0, 1)
    return out


def eye_material(name, pix):
    N = pix.shape[0]
    tmp = bpy.data.images.new(name + "_gen", N, N, alpha=False)
    tmp.pixels.foreach_set(pix.ravel())
    if np.asarray(tmp.pixels[:2000]).mean() < 1e-4:
        tmp.pixels = pix.ravel().tolist()
    path = os.path.expanduser("~/Desktop/cartoon-pipeline/_work/v7/tex/%s_iris.png" % name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp.filepath_raw, tmp.file_format = path, "PNG"
    tmp.save()
    bpy.data.images.remove(tmp)
    im = bpy.data.images.load(path)
    im.name = name + "_iris"
    im.colorspace_settings.name = "sRGB"
    im.pack()
    M = Mat(name)
    tc = M.n("ShaderNodeTexCoord")
    mp = M.n("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    mp.inputs["Scale"].default_value = (0.5, 0.5, 1)
    M.link(tc.outputs["Object"], mp.inputs["Vector"])
    # object-local x,z -> image u,v  (local y is the gaze axis): swap y/z with a Combine
    sp = M.n("ShaderNodeSeparateXYZ")
    cb = M.n("ShaderNodeCombineXYZ")
    M.link(tc.outputs["Object"], sp.inputs[0])
    M.link(sp.outputs[0], cb.inputs[0])
    M.link(sp.outputs[2], cb.inputs[1])
    M.link(cb.outputs[0], mp.inputs["Vector"])
    tx = M.n("ShaderNodeTexImage", image=im, interpolation="Linear", extension="EXTEND")
    M.link(mp.outputs[0], tx.inputs["Vector"])
    p = M.principled(Roughness=0.28, Specular_IOR_Level=0.35)
    M.link(tx.outputs["Color"], p.inputs["Base Color"])
    for nm in ("Emission Color",):
        try:
            M.link(tx.outputs["Color"], p.inputs[nm])
            p.inputs["Emission Strength"].default_value = 0.10
        except Exception:  # noqa: BLE001
            pass
    return M.m


def cornea_material(name, strength=0.9, rough=0.05, fres=0.8):
    M = Mat(name)
    tr = M.n("ShaderNodeBsdfTransparent")
    gl = M.n("ShaderNodeBsdfGlossy")
    gl.inputs["Roughness"].default_value = rough
    gl.inputs["Color"].default_value = (1, 1, 1, 1)
    fr = M.n("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.38
    f2 = M.math("ADD", M.math("MULTIPLY", fr.outputs[0], fres), 0.05 * strength)
    mx = M.n("ShaderNodeMixShader")
    M.link(f2, mx.inputs[0])
    M.link(tr.outputs[0], mx.inputs[1])
    M.link(gl.outputs[0], mx.inputs[2])
    M.link(mx.outputs[0], M.out.inputs[0])
    return M.m


def uv_sphere(nseg=48, nring=24):
    """Unit sphere, pole on -Y. Returns V (n,3), F."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=nseg, v_segments=nring, radius=1.0)
    V = np.array([v.co[:] for v in bm.verts])
    F = [tuple(v.index for v in f.verts) for f in bm.faces]
    bm.free()
    V = np.c_[V[:, 0], -V[:, 2], V[:, 1]]
    return V, F


# ------------------------------------------------------------------ scene
def new_scene(res):
    sc_ = bpy.context.scene
    for o in list(sc_.objects):
        bpy.data.objects.remove(o)
    sc_.render.engine = "BLENDER_EEVEE"
    sc_.render.resolution_x, sc_.render.resolution_y = res
    sc_.render.resolution_percentage = 100
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc_.collection.objects.link(cam)
    sc_.camera = cam
    cam.data.lens = 90
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    return sc_, cam


def aim(obj, target, up="Z"):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
