---
name: music-visual
description: Playbook for making a frame-rendered music video / motion clip / visualiser for a track the owner supplies (first: «web 2.0» тёмный принц & silver gloria, Oct 2026). Use when the owner asks for a клип / визуал / моушн под трек, says "делаем под другой трек", or asks for a vertical/TikTok cut, final review, 1440/4K master of such a video. Covers intake, sync, world, engine architecture, agent orchestration, owner taste rules, QA tooling, final pass and delivery — every rule here cost at least one review round.
---

# Music visual playbook

Reference project: `~/films/showcase` (src/v4, v4_scheme.json, music/user/web20.sync.json, qa4/final/). Read its CLAUDE.md Dev Notes before reusing code. Follow the order; each step exists because skipping it cost a round, and the owner is allergic to wasted rounds («хватит одни и те же действия по 100 раз делать»).

Reusable files in this skill:
- `scripts/analyze.py` — beat-sync / static / inversion auditor over a frame folder (change the path constants at the top).
- `scripts/frames-renderer-example.mjs` — Playwright frame renderer (args: outdir t0 t1 fps w h step q; pre-roll for afterimage buffers).
- `templates/final-sync-pass-brief.md` — brief handed to every chunk agent for the final pass.
- `templates/vertical-brief.md` — brief for the 9:16 TikTok/Reels recomposition.
- `templates/vertical-ui-contract.md` — ONE type scale/geometry for every real-UI scene in 9:16 (450 css narrow pages @2×, body 26 px, window band x 40–1040, fill to bottom) + mechanical checks (frontend-quality verify-ui, frame audit). Hand it out BEFORE the vertical pass, not after — otherwise each chunk invents its own scale («все размеры согласуй»).
- In-video web pages are web UI too: the owner's frontend rules (github.com/23ag1/frontend-quality: context → screen contract → mechanical checks) apply to them.

---

## 0. The whole job at a glance
1. Intake (track, lyrics, artist world) → 2. precise sync json → 3. world + scheme json → 4. engine skeleton (resolution- and aspect-independent from day 1) → 5. chunks of ~15 s built by agents with a stills gate → 6. owner notes batched → 7. full-film assembly via symlinks → 8. final sync pass with the auditor → 9. owner's final «да» → 10. vertical 9:16 → 11. 1440p (or 4K) master for YouTube → 12. avatar/extras if asked.
Expect the owner to review the full film many times; plan steps 8–11 from the start, don't bolt them on.

## 1. Intake (do it yourself)
1. Track: owner drops it in ~/Downloads → copy to `<project>/music/user/`.
2. Lyrics: Google lyrics panel / Genius via `curl -A "Mozilla/5.0…"`, extract `data-lyrics-container`. Read for timing only, never publish. Research agents refuse "full lyrics" — don't delegate this.
3. Artist world: covers + album concept via Deezer API (`api.deezer.com/search/album`, `/artist/<id>/albums`, `/album/<id>/tracks`) or Yandex Music headless. References from THIS artist only.
4. Moodboards (Pinterest): Playwright headless → scrape pinimg → 736x → Pillow sheet → look.
5. Reference videos: yt-dlp → 2 fps contact sheets → what illustrates each line; take ideas, don't copy.

## 2. Sync (before any visual timing)
- Transcribe: `~/macvoice/.venv/bin/mlx_whisper <wav> --model mlx-community/whisper-large-v3-turbo --language ru --word-timestamps True`. Whisper timings drift in repeated choruses — verify the second chorus by cross-correlating vocal energy with the first (web20: chorus 2 = chorus 1 + 7.616 s; whisper was off by 0.3 s there).
- `<track>.sync.json`: kicks (onset = 20% rise of <150 Hz envelope), snares, vocal onsets (HPSS harmonic 250–4000 Hz flux), each word snapped to a vocal onset ±150 ms, laugh/ad-lib syllables (`ha*_syllables`), last real hit of the song, encode-offset check. librosa lives in `~/comfyui/.venv`.
- Intros often have NO regular kick: put events on real stabs/snares/words, never on grid beats. Where nothing happens in the music, don't fake a hit.
- Visual event = 1 frame (16.7 ms) BEFORE the transient.

## 3. World, story, ideas
- World from lyrics + album concept (web20: «мрачные треды» album → a night imageboard thread is the spine; web eras: offline T-rex page, board catalog, web-2.0 gloss, real crypto wallets, Win98, XP messenger, MySpace-era profile).
- One story spine that scenes return to (the /мт/ thread: OP photo → closed thread → failed saves → ban page → back to the thread). Connected scenes beat a list of gags («нет той динамики, движения и связности»).
- CONCEPT FIRST = one whole world (web20: old internet — forums, ASCII, a bit of crypto, Windows, period fonts/animations; the skull fits the world, not the words). State it in one sentence + an ingredient list BEFORE any shot ideas; inside it anything goes, even unrelated to the lyrics. Per-line gags/metaphors are the default failure (madk1d: kiss print, censor mosaic, «откат системы», creepy photobomb, fish screensaver — all rejected). Action over objects: no CG turntables, laser-outline inserts, AI-still slideshows, zooms on AI video. When the owner says «сделай/собери», BUILD and render — never answer with a concept essay + «это в ту сторону?» (madk1d 10-27: «БЛЯТЬ Я ЖЕ СКАЗАЛ СДЕЛАЙ»).
- STILLS = SLIDESHOW: cutting generated photos on the hits (flash pops, kicks, pushes, scribbles) is still «ебучее слайдшоу» (madk1d v42). Dynamics = an OBJECT THAT ACTS in every frame (madk1d intro: the 23AG title cloth; v43: the photos printed as xerox sheets on Verlet cloth that the wind throws, slaps onto the lens, rips off a taped stack, tears in half — paper.js). Photos become the material of the acting object or the dark backdrop underneath, never the show.
- MOTION ≠ THINGS FLYING: answering «статично» with objects flying at the lens / a generic fly-through = «формально закрыть задачу, халтура, а не продуманная работа» (madk1d flythru). Motion must be DIRECTED: one idea per moment, a designed camera move or an object performing a specific action. For a climax: write the idea in 3 lines → storyboard 6–8 full-quality key frames → owner sees them → only then animate. Don't farm the hero moment out to quick agent passes.
- DOSE THE FLASHES: effect flips + negatives + word/negative strobes on every hit = «перегрузил, смерть эпилептика» (madk1d v49). Flips only on the strong hits, 2–3 frames, the rest of the time the object just moves.
- HERO OBJECTS: procedural CG (bevelled slab + noisy relief + primitive crown) reads cheap («стрёмная»); a photoreal hero = Z-Image macro still on black + Depth Anything relief (tools/depth.py) + light sweeps (madk1d stele.js v2).
- NO REPEATED DEVICES: an ending/climax built from a device already used earlier in the clip (madk1d v48: the line-1 object swarm again) = «просто вылетание всего, которое уже было, ваще не в тему». A climax needs its own new move; rejected madk1d hook endings so far: K.O., kiss print, mosaic, «откат», creepy photo, fish war, aquarium, screens room, photo/firework war, paper storm, Win98 crash + BSOD, object swarm.
- MATCH WHAT IS ALREADY THERE: a new section must speak the language of the approved parts (madk1d: B&W + hot pink #ff3ea5, paper, black). v42 brought colour snow + fireworks party = «отличается по вайбу и содержанию».
- NO FAKE INSERTS: never composite things that pretend to be real into a photo (a phone with footage on its screen, a screen replacement, CG fireballs / salutes / smoke / snow puffs over flash photos) unless it is indistinguishable — owner: «не вставляй если не можешь, видишь же криво и уёбищно». Action must be IN the plate (generate it: fist at the lens, sparks in the face, a jump mid-air); motion comes from the cut, flash pops, kicks, pushes. Openly drawn graphics (MS Paint scribbles, UI) are fine — they don't pretend.
- Ideas must be in-world and NOT literal/silly («почему у тебя так буквально всё и глуповато»). Test: does a web-era insider recognise the artefact? (Creation-of-Adam GIF with the Windows link-hand cursor, interlaced GIF loading, KCAPTCHA, imageboard ban page, pop-up storm with age gate, gpg --decrypt in Terminal, autoplay profile player.)
- Retention lesson from web20 TikTok: the slow mood opening (dino page, dark first frame) lost people at 0:01; what the owner credits for engagement = SPECTACLE with escalation and humor (pixel coin fountain, pop-up storm, windows multiplying, globe/skull blasts, dense choruses). Open on spectacle already in motion, not on mood, title or a meme setup.
- «Понравилось X» means X is ONE INGREDIENT in moderation, not the new base of the whole clip. Never turn a liked element into the total concept («не пихай всё сразу туда», «всего в меру»). Mix: several ingredients, each with a limited share and a reason.
- The owner's reference clips/screenshots are VIBE EXAMPLES («это ПРИМЕРЫ, а не призыв к действию»), never shot lists. The medium is DIGITAL MOTION ART (code: ASCII/3D/type/UI/glitch/shaders) — generated photos and AI video are raw MATERIAL to be processed inside it, not the clip itself. Don't jump into generating a «look-alike» after a reference; first restate the vibe in our medium and wait for a go.
- Rappers' lyrics are full of SELF-REFERENCES to their own catalogue and lore (madk1d: «династия» = his track with VILLIAN, «мёртвые» = album «Общество мёртвых поэтов», «заправка» = his own track; TG-gift resale, «селлю клуб» = sold-out shows). Before building a world, map every named thing to the artist's other tracks/albums/culture and use them as callbacks/easter eggs — not literal illustrations. Ask the owner to decode slang; don't guess.
- Artist references (his clips, covers) are for UNDERSTANDING the persona, never a palette/location/costume to copy. Lifting the green grade, leopard hoods, storage corridors and parking from «8 миля» was rejected as «калька, это не работа». Each track gets its OWN setting derived from the track's theme, then filtered through the persona.
- When the owner names a reference («гифка где пальцы соприкасаются», «паук в паутине», «тсс + золотая пластина»), build exactly around it — his ideas beat mine.
- `<project>/v4_scheme.json`: rules + chunks (≈15 s at section boundaries) + per scene time/lyric/idea/why + `pending_after_final`. Update on every decision; agents re-read it.

### Idea bank from web20
Worked / approved: doubled standing+ducking T-rex; board catalog of Met CC0 thumbnails + HQ 3D ASCII padlock turning red on the swear; pills screensaver; pixel hero diving into a briefcase with a coin fountain; ASCII skull lunge that bites the viewer as the chunk transition; night photo plates with Ornament treatments flipping on 1/8 onsets (hook 1 — the owner's favourite energy); puzzle-piece photo globe with escalating blasts revealing the crowned ASCII skull; two-tone ASCII capsule (recurring motif: pop-art grid, chomper, hyper-pill eating the skull); full-screen black type with mint outline (ПРИНЦ/ОТБРОС/БАБЛО/WEB 2.0); laser-outline type (outline only, acid green, drawn by a beam, many copies flickering across the screen); macOS desktop with real failed-save attempts; Win98 error pile + BSOD; brain melting/dripping down slowly; Creation-of-Adam hands GIF that never touches and loops faster; cellar-spider ASCII with rippling web and a beating heart cocooned in silk; CONTINUE? countdown freezing on «живой»; gpg decrypt over a shh photo that becomes a rotating gold relief plate; ОМОН photo flipping red/blue Ornament treatments; Bitcoin Core with real-looking tx list; autoplay social profile as the chorus; XP messenger contacts going offline + tray toast; CRT power-off; owner's tag on the last hit.
Rejected (don't repeat): cable cut + «НЕТ СИГНАЛА» OSD; calm dissolve into ASCII; tunnel through posts; Force Quit; CD discs; phone screenshots; hands with JPEG generational loss; lasso/cut concepts; club monitors with inserts; Wikipedia GIFs on the globe; procedural globe; LED spectrum analyzer chorus (too literal/generic); floating 3D-tilted browser windows («такого нет, как в реале»); Met engravings for «Богу/людям/рыбам/сукам» (use our night-flash photos instead; «сукам» = women, not dogs); stamps, captions, counters, depth tricks; madk1d: a generic «K.O.» slam on a real fight (→ a culture-specific gag: pirate-GTA «ПОТРАЧЕНО»); 3D brand pieces spinning on black for a lyric about a person («пусто, не то» → full-frame flash photos of the wearer, 3D only as slammed-in accents); then ALL of it «колхозно»: fighting HUD, GTA «ПОТРАЧЕНО», flash photos with 3D slapped on, a single webcam clip «просто вставка». What the owner asks for instead: an edit language (crash zooms, impact frames, scratch replays, freezes) and one crafted in-world object/artefact per line.

## 4. Engine architecture (decide on day 1)
- Every frame = pure function `render(t)` in a browser page (WebGL2/Canvas2D/three.js via importmap), rendered by Playwright Chrome channel (`--use-angle=metal`), JPEG via `toDataURL`. One reel page + timeline module + frames script per chunk; scenes in `src/vN/<chunk>_<scene>.js`.
- **Resolution-independent from the first line**: canvas sized by W,H from URL params; every px constant × `W/1920`; supersampled pages (thread/profile HTML renders) scale with output width. web20 needed fixes later (thread page fixed 2×, captcha backing store, terminal shadow, 4× profile page).
- **Aspect-independent too**: add `portrait = H > W` paths per scene from the start (camera framing, type breaks, UI scale) — the vertical cut is always requested at the end.
- Shared modules (ascii3d.js etc.): agents use exports only, never change signatures; add optional params with unchanged defaults.
- 3D ASCII: real SDF/mesh through an ASCII pass, constant on-screen cell size (detail grows as objects approach), pad render bounds ~15% (clipping bugs otherwise), real hinge animation for jaws/capsules, materials per part (skull∪crown traced together).
- FX hygiene: RGB split / brightening must FADE with the effect — an abrupt switch-off reads as an extra off-beat cut (this caused most "off-beat" flags in web20). Camera shakes need overscan (≥4%) or black edges appear. Impact inversions turn red into cyan — use red/white bursts on coloured subjects.
- Afterimage/echo buffers need pre-roll when rendering a sub-range.
- Frame sets: render each version into a NEW dir (`rm` is denied for agents), assemble the film as a symlink folder (`full13/00000.jpg …`), `ln -sfn` per range. Map which dir feeds which range (python readlink scan) before any master render.

## 5. Production with agents
- Roles: I (Opus) direct and check frames; builders are Opus agents for hard creative scenes (owner allowed more Opus on complex projects), Sonnet for tooling/scripts, Haiku only for research.
- One owner agent per chunk/scene, kept for the whole project (resume with SendMessage — it keeps context). File ownership is explicit in every brief (e.g. «only c2_login*.js; another agent edits c2_globe*.js»). Agents never touch other ranges in the symlink film.
- Every brief: read the skill + CLAUDE.md + scheme; exact range; lyrics + hit times; owner's verbatim words; constraints; **process limits** (one pass → stills (+ 0.5×/20 fps preview with audio when motion matters) → STOP and wait for my go → render only changed range → relink → chunk mp4 to Desktop+Movies → report briefly in Russian with weaknesses).
- Stills gate: I look at every sheet myself before go; give go with small fixes in the same message ("GO, after these fixes, checked on ±2 frames, no new stills round").
- Redirects to a busy agent arrive at its next tool round — it may already have rendered/linked the rejected idea; check `readlink` of the film before encoding and tell the agent which links to replace.
- Owner notes: batch per agent; route each note to the agent owning that code immediately; tell the owner in Russian what will change, briefly.
- Big creative questions: decide and propose (owner wants me to think: «можно же что-то реально нормальное придумать»); ask only when a choice truly changes the work.

## 6. Owner taste rules (binding)
1. Every element justified by the words, a hit, or the world. Can't say why in one phrase → delete.
2. Frame FULL with real in-world content — emptiness is the #1 complaint (small UI windows on wallpaper, globe on black, empty wallet panes, black halves after a chomp, narrow contact lists). Fill with more real content or a closer camera, never decoration.
3. Real interfaces at native scale, modelled on real screenshots (period-correct: phpBB 2007 Verdana 11px, XP Luna Tahoma 8pt with real Start button/tray/balloon, macOS menu bar/Dock, Chrome chrome, Bitcoin Core Qt) and a CLOSE camera following the action. Giant-font mockups read fake.
4. Hits land on audible events (1-frame lead); every strong kick/snare gets a visible action; no fake grid beats; objects settle ≥1 beat.
5. Dynamics: NO STOPS BEFORE A CUT — every camera/object move runs LINEAR (or accelerates) right up to the cut; never ease-out and hold; one continuous spin/turn per line that never resets between shots («с хромом… чтобы не было этих остановок перед сменой, я уже говорил», madk1d v41). No frame stays unchanged >0.5 s while the music moves — add Ornament-treatment flips, glitches, camera moves, UI actions on the onsets. More cuts on photo sequences (each plate 0.1–0.35 s, never the same crop twice in a row).
6. Dose: "more" = a measured step with limits (one idea per hit, key text readable ≥0.8 s). Overshoot = «переборщил, посыпался слоп».
7. Text never shakes or jitters; accents go to background/light/camera push. Text gets motion design (slams, knock-outs, laser drawing), not wobble.
8. Lyric text never inside dialogs/mockups («ТУТ НИКАКОЙ ВСТАВКИ»); in-world text only, plus 1–2 big type moments per chunk.
9. No slop: stamps, captions, counters, stickers, depth tricks (tilt/DOF/char shadows), clip-art ASCII flashes, uniform zoom-pulse+shake.
10. No asset reused across scenes (the album cover appears once). Don't touch screens inside photos. Keep approved parts exactly — even when fixing timing, restore the approved code version if the repo moved on.
11. Spectacle on hero moments: anticipation, overshoot, escalating destruction, impact frames, echo trails (liked). Limp = rejected.
12. ASCII is a liked material — keep ASCII things ASCII and DETAILED (spider «очень упростился» → segmented legs, chevrons, eyes, dew on the web).
13. Short accents read as too little: a gag on a line runs across the WHOLE line and escalates.
14. Nothing clipped by the frame edge (tags, type, objects) except deliberate lunges/fly-ins.
15. No adult imagery ever (mosaic-censor abstraction is fine), no real brand logos for parodies, no Nintendo sprites.

## 7. Assets
- ComfyUI Z-Image at ~/comfyui: GGUF Q8 only, soft swap watch (peaks ~9.5 GB swap OK), never close Arc/other Claude sessions, restore llama-swap if stopped (`launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.a1.llama-swap.plist`), no model downloads without «да». Generate 4–6 seeds, check hands/fingers at 100%. No depth model installed — height maps from luminance+blur.
- Upscale: 4x Remacri via spandrel in the comfyui venv (`assets/gen/up2k/upscale.py`).
- Ornament (lab.23ag.one/ornament): presets via Playwright; PNG export caps at 900 px → use SVG export and rasterise. It went down (502) for hours — always have in-engine fallbacks (halftone «Газета», hatch «Гравюра», threshold «Ксерокс») with loaders that prefer Ornament files when present.
- Met Open Access CC0: use API v1.1 (v1 search returns 410), `isPublicDomain` only.
- Licences: Sketchfab CC BY → credit in the post; Bitcoin logo PD; ETH logo CC BY.

## 8. QA tooling
- Per change: ±2–3 frame strips around each event; contact sheets; look yourself («проверяй хоть сам»).
- Full-film review: sheets of one frame every 0.5 s (4 sheets of 6×7 at 320×180) — catches clipping, empty frames, stale ranges fast.
- `scripts/analyze.py` (cached, ~5 s re-run): CUT/HIT/STATIC classification, inversions/hue flips, audio onsets (sync + librosa), OFF-BEAT (−2…+1 window), MISSED strong hits, STATIC stretches, strips, report.md by section with the render source dir per frame. Note: with dense events, chance coverage is ~44% — MISSED counts are lenient; read each flag. Busy moving scenes hide local accents from the detector.
- Audio QA on the EXPORTED mp4 (not the wav): `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -`. Hot rap masters (web20: -8.2 LUFS, +0.9 dBTP) clip after AAC → lower the track to true peak ≤ -1 dBTP (plain `volume=-2dB`, video `-c:v copy`); don't normalise down to -16, platforms normalise themselves. Music clips get NO added SFX (the track is the soundtrack).
- Beat-grid sanity: plot the <120 Hz waveform with the grid overlaid and zoom a few bars; librosa can lock onto off-beats (a whole grid can sit 0.2 s off). Shift the grid if kicks don't sit on it.
- Encodes: tmp name → `ffmpeg -v error -i tmp -f null -` must be silent → mv. Never two encoders on one path. Full film: `-af apad -t <len>` (never `-shortest`, it cut the tag's last frames).

## 9. Final pass → approval → masters
1. Run the auditor; write a BRIEF (template) per chunk with its flags; each chunk agent fixes timing/accents/static/inversions/overscan and tests 3 frames at 3840×2160; I re-run the auditor and review the 0.5 s sheets; fix the last framing defects; encode; owner reviews.
2. After the owner's final «да»: ask/decide the platform. TikTok/Reels cap at 1080p → no gain from 4K there; YouTube gives a better codec/bitrate to ≥1440p uploads (visible on ASCII/text) → **1440p** is the sweet spot, 4K only as an archive master.
3. Vertical 9:16 (template): recompose per scene via the portrait path; REFLOW UI pages to a phone-width layout (~880 px at ~1.7×) instead of panning desktop pages — no readable text may be cut by the frame edge or cross the safe lines («вылезает много что»); safe zones x 60–960 / y 220–1500 of 1080×1920, UI text ~1.6–1.8× larger than landscape, word stacks for type («WEB / 2.0», «23 / AG»), photo crops per shot (outpaint only if needed), hands GIF rotated vertical; stills gate per chunk; landscape output must stay unchanged (diff 2 frames per scene).
4. 1440p/4K master: render all frames at the target size with each chunk's renderer (≥1 s pre-roll per job, ≤2 renderers in parallel), downscale-compare against the approved 1080 symlink set and investigate deviations (older render dirs especially), JPEG q 0.97, libx264 crf 14 slow, AAC 320k.

## 10. Delivery
- One folder per project: `~/Desktop/<project>/` mirrored to `~/Movies/<project>/`, sorted 01_images (generated stills/sheets/moodboard) · 02_video-gen (AI clips) · 03_processed (postfx/edit frames) · 04_renders (intro/drafts/tests/chunks/final) · 05_source (logo, refs). Every material goes into its subfolder in both places the moment it exists, stat both; no loose Desktop files, no ad-hoc «-draft»/«-vibe» folders. Never use dot-prefixed tmp names (`.x.tmp.mp4`): macOS sets the `hidden` flag on them and it survives `mv`/`cp` → the owner sees «невидимый» file. Use `x.tmp.mp4`, and run `ls -lO` (no `hidden`) before saying it's delivered. Desktop is iCloud-synced and Finder sometimes hides new files — tell the owner the Movies path; `open -R` reveals it.
- Name versions clearly; tell the owner which files are stale. Agents can't delete (rm denied) — tell the owner what to delete.
- Avatar/extras from the tag: render crisp (4096 master → Lanczos → unsharp for small sizes), flat background, glyphs on an integer grid, legibility sheet at 40/98/200 px circles.

## 11. Reporting to the owner
Short Russian, no recap of process: what changed per moment, what's honestly weak, what's next, where the file is. One status line when he asks «а где» — path + Finder reveal.
