"""quick workbench preview of bodies.blend in rest pose: front / side / 3-4, ortho. Usage: blender -b bodies.blend -P v7_preview.py -- out_prefix"""
import bpy, sys, math
from mathutils import Vector
out = sys.argv[sys.argv.index("--") + 1]
sc = bpy.context.scene
xs = {"grandpa": -1.5, "neighbour": 0.0, "kid": 1.5}
for n, x in xs.items():
    a = bpy.data.objects.get("RIG_" + n)
    if a: a.location.x = x
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"; sc.display.shading.show_cavity = False
sc.world = bpy.data.worlds.new("w"); sc.world.color = (0.8, 0.8, 0.8)
sc.render.resolution_x, sc.render.resolution_y = 1600, 720
for m in bpy.data.materials:
    if m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
        m.diffuse_color = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.4*2.1
for view, az in (("front", 0), ("side", 90), ("q", 35)):
    r = 12; cam.location = (r*math.sin(math.radians(az)) + 0, -r*math.cos(math.radians(az)), 0.85)
    if view == "side": cam.location.x = 0
    d = Vector((0, 0, 0.85)) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = 4.6
    sc.render.filepath = out + view + ".png"
    bpy.ops.render.render(write_still=True)
