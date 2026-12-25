"""v7.3 (kid only changed: lower face babyfied on the subdivided mesh, see baby_face) -- v7 heads: grandpa / neighbour / kid built from the CC0 Blender Studio stylised head by large soft warps, with 3D eyes, lids, lash line, brows, hair/beard clumps.
  Blender -b -P heads_v7.py -- [--chars grandpa,neighbour,kid] [--views front,q3,profile,q3s] [--res 560] [--samples 32] [--blend path] [--out dir] [--tag name]
Units: head height (chin -> crown, no hair) = 1, chin at the origin, face looks to -y, z up."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v7_common import (bend, B, HS, ZC, Mat, Pack, Surf, apply_ops, aim, bpy, cornea_material, eye_material, g, gauss, hair_material, iris_pixels, lin,  # noqa: E402
                        mesh_obj, new_scene, plain_material, sc, set_colors, skin_material, sstep, subdiv_eval, uv_sphere)
import v7_parts as PT  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

MOUTH = {}
# moustache chain per side: (x, dy, dz in half-heights, radii (along, depth, height in half-heights), z-rot deg)
MOUSTACHE = [(0.030, -0.010, 0.0, (0.060, 0.045, 1.05), 0), (0.095, 0.000, -0.10, (0.065, 0.045, 1.0), -10), (0.160, 0.025, -0.35, (0.065, 0.045, 0.95), -25),
             (0.220, 0.065, -0.80, (0.055, 0.045, 0.90), -35)]
DIAG = {}
LM = {}
EARV = {}
EYE0 = np.array([0.1409, -0.2914, 0.4891])
R0 = 0.1226
OUT = os.path.expanduser("~/Desktop/cartoon-pipeline/_work/v7")

# ------------------------------------------------------------------ the three designs (raw head space ops; large amplitudes = shape language)
EYE = (0.1409, -0.2914, 0.4891)
SMILE_REST = lambda a: [sc((0, -0.50, 0.213), (0.14, 0.12, 0.05), (1.0 + 0.2 * a, 1, 1)), bend(0.026 * a, 0.012 * a), g((0.27, -0.40, 0.29), (0.10, 0.10, 0.08), (0, 0, 0.014 * a))]  # noqa: E731
CAST = dict(
    grandpa=dict(
        wmap=[(-0.3, -0.3), (0.0, 0.0), (0.49, 0.48), (0.85, 0.80), (1.0, 0.93)], eye_s=0.94, k_iris=0.60, cover=0.20, pupil=0.40,
        iris=((0.60, 0.72, 0.80), (0.20, 0.32, 0.46)),
        ops=[sc((0, 0, 0.45), (2, 2, 0.7), (1.14, 1.0, 1.0)), sc((0, 0, 0.1), (1, 1, 0.2), (1.12, 1, 1)), sc((0, 0.0, 0.95), (0.6, 0.6, 0.12), (1.04, 1.0, 0.95)),
             sc((0, -0.48, 0.33), (0.12, 0.14, 0.12), (1.55, 1.5, 1.35)), g((0, -0.60, 0.32), (0.08, 0.08, 0.07), (0, -0.07, -0.025)), g((0.10, -0.50, 0.30), (0.04, 0.06, 0.04), (0.04, -0.02, -0.01)),
             g((0.14, -0.47, 0.60), (0.12, 0.07, 0.05), (0, -0.05, 0.0)), sc(EYE, (0.17, 0.13, 0.15), (0.94, 1, 0.94), e=4), g((0.15, -0.37, 0.40), (0.07, 0.05, 0.025), (0, -0.025, 0.0)),
             g((0.30, -0.36, 0.32), (0.12, 0.12, 0.09), (0.04, -0.05, 0.01)), sc((0.42, 0.03, 0.47), (0.10, 0.14, 0.14), (1.3, 1.25, 1.3)), g((0.43, 0.03, 0.47), (0.08, 0.1, 0.1), (0.05, 0, 0)),
             sc((0, 0, -0.15), (0.5, 0.5, 0.2), (1.35, 1.3, 1))] + SMILE_REST(1.0),
        smile=[g((0.10, -0.52, 0.19), (0.07, 0.05, 0.04), (0.02, 0.018, 0.038)), g((0.30, -0.38, 0.32), (0.1, 0.1, 0.08), (0, -0.02, 0.035)), g(EYE[:1] + (-0.33, 0.40), (0.08, 0.05, 0.03), (0, 0, 0.005))],
        skin=dict(skin="#EBB391", rosy="#E39084", lip="#C97D78", lid="#D8987F", k_cheek=0.8, k_nose=0.6, k_ear=0.4, k_lid=0.3, k_lip=0.55, scalp=None, sss=0.55),
        lash=dict(lash_off=0.004, lash_r=0.0042, wing=0.0, n_lash=0, lash_len=0.0),
        brow=dict(n=24, x0=-0.10, x1=0.20, arch=0.03, peak=0.5, w0=0.14, thick=0.05, r0=0.022, lift=0.6, rows=((0.0, 1.0), (-0.3, 0.8))),
        hair=("#CFCBC6", "#FBFAF6", 0.55, 0.5, 0.15, 0.18), frame=(0.06, 2.0), cloth="#B6803F", sh=(1.0, 0.5, 0.5)),
    neighbour=dict(
        wmap=[(-0.3, -0.3), (0.0, 0.0), (0.49, 0.505), (1.0, 1.0)], eye_s=1.10, k_iris=0.68, cover=0.22, pupil=0.40,
        iris=((0.50, 0.30, 0.16), (0.14, 0.07, 0.04)),
        ops=[sc((0, -0.2, 0.1), (0.7, 0.6, 0.18), (1.03, 1, 1)), g((0, -0.45, 0.04), (0.14, 0.14, 0.07), (0, -0.01, 0.012)), g((0.31, -0.34, 0.40), (0.09, 0.11, 0.07), (0.025, -0.03, 0.015)),
             g((0.31, -0.30, 0.22), (0.09, 0.12, 0.08), (-0.008, 0.01, 0)), sc(EYE, (0.17, 0.13, 0.15), (1.10, 1, 1.10), e=4), g((0.24, -0.28, 0.50), (0.05, 0.05, 0.04), (0, 0, 0.012)),
             sc((0, -0.47, 0.34), (0.10, 0.14, 0.10), (0.78, 0.72, 0.82)), g((0, -0.58, 0.33), (0.045, 0.05, 0.04), (0, -0.012, -0.008)),
             g((0, -0.54, 0.23), (0.10, 0.05, 0.03), (0, -0.008, 0.004)), g((0, -0.52, 0.155), (0.10, 0.05, 0.03), (0, -0.010, -0.004)),
             sc((0, 0, 0.5), (2, 2, 2), (0.98, 1, 1)), sc((0, 0.0, -0.15), (0.5, 0.5, 0.2), (1.02, 1.02, 1.0))] + SMILE_REST(1.3),
        smile=[g((0.12, -0.52, 0.213), (0.08, 0.06, 0.04), (0.014, 0.014, 0.030)), g((0.06, -0.52, 0.16), (0.08, 0.05, 0.04), (0.004, 0, 0.008)), g((0.28, -0.38, 0.30), (0.1, 0.1, 0.08), (0, 0, 0.026)), g(EYE[:1] + (-0.33, 0.40), (0.08, 0.05, 0.03), (0, 0, 0.014))],
        skin=dict(skin="#8B5636", rosy="#9A4C37", lip="#8A4448", lid="#704028", k_cheek=0.2, k_nose=0.15, k_ear=0.5, k_lid=0.3, k_lip=1.0, scalp="#1A0F0B", sss=0.45, sss_radius=(0.95, 0.32, 0.16)),
        lash=dict(lash_off=0.005, lash_r=0.0072, wing=0.022, n_lash=9, lash_len=0.035),
        brow=dict(n=14, x0=-0.09, x1=0.17, arch=0.04, peak=0.5, w0=0.128, thick=0.018, r0=0.0165),
        hair=("#160C08", "#3B2418", 0.38, 0.25, 0.0, 0.35), frame=(0.45, 2.55), cloth="#7B2E4C", sh=(0.8, 0.42, 0.45), puff=((0.0, 0.14, 1.05), 0.42)),
    kid=dict(
        wmap=[(-0.3, -0.3), (0.0, 0.0), (0.49, 0.425), (1.0, 1.0)], eye_s=1.10, k_iris=0.72, cover=0.18, pupil=0.42,
        iris=((0.62, 0.42, 0.22), (0.25, 0.14, 0.07)),
        ops=[sc((0, 0.05, 0.72), (0.7, 0.6, 0.35), (1.10, 1.06, 1.0)), g((0, -0.40, 0.72), (0.3, 0.15, 0.15), (0, -0.04, 0)), g((0.28, -0.40, 0.30), (0.12, 0.14, 0.10), (0.04, -0.015, -0.01)),
             sc((0, -0.25, 0.08), (0.7, 0.6, 0.15), (0.98, 1, 1)), sc((0, 0.0, -0.15), (0.5, 0.5, 0.2), (1.18, 1.15, 1.0)), sc((0, -0.46, 0.05), (0.15, 0.15, 0.08), (0.8, 0.9, 0.9)), sc((0, -0.47, 0.34), (0.10, 0.14, 0.10), (0.74, 0.42, 0.74)),
             g((0, -0.53, 0.34), (0.06, 0.06, 0.05), (0, 0.0, 0.012)), g((0, -0.47, 0.06), (0.13, 0.10, 0.08), (0, -0.035, 0.0)), sc((0.42, 0.03, 0.47), (0.10, 0.14, 0.14), (1.15, 1.12, 1.15)), g((0.43, 0.03, 0.47), (0.08, 0.1, 0.1), (0.02, 0, 0)),
             sc(EYE, (0.17, 0.13, 0.15), (1.10, 1.0, 1.10), e=4)] + SMILE_REST(0.9),
        smile=[g((0.12, -0.52, 0.213), (0.08, 0.06, 0.04), (0.014, 0.014, 0.030)), g((0.06, -0.52, 0.16), (0.08, 0.05, 0.04), (0.004, 0, 0.008)), g((0.27, -0.40, 0.30), (0.1, 0.1, 0.08), (0, 0, 0.026)), g(EYE[:1] + (-0.33, 0.40), (0.08, 0.05, 0.03), (0, 0, 0.005))],
        skin=dict(skin="#F2BC97", rosy="#EE8F7E", lip="#D8857A", lid="#E3A58C", k_cheek=0.85, k_nose=0.7, k_ear=0.7, k_lid=0.25, k_lip=0.6, scalp="#3D2415", sss=0.5, freckle=True),
        lash=dict(lash_off=0.004, lash_r=0.0048, wing=0.008, n_lash=5, lash_len=0.022),
        brow=dict(n=16, x0=-0.08, x1=0.13, arch=0.022, peak=0.5, w0=0.115, thick=0.022, r0=0.02),
        hair=("#3A2213", "#8E5C36", 0.62, 0.35, 0.0, 0.4), frame=(0.20, 2.0), cloth="#4C8C9E", sh=(0.75, 0.42, 0.45)),
)
EYEK = lambda s, dx, sx=None: [sc(EYE, (0.17, 0.13, 0.15), (s if sx is None else sx, 1.0, s), e=4), g(EYE, (0.17, 0.13, 0.15), (dx, 0, 0), e=4)]  # noqa: E731
KD, GP, NB = CAST["kid"], CAST["grandpa"], CAST["neighbour"]
import json, os  # noqa: E402
KVD = json.loads(os.environ.get("KV", "{}"))
kv = lambda k, d: KVD.get(k, d)  # noqa: E731
KD.update(wmap=[(-0.3, -0.3), (0.0, 0.0), (0.49, 0.37), (1.0, 1.0)], eye_s=kv("es", 1.25), k_iris=0.60, cover=0.16, mouth_smooth=kv("msm", 3), sh_z=-0.05)
KD["ops"] = [sc((0, 0.05, 0.72), (0.7, 0.6, 0.35), (kv("cr", 1.22), 1.10, 1.0)), g((0, -0.40, 0.72), (0.3, 0.15, 0.15), (0, -0.05, 0)),
             g((0.28, -0.40, 0.30), (0.16, 0.17, 0.12), (kv("ckx", 0.0), kv("ckf", -0.035), -0.01)), g((0.22, -0.42, 0.22), (0.12, 0.12, 0.09), (0.02, -0.03, 0.0)),
             sc((0, -0.25, 0.08), (0.7, 0.6, 0.15), (kv("jawx", 0.90), 1, 1)), sc((0, 0.0, kv("twz", 0.455)), (0.7, 0.6, kv("twr", 0.05)), (kv("tw", 0.93), 1, 1)), sc((0, -0.35, kv("fwz", 0.30)), (0.5, 0.25, kv("fwr", 0.28)), (kv("fw", 0.87), 1, 1)), sc((0, 0, -0.15), (0.5, 0.5, 0.2), (0.80, 0.82, 1.0)),
             sc((0, -0.46, 0.05), (0.15, 0.15, 0.08), (0.8, 0.9, 0.9)), g((0, -0.47, 0.06), (0.13, 0.10, 0.08), (0, -0.035, 0.0)),
             sc((0, -0.47, 0.34), (0.10, 0.14, 0.10), (0.74, 0.42, 0.74)), g((0, -0.53, 0.34), (0.06, 0.06, 0.05), (0, 0, 0.012)),
             sc((0, -0.50, 0.33), (0.045, 0.05, 0.04), (1.25, 1, 1)), g((0, -0.51, 0.335), (0.05, 0.05, 0.04), (0, -0.018, -0.004)),
             sc((0.42, 0.03, 0.47), (0.10, 0.14, 0.14), (1.3, 1.25, 1.3)), g((0.43, 0.03, 0.47), (0.08, 0.1, 0.1), (0.03, 0, 0))] + EYEK(kv("es", 1.25), kv("edx", 0.01), kv("esx", 1.11)) + [
             sc((0, -0.50, 0.213), (0.14, 0.12, 0.05), (kv("mw", 1.47), 1, 1)), g((0, -0.50, 0.20), (0.22, 0.2, 0.06), (0, 0, kv("mdz", 0.025))), bend(0.022, 0.014, xr=0.10), g((0.26, -0.40, 0.29), (0.11, 0.11, 0.09), (0.02, -0.02, 0.012))]
KD["skin"].update(lip="#D4766F", k_lip=0.9, rosy="#EBA290", k_cheek=0.4, k_nose=0.4, k_ear=0.6, k_jaw=0.5, sss_ear=0.5)
KD["skin"].update(ao_d=kv("aod", 0.02), lip="#E2A08A", k_lip=kv("klip", 0.40), rosy="#EDA692", k_cheek=kv("kch", 0.30), k_line=0.0)
KD["baby"] = dict(it=kv("bit", 150), zt0=kv("zt0", 0.335), zt1=kv("zt1", 0.37), nx0=kv("nx0", 0.07), nx1=kv("nx1", 0.105), e0=kv("e0", 1.02), e1=kv("e1", 1.14), cheek=kv("bch", 0.030), chin=(kv("cax", 0.30), kv("cay", 0.26)), eps=kv("beps", 1.5e-4), fills=((4, 10), (10, 14), (24, 16), (48, 16)), jaw=kv("jaw", 0.22), ratio=kv("ratio", 0.945), hmw=kv("hmw", 0.17), lift=kv("lift", 0.012),
                  line=dict(col=KVD.get("lc", "#7A3731"), w0=kv("lw", 0.0052), k=kv("lk", 0.9)))
if os.environ.get("BABY") == "0":
    KD.pop("baby")
GP.update(eye_s=1.04)
GP["ops"] = [o for o in GP["ops"] if not (o["k"] == "s" and tuple(o["c"]) == EYE)] + EYEK(1.04, 0.0)[:1] + [g(EYE[:1] + (-0.33, 0.40), (0.08, 0.05, 0.03), (0, 0, 0.014))]
for o in GP["ops"]:
    if o["k"] == "s" and abs(o["c"][0] - 0.42) < 1e-6:
        o["s"] = (1.12, 1.07, 1.12)
    if o["k"] == "g" and abs(o["c"][0] - 0.43) < 1e-6:
        o["d"] = (0.03, 0, 0)
GP["skin"].update(k_cheek=0.6, k_nose=0.55, k_jaw=0.3, sss_ear=0.6)
GP["skin"].update(k_lip=0.35)
GP["brow"] = dict(n=10, x0=-0.10, x1=0.20, arch=0.03, peak=0.5, w0=0.135, thick=0.04, r0=0.017, lift=0.5, rows=((0.0, 1.0), (-0.3, 0.8)))
GP["locks"] = dict(n=12, x0=-0.10, x1=0.19, arch=0.03, peak=0.5, w0=0.13, thick=0.03, L=0.085, lift=0.5, clear=0.012, fwd=0.022, r0=0.027)
NB.update(eye_s=1.12, k_iris=0.64, cover=0.17, puff=((0.0, 0.17, 1.0), 0.46), mouth_smooth=2)
NB["ops"] = [o for o in NB["ops"] if not (o["k"] == "s" and tuple(o["c"]) == EYE)] + EYEK(1.12, 0.016)
NB["skin"].update(k_jaw=0.4, sss_ear=0.6)
GP["mouth_smooth"] = 1
TUFT2 = [(0.98, 0.02, 0.0, (0.10, 0.12, 0.09)), (0.95, 0.11, 0.02, (0.085, 0.10, 0.075)), (0.90, 0.20, 0.06, (0.065, 0.08, 0.06)), (0.85, 0.27, 0.11, (0.045, 0.06, 0.045)), (0.80, 0.32, 0.16, (0.03, 0.045, 0.03))]
BEARD = [((0.26, -0.40, 0.07), (0.15, 0.16, 0.13), 20), ((0.33, -0.24, 0.10), (0.13, 0.17, 0.12), 40), ((0.37, -0.06, 0.20), (0.10, 0.14, 0.11), 20), ((0.30, -0.38, 0.25), (0.10, 0.10, 0.09), 0),
         ((0.17, -0.44, -0.07), (0.15, 0.15, 0.10), 20), ((0.07, -0.57, 0.285), (0.09, 0.05, 0.035), -8), ((0.18, -0.54, 0.255), (0.09, 0.05, 0.04), -22), ((0.26, -0.49, 0.225), (0.05, 0.05, 0.04), -30)]
BEARD_MID = [((0, -0.50, 0.03), (0.20, 0.15, 0.14), 0), ((0, -0.55, -0.01), (0.14, 0.11, 0.10), 0), ((0, -0.36, -0.10), (0.24, 0.22, 0.13), 0), ((0, -0.48, -0.12), (0.13, 0.11, 0.09), 0)]
TUFT = [(0.99, 0.02, 0.01, (0.075, 0.10, 0.075)), (0.92, 0.11, -0.04, (0.075, 0.09, 0.08)), (0.82, 0.20, -0.09, (0.07, 0.09, 0.07)), (0.97, 0.02, 0.07, (0.055, 0.07, 0.055))]
VIEWS = dict(front=(0, 0), q3=(34, 0), profile=(90, 0), q3s=(34, 1))


def symmetrize(P):
    """Average every vertex with its x-mirror partner: the base becomes exactly symmetric (no one-sided wobble)."""
    M = P * np.array([-1, 1, 1])
    idx = np.empty(len(P), int)
    for i in range(0, len(P), 512):
        d = ((P[None, :, :] - M[i:i + 512, None, :]) ** 2).sum(2)
        idx[i:i + 512] = d.argmin(1)
    return 0.5 * (P + P[idx] * np.array([-1, 1, 1]))


def mouth_smooth(Q, F, Pn, it, lam=0.5):
    if it <= 0:
        return Q
    e = np.array([(f[i], f[(i + 1) % len(f)]) for f in F for i in range(len(f))])
    e = np.vstack([e, e[:, ::-1]])
    cnt = np.bincount(e[:, 0], minlength=len(Q))[:, None].astype(float)
    w = (gauss(np.c_[np.abs(Pn[:, 0]), Pn[:, 1], Pn[:, 2]], (0, -0.52, 0.213), (0.15, 0.12, 0.055)) * (Pn[:, 1] < -0.3))[:, None]
    for _ in range(it):
        s = np.zeros_like(Q)
        np.add.at(s, e[:, 0], Q[e[:, 1]])
        Q = Q + lam * w * (s / cnt - Q)
    return Q


def make_wmap(ctrl):
    c = np.array(ctrl, float)
    grid = np.linspace(-0.8, 1.6, 2401)
    f = np.interp(grid, c[:, 0], c[:, 1])
    f = np.where(grid < c[0, 0], c[0, 1] + (grid - c[0, 0]), f)
    f = np.where(grid > c[-1, 0], c[-1, 1] + (grid - c[-1, 0]), f)
    sl = np.gradient(f, grid)
    k = np.exp(-0.5 * (np.arange(-150, 151) / 50.0) ** 2)
    k /= k.sum()
    sl = np.convolve(np.pad(sl, 150, mode="edge"), k, mode="valid")
    f2 = np.r_[0, np.cumsum(0.5 * (sl[1:] + sl[:-1]) * np.diff(grid))] + f[0]
    return lambda w: np.interp(w, grid, f2)


def masks(P, K):
    ax = np.abs(P[:, 0])
    Pm = np.c_[ax, P[:, 1], P[:, 2]]
    m1 = np.c_[gauss(Pm, (0.28, -0.38, 0.30), (0.17, 0.19, 0.14)), gauss(Pm, (0, -0.57, 0.355), (0.075, 0.07, 0.06)), gauss(Pm, (0.43, 0.03, 0.47), (0.07, 0.13, 0.14))]
    mid = (ax < 0.02) & (P[:, 2] > 0.08) & (P[:, 2] < 0.34)
    pr = P[mid][np.argsort(P[mid][:, 2])]
    lm = [i for i in range(1, len(pr) - 1) if pr[i, 1] > pr[i - 1, 1] and pr[i, 1] > pr[i + 1, 1] and 0.12 < pr[i, 2] < 0.27 and pr[i, 1] < -0.3]
    wc = pr[max(lm, key=lambda i: (round(pr[i, 1], 3), -pr[i, 2])), 2] if lm else 0.213
    print("MOUTH crease raw W", round(float(wc), 3), "local maxima", [(round(float(pr[i, 2]), 3), round(float(pr[i, 1]), 3)) for i in lm])
    for wq in (wc,):
        rowm = (np.abs(P[:, 2] - wq) < 0.006) & (P[:, 0] > 0) & (P[:, 0] < 0.3)
        rr = P[rowm][np.argsort(P[rowm][:, 0])]
        print("ROW x:y", [(round(float(x), 3), round(float(y), 3)) for x, y, _ in rr][:40])
    m2 = np.c_[gauss(Pm, (0, -0.53, wc), (0.16, 0.10, 0.05)), gauss(Pm, (0.141, -0.30, 0.489), (0.10, 0.10, 0.065)),
               np.exp(-0.5 * ((P[:, 2] - wc) / 0.012) ** 2) * np.exp(-0.5 * (ax / 0.125) ** 4) * (P[:, 1] < -0.4)]
    az = np.degrees(np.arctan2(P[:, 0], -(P[:, 1] + 0.1)))
    hf = 0.83 if K["skin"].get("scalp") else 2.0
    h = hf - (hf - 0.38) * sstep(35, 150, np.abs(az))
    m3 = np.c_[sstep(h - 0.02, h + 0.04, P[:, 2]), gauss(Pm, (0.30, -0.2, 0.08), (0.14, 0.2, 0.10)), np.zeros(len(P))]
    return m1, m2, m3


def outward(p, nrm):
    """BVH hit normals can face either way: make them point away from the head centre."""
    return nrm if float(np.dot(nrm, p - np.array([0.0, 0.0, 0.55]))) >= 0 else -nrm


# ------------------------------------------------------------------ v7.3 kid: "babyfy" the lower face on the subdivided mesh (rest + smile get the same displacement field)
def _adj(F):
    F = np.asarray(F)
    e = np.vstack([np.c_[F[:, i], F[:, (i + 1) % F.shape[1]]] for i in range(F.shape[1])])
    e = np.vstack([e, e[:, ::-1]])
    return e[:, 0], e[:, 1], np.bincount(e[:, 0], minlength=int(F.max()) + 1).astype(float)


def _avg(V, adj):
    a, b, cnt = adj
    return np.stack([np.bincount(a, weights=V[b, k], minlength=len(V)) for k in range(3)], 1) / cnt[:, None]


def _vnormals(V, F):
    """Outward vertex normals (face winding of the base is not consistent: orient every face away from the head axis)."""
    F = np.asarray(F)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 0]])
    cen = V[F].mean(1)
    ax = np.c_[np.zeros(len(F)), np.full(len(F), 0.02), np.clip(cen[:, 2], 0.2, 0.6)]
    fn = np.where((((cen - ax) * fn).sum(1) < 0)[:, None], -fn, fn)
    fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    N = np.stack([sum(np.bincount(F[:, i], weights=fn[:, k], minlength=len(V)) for i in range(4)) for k in range(3)], 1)
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)


def _taubin(V, adj, w, it, lam=0.5, mu=-0.53):
    for _ in range(it):
        V = V + lam * w[:, None] * (_avg(V, adj) - V)
        V = V + mu * w[:, None] * (_avg(V, adj) - V)
    return V


def _curv(V, adj, N, k):
    """(S^k V - V) . n : > 0 = concave at a scale of k edge rings (~0.0067 each)."""
    S = V
    for _ in range(k):
        S = _avg(S, adj)
    return ((S - V) * N).sum(1)


def _zone(V, N, zm, B):
    x, z = np.abs(V[:, 0]), V[:, 2]
    az = np.degrees(np.arctan2(x, -(V[:, 1] - 0.02)))  # angle from straight ahead: fades out towards the ear / temple
    w = sstep(0.015, 0.06, z) * (1 - sstep(B["zt0"], B["zt1"], z)) * (1 - sstep(62, 92, az)) * (1 - sstep(-0.75, -0.95, N[:, 2]))
    nose = (1 - sstep(B["nx0"], B["nx1"], x)) * sstep(0.19, 0.225, z)
    lip = np.exp(-0.5 * ((x / 0.135) ** 4 + ((z - zm) / np.where(z > zm, 0.016, 0.032)) ** 4))  # slit + lower lip protected; the puffy upper-lip pad may relax
    ce, R = B["eye"]
    de = np.linalg.norm(np.c_[x - ce[0], V[:, 1] - ce[1], z - ce[2]], axis=1) / R  # distance to the eyeball in radii: lids sit at ~1.0-1.1
    return w * (1 - nose) * (1 - lip) * sstep(B["e0"], B["e1"], de)


def _outer(V):
    """Outer skin shell only (the base has inner mouth/socket surfaces): a vertex counts if no vertex in its (azimuth, z) cell lies > 8 mm further out from the head axis."""
    d = V - np.array([0.0, 0.02, 0.0])
    az = np.degrees(np.arctan2(d[:, 0], -d[:, 1]))
    r = np.hypot(d[:, 0], d[:, 1])
    cell = (np.round(az / 1.5).astype(int) + 200) * 1000 + np.round(V[:, 2] / 0.01).astype(int) + 500
    u, inv = np.unique(cell, return_inverse=True)
    rmax = np.full(len(u), -1.0)
    np.maximum.at(rmax, inv, r)
    return r >= rmax[inv] - 0.008


def concave_report(V, F, adj, zm, tag):
    """Share of concave vertices (mean-curvature sign) in the cheek zone: under the eye (z<0.30) to the jaw (z>0.03), front/3-4 facing, lips band and nose excluded."""
    N = _vnormals(V, F)
    x, z = np.abs(V[:, 0]), V[:, 2]
    zone = (z > 0.03) & (z < 0.30) & (x < 0.36) & (N[:, 1] < -0.05) & (N[:, 2] > -0.75) & _outer(V)
    zone &= ~((x < 0.17) & (np.abs(z - zm) < 0.055)) & ~((x < 0.12) & (z > 0.20))
    res = {k: float((_curv(V, adj, N, k)[zone] > 0).mean()) for k in (1, 4, 8, 16)}
    print("CONCAVE %s: zone n=%d share(k=1,4,8,16 rings)=%s" % (tag, int(zone.sum()), " ".join("%.3f" % res[k] for k in (1, 4, 8, 16))))
    return res


def baby_face(Vr, Vs, F, B, zm, wmask, zeye):
    adj = _adj(F)
    N0 = _vnormals(Vr, F)
    zb = zm
    # mouth: the base already has the slit; read its smile arc (z of the deepest point on the outer skin per x) for the crisp shader line and the lip mask
    xr, zr = np.abs(Vr[:, 0]), Vr[:, 2]
    Wf = 2 * float(np.abs(Vr[wmask & (np.abs(Vr[:, 2] - zeye) < 0.03)][:, 0]).max())  # face width at eye level, ears excluded (as METRIC3)
    hm = B["hmw"] * Wf  # half length of the line: hmw = 0.17 -> line length 0.34 W
    outer = _outer(Vr)
    xs, zs = [], []
    for x0 in np.arange(0.0, 0.85 * hm, 0.01):
        m = (np.abs(xr - x0) < 0.005) & (zr > zm - 0.035) & (zr < zm + 0.02) & (Vr[:, 1] < -0.47) & outer
        if m.any():
            j = np.argmax(np.where(m, Vr[:, 1], -9))
            xs.append(x0)
            zs.append(zr[j])
    z0 = zb + 0.002  # (the outer-skin slit probe finds the lower-lip dent, ~0.02 too low: use the base mouth row) # the base slit is straight in the rest pose; the gentle smile arc is added to the mesh below, the shader line is straight in the front UV so it follows
    lift = B["lift"]
    zm = z0  # lips band / mouth line centre = the real slit
    before = concave_report(Vr, F, adj, zm, "before")
    # 1. U-shaped jaw: widen the band chin..cheek (the base is a V; a child has a round lower face)
    V = Vr.copy()
    V[:, 0] *= 1 + B["jaw"] * np.exp(-0.5 * ((V[:, 2] - 0.075) / 0.055) ** 2) * sstep(0.0, 0.03, V[:, 2])
    w = _zone(V, N0, zm, B)
    # 2. strong masked Taubin: removes under-eye ridge, nasolabial dents, cheek hollows (lips, nose, lids keep their form)
    V = _taubin(V, adj, w, B["it"])
    x, y, z = np.abs(V[:, 0]), V[:, 1], V[:, 2]
    # 3. one soft convex cheek volume (apples low and forward) + round ball chin
    Gc = np.exp(-0.5 * (((x - 0.20) / 0.105) ** 2 + ((z - 0.19) / 0.08) ** 2 + ((y + 0.25) / 0.26) ** 2))
    V = V + B["cheek"] * (Gc * w)[:, None] * _vnormals(V, F)
    cc = np.array([0.0, -0.38, 0.07])
    Gk = np.exp(-0.5 * ((x / 0.125) ** 2 + ((y + 0.43) / 0.15) ** 2 + ((z - 0.065) / 0.07) ** 2)) * (z < 0.16)
    V = V + (Gk * w * sstep(0.02, 0.05, z))[:, None] * (V - cc) * np.array([B["chin"][0], B["chin"][1], 0.0])
    # 4. multi-scale one-sided fill: wherever a vertex lies behind the average of its neighbourhood (concave at that scale) push it out along n
    for ck, nit in B["fills"]:
        for _ in range(nit):
            N = _vnormals(V, F)
            h = _curv(V, adj, N, ck)
            V = V + (0.8 * np.maximum(h + B["eps"] * ck / 6.0, 0) * w)[:, None] * N
        V = _taubin(V, adj, w, 3)
    for _ in range(4):  # remove the faceting the one-sided fill leaves, then fill once more at the measured scale (k=8) with a margin
        V = _taubin(V, adj, w, 14)
        for _ in range(8):
            N = _vnormals(V, F)
            V = V + (0.8 * np.maximum(_curv(V, adj, N, 8) + 4 * B["eps"] * 8 / 6.0, 0) * w)[:, None] * N
    V = _taubin(V, adj, w, 6)
    cheek_m = wmask & (V[:, 2] > zb + 0.03) & (V[:, 2] < zb + 0.15)
    cran_m = wmask & (Vr[:, 2] > 0.55) & (Vr[:, 2] < 0.78)
    crw = 2 * float(np.abs(Vr[cran_m][:, 0]).max())
    for _ in range(3):  # keep the cheeks narrower than the cranium at the temples; trim only below the eyes (the eyeballs are not scaled)
        cw = 2 * float(np.abs(V[cheek_m][:, 0]).max())
        print("TRIM cheek w %.3f cranium %.3f ratio %.3f -> target %.3f" % (cw, crw, cw / crw, B["ratio"]))
        if cw <= B["ratio"] * crw:
            break
        V[:, 0] *= 1 + (B["ratio"] * crw / cw - 1) * np.exp(-0.5 * ((V[:, 2] - 0.26) / 0.06) ** 2) * sstep(0.12, 0.2, V[:, 2]) * (1 - sstep(0.31, 0.34, V[:, 2]))
    D = V - Vr
    front = (Vr[:, 1] < -0.3).astype(float)
    D[:, 2] += lift * (xr / hm) ** 2 * np.exp(-0.5 * ((zr - z0) / 0.05) ** 2) * front * (1 - sstep(1.0, 1.5, xr / hm)) * (1 - sstep(0.12, 0.24, np.abs(zr - z0)))  # gentle smile: corners up
    # exact symmetry
    key = {tuple(np.round(p, 5)): i for i, p in enumerate(Vr)}
    mi = np.array([key.get((round(-p[0] + 0.0, 5) + 0.0, round(p[1], 5), round(p[2], 5)), -1) for p in Vr])
    ok = mi >= 0
    Dm = D.copy()
    Dm[ok] = 0.5 * (D[ok] + D[mi[ok]] * np.array([-1, 1, 1]))
    V1, Vs1 = Vr + Dm, Vs + Dm
    after = concave_report(V1, F, adj, zm, "after ")
    lipm = np.exp(-0.5 * ((xr / (0.85 * hm)) ** 2 + ((zr - z0 - 0.004) / 0.026) ** 2)) * front  # thin lips around the slit
    print("BABY slit arc z0=%.3f lift=%.4f (bins %d) hm=%.3f line length/Wface=%.3f (Wface %.3f) max |D|=%.4f sym %.4f" % (z0, lift, len(xs), hm, 2 * hm / Wf, Wf, np.abs(Dm).max(), ok.mean()))
    return V1, Vs1, dict(zm=z0, hm=hm, lift=0.0, lip=lipm, uv=Vr[:, [0, 2]].copy(), before=before, after=after, Wf=Wf)


def add_mouth_line(mat, info, B):
    """Crisp dark crease from a front-projected UV (x, z of the rest pose, so it follows the smile key): quadratic smile arc, thickest in the middle, tapering into the tucked corners."""
    t = mat.node_tree
    pr = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    src = pr.inputs["Base Color"].links[0].from_socket

    def mth(op, a=None, b=None, c=None):
        n = t.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                t.links.new(v, n.inputs[i])
        return n.outputs[0]

    uv = t.nodes.new("ShaderNodeUVMap")
    uv.uv_map = "front"
    sp = t.nodes.new("ShaderNodeSeparateXYZ")
    t.links.new(uv.outputs[0], sp.inputs[0])
    r = mth("MULTIPLY", mth("ABSOLUTE", sp.outputs[0]), 1.0 / info["hm"])
    r2 = mth("MULTIPLY", r, r)
    vc = mth("MULTIPLY_ADD", r2, info["lift"], info["zm"])
    dz = mth("ABSOLUTE", mth("SUBTRACT", sp.outputs[1], vc))  # UV = (x, z): v is the Y output
    half = mth("MULTIPLY_ADD", r2, -0.55 * B["line"]["w0"], B["line"]["w0"])
    mr = t.nodes.new("ShaderNodeMapRange")
    mr.clamp = True
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, 0.0
    t.links.new(dz, mr.inputs["Value"])
    t.links.new(mth("MULTIPLY", half, 0.35), mr.inputs["From Min"])
    t.links.new(half, mr.inputs["From Max"])
    me = t.nodes.new("ShaderNodeMapRange")
    me.clamp = True
    me.inputs["From Min"].default_value, me.inputs["From Max"].default_value = 0.88, 1.04
    me.inputs["To Min"].default_value, me.inputs["To Max"].default_value = 1.0, 0.0
    t.links.new(r, me.inputs["Value"])
    fac = mth("MULTIPLY", mth("MULTIPLY", mr.outputs[0], me.outputs[0]), B["line"]["k"])
    mx = t.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    t.links.new(fac, mx.inputs[0])
    t.links.new(src, mx.inputs[6])
    mx.inputs[7].default_value = (*lin(B["line"]["col"]), 1.0)
    t.links.new(mx.outputs[2], pr.inputs["Base Color"])


BABYINFO = {}


def build_head(name, K, coll):
    base = B.load_base()
    Pn = np.c_[base["hv"][:, 0] / HS, base["hv"][:, 1] / HS, (base["hv"][:, 2] - ZC) / HS]
    Pn = symmetrize(Pn)
    ec0 = np.array([[e["c"][0] / HS, e["c"][1] / HS, (e["c"][2] - ZC) / HS] for e in base["eyes"]])
    F = [tuple(f) for f in B.orient(Pn, base["hf"])]
    wm = make_wmap(K["wmap"])
    P0 = Pn.copy()
    P0[:, 2] = wm(P0[:, 2])
    E0 = ec0.copy()
    E0[:, 2] = wm(E0[:, 2])
    stack = np.vstack([P0, E0])
    Qr = apply_ops(stack, K["ops"])
    smile_ops = [op for op in K["smile"] if abs(op["c"][1] + 0.52) > 1e-6] + [bend(0.026, 0.010)]
    Qs = apply_ops(stack, K["ops"] + smile_ops)
    Fq = [tuple(f) for f in F]
    for Q in (Qr, Qs):
        Q[:len(P0)] = mouth_smooth(Q[:len(P0)], Fq, Pn, K.get("mouth_smooth", 2))
    # normalise: chin -> 0, crown -> 1, neck stump to -0.30
    n = len(P0)
    front = Qr[:n][(Qr[:n, 1] < -0.3) & (np.abs(Qr[:n, 0]) < 0.12) & (Qr[:n, 2] < 0.25)]
    chin, crown = front[:, 2].min(), Qr[:n, 2].max()
    s = 1.0 / (crown - chin)

    def norm(Q):
        Q = Q.copy()
        Q[:, 2] -= chin
        Q *= s
        wmin = Q[:n, 2].min()
        Q[:, 2] += (-0.30 - wmin) * sstep(0.0, wmin, Q[:, 2])
        return Q
    Qr, Qs = norm(Qr), norm(Qs)
    selm = (np.abs(Pn[:, 2] - 0.213) < 0.008) & (Pn[:, 1] < -0.44) & (np.abs(Pn[:, 0]) < 0.2)
    MOUTH[name] = 2 * np.abs(Qr[:n][selm][:, 0]).max()
    M1, M2, M3 = masks(Pn, K)
    Vr, Fs = subdiv_eval(Qr[:n], F, 2)
    Vs, _ = subdiv_eval(Qs[:n], F, 2)
    sm1, _ = subdiv_eval(M1, F, 2)
    sm2, _ = subdiv_eval(M2, F, 2)
    sm3, _ = subdiv_eval(M3, F, 2)
    if K.get("baby"):
        V0 = Vr
        K["baby"]["eye"] = (Qr[n:][0] + np.array([0, 0, 0.04]), R0 * K["eye_s"] * s)
        Vr, Vs, info = baby_face(Vr, Vs, Fs, K["baby"], float(Qr[:n][selm][:, 2].mean()), sm1[:, 2] < 0.25, float(Qr[n:][0][2]) + 0.04)
        sm2[:, 0] = info["lip"]
        BABYINFO[name] = info
    if os.environ.get('DUMP') and name == 'kid':
        np.savez(os.environ['DUMP'], Vr=Vr, Vs=Vs, F=np.array(Fs), sm1=sm1, sm2=sm2, sm3=sm3, ecs=Qr[n:], s=s, mz=float(Qr[:n][selm][:, 2].mean()))
    ne = Vr[sm1[:, 2] < 0.25]
    DIAG[name] = ne
    EARV[name] = Vr[(sm1[:, 2] > 0.5) & (Vr[:, 0] > 0)]
    Qn = Qr[:n]
    mi = np.where((np.abs(Pn[:, 0]) < 0.012) & (Pn[:, 1] < -0.35))[0]
    mi = mi[np.argsort(Qn[mi, 2])]
    zs, ys = Qn[mi, 2], Qn[mi, 1]
    ti = int(np.argmin(ys))
    i = ti
    while i > 0 and ys[i - 1] >= ys[i]:
        i -= 1
    mz = float(Qn[selm][:, 2].mean())
    hw = lambda a, b: 2 * float(np.abs(ne[(ne[:, 2] >= a) & (ne[:, 2] <= b)][:, 0]).max())  # noqa: E731
    cheek, cran = hw(mz + 0.03, mz + 0.15), hw(0.55, 0.78)
    prof = " ".join("%.2f:%.3f" % (z0, hw(z0 - 0.02, z0 + 0.02)) for z0 in np.arange(0.10, 0.80, 0.06))
    print("DIAG %s: tip z=%.3f sub z=%.3f mouth z=%.3f | nose-mouth/mouth-chin=%.2f | cheek w=%.3f cranium w=%.3f ratio=%.3f | ymouth=%.3f ytip=%.3f" % (
        name, zs[ti], zs[i], mz, (zs[i] - mz) / mz, cheek, cran, cheek / cran, float(Qn[selm][:, 1].min()), float(ys[ti])))
    print("PROFILE %s: %s" % (name, prof))
    LM[name] = (mz, float(zs[i]), float(Qn[selm][:, 1].min()))
    o = mesh_obj("head_" + name, Vr, Fs, True, coll)
    o.shape_key_add(name="Basis")
    sk = o.shape_key_add(name="smile")
    sk.data.foreach_set("co", Vs.ravel())
    for nm, a in (("m1", sm1), ("m2", sm2), ("m3", sm3)):
        set_colors(o, nm, np.clip(a, 0, 1))
    skm = dict(skin=K["skin"]["skin"], rosy=K["skin"]["rosy"], lip=K["skin"]["lip"], lid=K["skin"]["lid"])
    mat = skin_material("skin_" + name, dict(K["skin"], **skm))
    if K["skin"].get("freckle"):
        add_freckles(mat, lin("#9A5A3A"))
    if K.get("baby"):
        uvl = o.data.uv_layers.new(name="front")
        vi = np.empty(len(o.data.loops), np.int32)
        o.data.loops.foreach_get("vertex_index", vi)
        uvl.data.foreach_set("uv", BABYINFO[name]["uv"][vi].ravel())
        add_mouth_line(mat, BABYINFO[name], K["baby"])
    o.data.materials.append(plain_material("clay", "#D0CBC4", 0.55) if os.environ.get("CLAY") else mat)
    return o, Vr, Fs, Qr[n:], s


def add_freckles(mat, colour):
    t = mat.node_tree
    pr = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
    src = pr.inputs["Base Color"].links[0].from_socket
    tc = t.nodes.new("ShaderNodeTexCoord")
    vor = t.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 80.0
    vor.inputs["Randomness"].default_value = 1.0
    t.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    sep = t.nodes.new("ShaderNodeSeparateColor")
    t.links.new(vor.outputs["Color"], sep.inputs[0])
    pick = t.nodes.new("ShaderNodeMath")
    pick.operation = "GREATER_THAN"
    t.links.new(sep.outputs[0], pick.inputs[0])
    pick.inputs[1].default_value = 0.52
    mr = t.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = 0.09, 0.2
    mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.0, 0.0
    mr.clamp = True
    t.links.new(vor.outputs["Distance"], mr.inputs["Value"])
    a1 = next(n for n in t.nodes if n.type == "ATTRIBUTE" and n.attribute_name == "m1")
    s1 = a1.outputs["Color"].links[0].to_node
    face = t.nodes.new("ShaderNodeMath")
    face.operation = "ADD"
    face.use_clamp = True
    t.links.new(s1.outputs[0], face.inputs[0])
    t.links.new(s1.outputs[1], face.inputs[1])
    m = t.nodes.new("ShaderNodeMath")
    m.operation = "MULTIPLY"
    t.links.new(mr.outputs[0], m.inputs[0])
    t.links.new(pick.outputs[0], m.inputs[1])
    m2 = t.nodes.new("ShaderNodeMath")
    m2.operation = "MULTIPLY"
    t.links.new(m.outputs[0], m2.inputs[0])
    t.links.new(face.outputs[0], m2.inputs[1])
    mx = t.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    t.links.new(m2.outputs[0], mx.inputs[0])
    t.links.new(src, mx.inputs[6])
    mx.inputs[7].default_value = (*colour, 1.0)
    mx.inputs[0].default_value = 0.0
    t.links.new(m2.outputs[0], mx.inputs[0])
    t.links.new(mx.outputs[2], pr.inputs["Base Color"])


def build_char(name, coll_root):
    K = CAST[name]
    coll = bpy.data.collections.new("HEAD_" + name)
    coll_root.children.link(coll)
    head, Vh, Fh, ecs, s = build_head(name, K, coll)
    surf = Surf(Vh, Fh, (0.0, 0.0, 0.55))
    rig = bpy.data.objects.new("RIG_" + name, None)
    rig.empty_display_type = "PLAIN_AXES"
    rig.empty_display_size = 0.05
    coll.objects.link(rig)
    objs = dict(head=head)
    R = R0 * K["eye_s"] * s
    # eyes: fit ball to the lids, iris size from the opening, upper lid over `cover` of the iris
    balls, ris = [], []
    for k, side in enumerate((1, -1)):
        ce = ecs[k].copy() if ecs[k][0] * side > 0 else ecs[1 - k].copy()
        z0 = ce[2]
        for _ in range(3):
            ring = PT.lid_margin(Vh, ce, R)
            if ring is None:
                break
            up = PT.upper_arc(ring, ce, R, side)
            mid = up[np.abs(up[:, 0] - ce[0]) < 0.3 * R]
            zt = (mid if len(mid) else up)[:, 2].max()
            wopen = ring[:, 0].max() - ring[:, 0].min()
            ri = float(np.clip(K["k_iris"] * wopen / (2 * R), 0.32, 0.64))
            ce[2] = float(np.clip(zt - ri * R * (1 - 2 * K["cover"]), z0 - 0.04, z0 + 0.04))
        ris.append(ri)
        balls.append((ce, ring, side))
        print("EYE %s side %+d: R=%.4f open=%.3f iris_r=%.2f dz=%+.3f eye/face width=%.3f" % (name, side, R, wopen, ri, ce[2] - z0, wopen / (2 * np.abs(Vh[:, 0]).max() * 0.82)))
    if K.get("eye_clear", True):
        # skin must never sit inside the eyeball (sclera would poke through the lower lid), in every shape key: push those verts out to 1.03 R
        def eye_push(P):
            disp = np.zeros_like(P)
            for ce, ring, side in balls:
                dv = P - ce
                r = np.linalg.norm(dv, axis=1)
                m = (r < 1.02 * R) & (r > 0.9 * R) & (dv[:, 1] < -0.1 * R)
                disp[m] += dv[m] / r[m, None] * (1.03 * R - r[m])[:, None]
            return disp
        for key in head.data.shape_keys.key_blocks:
            co = np.empty(len(Vh) * 3, np.float32)
            key.data.foreach_get("co", co)
            co = co.reshape(-1, 3).astype(float)
            d = eye_push(co)
            print("EYECLEAR %s %s: %d verts, max push %.4f" % (name, key.name, int((np.abs(d).sum(1) > 0).sum()), np.abs(d).max()))
            key.data.foreach_set("co", (co + d).ravel())
            if key.name == "Basis":
                Vh += d
        head.data.update()
        for i, (ce, ring, side) in enumerate(balls):
            r2 = PT.lid_margin(Vh, ce, R)
            balls[i] = (ce, r2 if r2 is not None else ring, side)
    sel = (Vh[:, 1] < -0.12) & (Vh[:, 2] > 0.25) & (Vh[:, 2] < 0.6)
    Wf = 2 * np.abs(Vh[sel][:, 0]).max()
    ew = balls[0][1][:, 0].max() - balls[0][1][:, 0].min()
    gap = 2 * (balls[0][0][0] - balls[0][1][:, 0].max() * 0 - (balls[0][1][:, 0].min() if balls[0][0][0] > 0 else 0))
    inner = balls[0][1][:, 0].min() if balls[0][0][0] > 0 else -balls[0][1][:, 0].max()
    print("METRIC %s: W=%.3f eye_w/W=%.3f gap/eye_w=%.2f eyeline=%.3f" % (name, Wf, ew / Wf, 2 * inner / ew, balls[0][0][2]))
    print("METRIC2 %s: mouth/W=%.3f" % (name, MOUTH[name] / Wf))
    ne = DIAG[name]
    hwe = float(np.abs(ne[np.abs(ne[:, 2] - balls[0][0][2]) < 0.03][:, 0]).max())
    outer = float(np.abs(balls[0][1][:, 0]).max())
    Wfe = 2 * hwe
    inn = float(np.abs(balls[0][1][:, 0]).min())
    ewid = outer - inn
    print("METRIC3 %s (Wface=%.3f at eye level, ears excluded): eye_w/Wface=%.3f gap/eye_w=%.2f outer corner inside=%.3f Wface mouth/Wface=%.3f eye h/w=%.2f" % (
        name, Wfe, ewid / Wfe, 2 * inn / ewid, (hwe - outer) / Wfe, MOUTH[name] / Wfe, float(balls[0][1][:, 2].max() - balls[0][1][:, 2].min()) / ewid))
    ri = float(np.mean(ris))
    pix = iris_pixels(1024, ri, K["pupil"], *K["iris"], seed=hash(name) % 97)
    emat = eye_material("eye_" + name, pix)
    cmat = cornea_material("cornea_" + name, 0.9)
    V1, F1 = uv_sphere(64, 32)
    cosT = -V1[:, 1]
    Vc = V1 * (1.012 + 0.04 * sstep(0.80, 1.0, cosT))[:, None]
    lashmat = plain_material("lash_" + name, "#1B100C", 0.35)
    lashP = Pack()
    eyes, corneas = [], []
    for ce, ring, side in balls:
        b = mesh_obj("eye_%s_%+d" % (name, side), V1, F1, True, coll)
        b.location, b.scale = Vector(ce), (R, R, R)
        b.rotation_mode = "QUATERNION"
        b.data.materials.append(emat)
        c = mesh_obj("cornea_%s_%+d" % (name, side), Vc, F1, True, coll)
        c.location, c.scale = Vector(ce), (R, R, R)
        c.rotation_mode = "QUATERNION"
        c.data.materials.append(cmat)
        eyes.append(b)
        corneas.append(c)
        c.parent = rig
        b.parent = rig
        if ring is not None:
            PT.lash_line(lashP, PT.upper_arc(ring, ce, R, side), ce, R, side, K["lash"])
    lash = lashP.build("lashes_" + name, coll, subsurf=1)
    lash.data.materials.append(lashmat)
    objs.update(eyes=eyes, corneas=corneas, lash=lash)
    ece = np.array([abs(balls[0][0][0]), balls[0][0][1], balls[0][0][2]])
    rng = np.random.default_rng(11)
    hroot, htip, hr, hs, hsss, hvar = K["hair"]
    hmat = hair_material("hair_" + name, hroot, htip, hr, hs, hsss, hvar, 0.45 if name == "grandpa" else 0.0)
    bp = PT.brow_band(surf, ece, K["brow"])
    brow = bp.build("brows_" + name, coll, subsurf=1)
    brow.data.materials.append(hair_material("brow_" + name, hroot, htip, 0.4, 0.2, 0.0, 0.25) if name != "grandpa" else hmat)
    objs["brow"] = brow
    ear = Vh[np.abs(Vh[:, 0]) > 0.82 * np.abs(Vh[:, 0]).max()]
    ear_top = ear[np.argmax(ear[:, 2])] * np.array([1, 1, 1])
    lobe = ear[np.argmin(ear[:, 2])]
    if name == "grandpa":
        bspec = []
        Kb = K["brow"]
        for side in (1, -1):
            last_y = -9.0
            for u in np.linspace(0, 1, 15):
                x = ece[0] * side + side * (Kb["x0"] + u * (Kb["x1"] - Kb["x0"]))
                w = ece[2] + Kb["w0"] + Kb["arch"] * (1 - ((u - Kb["peak"]) / 0.62) ** 2) - 0.012 * u * u
                p, nrm = surf.front(x, w)
                if p is None:
                    continue
                tp = 1.05 - 0.5 * u ** 1.3
                nrm = outward(p, nrm)
                if bspec and abs(p[1] - last_y) > 0.025:
                    break
                last_y = p[1]
                r = (0.034, 0.032, 0.046 * tp)
                bspec.append((tuple(p + nrm * r[1] * 0.25), r, 0))
        Vm, Fm = PT.solid_mass(bspec, 0.0055, 20)
        bpm = PT.mass_object("brow_mass", Vm, Fm, rng, coll)
        bpm.data.materials.append(hmat)
        bpy.data.objects.remove(brow)
        objs["brow"] = bpm
        print("BROW mean thickness %.3f" % float(np.mean([2 * s[1][2] for s in bspec])))
        bl = PT.brow_locks(surf, ece, K["locks"]).build("brow_locks", coll, subsurf=1)
        bl.data.materials.append(hmat)
        objs["brow_locks"] = bl
        bspecs = [((sx * c[0], c[1], c[2]), tuple(x * 1.06 for x in r), sx * rot) for sx in (1, -1) for (c, r, rot) in BEARD]
        bspecs += [(c, tuple(x * 1.06 for x in r), rot) for c, r, rot in BEARD_MID]
        mz_, sz_, ym_ = LM[name]
        zc = mz_ + 0.012 + 0.5 * (sz_ - mz_ - 0.02)
        hh = 0.5 * (sz_ - mz_ - 0.012)
        yl = ym_ - 0.02
        for sx in (1, -1):
            for (mx, dy, dz, rr, rot) in MOUSTACHE:
                bspecs.append(((sx * mx, yl + dy, zc + dz * hh), (rr[0], rr[1], rr[2] * hh), sx * rot))
        print("MOUSTACHE zc=%.3f half-h=%.3f y=%.3f (mouth z %.3f, nose base z %.3f)" % (zc, hh, yl, mz_, sz_))
        Vb, Fb = PT.solid_mass(bspecs, 0.0125, 70)
        Vb = PT.grooves(Vb, Fb, 3.6, 0.026, 0.4, region=lambda V: sstep(-0.15, -0.30, V[:, 1]))
        o = PT.mass_object("beard", Vb, Fb, rng, coll)
        o.data.materials.append(hmat)
        objs["beard"] = o
        ev = EARV[name]
        ez, ez0 = float(ev[:, 2].max()), float(ev[:, 2].min())
        print("EAR %s: top z %.3f lobe z %.3f (old ear_top z %.3f)" % (name, ez, ez0, float(ear_top[2])))
        tspecs = []
        for sx in (1, -1):
            for u in np.linspace(0, 1, 13):
                az = math.radians(90 + 36 * u)
                zt = ez + 0.03 - 0.19 * u ** 1.1
                p, nrm = surf.ray(np.array([0.0, 0.0, zt]), np.array([sx * math.sin(az), -math.cos(az), 0.0]))
                if p is None:
                    continue
                nrm = outward(p, nrm)
                tp = 1.0 - 0.5 * u ** 1.3
                r = (0.050 * tp + 0.006, 0.030 * tp + 0.004, 0.050 * tp + 0.006)
                tspecs.append((tuple(p + nrm * r[1] * 0.15), r, sx * math.degrees(az)))
        Vt, Ft = PT.solid_mass(tspecs, 0.007, 16)
        o = PT.mass_object("tufts", Vt, Ft, rng, coll)
        o.data.materials.append(hmat)
        objs["tufts"] = o
        gl, lenses = PT.glasses(surf, ece, R, ear_top, coll=coll)
        gl.data.materials.append(plain_material("metal_" + name, "#C9C2B0", 0.22, 1.0))
        lm = cornea_material("lens", 0.0, 0.35, 0.07)
        for le in lenses:
            le.data.materials.append(lm)
            le.parent = rig
        gl.parent = rig
        objs["glasses"] = gl
    elif name == "neighbour":
        pc, pr_ = K["puff"]
        o = PT.hair_curls(surf, rng, np.array(pc), pr_, n_root=620, n_puff=900, hl_front=0.83, ps=(1.28, 1.10, 0.90), fine=0.80, temple=0.05).build("hair", coll, subsurf=1)
        ob = PT.baby_hair(surf, rng, 0.83, 120, 0.05).build("hair_baby", coll, subsurf=1)
        ob.data.materials.append(hmat)
        objs["hair_baby"] = ob
        o.data.materials.append(hmat)
        objs["hair"] = o
        h2 = PT.hoops(lobe, coll=coll)
        h2.data.materials.append(plain_material("gold", "#D9A441", 0.25, 1.0))
        objs["hoops"] = h2
    else:
        o = PT.hair_kid(surf, ece, rng).build("hair", coll, subsurf=1)
        o.data.materials.append(hmat)
        objs["hair"] = o
    for k_, o in objs.items():
        for oo in (o if isinstance(o, list) else [o]):
            oo.parent = rig
    # neck cut
    lo = Vh[Vh[:, 2] < Vh[:, 2].min() + 0.03]
    neck = bpy.data.objects.new("NECK_" + name, None)
    neck.empty_display_type = "ARROWS"
    neck.empty_display_size = 0.08
    neck.location = Vector(lo.mean(0))
    neck["head_height"] = 1.0
    coll.objects.link(neck)
    neck.parent = rig
    return dict(coll=coll, rig=rig, objs=objs, eyes=eyes, corneas=corneas, head=head, K=K, neck=neck, Vh=Vh)


def brows(surf, ece, K):
    return PT.brows(surf, ece, K["brow"])


# ------------------------------------------------------------------ sheet scene
def shoulders(name, K):
    V, F = uv_sphere(48, 24)
    rx, ry, rz = K["sh"]
    V = V * np.array([rx, ry, rz]) + np.array([0, 0.06, K.get("sh_z", -0.10) - rz])
    o = mesh_obj("shoulders_" + name, V, F, True)
    o.data.materials.append(plain_material("cloth_" + name, K["cloth"], 0.8, 0.0, 0.5))
    return o


def aim_eyes(ch, yaw, cam_pos, track, max_deg=24):
    Rz = Matrix.Rotation(-math.radians(yaw), 3, "Z")
    for e, c in zip(ch["eyes"], ch["corneas"]):
        q = Vector((0, 0, 0)).to_track_quat("Y", "Z")  # identity
        q = (Matrix.Rotation(0, 3, "Z")).to_quaternion()
        if track and os.environ.get("AIM") != "0":
            wp = Matrix.Rotation(math.radians(yaw), 3, "Z") @ e.location
            v = Rz @ (Vector(cam_pos) - wp)
            if os.environ.get("AIM") == "2":
                v.x = -v.x
            q = Vector((0, -1, 0)).rotation_difference(v.normalized())
            ang = q.angle
            if ang > math.radians(max_deg):
                q = Matrix.Identity(3).to_quaternion().slerp(q, math.radians(max_deg) / ang)
        e.rotation_quaternion = q
        c.rotation_quaternion = q


def run(argv):
    import apply_style as A
    a = dict(zip(argv[::2], argv[1::2]))
    chars = a.get("--chars", "grandpa,neighbour,kid").split(",")
    views = a.get("--views", "front,q3,profile,q3s").split(",")
    res = int(a.get("--res", 560))
    samples = int(a.get("--samples", 32))
    tag = a.get("--tag", "heads_v7_3")
    outd = a.get("--out", OUT + "/frames")
    os.makedirs(outd, exist_ok=True)
    sc_, cam = new_scene((res, int(res * 1.25)))
    root = sc_.collection
    cast = {n: build_char(n, root) for n in chars}
    if "--blend" in a:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.expanduser(a["--blend"]), copy=True)
        print("SAVED", a["--blend"])
    if "--norender" in a:
        return
    sh = {n: shoulders(n, CAST[n]) for n in chars}
    A.apply_style(sc_, "feature-film", samples)
    try:
        sc_.eevee.use_raytracing = True
    except Exception:  # noqa: BLE001
        pass
    # catch-light: one soft box linked to the corneas only
    cl = bpy.data.lights.new("catch", "AREA")
    cl.shape, cl.size, cl.energy = "SQUARE", 3.0, 2600
    co = bpy.data.objects.new("catch", cl)
    sc_.collection.objects.link(co)
    co.location = (-2.6, -3.6, 2.2)
    aim(co, (0, 0, 0.5))
    lc = bpy.data.collections.new("cornea_recv")
    for n in chars:
        for c in cast[n]["corneas"]:
            lc.objects.link(c)
    try:
        co.light_linking.receiver_collection = lc
    except Exception as ex:  # noqa: BLE001
        print("light linking failed", ex)
    for n in chars:
        K = cast[n]["K"]
        for k, ch in cast.items():
            ch["coll"].hide_render = k != n
        sh[n].hide_render = False
        for k, o in sh.items():
            o.hide_render = k != n
        zc, hh = K["frame"]
        if os.environ.get("FACE"):
            zc, hh = 0.40, 1.22
        if os.environ.get("FR"):
            zc, hh = [float(t) for t in os.environ["FR"].split(",")]
        D = hh / 0.267
        cam.location = (0, -D, zc)
        aim(cam, (0, 0, zc))
        for v in views:
            yaw, smile = VIEWS[v]
            ch = cast[n]
            ch["rig"].rotation_euler = (0, 0, math.radians(yaw))
            sh[n].rotation_euler = (0, 0, math.radians(yaw * 0.35))
            ch["head"].data.shape_keys.key_blocks["smile"].value = float(smile)
            aim_eyes(ch, yaw, cam.location, v != "profile")
            sc_.render.filepath = "%s/%s_%s_%s.png" % (outd, tag, n, v)
            bpy.ops.render.render(write_still=True)
            print("RENDERED", sc_.render.filepath)


if __name__ == "__main__":
    run(sys.argv[sys.argv.index("--") + 1:])
