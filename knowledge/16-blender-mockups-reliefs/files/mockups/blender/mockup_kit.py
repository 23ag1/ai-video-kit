"""Core helpers for building device mockups in Blender 4.x / 5.x.

Everything here is background-mode safe: no operator needs a 3D viewport, so the
whole pipeline runs headless via `blender --background --python build.py`.

Design notes
------------
* The device is oriented by the *screen*, not by the object transform. We fit a
  plane through the screen mesh, derive its normal and in-plane axes, and aim the
  camera along that normal. So it does not matter how the downloaded model was
  rotated on export.
* Screen rectangle coordinates are computed analytically by projecting the four
  plane corners through the camera. No green-screen render, no pixel guessing.
  `render_mask()` exists only to eyeball that the analytic result is right.
"""

import json
import math

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector

MM = 0.001  # Blender works in metres; specs are in millimetres.

SCREEN_NAME_HINTS = (
    "screen", "display", "lcd", "oled", "retina", "glass", "panel", "ekran",
)


# --------------------------------------------------------------------------- #
# scene
# --------------------------------------------------------------------------- #

def reset_scene():
    """Wipe the default scene down to nothing and set millimetre display units."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    return scene


def import_model(path):
    """Import a .glb/.gltf/.fbx/.obj and return the objects it created."""
    before = set(bpy.data.objects)
    lower = path.lower()
    if lower.endswith((".glb", ".gltf")):
        bpy.ops.import_scene.gltf(filepath=path)
    elif lower.endswith(".fbx"):
        bpy.ops.import_scene.fbx(filepath=path)
    elif lower.endswith(".obj"):
        bpy.ops.wm.obj_import(filepath=path)
    else:
        raise ValueError("Unsupported model format: %s" % path)
    return [o for o in bpy.data.objects if o not in before]


def _mesh_objects(objects):
    return [o for o in objects if o.type == "MESH"]


def world_vertices(objects):
    """Stack every mesh vertex of `objects` into an (N, 3) world-space array."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    chunks = []
    for obj in _mesh_objects(objects):
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        if len(mesh.vertices):
            local = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
            mesh.vertices.foreach_get("co", local)
            local = local.reshape(-1, 3)
            matrix = np.array(evaluated.matrix_world.to_4x4())
            homogeneous = np.hstack([local, np.ones((len(local), 1))])
            chunks.append((homogeneous @ matrix.T)[:, :3])
        evaluated.to_mesh_clear()
    if not chunks:
        raise RuntimeError("No mesh geometry found to measure.")
    return np.vstack(chunks)


def find_root(objects):
    """Return the topmost object of the imported hierarchy."""
    roots = [o for o in objects if o.parent not in objects]
    if not roots:
        raise RuntimeError("Imported hierarchy has no root.")
    return roots[0] if len(roots) == 1 else _wrap_in_empty(roots)


def _wrap_in_empty(roots):
    empty = bpy.data.objects.new("MockupRoot", None)
    bpy.context.scene.collection.objects.link(empty)
    for obj in roots:
        matrix = obj.matrix_world.copy()
        obj.parent = empty
        obj.matrix_world = matrix
    return empty


def normalize_scale(root, objects, longest_mm):
    """Uniformly scale so the model's longest bounding-box edge matches spec.

    Uniform + longest-edge is deliberate: it needs no assumption about which
    Blender axis the exporter used for the device's length.
    """
    verts = world_vertices(objects)
    current = float((verts.max(axis=0) - verts.min(axis=0)).max())
    if current <= 0:
        raise RuntimeError("Model has zero size.")
    factor = (longest_mm * MM) / current
    root.scale = root.scale * factor
    bpy.context.view_layer.update()
    return factor


def drop_to_floor(root, objects):
    """Move the model so its lowest point sits at Z = 0."""
    bpy.context.view_layer.update()
    root.location.z -= float(world_vertices(objects)[:, 2].min())
    bpy.context.view_layer.update()


# --------------------------------------------------------------------------- #
# screen detection
# --------------------------------------------------------------------------- #

def _span(values, percentile=0.5):
    """Half-width and midpoint of `values`, ignoring the extreme tails.

    Exported meshes often carry a few stray vertices far outside the visible
    surface. Using min/max lets those inflate the rectangle and drag its centre
    off the real panel, so the outer fraction of a percent is trimmed.
    """
    low, high = np.percentile(values, [percentile, 100.0 - percentile])
    return float((high - low) / 2.0), float((high + low) / 2.0)


def _planarity_and_extents(verts):
    """Fit a plane by PCA. Returns (center, normal, axis_a, ext_a, axis_b, ext_b, flatness)."""
    centroid = verts.mean(axis=0)
    centred = verts - centroid
    _, singular, vh = np.linalg.svd(centred, full_matrices=False)
    normal = vh[2]
    axis_a, axis_b = vh[0], vh[1]

    ext_a, mid_a = _span(centred @ axis_a)
    ext_b, mid_b = _span(centred @ axis_b)
    thickness, mid_n = _span(centred @ normal)
    center = centroid + axis_a * mid_a + axis_b * mid_b + normal * mid_n

    in_plane = max(ext_a, ext_b)
    flatness = 1.0 - (thickness / in_plane if in_plane else 1.0)
    return center, normal, axis_a, ext_a, axis_b, ext_b, flatness


def is_emissive(obj):
    """True if any of the object's materials actually emits light.

    Modellers light the display and nothing else, so this beats every geometric
    cue: a trackpad, a cover glass and a base panel are all flat and the right
    shape, but none of them glow.
    """
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "EMISSION" and node.outputs["Emission"].is_linked:
                return True
            if node.type == "BSDF_PRINCIPLED" and "Emission Strength" in node.inputs:
                socket = node.inputs["Emission Strength"]
                if socket.is_linked or float(socket.default_value) > 0.0:
                    return True
    return False


def score_screen_candidate(obj, target_aspect, diagonal_mm=None):
    """Heuristic score: flat, the right aspect ratio, and the right physical size.

    Size matters as much as shape. A MacBook trackpad is flat and has almost the
    same aspect ratio as the display, so without a diagonal check it wins.
    """
    verts = world_vertices([obj])
    if len(verts) < 4:
        return None
    center, normal, axis_a, ext_a, axis_b, ext_b, flatness = _planarity_and_extents(verts)
    if flatness < 0.9:
        return None
    long_ext, short_ext = max(ext_a, ext_b), min(ext_a, ext_b)
    if short_ext <= 0:
        return None
    aspect = short_ext / long_ext
    target = min(target_aspect, 1 / target_aspect)
    aspect_score = 1.0 - min(abs(aspect - target) / target, 1.0)
    area = long_ext * short_ext

    diagonal = 2.0 * math.hypot(long_ext, short_ext) / MM
    if diagonal_mm:
        size_score = 1.0 - min(abs(diagonal - diagonal_mm) / diagonal_mm, 1.0)
    else:
        size_score = 0.0

    name_bonus = 1.0 if any(h in obj.name.lower() for h in SCREEN_NAME_HINTS) else 0.0
    emissive = is_emissive(obj)
    return {
        "object": obj,
        "emissive": emissive,
        "score": (flatness + 2.0 * aspect_score + 3.0 * size_score
                  + 1.5 * name_bonus + 5.0 * (1.0 if emissive else 0.0)),
        "area": area,
        "diagonal_mm": diagonal,
        "in_plane_mm": (2.0 * long_ext / MM, 2.0 * short_ext / MM),
        "center": center,
        "normal": normal,
        "axis_a": axis_a, "ext_a": ext_a,
        "axis_b": axis_b, "ext_b": ext_b,
    }


def outward_normal(candidate, all_verts, slab_mm=30.0):
    """Flip a fitted plane normal so it points away from the body behind it.

    Only geometry in a thin slab *directly* in front of or behind the panel
    counts. A radius-based neighbourhood is useless here: a laptop lid is 200 mm
    across, so any sphere big enough to contain its own thickness also swallows
    the whole base and flips the answer.
    """
    center = candidate["center"]
    normal = candidate["normal"]
    rel = all_verts - center
    perpendicular = rel @ normal
    within = ((np.abs(rel @ candidate["axis_a"]) <= candidate["ext_a"])
              & (np.abs(rel @ candidate["axis_b"]) <= candidate["ext_b"])
              & (np.abs(perpendicular) <= slab_mm * MM)
              & (np.abs(perpendicular) > 0.3 * MM))
    if within.sum() < 4:
        return normal if center[2] >= 0 else -normal
    side = perpendicular[within]
    return -normal if (side > 0).sum() > (side < 0).sum() else normal


def is_exposed(center, out_normal, reach, skip_mm=3.0, max_layers=3):
    """True if a ray leaving the plane escapes the model without hitting anything.

    This is what separates a display from an internal plate: both are flat and
    the right size, but only the display faces open air. Hits within `skip_mm`
    are stepped over, so a separate glass layer in front of the panel does not
    count as burial.
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    scene = bpy.context.scene
    direction = Vector(np.asarray(out_normal, dtype=np.float64).tolist())
    origin = Vector((np.asarray(center) + np.asarray(out_normal) * 0.0005).tolist())

    for _ in range(max_layers):
        hit, location, _, _, _, _ = scene.ray_cast(depsgraph, origin, direction,
                                                   distance=reach)
        if not hit:
            return True
        travelled = (location - origin).length
        if travelled > skip_mm * MM:
            return False
        origin = location + direction * (0.2 * MM)
    return False


def find_screen(objects, spec, explicit_name=None):
    """Pick the screen mesh. `explicit_name` short-circuits the heuristic."""
    meshes = _mesh_objects(objects)
    diagonal = spec.get("screen_diagonal_mm")
    if explicit_name:
        match = next((o for o in meshes if o.name == explicit_name), None)
        if match is None:
            raise KeyError(
                "No mesh named %r. Available: %s"
                % (explicit_name, ", ".join(o.name for o in meshes))
            )
        return score_screen_candidate(match, spec["screen_aspect"], diagonal) or _forced(match)

    scored = [s for s in (score_screen_candidate(o, spec["screen_aspect"], diagonal)
                          for o in meshes) if s]
    if not scored:
        raise RuntimeError(
            "No flat screen-like mesh found. Pass --screen <name>. Meshes: %s"
            % ", ".join(o.name for o in meshes)
        )

    # A display never faces the floor. Internal plates and the underside of a
    # laptop base match a screen on flatness, size and aspect, so this is what
    # actually separates them.
    all_verts = world_vertices(objects)
    reach = float(np.linalg.norm(all_verts.max(axis=0) - all_verts.min(axis=0)))
    for candidate in scored:
        out = outward_normal(candidate, all_verts)
        candidate["outward_z"] = float(out[2])
        candidate["faces_up"] = out[2] > -0.5
        candidate["exposed"] = is_exposed(candidate["center"], out, reach)

    glowing = [c for c in scored if c.get("emissive")]
    if glowing:
        scored = glowing

    visible = [c for c in scored if c["faces_up"] and c["exposed"]]
    if visible:
        scored = visible
    else:
        print("[kit] WARNING: no candidate is both outward-facing and unobstructed; "
              "falling back to the raw score. Check --screen by hand.")

    best = max(scored, key=lambda s: (s["score"], s["area"]))
    return best


def _forced(obj):
    verts = world_vertices([obj])
    center, normal, axis_a, ext_a, axis_b, ext_b, _ = _planarity_and_extents(verts)
    return {
        "object": obj, "score": 0.0, "area": ext_a * ext_b, "center": center,
        "diagonal_mm": 2.0 * math.hypot(ext_a, ext_b) / MM,
        "in_plane_mm": (2.0 * max(ext_a, ext_b) / MM, 2.0 * min(ext_a, ext_b) / MM),
        "normal": normal, "axis_a": axis_a, "ext_a": ext_a,
        "axis_b": axis_b, "ext_b": ext_b,
    }


def screen_basis(screen, all_objects, spec):
    """Resolve a stable (center, normal, right, up, half_w, half_h) frame.

    The normal is flipped to point away from the device body; `up` is chosen so
    the rendered screen is the right way round for the device's orientation.
    """
    center = screen["center"]
    normal = screen["normal"]

    normal = outward_normal(screen, world_vertices(all_objects))

    long_axis, long_ext = (screen["axis_a"], screen["ext_a"])
    short_axis, short_ext = (screen["axis_b"], screen["ext_b"])
    if short_ext > long_ext:
        long_axis, long_ext, short_axis, short_ext = short_axis, short_ext, long_axis, long_ext

    # Which in-plane axis is horizontal is decided by the world, not by which is
    # longer: the detected plane can be a different shape from the display, and
    # then its longer axis is not the display's width.
    tilt_a = abs(float(long_axis[2]))
    tilt_b = abs(float(short_axis[2]))
    if abs(tilt_a - tilt_b) > 0.15:
        if tilt_a < tilt_b:
            right, half_w, up, half_h = long_axis, long_ext, short_axis, short_ext
        else:
            right, half_w, up, half_h = short_axis, short_ext, long_axis, long_ext
    elif spec["orientation"] == "portrait":
        up, half_h, right, half_w = long_axis, long_ext, short_axis, short_ext
    else:
        up, half_h, right, half_w = short_axis, short_ext, long_axis, long_ext

    # Prefer "up" pointing up in the world; for a device lying face-up, prefer
    # pointing away from the camera side instead.
    if abs(up[2]) > 0.1:
        if up[2] < 0:
            up = -up
    elif up[1] > 0:
        up = -up

    right = np.cross(up, normal)
    right /= np.linalg.norm(right)
    up = np.cross(normal, right)
    up /= np.linalg.norm(up)

    # Cover glass usually runs edge to edge while the active display is inset, and
    # the inset is drawn by the texture, not modelled. When the detected plane is
    # clearly bigger than the spec, trust the spec for the rectangle.
    if spec.get("screen_mm"):
        spec_w, spec_h = (v * MM / 2.0 for v in spec["screen_mm"])
        if spec["orientation"] == "portrait":
            spec_w, spec_h = min(spec_w, spec_h), max(spec_w, spec_h)
        else:
            spec_w, spec_h = max(spec_w, spec_h), min(spec_w, spec_h)
        if half_w > spec_w * 1.03 or half_h > spec_h * 1.03:
            print("[kit] Plane is %.1f x %.1f mm but the %s display is %.1f x %.1f mm "
                  "— using the spec rectangle (bezel comes from texture clipping)."
                  % (half_w * 2000, half_h * 2000, spec["label"],
                     spec_w * 2000, spec_h * 2000))
            half_w, half_h = spec_w, spec_h
    return center, normal, right, up, half_w, half_h


# --------------------------------------------------------------------------- #
# screen material + UVs
# --------------------------------------------------------------------------- #

def make_screen_material(image_path, strength=1.0, name="MockupScreen"):
    """Flat emission material — the screen must not pick up scene light."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = strength
    links.new(emission.outputs["Emission"], output.inputs["Surface"])

    if image_path:
        texture = nodes.new("ShaderNodeTexImage")
        texture.image = bpy.data.images.load(image_path, check_existing=True)
        texture.image.colorspace_settings.name = "sRGB"
        texture.extension = "CLIP"
        links.new(texture.outputs["Color"], emission.inputs["Color"])
        texture.location = (-320, 0)
    else:
        emission.inputs["Color"].default_value = (0.02, 0.02, 0.024, 1.0)

    emission.location = (-80, 0)
    output.location = (120, 0)
    return mat


def make_mask_material(name="MockupScreenMask"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (0.0, 1.0, 0.0, 1.0)
    emission.inputs["Strength"].default_value = 1.0
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return mat


def assign_material(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def project_uvs(obj, center, right, up, half_w, half_h, flip_u=False):
    """Rewrite the screen's UVs from its own plane basis.

    `Project from View` needs a 3D viewport, which background mode has not got,
    so the mapping is computed directly instead.

    `flip_u` is for the web export. There the device is turned to face +Z after
    these UVs are computed, and a viewer who was behind the screen is now in
    front of it, so the image reads mirrored — the interface text came out
    backwards. The Cycles renders never turn the device and must not flip.
    """
    mesh = obj.data
    uv_layer = mesh.uv_layers.active or mesh.uv_layers.new(name="ScreenUV")
    mesh.uv_layers.active = uv_layer
    matrix = np.array(obj.matrix_world.to_4x4())

    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.verify()
    for face in bm.faces:
        for loop in face.loops:
            local = np.array([*loop.vert.co, 1.0])
            world = (matrix @ local)[:3] - center
            u = 0.5 + float(np.dot(world, right)) / (2.0 * half_w)
            if flip_u:
                u = 1.0 - u
            v = 0.5 + float(np.dot(world, up)) / (2.0 * half_h)
            loop[uv].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


# --------------------------------------------------------------------------- #
# lighting, camera, render
# --------------------------------------------------------------------------- #

def _look_at_matrix(location, forward, up):
    z = -np.asarray(forward, dtype=np.float64)
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    rotation = Matrix(((x[0], y[0], z[0]), (x[1], y[1], z[1]), (x[2], y[2], z[2])))
    return Matrix.Translation(Vector(location)) @ rotation.to_4x4()


def add_area_light(name, location, target, size, power, collection=None):
    data = bpy.data.lights.new(name, type="AREA")
    data.shape = "SQUARE"
    data.size = size
    data.energy = power
    obj = bpy.data.objects.new(name, data)
    (collection or bpy.context.scene.collection).objects.link(obj)
    direction = np.asarray(target) - np.asarray(location)
    obj.matrix_world = _look_at_matrix(location, direction, (0, 0, 1))
    return obj


def build_studio(center, normal, right, up, radius, hdri_path=None, world_strength=0.35,
                 reflectors=True, env_scale=1.0, key_scale=None):
    """Three-point studio sized relative to the device, plus a soft world.

    Poly Haven HDRIs are optional: the procedural sky already gives clean
    reflections on aluminium and glass, so the kit has no external asset deps.
    """
    world = bpy.data.worlds.new("MockupWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputWorld")
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Strength"].default_value = world_strength * env_scale
    links.new(background.outputs["Background"], output.inputs["Surface"])

    if hdri_path:
        # An HDRI is meant to BE the light. Left at the procedural sky's low
        # strength it only tints, and the area lights still do the lighting —
        # which is what makes metal look like stamped chrome.
        background.inputs["Strength"].default_value = 1.0 * env_scale
        env = nodes.new("ShaderNodeTexEnvironment")
        env.image = bpy.data.images.load(hdri_path, check_existing=True)
        links.new(env.outputs["Color"], background.inputs["Color"])
    else:
        gradient = nodes.new("ShaderNodeTexSky")
        links.new(gradient.outputs["Color"], background.inputs["Color"])

    center = np.asarray(center)
    normal = np.asarray(normal)
    right = np.asarray(right)
    up = np.asarray(up)
    distance = radius * 4.0
    size = radius * 3.0
    # Power scales with the square of distance so framing changes stay exposed.
    base_power = 40.0 * (distance ** 2) / 0.04

    key = center + normal * distance * 0.8 - right * distance * 0.7 + up * distance * 0.8
    fill = center + normal * distance * 0.9 + right * distance * 0.9 - up * distance * 0.2
    rim = center - normal * distance * 0.4 + right * distance * 1.0 + up * distance * 0.6

    # With an HDRI the lamps drop to accents; without one they carry the scene.
    if key_scale is None:
        key_scale = 0.12 if hdri_path else 1.0
    base_power *= key_scale * env_scale

    lights = [
        add_area_light("Key", key, center, size, base_power),
        add_area_light("Fill", fill, center, size * 1.4, base_power * 0.35),
        add_area_light("Rim", rim, center, size * 0.8, base_power * 0.6),
    ]
    if reflectors and not hdri_path:
        lights += add_reflectors(center, radius, strength=6.0 * env_scale)
    return lights


def polish_materials(objects, max_roughness=0.22, tint=None):
    """Make metal parts glossy enough to actually reflect anything.

    Downloaded models are usually authored for a real-time viewer, where a
    roughness of 0.5-0.85 on a metal is a cheap stand-in for a proper
    reflection. Under a path tracer that reads as matte plastic, so the metal
    parts get clamped to a glossy value. This changes the model's look on
    purpose — leave it off for a faithful reproduction of the asset.
    """
    touched = 0
    for obj in _mesh_objects(objects):
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes:
                continue
            for node in mat.node_tree.nodes:
                if node.type != "BSDF_PRINCIPLED":
                    continue
                metallic = node.inputs.get("Metallic")
                rough = node.inputs.get("Roughness")
                if not metallic or not rough or rough.is_linked:
                    continue
                if float(metallic.default_value) < 0.5:
                    continue
                if float(rough.default_value) > max_roughness:
                    rough.default_value = max_roughness
                    touched += 1
                base = node.inputs.get("Base Color")
                if tint and base and not base.is_linked:
                    base.default_value = (tint[0], tint[1], tint[2], 1.0)
    print("[kit] Polished %d metallic material(s) to roughness <= %.2f."
          % (touched, max_roughness))
    return touched


def _texture_mean_luma(node):
    """Mean brightness of whatever image feeds a socket, or None."""
    link = node.links[0] if node.is_linked else None
    while link is not None:
        source = link.from_node
        if source.type == "TEX_IMAGE" and source.image and source.image.size[0]:
            image = source.image
            count = image.size[0] * image.size[1] * 4
            buffer = np.empty(count, dtype=np.float32)
            image.pixels.foreach_get(buffer)
            pixels = buffer.reshape(-1, 4)[:, :3]
            return float((pixels @ np.array([0.2126, 0.7152, 0.0722])).mean())
        nxt = [i for i in source.inputs if i.is_linked]
        link = nxt[0].links[0] if nxt else None
    return None


def apply_body_metal(objects, body, glass_roughness=0.04, skip=(), light_cut=0.35):
    """Turn the silver chassis into anodised graphite, and nothing else.

    Only materials whose colour map is *light* are treated: those are the
    aluminium panels. Anything already dark — keys, bezels, rubber feet, cable
    braid — is left exactly as the model authored it. Making those metallic is
    what produces the chrome-toy look.

    The tint multiplies the texture rather than replacing it, so panel seams and
    legends survive. Roughness lands where anodised aluminium actually sits,
    around 0.4; the mirror-like values are what read as fake.
    """
    metal, glass, left = [], [], []
    seen = set()
    for obj in _mesh_objects(objects):
        if obj.name in skip:
            continue
        for mat in obj.data.materials:
            if not mat or not mat.use_nodes or mat.name in seen:
                continue
            seen.add(mat.name)
            tree = mat.node_tree
            node = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if node is None:
                continue

            # Only the display emits. These models glow the logo and the flash
            # at strength 50, which a bright scene hides and a dark one exposes.
            _set_unlinked(tree, node, "Emission Strength", 0.0)

            alpha = node.inputs.get("Alpha")
            if alpha is not None and alpha.is_linked:
                _set_unlinked(tree, node, "Roughness", glass_roughness)
                _set_unlinked(tree, node, "Metallic", 0.0)
                glass.append(mat.name)
                continue

            base = node.inputs["Base Color"]
            if not body.get("recolor", True):
                # Keep the model's own colourway; change only the finish.
                _set_unlinked(tree, node, "Metallic", body["metallic"])
                _set_unlinked(tree, node, "Roughness", body["roughness"])
                metal.append(mat.name)
                continue
            luma = _texture_mean_luma(base)
            if luma is None:
                luma = float(np.mean(base.default_value[:3]))
            if luma < light_cut:
                # Dark trim keeps its own shading, but not its hue: a colourway
                # is one colour, and an orange logo on a graphite body reads as
                # a mistake.
                if base.is_linked:
                    source = base.links[0].from_socket
                    grey = tree.nodes.new("ShaderNodeHueSaturation")
                    grey.inputs["Saturation"].default_value = 0.0
                    grey.location = (node.location.x - 300, node.location.y - 140)
                    tree.links.new(source, grey.inputs["Color"])
                    tree.links.new(grey.outputs["Color"], base)
                else:
                    value = base.default_value
                    mean = float(np.mean(value[:3]))
                    base.default_value = (mean, mean, mean, value[3])
                left.append(mat.name)
                continue

            if base.is_linked:
                source = base.links[0].from_socket
                # Desaturate first. A plain multiply keeps the source hue, so an
                # orange phone stays orange however dark the tint is; the panel
                # detail lives in the luminance, which survives this.
                grey = tree.nodes.new("ShaderNodeHueSaturation")
                grey.inputs["Saturation"].default_value = 0.0
                grey.location = (node.location.x - 420, node.location.y - 140)
                tree.links.new(source, grey.inputs["Color"])

                mix = tree.nodes.new("ShaderNodeMix")
                mix.data_type = "RGBA"
                mix.blend_type = "MULTIPLY"
                mix.inputs["Factor"].default_value = 1.0
                mix.location = (node.location.x - 220, node.location.y - 140)
                tree.links.new(grey.outputs["Color"], mix.inputs[6])
                mix.inputs[7].default_value = (body["color"][0], body["color"][1],
                                               body["color"][2], 1.0)
                tree.links.new(mix.outputs[2], base)
            else:
                base.default_value = (body["color"][0], body["color"][1],
                                      body["color"][2], 1.0)
            _set_unlinked(tree, node, "Metallic", body["metallic"])
            _set_unlinked(tree, node, "Roughness", body["roughness"])
            metal.append(mat.name)

    print("[kit] Anodised %d panel material(s) (m=%.2f r=%.2f); %d glass; "
          "%d already-dark left untouched." %
          (len(metal), body["metallic"], body["roughness"], len(glass), len(left)))
    return metal, glass, left


def _set_unlinked(tree, node, socket_name, value):
    """Force a socket to a literal value, dropping whatever map fed it."""
    socket = node.inputs.get(socket_name)
    if socket is None:
        return
    for link in list(socket.links):
        tree.links.remove(link)
    socket.default_value = value


def add_reflectors(center, radius, strength=6.0):
    """Emissive panels that only the reflections see.

    Brushed aluminium is a mirror: with nothing around it but a smooth sky it
    reflects a flat gradient and reads as matte plastic. These panels give it
    the long bright streaks along the chamfers that make metal look like metal.
    They are hidden from the camera, so they never appear in frame.
    """
    center = np.asarray(center, dtype=np.float64)
    material = bpy.data.materials.new("Softbox")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = strength
    links.new(emission.outputs["Emission"], output.inputs["Surface"])

    # (offset from the device, size) — a big top light plus two side strips,
    # which is the classic setup for photographing a metal product.
    panels = (
        ((0.0, 0.0, 3.2), 6.0),
        ((-3.0, -1.4, 1.2), 3.5),
        ((3.0, -1.4, 1.2), 3.5),
        ((0.0, -3.4, 0.6), 4.0),
    )
    created = []
    for index, (offset, size) in enumerate(panels):
        mesh = bpy.data.meshes.new("Softbox%d" % index)
        obj = bpy.data.objects.new("Softbox%d" % index, mesh)
        bpy.context.scene.collection.objects.link(obj)
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=radius * size)
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(material)
        obj.location = Vector((center + np.asarray(offset) * radius).tolist())
        obj.rotation_euler = _face_point(obj.location, Vector(center.tolist()))
        obj.visible_camera = False
        obj.visible_shadow = False
        created.append(obj)
    return created


def _face_point(location, target):
    direction = Vector(target) - Vector(location)
    return direction.to_track_quat("-Z", "Y").to_euler()


def add_shadow_catcher(objects, radius):
    verts = world_vertices(objects)
    floor_z = float(verts[:, 2].min())
    cx, cy = verts[:, 0].mean(), verts[:, 1].mean()
    mesh = bpy.data.meshes.new("ShadowCatcher")
    obj = bpy.data.objects.new("ShadowCatcher", mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=radius * 6.0)
    bm.to_mesh(mesh)
    bm.free()
    obj.location = (cx, cy, floor_z)
    obj.is_shadow_catcher = True
    return obj


def place_camera(center, normal, right, up, half_w, half_h, all_objects,
                 mode="ortho", yaw_deg=0.0, pitch_deg=0.0, focal_mm=80.0,
                 margin=1.18):
    """Aim a camera along the screen normal. Ortho for flat mockups, perspective for heroes."""
    center = np.asarray(center, dtype=np.float64)
    normal = np.asarray(normal, dtype=np.float64)
    right = np.asarray(right, dtype=np.float64)
    up = np.asarray(up, dtype=np.float64)

    offset_dir = _rotate(_rotate(normal, up, math.radians(yaw_deg)),
                         right, math.radians(-pitch_deg))
    cam_up = _rotate(up, right, math.radians(-pitch_deg))

    verts = world_vertices(all_objects)
    radius = float(np.linalg.norm(verts - center, axis=1).max())

    data = bpy.data.cameras.new("MockupCamera")
    data.clip_start = 0.001
    data.clip_end = max(100.0, radius * 100)

    if mode == "ortho":
        data.type = "ORTHO"
        distance = radius * 8.0
        data.ortho_scale = radius * 2.4
    else:
        data.type = "PERSP"
        data.lens = focal_mm
        # Start outside the bounding sphere so nothing is clipped; fit_camera()
        # then tightens the framing against the real projection.
        half_fov = math.atan(data.sensor_width / (2.0 * focal_mm))
        distance = radius / math.sin(half_fov) * 1.15

    cam = bpy.data.objects.new("MockupCamera", data)
    bpy.context.scene.collection.objects.link(cam)
    cam.matrix_world = _look_at_matrix(center + offset_dir * distance, -offset_dir, cam_up)
    bpy.context.scene.camera = cam
    bpy.context.view_layer.update()
    return cam


def _rotate(vector, axis, angle):
    axis = np.asarray(axis, dtype=np.float64)
    axis = axis / np.linalg.norm(axis)
    vector = np.asarray(vector, dtype=np.float64)
    return (vector * math.cos(angle)
            + np.cross(axis, vector) * math.sin(angle)
            + axis * np.dot(axis, vector) * (1 - math.cos(angle)))


def measure_ndc(cam, objects):
    """Normalised-device bounds of every vertex: (min_x, max_x, min_y, max_y) in 0..1."""
    from bpy_extras.object_utils import world_to_camera_view

    scene = bpy.context.scene
    bpy.context.view_layer.update()
    verts = world_vertices(objects)
    coords = np.array([
        world_to_camera_view(scene, cam, Vector(v.tolist()))[:2] for v in verts
    ])
    return coords[:, 0].min(), coords[:, 0].max(), coords[:, 1].min(), coords[:, 1].max()


def frame_resolution(cam, objects, long_side):
    """Choose a render resolution matching how the device actually projects."""
    scene = bpy.context.scene
    scene.render.resolution_x = scene.render.resolution_y = long_side
    min_x, max_x, min_y, max_y = measure_ndc(cam, objects)
    aspect = (max_x - min_x) / (max_y - min_y) if max_y > min_y else 1.0
    if aspect >= 1.0:
        return (long_side, max(2, int(round(long_side / aspect))))
    return (max(2, int(round(long_side * aspect))), long_side)


def bounds_over_frames(cam, objects, frames=None):
    """Union of the projected bounds across `frames` (or just the current one).

    An animated device is widest at one pose and tallest at another, so framing
    that only looks at a single frame clips the others.
    """
    if not frames:
        return measure_ndc(cam, objects)
    scene = bpy.context.scene
    original = scene.frame_current
    spans = []
    for frame in frames:
        scene.frame_set(frame)
        spans.append(measure_ndc(cam, objects))
    scene.frame_set(original)
    return (min(s[0] for s in spans), max(s[1] for s in spans),
            min(s[2] for s in spans), max(s[3] for s in spans))


def fit_camera(cam, objects, margin=1.12, iterations=4, frames=None):
    """Tighten and centre the framing against the real projection.

    Works for both camera types: perspective moves along its own axis, ortho
    changes `ortho_scale`. Iterating converges because the shift correction and
    the size correction are each measured with the previous step applied.
    """
    scene = bpy.context.scene
    width, height = scene.render.resolution_x, scene.render.resolution_y
    y_unit = (height / width) if width >= height else 1.0
    x_unit = 1.0 if width >= height else (width / height)

    for _ in range(iterations):
        min_x, max_x, min_y, max_y = bounds_over_frames(cam, objects, frames)
        cam.data.shift_x += (min_x + max_x) / 2.0 - 0.5
        cam.data.shift_y += ((min_y + max_y) / 2.0 - 0.5) * y_unit / x_unit
        bpy.context.view_layer.update()

        min_x, max_x, min_y, max_y = bounds_over_frames(cam, objects, frames)
        fill = max(max_x - min_x, max_y - min_y)
        if fill <= 0:
            break
        correction = fill * margin
        if cam.data.type == "ORTHO":
            cam.data.ortho_scale *= correction
        else:
            _dolly(cam, correction, objects)
        bpy.context.view_layer.update()
    return cam


def _dolly(cam, factor, objects):
    """Scale the camera's distance to the model's centroid by `factor`."""
    pivot = Vector(world_vertices(objects).mean(axis=0).tolist())
    cam.location = pivot + (cam.location - pivot) * factor


def _projected_extents(verts, center, forward, up):
    forward = np.asarray(forward) / np.linalg.norm(forward)
    up = np.asarray(up) / np.linalg.norm(up)
    right = np.cross(up, forward)
    right /= np.linalg.norm(right)
    rel = verts - center
    return float(np.abs(rel @ right).max()), float(np.abs(rel @ up).max())


def check_shadow_catcher(cam, catcher):
    """A camera below the catcher plane renders an empty frame — say so loudly.

    With a transparent film the catcher turns everything behind it invisible, so
    the failure looks like "nothing rendered" rather than an error.
    """
    if catcher is None:
        return True
    if cam.location.z < catcher.location.z:
        print("[kit] WARNING: camera is below the shadow catcher (cam z %.3f < "
              "catcher z %.3f) — it would erase the whole frame. Disabling the "
              "catcher; the screen mesh is probably wrong (facing down?)."
              % (cam.location.z, catcher.location.z))
        catcher.hide_render = True
        return False
    return True


def configure_render(resolution, samples=256, transparent=True,
                     view_transform="AgX", device="GPU"):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = device
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.transmission_bounces = 16
    scene.cycles.transparent_max_bounces = 16
    scene.render.film_transparent = transparent
    if hasattr(scene.cycles, "film_transparent_glass"):
        scene.cycles.film_transparent_glass = True
    # Even dimensions only: libx264 and VP9 both reject an odd width or height.
    scene.render.resolution_x = resolution[0] - (resolution[0] % 2)
    scene.render.resolution_y = resolution[1] - (resolution[1] % 2)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = view_transform
    _enable_metal(scene)
    return (scene.render.resolution_x, scene.render.resolution_y)


def _enable_metal(scene):
    """Best-effort GPU enable; falls back to CPU without failing the build."""
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for backend in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = backend
            except TypeError:
                continue
            prefs.get_devices()
            if any(d.type == backend for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == backend or d.type == "CPU"
                return
        scene.cycles.device = "CPU"
    except Exception:
        scene.cycles.device = "CPU"


def fit_resolution(center, normal, right, up, cam, all_objects, long_side, mode):
    """Pick a render resolution matching the framed device's aspect ratio."""
    verts = world_vertices(all_objects)
    forward = np.array(cam.matrix_world.to_3x3() @ Vector((0, 0, -1)))
    cam_up = np.array(cam.matrix_world.to_3x3() @ Vector((0, 1, 0)))
    ex, ey = _projected_extents(verts, np.asarray(center), forward, cam_up)
    if mode != "ortho":
        ex = ey = max(ex, ey)
    aspect = (ex / ey) if ey else 1.0
    if aspect >= 1.0:
        return (long_side, max(2, int(round(long_side / aspect))))
    return (max(2, int(round(long_side * aspect))), long_side)


# --------------------------------------------------------------------------- #
# screen rectangle export
# --------------------------------------------------------------------------- #

def screen_rect(center, right, up, half_w, half_h, cam, resolution):
    """Project the screen's four corners to pixel coordinates.

    Returns both the exact quad (for a perspective hero, use `matrix3d`) and its
    axis-aligned bounding box (valid as a CSS rect only when `quad_is_rect`).
    """
    from bpy_extras.object_utils import world_to_camera_view

    scene = bpy.context.scene
    width, height = resolution
    center = np.asarray(center)
    corners_world = {
        "top_left": center - right * half_w + up * half_h,
        "top_right": center + right * half_w + up * half_h,
        "bottom_right": center + right * half_w - up * half_h,
        "bottom_left": center - right * half_w - up * half_h,
    }
    corners_px = {}
    for key, position in corners_world.items():
        ndc = world_to_camera_view(scene, cam, Vector(position.tolist()))
        corners_px[key] = [round(ndc.x * width, 2), round((1.0 - ndc.y) * height, 2)]

    xs = [p[0] for p in corners_px.values()]
    ys = [p[1] for p in corners_px.values()]
    bbox = {
        "x": round(min(xs), 2), "y": round(min(ys), 2),
        "w": round(max(xs) - min(xs), 2), "h": round(max(ys) - min(ys), 2),
    }
    tolerance = max(width, height) * 0.002
    quad_is_rect = (
        abs(corners_px["top_left"][1] - corners_px["top_right"][1]) < tolerance
        and abs(corners_px["bottom_left"][1] - corners_px["bottom_right"][1]) < tolerance
        and abs(corners_px["top_left"][0] - corners_px["bottom_left"][0]) < tolerance
        and abs(corners_px["top_right"][0] - corners_px["bottom_right"][0]) < tolerance
    )
    return {
        "render_size": [width, height],
        "corners_px": corners_px,
        "bbox_px": bbox,
        "quad_is_rect": quad_is_rect,
        "overlay_hint": "css-rect" if quad_is_rect else "matrix3d",
    }


def write_json(path, payload):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)


# --------------------------------------------------------------------------- #
# assembly
# --------------------------------------------------------------------------- #

def assemble_device(spec, model=None, screen_name=None, screenshot=None,
                    emission=1.0, hdri=None, shadow=True, reproject=True,
                    hinged=False, rest_angle=105.0, reset=True, studio=True,
                    env_scale=1.0):
    """Import (or fake) a device, normalise it, and dress the screen.

    Shared by the still-render and the lid-animation entry points so both see
    exactly the same scale, screen basis and lighting.
    """
    if reset:
        reset_scene()
    if model:
        imported = import_model(model)
        root, objects, lid_objects = find_root(imported), imported, None
    elif hinged:
        root, objects, lid_objects = build_proxy_laptop(spec, rest_angle)
    else:
        root, objects = build_proxy_device(spec)
        lid_objects = None

    factor = normalize_scale(root, objects, spec["longest_mm"])
    drop_to_floor(root, objects)

    screen = find_screen(objects, spec, screen_name)
    center, normal, right, up, half_w, half_h = screen_basis(screen, objects, spec)
    if reproject:
        project_uvs(screen["object"], center, right, up, half_w, half_h)

    material = make_screen_material(screenshot, emission)
    assign_material(screen["object"], material)

    radius = max(half_w, half_h)
    if studio:
        build_studio(center, normal, right, up, radius, hdri, env_scale=env_scale)
    catcher = add_shadow_catcher(objects, radius) if shadow else None

    return {
        "root": root, "objects": objects, "lid_objects": lid_objects,
        "screen": screen, "material": material, "catcher": catcher,
        "center": center, "normal": normal, "right": right, "up": up,
        "half_w": half_w, "half_h": half_h, "radius": radius, "scale_factor": factor,
    }


def refresh_screen(screen_obj, spec):
    """Re-measure a screen mesh after the device has been moved or rotated."""
    return (score_screen_candidate(screen_obj, spec["screen_aspect"],
                                   spec.get("screen_diagonal_mm"))
            or _forced(screen_obj))


def apply_world_transform(root, matrix):
    root.matrix_world = matrix @ root.matrix_world
    bpy.context.view_layer.update()


def stand_up(root, objects, normal, up, right, yaw_deg=0.0, lean_deg=0.0):
    """Stand a device upright facing -Y, then yaw about Z and lean backwards.

    Maps the screen's own basis onto the world instead of guessing which axis
    the exporter used, so it works whatever orientation the model arrived in.
    """
    device = np.column_stack([np.asarray(right), np.asarray(up), np.asarray(normal)])
    target = np.column_stack([(1, 0, 0), (0, 0, 1), (0, -1, 0)]).astype(np.float64)
    rotation = target @ device.T

    matrix = Matrix.Identity(4)
    for row in range(3):
        for col in range(3):
            matrix[row][col] = float(rotation[row][col])
    apply_world_transform(root, matrix)
    apply_world_transform(root, Matrix.Rotation(math.radians(lean_deg), 4, "X"))
    apply_world_transform(root, Matrix.Rotation(math.radians(yaw_deg), 4, "Z"))
    drop_to_floor(root, objects)


def yaw_in_place(root, objects, yaw_deg):
    """Rotate a device about the world Z axis through its own centroid."""
    centroid = world_vertices(objects).mean(axis=0)
    pivot = Vector((float(centroid[0]), float(centroid[1]), 0.0))
    apply_world_transform(
        root,
        Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(yaw_deg), 4, "Z")
        @ Matrix.Translation(-pivot),
    )


def face_camera_flat(root, objects, normal, extra_yaw_deg=0.0):
    """Spin a flat-standing device about Z until its screen faces -Y.

    `stand_up` cannot be used on a laptop — that would tip the whole machine
    onto its back — so the laptop is only turned, using the horizontal part of
    the screen normal to work out by how much.
    """
    horizontal = np.array([float(normal[0]), float(normal[1])])
    length = np.linalg.norm(horizontal)
    if length < 1e-6:
        # Screen points straight up or down: nothing meaningful to turn towards.
        yaw_in_place(root, objects, extra_yaw_deg)
        return 0.0
    horizontal /= length
    current = math.atan2(horizontal[0], -horizontal[1])
    correction = -math.degrees(current)
    yaw_in_place(root, objects, correction + extra_yaw_deg)
    return correction


def move_to(root, objects, x, y):
    """Slide a device across the floor so its footprint centre lands on (x, y)."""
    centroid = world_vertices(objects).mean(axis=0)
    apply_world_transform(
        root, Matrix.Translation(Vector((x - float(centroid[0]),
                                         y - float(centroid[1]), 0.0)))
    )


def aim_camera(target, objects, azimuth_deg, elevation_deg, focal_mm=85.0,
               resolution=None, margin=1.12):
    """Perspective camera orbiting `target` at a compass bearing and elevation."""
    target = np.asarray(target, dtype=np.float64)
    radius = float(np.linalg.norm(world_vertices(objects) - target, axis=1).max())

    azimuth, elevation = math.radians(azimuth_deg), math.radians(elevation_deg)
    direction = np.array([
        math.sin(azimuth) * math.cos(elevation),
        -math.cos(azimuth) * math.cos(elevation),
        math.sin(elevation),
    ])

    data = bpy.data.cameras.new("ShowcaseCamera")
    data.type = "PERSP"
    data.lens = focal_mm
    data.clip_start = 0.001
    data.clip_end = max(100.0, radius * 100)
    half_fov = math.atan(data.sensor_width / (2.0 * focal_mm))
    distance = radius / math.sin(half_fov) * 1.2

    cam = bpy.data.objects.new("ShowcaseCamera", data)
    bpy.context.scene.collection.objects.link(cam)
    cam.matrix_world = _look_at_matrix(target + direction * distance, -direction, (0, 0, 1))
    bpy.context.scene.camera = cam
    if resolution:
        configure_render(resolution)
    fit_camera(cam, objects, margin=margin)
    return cam


# --------------------------------------------------------------------------- #
# lid rig (MacBook)
# --------------------------------------------------------------------------- #

def detect_hinge(lid_objects, base_objects, axis):
    """Locate the hinge line: the lid's own edge nearest the base.

    `axis` is the screen's horizontal direction, which is the rotation axis of
    any laptop hinge — so only the pivot point has to be found.
    """
    axis = np.asarray(axis, dtype=np.float64)
    axis = axis / np.linalg.norm(axis)
    lid_verts = world_vertices(lid_objects)
    base_centroid = world_vertices(base_objects).mean(axis=0)

    toward_base = base_centroid - lid_verts.mean(axis=0)
    toward_base -= axis * np.dot(toward_base, axis)  # keep it perpendicular to the hinge
    norm = np.linalg.norm(toward_base)
    if norm < 1e-9:
        raise RuntimeError("Lid and base centroids coincide; pass --hinge manually.")
    toward_base /= norm

    projected = lid_verts @ toward_base
    edge_band = projected >= projected.max() - (projected.max() - projected.min()) * 0.02
    return lid_verts[edge_band].mean(axis=0)


def refine_lid_by_hinge(lid_objects, base_objects, pivot, axis):
    """Move base parts that sit behind the hinge line into the lid.

    A height cut misses the lid's rear lip and hinge cowl: they hang low enough
    to look like base parts, but they swing with the lid. Left behind, they poke
    out through the closed lid. Nothing of the base proper lies behind the hinge,
    so the hinge line separates them cleanly.
    """
    axis = np.asarray(axis, dtype=np.float64)
    axis = axis / np.linalg.norm(axis)
    base_centroid = world_vertices(base_objects).mean(axis=0)

    toward_rear = np.asarray(pivot) - base_centroid
    toward_rear -= axis * np.dot(toward_rear, axis)
    toward_rear[2] = 0.0  # compare along the table, not up the lid
    norm = np.linalg.norm(toward_rear)
    if norm < 1e-9:
        return lid_objects, base_objects, []

    toward_rear /= norm
    moved = []
    for obj in list(base_objects):
        centroid = world_vertices([obj]).mean(axis=0)
        if float(np.dot(centroid - np.asarray(pivot), toward_rear)) > 0:
            base_objects.remove(obj)
            lid_objects.append(obj)
            moved.append(obj.name)
    return lid_objects, base_objects, moved


def rig_lid(lid_objects, pivot, axis, name="LidHinge"):
    """Parent the lid to an Empty whose local X is the hinge axis."""
    axis = np.asarray(axis, dtype=np.float64)
    axis = axis / np.linalg.norm(axis)
    helper = np.array([0.0, 0.0, 1.0])
    if abs(np.dot(helper, axis)) > 0.95:
        helper = np.array([0.0, 1.0, 0.0])
    y = np.cross(axis, helper)
    y /= np.linalg.norm(y)
    z = np.cross(axis, y)

    empty = bpy.data.objects.new(name, None)
    empty.empty_display_type = "PLAIN_AXES"
    bpy.context.scene.collection.objects.link(empty)
    basis = Matrix(((axis[0], y[0], z[0]), (axis[1], y[1], z[1]), (axis[2], y[2], z[2])))
    empty.matrix_world = Matrix.Translation(Vector(pivot.tolist())) @ basis.to_4x4()

    for obj in lid_objects:
        if obj.parent in lid_objects:
            continue  # keep the lid's own hierarchy intact
        matrix = obj.matrix_world.copy()
        obj.parent = empty
        obj.matrix_world = matrix
    bpy.context.view_layer.update()
    return empty


def resolve_open_direction(empty, lid_objects, base_objects, rest_angle_deg):
    """Return the signed closing rotation that lays the lid onto the base."""
    base_centroid = world_vertices(base_objects).mean(axis=0)
    original = empty.rotation_euler.x
    distances = {}
    for sign in (1.0, -1.0):
        empty.rotation_euler.x = original + sign * math.radians(rest_angle_deg)
        bpy.context.view_layer.update()
        distances[sign] = float(
            np.linalg.norm(world_vertices(lid_objects).mean(axis=0) - base_centroid)
        )
    empty.rotation_euler.x = original
    bpy.context.view_layer.update()
    return min(distances, key=distances.get)


def action_fcurves(obj):
    """F-curves of `obj`'s action, across the pre- and post-4.4 action layouts."""
    anim = obj.animation_data
    if anim is None or anim.action is None:
        return []
    action = anim.action
    if hasattr(action, "fcurves"):  # Blender <= 4.3
        return list(action.fcurves)
    slot = getattr(anim, "action_slot", None)  # Blender >= 4.4 slotted actions
    curves = []
    for layer in action.layers:
        for strip in layer.strips:
            channelbag = strip.channelbag(slot) if slot else None
            if channelbag:
                curves.extend(channelbag.fcurves)
    return curves


def animate_lid(empty, closing_sign, rest_angle_deg, frames, hold=0, start_angle_deg=0.0):
    """Keyframe the lid from `start_angle_deg` to its rest angle, easing out.

    `frames` is the total number of frames rendered for the opening, so the lid
    reaches its rest angle on frame `frames - 1` and the sequence is exactly
    that long — not one longer.

    The model arrives open at `rest_angle_deg`, so the start pose is expressed as
    a rotation back towards closed.
    """
    scene = bpy.context.scene
    last = frames - 1
    scene.frame_start = 0
    scene.frame_end = last + hold
    open_x = empty.rotation_euler.x
    closed_x = open_x + closing_sign * math.radians(rest_angle_deg - start_angle_deg)

    empty.rotation_euler.x = closed_x
    empty.keyframe_insert("rotation_euler", index=0, frame=0)
    empty.rotation_euler.x = open_x
    empty.keyframe_insert("rotation_euler", index=0, frame=last)

    for fcurve in action_fcurves(empty):
        for kp in fcurve.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        fcurve.keyframe_points[-1].handle_left_type = "FREE"
        left = fcurve.keyframe_points[-1].handle_left
        left.x = last - last * 0.55
        left.y = fcurve.keyframe_points[-1].co.y
    return closed_x, open_x


def frames_at_angles(empty, closed_x, open_x, fractions, frame_range):
    """First frame at which the lid passes each fraction of its full travel."""
    total = open_x - closed_x
    found = {}
    for frame in range(frame_range[0], frame_range[1] + 1):
        bpy.context.scene.frame_set(frame)
        progress = ((empty.rotation_euler.x - closed_x) / total) if total else 1.0
        for fraction in fractions:
            if fraction not in found and progress >= fraction:
                found[fraction] = frame
    for fraction in fractions:
        found.setdefault(fraction, frame_range[1])
    return found


def animate_screen_power(material, off_frame, on_frame, strength=1.0):
    """Fade the screen emission in as the lid opens."""
    emission = next(n for n in material.node_tree.nodes if n.type == "EMISSION")
    socket = emission.inputs["Strength"]
    socket.default_value = 0.0
    socket.keyframe_insert("default_value", frame=off_frame)
    socket.default_value = strength
    socket.keyframe_insert("default_value", frame=on_frame)


def use_image_sequence(material, first_frame_path, frame_count, start_frame, total_frames):
    """Swap the screen texture to a PNG sequence (dash_0001.png ...).

    The material may have been built without a still image, in which case it has
    no texture node yet and one must be created and wired to the emission.
    """
    nodes, links = material.node_tree.nodes, material.node_tree.links
    emission = next(n for n in nodes if n.type == "EMISSION")
    texture = next((n for n in nodes if n.type == "TEX_IMAGE"), None)
    if texture is None:
        texture = nodes.new("ShaderNodeTexImage")
        texture.extension = "CLIP"
        texture.location = (-320, 0)
        links.new(texture.outputs["Color"], emission.inputs["Color"])

    texture.image = bpy.data.images.load(first_frame_path, check_existing=True)
    texture.image.colorspace_settings.name = "sRGB"
    texture.image.source = "SEQUENCE"
    texture.image_user.frame_duration = frame_count
    texture.image_user.frame_start = start_frame
    texture.image_user.frame_offset = 0
    texture.image_user.use_cyclic = True
    texture.image_user.use_auto_refresh = True
    return texture


# --------------------------------------------------------------------------- #
# proxy device (pipeline testing without a downloaded model)
# --------------------------------------------------------------------------- #

def _slab(name, width, depth, thickness, bevel_ratio=0.12):
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width, depth, thickness), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:],
                    offset=min(width, depth, thickness) * bevel_ratio,
                    segments=4, affect="EDGES", profile=0.5)
    bm.to_mesh(mesh)
    bm.free()
    return obj


def _aluminium(name="ProxyAluminium"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    principled = mat.node_tree.nodes["Principled BSDF"]
    principled.inputs["Base Color"].default_value = (0.55, 0.56, 0.58, 1.0)
    principled.inputs["Metallic"].default_value = 1.0
    principled.inputs["Roughness"].default_value = 0.25
    return mat


def build_proxy_laptop(spec, rest_angle_deg=105.0):
    """Hinged proxy laptop, delivered already open — like most downloaded models.

    Returns (root, objects, lid_objects) so the lid rig can be tested end to end.
    """
    w, d, total = (v * MM for v in spec["size_mm"])
    base_thickness = total * 0.62
    lid_thickness = total - base_thickness

    base = _slab("ProxyBase", w, d, base_thickness)
    base.location = (0, 0, base_thickness * 0.5)
    base.data.materials.append(_aluminium())

    lid = _slab("ProxyLid", w, d, lid_thickness)
    lid.data.materials.append(_aluminium())

    sw, sh = w * 0.94, d * 0.965
    screen_mesh = bpy.data.meshes.new("Screen")
    screen = bpy.data.objects.new("Screen", screen_mesh)
    bpy.context.scene.collection.objects.link(screen)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(sw, sh, 1.0), verts=bm.verts)
    bm.to_mesh(screen_mesh)
    bm.free()
    screen.parent = lid
    screen.location = (0, 0, -lid_thickness * 0.5 - 0.00002)
    screen.rotation_euler = (math.pi, 0, 0)

    # Hinge along the model's -Y edge, lid opened backwards by rest_angle.
    hinge = Vector((0.0, -d * 0.5, base_thickness + lid_thickness * 0.5))
    lid.location = hinge
    lid.rotation_euler = (0, 0, 0)
    pivot = Vector((0.0, -d * 0.5, base_thickness))
    rotation = Matrix.Rotation(math.radians(rest_angle_deg), 4, "X")
    lid.matrix_world = (Matrix.Translation(pivot) @ rotation
                        @ Matrix.Translation(-pivot) @ lid.matrix_world)

    root = bpy.data.objects.new("ProxyRoot", None)
    bpy.context.scene.collection.objects.link(root)
    for obj in (base, lid):
        matrix = obj.matrix_world.copy()
        obj.parent = root
        obj.matrix_world = matrix
    bpy.context.view_layer.update()
    return root, [root, base, lid, screen], [lid, screen]


def build_proxy_device(spec, name="ProxyDevice"):
    """A bevelled slab plus an inset screen plane, matching the device spec.

    Lets the whole pipeline be verified before any Sketchfab model exists.
    """
    w, h, d = (v * MM for v in spec["size_mm"])
    body_mesh = bpy.data.meshes.new(name)
    body = bpy.data.objects.new(name, body_mesh)
    bpy.context.scene.collection.objects.link(body)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(w, h, d), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.verts[:] + bm.edges[:], offset=min(w, h, d) * 0.12,
                    segments=4, affect="EDGES", profile=0.5)
    bm.to_mesh(body_mesh)
    bm.free()

    body_mat = bpy.data.materials.new("ProxyAluminium")
    body_mat.use_nodes = True
    principled = body_mat.node_tree.nodes["Principled BSDF"]
    principled.inputs["Base Color"].default_value = (0.55, 0.56, 0.58, 1.0)
    principled.inputs["Metallic"].default_value = 1.0
    principled.inputs["Roughness"].default_value = 0.25
    body_mesh.materials.append(body_mat)

    sw, sh = w * 0.94, h * 0.965
    screen_mesh = bpy.data.meshes.new("Screen")
    screen = bpy.data.objects.new("Screen", screen_mesh)
    bpy.context.scene.collection.objects.link(screen)
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
    bmesh.ops.scale(bm, vec=(sw, sh, 1.0), verts=bm.verts)
    bm.to_mesh(screen_mesh)
    bm.free()
    screen.location = (0, 0, d * 0.5 + 0.00002)
    screen.parent = body

    root = bpy.data.objects.new("ProxyRoot", None)
    bpy.context.scene.collection.objects.link(root)
    body.parent = root
    bpy.context.view_layer.update()
    return root, [root, body, screen]
