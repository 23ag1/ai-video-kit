"""ROUND 3: the whole cast of "Bulochki" (grandson ~8, grandpa ~70, neighbour ~35) on ONE stylised CC0 head (Blender Studio Human Base Meshes), one code path.
cf_base.py (round 2, frozen copy cf_base_r2.py) supplies the head loader, eyes, face-projection material, hair surface rays; this module adds
  * CastWarp  - an age/gender warp of the head by a parameter dict (ears, nose, jaw, chin, neck, lower-face length) -> three different people
  * custom normals - blurred only in the cheek zone (no blocky shade patches), and around the eyes for the laughing (closed-eye) frames
  * per-character hair, brows, beard, glasses, braid, vest, apron (cf_cast_parts.py), face textures (cf_cast_tex.py), sheet + checks (cf_cast_sheet.py)
  Blender -b -P cf_cast_base.py -- geom <kid|grandpa|neighbor>      eye openings + landmarks -> probe_base/_work/cast/<name>_geom.json
  /usr/local/bin/python3 cf_cast_tex.py                              face (+ beard) textures  -> probe_base/_work/cast/tex/<name>/
  Blender -b -P cf_cast_base.py -- render <name>                     frames + silhouettes     -> probe_base/_work/cast/frames, info_<name>.json
  run_r3.sh                                                          everything + sheet
Units: head height = 1 (chin = 0, crown = 1), x = character's left, face looks to -y; metres at the end."""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cf_base as B  # noqa: E402
import cf_designed as D  # noqa: E402
import cf_designed2 as D2  # noqa: E402

bpy = D.bpy
if bpy is not None:
    from mathutils import Vector  # noqa: E402
    from mathutils.bvhtree import BVHTree  # noqa: E402
    import cf_cast_parts as PT  # noqa: E402

S, G = B.S, B.G
BODIES = False          # set by cf_genre.py --bodies: full bodies from cf_cast_body.py instead of the torso stubs of cf_designed2.build_body2
CW = B.OUT + "/_work/cast"
TEXD, FR = CW + "/tex", CW + "/frames"
EMOS = ("neutral", "laugh")
INK = "#1C1B26"
P_KID = B.P_BODY
CAST = {
    "kid": dict(
        name="kid", fz=0.10, P=dict(P_KID, head_h=0.24, heads=5.17), eye_scale=1.06, lid_scale=1.03, skin=("#F0B98F", "#CF8561"), iris="#4A2C17", ink=INK, lip="#CC6B55",
        hair=dict(lit="#7A4332", shade="#3E2420", hi="#B06A44", thr_hi=0.80), cheek_flat=0.95,
        warp=dict(eye_w=0.415, sx=(0.90, 1.09), sy=(0.92, 1.06), neck=0.56, nose=0.34, nose_y=0.52, nose_x=0.26, nose_up=0.34, nose_r=0.95, sock=(-0.04, 0.12),
                  cheek=0.12, jaw=0.14, chin_w=0.20, chin_out=0.020, round_back=0.08, ear=0.58, ear_len=0.92, eye_in=-0.012, lid=(0.0467, -0.08, 0.0076, 0.0334))),
    "grandpa": dict(
        name="grandpa", P=dict(P_KID, head_h=0.305, heads=5.75, neck_len=0.05, sh_half=0.80, torso_w=0.96, trunk_d=0.42, arm_r=0.20, sleeve=1.2, sh_drop=0.32, waist=0.08, slant=0.08),
        eye_scale=1.00, lid_scale=1.03, skin=("#EBB08A", "#C47A58"), iris="#4C6272", ink=INK, lip="#B9694F",
        hair=dict(lit="#E7E3DA", shade="#9C9AAC", hi="#F8F6F0", thr_hi=0.80), cheek_flat=0.85,
        warp=dict(eye_w=0.525, sx=(1.04, 1.00), sy=(1.02, 1.00), neck=1.04, nose=0.34, nose_y=-0.45, nose_x=-0.18, nose_up=-0.06, nose_r=1.15, sock=(-0.24, -0.08),
                  cheek=0.0, jaw=0.10, chin_w=-0.04, chin_out=0.0, round_back=0.0, ear=1.08, ear_len=1.22, eye_in=0.0345, lid=(0.0367, -0.05, 0.0097, 0.0029)),
        cloth=dict(shirt="#EADFC4", collar="#F2E9D4", vest="#B9772E")),
    "neighbor": dict(
        name="neighbor", P=dict(P_KID, head_h=0.285, heads=5.98, neck_len=0.19, sh_half=0.66, torso_w=0.86, trunk_d=0.27, arm_r=0.115, sleeve=0.42, sh_drop=0.36, waist=0.20, slant=0.12),
        eye_scale=0.94, lid_scale=1.03, skin=("#935C3A", "#693924"), iris="#2E1A10", ink="#1A0F10", lip="#9A4A4E", tie="#E3A02B",
        hair=dict(lit="#2E1D1C", shade="#150F18", hi="#54352F", thr_hi=0.85), cheek_flat=0.90,
        warp=dict(eye_w=0.495, sx=(0.98, 0.99), sy=(0.99, 1.03), neck=0.74, nose=0.34, nose_y=0.18, nose_x=0.10, nose_up=0.10, nose_r=1.0, sock=(-0.46, -0.06),
                  cheek=0.03, jaw=-0.06, chin_w=0.22, chin_out=0.012, round_back=0.02, ear=0.82, ear_len=0.95, eye_in=0.0525, lid=(0.0367, -0.05, 0.0145, 0.0137)),
        cloth=dict(top="#7A2E45", apron="#F0E2C4")),
}
VIEWS = [("front", 0.0, -28.0, 0.0), ("q3", 35.0, 12.0, 20.0), ("profile", 90.0, 55.0, 42.0)]
FH, FZ = 2.25, 0.02


# ------------------------------------------------------------------ the age/gender warp (pure numpy, shared by Blender and the texture stage)
class CastWarp:
    def __init__(self, K):
        self.K = K
        Wg = np.linspace(-0.4, 1.3, 1701)
        self.Wg = Wg
        cum = lambda g: np.concatenate([[0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(Wg))])  # noqa: E731
        ix = lambda w: int(np.argmin(np.abs(Wg - w)))  # noqa: E731
        pre, up = S(-0.10, 0.05, Wg), S(0.35, 0.65, Wg)
        A0, A1, A2 = cum(1 - pre), cum(pre * (1 - up)), cum(pre * up)
        i0, ie, ic = ix(0.0), ix(B.EYE0[2]), ix(1.0)
        M = np.array([[A1[ie] - A1[i0], A2[ie] - A2[i0]], [A1[ic] - A1[i0], A2[ic] - A2[i0]]])
        rhs = np.array([K["eye_w"] - (A0[ie] - A0[i0]), 1.0 - (A0[ic] - A0[i0])])
        self.a, self.b = np.linalg.solve(M, rhs)
        F = cum((1 - pre) + pre * (self.a * (1 - up) + self.b * up))
        self.F = F - F[i0]
        self.nolid = False
        self.slope = float(np.interp(B.EYE0[2] + 0.01, Wg, self.F) - np.interp(B.EYE0[2] - 0.01, Wg, self.F)) / 0.02      # final / raw height scale at the eye

    def zmap(self, W):
        return np.interp(W, self.Wg, self.F)

    def __call__(self, P):
        X, Y, W = (np.asarray(P, float)[..., i].copy() for i in range(3))
        K = self.K
        es, el = K["ear"], K["ear_len"]
        ax = np.abs(X)                                                   # ears first (raw head coordinates): scale about the ear's attachment
        we = S(0.335, 0.375, ax) * (1 - S(0.15, 0.27, np.hypot(Y + 0.02, W - 0.45)))
        X = np.sign(X) * (ax + we * (es - 1) * (ax - 0.325))
        Y = Y + we * (es - 1) * (Y + 0.02)
        W = W + we * (es * el - 1) * (W - 0.45)
        ee_x, ee_w = K["sock"]
        for sgn in (1, -1):
            dx, dw = X - sgn * B.EYE0[0], W - B.EYE0[2]
            g = np.exp(-0.5 * (np.hypot(dx / 0.8, dw) / 0.115) ** 2)
            X, W = X + dx * ee_x * g, W + dw * ee_w * g
        ei, lw = K.get("eye_in", 0.0), K.get("lid")                      # round 6: eyes towards the nose bridge (raw units), lid margins (top offset, bottom offset, top down, bottom up; final units)
        if ei or lw:
            X0, W0 = X.copy(), W.copy()
            for sgn in (1, -1):
                dx, dw = X0 - sgn * B.EYE0[0], W0 - B.EYE0[2]
                if ei:
                    X = X - sgn * ei * np.exp(-0.5 * ((dx / 0.11) ** 2 + (dw / 0.13) ** 2))
                if lw and not self.nolid:
                    t_off, b_off, d_t, d_b = (v / self.slope for v in lw)
                    gx = np.exp(-0.5 * (dx / 0.10) ** 2)
                    W = W - d_t * gx * np.exp(-0.5 * ((dw - t_off) / 0.035) ** 2) + d_b * gx * np.exp(-0.5 * ((dw - b_off) / 0.035) ** 2)
        nr = K["nose_r"]
        gn = np.exp(-0.5 * ((X / (0.17 * nr)) ** 2 + ((W - K["nose"]) / (0.12 * nr)) ** 2))
        yref = -0.48
        Y = np.where(Y < yref, yref + (Y - yref) * (1 - K["nose_y"] * gn), Y)
        X = X * (1 - K["nose_x"] * gn)
        W = W + K["nose_up"] * np.clip(yref - Y, 0, None) * np.exp(-0.5 * ((X / 0.12) ** 2 + ((W - K["nose"]) / 0.10) ** 2))
        ax = np.abs(X)
        cm = S(0.10, 0.26, ax) * (1 - S(0.34, 0.46, ax)) * G(W, 0.26, 0.15)
        jm = S(0.06, 0.20, ax) * (1 - S(0.36, 0.48, ax)) * G(W, 0.14, 0.09)
        X = X * (1 + K["cheek"] * cm + K["jaw"] * jm - K["chin_w"] * G(W, 0.035, 0.06))
        Y = Y - 0.020 * cm
        gch = np.exp(-0.5 * ((X / 0.14) ** 2 + ((W - 0.05) / 0.045) ** 2))
        Y = Y - K["chin_out"] * gch * (Y < 0)
        Y = Y * (1 + K["round_back"] * G(W, 0.62, 0.20) * (Y > 0))
        Wn = self.zmap(W)
        nk = K["neck"] + (1 - K["neck"]) * S(-0.10, 0.05, Wn)
        X = X * (K["sx"][0] + (K["sx"][1] - K["sx"][0]) * S(0.05, 0.60, Wn)) * nk
        Y = Y * (K["sy"][0] + (K["sy"][1] - K["sy"][0]) * S(0.10, 0.65, Wn)) * nk
        return np.stack([X, Y, Wn], -1)

    def eye(self):
        self.nolid = True                                   # the eyeball keeps its place when the lid margins move
        r = self(np.array(B.EYE0))
        self.nolid = False
        return r


# ------------------------------------------------------------------ normals: blurred only where asked
class NField:
    """Normal field of a point set blurred in 3-D (separable gaussian on a voxel grid), sampled trilinearly."""

    def __init__(self, pts, nrm, cell, sigma):
        r = int(math.ceil(3 * sigma / cell))
        self.o, self.cell = pts.min(0) - (r + 2) * cell, cell
        dims = np.ceil((pts.max(0) - self.o) / cell).astype(int) + r + 3
        g = ((pts - self.o) / cell).astype(int)
        flat = np.ravel_multi_index(g.T, dims)
        acc = np.stack([np.bincount(flat, weights=nrm[:, i], minlength=int(np.prod(dims))).reshape(dims) for i in range(3)], -1)
        k = np.exp(-0.5 * (np.arange(-r, r + 1) * cell / sigma) ** 2)
        k /= k.sum()
        for ax in range(3):
            acc = sum(w * np.roll(acc, j, axis=ax) for j, w in zip(range(-r, r + 1), k))
        self.acc = acc

    def __call__(self, P):
        g = (P - self.o) / self.cell
        i0 = np.floor(g).astype(int)
        f = g - i0
        out = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                    out = out + w[:, None] * self.acc[i0[:, 0] + dx, i0[:, 1] + dy, i0[:, 2] + dz]
        return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)


def unit(n):
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def cheek_weight(K, wp, X, W):
    """Cheeks and the under-eye area, from the jaw line to the eye line; nose, mouth and the head's rim are left alone."""
    ax, ew = np.abs(X), K["warp"]["eye_w"]
    nose_w = float(wp.zmap(K["warp"]["nose"]))
    w = S(0.075, 0.13, ax) * (1 - S(0.31, 0.37, ax)) * S(0.04, 0.12, W) * (1 - S(ew - 0.03, ew + 0.03, W))
    return w * (1 - 0.9 * np.exp(-0.5 * ((X / 0.12) ** 2 + ((W - nose_w) / 0.09) ** 2)))


# ------------------------------------------------------------------ scene
def setup(K, res):
    """Scene + warped head (baked) + 3-D eyes + closed-eye skin caps, as cf_base.setup, with the cast warp and per-character body proportions."""
    P = dict(K["P"])
    H = P["head_h"]
    z0 = (P["heads"] - 1) * H
    sc, cam = D.new_scene(res)
    base = B.load_base()
    wp = CastWarp(K["warp"])
    Pn = np.c_[base["hv"][:, 0] / B.HS, base["hv"][:, 1] / B.HS, (base["hv"][:, 2] - B.ZCHIN) / B.HS]
    Q = wp(Pn)
    stub = Q[(Q[:, 2] > -0.12) & (Q[:, 2] < -0.04)]
    dy = 0.10 - 0.5 * (stub[:, 1].min() + stub[:, 1].max())
    Q[:, 1] += dy
    rx = np.abs(stub[:, 0]).max()
    ry = 0.5 * (stub[:, 1].max() - stub[:, 1].min())
    P["neck_w"] = 2 * max(rx, ry / 0.85) / 1.15 / P["head_w"]
    V = np.c_[Q[:, 0] * H, Q[:, 1] * H, z0 + Q[:, 2] * H]
    head = B.mk_obj("head", V, B.orient(V, base["hf"]), "skin")
    B.bake(head)
    hv, hn, hfaces = B.mesh_arrays(head)
    eyes, lids = [], []
    wp.nolid = True
    ec = wp(np.array([[e["c"][0] / B.HS, e["c"][1] / B.HS, (e["c"][2] - B.ZCHIN) / B.HS] for e in base["eyes"]]))
    wp.nolid = False
    ec[:, 1] += dy
    es = K["eye_scale"]
    for k, e in enumerate(base["eyes"]):
        Ve = e["v"] / B.HS * H * es
        Fe = B.orient(Ve, e["f"])
        o = B.mk_obj("eye_%d" % k, Ve, Fe, "eye")
        o.location = (ec[k, 0] * H, ec[k, 1] * H, z0 + ec[k, 2] * H)
        eyes.append(o)
        lid = B.mk_obj("lid_%d" % k, Ve * K["lid_scale"], Fe, "skin")
        lid.location = o.location
        lid["cs_noline"] = True
        lid.hide_render = True
        lids.append(lid)
    bpy.context.view_layer.update()
    return dict(K=K, P=P, H=H, z0=z0, sc=sc, cam=cam, wp=wp, dy=dy, head=head, hv=hv, hn=hn, hfaces=hfaces, eyes=eyes, lids=lids, es=es)


def geom(name):
    K = CAST[name]
    c = setup(K, (520, 520))
    eo = B.eye_openings(c)
    wp = c["wp"]
    os.makedirs(CW, exist_ok=True)
    json.dump(dict(eyes=eo, wm=float(wp.zmap(B.MOUTH_W0)), eye=wp.eye().tolist(), nose_w=float(wp.zmap(K["warp"]["nose"]))), open("%s/%s_geom.json" % (CW, name), "w"))
    print("GEOM", name, "opening half-width", [round((max(e["xs"]) - min(e["xs"])) / 2, 3) for e in eo], "mouth W", round(float(wp.zmap(B.MOUTH_W0)), 3), "eye", wp.eye().round(3).tolist())


# ------------------------------------------------------------------ characters
def build_char(K, c):
    """Hair, face hair, glasses, body and clothes for one character; returns ctx for the render loop."""
    H, z0, hv, hn, hfaces, head = c["H"], c["z0"], c["hv"], c["hn"], c["hfaces"], c["head"]
    bvh = BVHTree.FromPolygons([tuple(v) for v in hv], hfaces)
    up = hv[((hv[:, 2] - z0) / H > 0.40) & ((hv[:, 2] - z0) / H < 0.90)]
    surf_c = (0.0, float(0.5 * (up[:, 1].min() + up[:, 1].max())), z0 + 0.55 * H)
    ctx = dict(c, bvh=bvh, c=np.array(surf_c), surf=B.Surf(bvh, surf_c, H, z0))
    name = K["name"]
    ctx["parts"] = dict(kid=PT.hair_kid, grandpa=lambda x: PT.hair_grandpa(x) + PT.brows_bushy(x) + PT.beard(x) + PT.glasses(x), neighbor=PT.hair_neighbor)[name](ctx)
    if BODIES:
        import cf_cast_body as BD  # noqa: E402
        ctx["parts"] += BD.build(K, c, ctx)
        for o in bpy.data.objects:
            if o.name.startswith("glass_"):
                o["cs_noselfshadow"] = True
        bpy.context.view_layer.update()
        return ctx
    body, zc = D2.build_body2(c["P"], H, z0)
    for nm in [o.name for o in bpy.data.objects if o.name == "neck" or (name != "kid" and o.name.endswith("_stripes"))]:
        bpy.data.objects.remove(bpy.data.objects[nm])
    byname = {o.name: o for o in bpy.data.objects}
    cl = K.get("cloth")
    if name == "grandpa":
        for n in ("shirt", "sleeve_1", "sleeve_-1"):
            PT.recolor(byname[n], cl["shirt"])
        PT.recolor(byname["collar"], cl["collar"])
        ctx["parts"] += PT.vest(ctx, byname["shirt"], zc, cl["vest"], cl["shirt"])
    elif name == "neighbor":
        for n in ("shirt", "sleeve_1", "sleeve_-1", "collar"):
            PT.recolor(byname[n], cl["top"])
        ctx["parts"] += PT.apron(ctx, byname["shirt"], zc, cl["apron"])
    for o in bpy.data.objects:
        if o.name.startswith(("glass_",)):
            o["cs_noselfshadow"] = True
    ctx["zc"] = zc
    bpy.context.view_layer.update()
    return ctx


def flat_normals(ctx, K, laugh):
    """Per-vertex normals for the head: cheeks blurred (all frames), the eye sockets flattened to the skin normal around the eye (laughing frames: the closed lid is one clean arc on one tone)."""
    hv, hn, H, z0, wp = ctx["hv"], ctx["hn"], ctx["H"], ctx["z0"], ctx["wp"]
    X, W = hv[:, 0] / H, (hv[:, 2] - z0) / H
    N = hn.copy()
    fld = NField(hv, hn, 0.02 * H, 0.085 * H)
    w = (cheek_weight(K, wp, X, W) * K["cheek_flat"] * S(0.05, -0.30, hn[:, 1]))[:, None]
    N = unit((1 - w) * N + w * fld(hv))
    nv = []
    for o in ctx["eyes"]:
        near = (np.abs(hv[:, 0] - o.location[0]) < 0.16 * H) & (np.abs(hv[:, 2] - o.location[2]) < 0.16 * H) & (hn[:, 1] < -0.3)
        nv.append(unit((hn[near].mean(0) if near.any() else np.array([0, -1.0, 0]))[None])[0])
        if laugh:
            d = np.hypot(X - o.location[0] / H, W - (o.location[2] - z0) / H)
            we = (1 - S(0.10, 0.20, d))[:, None] * S(0.0, -0.25, hn[:, 1])[:, None]
            N = unit((1 - we) * N + we * nv[-1][None])
    return N, nv


def set_normals(head, N):
    head.data.normals_split_custom_set_from_vertices([tuple(float(x) for x in n) for n in N])


# ------------------------------------------------------------------ render
def render(name):
    sys.path.insert(0, D.BENCH)
    import apply_style as A  # noqa: E402
    import cs_materials as CM  # noqa: E402
    import cs_util as U  # noqa: E402
    K = CAST[name]
    D2.SKIN.update(lit=K["skin"][0], shade=K["skin"][1])
    D2.HAIR.update(K["hair"])
    B.EYE_COL["iris"] = K["iris"]
    B.EYE_COL["ink"] = K["ink"]
    res = (520, 520)
    c = setup(K, res)
    ctx = build_char(K, c)
    P, H, z0, sc, cam, wp, head, hv, hn, eyes, lids, es = (c[k] for k in ("P", "H", "z0", "sc", "cam", "wp", "head", "hv", "hn", "eyes", "lids", "es"))
    imgs = {}
    for e in EMOS:
        for tag in ("", "_beard"):
            p = "%s/%s/%s%s.png" % (TEXD, name, e, tag)
            if os.path.exists(p):
                im = bpy.data.images.load(p)
                im.alpha_mode = "STRAIGHT"
                im.use_fake_user = True
                imgs[e + tag] = im
    St = D.style(U)
    thr = St["shading"]["threshold_low"] + (max(St["shading"]["threshold_high"], St["shading"]["threshold_low"] + 0.05) - St["shading"]["threshold_low"]) / max(St["shading"]["steps"], 1)
    emats = {"neutral": B.eye_mat("eye_n", 14.5, thr), "laugh": B.eye_mat("eye_l", 14.5, thr)}
    fmats = {e: B.face_mat("face_" + e, imgs[e], H, z0, thr) for e in EMOS}
    N_by_emo, nvs = {}, None
    for e in EMOS:
        N_by_emo[e], nv = flat_normals(ctx, K, e == "laugh")
        nvs = nv
    cmats = [B.face_mat("cap_%d" % k, imgs["laugh"], H, z0, thr, nvs[k]) for k in range(2)]
    beard = next((o for o in ctx["parts"] if o.name == "hair_beard"), None)
    keep = dict(D2.SKIN)
    D2.SKIN.update(lit=K["hair"]["lit"], shade=K["hair"]["shade"])          # the beard is shaded in hair tones, with the mouth projected on it
    bmats = {e: B.face_mat("beard_" + e, imgs[e + "_beard"], H, z0, thr) for e in EMOS} if beard is not None else {}
    D2.SKIN.update(keep)
    ground = [o for o in sc.objects if o.name == "ground"][0]
    os.makedirs(FR, exist_ok=True)
    info = {}
    for vname, caz, kaz, gaze in VIEWS:
        a = math.radians(caz)
        target = Vector((0, 0.04 * H, z0 + H * K.get("fz", FZ)))
        d = FH * H / 0.4234
        cam.location = target + Vector((math.sin(a) * d, -math.cos(a) * d, 0.03 * d))
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        bpy.context.view_layer.update()
        sc.camera = cam
        St["light"]["overrides"]["key"].update(azimuth=kaz, elevation=D2.KEY_EL)
        for o in eyes:
            o.rotation_euler = (0, 0, math.radians(gaze))
        for emo in EMOS:
            if vname == "profile" and emo != "neutral":
                continue
            closed = emo == "laugh"
            for o in eyes:
                o.hide_render = closed
            for o in lids:
                o.hide_render = not closed
            set_normals(head, N_by_emo[emo])
            CM.restore_materials(sc)
            A.apply_style(sc, St, 24)
            D2.patch_materials(sc, St)
            for o in eyes:
                o.material_slots[0].material = emats[emo]
            head.material_slots[0].material = fmats[emo]
            for o, cm in zip(lids, cmats):
                o.material_slots[0].material = cm
            if beard is not None:
                beard.material_slots[0].material = bmats[emo]
            sc.render.filepath = "%s/%s_%s_%s.png" % (FR, name, vname, emo)
            bpy.ops.render.render(write_still=True)
        info[vname] = view_info(ctx, sc, cam, res, FH)
    silhouettes(ctx, name, St)
    json.dump(info, open("%s/info_%s.json" % (CW, name), "w"))
    print("RENDER done", name, "dy", round(c["dy"], 3), "neck_w", round(P["neck_w"], 3), "glass_y", ctx.get("glass_y"))


def view_info(ctx, sc, cam, res, fh):
    hv, hn, H, z0, wp, es = ctx["hv"], ctx["hn"], ctx["H"], ctx["z0"], ctx["wp"], ctx["es"]
    look = np.array(cam.location) - hv
    face = hv[(hn * look).sum(1) / np.linalg.norm(look, axis=1) > 0.15]
    face = face[((face[:, 2] - z0) / H > 0.10) & ((face[:, 2] - z0) / H < 0.72)]
    r_eye = 0.5 * H * es * 0.2438
    er = []
    for o in ctx["eyes"]:
        c0 = np.array(o.location)
        p = B.project_np(sc, cam, [c0, c0 + np.array(cam.matrix_world.to_3x3() @ Vector((r_eye, 0, 0)))])
        er.append([p[0].tolist(), float(abs(p[1][0] - p[0][0]))])
    mrow = B.project_np(sc, cam, [(0.0, 0.0, z0 + float(wp.zmap(B.MOUTH_W0)) * H)])[0].tolist()
    heads = [o for o in sc.objects if o.name.startswith(("hair_", "glass_")) or o.name == "head"]
    return dict(hull=B.project_np(sc, cam, face).tolist(), eyes=er, mouth_px=mrow, contour_skin=B.contour(B.project_np(sc, cam, hv), res[1]),
                contour_all=B.contour(B.project_np(sc, cam, np.vstack([B.mesh_arrays(o)[0] for o in heads])), res[1]), px_per_H=res[0] / fh)


def silhouettes(ctx, name, St):
    """Black on white, no style/lines: front and 3/4 (for the silhouette sheet and pairwise IoU)."""
    sc, cam, H, z0 = ctx["sc"], ctx["cam"], ctx["H"], ctx["z0"]
    blk = bpy.data.materials.new("sil_black")
    blk.use_nodes = True
    nt = blk.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs["Color"].default_value = (0, 0, 0, 1)
    nt.links.new(em.outputs[0], out.inputs[0])
    w = bpy.data.worlds.new("sil_world")
    w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (1, 1, 1, 1), 1.0
    sc.world = w
    sc.view_settings.view_transform = "Standard"
    sc.render.use_freestyle = False
    for o in sc.objects:
        if o.type == "MESH":
            if o.name == "ground" or o.name.startswith("cs_"):
                o.hide_render = True
            else:
                for sl in o.material_slots:
                    sl.material = blk
    for o in ctx["eyes"]:
        o.hide_render = False
    for o in ctx["lids"]:
        o.hide_render = True
    for tag, Hf in (("sil", H), ("silabs", 0.29)):          # sil: framed by own head height; silabs: one camera for the whole cast (real relative sizes), chins aligned
        for vname, caz, kaz, gaze in VIEWS[:2]:
            a = math.radians(caz)
            target = Vector((0, 0.04 * Hf, z0 + Hf * FZ))
            d = FH * Hf / 0.4234
            cam.location = target + Vector((math.sin(a) * d, -math.cos(a) * d, 0.03 * d))
            cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
            bpy.context.view_layer.update()
            sc.render.filepath = "%s/%s_%s_%s.png" % (FR, tag, name, vname)
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if bpy is not None:
        a = sys.argv[sys.argv.index("--") + 1:]
        os.makedirs(CW, exist_ok=True)
        {"geom": geom, "render": render}[a[0]](a[1])
