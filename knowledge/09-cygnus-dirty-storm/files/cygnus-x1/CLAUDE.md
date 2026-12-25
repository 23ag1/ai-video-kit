# Лебедь X-1 (cygnus-x1)

A stellar black hole tearing gas off a blue supergiant, drawn only in code: a WebGL2 ray tracer that follows photons along
Schwarzschild geodesics. No generative models, no libraries. Units: rs = 1. UI text is Russian.

## Stack
- Plain ES modules plus GLSL (WebGL2, RGBA16F targets). No build step. ffmpeg for the video.
- `src/serve.py PORT OUTDIR` serves `src/` on 127.0.0.1 and saves PNGs from `POST /save?name=[&dir=<folder in project>]`.
  It refuses to overwrite an existing file (409), except under `frames_v2`.

## Data flow
1. `scene.js` (CPU): parameters `P`, star geometry, the 48-point gas-stream polyline (+8 bounding spheres), cameras -> uniforms.
2. `glsl/trace.glsl`: per pixel, per sample, integrates x'' = -1.5 h^2 x/|x|^5 (velocity Verlet, step ~ r, max 640).
   Stops at r < 1 (black) or r > 150 outward (sky). Composites front to back: stream, jets, star corona, disk plane
   crossings (`disk.glsl`), the star (`star.glsl`), then `sky.glsl` (stars blurred by the ray's deflection angle).
3. `render.js`: HDR sum (additive, tiled) -> 6-level bloom (`down`/`up.glsl`) -> `present.glsl` (ACES, grain).
4. `main.js` = stills and frames (prints `window.__qa`: dark specks, clipped %); `viewer.js` = free flight.

## Look (v3: v2 shaders, warm disk temp 4200, diskGain 2.2)
- Disk: pure emitter, alpha 0.1..0.72. Tobs = temp * Tn^1.8 * g (about 2500 K outer/receding .. 15000 K inner/approaching),
  radiance = diskGain * (Tobs/6000)^gpow (gpow 4), colour = blackbody chromaticity only (`bbChroma`, luminance 1).
- Star: small, hot, limb-darkened, granulated, corona. Stream: pale blue-white -> orange-gold, spark where it lands.
- Jets: analytic thin beams (no sampling noise); `jets=0` turns them off.

## Run
- Still: `index.html?w=1920&h=1080&spp=96&cam=hero|edge|close&save=name[&dir=01_images]` (about 5 s).
- Frames: `index.html?...&cam=hero&anim&fps=30&f0=0&f1=300&spp=32&save=f&dir=03_processed/frames_v2` (about 2.1 s/frame).
- Any `P` key in `scene.js` can be set from the URL (`ev`, `temp`, `jets`, `diskGain`, `bloom`, ...); camera: `cx cy cz tx ty tz fov`.
- Viewer: `viewer.html`: drag/arrows look, WASD fly, Q/E down/up, Shift fast, wheel speed, R reset, Space pause,
  dblclick pointer lock. `window.__viewer.stats` has fps, traceMs, firstImageMs. `?ms=` is the frame-time target.

## Conventions
- Everything that moves is periodic in LOOP = 10 s by construction (`loopMix`: two noise layers half a loop apart,
  cross-faded; granulation on a circle; jet knots 5 s). Frames t=0 and t=10 are byte-identical, so frames 0..299 loop as they are.
- Deterministic: seed = frame index; one pixel hash per sample. Jitter is the only randomness.
- Files stay at most 300 lines. Tests go to `03_processed` with versioned names (`v2a_`...); never overwrite or delete versions.

## Constraints
- Port 8801 is ours; 8775 is the owner's. Servers bind 127.0.0.1 only; stop yours when done.
- `01_images`: v1 = 01..03, v2 = 04..06, v3 = 07..09. `05_source/v1_src`, `v2_src`, `v3_src` back up `src`. Loop v3 frames: `03_processed/frames_v3` (prefix c). Videos in `04_renders/` and `~/Movies/cygnus-x1/`.
- No tests, no git of its own: the folder sits inside the home repo, so don't commit there.
- v2 disk read white-blue; v3 fixed it with temp 9500 -> 4200 and diskGain 0.16 -> 2.2 (gold inner, orange outer).
- Every attempt also goes into ~/Desktop/Проекты/art/tres/gallery: run `python3 ~/Desktop/Проекты/art/tres/gallery/gallery.py scan` after renders.
