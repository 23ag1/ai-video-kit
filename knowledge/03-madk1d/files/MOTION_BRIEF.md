# madk1d «Крипипасты» — brief for the motion agent (OpenCode / GLM)

## World (read, don't reinterpret)
- Portrait of a youth crew through its SIGNS, not a story and not a line-by-line illustration. Late zoomers / early alpha: «воспитал интернет», hustle/«темки», posing as «вышли из матрицы» (not normies), night lifestyle (shows, afterparties, substances implied only, computer till dawn). Irony + brag + dirt; creepypastas are ONE sign of the generation, not the theme.
- Clothes: opium style, archive, indie sleaze (black, leather, raw edges, tabi-style boots, chrome rings) — NO logos/wordmarks. Vapes: bright glossy disposables, never box mods.
- Sound: dark 808 wall, half-time ~130 BPM, monotonous pressure (music/sync.json — verify grid on the <120 Hz waveform).
- Lyrics: music/lyrics_private.md (keywords only). NEVER render lyric text.

## Mix (in moderation — every ingredient needs a reason, none is the base of everything)
- ~60–70% base: dirty night life (moodboard: ~/Desktop/madk1d/01_images/moodboard) — photos + short AI video in motion: push-ins, jolts, freezes, low-fps stutter.
- Light everywhere: artificial lo-fi / glitch texture; stronger only on hits.
- PS2-era low-poly inserts: 3–5 short flashes total, for fun.
- Gothic: 2–3 moments (blackletter word, chrome detail).
- Creepypasta layer: 2–3 glitches (monitor broadcast, «лишний кадр»).

## Hard rules (each was an owner rejection)
- Frame FULL, nothing clipped by edges; text never shakes; no stamps/captions/explanations.
- Cuts/accents on REAL onsets (strong 808s, snares), visual 1 frame before the transient.
- No real brand logos, no copyrighted characters, all people clearly adults, preferably faces partly hidden.
- Don't copy the artist's clips (green grade, leopard hoods, parking, storage corridors were rejected as «калька»).
- Generated people: Eastern-European youth, raw, not glossy models (Z-Image defaults to K-pop faces — say it in prompts).

## Tools
- Stills: ~/films/showcase/assets/gen/gen.py (Z-Image GGUF Q8, ~90 s/img; jobs JSON = [folder,name,prompt,w,h,seed]). Output → ~/films/madk1d/assets/gen/.
- Engine: src/*.js (render(t) pages), render frames with Playwright (see existing render/ scripts), encode with /opt/homebrew/bin/ffmpeg (tmp name WITHOUT leading dot → verify `ffmpeg -v error -i f -f null -` → move).
- Memory: one generation at a time; watch swap; never close Arc or other Claude sessions; no model downloads.

## Process
1. One task at a time from the owner. 2. Stills of every changed moment first → owner looks. 3. Render only changed ranges. 4. Deliver into ~/Desktop/madk1d/ AND ~/Movies/madk1d/ by type: 01_images, 02_video-gen, 03_processed, 04_renders/{intro,drafts,tests,chunks,final}, 05_source, `chflags nohidden`, `ls -lO`. 5. Report in short Russian: what changed, what's weak.

## Imperfections (owner-approved palette, 2026-10-19) — per shot, «в тему и не везде и не все сразу»
Approved: slow-sync flash (sharp subject + light trails); flash overexposure (blown skin/foreground, black background); cheap-sensor colour noise in shadows; wrong white balance (green / magenta cast); missed focus (sharp foreground object, soft face); chromatic aberration; compression artefacts (blocks, banding); crooked framing (tilted horizon, cut heads, finger in corner, too close); red-eye.
Not chosen: light leaks, double exposure, vertical sensor smear, vignette, date stamps.
Rule: each shot gets 1–3 of these with a reason that fits the shot (club → slow-sync; afterparty dawn → wrong WB + noise; table → missed focus). Never all at once, never the same combo everywhere. Prefer real looks (realism img2img pass, camera-like processing) over obvious filters.
