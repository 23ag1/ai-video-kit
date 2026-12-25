"""v7 bodies: three designed, clothed figures (grandpa = rectangle, neighbour = long S + A-line, kid = circle) built from lofted cross-sections along designed paths,
unioned by voxel remesh (garments ARE the outer surface), labelled by nearest source part, textured by per-part cylindrical UVs, rigged with distance-kernel weights.
Run: Blender -b -P bodies_v7.py -- out.blend [names...]
Frame: faces -Y, +Z up, character's left = +X, rows below are in HEAD UNITS (H) and scaled by each character's H."""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FORM = os.path.dirname(HERE)
BENCH = os.path.dirname(FORM)
for p in (HERE, FORM, BENCH):
    if p not in sys.path:
        sys.path.insert(0, p)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import v7_geom as G  # noqa: E402
from v7_geom import S01, Loft  # noqa: E402

PI = math.pi


# ------------------------------------------------------------------ offset (thickness / fold) helpers; arguments sn (n,1) in 0..1 along the path, th (1,m) ring angle (pi/2 = front)
def lip(sn, pos, w, amp):
    return amp * np.exp(-((sn - pos) / w) ** 2)


def ang(th, c):
    return np.abs(np.angle(np.exp(1j * (th - c))))


def frontw(th, w):
    return S01(w + 0.3, w - 0.3, ang(th, PI / 2))


# ------------------------------------------------------------------ materials
def _c(h):
    return G.hex_rgb(h)


MATS = {
    "g_skin": dict(role="skin", hex="#E2A383", rough=0.55),
    "g_shirt": dict(role="cloth", hex="#EDE0C2", tex=lambda: G.tex_plain(_c("#EDE0C2")), tile=(0.07, 0.07)),
    "g_vest": dict(role="cloth", hex="#7B4A2A", tex=lambda: G.tex_knit(_c("#8A5632")), tile=(0.07, 0.126)),
    "g_cord": dict(role="cloth", hex="#6A6034", tex=lambda: G.tex_cord(_c("#6F6436")), tile=(0.07, 0.10)),
    "g_shoe": dict(role="shoe", hex="#4B3123", rough=0.45),
    "n_skin": dict(role="skin", hex="#744529", rough=0.5),
    "n_dress": dict(role="cloth", hex="#7C2D57", tex=lambda: G.tex_print(_c("#7C2D57"), _c("#F0D9B8"), _c("#E8B04A")), tile=(0.09, 0.09)),
    "n_apron": dict(role="cloth", hex="#F0E4CA", tex=lambda: G.tex_apron(_c("#F0E4CA")), tile=(0.09, 0.09)),
    "n_shoe": dict(role="shoe", hex="#4A2B2E", rough=0.5),
    "k_skin": dict(role="skin", hex="#F0BC97", rough=0.55),
    "k_tee": dict(role="cloth", hex="#D9372E", tex=lambda: G.tex_stripe(_c("#D8362D"), _c("#F6EFE3")), tile=(0.1, 0.07)),
    "k_rib": dict(role="cloth", hex="#D9372E", tex=lambda: G.tex_knit(_c("#D6362D")), tile=(0.07, 0.126)),
    "k_denim": dict(role="cloth", hex="#2F63B0", tex=lambda: G.tex_denim(_c("#3067B5")), tile=(0.08, 0.08)),
    "k_sock": dict(role="cloth", hex="#F2F0EA", tex=lambda: G.tex_knit(_c("#F2F0EA")), tile=(0.07, 0.126)),
    "k_sneaker": dict(role="shoe", hex="#F4F2EC", rough=0.5),
    "k_toe": dict(role="shoe", hex="#D9372E", rough=0.45),
    "prop_pot": dict(role="prop", hex="#8DB7C3", rough=0.3),
    "prop_basket": dict(role="prop", hex="#B98B52", rough=0.8),
    "prop_bun": dict(role="prop", hex="#D39A4A", rough=0.7),
}
_MC = {}


def get_mat(name):
    if name not in _MC:
        d = MATS[name]
        img = G.make_image("img_" + name, d["tex"]()) if d.get("tex") else None
        _MC[name] = G.make_material(name, d["hex"], img, d.get("rough", 0.8))
    return _MC[name]


# ------------------------------------------------------------------ character designs (rows [x, y, z, rx, ry] in H; mirror=True -> L (+x) and R (-x))
def grandpa():
    H = 0.40
    vneck = lambda sn, th: -H * 0.0 * S01(0.80, 0.88, sn) * S01(0.72 * np.clip((sn - 0.80) / 0.20, 0, 1) + 0.10, 0.72 * np.clip((sn - 0.80) / 0.20, 0, 1) - 0.10, ang(th, PI / 2))
    vest = lambda sn, th: H * (lip(sn, 0, 0.04, 0.032) + 0.018 * np.sin(4 * th + 1.0) * np.exp(-((sn - 0.25) / 0.2) ** 2)) + vneck(sn, th)
    sleeve = lambda sn, th: H * (lip(sn, 0.97, 0.035, 0.052) + lip(sn, 0.83, 0.05, 0.02) + 0.012 * np.sin(3 * th) * np.exp(-((sn - 0.6) / 0.2) ** 2))
    pants = lambda sn, th: H * (lip(sn, 1.0, 0.03, 0.03) + 0.028 * np.exp(-((sn - 0.5) / 0.08) ** 2) * (0.4 + 0.6 * frontw(th, 1.3)) + 0.012 * np.sin(2 * th + 0.5) * S01(0.25, 0.55, sn))
    return dict(
        name="grandpa", H=H, hand_len=0.78, head_w=0.82, neck=(0, -0.22, 2.70), chest_z=2.30, waist_z=1.85, sh=(0.85, 2.52),
        parts=[
            dict(n="shirt_torso", mat="g_shirt", rows=[(0, 0, 1.40, .56, .33), (0, 0, 1.62, .60, .34), (0, -.015, 1.92, .60, .33), (0, -.055, 2.2, .76, .36), (0, -.10, 2.42, .84, .37), (0, -.15, 2.58, .74, .32), (0, -.19, 2.66, .40, .25)], cand=["hips", "spine", "chest", "neck"]),
            dict(n="vest", mat="g_vest", rows=[(0, 0, 1.72, .64, .365), (0, -.015, 2.0, .64, .355), (0, -.055, 2.22, .80, .385), (0, -.10, 2.42, .88, .395), (0, -.15, 2.56, .76, .34), (0, -.19, 2.64, .56, .28)], offs=vest, cand=["hips", "spine", "chest", "neck"]),
            dict(n="collar", mat="g_shirt", rows=[(0, -.18, 2.60, .34, .33), (0, -.20, 2.66, .31, .30), (0, -.22, 2.74, .285, .285)], offs=lambda sn, th: H * lip(sn, 1.0, 0.1, 0.02), cand=["chest", "neck", "head"]),
            dict(n="neck", mat="g_skin", rows=[(0, -.14, 2.5, .30, .28), (0, -.20, 2.65, .27, .27), (0, -.23, 2.78, .26, .26)], cand=["chest", "neck", "head"]),
            dict(n="pelvis", mat="g_cord", rows=[(0, 0, 2.04, .625, .345), (0, 0, 1.9, .625, .345), (0, 0, 1.6, .62, .35), (0, 0, 1.40, .60, .34), (0, 0, 1.25, .54, .30)], offs=lambda sn, th: H * lip(sn, 0, 0.05, 0.02), cand=["hips", "spine", "thigh.L", "thigh.R"]),
            dict(n="leg", mat="g_cord", mirror=True, rows=[(.34, 0, 1.58, .31, .31), (.34, -.01, 1.2, .295, .30), (.34, -.03, .82, .255, .26), (.34, 0, .5, .235, .24), (.34, .02, .30, .225, .23)], offs=pants, cand=["hips", "thigh.S", "shin.S", "foot.S"]),
            dict(n="shoe", mat="g_shoe", mirror=True, F=(0, 0, 1), rows=[(.34, .20, .17, .19, .17), (.34, -.05, .155, .215, .155), (.34, -.40, .125, .215, .125), (.34, -.66, .10, .15, .095)], cand=["shin.S", "foot.S"]),
            dict(n="sleeve", mat="g_shirt", mirror=True, rows=[(.73, -.10, 2.64, .09, .09), (.77, -.09, 2.52, .22, .22), (.85, -.08, 2.3, .21, .21), (.95, -.06, 2.05, .19, .19), (1.00, -.04, 1.90, .19, .19)], offs=sleeve, cand=["chest", "clavicle.S", "upper_arm.S", "forearm.S"]),
            dict(n="forearm", mat="g_skin", mirror=True, wrist=True, rows=[(1.00, -.04, 2.0, .15, .15), (1.02, -.04, 1.7, .135, .13), (1.04, -.05, 1.45, .10, .11)], cand=["clavicle.S", "upper_arm.S", "forearm.S", "hand.S"]),
        ],
        bones=[("hips", (0, 0, 1.50), (0, 0, 1.85), "root"), ("spine", (0, -.015, 1.85), (0, -.07, 2.30), "hips"), ("chest", (0, -.07, 2.30), (0, -.16, 2.60), "spine"),
               ("neck", (0, -.17, 2.60), (0, -.22, 2.70), "chest"), ("head", (0, -.22, 2.70), (0, -.22, 3.70), "neck"),
               ("clavicle.S", (0, -.13, 2.55), (.68, -.10, 2.52), "chest"), ("upper_arm.S", (.77, -.09, 2.50), (1.00, -.04, 1.92), "clavicle.S"), ("forearm.S", (1.00, -.04, 1.92), None, "upper_arm.S"),
               ("thigh.S", (.34, 0, 1.55), (.34, -.03, .82), "hips"), ("shin.S", (.34, -.03, .82), (.34, .02, .30), "thigh.S"), ("foot.S", (.34, .02, .28), (.34, -.66, .10), "shin.S")],
    )


def neighbour():
    H = 0.34
    skirt = lambda sn, th: H * ((0.012 + 0.03 * sn) * np.sin(6 * th + 2.2 * sn) * S01(0.0, 0.25, sn) + lip(sn, 1.0, 0.03, 0.035))
    bodice = lambda sn, th: H * lip(sn, 1.0, 0.05, 0.022)
    apw = lambda sn: 0.5 + 0.38 * S01(0.0, 0.4, sn)
    def apron(sn, th):
        fw = frontw(th, apw(sn))
        return H * (-0.004 - 0.012 * (1 - fw) + 0.028 * fw + fw * (lip(sn, 1.0, 0.03, 0.02) + lip(sn, 0.0, 0.03, 0.012)))
    sleeve = lambda sn, th: H * (lip(sn, 1.0, 0.05, 0.02) + 0.03 * np.exp(-((sn - 0.7) / 0.2) ** 2))
    return dict(
        name="neighbour", H=H, hand_len=0.78, head_w=0.72, neck=(0, -.06, 3.88), chest_z=3.42, waist_z=2.95, sh=(0.50, 3.62),
        parts=[
            dict(n="bodice", mat="n_dress", rows=[(0, 0, 2.40, .44, .29), (0, 0, 2.65, .38, .27), (0, -.01, 2.95, .30, .235), (0, -.02, 3.20, .37, .25), (0, -.03, 3.42, .43, .27), (0, -.04, 3.60, .40, .24), (0, -.05, 3.70, .24, .19)], offs=bodice, cand=["hips", "spine", "chest", "neck"]),
            dict(n="skirt", mat="n_dress", rows=[(0, 0, 2.98, .31, .245), (0, 0, 2.70, .42, .275), (0, 0, 2.30, .55, .35), (0, 0, 1.80, .70, .50), (0, 0, 1.40, .84, .62), (0, 0, 1.0, .95, .74)], offs=skirt, cand=["hips", "spine"]),
            dict(n="apron", mat="n_apron", rows=[(0, -.03, 3.42, .43, .27), (0, -.02, 3.2, .37, .25), (0, -.01, 2.95, .30, .235), (0, 0, 2.70, .42, .275), (0, 0, 2.30, .55, .35), (0, 0, 1.80, .70, .50), (0, 0, 1.45, .80, .58)], offs=apron, cand=["hips", "spine", "chest"]),
            dict(n="apron_band", mat="n_apron", rows=[(0, -.01, 2.88, .31, .245), (0, 0, 3.02, .31, .245)], offs=lambda sn, th: H * 0.022, cand=["hips", "spine"]),
            dict(n="neck", mat="n_skin", rows=[(0, -.02, 3.45, .19, .19), (0, -.04, 3.72, .16, .16), (0, -.06, 3.92, .15, .15)], cand=["chest", "neck", "head"]),
            dict(n="leg", mat="n_skin", mirror=True, rows=[(.20, 0, 2.45, .21, .21), (.20, -.03, 1.9, .17, .18), (.20, -.02, 1.3, .135, .14), (.20, .02, .8, .125, .13), (.20, .02, .30, .085, .09), (.20, .02, .2, .08, .085)], cand=["hips", "thigh.S", "shin.S", "foot.S"]),
            dict(n="shoe", mat="n_shoe", mirror=True, F=(0, 0, 1), rows=[(.20, .16, .10, .12, .10), (.20, -.05, .085, .135, .085), (.20, -.35, .07, .135, .07), (.20, -.58, .06, .10, .055)], cand=["shin.S", "foot.S"]),
            dict(n="sleeve", mat="n_dress", mirror=True, rows=[(.45, 0, 3.74, .07, .07), (.48, 0, 3.64, .165, .165), (.53, 0, 3.35, .13, .13), (.58, 0, 3.10, .12, .12)], offs=sleeve, cand=["chest", "clavicle.S", "upper_arm.S", "forearm.S"]),
            dict(n="forearm", mat="n_skin", mirror=True, wrist=True, rows=[(.58, 0, 3.2, .105, .105), (.60, -.01, 2.85, .09, .09), (.62, -.02, 2.45, .07, .065)], cand=["clavicle.S", "upper_arm.S", "forearm.S", "hand.S"]),
        ],
        bones=[("hips", (0, 0, 2.35), (0, 0, 2.90), "root"), ("spine", (0, -.01, 2.90), (0, -.03, 3.40), "hips"), ("chest", (0, -.03, 3.40), (0, -.05, 3.68), "spine"),
               ("neck", (0, -.05, 3.68), (0, -.06, 3.88), "chest"), ("head", (0, -.06, 3.88), (0, -.06, 4.88), "neck"),
               ("clavicle.S", (0, -.04, 3.62), (.40, -.01, 3.62), "chest"), ("upper_arm.S", (.48, 0, 3.60), (.58, 0, 3.02), "clavicle.S"), ("forearm.S", (.58, 0, 3.02), None, "upper_arm.S"),
               ("thigh.S", (.20, 0, 2.45), (.20, -.03, 1.3), "hips"), ("shin.S", (.20, -.03, 1.3), (.20, .02, .30), "thigh.S"), ("foot.S", (.20, .02, .26), (.20, -.58, .06), "shin.S")],
    )


def kid():
    H = 0.35
    tee = lambda sn, th: H * (lip(sn, 0, 0.04, 0.016) + 0.012 * np.sin(5 * th) * np.exp(-((sn - 0.35) / 0.2) ** 2))
    shorts = lambda sn, th: H * (lip(sn, 1.0, 0.04, 0.018) + 0.010 * np.sin(3 * th + 1) * S01(0.2, 0.5, sn))
    return dict(
        name="kid", H=H, hand_len=0.70, head_w=0.90, neck=(0, -.04, 2.18), chest_z=1.85, waist_z=1.55, sh=(0.42, 2.0),
        parts=[
            dict(n="tee", mat="k_tee", rows=[(0, 0, 1.45, .33, .255), (0, 0, 1.55, .33, .245), (0, -.01, 1.85, .37, .27), (0, -.02, 2.02, .34, .24), (0, -.03, 2.14, .25, .20), (0, -.04, 2.22, .17, .165)], offs=tee, cand=["hips", "spine", "chest", "neck"]),
            dict(n="collar", mat="k_rib", rows=[(0, -.04, 2.14, .21, .19), (0, -.05, 2.22, .19, .175), (0, -.055, 2.27, .18, .17)], offs=lambda sn, th: H * lip(sn, 1.0, 0.1, 0.015), cand=["chest", "neck", "head"]),
            dict(n="neck", mat="k_skin", rows=[(0, -.03, 2.0, .14, .14), (0, -.04, 2.2, .125, .125), (0, -.045, 2.26, .12, .12)], cand=["chest", "neck", "head"]),
            dict(n="shorts", mat="k_denim", rows=[(0, 0, 1.60, .355, .26), (0, 0, 1.45, .355, .265), (0, 0, 1.30, .34, .26), (0, 0, 1.15, .30, .24)], offs=lambda sn, th: H * lip(sn, 0, 0.05, 0.015), cand=["hips", "spine", "thigh.L", "thigh.R"]),
            dict(n="shortleg", mat="k_denim", mirror=True, rows=[(.17, 0, 1.42, .19, .195), (.17, 0, 1.2, .175, .18), (.17, 0, 1.0, .17, .175), (.17, 0, .88, .165, .17)], offs=shorts, cand=["hips", "thigh.S", "shin.S"]),
            dict(n="leg", mat="k_skin", mirror=True, rows=[(.17, 0, 1.1, .15, .15), (.17, -.01, .78, .115, .115), (.17, .01, .5, .09, .09), (.17, .01, .28, .085, .085)], cand=["hips", "thigh.S", "shin.S", "foot.S"]),
            dict(n="sock", mat="k_sock", mirror=True, rows=[(.17, .01, .54, .10, .10), (.17, .01, .3, .10, .10)], offs=lambda sn, th: H * lip(sn, 0, 0.08, 0.018), cand=["shin.S", "foot.S"]),
            dict(n="sneaker", mat="k_sneaker", mirror=True, F=(0, 0, 1), rows=[(.17, .19, .165, .185, .165), (.17, -.05, .15, .205, .15), (.17, -.40, .125, .21, .125), (.17, -.65, .098, .155, .093)], cand=["shin.S", "foot.S"]),
            dict(n="toecap", mat="k_toe", mirror=True, F=(0, 0, 1), rows=[(.17, -.46, .128, .216, .133), (.17, -.55, .117, .212, .123), (.17, -.655, .100, .159, .097)], cand=["shin.S", "foot.S"]),
            dict(n="sleeve", mat="k_tee", mirror=True, rows=[(.38, -.01, 2.12, .06, .06), (.42, -.01, 2.0, .115, .115), (.47, 0, 1.88, .108, .108), (.52, 0, 1.74, .104, .104)], offs=lambda sn, th: H * lip(sn, 1.0, 0.05, 0.012), cand=["chest", "clavicle.S", "upper_arm.S", "forearm.S"]),
            dict(n="forearm", mat="k_skin", mirror=True, wrist=True, rows=[(.52, 0, 1.9, .095, .095), (.55, 0, 1.64, .08, .078), (.59, -.02, 1.30, .06, .058)], cand=["clavicle.S", "upper_arm.S", "forearm.S", "hand.S"]),
        ],
        bones=[("hips", (0, 0, 1.25), (0, 0, 1.55), "root"), ("spine", (0, -.005, 1.55), (0, -.015, 1.85), "hips"), ("chest", (0, -.015, 1.85), (0, -.03, 2.12), "spine"),
               ("neck", (0, -.035, 2.12), (0, -.04, 2.18), "chest"), ("head", (0, -.04, 2.18), (0, -.04, 3.18), "neck"),
               ("clavicle.S", (0, -.03, 2.10), (.30, -.01, 2.02), "chest"), ("upper_arm.S", (.42, -.01, 2.0), (.55, 0, 1.64), "clavicle.S"), ("forearm.S", (.55, 0, 1.64), None, "upper_arm.S"),
               ("thigh.S", (.17, 0, 1.28), (.17, 0, .78), "hips"), ("shin.S", (.17, 0, .78), (.17, .01, .3), "thigh.S"), ("foot.S", (.17, .01, .27), (.17, -.65, .10), "shin.S")],
    )


CHARS = {"grandpa": grandpa, "neighbour": neighbour, "kid": kid}
HAND_REST = {"fingers": [22, 28, 34, 38], "thumb": (6, 8)}
HAND_KEYS = {
    "wave": {"fingers": [3, 2, 4, 8], "thumb": (-8, 0)},
    "grip": {"fingers": [98, 102, 106, 104], "thumb": (30, 28)},
    "cup": {"fingers": [8, 10, 13, 16], "thumb": (6, 4)},
    "hold": {"fingers": [30, 34, 38, 42], "thumb": (14, 10)},
    "point": {"fingers": [0, 95, 100, 100], "thumb": (10, 10)},
}


# ------------------------------------------------------------------ build one character
def hand_geometry(C, s, side):
    import cf_cast_hand as CH
    h = CH.load()
    sg = 1 if side == "L" else -1
    return CH, h


def build_char(name, voxel_f=0.017):
    C = CHARS[name]()
    zm = C.get("zmap")
    if zm:                                                         # optional piecewise z remap (e.g. longer kid legs) applied to rows, bones and key heights
        C = dict(C)
        C["parts"] = [dict(p, rows=[(r[0], r[1], zm(r[2]), r[3], r[4]) for r in p["rows"]]) for p in C["parts"]]
        C["bones"] = [(n_, (h_[0], h_[1], zm(h_[2])), None if t_ is None else (t_[0], t_[1], zm(t_[2])), par_) for (n_, h_, t_, par_) in C["bones"]]
        C["neck"] = (C["neck"][0], C["neck"][1], zm(C["neck"][2]))
        C["chest_z"], C["waist_z"] = zm(C["chest_z"]), zm(C["waist_z"])
        C["sh"] = (C["sh"][0], zm(C["sh"][1]))
        if "crotch" in C:
            C["crotch"] = zm(C["crotch"])
    H = C["H"]
    import cf_cast_hand as CH
    hd = CH.load()
    s = C["hand_len"] * H / float(-hd["V"][:, 2].min())
    R = hd["V"][hd["ring"]]
    wdx, wdy = (R[:, 0].max() - R[:, 0].min()) / 2 * s, (R[:, 1].max() - R[:, 1].min()) / 2 * s     # wide (thumb) axis, thin (palm) axis
    print("[%s] H=%.3f hand scale %.3f wrist half dims %.3f x %.3f" % (name, H, s, wdx, wdy))
    parts = []
    wrist = {}
    for pd in C["parts"]:
        sides = [(1, "L"), (-1, "R")] if pd.get("mirror") else [(1, "")]
        for sg, sd in sides:
            rows = np.array(pd["rows"], float) * H
            rows[:, 0] *= sg
            if pd.get("wrist"):
                cw, cp = rows[-1, :3].copy(), rows[-2, :3]
                d = (cw - cp) / np.linalg.norm(cw - cp)
                rows[-1, 3], rows[-1, 4] = 0.97 * wdy, 0.97 * wdx
                rows = np.vstack([rows, np.r_[cw + d * 0.14 * H, 0.84 * wdy, 0.84 * wdx]])
                wrist[sd] = cw
            offs = pd.get("offs")
            lf = Loft(rows, F=pd.get("F", (0, -1, 0)), step=0.025 * H, offs=offs)
            circ = 2 * PI * np.sqrt((lf.rx ** 2 + lf.ry ** 2) / 2)
            tu, tv = MATS[pd["mat"]].get("tile", (0.1, 0.1))
            nu = np.maximum(1, np.round(circ / tu)).astype(int)
            cand = [c.replace("S", sd) if c.endswith(".S") else c for c in pd["cand"]]
            parts.append(dict(n=pd["n"] + (("." + sd) if sd else ""), mat=pd["mat"], lf=lf, nu=nu, tv=tv, cand=cand))
    # --- union
    off, Vs, Ts, OW = 0, [], [], []
    for i, p in enumerate(parts):
        Vs.append(p["lf"].V)
        Ts.append(p["lf"].tris + off)
        OW.append(np.full(len(p["lf"].V), i))
        off += len(p["lf"].V)
    SV, ST, SO = np.vstack(Vs), np.vstack(Ts), np.concatenate(OW)
    V, T = G.voxel_union(SV, ST, voxel_f * H)
    E = G.edges_of(T)
    V = G.taubin(V, E, it=8)
    print("[%s] source verts %d -> remesh verts %d tris %d" % (name, len(SV), len(V), len(T)))
    kd = KDTree(len(SV))
    for i, q in enumerate(SV):
        kd.insert(q, i)
    kd.balance()
    PR = {"shirt_torso": 0.5, "tee": 0.5, "vest": 2, "collar": 2, "apron": 2, "apron_band": 2, "toecap": 2}
    prio = np.array([0 if MATS[p["mat"]]["role"] == "skin" else PR.get(p["n"].split(".")[0], 1) for p in parts])
    vox = voxel_f * H
    pid = np.empty(len(V), int)
    for k, q in enumerate(V):
        hits = kd.find_n(Vector(q), 10)
        dmin = hits[0][2]
        best = max((h for h in hits if h[2] <= dmin + 1.2 * vox), key=lambda h: (prio[SO[h[1]]], -h[2]))
        pid[k] = SO[best[1]]
    npart, nv_ = len(parts), len(V)
    for _ in range(2):                                              # majority filter: clean garment boundaries
        cnt = (np.bincount(E[:, 0] * npart + pid[E[:, 1]], minlength=nv_ * npart) + np.bincount(E[:, 1] * npart + pid[E[:, 0]], minlength=nv_ * npart)).reshape(nv_, npart).astype(float)
        cnt[np.arange(nv_), pid] += 2.5
        pid = cnt.argmax(1)
    f0, f1, f2 = pid[T[:, 0]], pid[T[:, 1]], pid[T[:, 2]]
    fpid = np.where((f0 == f1) | (f0 == f2), f0, np.where(f1 == f2, f1, f0))
    # --- UVs (per face corner, per part)
    UV = np.zeros((len(T), 3, 2))
    for i, p in enumerate(parts):
        fi = np.where(fpid == i)[0]
        if not len(fi):
            continue
        P = V[T[fi]].reshape(-1, 3)
        th, sv, idx = p["lf"].uv_param(P)
        nuf = p["nu"][idx.reshape(-1, 3)[:, 0]].astype(float)
        u = (th.reshape(-1, 3) / (2 * PI)) * nuf[:, None]
        u = u - nuf[:, None] * np.round((u - u[:, :1]) / nuf[:, None])
        UV[fi, :, 0], UV[fi, :, 1] = u, sv.reshape(-1, 3) / p["tv"]
    # --- bones (metres)
    bones = {}
    for (bn, hh, tt, par) in C["bones"]:
        for sg, sd in ([(1, "L"), (-1, "R")] if bn.endswith(".S") else [(1, "")]):
            nm = bn.replace(".S", "." + sd) if sd else bn
            hv = np.array(hh, float) * H * np.array([sg, 1, 1])
            if tt is None:
                tv_ = wrist[sd]
            else:
                tv_ = np.array(tt, float) * H * np.array([sg, 1, 1])
            pn = par.replace(".S", "." + sd) if par.endswith(".S") else par
            bones[nm] = (hv, tv_, pn)
        # hand bone appended after forearm
    for sd, sg in (("L", 1), ("R", -1)):
        w = wrist[sd]
        fdir = np.array([0.03 * sg, -0.10, -1.0])
        fdir /= np.linalg.norm(fdir)
        bones["hand." + sd] = (w, w + fdir * C["hand_len"] * H * 0.55, "forearm." + sd)
    bones["root"] = (np.array([0, 0, 0.0]), np.array([0, 0, 0.12 * H]), None)
    # --- weights
    names = list(bones.keys())
    nb = len(names)
    LW = np.full((len(V), nb), -1e9)
    for i, p in enumerate(parts):
        vi = np.where(pid == i)[0]
        if not len(vi):
            continue
        for bn in p["cand"]:
            if bn not in bones:
                continue
            a, b, _ = bones[bn]
            ab = b - a
            L2 = float(ab @ ab)
            t = np.clip(((V[vi] - a) @ ab) / L2, 0, 1)
            d = np.linalg.norm(V[vi] - (a + t[:, None] * ab), axis=1)
            sig = 0.5 * math.sqrt(L2) + 0.05 * H
            LW[vi, names.index(bn)] = -(d / sig) ** 2
    LW -= LW.max(1, keepdims=True)
    W = np.exp(LW)
    W = W / W.sum(1, keepdims=True)
    W = G.smooth_field(W, E, it=4, a=0.5)
    top = np.argsort(-W, axis=1)[:, :4]
    tw = np.take_along_axis(W, top, 1)
    tw /= np.maximum(tw.sum(1, keepdims=True), 1e-9)
    # --- collection, armature
    col = bpy.data.collections.new("BODY_" + name)
    bpy.context.scene.collection.children.link(col)
    arm_d = bpy.data.armatures.new("RIG_" + name)
    arm = bpy.data.objects.new("RIG_" + name, arm_d)
    col.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    order = ["root", "hips", "spine", "chest", "neck", "head"] + [n for n in names if n not in ("root", "hips", "spine", "chest", "neck", "head")]
    for bn in order:
        hh, tt, par = bones[bn]
        eb = arm_d.edit_bones.new(bn)
        eb.head, eb.tail = Vector(hh), Vector(tt)
        eb.roll = 0.0
    for bn in order:
        par = bones[bn][2]
        if par:
            arm_d.edit_bones[bn].parent = arm_d.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    arm["H"] = H
    arm["neck"] = list(np.array(C["neck"]) * H)
    arm["head_w"] = C["head_w"]
    arm["chest_z"], arm["waist_z"] = C["chest_z"] * H, C["waist_z"] * H
    arm["sh_x"], arm["sh_z"] = C["sh"][0] * H, C["sh"][1] * H
    arm["hand_len"] = C["hand_len"] * H
    arm["crotch_z"] = C.get("crotch", 0.0) * H
    arm.display_type = "WIRE"
    # --- mesh objects per role
    roles = {}
    for mi, p in enumerate(parts):
        roles.setdefault(MATS[p["mat"]]["role"], set()).add(p["mat"])
    fmat = np.array([parts[i]["mat"] for i in fpid])
    made = []
    for role, mats in roles.items():
        mats = sorted(mats)
        fm = np.isin(fmat, mats)
        if not fm.any():
            continue
        tsel = T[fm]
        used = np.unique(tsel)
        remap = -np.ones(len(V), int)
        remap[used] = np.arange(len(used))
        Vo, To = V[used], remap[tsel]
        ob_me = G.mesh_from("%s_%s" % (name, role), Vo, To)
        ob_me.shade_smooth()
        uvl = ob_me.uv_layers.new(name="UVMap")
        uvl.data.foreach_set("uv", UV[fm].reshape(-1, 2).ravel())
        for m in mats:
            ob_me.materials.append(get_mat(m))
        ob_me.polygons.foreach_set("material_index", np.array([mats.index(m) for m in fmat[fm]]))
        ob = bpy.data.objects.new("%s_%s" % (name, role), ob_me)
        col.objects.link(ob)
        ob["cs_role"] = role
        ob.parent = arm
        md = ob.modifiers.new("Armature", "ARMATURE")
        md.object = arm
        vgs = {bn: ob.vertex_groups.new(name=bn) for bn in names}
        tu_, tw_ = top[used], tw[used]
        for k in range(len(used)):
            for j in range(4):
                if tw_[k, j] > 1e-4:
                    vgs[names[tu_[k, j]]].add([k], float(tw_[k, j]), "REPLACE")
        made.append(ob)
    # --- hands (separate objects: CC0 hand, shape-key finger presets, 100% hand bone)
    for sd, sg in (("L", 1), ("R", -1)):
        right = sd == "R"
        w = wrist[sd]
        f0 = np.array([0.03 * sg, -0.10, -1.0])
        pr = np.array([-sg, 0.0, 0.0])
        f_, p_, th_ = CH.frame(f0, pr, right)

        def mk(spec):
            Vp, info = CH.pose(spec)
            return CH.to_world(Vp, hd["rc"], w, f_, p_, th_, s), info
        det = float(np.linalg.det(np.stack([th_, p_, -f_], 1)))
        faces = [list(q) if det > 0 else list(q[::-1]) for q in hd["polys"]]
        Vr, info0 = mk(HAND_REST)
        me = bpy.data.meshes.new("%s_hand_%s" % (name, sd))
        me.from_pydata(Vr.tolist(), [], faces)
        me.update()
        me.shade_smooth()
        me.materials.append(get_mat(name[0] + "_skin"))
        ob = bpy.data.objects.new("%s_hand_%s" % (name, sd), me)
        col.objects.link(ob)
        ob["cs_role"] = "skin"
        ob.parent = arm
        md = ob.modifiers.new("Armature", "ARMATURE")
        md.object = arm
        ob.vertex_groups.new(name="hand." + sd).add(list(range(len(Vr))), 1.0, "REPLACE")
        sm = ob.modifiers.new("Subsurf", "SUBSURF")
        sm.levels, sm.render_levels = 1, 1
        ob.shape_key_add(name="Basis")
        for kn, spec in HAND_KEYS.items():
            Vk, info = mk(spec)
            k = ob.shape_key_add(name=kn)
            k.data.foreach_set("co", Vk.ravel())
            if kn == "grip":
                ob["grip_rest"] = list(CH.to_world(CH.grip_native(info, 0.011 / s)[None], hd["rc"], w, f_, p_, th_, s)[0])
        ob["palm_rest"] = list(CH.to_world(CH.palm_native()[None], hd["rc"], w, f_, p_, th_, s)[0])
        ob["hand_f"], ob["hand_p"], ob["hand_s"] = list(f_), list(p_), s
        made.append(ob)
    return arm, made


# ------------------------------------------------------------------ props
def add_props(col):
    parts = []
    body, tb = G.lathe([(.001, 0), (.055, .002), (.08, .02), (.092, .065), (.085, .11), (.06, .14), (.05, .15)], 40)
    parts.append((body, G.orient_outward(body, tb)))
    lid, tl = G.lathe([(.001, .145), (.052, .147), (.05, .158), (.03, .172), (.001, .176)], 36)
    parts.append((lid, G.orient_outward(lid, tl)))
    kn, tk = G.lathe([(.001, .172), (.016, .178), (.013, .195), (.001, .2)], 20)
    parts.append((kn, G.orient_outward(kn, tk)))
    sp = Loft(np.array([(.07, 0, .06, .026, .026), (.115, 0, .09, .02, .02), (.15, 0, .15, .015, .015), (.162, 0, .185, .012, .012)]), F=(0, 1, 0), step=.01)
    parts.append((sp.V, sp.tris))
    hd = Loft(np.array([(-.07, 0, .13, .011, .011), (-.12, 0, .14, .011, .011), (-.145, 0, .09, .011, .011), (-.12, 0, .04, .011, .011), (-.075, 0, .045, .011, .011)]), F=(0, 1, 0), step=.008)
    parts.append((hd.V, hd.tris))
    off, V, T = 0, [], []
    for v, t in parts:
        V.append(v)
        T.append(t + off)
        off += len(v)
    me = G.mesh_from("PROP_teapot", np.vstack(V), np.vstack(T))
    me.shade_smooth()
    me.materials.append(get_mat("prop_pot"))
    ob = bpy.data.objects.new("PROP_teapot", me)
    ob["cs_role"] = "prop"
    ob["bar_local"] = [-.14, 0, .09]
    col.objects.link(ob)
    # basket + buns
    bv, bt = G.lathe([(.001, 0), (.07, 0), (.118, .095), (.122, .1), (.105, .1), (.063, .015), (.001, .015)], 44)
    bt = G.orient_outward(bv, bt)
    Vs, Ts, off, mi = [bv], [bt], len(bv), [np.zeros(len(bt), int)]
    for k, (ax, ay) in enumerate([(.045, .0), (-.03, .04), (-.03, -.04), (.0, .0), (.075, .05), (-.075, .01)]):
        sv, st = G.lathe([(.001, -.034), (.03, -.02), (.037, .0), (.03, .022), (.001, .034)], 20)
        sv = sv + np.array([ax, ay, .085 + .012 * (k % 3)])
        Vs.append(sv)
        Ts.append(G.orient_outward(sv, st) + off)
        mi.append(np.ones(len(st), int))
        off += len(sv)
    me2 = G.mesh_from("PROP_basket", np.vstack(Vs), np.vstack(Ts))
    me2.shade_smooth()
    me2.materials.append(get_mat("prop_basket"))
    me2.materials.append(get_mat("prop_bun"))
    me2.polygons.foreach_set("material_index", np.concatenate(mi))
    ob2 = bpy.data.objects.new("PROP_basket", me2)
    ob2["cs_role"] = "prop"
    col.objects.link(ob2)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else os.path.expanduser("~/Desktop/cartoon-pipeline/_work/v7/bodies.blend")
    names = argv[1:] or list(CHARS)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for n in names:
        build_char(n)
    pc = bpy.data.collections.new("PROPS")
    bpy.context.scene.collection.children.link(pc)
    add_props(pc)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("SAVED", out)


if __name__ == "__main__":
    main()
