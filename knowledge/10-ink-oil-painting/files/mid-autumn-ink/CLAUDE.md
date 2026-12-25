# 月满中秋 — procedural Chinese ink-wash painting

> **New session? Read `.planning/HANDOFF.md` first** — current state, user preferences, skill work in progress.

Static ink-and-wash landscape (Mid-Autumn moon, pavilion, fisherman, plum branch) generated in the browser,
with light animation only on water, geese, falling petals, lamplight and drifting mist.

## Stack
- Plain ES modules + WebGL2 (GLSL ES 3.0), Canvas 2D for brushwork. No build step, no dependencies.
- Font: Google Fonts `Ma Shan Zheng` (title + seal). The title is the only writing on the painting.
- Dev server: `python3 serve.py 8770` (no-cache, so edited modules/shaders always reload). Open `/index.html`.
  Modules are fetched, so opening the file directly (`file://`) does not work.

## Architecture (render once, animate only the last pass)
1. `gl.js` ridge readback: `shaders/ridge.frag` computes every mountain ridge line → JS (`readPixels`, RGBA32F).
2. JS paints two Canvas layers at device scale (`objects.js` orchestrates):
   - `c.w` wash layer (goes through the watercolor filter), `c.l` ink layer (laid on top, lightly feathered).
   - `mountains.js` brushwork on the ridges (勾 contour, 披麻皴 fibres, 点 moss), `distance.js` far plane,
     `house.js`+`facade.js` pavilion (界画 ruled lines), `shore.js` banks it stands by, `boat.js`, `flora.js`, `plum.js`, `foreground.js`, `text.js`.
3. `scene.frag`: sky/moon washes, mountain washes, mist; composites the wash layer; outputs colour + wetness (MRT).
4. `diffuse.frag` × 36: anisotropic ink diffusion along paper fibres, gated by wetness (simplified MoXi).
5. `paint.frag`: watercolor filter (edge darkening, granulation, 晕 halo, paper fibres), ink layer on top.
6. `final.frag` every frame: water (reflection of the painting), mist drift; `main.js` overlay: geese, petals, lamps.

## Key files
- `scene.js` — **the whole painting in one place**: moon, mountain ranges/masses, pavilion, banks, trees, reeds, boat,
  plum branch, far plane, near ground, title, animation flags. Any element can be `null`/omitted. Change pictures here.
- `ink.js` — brush primitives: `stroke` (tonal gradient, entry press, dryness), `blob`, `inkLine`, `ruledLine`, `looseWash`.
- `shaders/common.glsl` — noise, palette, `objectHaze` (aerial perspective); `shaders/terrain.glsl` — shared ridge geometry.
- `main.js` — boot + animation loop (geese, petals, lamplight).

## Lessons
- `.planning/REFLECTION.md` — every mistake made building this (symptom → cause → fix). Read before big changes.
- This project is the reference implementation of the `ink-wash-painting` skill (~/.claude/skills/ink-wash-painting);
  engine fixes made here should be copied into the skill's `reference/` (the skill is principles-first; this is its worked example).

## Conventions
- Design space 1280×720, y down. Deterministic: every generator is a seeded `rng`; adding `r()` calls
  shifts later geometry (e.g. the plum branch) — derive extra randomness from existing seeds instead.
- Painting principles drive changes: 留白 (keep sky/water as paper), host/guest mountains, 墨分五色, 干湿.
- No tests; verify visually in the browser (full frame + zoomed crops) and check the console for shader errors.

## Dev Notes
- **Ink diffusion** — idea from MoXi (Chu & Tai, SIGGRAPH 2005, https://dl.acm.org/doi/10.1145/1073204.1073221);
  implemented as a small anisotropic diffusion in `shaders/diffuse.frag`. Needs `EXT_color_buffer_float`
  (half-float targets); without it ridges/brushwork on mountains are skipped.
- **Brushwork primitives** — after {Shan, Shui}* by Lingdong Huang (https://github.com/LingDong-/shan-shui-inf):
  noise-modulated stroke width by arc length, polar-noise blobs, random-walk branches. Code is our own.
- **Watercolor model** — Bousseau et al. colour model `C' = C - (C - C²)(d - 1)` in `paint.frag`.
- **Fonts** — Google Fonts CSS in `index.html`; `index.html` waits for them before building the canvases.


<!-- BEGIN BEADS INTEGRATION v:1 profile:minimal hash:ca08a54f -->
## Beads Issue Tracker

This project uses **bd (beads)** for issue tracking. Run `bd prime` to see full workflow context and commands.

### Quick Reference

```bash
bd ready              # Find available work
bd show <id>          # View issue details
bd update <id> --claim  # Claim work
bd close <id>         # Complete work
```

### Rules

- Use `bd` for ALL task tracking — do NOT use TodoWrite, TaskCreate, or markdown TODO lists
- Run `bd prime` for detailed command reference and session close protocol
- Use `bd remember` for persistent knowledge — do NOT use MEMORY.md files

## Session Completion

**When ending a work session**, you MUST complete ALL steps below. Work is NOT complete until `git push` succeeds.

**MANDATORY WORKFLOW:**

1. **File issues for remaining work** - Create issues for anything that needs follow-up
2. **Run quality gates** (if code changed) - Tests, linters, builds
3. **Update issue status** - Close finished work, update in-progress items
4. **PUSH TO REMOTE** - This is MANDATORY:
   ```bash
   git pull --rebase
   bd dolt push
   git push
   git status  # MUST show "up to date with origin"
   ```
5. **Clean up** - Clear stashes, prune remote branches
6. **Verify** - All changes committed AND pushed
7. **Hand off** - Provide context for next session

**CRITICAL RULES:**
- Work is NOT complete until `git push` succeeds
- NEVER stop before pushing - that leaves work stranded locally
- NEVER say "ready to push when you are" - YOU must push
- If push fails, resolve and retry until it succeeds
<!-- END BEADS INTEGRATION -->
