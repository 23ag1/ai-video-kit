---
name: cartoon-style
description: Define, build and compare VISUAL STYLES for the owner's code-only cartoon pipeline (Blender headless, no generative models). Use when the owner asks to create a new style, change how the film "is drawn", compare styles, or tune a style's look (shapes, line, shading, colour, materials, light, background, post). Stage 1 of the pipeline; characters, motion and scenes are later stages and NOT part of this skill.
---

# Cartoon style system

The pipeline makes cartoon shorts fully by code in Blender 5.2 (headless). This skill owns ONE question:
**how is the film drawn.** A style is a complete, explicit description of the look, applied by code to any
scene. Different styles differ in the whole "drawing", not in one effect.

Hard rules:
- No generative models of any kind (no image, video, texture or 3D generation).
- Assets only CC0 / CC-BY / licences that allow commercial use; credit in `CREDITS.txt`.
- Never copy a specific existing film/show/studio look. A reference may set a quality bar, never a recipe.
- The owner does not touch tools. Everything runs from code; the owner only looks at sheets.

## Where things live
- Skill: `~/.claude/skills/cartoon-style/`
  - `schema/style.schema.json` — every knob a style may set (the contract).
  - `styles/<name>/style.json` — one style = one file. `styles/<name>/NOTES.md` — intent, decisions, scores.
  - `bench/` — the style test bench (Blender scripts): standard scene + renderer + sheet maker.
- Renders: `~/Desktop/cartoon-pipeline/styles/<name>/` (stills, sheets). Never inside the skill folder.

## The style model: 8 layers
A style sets all eight. Anything left out falls back to `styles/_neutral/style.json`.
1. **Form** — how shapes are stylised: proportion scales (head, eyes, hands, limbs), edge softness,
   simplification level (smoothing / decimation / bevel), silhouette exaggeration.
2. **Line** — none, outer silhouette only, or full (silhouette + creases + material borders + contours);
   width near/far, inner/outer ratio, taper, pressure source (shadow side / curvature / constant),
   colour, jitter (spatial, temporal), method (Freestyle, Line Art, inverted hull, 2D stroke pass).
3. **Shading** — model (flat, N-step cel, smooth toon, painterly, physically based), number of steps,
   step softness, shadow hue shift, rim light, specular style (none / hard spot / soft).
4. **Colour** — palette (HEX list) and how materials map onto it (keep, snap to palette, remap by role),
   saturation, value range, shadow colour rule, colour of light.
5. **Materials & texture** — keep asset textures / flatten / blend; surface texture overlays
   (paper, canvas, halftone, hatching, grain) in screen space or object space.
6. **Light** — rig preset (key/fill/rim angles and ratios), cast shadows on/off and softness, ambient,
   time-of-day presets.
7. **Space & background** — sky model, haze/fog colour and distance, depth of field, background
   treatment (same as foreground / simplified / painted-flat), ground treatment.
8. **Post** — grade (curves, split-tone), bloom, painterly filter (Kuwahara etc.), edge darkening,
   paper grain, vignette, chromatic/print effects, frame rate feel (on 1s / on 2s).

## Making a new style (the loop)
1. **Intent** (NOTES.md): one paragraph — mood, audience, what makes it recognisable in one frame,
   3–5 "must" traits and 3 "never" traits. No references to existing titles.
2. **Spec**: write `style.json` against the schema. Fill every layer deliberately.
3. **Bench**: render the standard bench scene → `sheet.jpg` (wide shot, medium, close-up head,
   props/background detail, a 3-frame motion strip to check line/shadow stability).
4. **Look & name**: compare the sheet with the intent. Name differences by layer, with numbers where
   possible (line px, shadow value, saturation). Ask: is the problem in the model of the layer or in a value?
   Fix the model, not by stacking patches.
5. **Iterate** ≤3 rounds, then show the owner the sheet. Record scores in NOTES.md per layer (1–10)
   and the taste check: pleasant and recognisable even as a 200 px thumbnail.
6. **Compare**: `bench/compare.py a b c` puts styles side by side on the same scene.

## Taste rules (apply to every style)
- One clear idea per style. Every layer serves it; contradicting layers kill the look.
- Readability first: silhouette and face read at thumbnail size.
- No junk: stray lines, noise that does not mean anything, lumpy forms.
- Stable in time: lines and shadows must not boil unless the style intends it, and then on purpose.
- Dose changes: "more X" is a measured step, never the extreme.

## Hand-off to later stages
A finished style exports `apply_style(scene, style_json)` behaviour through the bench renderer;
character, motion and scene stages call it and never re-implement the look.

```python
sys.path.insert(0, "~/.claude/skills/cartoon-style/bench")
import apply_style as A
S = A.apply_style(scene, "warm-ink")      # name | path | dict (merged over _neutral, validated by schema) | None
A.update_camera(scene)                     # after scene.camera changes (only needed for inverted_hull)
f = A.frame_for(scene, frame)              # honours post.frame_hold
```
Idempotent: re-applying restores the originals first (materials keep their asset originals in `bpy.data`, `obj["cs_orig"]`).
Roles are read from `obj["cs_role"]` (skin hair cloth shoe eye brow lash prop ground; the focus subject = `subject`), with name heuristics as fallback;
props get sub-roles foliage / wood / stone from their base colour. Needs EEVEE (`BLENDER_EEVEE`, Shader-to-RGB) and Blender 5.x (node-group compositor).

## Bench: how to run (all headless, Blender 5.2, ~4 s per style)
```
B=/Applications/Blender.app/Contents/MacOS/Blender; cd ~/.claude/skills/cartoon-style/bench
$B -b -P scene.py                                   # (re)build the cached bench scene -> ~/Desktop/cartoon-pipeline/bench_scene.blend
$B -b -P render_bench.py -- warm-ink [--samples 24] [--res 960] [--shots wide,head] [--tag x] [--set line.width_px=8]
$B -b -P compare.py -- warm-ink soft-clay graphic-flat [--shots wide,medium,head,prop,strip3]
$B -b -P swatch_test.py -- "#E8452C"                # colour-management check (Standard view transform keeps HEX exact)
$B -b -P selftest.py                                # idempotence + re-apply residue test (must print PASS)
python3 schema/gen.py                               # regenerate schema + _neutral/style.json from the knob table (edit the table, not the JSON)
```
Outputs: `~/Desktop/cartoon-pipeline/styles/<name>/{wide,medium,head,prop,strip1-3}.png`, `sheet.jpg`, `style_used.json`; `styles/compare.jpg`.
Files: `cs_util` (colour, merge, validate), `cs_materials` (layers 3-5 + haze), `cs_line` (layer 2), `cs_post` (layer 8), `apply_style` (form, light, space, glue),
`cs_sheet` (numpy contact sheets with a built-in bitmap font; no PIL). Bench props: CC0 Quaternius (`bench/assets/CREDITS.txt`); human: MPFB with native skin/eye/hair materials.

## Implementation status (what is real, what is TODO)
Verified by rendering: form (head/neck/hand/arm/leg bone scales, smooth/flat, soften, weld+decimate+bevel+subdivide), line = freestyle (outer/full, px width, taper,
distance, wobble), shading cel / smooth_toon / flat modulating the asset albedo, palette snap / role remap / `palette_pair` strict shadows (graphic-flat: 97 % of pixels
within 0.03 of the 5 inks), colour ops, albedo keep/flatten/blend, paper/grain overlay, sun rig presets three_point and soft_wrap, shadows, gradient/flat sky, haze (in
material, by camera distance), DOF, painted_flat/simplified background, post: Kuwahara, grain+blotch, vignette, split-tone, saturation, bloom, chromatic, Standard view transform.

Implemented but NOT yet verified visually: line.pressure curvature/shadow_side, shading rim and specular, overlay canvas/halftone/hatch, bump relief (visible effect is weak),
light presets flat_front/top_noon/golden_hour/overcast and time_of_day, nishita sky (set to strength 0.35), post.posterize, frame_hold beyond `frame_for`.

TODO (keys kept in the schema): `form.silhouette_exaggeration`, `form.torso_thickness`; `line.method` = `line_art`, `stroke_2d` (fall back to freestyle), `inverted_hull`
(EXPERIMENTAL: the shell renders but gives no reliable silhouette line and hair cards cannot take a hull), `line.jitter_temporal` (boiling); per-layer frame hold (character on 2s, camera on 1s).

Known system weaknesses (be honest with the owner):
- Eyes: MPFB's realistic eyes survive only as a flat lit grey-white patch (iris not visible) in warm-ink / soft-clay; `eye_scale` > 1.0 pokes the eyeball through the lids.
  A fresh Image Texture node on the MPFB eye atlas rendered black (only a copy of the asset's own node tree works) - cause not found. Stylised eyes belong to the Character stage.
- Hair lines are silhouette-only (card borders are junk); clothes are one mesh/texture (shirt and trousers cannot get different role colours).
- "Tactile" materials are noise only; no real roughness/normal model. Props are low-poly glTF with split vertices (Weld is applied automatically before smoothing).
- Freestyle width scales with render height (width_px is defined at 1080); at 540 px benches lines look half as thick as in the final.
- Bench evaluates stills + a 3-frame strip, not full motion: temporal stability beyond that (wobble, grain swim) is untested.

## FORM layer (layer 1) - `bench/form/` (built 07.12.2026)
Dev notes. External deps: MPFB 2.x extension (HumanService / TargetService, local assets only), Blender 5.2, numpy. No downloads, no generative models.
- `genres.py` explicit proportion rules: `storybook`, `chunky`, `graphic` (+ `realistic` = identity); targets in heads by age bucket child/adult/elder.
- `cf_core.apply_genre(human, genre)` works on any MPFB human: per-bone affine maps (axial/radial/world scale, parent-continuous) blended by each mesh's OWN vertex-group
  weights (= baked linear-blend skinning with scaled bones) + face-feature warps (eyes, nose, ears, cheeks, squared jaw). One shape key `cf_<genre>` per rig-skinned mesh,
  armature REST bones moved with the same maps (rig still poses). Bakes once per genre (~0.4 s), switching = key values + bones. Bake AFTER macros are final.
- Faces (round 2, 07.12.2026) = a clean cartoon head + two feature variants, switched per character with `base["cf_variant"] = "A"|"B"` (then `apply_genre`, `cf_face.set_emotion`):
  - `cf_head` (shared base): `sm_face` shape key (Laplacian-smoothed lips / nasolabial / socket rim; not cf_/emo_ prefixed so genre bakes sit on top), own `emo_jaw-drop` key (MPFB mouth units are NOT used: lips fell apart),
    `cf_proxy` ellipsoid (wide, tall, centred low, skinned to the head bone, baked by apply_genre) + DATA_TRANSFER custom normals (`cf_normals`, POLYINTERP_NEAREST, vertex group `cf_headn`) on skin and beard.
    Root cause of the old "dark mask over the eyes" was SELF-SHADOWING of eye-socket/nose geometry (not normals): objects flagged `cs_noselfshadow` (skin, hair, glasses) do not block key/rim light (EEVEE shadow linking in `apply_style._shadow_blockers`).
  - Variant A (sculpted, `cf_face`): MPFB-mesh cartoon eyes + 2-bar brows + lid arcs + one-arc nose + 4 flat mouth layers (lip fill, dark opening, tongue, teeth), one strip mesh each with per-emotion shape keys, shrink-wrapped + smoothed on the skin.
  - Variant B (drawn, `cf_decal` + `cf_tex.py`): decal grid ray-cast onto skin + eyeballs (frontal planar UV, baked like any member), textures per (style, character, emotion) drawn by code with tapered pressure strokes (`~/Desktop/stroke-lab/stroke_field.py`)
    and flat fills; run `cf_tex.py` with `/usr/local/bin/python3` (numpy, scipy, pillow). Eyeballs become skin-coloured fillers (`cs_noline`).
  - `cs_materials`: per-object override `obj["cs_ovr"]` = JSON `{colour: hex|@ink|@lip|@paper, detail, flat}` (bypasses palette snap/pairs; keeps the woman's skin, grandpa's hair/beard grey); role `decal` = emission of a straight-alpha image. `cast.json` `colours` feed it.
  - `cf_parts.make_beard`: designed polygon (BEARD_POLY, mouth window, moustache), subdivided skin shell with steep rounded edge, boundary chain smoothed, open shell (Freestyle border = outline), role skin + grey override.
- `cast.py` + `cast.json`: grandpa / boy / woman (per-character `mod` multipliers = silhouette signature). Pipeline: `$B -b -P sheets.py -- build` (cast + `_work/cast_faces.blend` + `tex_spec.json`), `/usr/local/bin/python3 cf_tex.py _work/tex_spec.json _work/tex`,
  `$B -b -P sheets.py -- faces` (A-vs-B sheets, before/after, ~3 min both styles) -> `~/Desktop/cartoon-pipeline/form/` (`faces_A_vs_B_<style>.jpg`, `before_after_faces_<style>.jpg`, readable <=1100 px copies in `_work/view_*`). `view.py`: montage.
- Known gaps: A mouth/eyes read weaker than B (flat parts on a lumpy skin; MPFB lid slit); B mouth is small/low in 3/4 chunky and the woman's closed-eye arcs have low contrast on dark skin; glasses still cover the grandpa's eyes;
  grandpa's hair shows purple patches in warm-ink; eyelashes dropped; silhouette IoU between cast members not re-measured this round (old `checks.json` is stale).

## GENRE layer: каст в четырёх жанрах (`bench/form/cf_genre.py`, 07.12.2026)
Dev notes. **Что:** внук, дед и соседка в ОДНОЙ сцене (стена из досок, окно с небом и садом, край стола), 4 кадра на жанр 540x960: a трио по пояс, b дед 3/4 смеётся, c соседка 3/4, d внук анфас удивлён.
Жанры: `feature-3d`, `tv-2d` (новые), `warm-ink`, `soft-clay`. **Внешние зависимости:** только Blender 5.2 и системный python3 (numpy/scipy/PIL), `~/Desktop/stroke-lab/stroke_field.py` (штрихи лица), CC0 голова Blender Studio; без генеративных моделей.
**Файлы:** `cf_genre.py` (сборка сцены + рендер), `cf_genre_tex.py` (текстуры лица: режимы штриха `tapered` | `uniform` | `soft`), `cf_genre_sheet.py` (листы + числовые проверки), `run_genres.sh <style...> [--keep]`, `run_r3.sh --style <name>`;
общие модули: `cs_materials.py` + `schema/gen.py` (ключ `shading.sss_colour`, пусто = выкл).
**Как работает:** (1) `cf_cast_base.setup/build_char` строит каждого героя, затем он переименовывается и сдвигается в свой слот; (2) геометрия глаз -> `cf_genre_tex.py` рисует лицо режимом стиля;
(3) цвета кожи/волос/одежды задаются `cs_ovr` (цвета героев не зависят от палитры стиля), всё затенение, линия, свет, пост — от `apply_style`; лицо = текстура поверх материала стиля (декаль в объектных координатах головы), глаза = `eye_mat`, перекрашенный стилем;
(4) стиль управляет формой только через `form.eye_scale` (множитель к кастовому), остальные `form`-ключи для каста сбрасываются (иначе портится текстура лица).
Вывод: `~/Desktop/cartoon-pipeline/styles/<style>/{frames,cast_sheet_1100.jpg}`, `genres_compare_1100.jpg`, `genres_thumbs_200.jpg`, `checks_genres.json`.
**Не сделано / слабо:** `post.frame_hold 2` у tv-2d не проверено на сериях; `post.edge_darkening` реализован (круг 2, см. ниже), но пигмент не гранулируется и нет мокрого края внутри теней; тени от голов на стену идут через невидимый эллипсоид-прокси, при близкой стене слабые; торсы каста обрезаны на поясе (скрыты столом).

Dev notes, круг 2 (материал и свет жанров). **Что:** новые ключи схемы (все по умолчанию выкл, старые стили пиксель-в-пиксель те же: tv-2d, graphic-flat, selftest PASS).
`light.ao_strength / ao_distance_m / ao_bg_distance_m` (AO-узел EEVEE, подкраска цветом тени, не серым; фигуры «стоят» на стене и столе); `shading.sss_roles` (какие роли берут `sss_colour`) и `shading.sss_hue_shift_deg`
(тень кожи уходит в красный на N градусов, вес 1 для светлой кожи, 0.2 для тёмной; верхние ступени рампы больше не красятся: вес тёмного (1-t)^2);
`materials.bump_lump / bump_lump_scale / bump_print / bump_print_cm` (лепка в объектном пространстве: крупные мягкие бугры + редкие вороной-ямки «отпечатки», высота в метрах в Bump-узле);
`materials.wash_unevenness / wash_scale` (акварель: плотность пигмента меняется низкой частотой, бледнее = бумага просвечивает); `post.edge_darkening / edge_width_px` (композитор: |img - blur| -> маска краёв -> img^2 по краю, до зерна).
**Внешние зависимости:** нет (Blender 5.2). **Файлы:** `bench/cs_materials.py` (`_bump_normal`, `_ao_factor`, wash, sss), `bench/cs_post.py` (`edge_darkening`), `schema/gen.py` (+ `style.schema.json`, `_neutral`), `styles/{feature-3d,warm-ink,soft-clay}/style.json`.
**Как работает:** материал остаётся Emission(ShaderToRGB(Diffuse)); AO множит цвет на цвет тени перед rim/spec; bump идёт в нормаль Diffuse, ступени рампы квантуют её (для клея 5 ступеней, иначе ямки читаются пятнами); край-пигмент считается по финальной картинке композитора.
**Ограничения:** AO экранный (виден только то, что в кадре); солнечные лампы без спада (лампа студии = малый угол источника + виньетка, не настоящий спад); ключ `sss_hue_shift_deg` подмешивает красный и в светлую зону (оттенок света кожи 16-20 против 23 у tv-2d).

## References
Read on demand (rules + numeric checks + sources; picture-making stages only):
- `references/pipelines.md` — when planning stages, gates, statuses, manifests or choosing pipeline tools (Kitsu, USD, AYON...).
- `references/art-fundamentals.md` — when judging or designing shape, line, value, colour, composition, simplification; measurable thresholds.
- `references/3d-stylization.md` — when implementing a layer in Blender 5.2 (node/modifier names, ramps, normals, lines, light, post, stability).
- `references/style-guides.md` — when writing or reviewing a style's `NOTES.md` (template, sheets, lint checks, originality gate).
