"""Render the standard bench for one style and build its contact sheet.
Run:  Blender -b -P render_bench.py -- <style_name_or_path> [--res 960] [--samples 24] [--shots wide,head] [--rebuild] [--set a.b=v ...]
Out:  ~/Desktop/cartoon-pipeline/styles/<name>/{wide,medium,head,prop,strip1..3}.png + sheet.jpg
--tag x writes to <name>_x (experiments); --set layer.key=value overrides one knob (JSON value) for quick experiments, e.g. --set line.width_px=5"""
import json
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_style as A  # noqa: E402
import cs_sheet  # noqa: E402
import cs_util as U  # noqa: E402
import scene as B  # noqa: E402


def parse(argv):
    a = argv[argv.index("--") + 1:] if "--" in argv else []
    opts = dict(style=a[0] if a else "_neutral", res=960, samples=24, shots=None, rebuild="--rebuild" in a, sets=[], tag="")
    for i, t in enumerate(a):
        if t == "--res":
            opts["res"] = int(a[i + 1])
        elif t == "--samples":
            opts["samples"] = int(a[i + 1])
        elif t == "--shots":
            opts["shots"] = a[i + 1].split(",")
        elif t == "--tag":
            opts["tag"] = a[i + 1]
        elif t == "--set":
            opts["sets"].append(a[i + 1])
    return opts


def main():
    o = parse(sys.argv)
    sc = B.load_or_build(rebuild=o["rebuild"])
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = o["res"], round(o["res"] * 9 / 16), 100
    style = U.resolve(o["style"])
    for kv in o["sets"]:
        k, v = kv.split("=", 1)
        layer, key = k.split(".")
        style[layer][key] = json.loads(v)
    name = style["name"] if o["style"] not in ("_neutral",) else "_neutral"
    S = A.apply_style(sc, style, o["samples"])
    out = os.path.join(U.OUT_ROOT, name + ("_" + o["tag"] if o["tag"] else ""))
    os.makedirs(out, exist_ok=True)
    shots = json.loads(sc["cs_shots"])
    t0 = time.time()
    for s in shots:
        if o["shots"] and s["name"] not in o["shots"]:
            continue
        sc.camera = bpy.data.objects[s["cam"]]
        sc.frame_set(A.frame_for(sc, s["frame"]))
        A.update_camera(sc)
        sc.render.filepath = os.path.join(out, s["name"] + ".png")
        t1 = time.time()
        bpy.ops.render.render(write_still=True)
        print("RENDERED %s/%s %.1fs" % (name, s["name"], time.time() - t1))
    with open(os.path.join(out, "style_used.json"), "w") as f:
        json.dump(S, f, indent=1)
    if not o["shots"]:
        print("SHEET", cs_sheet.make_sheet(out, S, shots))
    print("TOTAL %.1fs" % (time.time() - t0))


main()
