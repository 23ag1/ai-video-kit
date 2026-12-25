"""Round 6 eye probe: opening geometry of the three faces without building bodies/hair (a few seconds each).
  Blender -b -P cf_eye_probe.py -- tv-2d      prints per character: opening width ow, height oh, h:w, eye centre, margins, gap/ow, iris placement (for the lid targets in cf_cast_base.CAST warp)."""
import copy
import sys

import numpy as np

HERE = __file__.rsplit("/", 1)[0]
sys.path.insert(0, HERE)
import cf_genre as G  # noqa: E402

B, C = G.B, G.C
sty = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "tv-2d"
S0, ef = G.style_dict(sty)
TARGET = dict(grandpa=(1.0, 0.16, 0.045), neighbor=(1.0, 0.16, 0.035), kid=(0.92, 0.15, 0.09))   # gap/ow, lid cover of the iris, white under the iris / ow


def measure(nm):
    K = copy.deepcopy(C.CAST[nm])
    K["eye_scale"] *= ef
    if G.BODIES:
        G.BD.apply_spec(K)
    c = C.setup(K, G.RES)
    eo = B.eye_openings(c)
    H = c["H"]
    e = eo[0]
    ow = float(np.mean([max(x["xs"]) - min(x["xs"]) for x in eo]))
    top, bot = float(max(e["top"])), float(min(e["bot"]))
    cen = [0.5 * (max(x["xs"]) + min(x["xs"])) for x in eo]
    zc = e["c"][1]
    d_ = G.IRIS_D[nm] * ow
    return dict(ow=ow, top=top, bot=bot, zc=zc, gap=(abs(cen[0] - cen[1]) - ow), hw=(top - bot) / ow, cover=(zc + d_ / 2 - top) / d_, low=(zc - d_ / 2 - bot) / ow, d=d_)


SOLVE = "--solve" in sys.argv
for nm in G.ORDER:
    w = C.CAST[nm]["warp"]
    for it in range(14 if SOLVE else 1):
        m = measure(nm)
        gr, cv, gl = TARGET[nm]
        if SOLVE:
            t_off, b_off, d_t, d_b = w["lid"]
            top_t = m["zc"] + m["d"] / 2 * (1 - 2 * cv)
            bot_t = m["zc"] - m["d"] / 2 - gl * m["ow"]
            w["eye_in"] += 0.7 * (m["gap"] - gr * m["ow"]) / 1.6
            w["lid"] = (t_off, b_off, d_t + 0.9 * (m["top"] - top_t), d_b + 0.9 * (bot_t - m["bot"]))
    print("EYEPROBE %-8s ow %.4f h:w %.3f cover %.3f low/ow %.3f gap/ow %.3f | eye_in=%.4f lid=%s" % (nm, m["ow"], m["hw"], m["cover"], m["low"], m["gap"] / m["ow"], w["eye_in"], tuple(round(v, 4) for v in w["lid"])))
