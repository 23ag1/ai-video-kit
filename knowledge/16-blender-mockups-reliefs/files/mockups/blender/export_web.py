"""Export a device as a web-ready .glb for three.js.

    blender --background --python blender/export_web.py -- \
        --device mbp14 --model models/mbp14.glb --metal --out web/mbp14.glb

What the exported file guarantees, so the page can drive it without guessing:

* the display is a single mesh named `Screen`, its UVs filling 0..1 exactly, so
  a video or canvas texture maps onto it with no offset maths;
* a laptop's lid is parented to an empty named `LidHinge` sitting on the hinge
  axis, so opening it is one rotation on one object;
* the device stands at the origin with its screen facing +Z and its base on
  Y = 0, so it drops into a scene without being hunted for;
* lights, camera and shadow catcher are stripped — lighting belongs to the page.

Geometry is Draco-compressed and textures are WebP. Nothing is decimated: the
models are already inside a sane budget and decimation is what makes an edge
look chewed.
"""

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import devices  # noqa: E402
import mockup_kit as kit  # noqa: E402


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="export_web.py")
    parser.add_argument("--device", required=True, choices=sorted(devices.DEVICES))
    parser.add_argument("--model", required=True)
    parser.add_argument("--screen", help="Exact name of the screen mesh.")
    parser.add_argument("--metal", action="store_true",
                        help="Apply the same chassis treatment as the renders.")
    parser.add_argument("--lid", help="Comma-separated lid meshes for a laptop.")
    parser.add_argument("--rest-angle", type=float, default=105.0)
    parser.add_argument("--draco-level", type=int, default=6)
    parser.add_argument("--quant-position", type=int, default=12)
    parser.add_argument("--quant-normal", type=int, default=8)
    # 12 bits, and not a bit less. These UVs are tiled and run to +-40, so the
    # quantiser spreads its steps across that whole range rather than across
    # 0..1; at 11 the step grew wider than a keycap legend and the keyboard
    # came out blank. Measured against an unquantised export, 12 is
    # indistinguishable from 16 and costs 0.18 MB less.
    parser.add_argument("--quant-texcoord", type=int, default=12)
    parser.add_argument("--quant-color", type=int, default=8)
    parser.add_argument("--texture-quality", type=int, default=85)
    parser.add_argument("--out", required=True)
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    return parser.parse_args(argv)


LUMA = np.array([0.2126, 0.7152, 0.0722])


def _find(node, kind, seen=None):
    """Depth-first search up the graph for the first node of `kind`."""
    seen = seen or set()
    if node in seen:
        return None
    seen.add(node)
    if node.type == kind:
        return node
    for socket in node.inputs:
        if socket.is_linked:
            found = _find(socket.links[0].from_node, kind, seen)
            if found:
                return found
    return None


def _constant_colour(node):
    """First unlinked colour value feeding a node, as RGBA."""
    for socket in node.inputs:
        if socket.is_linked:
            continue
        try:
            value = list(socket.default_value)
        except TypeError:
            continue
        if len(value) >= 3 and any(v > 0.0 for v in value[:3]):
            return (value[0], value[1], value[2], 1.0)
    return None


def strip_unused_attributes(objects, screen_name):
    """Drop vertex data nothing reads.

    These models carry two colour attributes on every mesh. three.js reads
    COLOR_0 and ignores COLOR_1 entirely, so the second one is bytes on every
    vertex that nothing will ever look at.

    Only that. UV sets stay: the second one carries the keycap legends even
    though nothing in the node graph names it.
    """
    dropped_colour = 0
    for obj in objects:
        if obj.type != "MESH" or obj.name == screen_name:
            continue
        mesh = obj.data

        # Every colour attribute past the first.
        while len(mesh.color_attributes) > 1:
            mesh.color_attributes.remove(mesh.color_attributes[-1])
            dropped_colour += 1

        # UV sets are left alone. A texture node with no UV Map node reads the
        # active set, so nothing in the graph names the second one — but the
        # exporter still maps a material to it, and the keycap legends live
        # there. Dropping it by that reasoning blanked the keyboard twice.
    print("[web] Stripped %d unused colour attribute(s); UV sets left intact."
          % dropped_colour)


def classify_parts(objects, screen_name, screen_normal):
    """Label every mesh with the kind of surface it actually is.

    One finish per device is wrong at any size: a phone's frame is titanium
    while its back is etched glass, and a laptop's keys, speaker mesh and feet
    are not aluminium. The labels are decided here, from the model as it
    arrived, so nothing downstream has to guess.
    """
    normal = np.asarray(screen_normal, dtype=np.float64)
    # Trim is small: a lens ring, a port, the Dynamic Island. Darkness on its
    # own cannot decide it — a graphite iPad is dark across the whole chassis,
    # and calling that trim is what left the body unpainted and reading black.
    meshes = [o for o in objects if o.type == "MESH"]
    device_span = float(np.ptp(kit.world_vertices(meshes), axis=0).max())
    # A quarter of the device, because that is where the gap actually is: on the
    # phone the camera rings measure 21 mm and the bodywork 49 mm and 145 mm, so
    # anything from 30 to 140 mm separates them. At 12% the cut landed on
    # 19.6 mm, a hair under the rings, and they were painted as bodywork.
    trim_span = 0.25 * device_span
    parts = {}
    for obj in objects:
        if obj.type != "MESH":
            continue
        if obj.name == screen_name:
            parts[obj.name] = "screen"
            continue

        kind = "metal"
        alpha_linked = False
        luma = None
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            node = next((n for n in mat.node_tree.nodes
                         if n.type == "BSDF_PRINCIPLED"), None)
            if node is None:
                continue
            socket = node.inputs.get("Alpha")
            if socket is not None and socket.is_linked:
                alpha_linked = True
            base = node.inputs["Base Color"]
            value = kit._texture_mean_luma(base)
            if value is None:
                value = float(np.asarray(base.default_value[:3]) @ LUMA)
            luma = value if luma is None else min(luma, value)

        verts = kit.world_vertices([obj])
        centred = verts - verts.mean(axis=0)
        if len(verts) >= 4:
            _, _, vh = np.linalg.svd(centred, full_matrices=False)
            flat = float(np.abs(centred @ vh[2]).max())
            # Full extent, not the half-extent: it is compared against a
            # fraction of the whole device, so both have to be the same measure.
            span = float(np.ptp(centred @ vh[0]))
            flatness = 1.0 - (2.0 * flat / span if span else 1.0)
            facing = float(np.dot(vh[2], normal))
        else:
            flatness, facing, span = 0.0, 0.0, 0.0

        if alpha_linked:
            kind = "cover_glass"
        elif luma is not None and luma < 0.22 and span < trim_span:
            kind = "dark_trim"
        elif span < trim_span:
            # Small and not dark: a lens ring, the flash, the LiDAR window, a
            # side button. None of these are anodised bodywork, and the model
            # already carries their real colour — so they keep it. Judging them
            # by luminance instead is what painted the camera plateau orange.
            kind = "trim"
        elif flatness > 0.9 and abs(facing) > 0.85 and span > 0.06:
            # A big flat panel parallel to the display is the rear shell.
            kind = "back_panel"
        parts[obj.name] = kind

    counts = {}
    for kind in parts.values():
        counts[kind] = counts.get(kind, 0) + 1
    print("[web] Parts: %s" % ", ".join("%s=%d" % kv for kv in sorted(counts.items())))
    return parts


def mark_camera(objects, parts, screen_name, screen_normal, thickness_mm):
    """Label everything sitting on the raised camera bump.

    The rings, the flash and the LiDAR window are authored in the body colour by
    this model, so no colour rule can pick them out — with the colourway off
    entirely they are still orange. What does separate them is geometry: they
    stand proud of the back panel, and nothing else on the device does. Measured
    here, the bump runs 3.6-4.6 mm above the panel on the phone while the rest
    of the back is flat, so a third of the device's thickness cuts cleanly
    through the gap.

    Two things come out of this. Parts that are camera hardware are classed
    `camera`; and every part sitting inside the bump — the lens glass and the
    dark trim included, whatever class it carries — is listed as the camera
    zone, because the colour on that hardware arrives through a texture shared
    with the body and class alone cannot stop it. The zone overrides the class.
    """
    normal = np.asarray(screen_normal, dtype=np.float64)
    meshes = [o for o in objects if o.type == "MESH" and o.name != screen_name]
    if not meshes:
        return parts, []
    depth = {o.name: float(np.max(-(kit.world_vertices([o]) @ normal))) for o in meshes}
    panel = [depth[o.name] for o in meshes if parts.get(o.name) == "back_panel"]
    if not panel:
        return parts, []
    plane = float(np.percentile(panel, 50))
    cut = 0.34 * thickness_mm / 1000.0
    # Proud of the back is not enough on its own: where a model's back panel
    # meshes sit deeper than its outer shell, the whole rear reads as proud and
    # the tablet came out solid black. Camera hardware is also small, and a
    # rear shell never is.
    span_cut = 0.25 * float(np.ptp(kit.world_vertices(meshes), axis=0).max())
    marked = 0
    for obj in meshes:
        if parts.get(obj.name) in ("cover_glass", "screen"):
            continue
        verts = kit.world_vertices([obj])
        if float(np.ptp(verts, axis=0).max()) >= span_cut:
            continue
        if depth[obj.name] - plane > cut:
            parts[obj.name] = "camera"
            marked += 1
    # The zone is the box the hardware occupies. Anything whose centre falls
    # inside it belongs to the camera, whatever the classifier called it: that
    # is what finally caught the orange elements behind the lens glass.
    zone = []
    housings = [o for o in meshes if parts.get(o.name) == "camera"]
    if housings:
        box = kit.world_vertices(housings)
        low, high = box.min(axis=0) - 0.001, box.max(axis=0) + 0.001
        for obj in meshes:
            centre = kit.world_vertices([obj]).mean(axis=0)
            if np.all(centre >= low) and np.all(centre <= high):
                zone.append(obj.name)
    print("[web] Camera bump: %d part(s) stand more than %.1f mm proud of the back; "
          "%d in the camera zone." % (marked, cut * 1000, len(zone)))
    return parts, zone


def bake_base_colour(objects, screen_name, size=1024, small=256, small_mm=40.0,
                     tint=None, parts=None):
    """Bake each object's evaluated base colour into its own texture.

    The models mix textures, vertex colours and flat values through node trees
    that glTF cannot describe, and every attempt to translate the graph misses
    another case. Baking sidesteps the structure entirely: whatever Blender
    shows is what lands in the image.
    """
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 1
    scene.cycles.bake_type = "DIFFUSE"
    scene.render.bake.use_pass_direct = False
    scene.render.bake.use_pass_indirect = False
    scene.render.bake.use_pass_color = True
    scene.render.bake.margin = 4

    def needs_bake(obj):
        """Only objects whose colour is not already a plain texture."""
        for mat in obj.data.materials:
            if mat is None or not mat.use_nodes:
                continue
            node = next((n for n in mat.node_tree.nodes
                         if n.type == "BSDF_PRINCIPLED"), None)
            if node is None:
                continue
            base = node.inputs["Base Color"]
            if not base.is_linked or base.links[0].from_node.type != "TEX_IMAGE":
                return True
        return False

    # A diffuse bake of a metal is black: metals have no diffuse lobe. Metallic
    # is overwritten with the web value straight after the bake anyway, so it
    # can be zeroed here without losing anything.
    for obj in objects:
        if obj.type != "MESH":
            continue
        for mat in obj.data.materials:
            if mat is None or not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "BSDF_PRINCIPLED":
                    kit._set_unlinked(mat.node_tree, node, "Metallic", 0.0)

    meshes = [o for o in objects
              if o.type == "MESH" and o.name != screen_name and needs_bake(o)]
    print("[web] Baking %d object(s) whose colour is not a plain texture." % len(meshes))
    baked = skipped = blacked = 0
    owned = set()          # images this pass created; the tint pass must skip them
    repairable = []        # bodywork maps, checked for blackness once baking ends
    retiled = []           # panels whose tiled UVs had to be unwrapped afresh
    for obj in meshes:
        mesh = obj.data
        if not mesh.materials or all(m is None for m in mesh.materials):
            skipped += 1
            continue
        # Only bodywork whose blackness comes from a node graph we cannot read.
        # A panel the model paints an explicit flat black is black on purpose —
        # the tablet's front face is exactly that — and must stay so.
        bodywork = parts.get(obj.name) in ("metal", "back_panel") if parts else False
        if bodywork:
            for mat in mesh.materials:
                if mat is None or not mat.use_nodes:
                    continue
                node = next((n for n in mat.node_tree.nodes
                             if n.type == "BSDF_PRINCIPLED"), None)
                if node is None:
                    continue
                base = node.inputs["Base Color"]
                if not base.is_linked and float(np.max(base.default_value[:3])) < 0.02:
                    bodywork = False
        # A shared material would be rewired by whichever object baked last.
        for index, mat in enumerate(mesh.materials):
            if mat is not None:
                mesh.materials[index] = mat.copy()

        # Bake into the first UV set. The bake targets whichever set is active,
        # while the exporter calls the first one TEXCOORD_0 and points the
        # material there; when those disagree the map is sampled in the wrong
        # space and the panel comes out black with a perfectly good texture.
        if mesh.uv_layers and mesh.uv_layers.active_index != 0:
            mesh.uv_layers.active_index = 0

        # Panels built for a tiled texture carry UVs running to +-40, and a
        # baked map only exists between 0 and 1: everything outside clamps to
        # the edge of the bake, which is empty, and the surface renders black
        # while its texture is perfectly good. Those need a fresh unwrap.
        tiled = False
        if mesh.uv_layers:
            coords = np.empty(len(mesh.uv_layers[0].data) * 2, dtype=np.float32)
            mesh.uv_layers[0].data.foreach_get("uv", coords)
            if coords.size:
                tiled = bool(coords.min() < -0.01 or coords.max() > 1.01)
        if tiled:
            # Keep the original UVs for sampling and unwrap into a *new* layer
            # for the bake to write into. Deleting the original outright is
            # what wiped the keycap legends: the letters live in that tiled
            # atlas, and with its UVs gone the shader had nothing to look them
            # up with, so the bake recorded blank keys.
            original = mesh.uv_layers.active.name
            for mat in mesh.materials:
                if mat is None or not mat.use_nodes:
                    continue
                tree = mat.node_tree
                for node in list(tree.nodes):
                    if node.type != "TEX_IMAGE" or node.inputs["Vector"].is_linked:
                        continue
                    uvmap = tree.nodes.new("ShaderNodeUVMap")
                    uvmap.uv_map = original
                    uvmap.location = (node.location.x - 240, node.location.y - 120)
                    tree.links.new(uvmap.outputs["UV"], node.inputs["Vector"])
            target = mesh.uv_layers.new(name="bake_uv")
            mesh.uv_layers.active = target
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
            bpy.ops.object.mode_set(mode="OBJECT")
            retiled.append(obj.name)

        if not mesh.uv_layers:
            bpy.ops.object.select_all(action="DESELECT")
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02)
            bpy.ops.object.mode_set(mode="OBJECT")

        span = max(obj.dimensions) / MM_LOCAL
        resolution = size if span >= small_mm else small
        image = bpy.data.images.new("%s_baked" % obj.name, width=resolution,
                                    height=resolution, alpha=True)

        targets = []
        for mat in mesh.materials:
            if mat is None or not mat.use_nodes:
                continue
            node = mat.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = image
            node.location = (-900, 400)
            mat.node_tree.nodes.active = node
            node.select = True
            targets.append((mat, node))
        if not targets:
            skipped += 1
            continue

        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        try:
            bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, margin=4,
                                use_clear=True)
        except RuntimeError as error:
            print("[web] bake failed on %s: %s" % (obj.name, error))
            skipped += 1
            continue

        if tint is not None:
            # Tint the baked map in place. Copying it into a fresh image reads a
            # buffer Blender has not flushed yet and yields pure black; and
            # tinting the inputs instead multiplies the tint in twice, once
            # through the vertex colours and again through the texture.
            image.update()
            pixels = _pixels(image)
            grey = pixels[..., :3] @ LUMA
            for channel in range(3):
                pixels[..., channel] = grey * tint[channel]
            image.pixels.foreach_set(pixels.ravel())
            image.update()
            if bodywork:
                repairable.append(image)

        for mat, node in targets:
            principled = next((n for n in mat.node_tree.nodes
                               if n.type == "BSDF_PRINCIPLED"), None)
            if principled is None:
                continue
            base = principled.inputs["Base Color"]
            for link in list(base.links):
                mat.node_tree.links.remove(link)
            mat.node_tree.links.new(node.outputs["Color"], base)
        # Ship only the layout the baked map was written in, so TEXCOORD_0 is
        # the one the material samples.
        if mesh.uv_layers.get("bake_uv"):
            for layer in [l for l in mesh.uv_layers if l.name != "bake_uv"]:
                mesh.uv_layers.remove(layer)

        # The bake already contains whatever the vertex colours contributed.
        # Shipping them as COLOR_0 as well makes three.js multiply them in a
        # second time, and where they are dark the panel renders black however
        # good the map is — that is what kept the laptop's underside at #000.
        while mesh.color_attributes:
            mesh.color_attributes.remove(mesh.color_attributes[0])
        baked += 1
        owned.add(image)

    bpy.ops.object.select_all(action="DESELECT")
    # Bodywork is never black. Some panels — the laptop's bottom case among
    # them — are fed by a node graph that evaluates to black, and the bake
    # records that faithfully: 23% of the silhouette came out pure black from
    # below. Checked here over the whole map, because these bakes leave alpha
    # at zero and an alpha-weighted median never sees them.
    if tint is not None:
        for image in repairable:
            pixels = _pixels(image)
            if float(np.median(pixels[..., :3] @ LUMA)) >= 0.02:
                continue
            for channel in range(3):
                pixels[..., channel] = tint[channel]
            pixels[..., 3] = 1.0
            image.pixels.foreach_set(pixels.ravel())
            image.update()
            blacked += 1
    print("[web] Baked base colour for %d object(s); %d skipped; "
          "%d black panel(s) given the colourway; %d re-unwrapped from tiled UVs."
          % (baked, skipped, blacked, len(retiled)))
    return owned


MM_LOCAL = 0.001


def simplify_base_colour(objects, screen_name):
    """Rewire Base Color to the plain texture and keep colour in COLOR_0.

    These models build base colour as `texture x vertex colour`, which the glTF
    exporter cannot express — it drops the multiply and the chassis comes out
    white. glTF carries vertex colours natively as COLOR_0, and three.js
    multiplies map by COLOR_0 exactly as Blender's node did, so splitting the
    two apart reproduces the original look with no bake.
    """
    rewired = whitened = kept_flat = 0
    seen = set()
    for obj in objects:
        if obj.type != "MESH" or obj.name == screen_name:
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes or mat.name in seen:
                continue
            seen.add(mat.name)
            tree = mat.node_tree
            node = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if node is None:
                continue
            base = node.inputs["Base Color"]
            if not base.is_linked or base.links[0].from_node.type == "TEX_IMAGE":
                continue
            source = base.links[0].from_node
            texture = _find(source, "TEX_IMAGE")
            vertex = _find(source, "VERTEX_COLOR")
            constant = _constant_colour(source)
            for link in list(base.links):
                tree.links.remove(link)
            if texture is not None:
                tree.links.new(texture.outputs["Color"], base)
                rewired += 1
            elif vertex is not None:
                # The colour lives in COLOR_0; white here lets it through.
                base.default_value = (1.0, 1.0, 1.0, 1.0)
                whitened += 1
            elif constant is not None:
                # A flat colour baked into the node, not a map: carry it across
                # rather than flooding the part with white.
                base.default_value = constant
                kept_flat += 1
            else:
                base.default_value = (1.0, 1.0, 1.0, 1.0)
                whitened += 1
    print("[web] Base colour: %d to texture, %d to COLOR_0, %d flat colours kept."
          % (rewired, whitened, kept_flat))


TINTED_PARTS = ("metal", "back_panel")

# Below DARK_KEEP a pixel is a dark feature — a lens ring, the Dynamic Island,
# an engraved letter — and keeps its own value. From BODY_FROM up it is
# bodywork and takes the colourway in full.
DARK_KEEP = 0.14
BODY_FROM = 0.34


def tint_textures(objects, parts, tint, screen_name, skip=()):
    """Repaint the bodywork's own textures in the colourway, keeping detail.

    The page can only tint a material that carries no texture, so anything the
    model ships with a map — an iPad's rear shell, a MacBook's lid — kept the
    colour it arrived in and came out silver beside a tinted frame. Multiplying
    the map's luminance by the tint changes the colourway without flattening
    it: engraving, lens rings and keycap letters are luminance detail, and dark
    pixels stay dark because the tint scales them rather than replacing them.

    An image shared with a part that is not bodywork is left alone, so one
    atlas cannot drag the camera glass or the keys along with the chassis.
    That is not enough on its own: a single map can carry the body *and* the
    lens rings and the Dynamic Island, so the dark features are protected per
    pixel as well. Two rules keep them black, and both are needed —

      * the scale never exceeds 1, so this pass can only ever darken a pixel;
      * pixels that arrive dark are left at their own value and take no tint.

    Anodising colours aluminium. It does not colour the glass over a lens or
    the black ceramic beside it, and neither does this.
    """
    users = {}
    for obj in objects:
        if obj.type != "MESH" or obj.name == screen_name:
            continue
        kind = parts.get(obj.name, "metal")
        for mat in obj.data.materials:
            if mat is None or not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is not None:
                    users.setdefault(node.image, set()).add(kind)

    tinted = spared = 0
    touched = []
    skip = set(skip)
    for image, kinds in users.items():
        # A baked map already carries the colourway; colouring it again would
        # apply the tint twice and drive the panel towards black.
        if image in skip or not kinds <= set(TINTED_PARTS):
            spared += 1
            continue
        if not image.has_data or image.size[0] == 0:
            continue
        pixels = _pixels(image)
        grey = pixels[..., :3] @ LUMA
        # Normalise against the bodywork, which is the bright population: a
        # plain multiply lands on the colourway only if the map is white, and
        # these are not. Capped at 1 so the pass can only darken — normalising
        # on the median instead scaled this map by 1.83 and lifted the lens
        # rings and the Dynamic Island, 44% of it, into the colourway.
        body = float(np.percentile(grey, 95))
        scale = min(1.0, 1.0 / body) if body > 0.002 else 1.0
        # How much of the colourway a pixel takes: none where the map is dark,
        # all where it is plainly bodywork, ramped between so an anti-aliased
        # edge does not turn into a hard line.
        weight = np.clip((grey - DARK_KEEP) / (BODY_FROM - DARK_KEEP), 0.0, 1.0)
        for channel in range(3):
            painted = grey * scale * tint[channel]
            pixels[..., channel] = np.clip(
                pixels[..., channel] * (1.0 - weight) + painted * weight, 0.0, 1.0)
        image.pixels.foreach_set(pixels.ravel())
        image.update()
        tinted += 1
        touched.append(image)
    print("[web] Tinted %d bodywork texture(s); %d left alone (shared with trim)."
          % (tinted, spared))
    return touched


def tint_vertex_colours(objects, tint, screen_name):
    """Multiply every mesh colour attribute by `tint`, in place."""
    touched = 0
    for obj in objects:
        if obj.type != "MESH" or obj.name == screen_name:
            continue
        mesh = obj.data
        for layer in mesh.color_attributes:
            count = len(layer.data)
            if not count:
                continue
            buffer = np.empty(count * 4, dtype=np.float32)
            layer.data.foreach_get("color", buffer)
            values = buffer.reshape(-1, 4)
            grey = values[:, :3] @ LUMA
            for channel in range(3):
                values[:, channel] = grey * tint[channel]
            layer.data.foreach_set("color", values.ravel())
            touched += 1
    print("[web] Tinted %d vertex-colour layer(s) to the chassis colour." % touched)


def bake_body_metal(objects, body, screen_name, glass_roughness=0.04, light_cut=0.35,
                    recolor=True):
    """Apply the chassis treatment to texture *pixels*, not to the node graph.

    The glTF exporter understands only a Principled BSDF fed directly by an
    image. Mix and Hue/Saturation nodes in between are silently dropped, so a
    tint built from nodes survives in Blender and vanishes in the .glb. Editing
    the pixels keeps the exporter on the path it supports and needs no baking
    pass — the maps here total a few megapixels.
    """
    cache, metal, glass, left = {}, [], [], []
    seen = set()
    for obj in _mesh_objects_of(objects):
        if obj.name == screen_name:
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes or mat.name in seen:
                continue
            seen.add(mat.name)
            tree = mat.node_tree
            node = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if node is None:
                continue

            alpha = node.inputs.get("Alpha")
            if alpha is not None and alpha.is_linked:
                kit._set_unlinked(tree, node, "Roughness", glass_roughness)
                kit._set_unlinked(tree, node, "Metallic", 0.0)
                glass.append(mat.name)
                continue

            base = node.inputs["Base Color"]
            texture = base.links[0].from_node if base.is_linked else None
            if not recolor:
                # Keep the model's own colourway; only the finish changes.
                left.append(mat.name)
            elif texture is not None and texture.type == "TEX_IMAGE" and texture.image:
                image = texture.image
                mean = float(_pixels(image)[..., :3].reshape(-1, 3).mean())
                tint = mean >= light_cut
                key = (image.name, tint)
                if key not in cache:
                    cache[key] = _recolour(image, body["color"] if tint else None)
                texture.image = cache[key]
                (metal if tint else left).append(mat.name)
            else:
                left.append(mat.name)

            kit._set_unlinked(tree, node, "Metallic", body["metallic"])
            kit._set_unlinked(tree, node, "Roughness", body["roughness"])

    print("[web] Baked into pixels: %d panel map(s) tinted, %d desaturated, %d glass."
          % (len(metal), len(left), len(glass)))
    return metal, glass, left


def _mesh_objects_of(objects):
    return [o for o in objects if o.type == "MESH"]


def _pixels(image):
    width, height = image.size
    buffer = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(buffer)
    return buffer.reshape(height, width, 4)


def _srgb_channels(value):
    """Turn an "#rrggbb" colourway into the 0..1 triple a texture stores.

    Byte-backed images hand `image.pixels` back without a transfer function, so
    what they hold is sRGB already. Writing the linear value into one is what
    put 15/255 in the map where 70/255 was wanted and turned the panel black.
    """
    text = value.lstrip("#")
    return tuple(int(text[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def _recolour(image, tint):
    """Grey the map, and multiply it by `tint` when it is a chassis panel."""
    pixels = _pixels(image).copy()
    grey = pixels[..., :3] @ LUMA
    for channel in range(3):
        pixels[..., channel] = grey * (tint[channel] if tint else 1.0)
    out = bpy.data.images.new(image.name + "_web", width=image.size[0],
                              height=image.size[1], alpha=True)
    out.pixels.foreach_set(pixels.ravel())
    out.colorspace_settings.name = image.colorspace_settings.name
    return out


def fix_images():
    """Drop unused images and widen single-channel ones.

    WebP cannot hold a 1-channel image, so a packed roughness or occlusion map
    fails to write and the texture silently goes missing from the .glb. Most of
    them are unused here anyway once metallic and roughness are set to literals.
    """
    removed = widened = 0
    for image in list(bpy.data.images):
        if image.users == 0 and not image.use_fake_user:
            bpy.data.images.remove(image)
            removed += 1
    for image in list(bpy.data.images):
        width, height = image.size
        # `channels` reports 4 even for a greyscale file; `depth` is the honest
        # one — 8 bits per pixel means a single channel.
        if width == 0 or image.depth >= 24:
            continue
        buffer = np.empty(width * height * 4, dtype=np.float32)
        image.pixels.foreach_get(buffer)
        widened_image = bpy.data.images.new(image.name + "_rgb", width=width,
                                            height=height, alpha=True)
        widened_image.pixels.foreach_set(buffer)
        widened_image.colorspace_settings.name = image.colorspace_settings.name
        for tree in [m.node_tree for m in bpy.data.materials if m.use_nodes]:
            for node in tree.nodes:
                if node.type == "TEX_IMAGE" and node.image is image:
                    node.image = widened_image
        bpy.data.images.remove(image)
        widened += 1
    if removed or widened:
        print("[web] Images: %d unused removed, %d single-channel widened to RGB."
              % (removed, widened))


def flatten(objects):
    """Bake every transform into the meshes and drop the parent chain.

    The hinge empty has to be the only parent in the file, with an identity
    local rotation: `rotation.x` in three.js is a *local* value, so an empty
    hanging off a rotated root carries a non-zero local basis and writing
    rotation.x overwrites it instead of turning the lid.
    """
    meshes = [o for o in objects if o.type == "MESH"]
    for obj in meshes:
        matrix = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_world = matrix
    bpy.context.view_layer.update()

    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")

    for obj in list(objects):
        if obj.type != "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)
    bpy.context.view_layer.update()
    return meshes


def strip_scene(keep):
    """Delete everything that is not part of the device."""
    for obj in list(bpy.data.objects):
        if obj not in keep:
            bpy.data.objects.remove(obj, do_unlink=True)


def orient_for_web(root, objects, center, normal, right, up, upright):
    """Put the device at the origin, screen facing +Z, sitting on Y = 0.

    glTF is Y-up, and Blender's exporter rotates the scene on the way out, so the
    pose is built here in Blender's Z-up terms: screen facing -Y and standing on
    Z = 0 becomes screen facing +Z, standing on Y = 0.

    A laptop is only turned about the vertical. Mapping its screen basis the way
    a slab is mapped would tip the whole machine onto the angle of its open lid.
    """
    if upright:
        kit.face_camera_flat(root, objects, normal)
    else:
        device = np.column_stack([np.asarray(right), np.asarray(up), np.asarray(normal)])
        target = np.column_stack([(1, 0, 0), (0, 0, 1), (0, -1, 0)]).astype(np.float64)
        rotation = target @ device.T

        matrix = Matrix.Identity(4)
        for row in range(3):
            for col in range(3):
                matrix[row][col] = float(rotation[row][col])
        kit.apply_world_transform(root, matrix)

    verts = kit.world_vertices(objects)
    lowest = float(verts[:, 2].min())
    centre = verts.mean(axis=0)
    kit.apply_world_transform(
        root, Matrix.Translation(Vector((-float(centre[0]), -float(centre[1]), -lowest))))


def main():
    args = parse_args(sys.argv)
    spec = devices.get(args.device)
    if not os.path.isfile(args.model):
        raise SystemExit("Model not found: %s" % args.model)

    built = kit.assemble_device(spec, model=args.model, screen_name=args.screen,
                                screenshot=None, hinged=spec["hinged"],
                                rest_angle=args.rest_angle, studio=False, shadow=False)
    objects, screen = built["objects"], built["screen"]
    root = built["root"]
    parts = classify_parts(objects, screen["object"].name, built["normal"])
    parts, camera_zone = mark_camera(objects, parts, screen["object"].name,
                                     built["normal"], min(spec["size_mm"]))
    strip_unused_attributes(objects, screen["object"].name)

    if args.metal and spec.get("body"):
        body = spec["body"]
        # Three zones, each coloured exactly once.
        #
        #   1. meshes whose colour is a node graph  -> baked, tinted in the bake
        #   2. meshes that ship a plain texture     -> tinted by tint_textures
        #   3. trim, dark trim, glass and the screen-> never coloured at all
        #
        # The bake hands back the maps it owns so zone 2 cannot touch them: a
        # map coloured twice goes to black, and a map coloured never stays
        # silver beside a painted frame. Both happened before this split.
        owned = set()
        if body.get("bake", True):
            owned = bake_base_colour(
                objects, screen["object"].name,
                tint=body.get("color") if body.get("recolor", True) else None,
                parts=parts)
        else:
            # This model keeps its colourway in a metal tint; baking only
            # buries it under a dark map the colourway cannot reach again.
            print("[web] Skipping bake: the colourway lives in a metal tint.")
        bake_body_metal(objects, body, screen["object"].name, recolor=False)
        if spec.get("web_tint"):
            # After the metal pass, never before: that pass greys every map it
            # touches, so a colourway laid down first is wiped back out.
            tint_textures(objects, parts, _srgb_channels(spec["web_tint"]["color"]),
                          screen["object"].name, skip=owned)

    # The screen keeps a plain unlit material: the page decides what is on it.
    material = kit.make_screen_material(None, strength=1.0, name="ScreenMaterial")
    kit.assign_material(screen["object"], material)
    # Проекция должна стать единственной развёрткой экрана. project_uvs пишет в
    # активный слой, а у этих мешей их два, и проход очистки оставляет первый —
    # проекция молча выбрасывалась, а на экран попадала исходная развёртка
    # модели, из-за чего интерфейс читался зеркально. Сносим все слои и
    # проецируем в новый; тогда никакие поправки на отражение не нужны.
    screen_mesh = screen["object"].data
    while screen_mesh.uv_layers:
        screen_mesh.uv_layers.remove(screen_mesh.uv_layers[0])
    screen_mesh.uv_layers.new(name="ScreenUV")
    kit.project_uvs(screen["object"], built["center"], built["right"], built["up"],
                    built["half_w"], built["half_h"])
    screen_name_before = screen["object"].name
    screen["object"].name = "Screen"
    screen["object"].data.name = "Screen"

    orient_for_web(root, objects, built["center"], built["normal"],
                   built["right"], built["up"], upright=spec["hinged"])
    # Re-measure after the move so the reported numbers describe the exported pose.
    objects = flatten(objects)

    # One root takes the Z-up -> Y-up conversion on export. Without it that
    # rotation lands on whatever node is top-level; if that is the hinge, then
    # writing rotation.x in three.js overwrites the conversion and the lid does
    # not move at all.
    root = bpy.data.objects.new("DeviceRoot", None)
    root.empty_display_type = "PLAIN_AXES"
    bpy.context.scene.collection.objects.link(root)
    bpy.context.view_layer.update()
    for obj in objects:
        keep_obj = obj.matrix_world.copy()
        obj.parent = root
        obj.matrix_world = keep_obj
    bpy.context.view_layer.update()
    objects.append(root)
    moved_screen = kit.refresh_screen(bpy.data.objects["Screen"], spec)
    basis = kit.screen_basis(moved_screen, objects, spec)

    hinge_info = None
    if spec["hinged"]:
        # Rigged only now, after the device is axis-aligned, so the empty's own
        # rotation is identity and its local X is the world hinge axis. Rigging
        # earlier leaves the empty holding a basis, and then writing
        # `rotation.x` in three.js overwrites that basis instead of adding to
        # it — the lid appears not to move at all.
        meshes = [o for o in objects if o.type == "MESH"]
        if args.lid:
            wanted = {n.strip() for n in args.lid.split(",")}
            lid = [o for o in meshes if o.name in wanted]
        else:
            top = float(kit.world_vertices(objects)[:, 2].max())
            lid = [o for o in meshes
                   if float(kit.world_vertices([o])[:, 2].mean()) > top * 0.25]
        base_meshes = [o for o in meshes if o not in lid]
        axis = np.array([1.0, 0.0, 0.0])
        pivot = kit.detect_hinge(lid, base_meshes, axis)
        lid, base_meshes, moved = kit.refine_lid_by_hinge(lid, base_meshes, pivot, axis)
        if moved:
            pivot = kit.detect_hinge(lid, base_meshes, axis)

        empty = bpy.data.objects.new("LidHinge", None)
        empty.empty_display_type = "PLAIN_AXES"
        bpy.context.scene.collection.objects.link(empty)
        empty.rotation_mode = "XYZ"
        empty.matrix_world = Matrix.Translation(Vector(pivot.tolist()))
        keep_hinge = empty.matrix_world.copy()
        empty.parent = root
        empty.matrix_world = keep_hinge
        bpy.context.view_layer.update()
        for obj in lid:
            keep_child = obj.matrix_world.copy()
            obj.parent = empty
            obj.matrix_world = keep_child
        bpy.context.view_layer.update()

        # Which way +X closes is a property of the model, not of the consumer.
        sign = kit.resolve_open_direction(empty, lid, base_meshes, args.rest_angle)

        # A shut lid lies parallel to the deck, so the closed angle is the one
        # where the screen is flattest. Every other test fails on this model:
        # the bounding box keeps shrinking while the lid drives through the
        # chassis, the hinge cowl sits under the deck even wide open, and the
        # thickness matches by coincidence once the lid is buried inside the
        # base. Flatness is unambiguous.
        all_meshes = [o for o in objects if o.type == "MESH"]
        screen_obj = bpy.data.objects["Screen"]

        best_angle, best_tilt = None, None
        for step in range(1, int(args.rest_angle) + 41):
            empty.rotation_euler = (sign * np.radians(step), 0.0, 0.0)
            bpy.context.view_layer.update()
            screen_verts = kit.world_vertices([screen_obj])
            tilt = float(screen_verts[:, 2].max() - screen_verts[:, 2].min())
            if best_tilt is None or tilt < best_tilt:
                best_angle, best_tilt = step, tilt

        best_angle = best_angle or int(args.rest_angle)
        empty.rotation_euler = (sign * np.radians(best_angle), 0.0, 0.0)
        bpy.context.view_layer.update()
        shut = kit.world_vertices(all_meshes)
        closed_height = float(shut[:, 2].max() - shut[:, 2].min())
        empty.rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()

        closed = float(sign * np.radians(best_angle))

        # Line the shut lid up with the base. Where the hinge sits does not
        # affect the open pose at all — rotating by zero is the identity for any
        # pivot — so the axis can be moved purely to make the closed pose flush.
        # Rotating about P sends X to P + R(X-P), so a pivot shift d moves the
        # result by (I - R)d: one 2x2 solve, no searching.
        deck_top = float(kit.world_vertices(base_meshes)[:, 2].max())
        base_y = kit.world_vertices(base_meshes)[:, 1]
        # Bounding-box centre, not the vertex mean: the lid's vertices bunch up
        # around the dense screen panel, which drags the mean 18 mm off centre.
        base_mid = float((base_y.min() + base_y.max()) / 2.0)

        empty.rotation_euler = (closed, 0.0, 0.0)
        bpy.context.view_layer.update()
        lid_now = kit.world_vertices(lid)
        screen_now = kit.world_vertices([screen_obj])
        # Height is measured on the screen, not the whole lid: the hinge cowl
        # hangs below the panel, and lifting until *it* clears the deck raises
        # the shut machine by a centimetre.
        lid_mid = float((lid_now[:, 1].min() + lid_now[:, 1].max()) / 2.0)
        want = np.array([base_mid - lid_mid,
                         deck_top - float(screen_now[:, 2].min())])
        empty.rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()

        cos_t, sin_t = math.cos(closed), math.sin(closed)
        system = np.array([[1.0 - cos_t, sin_t], [-sin_t, 1.0 - cos_t]])
        if abs(np.linalg.det(system)) > 1e-9:
            shift = np.linalg.solve(system, want)
            held = [(child, child.matrix_world.copy()) for child in empty.children]
            empty.location = (empty.location.x,
                              empty.location.y + float(shift[0]),
                              empty.location.z + float(shift[1]))
            bpy.context.view_layer.update()
            for child, matrix in held:
                child.matrix_world = matrix
            bpy.context.view_layer.update()
            print("[web] Hinge nudged %.1f mm back, %.1f mm up so the shut lid "
                  "sits flush." % (shift[0] * 1000, shift[1] * 1000))

        empty.rotation_euler = (closed, 0.0, 0.0)
        bpy.context.view_layer.update()
        shut = kit.world_vertices(all_meshes)
        closed_height = float(shut[:, 2].max() - shut[:, 2].min())
        empty.rotation_euler = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()

        print("[web] Closed at %d deg: %.1f mm tall (published %.1f), screen flat "
              "to %.2f mm." % (best_angle, closed_height * 1000,
                               min(spec["size_mm"]), best_tilt * 1000))

        hinge_info = {
            "object": "LidHinge",
            "axis": "x",
            "open_rad": 0.0,
            "closed_rad": round(closed, 5),
            "rest_angle_deg": args.rest_angle,
            "closed_deg": best_angle,
            "note": ("rotation.x = 0 is fully open; increase to closed_rad to "
                     "shut the lid. Values outside 0..closed_rad push the lid "
                     "through the chassis."),
        }
        # Without this the empty is not in `objects`, and the cleanup below
        # deletes it — the lid then has no hinge to turn at all.
        objects.append(empty)
        print("[web] LidHinge: %d lid meshes, local euler %s, closed at x=%.4f."
              % (len(lid), [round(v, 4) for v in empty.rotation_euler], closed))

    strip_scene(set(objects) | {root})
    fix_images()
    bpy.context.view_layer.update()

    verts = kit.world_vertices([o for o in bpy.data.objects if o.type == "MESH"])
    size = (verts.max(axis=0) - verts.min(axis=0)) * 1000
    tris = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        obj.data.calc_loop_triangles()
        tris += len(obj.data.loop_triangles)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    for obj in bpy.data.objects:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.abspath(args.out),
        export_format="GLB",
        export_apply=False,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=args.draco_level,
        # Quantisation, chosen against the device's own size rather than left
        # at the default. A 313 mm laptop at 12-bit positions resolves 0.08 mm,
        # which is finer than the chamfers on it; the default 14 bits resolves
        # 0.02 mm and spends the extra bytes on precision nothing can show.
        export_draco_position_quantization=args.quant_position,
        export_draco_normal_quantization=args.quant_normal,
        export_draco_texcoord_quantization=args.quant_texcoord,
        export_draco_color_quantization=args.quant_color,
        export_image_format="WEBP",
        export_image_quality=args.texture_quality,
        export_yup=True,
        export_vertex_color="ACTIVE",
    )

    manifest = {
        "device": args.device,
        "label": spec["label"],
        "file": os.path.basename(args.out),
        "size_mm": [round(float(v), 1) for v in size],
        "triangles": tris,
        "screen": {
            "mesh": "Screen",
            "material": "ScreenMaterial",
            "resolution_px": list(spec["screen_px"]),
            "size_mm": [round(basis[4] * 2000, 1), round(basis[5] * 2000, 1)],
            "uv": "0..1 fills the display exactly; flipY as three.js defaults",
        },
        # Measured, not assumed: the averaged world normal of the Screen mesh
        # is [0,0,1] on the phone and the tablet and [0,0.34,0.94] on the
        # laptop, whose lid leans back. This line said -Z and was wrong.
        "orientation": "screen faces +Z, device stands on Y=0, centred on X/Z",
        "units": "metres",
        "web_tint": spec.get("web_tint"),
        "parts": {("Screen" if name == screen_name_before else name): kind
                  for name, kind in parts.items()},
        # Parts sitting inside the camera housing. The page must not put the
        # colourway on any of these, whatever class they carry: the colour
        # reaches them through a texture shared with the body, so the class on
        # its own cannot hold it back.
        "camera_zone": sorted(n for n in camera_zone if n != screen_name_before),
        "hinge": hinge_info,
    }
    kit.write_json(os.path.splitext(args.out)[0] + ".json", manifest)
    print("[web] %s: %d tris, %.0f x %.0f x %.0f mm -> %s"
          % (args.device, tris, size[0], size[1], size[2], args.out))


if __name__ == "__main__":
    main()
