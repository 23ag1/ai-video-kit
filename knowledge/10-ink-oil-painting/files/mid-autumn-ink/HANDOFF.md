# Handoff — state as of 2026-09-29

Read this first in a new session, then `CLAUDE.md` (architecture) and `.planning/REFLECTION.md` (mistakes → fixes).
The user writes in Russian and expects answers in Russian.

## What this is
A procedural Chinese ink-wash painting (水墨 / 山水) in the browser — 月满中秋 (Mid-Autumn): moon, misty mountains
(host left, guest right with a small pagoda on the crest), a three-tier waterside pavilion on stilts with banks
and trees, a lone fisherman's sampan in the moon's glitter path, a plum branch top-right, a reed shallow
bottom-left, vertical brush title 月满中秋 + one seal. Static painting; only water, mist drift, geese, falling
petals and breathing lamplight move. Started from a user's reference (a frame of an AI video) and was iterated
~40 rounds with the user toward "real painter" quality.

- Project: `~/Desktop/Проекты/art/lab/mid-autumn-ink` (git, no remote). Run: `python3 serve.py 8770` → http://localhost:8770/index.html
- The whole picture is described in `scene.js`; engine modules only draw. Any element can be `null`.
- Beads (`bd`) is initialised; all tasks are closed. `bd` sometimes hits a DB lock — retry after a second.

## The user — preferences learned (keep honouring them)
- Wants the *vibe* of the reference (soft, misty, watercolor, warm) **and** real detail/craft; judges at zoom.
- Hates: digital tells (glows, specks, vignettes, striped sky, scan-line water, pen-like lines, flat strokes),
  floating objects, elements that "stand out" (sharper/darker/more saturated than neighbours), clutter,
  empty pictures, overgrown or sparse extremes.
- Liked: host/guest mountains and the pagoda on the right, the plum branch (lush but bounded), the pavilion's
  facade detail, the reed shallow, the paper-white moon.
- Rejected: rocks in the foreground (too heavy), the poem columns (title only), export buttons/UI, full animation.
- Wants brutal honesty, verification before "done", and being told what is still weak.
- Wants work in real folders under git (never temp dirs).
- A PreToolUse hook blocks creating `.md` files except README/CLAUDE/AGENTS/CONTRIBUTING or under `.claude/` /
  `.planning/` — put notes in `.planning/`.

## Recent decisions (latest first)
1. Soft ragged waterline: objects in the shallows sink gradually, torn bank feet, wet haze on the seam.
2. Pavilion grounded: banks (`shore.js`), stilts to the water with reflections, deck shadow, thinner base mist.
3. Export buttons removed (reverted) — "we work on the visual, not export".
4. Poem inscription removed; title + one seal only; right mountains/pagoda restored to their original place.
5. Engine generalised: `scene.js`, moon as uniform (optional), `water: false` supported, minimal scene tested.

## The skill (main thread of work right now)
User asked for a full regression + reflection turned into a **skill** that makes this quality from a single prompt
(description or reference image). Built at `~/.claude/skills/ink-wash-painting/`:
- `SKILL.md` — workflow: template → brief → compose in `scene.js` → new motifs → ≥2 rounds of render / zoom
  inspection / critique → honest report. Principles that decide quality. Honest limits.
- `references/` — `canon.md` (composition canon → engine controls), `components.md` (every `scene.js` field,
  catalogue, recipes for new motifs, reference-image → scene), `execution.md` (brush/ink/paper internals, GLSL
  gotchas), `critique.md` (checklist + zoom protocol), `pitfalls.md` (= `.planning/REFLECTION.md`).
- `template/` — copy of this engine. Keep in sync: engine fixes made here must be copied there.
- `scripts/new-painting.sh <folder>` — copies the template (tested OK).
- `evals/evals.json` — 2 test prompts.

### Skill test run in progress (iteration-1)
Two background agents were launched with the skill (no prior context), each writing a project + `report.md`:
- eval-1 (text): winter scene — snowy mountains, small temple on a slope, stone bridge over a frozen stream,
  traveller with umbrella, falling snow, no moon.
  → `~/Desktop/Проекты/art/lab/ink-wash-painting-workspace/iteration-1/eval-1-winter-temple/with_skill/outputs/` (painting/, report.md), port 8771
- eval-2 (reference): recreate the original reference frame
  (`~/Desktop/Проекты/art/lab/ink-wash-painting-workspace/inputs/reference-mid-autumn.webp`)
  → `…/iteration-1/eval-2-reference-frame/with_skill/outputs/` (painting/, report.md), port 8772
If their notifications were lost with the context: check whether `report.md` exists in each outputs folder; if a
run is incomplete, rerun it with the same prompt (`evals/evals.json`) and the same constraints: own project folder
via `new-painting.sh`, own port, own browser tab, no UI/export, ≥2 critique rounds, `report.md` with feedback on
where the skill was unclear/missing.

### Next steps for the skill
1. Open each result (`python3 serve.py 877x` in its `painting/`), inspect full frame + zoom crops with
   `references/critique.md`; read each `report.md`, especially "where the skill was unclear/missing".
2. Show the user both results honestly (what is good, what is weak).
3. Improve the skill from the findings (generalise, don't overfit); rerun as iteration-2 if changes are large.
4. Optional: description-trigger optimisation (skill-creator's `run_loop`) once the user is happy.
- `~/Desktop/Проекты/art/lab/ink-wash-painting-workspace/script-smoke-test/` is a leftover from testing the setup script —
  deleting it was denied by permissions; the user can remove it.

## Environment gotchas
- Browser preview: the `ink` config is in `.claude/launch.json` (port 8770). If `preview_start` reuses an old
  server from elsewhere, stop it and start `ink` again. Zoom crops: set
  `stage.style.transformOrigin/transform` via the browser JS tool, then screenshot; reset afterwards.
- Viewport emulation (`resize_window`) crops screenshots oddly — prefer the pane's own size.
- `rm -rf` is denied by permissions; avoid deletions or ask the user.
- `CLAUDE.md` (beads section) says to `git push`, but the repo has no remote. Don't create a GitHub repo without
  the user's explicit OK — ask.
