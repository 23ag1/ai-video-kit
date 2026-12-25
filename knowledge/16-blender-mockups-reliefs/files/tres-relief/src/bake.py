"""Bake a relief scene into the site format.

blender -b scene.blend -P bake.py -- --out DIR [--samples N] [--levels 0,5] [--scale 0.5]

Scene contract (built by build_scene.py):
  * collection "RELIEF": everything that rises off the wall (z >= 0 is relief)
  * object "WALL": the wall plane at z = 0
  * the scene is 16 x 12 units, camera ortho from +Z, 2048 x 1536 px
  * scene["relief_h"]: full relief height in units (level 5)

Outputs: level0..5.png (16-bit grey), height.png (16-bit), preview.png,
relief-<name>-a.webp / -b.webp are made by pack.py.
"""
import argparse
import os
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

W, H = 16.0, 12.0
RES_X, RES_Y = 2048, 1536
LEVELS = (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)

# Light: key from above and slightly right; dim sky fill gives AO.
# SUN_EL: key elevation in degrees. v3 was 36/28/0.3 (long soft shadows, 1.37 x height);
# v4 47/9/0.4: cast shadow 0.93 x height with a crisp edge, fill keeps it from going black.
_EL = math.radians(float(os.environ.get("SUN_EL", 47)))
_AZ = math.atan2(0.80, 0.28)
SUN_DIR = Vector((math.cos(_EL) * math.cos(_AZ), math.cos(_EL) * math.sin(_AZ),
                  math.sin(_EL))).normalized()      # direction TO the light
SUN_ANGLE = math.radians(float(os.environ.get("SUN_DEG", 9)))   # penumbra width
SUN_E = float(os.environ.get("SUN_E", 3.4))
SKY_E = float(os.environ.get("SKY_E", 0.2))
# Fill: shadowless soft light from lower left, so cast shadows keep a gradient by normal.
FILL_DIR = Vector((-0.45, -0.35, 0.82)).normalized()
FILL_E = float(os.environ.get("FILL_E", 0.4))
SH_K = float(os.environ.get("SH_K", 0.4))   # shadow knee
HI_K = float(os.environ.get("HI_K", 0.2))   # highlight knee
# Tone (display values 0..1): wall -> 0.55, shadows to -60/255, highlights to +25/255
WALL_T = 0.55
LO, HI = WALL_T - 60 / 255, WALL_T + 25 / 255


def args():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--samples", type=int, default=256)
    p.add_argument("--levels", default="0,1,2,3,4,5")
    p.add_argument("--scale", type=float, default=1.0, help="resolution scale for tests")
    p.add_argument("--noheight", action="store_true")
    p.add_argument("--tile", type=int, default=0, help="column tile: camera at y = -12*tile")
    return p.parse_args(sys.argv[sys.argv.index("--") + 1:])


def plaster_mat():
    mat = bpy.data.materials.get("plaster") or bpy.data.materials.new("plaster")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfDiffuse")
    bsdf.inputs["Color"].default_value = (0.8, 0.8, 0.8, 1)
    bsdf.inputs["Roughness"].default_value = 0.6
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return mat


def setup(scene, samples, scale, tile=0):
    for o in [o for o in scene.objects if o.type in ("CAMERA", "LIGHT")]:
        bpy.data.objects.remove(o)
    cam_d = bpy.data.cameras.new("cam")
    cam_d.type, cam_d.ortho_scale = "ORTHO", W
    cam_d.clip_start, cam_d.clip_end = 0.1, 100
    cam = bpy.data.objects.new("cam", cam_d)
    cam.location = (0, -H * tile, 40)
    scene.collection.objects.link(cam)
    scene.camera = cam

    sun_d = bpy.data.lights.new("sun", "SUN")
    sun_d.energy, sun_d.angle = SUN_E, SUN_ANGLE
    sun = bpy.data.objects.new("sun", sun_d)
    sun.rotation_euler = SUN_DIR.to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)
    if FILL_E > 0:
        fill_d = bpy.data.lights.new("fill", "SUN")
        fill_d.energy, fill_d.angle = FILL_E, math.radians(60)
        fill_d.use_shadow = False
        fill = bpy.data.objects.new("fill", fill_d)
        fill.rotation_euler = FILL_DIR.to_track_quat("Z", "Y").to_euler()
        scene.collection.objects.link(fill)

    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (1, 1, 1, 1)
    bg.inputs["Strength"].default_value = SKY_E
    scene.world = world

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.render.resolution_x, scene.render.resolution_y = RES_X, RES_Y
    scene.render.resolution_percentage = int(100 * scale)
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.image_settings.color_depth = "32"

    mat = plaster_mat()
    for o in scene.objects:
        if o.type in ("MESH", "CURVE"):
            o.data.materials.clear()
            o.data.materials.append(mat)


def render_linear(scene, tmp):
    scene.render.filepath = str(tmp)
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(str(tmp), check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[..., :3].mean(axis=2), (w, h)


def tone(lin, wall_lin):
    """Fixed curve, same for every level: wall -> WALL_T, soft-limit both ends."""
    r = lin / wall_lin                      # 1.0 on the flat wall
    out = np.empty_like(r)
    hi = r >= 1
    # highlights: +HI_SPAN at most, soft knee
    out[hi] = WALL_T + (HI - WALL_T) * np.tanh((r[hi] - 1) / HI_K)
    # shadows: down to LO at most
    out[~hi] = WALL_T - (WALL_T - LO) * np.tanh((1 - r[~hi]) / SH_K)
    return np.clip(out, 0, 1)


def save_grey16(arr, size, path):
    w, h = size
    img = bpy.data.images.new(path.stem, w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.repeat(arr[..., None], 4, axis=2)
    rgba[..., 3] = 1
    img.pixels.foreach_set(rgba.astype(np.float32).ravel())
    img.filepath_raw = str(path)
    img.file_format = "PNG"
    sc = bpy.context.scene
    st = sc.render.image_settings
    st.file_format, st.color_mode, st.color_depth = "PNG", "BW", "16"
    st.compression = 15
    vt = sc.view_settings.view_transform
    sc.view_settings.view_transform = "Raw"      # values are already display-ready
    img.save_render(str(path), scene=sc)
    sc.view_settings.view_transform = vt
    bpy.data.images.remove(img)
    st.file_format, st.color_depth = "OPEN_EXR", "32"
    st.color_mode = "RGB"


def main():
    a = args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    setup(scene, a.samples, a.scale, a.tile)
    relief = bpy.data.collections["RELIEF"]
    tmp = out / "_tmp.exr"

    # Calibrate on the flat wall (level 0), reused for every level.
    # per-object hide_render is ignored for modifier objects here: hide the collection
    relief.hide_render = True
    bpy.context.view_layer.update()
    flat, size = render_linear(scene, tmp)
    wall_lin = float(np.median(flat))
    print(f"[bake] wall linear {wall_lin:.4f} flat range {flat.min():.4f}..{flat.max():.4f}")
    relief.hide_render = False
    bpy.context.view_layer.update()

    root = bpy.data.objects.get("RELIEF_ROOT")
    for i in [int(s) for s in a.levels.split(",")]:
        k = LEVELS[i]
        if k == 0:
            arr = tone(flat, wall_lin)
        else:
            root.scale.z = k
            bpy.context.view_layer.update()
            lin, size = render_linear(scene, tmp)
            arr = tone(lin, wall_lin)
        save_grey16(arr, size, out / f"level{i}.png")
        print(f"[bake] level{i} k={k} min={arr.min():.3f} max={arr.max():.3f} "
              f"wall={np.median(arr):.3f}")
    root.scale.z = 1

    if not a.noheight:
        bake_height(scene, relief, out, tmp, size)
    tmp.unlink(missing_ok=True)


def bake_height(scene, relief, out, tmp, size):
    """Max height under each pixel, 0 = wall, 1 = scene['relief_h']."""
    rh = float(scene.get("relief_h", 1.0))
    mat = bpy.data.materials.new("height")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    div = nt.nodes.new("ShaderNodeMath")
    div.operation, div.inputs[1].default_value = "DIVIDE", rh
    em = nt.nodes.new("ShaderNodeEmission")
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], div.inputs[0])
    nt.links.new(div.outputs[0], em.inputs["Color"])
    nt.links.new(em.outputs[0], o.inputs[0])
    vl = scene.view_layers[0]
    vl.material_override = mat
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    for name in ("sun", "fill"):
        if name in bpy.data.objects:
            bpy.data.objects[name].hide_render = True
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.cycles.filter_width = 1.0
    lin, size = render_linear(scene, tmp)
    arr = np.clip(lin, 0, 1)
    save_grey16(arr, size, out / "height.png")
    print(f"[bake] height max={arr.max():.3f} cover={(arr > 0.01).mean():.3f}")
    vl.material_override = None


main()
