# Murmuration (2026-10-16)

A 34.5 s film, 1920×1080, 60 fps: ASCII birds from the 23ag.one homepage `.sky` gather,
land in the cells of the `#bigwm` watermark "23AG", lift off, and the last one becomes the dot in "23ag.one".

- `film.html` — the whole film. Every frame is a pure function of `t` (no simulation state).
  `?t=12` draws one frame, `?render=1` waits for `FILM.renderFrame(t, K)`, no query plays it live.
- `render.mjs` — Playwright + ffmpeg, frames go through a pipe, nothing is written to disk.
  `node render.mjs stills 5 12 21` · `node render.mjs film out.mp4 1 0 17.5` · `node render.mjs cues cues.json`
- `sound.py cues.json sound.wav` — sound synthesised from cues (flock size and position, flaps of near birds, landings).
- `build_page.py` — the live page (needs `sound.m4a`), published at (приватная страница автора, ссылка убрана)
- Assemble: render in two halves (0–17.5, 17.5–34.5), `ffmpeg -f concat` + `sound.wav` → mp4.

Limits on this box: 4 cores, ~1 GB free RAM. One full-length render with ffmpeg `-preset slow` reached
730 MB and earlyoom killed Chromium — hence `-threads 2 -x264-params rc-lookahead=20` and two halves.
Times New Roman is linked from msttcorefonts, not copied — do not publish the .ttf.
