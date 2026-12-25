# Picture-making pipelines — what to borrow for a code-only cartoon pipeline

Read when: planning stages/handoffs, deciding what to track, choosing tools, designing review loops.
Scope (owner decision): ONLY the stages that make the picture — visual development, style guide, character design and model sheets, modelling and look-dev, rigging, layout, animation as seen on screen, lighting, rendering, compositing and grading. Story, script, voice, sound and editing are out of scope; the pipeline receives a shot list (duration + camera intent) from outside.
Tags: [S] from a cited source · [V] verified locally in Blender 5.2.1 · [M] from memory, verify before relying · [H] heuristic, calibrate on the bench.

## 1. The shape of a studio picture pipeline
Order of dependency (each arrow is a gate): visual development -> style guide -> character design/model sheets -> modelling + look-dev -> rigging -> layout -> animation -> lighting -> rendering -> compositing + grading.
Lessons from production write-ups [S: CGWire stages article]:
- Main character designs must be locked before downstream work; changing them later reworks everything that was built on them.
- Asset lists made too early/too thin surface missing items late. Ours: derive the asset list from the shot list before modelling.
- Scene assembly follows naming conventions so each department opens the same scene the same way.
- Every department hands off as Artist -> Lead/Director review, typically in "take 1 / take 2" rounds.
- Blocking is signed off BEFORE refinement/polish starts; a shot cannot advance without an explicit status change.
- Compositing is where colour clashes, overcut sets and size/proportion problems show up and trigger retakes upstream. Check colour early, not at the end.
- Time pressure makes teams approve weak shots anyway; machine gates (section 8) replace "approved because late".

## 2. Artefact map: studio -> code-only equivalent
| Stage | Studio artefact | Our equivalent | Owner stage |
|---|---|---|---|
| Visual development / art direction | mood paintings, shape/colour studies, colour script, lighting keys | `style.json` + `NOTES.md` intent; `colorscript.json` (per-sequence key: mean L, mean C, dominant hue, light colour); lighting-keys sheet | 1 |
| Style guide | one booklet all artists obey (model sheets, backgrounds, colour guides) [S: Wikipedia model sheet] | `NOTES.md` template + bench `sheet.jpg` (`style-guides.md`) | 1 |
| Character design + model sheets | turnaround, expression sheet, pose sheet, colour sheet, props, annotations; solves design problems before animation [S: CGWire character sheets] | `characters/<id>/sheet.jpg` + `character.json` (proportions, palette roles, silhouette tests) | 2 |
| Modelling + look-dev | asset + materials + shading/line set up to the style | procedural builders (Python/GN) + `apply_style(scene, style_json)` | 2 |
| Rigging | controls, deformation | armature/constraint scripts; deformation tests on extreme poses | 2-3 |
| Layout | camera, staging, framing, shot length | camera + blocking script from the shot list; composition checks (`art-fundamentals.md` §6) | 4 |
| Animation (as seen on screen) | blocking -> refine; timing/spacing | key poses, curves, on-twos hold; silhouette readability per key pose; line/shading stability in motion | 3 |
| Lighting | per-shot light from sequence key | rig presets (style layer 6) + per-shot overrides | 1/4 |
| Rendering | passes, AA, farm | headless EEVEE/Workbench image sequence, fixed seeds, resumable per frame | all |
| Compositing + grading | passes -> final image, grade | compositor node group built from style layer 8; same grade per sequence | 1/5 |
Principle: later stages call `apply_style`, never re-implement the look. A needed look change goes back to stage 1 as a new style version; dependants become `stale`.

## 3. Gates and statuses
- Status values: `draft -> checked -> shown -> approved -> locked`; `stale` when an upstream hash changed. Only forward moves, plus `stale`.
- `locked` = owner saw the sheet + machine checks passed + content hash recorded. Changing a locked item bumps its version.
- Retake cost grows downstream, so test early what breaks later: the style bench must include line at distance, the 3-frame motion strip and the 200 px thumbnail (already in SKILL.md).
- Blocking gate (animation): run silhouette/readability checks on key poses before any polish pass.

## 4. Open-source tools and what they are worth to us
| Tool | What it is | Use for us |
|---|---|---|
| **Kitsu** (CGWire) | production tracker: productions/sequences/shots, assets by type, task types (modeling, rigging, compositing...), statuses + automation, publishing, review playlists, schedules [S] | Copy the DATA MODEL (entity -> task type -> status -> versioned preview), not the server. Python client "Gazu" [M]. Hosting + one reviewer = little gain. |
| **Blender Studio pipeline** | open-movie backbone: Blender + add-ons (blender-kitsu, asset pipeline), Kitsu, Flamenco render manager, standard folder structure [S snippets; repo/docs pages returned 403] | Reference for folder layout and a "shot builder" (script assembles a shot from linked assets). Flamenco only if we need a farm. |
| **AYON / OpenPype** (Ynput) | open-source (Apache-2.0, `ayon-core`, Python), Blender among supported DCCs, server-based [S snippets] | Concepts to copy [M]: project/folder/task, published "product" + versions + representations, workfiles. Too heavy to install. |
| **Prism Pipeline** | artist-facing project/version manager; Blender among many DCCs; asset/shot lists, task status, versioned scene/cache/render media, USD + MaterialX [S]. Licence not stated on its page; paid plans exist | Not needed; same ideas as Kitsu. |
| **OpenUSD** | layered scene description: layers, prims, composition arcs (sublayers, references, payloads, variants, inherits/specializes), non-destructive overrides [S] | Idea is useful (variants = costume/style switches, per-shot overrides). For one DCC, Blender linked libraries + library overrides do the same [M]. Adopt USD only if a second DCC appears. |
| **Flamenco** | Blender-oriented render farm manager [S snippet] | Later, if render time becomes the bottleneck. |
Verdict: no tracker. Plain folders + JSON manifests + sheets + git. Revisit only if human collaborators join.

## 5. Review loops
- Studio loop: task -> version submitted -> lead review (playlist) -> retake/approved -> next department notified [S].
- Ours per item (style, character, shot): `render -> machine checks -> contact sheet -> owner look -> decision`. The owner never sees an item that failed a numeric gate.
- Cap: <=3 iterations per visual detail, then show the owner (SKILL.md).
- Never overwrite: `v001, v002...`; record `{input hashes, style hash, blender version, seed, date}` next to each output.
- Review media = contact sheets (wide/medium/close/props + motion strip), not full films.

## 6. Manifest contract (every stage writes one)
```
manifest.json: {stage, item_id, version, status, created, blender: "5.2.1",
  inputs: {style: {name, sha256}, assets: [{id, version, sha256}]},
  outputs: [{path, kind, w, h, frames}], seed, metrics: {...}, checks: {name: pass|fail}}
```
Determinism rule: same inputs + seed -> bit-identical frame (checked in section 8). Without it, review rounds mean nothing.

## 7. Rendering practice and public automated pipelines
- No mature public end-to-end cartoon pipeline without generative models was found; expect to build, not install.
- Blender headless [S: CGWire tutorials]: `blender -b file.blend -P script.py`; render an image sequence (PNG 16-bit or EXR), never straight into a video container from the script; resumable, frame-addressable, encode later.
- Pass design: render beauty + the AOVs the style needs (object index/material index, depth, normal, line layer) so compositing/grading never re-renders geometry.
- Semantic Foragecast Engine (GitHub) shows a useful skeleton only: phases with JSON handoff, YAML config, `--phase`/`--validate` flags. Its content is audio-driven 2D sprites, its V2 sprites use Stable Diffusion (not admissible here), adoption is tiny [S]. Take the structure, nothing else.
- Code-first animation prior art (2D): Manim, Motion Canvas [M] — "every frame is a pure function of time and config".
- Temporal coherence of stylised images is an open research trade-off between flatness, motion coherence and temporal continuity (Benard/Bousseau/Thollot survey) [S]; see `3d-stylization.md` §7.

## 8. Checks an agent can run
1. Manifest lint: required keys present; style sha256 in manifest == sha256 of current `style.json`, else mark `stale`.
2. Determinism: render frame N twice in separate processes; max abs pixel diff must be 0. If not, hunt the unseeded source first.
3. Gate integrity: no stage output exists whose style hash differs from a `locked` style.
4. Frame accounting: files on disk per shot == shot manifest frame range; no gaps (`ls | wc -l`, `ffprobe` on any previews).
5. Round counter: <=3 rounds per detail logged before status `shown`.
6. Cache smoke test: change one style value, re-run; only dependants re-render (hash caching works).
7. Blocking gate: silhouette test on each key pose passes (see `art-fundamentals.md` §1) before polish.
8. First lit shot of each sequence: measured mean L / mean C / dominant hue within tolerance of the colour-script key (`art-fundamentals.md` §5).
9. Pass completeness: every required AOV exists for every frame; compositor graph runs with no unlinked inputs.

## Sources
- CGWire, stages of an animation production [read]: https://blog.cg-wire.com/stages-of-an-animation-production-or-how-to-better-anticipate-problems/
- CGWire, character sheets [read]: https://blog.cg-wire.com/character-sheet-animation
- CGWire, 3D animation process; compositing [snippets]: https://blog.cg-wire.com/3d-animation-process/ , https://blog.cg-wire.com/compositing-in-animation-definition-process-challenges/
- Wikipedia, model sheet [snippet]: https://en.wikipedia.org/wiki/Model_sheet
- Kitsu [read]: https://kitsu.cg-wire.com/
- Blender Studio pipeline [snippets; pages 403]: https://studio.blender.org/blog/the-blender-studio-pipeline , https://studio.blender.org/pipeline/addons/blender_kitsu
- AYON [snippets]: https://www.cgchannel.com/2024/01/ynput-releases-ayon-1-0/ , https://github.com/ynput
- Prism Pipeline [read]: https://prism-pipeline.com/
- OpenUSD intro [read]: https://openusd.org/release/intro.html
- Semantic Foragecast Engine [read]: https://github.com/semanticintent/semantic-foragecast-engine
- Blender scripting for pipelines [snippet]: https://blog.cg-wire.com/blender-scripting-animation
- Temporal coherence survey [snippet]: https://diglib.eg.org/handle/10.1111/v30i8pp2367-2386
