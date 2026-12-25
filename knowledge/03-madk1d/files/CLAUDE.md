# madk1d «Крипипасты» — music video (DRAFT v1: 0–44.6 s)

Stack: ComfyUI (~/comfyui :8188) Z-Image Turbo GGUF Q8; librosa/cv2/Remacri in ~/comfyui/.venv;
engine = Canvas2D page, every frame = render(t), Playwright (scratchpad orn2/node_modules) → JPEG frames → ffmpeg.
Run: `python3 -m http.server 8471 --directory ~/films/madk1d`, then `zsh finish.sh 0 44.6 v1` (render + encode + deliver).

> 2026-10-19: the World below (green grade, leaked-footage base) is SUPERSEDED — current brief is MOTION_BRIEF.md.
> Post-generation imperfection pass: tools/postfx.py (per-shot 1–3 effects, no film). Test: assets/postfx_test/before_after.jpg.

## World (old draft v1–v2, superseded)
- Portrait of a late-zoomer «альтернативный интернет» kid: standalone images, NO plot. Dark, crushed blacks, practical light only;
  one colour per shot (dirty green base; red / teal / UV hits); grain, handheld. Faces hidden, every person clearly adult.
- Scam/drug elements = atmosphere only, never instructional. Logs = fake tokens + █ bars; the "list" is blurred + redacted;
  cards soft-focus, PIN unreadable; ziplock/bong only as out-of-focus background props, never the subject, no consumption. No real logos.
- Yellow bottom subtitles: in-world lines only, sparingly. Lyrics are never rendered.

## Files
- music/sync.json (build_sync.py ← sync.py, voc.py, grid.py): 130.02 BPM, phase 0.053, kicks_strong (e≥.62), snares, sections, approx lines
- src/main.js render(t) + 1-frame lead · timeline.js shot list · grade.js tint/crush/grain/breakup · leak.js leaked formats + UI tags
  · logs.js fake redacted log panel + blurred list · overlays.js screen light, notification stream, subtitles · util.js
- assets/gen/gen.py (sequential runner) + make_jobs.py/jobs1.json, LOG.json, **manifest.json** (pick/alt/reject/bank + draft times)
- assets/pick/picks.json chosen seeds + rejection reasons · tools/slice.py contact sheets → assets/seq2 (+up/ Remacri 4x)
- tools/leak.py + leak_list2.json → assets/leak2/<id>/NNN.jpg · qa/stylesheet.sh → qa/style-sheet.png · qa/audit.py beat check
- render.mjs frame renderer · render/draft_v1 frames

## Sync facts
- Snares (half-time) = 0.976 + n·1.84588. Hook1 13.02–27.78, break 27.78–29.63, verse 29.63–44.40, hook2 = hook1 + 79.388 s (43 bars).
- Hard cuts only on strong 808s (exception 33.170, e .60). Lyric anchors: «лишний кадр» 18.10, «но не человек» ~26.5, «вампир» 35.14.

## Dev Notes
- External: none beyond local models (no network). Remacri 4x via spandrel (showcase assets/gen/up2k/upscale.py). Playwright Chrome.
- Rejected: A01/A16 (logos, A01 props in focus), A05 (readable note), B02 (faces), L05 (pseudo-wordmark). Regenerate A01/A16 unbranded.

## Rules
- One model at a time; watch swap (13–16.5 GB during Z-Image). llama-swap untouched (restore cmd in ~/.claude memory if stopped).
- rm is denied: new dirs for new versions (leak2, seq2, qa/ss1). No dot-prefixed temp names; deliver to ~/Desktop/madk1d/ + ~/Movies/madk1d/ sorted: 01_images · 02_video-gen · 03_processed · 04_renders/{intro,drafts,tests} · 05_source; `ls -lO`.
- Task tracking: bd (beads).
- 2026-10-19 owner: NO AI video and NO real-photo pulls — the pool is generated stills only (Z-Image + Realistic Snapshot LoRA), processed with fx/ presets + LUT.
- 2026-10-24 line 5 «Ты чё за [имя A]… за [имя B]» (28.32–32.36, drop13.html line5): real CCTV of the [исполнитель A] / [исполнитель B] fight,
  source [ссылка на публичный пост] saved by the owner → assets/fight/src.mp4 (stream 0 = video, stream 1 = cover pic: always `-map 0:v:0`).
  Frames assets/fight/a (7.9 s+) and b (15.6 s+), crop x160..860 y0..900. Punch 9.27 → 808 29.6 «[имя A]», fall 16.25 → 808 31.92 «[имя B]».
- 2026-10-24 line 5 HUD: pirate-PS2 fighting HUD over the CCTV (fightHUD in drop13.html): А/Б bars, РАУНД 1 → ДЕРИСЬ! (29.03) → ПОВТОР (30.51) → «ПОТРАЧЕНО» (31.92: pirate GTA SA death screen, slow-mo + grey, Impact via local()). K.O. rejected by the owner.
- 2026-10-24 line 6 «Весь в серебре, но вампир» (32.36–34.74, line6): Chrome Hearts models from Sketchfab, downloaded by the owner → assets/ch/
  cross.glb + horseshoe.glb (user [автор модели], CC-BY: credit needed), pendant.glb (filip.popelaa, Free Standard), logo.jpg (owner's PNG/JPG).
  Materials overridden to chrome; «вампир» 33.56 = red KEY/RIM + red laser edge. Chrome Hearts = registered trademark (owner's call).
- 2026-10-24 v39 line 6 reworked (owner: chrome on black «пусто, не то»): full-frame night flash snapshots, Z-Image + Snapshot LoRA (assets/gen/jobs_silver.json →
  assets/gen/silver/: S2_chains_s0 «Весь в», S1_rings_s0 «серебре», S3_redeye_s2 «вампир» = flash red-eye + eyes close-up on the 33.74 snare). Flash = 2 overexposed
  frames per new crop on kicks. NO LUT on these plates (it posterises flash-lit skin). Chrome Hearts 3D only as two slammed-in accents (cross 33.1, horseshoe 34.21).
- 2026-10-24 v40 rework of lines 4–6 (owner: «колхозно», red webcam = «просто вставка», HUD «не та история», wants dynamic editing):
  line 4 = Red Room creepypasta pop-up storm (XP IE windows «Вам нравится красная комната?», cursor closes one on the 808 → they multiply,
  from «веб-камер» windows show the crawl webcam, «сидел» = same take in all, «не» = negative + dive into window RRW[DV], «человек» = full-frame stare);
  line 5 = beat-locked edit of the CCTV, no HUD/captions (crash-zoom steps, negative impact frames, scratch replays, red-misregistered silhouette
  freeze on «Я», whip on 808, echo trails into the fall); line 6 = silver Chrome Hearts medallion with the vampire relief (tools/medallion_prep.py →
  assets/ch/med_h.png: R*256+G = 16-bit height, B = plate mask; med_info.json eyes/hole), macro cuts on kicks, garnet eyes ignite on «вампир».
  HUD/ПОТРАЧЕНО/flash-photo versions: drop13_v39.html. Fonts: Tahoma Bold + Impact via local().
- 2026-10-27 v42 «НОЧЬ» (owner: concept = one whole world, more action, «подростковый бунт, безумный подросток»; laser inserts / medallion turntable /
  PS2 slideshow / AI-video stare = slop): the hook rebuilt as ONE night of a VK-era crew (~2015) shot with on-camera flash. PHOTOGRAPHS ONLY: the first
  pass composited a phone with the real CCTV + the Red Room on the thrown monitor + CG roman-candle balls / salutes / smoke / snow puffs — owner:
  «не вставляй если не можешь, криво и уёбищно» → all removed. Files: **night.js** (plateT/drawPlate cover-fit with rotation, flash POP 2 frames,
  MS Paint/VK-graffiti `scribbles` boiling at 12 fps) + **night_cut.js** (cut sheet: 13.93–15.95 подъезд, 21.122–24.74 заброшка → прыжок в сугроб,
  27.52–28.47 монитор в окно, 28.47–32.36 драка за гаражами, 32.36–34.74 машина + серебро, 34.74–43.42 салютная войнушка, 40.3 strobe of the night,
  43.05 last flash → black). Hits = zoom kick + shake + brightness pulse. Stills: assets/gen/jobs_night{,2,3}.json → assets/gen/night/ (42 plates,
  Z-Image + Snapshot LoRA .65) + assets/gen/silver/. drop13.html: NIGHT.has(ta) dispatches first in chorusBody; subKick skips night sections.
  The real A/B CCTV is no longer used. Screens-room finale (paused, needs room.json) → drop13_v42room.html.
- 2026-10-27 v43 «БУМАГА» (owner on v42: «ебучее слайдшоу, отличается от первых кадров по вайбу и содержанию»): same sections and plates, but every
  photo is a xerox print (B&W ink on white #ebe6da or hot-pink #ff3ea5 paper) on a Verlet cloth sheet in three.js — **paper.js** (print(), mkSheet, wind
  by the normal, glass plane ZG=-1.7 in front of the lens, pins/rip, tear = two masked halves glued until `tear`, kick = throw) + **paper_cut.js**
  (fly / slap / taped helpers; wind gusts on hits; dark blurred B&W photo underneath cutting on hits = the intro's formula). NIGHT pass: drop13_v42night.html.
- 2026-10-27 v44–v46 (owner rejected v42 photo cuts and v43 paper: «где 3d объекты, никакой композиции и динамики»): back to the 3D chorus, each
  flagged moment rebuilt as its own module, web20-style (one acting object per frame): l1pop.js (line 1: 3D bud/ziplock/baggie burst from the phone +
  pop-art wall), wyo.js (19.502–21.122: Wyoming heads as 3D relief on the blue broadcast sky), game3d.js (line 3: real low-poly 3D horror corridor,
  creature, ВЫ ПОГИБЛИ / ПРОДОЛЖИТЬ), smear() in drop13.html (27.52: frozen-Windows drag trail of his window), fight.js (line 5: the CCTV as a viral
  wall of screens, FX preset per cell, synced replays, falls apart on «[имя B]»), silver.js (line 6: Chrome Hearts silver avalanche, red on «вампир»,
  inverted cross, blast), crash.js + crash_ui.js (34.74–43.42: Win98 error cascade → 3D objects burst through → BSOD → CRT off). All wired in chorusBody.
- 2026-10-27 v47–v51: popfx.js (shared pop-art wall, 21 FX effects re-rolled per 1/16; per-group random effects on flying 3D objects). Hook end v3
  (Win98 crash.js and object swarm finale2.js rejected): titleBack() in drop13.html (intro title cloth returns 34.74) → stele.js (photoreal crowned
  silver CH mask: Z-Image assets/gen/artifact/R_s1.png + Depth Anything V2 relief via tools/depth.py, light sweeps on hits, shatters 43.05; CG v1 in
  stele_v1.js — owner: «стрёмная») → typo.js (MADK1D / КРИПИПАСТЫ big type every 1/4 + ASCII melt 40.3). Owner on v49: strobe/negatives/flips
  everywhere = «перегрузил, смерть эпилептика» → effects only on strong hits.
- 2026-10-27 v52: owner liked the engraved «MAD / K1D» full-frame type → typo.js: КРИП / ИПА / СТЫ in the same engraved style, a look per 1/4, no
  strobes; TYPO.bg = plum engraved giant-type background used behind titleBack + the silver mask (stele.js gets TBG). fight.js: CCTV wall dimmed as
  background; SAM cut-outs (tools/fight_cut.py → assets/fight/cut/: approach, stagger) + engraved CCTV prints for punch / fall with pink hard shadow.
  Backups: typo_v1.js, stele_v2.js, fight_v1.js.
