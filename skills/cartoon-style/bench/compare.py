"""Side-by-side sheet of the same shots for several styles (columns = styles, rows = shots).
Run:  Blender -b -P compare.py -- styleA styleB styleC [--shots wide,medium,head,prop,strip3] [--out path.jpg]
Needs each style rendered first (render_bench.py). Out: ~/Desktop/cartoon-pipeline/styles/compare.jpg"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cs_sheet as C  # noqa: E402
import cs_util as U  # noqa: E402


def main():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    shots, out, names = ["wide", "medium", "head", "prop", "strip3"], os.path.join(U.OUT_ROOT, "compare.jpg"), []
    i = 0
    while i < len(a):
        if a[i] == "--shots":
            shots, i = a[i + 1].split(","), i + 2
        elif a[i] == "--out":
            out, i = a[i + 1], i + 2
        else:
            names.append(a[i])
            i += 1
    n, gap = len(names), 8
    tw = (1400 - gap * (n + 1)) // n
    th = round(tw * 9 / 16)
    head, lab = 30, 12
    H = head + len(shots) * (th + lab + gap) + gap
    c = C.blank(1400, H)
    for j, nm in enumerate(names):
        x = gap + j * (tw + gap)
        C.text(c, x, 8, nm, 3)
        for r, s in enumerate(shots):
            p = os.path.join(U.OUT_ROOT, nm, s + ".png")
            y = head + r * (th + lab + gap)
            if os.path.exists(p):
                C.paste(c, C.load(p, tw), x, y)
            C.text(c, x, y + th + 3, s, 1)
    print("COMPARE", C.save_jpg(c, out))


main()
