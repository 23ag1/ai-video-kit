# tres-relief

Plaster bas-relief panels (background of сайт, shown under the cursor). Brief: `ref/BRIEF-relief.md`.

## Stack
- Blender 5.2.1 headless (`/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P script.py -- args`), Cycles on Metal.
- Python inside Blender (bpy, bmesh, numpy). `cwebp` (Homebrew) for webp, `ffmpeg` for contact sheets.
- No system PIL: image maths runs inside Blender python.

## Pipeline
1. `src/build_scene.py OUT.blend` — imports models from `models/`, crops/cleans/remeshes them, squashes them into relief depth (`importer.to_relief`), adds procedural branches (`relief_lib.stem`), saves the scene. `OWL=a|b|c` picks the owl pose.
2. `src/bake.py` (run on the .blend) — `--out DIR [--samples 256] [--levels 0,1,2,3,4,5] [--scale 0.5] [--noheight]`. Renders levels at relief height ×0/.2/.4/.6/.8/1 with one fixed tone curve (wall 0.55, −60/+25 of 255) and height.png.
3. `src/pack.py` (`blender -b -P src/pack.py -- DIR NAME`) — relief-NAME-a/-b.webp (levels 0-2 / 3-5 in RGB, q90) + preview.png.

## Layout
- Scene 16×12 units = 2048×1536 px, wall at z=0, relief to +Z, ortho camera from +Z.
- Collection RELIEF parented to empty RELIEF_ROOT (levels scale its z).
- `work/` — test renders and boards; `out/<name>/` — delivery set; `models/` — downloaded assets with license.txt.

## Gotchas
- Per-object `hide_render` is ignored for objects with modifiers on the first render: hide the RELIEF collection instead.
- glTF custom normals go stale after squashing: removed in `importer.join_world`.
- Thin petals vanish in voxel remesh: `clean(thicken=...)` solidifies first.
- Crops leave crumbs: `keep_largest(min_share=0.12)` after decimate.

## QA checklist (owner's remarks, check every tile at full size before showing)
- No straight cuts (plinth crops, stumps, trunk feet, stem caps), no torn erase edges, slivers, scan seams.
- Everything attached (no floating earth/branches); stem ends taper into twig or leaf.
- Animal whole, natural on branch/earth, no plinth or "stick" remnants, centred by visual mass, ~30–35 % width.
- Vignette with margins (sides 6–8 %, top/bottom 4–6 %), empty corners, own scheme per tile, no holes in the oval,
  middle denser than sides, earth reads as a hill not a log.
- Three tiers (animal, 2–4 big forms, 20–45 details), carved leaves not blobs, bark not sausages, faint background.
- Oak/laurel/olive only, insects ok, no flowers. Fix one thing → re-check the whole list (owner: "сделал лучше — испортил").

## Dev Notes
- **Models**: Sketchfab, CC0/CC BY only (see `models/*/license.txt`, credits in the delivery's credits.txt).
  Download: open `https://sketchfab.com/i/archives/latest?archiveType=gltf&model=<UID>` in a signed-in
  browser, take the signed S3 URL (expires in ~5 min), curl + unzip.
- **Delivery**: `<сервер>:<сервер>/tres-models/panels/<name>/` over <доставка на сервер>/<доставка на сервер>.
- Panel "owl" (2026-12-09): owl_sculpt (Horizon, CC BY), oak_leaf (BrageU, CC BY), peony (AaronABC, CC BY),
  magnolia denudata / kobus (ffish.asia, CC0).
- Emblem series (2026-12-09, «книга эмблем»: сова, лев, орёл, журавль, голубь, собака; только дуб/лавр/олива,
  без цветов): eagle_jf (jerryfisher), lion_barye (Rigsters), laurel_wreath (hueminers),
  tree_driftwood (iGauravRajput), heron (Pigcraft), dove_fly (Arribada Club), dog_roman (artfletch) — all CC BY;
  dove_white (darwinmuseum.ru, CC0). Scenes: `SCENE=<name>` loads `src/scene_<name>.py`.
  `src/foliage.py` puts oak leaves/acorns on twig ends automatically (`boughs`, `leaves`, `avoid` boxes).
  Insects (ffish.asia, CC0): moth_adult (silk moth, owl), bee (bumblebee, lion), butterfly
  (swallowtail, dog). Thin scans need `cut=0.08, clean=0.0008, smooth=1` and no `largest`,
  otherwise wings are sunk into the wall or lost in remesh. Lion/dog stand on `relief_lib.mound`
  (earth patch) instead of their cut-off plinths. Gaps are filled by hand, not automatically.
  Proportions match the IG wall: animal ≈ 30–35% of tile width, leaf ≈ 6–8%.
- **Column v3 (2026-12-09)**: `src/column.py OUT.blend [--only a,b]` builds all six vignettes in one column
  (eagle, owl, lion, crane, dove, dog; tile i centred at y=-12·i, dog/eagle wrap copies);
  `bake.py --tile i` shifts the camera by one tile. Each scene is `src/vig_<name>.py` (PARTS + extras),
  helpers in `src/vig_common.py`: `grow` (bough with twigs, every twig ends in a leaf), `earth` (gaussian
  bumps, fades into the wall — one long mound reads as a log), `big_leaf`, `acorn_cluster`, `roots`,
  `background` (faint vines, z×0.4). Hide crop lines behind a bough/leaves/ground; sink stem starts
  below z=0 so they grow out of the wall. New model in use: laurel_bay (Tijerín Art Studio, CC BY, dog).
  Delivery: `out-v3/<n>-v3` → server `panels/<n>-v3` (no scene.blend on the server).
  The site does not read the masters: сессия сайта repacks them into its own `assets/relief/` format,
  so after replacing files always message сессия сайта what changed. No cache reset needed.
  v3.1 (2026-12-09): paw/rim fixes for eagle, lion, crane, dog; old v3 in `panels/_bak-v3-20261209`.
  `crop_keep` (build_scene.crop) keeps a paw that stands lower than the plinth cut.
- **v4 (2026-12-10)**, same six scenes (owner: «6 сцен норм»): key light 47° up, 9° penumbra, fill 0.4
  (`SUN_EL/SUN_DEG/FILL_E` env overrides; v3 was 36/28/0.3) — shorter, crisper cast shadows.
  2-3 more big oak leaves per scene grown off existing boughs, crane wreath 10.1, dove olive leaves +15 %.
  `src/density.py` prints oval coverage per tile from height.png (v3.1 → v4: 52/45/50/27/37/49 →
  57/50/54/32/42/50 %). Delivery `out-v4/<n>-v4` → server `panels/<n>-v4`.
  v4.1: oak_leaf scan has doubled surfaces (render as fine scratches) → `OAK_LEAF` gets voxel
  clean 0.003/smooth 8/thicken 0.01. `src/ripple.py` measures fine ripple in a render.
  Delivery `out-v4b/<n>-v4` → server `panels/<n>-v4.1` (the `-v4` folders there have the scratches).
  v4.2: leaf voxel 0.0018/smooth 3/thicken 0.005 (crisper rims); lion `islands=0.12` drops the
  serpent bit cut loose by the wall clip; `big_leaf(stalk=False)` cuts the stalk of a leaf lying on the ground.
  Delivery `out-v4c/<n>-v4` → server `panels/<n>-v4.2`.
