"""Single source of truth for the style model: knob table -> style.schema.json + styles/_neutral/style.json.
Run: python3 gen.py   (plain python3, no deps). Edit the table, re-run, commit both outputs."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
ROLES = ["skin", "hair", "cloth", "shoe", "eye", "brow", "lash", "prop", "ground"]
HEX = "^#[0-9A-Fa-f]{6}$"


def N(d, lo, hi, desc):
    return {"type": "number", "minimum": lo, "maximum": hi, "default": d, "description": desc}


def I(d, lo, hi, desc):
    return {"type": "integer", "minimum": lo, "maximum": hi, "default": d, "description": desc}


def B(d, desc):
    return {"type": "boolean", "default": d, "description": desc}


def S(d, enum, desc):
    return {"type": "string", "enum": enum, "default": d, "description": desc}


def H(d, desc):
    return {"type": "string", "pattern": HEX, "default": d, "description": desc}


def HN(d, desc):
    return {"type": ["string", "null"], "pattern": HEX, "default": d, "description": desc}


def A(d, items, desc, **kw):
    return dict({"type": "array", "items": items, "default": d, "description": desc}, **kw)


def O(props, desc):
    return {"type": "object", "properties": props, "additionalProperties": False, "description": desc}


ROLE_ENUM = {"type": "string", "enum": ROLES}

LAYERS = {
    "form": O({
        "head_scale": N(1.0, 0.5, 2.0, "Head size multiplier (pose bone 'head', neck compensated). 1.3 = gently exaggerated."),
        "neck_scale": N(1.0, 0.5, 1.5, "Neck width multiplier (bone neck01, X/Z only)."),
        "eye_scale": N(1.0, 0.6, 1.8, "Eyeball size multiplier (bones eye.L/R). >1.25 starts to poke through lids."),
        "hand_scale": N(1.0, 0.6, 1.8, "Hand size multiplier (bones wrist.L/R, children follow)."),
        "arm_thickness": N(1.0, 0.5, 1.8, "Arm girth (upperarm/lowerarm bones, X/Z only)."),
        "leg_thickness": N(1.0, 0.5, 1.8, "Leg girth (upperleg/lowerleg bones, X/Z only)."),
        "torso_thickness": N(1.0, 0.6, 1.6, "TODO (not implemented): torso girth; spine scale drags shoulders, neck and arms along."),
        "shade_smooth": S("keep", ["keep", "smooth", "flat"], "Polygon smoothing on all meshes: keep asset setting, force smooth, or force faceted."),
        "soften_iterations": I(0, 0, 8, "Smooth-modifier iterations on soften_roles (rounds forms; costs volume, keep factor low)."),
        "soften_factor": N(0.5, 0.0, 1.0, "Smooth-modifier factor."),
        "soften_roles": A([], ROLE_ENUM, "Roles that receive softening."),
        "subdivide": I(0, 0, 3, "Subsurf levels on simplify_roles (round blobby props)."),
        "decimate_ratio": N(1.0, 0.05, 1.0, "Collapse decimation ratio on simplify_roles (1 = off; 0.3 = chunky low-poly)."),
        "bevel_width": N(0.0, 0.0, 0.1, "Bevel width in metres on simplify_roles (soft hard-edges)."),
        "simplify_roles": A(["prop"], ROLE_ENUM, "Roles that receive subdivide / decimate / bevel."),
        "silhouette_exaggeration": N(0.0, 0.0, 1.0, "TODO (not implemented): push silhouette extremities outward."),
    }, "Layer 1: how shapes are stylised."),
    "line": O({
        "method": S("none", ["none", "freestyle", "inverted_hull", "line_art", "stroke_2d"], "freestyle is implemented and verified. inverted_hull is EXPERIMENTAL (shell renders but gives no reliable silhouette line - do not use). line_art and stroke_2d are TODO (fall back to freestyle)."),
        "extent": S("outer", ["outer", "full"], "outer = silhouette against background only; full = + creases, material borders and inner contours (thinner by inner_ratio)."),
        "width_px": N(3.0, 0.3, 24.0, "Outer line width in pixels at 1080 px frame height (scales with resolution)."),
        "inner_ratio": N(0.5, 0.1, 1.0, "Inner line width / outer line width (extent=full)."),
        "far_ratio": N(1.0, 0.2, 1.0, "Width at far_m divided by width at near_m (distance taper)."),
        "near_m": N(2.0, 0.1, 50.0, "Camera distance (m) where width is full."),
        "far_m": N(14.0, 1.0, 200.0, "Camera distance (m) where width reaches far_ratio."),
        "taper": N(0.0, 0.0, 1.0, "Stroke-end taper: 0 uniform, 1 ends vanish to a point."),
        "pressure": S("constant", ["constant", "curvature", "shadow_side"], "What modulates width: constant; curvature (tighter bends thicker); shadow_side (calligraphic, thicker away from the key light)."),
        "pressure_amount": N(0.5, 0.0, 1.0, "Strength of the pressure modulation (0 = none)."),
        "colour": H("#000000", "Line colour."),
        "alpha": N(1.0, 0.0, 1.0, "Line opacity."),
        "crease_angle_deg": N(135.0, 90.0, 180.0, "Freestyle crease threshold (lower = more crease lines). Only extent=full."),
        "jitter_px": N(0.0, 0.0, 6.0, "Spatial wobble amplitude in pixels (hand-drawn feel); stable per frame position."),
        "jitter_scale": N(35.0, 5.0, 200.0, "Spatial wobble wavelength in pixels."),
        "jitter_temporal": B(False, "TODO (not implemented): re-seed wobble per frame ('boiling')."),
        "background_lines": B(False, "Also outline props and ground objects."),
    }, "Layer 2: outlines."),
    "shading": O({
        "model": S("pbr", ["pbr", "flat", "cel", "smooth_toon", "painterly"], "pbr keeps the asset's own materials; flat = unlit albedo; cel = N hard steps; smooth_toon = N soft steps; painterly = smooth_toon with broken thresholds (use post.kuwahara for the brush look)."),
        "steps": I(2, 1, 8, "Number of light levels (cel / smooth_toon)."),
        "threshold_low": N(0.25, 0.0, 1.5, "Diffuse intensity where the darkest step ends."),
        "threshold_high": N(0.75, 0.05, 1.5, "Diffuse intensity where the brightest step starts."),
        "softness": N(0.0, 0.0, 1.0, "Step transition width: 0 hard edge, 1 fully blended."),
        "shadow_multiplier": H("#B0B0B0", "Albedo multiplier at the darkest step (a tinted grey gives a hue-shifted shadow, never pure grey)."),
        "light_multiplier": H("#FFFFFF", "Albedo multiplier at the brightest step."),
        "light_gain": N(1.0, 0.5, 1.6, "Extra gain on the brightest step."),
        "rim_strength": N(0.0, 0.0, 1.0, "Rim-light amount (0 = off)."),
        "sss_colour": {"type": "string", "pattern": "^(#[0-9A-Fa-f]{6})?$", "default": "", "description": "Skin only: shadow multiplier used instead of shadow_multiplier, with geometric (chroma-keeping) ramp through the mid tones = warm sub-surface transfer. Empty = off."},
        "sss_hue_shift_deg": N(0.0, 0.0, 40.0, "With sss_colour: shadow hue rotates toward red by up to this many degrees (full shadow depth), independent of the albedo's own channel ratios."),
        "sss_roles": A(["skin"], ROLE_ENUM, "Roles that use sss_colour (default skin only; clay / wax: add cloth)."),
        "rim_width": N(0.3, 0.05, 0.9, "Rim band width (fraction of the facing falloff)."),
        "rim_colour": H("#FFFFFF", "Rim colour."),
        "spec_style": S("none", ["none", "hard", "soft"], "Specular highlight on non-eye surfaces."),
        "spec_strength": N(0.3, 0.0, 1.0, "Specular amount."),
        "spec_size": N(0.4, 0.05, 1.0, "Specular spot size."),
    }, "Layer 3: how light turns into tone."),
    "colour": O({
        "mode": S("keep", ["keep", "snap", "remap"], "keep = asset colours; snap = every pixel to nearest palette colour; remap = role_colours first (character roles), everything else snaps."),
        "palette": A(["#FFFFFF", "#000000"], {"type": "string", "pattern": HEX}, "Palette (HEX). Used by snap/remap; at least 2.", minItems=2, maxItems=12),
        "snap_stage": S("final", ["albedo", "final"], "Snap albedo before shading, or the shaded result (shadow tones then also land on palette colours)."),
        "role_colours": {"type": "object", "additionalProperties": {"type": "string", "pattern": HEX}, "default": {}, "description": "role -> HEX for mode=remap. Roles: " + ", ".join(ROLES) + ", foliage, wood, stone (prop sub-roles guessed from the base colour: green / grey-white-black / other). A missing foliage/wood/stone entry falls back to the prop entry."},
        "shadow_rule": S("multiply", ["multiply", "palette_pair"], "multiply = shadow = albedo x shade ramp; palette_pair = everything snaps to the palette, shadow area swaps the colour for its partner in shadow_pairs (strict-palette hard shadows)."),
        "shadow_pairs": {"type": "object", "additionalProperties": {"type": "string", "pattern": HEX}, "default": {}, "description": "lit palette HEX -> shadow HEX (both should be palette members). Used by shadow_rule=palette_pair; colours without a pair stay unshaded."},
        "role_detail": N(0.3, 0.0, 1.0, "How much of the asset's own luminance variation survives a role remap (0 = flat field)."),
        "saturation": N(1.0, 0.0, 2.0, "Albedo saturation multiplier."),
        "value": N(1.0, 0.3, 1.8, "Albedo brightness multiplier."),
        "contrast": N(1.0, 0.5, 2.0, "Albedo contrast."),
        "hue_shift": N(0.0, -0.5, 0.5, "Hue rotation in turns."),
        "tint": H("#FFFFFF", "Multiplied into albedo."),
        "black_lift": N(0.0, 0.0, 0.4, "Lift of the darkest output value (soft blacks, print / watercolour)."),
        "light_tint": H("#FFFFFF", "Global multiplier on all rig light colours (colour of light)."),
    }, "Layer 4: palette and colour rules."),
    "materials": O({
        "albedo": S("keep", ["keep", "flatten", "blend"], "keep = asset textures; flatten = mean colour of each texture; blend = mix by texture_keep."),
        "texture_keep": N(1.0, 0.0, 1.0, "Texture share when albedo=blend."),
        "overlay_type": S("none", ["none", "grain", "paper", "canvas", "halftone", "hatch"], "Surface texture overlay. grain/paper/canvas modulate brightness; halftone/hatch draw ink in shadows."),
        "overlay_amount": N(0.0, 0.0, 1.0, "Overlay strength."),
        "overlay_scale": N(1.0, 0.2, 6.0, "Overlay size multiplier (1 = default)."),
        "overlay_space": S("screen", ["screen", "object"], "screen = sticks to the frame ('drawn on paper'); object = sticks to surfaces."),
        "overlay_colour": H("#000000", "Ink colour for halftone / hatch."),
        "bump_strength": N(0.0, 0.0, 1.0, "Micro-relief on shaded surfaces (tactile clay / felt)."),
        "bump_scale": N(60.0, 5.0, 400.0, "Relief frequency."),
        "bump_lump": N(0.0, 0.0, 1.0, "Large soft sculpted lumps in OBJECT space (1 = 30 mm height range on 1/bump_lump_scale m wavelength). Used with bump_print; replaces the legacy fine-noise bump when > 0."),
        "bump_lump_scale": N(7.0, 1.0, 40.0, "Lump frequency per metre (7 = ~14 cm blobs)."),
        "bump_print": N(0.0, 0.0, 1.0, "Sparse finger-print dents (voronoi bowls on ~30 % of cells; 1 = 4 mm deep)."),
        "bump_print_cm": N(2.0, 0.5, 8.0, "Finger-print dent cell size in cm."),
        "wash_unevenness": N(0.0, 0.0, 1.0, "Watercolour wash: low-frequency pigment-density variation in OBJECT space (paler = more paper shows)."),
        "wash_scale": N(4.0, 0.5, 40.0, "Wash blotch frequency per metre."),
        "eye_highlight": N(0.0, 0.0, 1.0, "Hard catch-light on the eyes (eyes are always flat when shading is not pbr)."),
    }, "Layer 5: albedo handling and surface texture."),
    "light": O({
        "preset": S("three_point", ["three_point", "soft_wrap", "flat_front", "top_noon", "golden_hour", "overcast"], "Rig preset (sun key / fill / rim)."),
        "overrides": {"type": "object", "default": {}, "description": "Partial overrides: {key|fill|rim: {azimuth, elevation, energy, colour, softness}}. azimuth 0 = from camera side, + toward image right; energy 1 = lights a white surface to 1.0; softness = source angle in degrees."},
        "ambient": N(0.25, 0.0, 1.5, "Uniform ambient light level (also lifts the darkest shade step)."),
        "ambient_colour": H("#C8D4E6", "Ambient colour."),
        "shadows": B(True, "Cast shadows on or off."),
        "shadow_softness": N(1.0, 0.0, 4.0, "Multiplier on source angle (soft shadow edges)."),
        "time_of_day": S("day", ["day", "morning", "dusk", "night"], "Colour / energy grade on the preset."),
        "ao_strength": N(0.0, 0.0, 1.0, "Ambient occlusion / contact shading (tinted with the shadow colour, never grey). 0 = off."),
        "ao_distance_m": N(0.15, 0.02, 2.0, "AO reach on characters / foreground (metres)."),
        "ao_bg_distance_m": N(0.9, 0.05, 4.0, "AO reach on background objects (the wall darkens near figures)."),
    }, "Layer 6: lighting rig."),
    "space": O({
        "sky_model": S("nishita", ["nishita", "gradient", "flat"], "Sky seen by the camera."),
        "sky_zenith": H("#6FA3D8", "Top colour (gradient, flat)."),
        "sky_horizon": H("#CFE0EC", "Horizon colour (gradient) and default haze colour."),
        "sun_elevation_deg": N(35.0, 0.0, 90.0, "Nishita sun elevation."),
        "haze_strength": N(0.0, 0.0, 1.0, "Distance haze (mix toward haze_colour); applied in every material by camera distance."),
        "haze_colour": H("#CFE0EC", "Haze colour."),
        "haze_start_m": N(6.0, 0.0, 100.0, "Distance where haze begins."),
        "haze_depth_m": N(20.0, 1.0, 300.0, "Distance over which haze reaches full strength."),
        "dof_enabled": B(False, "Depth of field."),
        "dof_fstop": N(4.0, 0.7, 22.0, "Aperture (lower = blurrier)."),
        "background": S("same", ["same", "simplified", "painted_flat"], "same = like the foreground; simplified = fewer steps, quieter texture; painted_flat = unlit colour washes."),
        "bg_steps": I(2, 1, 8, "Shading steps for background objects (simplified)."),
        "bg_texture_keep": N(0.4, 0.0, 1.0, "Texture share for background objects."),
        "bg_saturation": N(0.85, 0.0, 1.5, "Background saturation multiplier."),
        "bg_value": N(1.05, 0.5, 1.5, "Background brightness multiplier."),
        "bg_tint": H("#FFFFFF", "Background tint (e.g. cooler / paler distance)."),
        "bg_tint_amount": N(0.0, 0.0, 1.0, "Tint mix."),
        "bg_mottle": N(0.0, 0.0, 1.0, "Soft blotchy colour variation on background (watercolour wash)."),
        "bg_haze_boost": N(1.0, 0.0, 3.0, "Extra haze multiplier on background."),
        "ground_colour": HN(None, "Override ground albedo (null = asset colour)."),
        "ground_albedo": S("keep", ["keep", "flatten", "blend"], "Ground texture handling (blend uses bg_texture_keep)."),
    }, "Layer 7: sky, haze, depth of field, background and ground treatment."),
    "post": O({
        "view_transform": S("Standard", ["Standard", "Filmic", "AgX"], "Colour-management view transform (Standard keeps palette HEX exact)."),
        "exposure": N(0.0, -2.0, 2.0, "Exposure in stops (compositor)."),
        "contrast": N(0.0, -0.5, 0.5, "Compositor contrast."),
        "saturation": N(1.0, 0.0, 2.0, "Compositor saturation."),
        "shadow_tint": H("#FFFFFF", "Split-tone: lifts shadows toward this colour."),
        "highlight_tint": H("#FFFFFF", "Split-tone: gain toward this colour."),
        "tint_strength": N(0.0, 0.0, 1.0, "Split-tone amount."),
        "bloom_strength": N(0.0, 0.0, 1.0, "Bloom amount."),
        "bloom_threshold": N(0.8, 0.0, 2.0, "Bloom threshold."),
        "bloom_size": I(6, 1, 9, "Bloom size (2^n px)."),
        "kuwahara_size": I(0, 0, 12, "Painterly Kuwahara filter radius in pixels (0 = off)."),
        "edge_darkening": N(0.0, 0.0, 1.0, "Watercolour pigment pooling: thin darker, more saturated rim along colour-patch edges with a soft gradient inwards (compositor, before grain)."),
        "edge_width_px": N(2.5, 0.5, 8.0, "Width of the pigment rim gradient in pixels."),
        "grain_amount": N(0.0, 0.0, 1.0, "Paper / print grain multiplied over the whole frame."),
        "grain_scale": N(1.0, 0.3, 6.0, "Grain size multiplier (1 = about 1-2 px)."),
        "grain_blotch": N(0.0, 0.0, 1.0, "Low-frequency paper blotchiness added to the grain."),
        "vignette": N(0.0, 0.0, 1.0, "Corner darkening."),
        "chromatic": N(0.0, 0.0, 1.0, "Lens colour fringing / print misregistration (dispersion)."),
        "posterize": I(0, 0, 32, "Post-render colour quantisation steps per channel (0 = off)."),
        "frame_hold": I(1, 1, 4, "Animation on 1s / 2s / 3s: use scene['cs_frame_hold'] with apply_style.frame_for()."),
    }, "Layer 8: compositor grade, filters and film feel."),
}


def default_of(node):
    if node.get("type") == "object" and "properties" in node:
        return {k: default_of(v) for k, v in node["properties"].items()}
    return node.get("default")


schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "cartoon-style style.json",
    "description": "A complete visual style in 8 layers. Anything omitted falls back to styles/_neutral/style.json.",
    "type": "object",
    "properties": dict({"name": {"type": "string"}, "intent": {"type": "string", "description": "One-line intent, mirrors NOTES.md."}}, **LAYERS),
    "additionalProperties": False,
}
neutral = dict({"name": "_neutral", "intent": "Neutral defaults: no stylisation (asset PBR materials, standard three-point light, no lines, no post)."},
               **{k: default_of(v) for k, v in LAYERS.items()})
with open(os.path.join(HERE, "style.schema.json"), "w") as f:
    json.dump(schema, f, indent=1)
os.makedirs(os.path.join(SKILL, "styles", "_neutral"), exist_ok=True)
with open(os.path.join(SKILL, "styles", "_neutral", "style.json"), "w") as f:
    json.dump(neutral, f, indent=1)
print("knobs:", {k: len(v["properties"]) for k, v in LAYERS.items()})
