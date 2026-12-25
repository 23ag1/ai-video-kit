"""Colour-management check: a flat emission plane per palette HEX must render within 0.02 (sRGB 0..1) of the HEX.
Run: Blender -b -P swatch_test.py -- ["#E8452C" ...]   (default: a few test colours). Prints SWATCH lines, exit-prints PASS/FAIL."""
import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply_style as A  # noqa: E402
import cs_util as U  # noqa: E402

hexes = [a for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if a.startswith("#")] or ["#F3EADB", "#C8664A", "#34477A", "#2B2118", "#8BA388"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 64 * len(hexes), 64
for i, h in enumerate(hexes):
    me = bpy.data.meshes.new("s%d" % i)
    me.from_pydata([(i, 0, 0), (i + 1, 0, 0), (i + 1, 1, 0), (i, 1, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new("s%d" % i, me)
    sc.collection.objects.link(o)
    m = bpy.data.materials.new("m%d" % i)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs[0].default_value = U.hex_lin(h)
    nt.links.new(em.outputs[0], out.inputs[0])
    me.materials.append(m)
cd = bpy.data.cameras.new("c")
cd.type, cd.ortho_scale = "ORTHO", float(len(hexes))
cam = bpy.data.objects.new("c", cd)
cam.location = (len(hexes) / 2, 0.5, 5)
sc.collection.objects.link(cam)
sc.camera = cam
A.apply_style(sc, None, 8)
sc.render.filepath = "/tmp/cs_swatch.png"
bpy.ops.render.render(write_still=True)
im = bpy.data.images.load("/tmp/cs_swatch.png")
im.colorspace_settings.name = "Non-Color"
a = np.empty(len(im.pixels), np.float32)
im.pixels.foreach_get(a)
a = a.reshape(64, 64 * len(hexes), 4)
ok = True
for i, h in enumerate(hexes):
    got = a[32, 64 * i + 32, :3]
    want = np.array(U.hex_srgb(h))
    de = float(np.abs(got - want).max())
    ok &= de <= 0.02
    print("SWATCH %s want %s got %s dmax %.4f" % (h, np.round(want, 3), np.round(got, 3), de))
print("SWATCH_RESULT", "PASS" if ok else "FAIL", "view_transform=" + sc.view_settings.view_transform)
