# Device mockup pipeline (Blender, headless)

Renders Apple-device mockups from downloaded 3D models and emits the screen
coordinates a web page needs to overlay live content on the rendered screen.

## Stack

- Blender 5.2.1 LTS, driven headless: `blender --background --python <script> -- <args>`
- Cycles, Metal GPU, AgX view transform, transparent film
- numpy only (bundled with Blender) — no pip installs anywhere in the pipeline
- ffmpeg 9.x for encoding, system python3 for the HTML overlay generator

## Architecture

```
model (.glb)  ─┐
device spec   ─┼─> assemble_device() ─> screen basis ─> camera ─> render PNG
screenshot    ─┘                             │
                                             └─> screen_rect() ─> .screen.json ─> overlay HTML
```

The device is oriented by its **screen**, never by the object transform: a plane
is fitted through the screen mesh and the camera is aimed along that plane's
normal. Downloaded models arrive in arbitrary orientations, so this is what makes
the pipeline model-agnostic.

Screen pixel coordinates are computed **analytically** (projecting the plane's
four corners through the camera), not by pixel-scanning a green mask. The mask
render exists only to verify that result; measured agreement is ~0.2 px.

## Key files

| File | Purpose |
|---|---|
| `blender/devices.py` | Physical sizes and screen resolutions. Single source of truth. |
| `blender/mockup_kit.py` | All the machinery: import, scale, screen detection, UVs, lights, camera fitting, rect export, proxy devices. |
| `blender/build.py` | Still renders (flat ortho or angled hero). |
| `blender/animate_lid.py` | MacBook lid-opening animation as a PNG sequence. |
| `blender/orbit_phone.py` | Phone yaw swing as a PNG sequence; the device turns, not the camera, so reflections travel. |
| `blender/showcase.py` | All three devices in one three-quarter shot, one screen rect per device. |
| `blender/inspect_model.py` | Run first on any new model: lists meshes and scores screen candidates. |
| `tools/make_test_pattern.py` | Native-resolution screen test patterns. |
| `tools/verify_rect.py` | Analytic rect vs rendered mask, in pixels. |
| `tools/make_overlay.py` | `.screen.json` -> ready HTML/CSS (`matrix3d` when perspective). |
| `tools/encode.sh` | PNG sequence -> MP4 + WebM + poster. |

## Conventions

- Every Blender entry point takes its flags after a bare `--`.
- Nothing requires a 3D viewport — UV projection is computed from the plane basis
  rather than via `Project from View`, which needs a viewport and fails headless.
- Render resolutions are forced even; libx264 and VP9 reject odd dimensions.
- With no `--model`, a proxy device of the correct dimensions is generated. This
  is how the pipeline is tested without any downloaded asset.

## Constraints

- No models are in `models/` yet — everything so far was verified against proxies.
- Multi-device layout in `showcase.py` is tuned for proxy geometry; expect to move
  `--pos-*` / `--yaw-*` once real models are in.
- Screen mesh detection is a heuristic. Always confirm with `inspect_model.py`
  and `--mask` + `verify_rect.py` before trusting a new model's coordinates.
- No automated test suite; verification is the mask/rect comparison plus looking
  at renders.

## Dev Notes

**What:** headless Blender mockup renderer with screen-coordinate export.

**External deps**
- Blender 5.2.1 LTS — `/Applications/Blender.app`, run via its CLI. Note Blender
  4.4+ replaced `action.fcurves` with slotted actions; `kit.action_fcurves()`
  handles both layouts.
- ffmpeg 9.0.1 (homebrew). VP9 alpha requires `-auto-alt-ref 0`, and **Safari
  cannot play VP9 with alpha at all** — the flattened MP4 is the shippable file.
- Device models come from Sketchfab (not committed). Check each model's licence:
  NC / editorial licences rule out commercial use.

**Data flow**
1. `assemble_device()` imports or fakes the device, scales it uniformly so the
   longest bbox edge matches spec, and drops it to Z=0.
2. `find_screen()` scores meshes on planarity, area, aspect and name; `screen_basis()`
   resolves an outward normal using only geometry near the screen (using the whole
   model breaks on an open laptop, whose base sits in front of the screen plane).
3. `project_uvs()` rewrites the screen UVs from that basis, so a broken imported
   unwrap does not matter.
4. `place_camera()` + `fit_camera()` aim along the normal, then iteratively tighten
   framing against the real projection (`world_to_camera_view`).
5. `screen_rect()` projects the four corners to pixels; `quad_is_rect` tells the
   overlay generator whether a CSS rect suffices or a `matrix3d` homography is needed.


