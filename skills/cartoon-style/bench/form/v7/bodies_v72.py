"""v7.2 bodies (rounded grandpa shoulders, thicker kid limbs, cleaner apron) = v7.1 + = bodies_v7 with revised designs (shorter arms, upright/open posture, kid feet -20 %, neighbour calves + shoes, apron folds, broader grandpa shoulders).
Run: Blender -b -P bodies_v71.py -- out.blend [names...]   (v7 outputs are untouched)"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import bpy  # noqa: E402

import bodies_v7 as BV  # noqa: E402
from bodies_v7 import PI, ang, frontw, lip, S01  # noqa: E402


def grandpa():
    H = 0.40
    vest = lambda sn, th: H * (lip(sn, 0, 0.09, 0.012) + 0.016 * np.sin(4 * th + 1.0) * np.exp(-((sn - 0.25) / 0.2) ** 2))
    sleeve = lambda sn, th: H * (lip(sn, 0.97, 0.035, 0.028) + lip(sn, 0.83, 0.05, 0.010) + 0.008 * np.sin(3 * th) * np.exp(-((sn - 0.6) / 0.2) ** 2))
    pants = lambda sn, th: H * (lip(sn, 1.0, 0.03, 0.03) + 0.028 * np.exp(-((sn - 0.5) / 0.08) ** 2) * (0.4 + 0.6 * frontw(th, 1.3)) + 0.012 * np.sin(2 * th + 0.5) * S01(0.25, 0.55, sn))
    return dict(
        name="grandpa", H=H, hand_len=0.66, head_w=0.82, neck=(0, -0.02, 2.70), chest_z=2.30, waist_z=1.85, sh=(0.97, 2.52), crotch=1.28,
        parts=[
            dict(n="shirt_torso", mat="g_shirt", rows=[(0, 0, 1.40, .56, .33), (0, 0, 1.62, .60, .34), (0, 0, 1.92, .60, .33), (0, -.03, 2.2, .80, .34), (0, -.06, 2.42, .88, .35), (0, -.075, 2.52, .80, .32), (0, -.088, 2.60, .66, .285), (0, -.10, 2.66, .42, .24)], cand=["hips", "spine", "chest", "neck"]),
            dict(n="vest", mat="g_vest", rows=[(0, 0, 1.72, .64, .365), (0, -.005, 2.0, .64, .355), (0, -.03, 2.22, .88, .385), (0, -.06, 2.40, .98, .40), (0, -.075, 2.52, .90, .375), (0, -.088, 2.60, .73, .33), (0, -.10, 2.65, .54, .28)], offs=vest, cand=["hips", "spine", "chest", "neck"]),
            dict(n="collar", mat="g_shirt", rows=[(0, -.09, 2.60, .34, .33), (0, -.10, 2.66, .31, .30), (0, -.11, 2.74, .285, .285)], offs=lambda sn, th: H * lip(sn, 1.0, 0.1, 0.02), cand=["chest", "neck", "head"]),
            dict(n="neck", mat="g_skin", rows=[(0, -.06, 2.5, .30, .28), (0, -.04, 2.65, .27, .27), (0, -.03, 2.78, .26, .26)], cand=["chest", "neck", "head"]),
            dict(n="pelvis", mat="g_cord", rows=[(0, 0, 2.04, .625, .345), (0, 0, 1.9, .625, .345), (0, 0, 1.6, .62, .35), (0, 0, 1.40, .60, .34), (0, 0, 1.25, .54, .30)], offs=lambda sn, th: H * lip(sn, 0, 0.05, 0.02), cand=["hips", "spine", "thigh.L", "thigh.R"]),
            dict(n="leg", mat="g_cord", mirror=True, rows=[(.34, 0, 1.58, .31, .31), (.34, -.01, 1.2, .295, .30), (.34, -.03, .82, .255, .26), (.34, 0, .5, .235, .24), (.34, .02, .30, .225, .23)], offs=pants, cand=["hips", "thigh.S", "shin.S", "foot.S"]),
            dict(n="shoe", mat="g_shoe", mirror=True, F=(0, 0, 1), rows=[(.34, .20, .17, .19, .17), (.34, -.05, .155, .215, .155), (.34, -.40, .125, .215, .125), (.34, -.66, .10, .15, .095)], cand=["shin.S", "foot.S"]),
            dict(n="sleeve", mat="g_shirt", mirror=True, rows=[(.74, -.10, 2.57, .07, .07), (.84, -.095, 2.49, .16, .16), (.90, -.09, 2.34, .175, .175), (.96, -.08, 2.14, .152, .152), (.99, -.075, 2.04, .148, .148)], offs=sleeve, cand=["chest", "clavicle.S", "upper_arm.S", "forearm.S"]),
            dict(n="forearm", mat="g_skin", mirror=True, wrist=True, rows=[(.95, -.08, 2.14, .145, .145), (.99, -.075, 1.95, .135, .13), (1.03, -.085, 1.62, .10, .11)], cand=["clavicle.S", "upper_arm.S", "forearm.S", "hand.S"]),
        ],
        bones=[("hips", (0, 0, 1.50), (0, 0, 1.85), "root"), ("spine", (0, -.005, 1.85), (0, -.04, 2.30), "hips"), ("chest", (0, -.04, 2.30), (0, -.09, 2.60), "spine"),
               ("neck", (0, -.09, 2.60), (0, -.02, 2.70), "chest"), ("head", (0, -.02, 2.70), (0, -.02, 3.70), "neck"),
               ("clavicle.S", (0, -.10, 2.55), (.78, -.08, 2.52), "chest"), ("upper_arm.S", (.86, -.09, 2.50), (.99, -.075, 2.02), "clavicle.S"), ("forearm.S", (.99, -.075, 2.02), None, "upper_arm.S"),
               ("thigh.S", (.34, 0, 1.55), (.34, -.03, .82), "hips"), ("shin.S", (.34, -.03, .82), (.34, .02, .30), "thigh.S"), ("foot.S", (.34, .02, .28), (.34, -.66, .10), "shin.S")],
    )


def neighbour():
    H = 0.34
    skirt = lambda sn, th: H * ((0.012 + 0.03 * sn) * np.sin(6 * th + 2.2 * sn) * S01(0.0, 0.25, sn) * (1 - frontw(th, 1.6)) + lip(sn, 1.0, 0.03, 0.035))
    bodice = lambda sn, th: H * lip(sn, 1.0, 0.05, 0.022)
    apw = lambda sn: 0.68 + 0.20 * S01(0.0, 0.4, sn)

    def apron(sn, th):
        fw = frontw(th, apw(sn))
        folds = 0.036 * np.sin(5.0 * (th - PI / 2) + 0.5) * S01(0.15, 0.6, sn)               # 1-2 soft vertical folds
        return H * (-0.004 - 0.012 * (1 - fw) + 0.046 * fw + fw * (folds + lip(sn, 1.0, 0.03, 0.02) + lip(sn, 0.0, 0.03, 0.012)))
    sleeve = lambda sn, th: H * (lip(sn, 1.0, 0.05, 0.02) + 0.03 * np.exp(-((sn - 0.7) / 0.2) ** 2))
    return dict(
        name="neighbour", H=H, hand_len=0.70, head_w=0.72, neck=(0, -.06, 3.88), chest_z=3.42, waist_z=2.95, sh=(0.50, 3.62), crotch=2.28,
        parts=[
            dict(n="bodice", mat="n_dress", rows=[(0, 0, 2.40, .44, .29), (0, 0, 2.65, .38, .27), (0, -.01, 2.95, .30, .235), (0, -.02, 3.20, .37, .25), (0, -.03, 3.42, .43, .27), (0, -.04, 3.60, .40, .24), (0, -.05, 3.70, .24, .19)], offs=bodice, cand=["hips", "spine", "chest", "neck"]),
            dict(n="skirt", mat="n_dress", rows=[(0, 0, 2.98, .285, .225), (0, 0, 2.70, .42, .275), (0, 0, 2.30, .55, .35), (0, 0, 1.80, .70, .50), (0, 0, 1.40, .84, .62), (0, 0, 1.0, .95, .74)], offs=skirt, cand=["hips", "spine"]),
            dict(n="apron", mat="n_apron", rows=[(0, -.03, 3.42, .43, .27), (0, -.02, 3.2, .37, .25), (0, -.01, 2.95, .30, .235), (0, 0, 2.70, .42, .275), (0, 0, 2.30, .55, .35), (0, 0, 1.80, .70, .50), (0, 0, 1.45, .80, .58)], offs=apron, cand=["hips", "spine", "chest"]),
            dict(n="apron_band", mat="n_apron", rows=[(0, -.01, 2.88, .31, .245), (0, 0, 3.02, .31, .245)], offs=lambda sn, th: H * 0.030, cand=["hips", "spine"]),
            dict(n="neck", mat="n_skin", rows=[(0, -.02, 3.45, .19, .19), (0, -.04, 3.72, .16, .16), (0, -.06, 3.92, .15, .15)], cand=["chest", "neck", "head"]),
            dict(n="leg", mat="n_skin", mirror=True, rows=[(.20, 0, 2.45, .21, .21), (.20, -.03, 1.9, .18, .185), (.20, -.02, 1.3, .125, .13), (.20, .03, .88, .138, .158), (.20, .025, .55, .10, .115), (.20, .02, .32, .075, .082), (.20, .02, .2, .075, .08)], cand=["hips", "thigh.S", "shin.S", "foot.S"]),
            dict(n="shoe", mat="n_shoe", mirror=True, F=(0, 0, 1), rows=[(.20, .17, .13, .115, .125), (.20, -.04, .115, .13, .115), (.20, -.34, .095, .135, .095), (.20, -.60, .07, .10, .065)], cand=["shin.S", "foot.S"]),
            dict(n="sleeve", mat="n_dress", mirror=True, rows=[(.45, 0, 3.74, .07, .07), (.48, 0, 3.64, .165, .165), (.53, 0, 3.35, .13, .13), (.58, 0, 3.10, .12, .12)], offs=sleeve, cand=["chest", "clavicle.S", "upper_arm.S", "forearm.S"]),
            dict(n="forearm", mat="n_skin", mirror=True, wrist=True, rows=[(.58, 0, 3.2, .105, .105), (.59, -.01, 2.88, .09, .09), (.60, -.02, 2.52, .07, .065)], cand=["clavicle.S", "upper_arm.S", "forearm.S", "hand.S"]),
        ],
        bones=[("hips", (0, 0, 2.35), (0, 0, 2.90), "root"), ("spine", (0, -.01, 2.90), (0, -.03, 3.40), "hips"), ("chest", (0, -.03, 3.40), (0, -.05, 3.68), "spine"),
               ("neck", (0, -.05, 3.68), (0, -.06, 3.88), "chest"), ("head", (0, -.06, 3.88), (0, -.06, 4.88), "neck"),
               ("clavicle.S", (0, -.04, 3.62), (.40, -.01, 3.62), "chest"), ("upper_arm.S", (.48, 0, 3.60), (.58, 0, 3.02), "clavicle.S"), ("forearm.S", (.58, 0, 3.02), None, "upper_arm.S"),
               ("thigh.S", (.20, 0, 2.45), (.20, -.03, 1.3), "hips"), ("shin.S", (.20, -.03, 1.3), (.20, .02, .30), "thigh.S"), ("foot.S", (.20, .02, .26), (.20, -.60, .07), "shin.S")],
    )


def kid():
    H = 0.35
    tee = lambda sn, th: H * (lip(sn, 0, 0.04, 0.016) + 0.012 * np.sin(5 * th) * np.exp(-((sn - 0.35) / 0.2) ** 2))
    shorts = lambda sn, th: H * (lip(sn, 1.0, 0.04, 0.018) + 0.010 * np.sin(3 * th + 1) * S01(0.2, 0.5, sn))
    zmap = lambda z: z if z <= 0.3 else (z + 0.10 * (z - 0.3) / 0.8 if z < 1.1 else z + 0.10)      # legs +0.10 H
    return dict(
        name="kid", H=H, hand_len=0.58, head_w=0.90, neck=(0, -.04, 2.18), chest_z=1.85, waist_z=1.55, sh=(0.44, 2.0), crotch=1.12, zmap=zmap,
        parts=[
            dict(n="tee", mat="k_tee", rows=[(0, 0, 1.45, .33, .255), (0, 0, 1.55, .33, .245), (0, -.01, 1.85, .37, .27), (0, -.02, 2.02, .34, .24), (0, -.03, 2.14, .25, .20), (0, -.04, 2.22, .17, .165)], offs=tee, cand=["hips", "spine", "chest", "neck"]),
            dict(n="collar", mat="k_rib", rows=[(0, -.04, 2.14, .21, .19), (0, -.05, 2.22, .19, .175), (0, -.055, 2.27, .18, .17)], offs=lambda sn, th: H * lip(sn, 1.0, 0.1, 0.015), cand=["chest", "neck", "head"]),
            dict(n="neck", mat="k_skin", rows=[(0, -.03, 2.0, .14, .14), (0, -.04, 2.2, .125, .125), (0, -.045, 2.26, .12, .12)], cand=["chest", "neck", "head"]),
            dict(n="shorts", mat="k_denim", rows=[(0, 0, 1.60, .355, .26), (0, 0, 1.45, .355, .265), (0, 0, 1.30, .34, .26), (0, 0, 1.15, .30, .24)], offs=lambda sn, th: H * lip(sn, 0, 0.05, 0.015), cand=["hips", "spine", "thigh.L", "thigh.R"]),
            dict(n="shortleg", mat="k_denim", mirror=True, rows=[(.17, 0, 1.42, .215, .22), (.17, 0, 1.2, .198, .203), (.17, 0, 1.0, .192, .198), (.17, 0, .88, .186, .192)], offs=shorts, cand=["hips", "thigh.S", "shin.S"]),
            dict(n="leg", mat="k_skin", mirror=True, rows=[(.17, 0, 1.1, .17, .17), (.17, -.01, .78, .13, .13), (.17, .01, .5, .102, .102), (.17, .01, .28, .096, .096)], cand=["hips", "thigh.S", "shin.S", "foot.S"]),
            dict(n="sock", mat="k_sock", mirror=True, rows=[(.17, .01, .54, .113, .113), (.17, .01, .3, .113, .113)], offs=lambda sn, th: H * lip(sn, 0, 0.08, 0.018), cand=["shin.S", "foot.S"]),
            dict(n="sneaker", mat="k_sneaker", mirror=True, F=(0, 0, 1), rows=[(.17, .17, .15, .165, .15), (.17, -.04, .138, .185, .138), (.17, -.32, .115, .19, .115), (.17, -.56, .09, .125, .086)], cand=["shin.S", "foot.S"]),
            dict(n="toecap", mat="k_toe", mirror=True, F=(0, 0, 1), rows=[(.17, -.40, .116, .194, .119), (.17, -.48, .107, .19, .11), (.17, -.575, .092, .13, .088)], cand=["shin.S", "foot.S"]),
            dict(n="sleeve", mat="k_tee", mirror=True, rows=[(.40, -.01, 2.12, .06, .06), (.44, -.01, 2.0, .119, .119), (.49, 0, 1.88, .113, .113), (.53, 0, 1.76, .111, .111)], offs=lambda sn, th: H * lip(sn, 1.0, 0.05, 0.012), cand=["chest", "clavicle.S", "upper_arm.S", "forearm.S"]),
            dict(n="forearm", mat="k_skin", mirror=True, wrist=True, rows=[(.49, 0, 1.90, .102, .102), (.54, 0, 1.69, .088, .086), (.575, -.01, 1.40, .068, .066)], cand=["clavicle.S", "upper_arm.S", "forearm.S", "hand.S"]),
        ],
        bones=[("hips", (0, 0, 1.25), (0, 0, 1.55), "root"), ("spine", (0, -.005, 1.55), (0, -.015, 1.85), "hips"), ("chest", (0, -.015, 1.85), (0, -.03, 2.12), "spine"),
               ("neck", (0, -.035, 2.12), (0, -.04, 2.18), "chest"), ("head", (0, -.04, 2.18), (0, -.04, 3.18), "neck"),
               ("clavicle.S", (0, -.03, 2.10), (.32, -.01, 2.02), "chest"), ("upper_arm.S", (.44, -.01, 2.0), (.54, 0, 1.69), "clavicle.S"), ("forearm.S", (.54, 0, 1.69), None, "upper_arm.S"),
               ("thigh.S", (.17, 0, 1.28), (.17, 0, .78), "hips"), ("shin.S", (.17, 0, .78), (.17, .01, .3), "thigh.S"), ("foot.S", (.17, .01, .27), (.17, -.56, .09), "shin.S")],
    )


BV.CHARS = {"grandpa": grandpa, "neighbour": neighbour, "kid": kid}
BV.MATS["n_shoe"]["hex"] = "#EAE1CF"


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else os.path.expanduser("~/Desktop/cartoon-pipeline/_work/v7/bodies_v72.blend")
    names = argv[1:] or list(BV.CHARS)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for n in names:
        BV.build_char(n)
    pc = bpy.data.collections.new("PROPS")
    bpy.context.scene.collection.children.link(pc)
    BV.add_props(pc)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("SAVED", out)


main()
