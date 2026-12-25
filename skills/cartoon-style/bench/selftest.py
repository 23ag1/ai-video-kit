"""Self-test of the hand-off API. Run: Blender -b -P selftest.py
 1. static idempotence: same style rendered twice -> identical
 2. re-apply: apply A then B equals a fresh B (restore path leaves no residue)
Prints SELFTEST lines with max abs pixel difference (0..1) and PASS/FAIL (tolerance 0.004)."""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_style as A  # noqa: E402
import cs_sheet as C  # noqa: E402
import scene as B  # noqa: E402

OUT = "/tmp/cs_selftest_%s.png"


def shot(style, tag, fresh=True, prior=None):
    sc = B.load_or_build()
    sc.render.resolution_x, sc.render.resolution_y = 640, 360
    if prior:
        A.apply_style(sc, prior, 8)
    A.apply_style(sc, style, 8)
    sc.camera = bpy.data.objects["cam_medium"]
    sc.frame_set(2)
    sc.render.filepath = OUT % tag
    bpy.ops.render.render(write_still=True)
    return C.load(OUT % tag, 640)


a, b = shot("warm-ink", "a"), shot("warm-ink", "b")
c, d = shot("soft-clay", "c"), shot("soft-clay", "d", prior="graphic-flat")
ok = True
for name, x, y in (("idempotent warm-ink", a, b), ("reapply graphic-flat->soft-clay", c, d)):
    m = float(np.abs(x - y).max())
    ok &= m <= 0.004
    print("SELFTEST %s maxdiff %.4f %s" % (name, m, "PASS" if m <= 0.004 else "FAIL"))
print("SELFTEST_RESULT", "PASS" if ok else "FAIL")
