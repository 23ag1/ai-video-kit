# Грязная гроза (dirty-storm)

A night volcanic eruption with lightning in the ash ("dirty thunderstorm"), drawn only in code: a WebGL2
progressive renderer in the browser. There are no generative models and no Blender. Units are km.

## Stack
- Plain ES modules plus GLSL (WebGL2). The world is built on the CPU and baked on the GPU (3D textures),
  then ray-marched.
- `src/serve.py PORT OUTDIR` serves `src/` on 127.0.0.1 and saves PNGs from `POST /save?name=`.
- ffmpeg builds the videos (`src/make_loop.sh`).

## Data flow
1. `world.js` / `world-anim.js` / `axes.js` (CPU) produce:
   - Gaussian puffs (ash, steam, fountain);
   - bolt segments, lights and bombs.
   These are splatted into ash and steam density grids.
2. `render.js` + `gpu.js` run the GPU bakes NOISE, LIGHT and AMB. LIGHT is view-dependent through `uCamPos`.
3. `glsl/vol.glsl` ray-marches ash and steam (view and mirror).
4. `glsl/scene.glsl` draws terrain, sea, lava and bolts.
5. Bloom and ACES follow.
6. `main.js` renders stills and animation frames (`?anim&f0&f1&fps&save=`).
7. `viewer.html` + `viewer.js` are the free camera:
   - drag or arrow keys look, WASD moves, a double-click captures the mouse;
   - a low-res adaptive preview shows while moving, then up to 32 spp at rest, canvas capped at 1600x900.

## Key files
- `glsl/common.glsl`: camera, uniforms, haze.
- `glsl/carve.glsl`: smoke erosion, age, wisps, halo.
- `glsl/bake.glsl`: Wrenninge multiple scattering, dual-lobe HG.
- `glsl/shadow.glsl`: soft land shadow, ash shadow of the moon.
- `glsl/lava.glsl`: crust plates, surges and the delta.
- `glsl/terrain.glsl`: height, rubble and the outcrop.
- `glsl/ground.glsl`: ground materials.

## Conventions
- The animation loops every 10 s (LOOP). A seamless video is made with
  `make_loop.sh <frames dir> f <out.mp4> 300 45 30` from frames 0..344.
- Loop render: `index.html?w=1920&h=1080&spp=6&vspp=3&anim&fps=30&f0=0&f1=345&save=f`, about 3.7 s per frame.
- Tunables come from URL params, for example:
  - `entryK`: the lava entry's light on the steam;
  - `shade`: the steam's self-shading weight, default 4;
  - `stepk`: the preview march step in the viewer.

## Constraints
- Folders:
  - `01_images` holds the owner's finished stills. Never write into it from tests.
  - Port 8775 is the owner's own server. Use another port for test renders.
  - `05_source/` holds the source backups (`v4_still` … `v6e_*`).
  - Videos go to `04_renders/`, plus copies in `~/Movies/dirty-storm/`.
- No tests and no git of its own: the folder sits inside the home repo, so don't commit there.
- Servers bind 127.0.0.1 only. Stop your own servers when you finish.
