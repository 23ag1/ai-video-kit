# 3D stylisation for the agent — look-dev, modelling, light, lines, texture, stability (Blender 5.2)

Read when: implementing or debugging any style layer in Blender, or choosing between line/shading methods.
Tags: [S] cited source · [V] verified by introspecting the local Blender 5.2.1 with bpy (names/defaults exist) · [M] from memory, verify in the bench before relying · [H] heuristic starting value, calibrate.
Blender manual pages (docs.blender.org) returned HTTP 403 to the fetcher, so API facts below come from local introspection [V]; behaviour claims are [M] unless a source is named. Always confirm a behaviour with a 5-minute bench render before building on it.

## 1. Shading models (style layer 3) — what exists and when to use it
| Model | Blender implementation | Use when |
|---|---|---|
| Flat colour | Emission or `Shader to RGB` -> constant | clear-line/flat styles; palette fidelity first |
| N-step cel | `ShaderNodeBsdfDiffuse` -> `ShaderNodeShaderToRGB` -> `ShaderNodeValToRGB` (Color Ramp, interpolation CONSTANT) | default for cel; respects lights + shadow [M: EEVEE only] |
| Quantised via Map Range | Diffuse -> Shader to RGB -> Separate/RGB to BW -> `ShaderNodeMapRange` with `Steps` input -> Color Ramp for hue mapping [V sockets: Value, From/To Min/Max, Steps] | exact N bands without hand-placing stops |
| Smooth toon | same, ramp with EASE/LINEAR interpolation, band width 0.1-0.3 [H] | soft storybook look |
| Toon BSDF | `ShaderNodeBsdfToon` (Color, Size, Smooth; component DIFFUSE/GLOSSY) [V] | quick; historically Cycles-only [M] -> use the Shader-to-RGB route in EEVEE |
| Painterly | any of the above + compositor `Kuwahara` (section 7) + paper overlay | brush/gouache feel |
| Physically based | Principled BSDF | not a toon model; use only as the base the ramp reads from |
Facts [V]: `ShaderNodeShaderToRGB` has input `Shader`, outputs `Color`, `Alpha`. Engine id in 5.2 is `BLENDER_EEVEE`. Default view transform is AgX [V] (see section 9).
Shader-to-RGB cautions [M]: EEVEE only; the result is a colour, so downstream nodes cannot treat it as a shader; features that need shader semantics (refraction, SSS, volume) do not pass through; a Color Ramp after it creates hard steps that alias unless TAA samples are high or the ramp edge has a small softness.
### Ramp design rules (all [H], to calibrate)
- Steps: 2 (light/shadow) for graphic styles; 3 (light/mid/shadow) for modelled styles; > 4 stops starts reading as smooth shading, not cel.
- Thresholds on diffuse intensity (0-1): 2-step at 0.45-0.55; 3-step at ~0.25 and ~0.65. Terminator placement drives how "round" a form looks: lower threshold = bigger lit area = friendlier.
- Step softness (ramp stop gap): 0.004-0.02 for hard cel (anti-aliases cleanly); 0.08-0.25 for soft. Do not use 0 (aliasing/crawl).
- Shadow colour is a separate palette entry (style layer 4 rule): mix ramp output with base via Mix (Multiply or explicit shadow colour), never black. Shadow dL -0.15..-0.30 in OKLab, hue shift 10-35 deg toward cool for a warm key (see `art-fundamentals.md` §5).
- One shadow ramp per material ROLE (skin, cloth, hair, metal, foliage), not per object, so the palette stays coherent.
- Ambient/fill: raise world colour so the shadow band sits at palette shadow value; the ratio logic is in section 4.
### Rim, terminator, specular
- Rim: `ShaderNodeLayerWeight` (outputs Fresnel, Facing; input Blend, Normal) [V] -> Map Range/Ramp CONSTANT at 0.70-0.85 on (1 - Facing) -> multiply by a "lit side" mask (diffuse step >= 1) so rim does not appear on the shadow side unless intended; area <= 5% of the character [H]. Colour = light colour or palette accent, not white.
- Terminator control: shape the shadow boundary by editing normals (section 3), not by adding more steps. Also an offset knob: bias the diffuse input (Math Add -0.1..+0.1) per shot style [H].
- Specular: hard spot = Glossy BSDF -> Shader to RGB -> Ramp step; shape area <= 3% of the surface, position stable under camera motion; or none. Eye catchlights and hair highlights are separate small emission shapes made at the character stage.
- Shadow terminator offsets on objects, for cast-shadow artefacts on low-poly smooth meshes: `Object.shadow_terminator_geometry_offset`, `shadow_terminator_shading_offset`, `shadow_terminator_normal_offset` [V].

## 2. Normal editing for clean shadows
Problem: raw topology normals give lumpy, noisy terminators (cheek, nose, folds) that show the 3D structure and boil under motion. Studios and indie toon workflows replace them with simplified normals.
- 5.2 has no Auto Smooth checkbox; use `bpy.ops.object.shade_smooth_by_angle`, `shade_flat`, and custom split normals [V ops: `mesh.set_normals_from_faces`, `mesh.smooth_normals`, `mesh.average_normals`, `mesh.normals_tools`, `mesh.customdata_custom_splitnormals_add/clear`, `mesh.point_normals`, `mesh.set_sharpness_by_angle`, `mesh.mark_sharp`].
- Proxy normals: transfer face-corner normals from a simple proxy (sphere for the head, cylinder for the torso) with `DATA_TRANSFER` modifier (custom normals, nearest/projected mapping) [V modifier exists; settings M]. Cylinder-like torso normals slow the terminator's slide across the body in motion [S: 80.lv article] but cost detail; blend by vertex group, keep full normals where detail matters [S].
- `NORMAL_EDIT` modifier [V props: mode, target, offset, mix_mode, mix_factor, mix_limit, use_direction_parallel, vertex_group] for directional/radial/target-object normals (e.g. head normals radiating from a centre object; "point at target").
- `WEIGHTED_NORMAL` modifier [V props: weight, mode, thresh, keep_sharp, use_face_influence] after a Bevel: planar faces keep flat shading with soft bevel highlights.
- Face shading: normals toward a head-sphere, nose pointing forward, give clean cheek/nose shadows; keep the face mostly lit and move face shadows with a controlled light vector/threshold rather than raw N.L [S: sphereizing workflow, Arc System Works talk summary; method specifics from the BNPR page].
- Do the normal work on a copy/proxy chain so the animation mesh keeps deformation; apply normals AFTER deformation in the modifier stack or transfer from a deformed proxy each frame.
Check: terminator quality = on a rotating-light test, boundary length per lit area and the number of disconnected shadow islands per face region should be low and change smoothly with light angle (section 11).

## 3. Stylised modelling (style layer 1)
- Exaggerate in the mesh, not in a shader: proportion scales (head, eyes, hands, limbs) as parameters on the builder; keep ratios in `character.json`.
- Few, large, clean forms: no detail smaller than 2x the minimum line width at the intended shot scale; if it cannot carry a line or a shade step, delete it.
- Topology: loops follow form for deformation; quads and even spacing; no thin slivers, no coplanar overlapping faces (they break Line Art/Freestyle and the terminator); non-manifold/inconsistent normals = fail.
- Softness: `BEVEL` modifier width 0.5-2% of object size, 2-3 segments, `harden normals`/Weighted Normal for soft planar edges that catch a hard highlight [H]. `SUBSURF` level <= 2 for round forms; `DECIMATE`/`REMESH` for simplification; `SMOOTH`/`CORRECTIVE_SMOOTH`/`LAPLACIANSMOOTH` modifiers [V exist] to remove lumps. Prefer exact math shapes (spheres, capsules, lofted curves) to sculpt noise.
- Silhouette priority: model for the silhouette from the camera angles that matter; check by black-fill render (`art-fundamentals.md` §1).
- Keep a "style scale" in the builder: one global exaggeration dial and one global simplification dial, so a style change does not require re-modelling.
Checks: min feature size vs line width; poly count budget per asset; non-manifold edges = 0; flipped normals = 0; loose geometry = 0; bevel widths within range.

## 4. Lighting for stylised films (style layer 6)
- Roles: key (defines form + terminator + colour), fill (lifts shadows; in cel it mainly sets the shadow value/colour), rim/back (separates from background), bounce/ambient (colour of the world in shadows).
- Photographic ratios count stops: 2:1 = 1 stop, 4:1 = 2, 8:1 = 3 [S: Wikipedia lighting ratio; B&H]. Starting points for a toon rig [H]: soft/happy 2:1, default 3-4:1, dramatic 8:1. Rim:key about 1:2 for a subtle edge, up to 1:1 for strong separation [S: a photography source].
- In a stepped ramp the ratio mostly decides WHERE the terminator falls and how dark the shadow colour is, so convert the ratio into palette numbers: with the ratio defined as (key+fill):fill, shadow value = lit value / ratio in linear light (2:1 = one stop darker), then snap to the palette's shadow entry [H].
- Directions (screen-relative, camera at 0 deg) [C/H]: key 30-60 deg off axis and 30-50 deg elevated for readable face modelling; rim 120-160 deg behind, opposite side; light from the camera axis flattens (use for flat/graphic styles only); under-light for menace.
- Colour keys: key/fill hue separation 30-60 deg in OKLCH for a warm-cool pair; `Light.use_temperature` + `Light.temperature` exist [V] for kelvin input; neutral world ambient muddies palettes: tint it toward the shadow colour.
- Motivated light: every light has a source implied by the scene (time of day, weather, lamp); lighting follows the mood: soft/diffused = calm, hard/deep = tension [S: CGWire light and emotion]. Keep key direction consistent across a sequence's cuts.
- Light types [V]: POINT, SUN, SPOT, AREA. For crisp cartoon shadows prefer SUN with small `angle` (0.5-2 deg) and AREA/SPOT with small size; soft storybook: sun angle 5-15 deg [H]. `Light.use_shadow`, `specular_factor`, `diffuse_factor` exist [V].
- Per-character lights via light linking (`Object.light_linking` [V]): rim/key on one character without touching others; a per-character light rig is a known technique in stylised fighting-game art [S: report of the Arc System Works talk].
- EEVEE shadow quality knobs [V]: `scene.eevee.use_shadows`, `shadow_ray_count`, `shadow_step_count`, `shadow_resolution_scale`, `light_threshold`, `taa_render_samples`, `use_raytracing`, `use_fast_gi`. Cartoon renders want shadows ON, GI mostly OFF/low (ambient from world) to keep palette predictable [H].
Checks: measured lit/shadow area ratio per shot within the style's band; no light clipped (pixels > 0.98 L in lit band < 1%); key direction vector equal across a sequence; shadow colour passes the `art-fundamentals.md` §5 shadow rule.

## 5. Lines in 3D (style layer 2) — methods
| Method | Blender | Strengths | Weaknesses |
|---|---|---|---|
| Freestyle | `scene.render.use_freestyle`, `ViewLayer.freestyle_settings` (`crease_angle`, `use_view_map_cache`, `as_render_pass`, `linesets`) [V]; `FreestyleLineSet.select_silhouette/crease/contour/external_contour/material_boundary/edge_mark/border/ridge_valley/suggestive_contour` [V]; line style thickness/colour/alpha/geometry modifiers (DistanceFromCamera, AlongStroke, Calligraphy, Curvature_3D, Tangent, Noise...) [V]; chaining, `thickness_position` [V] | rich per-style control, selectable by collection/visibility | raster overlay at render; slow on dense scenes; flicker on chain changes |
| Line Art modifier on a Grease Pencil object | `GreasePencilLineartModifier` [V] (see below) + GP modifiers Thickness (`GreasePencilThickModifierData`), Simplify, Smooth, Noise, Subdivide, Outline [V] | geometry-based strokes, bakeable (`object.lineart_bake_strokes` [V]), per-collection, good control | needs chaining tuning; thickness is relative to object/camera scale |
| Inverted hull | `SOLIDIFY` modifier with flipped normals, offset +/-1, outline material slot, `Material.use_backface_culling` [M] | cheap, very stable in time, thickness via vertex group | mostly silhouette (+ hard normal splits); world-space width unless scaled by camera distance (GN) |
| Compositor lines | edge-detect depth/normal/object-index passes: `CompositorNodeFilter` (Sobel/Laplace), `CompositorNodeDilateErode` for thickness [V] | exact pixel widths, perfectly uniform width | no stroke semantics; needs clean ID passes |
Line Art settings [V names/defaults]: `source_type` (SCENE/COLLECTION/OBJECT), edge toggles `use_contour`, `use_loose`, `use_crease`, `use_material`, `use_edge_mark`, `use_intersection`, `use_light_contour`, `use_shadow`; `crease_threshold` default 2.443 rad (140 deg); `chaining_image_threshold` 0.001 (range 0-0.3); `split_angle` 0; `smooth_tolerance` 0; `radius` 0.0025; `opacity` 1; `level_start`/`level_end` occlusion levels (0 = visible lines) with `use_multiple_levels`; `use_edge_overlap`, `use_object_instances`, `use_geometry_space_chain`, `use_loose_edge_chain`, `use_detail_preserve`, `stroke_depth_offset` 0.05; `use_crease_on_smooth`/`use_crease_on_sharp`; `silhouette_filtering` NONE/GROUP/INDIVIDUAL; `shadow_region_filtering`. Per object: `Object.lineart` (`usage`, `use_crease_override`, `crease_threshold`, `intersection_priority`); per material: `Material.lineart` mask + `line_priority` [V].
Line weight rules in 3D
- Weight by role: silhouette/contour thickest; material borders and creases ~0.5-0.7x; intersections/detail 0.3-0.5x [H] (matches the 1.5-3:1 outer:inner target in `art-fundamentals.md` §3). Implement as separate Line Art/Freestyle sets with their own radius/thickness, not one set with post-hoc scaling.
- Screen vs world width: pick per style. Screen-constant width (pen) needs width = k x camera distance (GN/driver) or the compositor method; world-constant width gives natural perspective. Record the choice in style.json.
- Measure real px width of a test render rather than trusting the unit: render the line-only layer, take the median of the distance transform x 2; calibrate `radius` once per resolution.
- Colour: line colour from palette role (darkened local colour or black) via material `line_color` [V] or line style colour.
- Hand-made feel: GP `Noise` modifier [V] factor small (<= 1-2 px displacement) and held at 12 fps if "on twos"; never random per frame at 24 fps unless boil is the style.
- Anti-junk: raise `chaining_image_threshold` slightly (0.002-0.01) and use Simplify (adaptive distance) to join/clean; drop contours shorter than ~8 px [H].
- Flicker causes to avoid: dihedral angles close to `crease_threshold` on curved meshes (strokes pop on/off) -> keep smooth surfaces below the threshold with `use_crease_on_smooth` False [M]; coplanar faces; tiny details; changing occlusion levels.

## 6. Texture approaches (style layer 5)
- Painted look without images: procedural gradients (`ShaderNodeTexGradient`), noise (`ShaderNodeTexNoise`: Scale, Detail, Roughness, Distortion [V]), brick/wave patterns [V], quantised through Map Range Steps or a CONSTANT ramp to 2-3 flat levels = "stamp" texture. Keep patterns at 2-3 levels so they stay graphic.
- Object-space textures move with the object (no swimming); use for materials (fabric, bark, brick).
- Screen-space overlays (paper, grain, halftone, canvas) give the "printed/painted surface" feel but slide against moving objects ("shower-door" effect). Mitigation [M/H]: keep overlay contrast low (+/-3-6% L), fine grain (<= 2 px) updated per frame is acceptable; coarse paper held per shot or per hold-pair; or project it in object space (UV/Generated coords) for coarse patterns; the temporal-coherence literature frames this as a trade-off between flatness and motion coherence [S].
- Halftone: threshold of a rotated (45 deg) dot grid vs luminance, applied in screen space after grading; dot pitch >= 4 px at 1080p to survive encoding [H].
- Assets: keep only licence-clean textures; flatten (e.g. remap to palette) when they fight the style.

## 7. Temporal stability (every layer)
Known causes [S: temporal-coherence survey; 80.lv]: terminator sliding when light/camera move independently; stroke chaining pops; silhouettes lack stable correspondences between frames; screen-space textures; random seeds changing per frame; adaptive filters (Kuwahara) whose output depends on content.
Rules
- Fixed seeds: no per-frame random seed in sampling/noise unless the style intends boil; EEVEE `taa_render_samples` high enough for stable edges (start 32-64) [H].
- Normals: smooth/simplified normals (section 2) slow terminator motion; limit light movement per frame.
- Lines: tune chaining once on the motion strip; prefer inverted hull for tiny props that flicker under Line Art.
- Kuwahara: `CompositorNodeKuwahara` inputs [V]: Image, Size, Type (classic/anisotropic), Uniformity, Sharpness, Eccentricity, High Precision. Keep Size constant per shot (varying it boils); start Size 2-6 px at 1080p, anisotropic for brush-like strokes; run it BEFORE compositing the line layer so lines stay crisp [H].
- "On twos": hold animation curves with constant interpolation or render every 2nd frame and duplicate; also update procedural noise/jitter on the same cadence so they do not run at a different rate than the animation [H].
- Anti-aliasing: `CompositorNodeAntiAliasing` (SMAA; inputs Threshold, Contrast Limit, Corner Rounding) [V] for hard-edged flat layers; `CompositorNodeBilateralblur` [V] for flattening colour noise without blurring edges; `CompositorNodePixelate` [V] for pixel looks.
Checks: static-camera static-scene test must produce frames with max pixel diff 0 between frame 1 and frame 2; moving-camera test: per-frame mean abs difference of the line layer in static regions < 1% [H]; line-pixel count variance per object over a 24-frame strip < 10% [H]; terminator wobble: shadow-boundary pixel count change per frame < 5% with slow light motion [H].

## 8. Compositing and post (style layer 8)
- 5.x compositor uses a node group assigned to `scene.compositing_node_group` [V]; `scene.use_nodes` is deprecated and slated for removal in 6.0 [V warning]. Build the tree in a `CompositorNodeTree` data-block.
- Verified nodes [V]: Glare (inputs Type, Quality, Threshold, Smoothness, Strength, Size...), Kuwahara, Bilateral Blur, Despeckle, Filter, Anti-Aliasing, Dilate/Erode, Color Balance (Lift/Gamma/Gain, Slope/Offset/Power, Temperature/Tint), RGB Curves, Hue Correct, Lens Distortion (Distortion, Dispersion), Pixelate. A node type named `CompositorNodeVignette` does NOT exist in 5.2.1: build a vignette with Ellipse Mask + Blur + Mix.
- Order that works [H]: render passes -> flatten/denoise colour -> Kuwahara (optional) -> composite lines over colour -> grade (curves, split tone via Color Balance) -> bloom (Glare, threshold high) -> paper/grain -> vignette -> output. Grain and paper last so they are not painted over.
- Grading rules: grade by sequence key from the colour script; change grade strength, not method, between sequences; keep black level >= L 0.05 and white <= 0.97 unless stylistic (lets the encoder keep detail) [H].

## 9. Colour management trap
Default view transform in 5.2.1 is AgX [V]. AgX compresses highlights and shifts/desaturates hues, so palette HEX values will NOT come out as authored. For palette-faithful flat styles set `scene.view_settings.view_transform = 'Standard'`, look 'None', exposure 0, and verify by rendering a swatch and sampling pixels (target dE_OK < 0.02 from the HEX). In my headless introspection the RNA enum listing for `view_transform` showed only 'NONE' (the OCIO config enumeration was not available), so assign the string and read it back instead of listing items [V].

## 10. Style layer -> Blender map
Form: builder dials, Bevel/Weighted Normal/Decimate. Line: Line Art / Freestyle / Solidify / compositor edges. Shading: Diffuse -> Shader to RGB -> Color Ramp/Map Range, Layer Weight rim, normals via Data Transfer/Normal Edit. Colour: palette roles + Mix nodes + Color Balance/Curves. Materials/texture: procedural nodes quantised; screen overlays in compositor. Light: Sun/Area + light linking + world colour. Space: world/mist -> haze colour, Depth of Field via camera (`bokeh_*` settings [V]), background treatment via material set override. Post: compositor chain above.

## 11. Checks an agent can run
1. Swatch test: palette entries render within dE_OK 0.02 (colour management).
2. Ramp test: render a sphere under a rotating light (0-180 deg, 10 deg steps); lit-area fraction vs angle must be monotone and smooth; step count in the sphere's L histogram == style steps (+/-0).
3. Line width calibration: line-only render at 3 distances; median px widths follow the style (constant or scaled by k/d).
4. Static idempotence: two consecutive frames, static scene: diff == 0.
5. Motion strip: line px count variance, terminator wobble, texture swim (cross-correlation of overlay vs object motion) within bounds.
6. Normal check: no inverted/NaN custom normals; shadow islands per face region <= style limit.
7. Mesh hygiene: non-manifold = 0, loose = 0, feature size >= 2x line width.
8. Light check: key direction constant across a sequence; no clipped lit band; ratio inside the style band.
9. Post order check: graph contains lines-after-Kuwahara and grain-last; no unlinked sockets; `scene.compositing_node_group` set.

## Sources
- Local Blender 5.2.1 LTS introspection with bpy (node, modifier, property names/defaults) [V].
- Temporal coherence survey (Benard, Bousseau, Thollot): https://diglib.eg.org/handle/10.1111/v30i8pp2367-2386 [snippet]; Kalnins et al. silhouettes: https://gfx.cs.princeton.edu/pubs/Kalnins_2003_CSS/kalnins2003css.pdf [snippet]
- Making 3D cel shading stay consistent (80.lv): https://80.lv/articles/making-3d-cel-shading-move-more-naturally-stay-consistent [read]
- Normal sphereizing for toon shading (BNPR): https://bnpr.gitbook.io/bnpr/shaders/toon-shading-nbpr-abnormal-normal-sphering [read]
- Blender Studio cartoon character shading / toon workflow [snippets, pages 403]: https://studio.blender.org/blog/cartoon-character-shading-with-geometry-nodes , https://studio.blender.org/training/toon-character-workflow/
- Arc System Works GDC 2015 art-style talk (handout PDF unreachable; only press summaries read): https://www.ggxrd.com/Motomura_Junya_GuiltyGearXrd.pdf , https://gdcvault.com/play/1022031/GuiltyGearXrd-s-Art-Style-The
- Blender Line Art manual (403 to fetcher; snippet summary of crease priority, chaining, levels): https://docs.blender.org/manual/en/dev/grease_pencil/modifiers/generate/line_art.html
- Lighting ratios: https://Www.wikipedia.org/wiki/Lighting_ratio , https://www.bhphotovideo.com/find/Product_Resources/lighting6.jsp [snippets]
- Light and emotion in animation: https://blog.cg-wire.com/how-light-shapes-emotion-in-animation/ [read]
