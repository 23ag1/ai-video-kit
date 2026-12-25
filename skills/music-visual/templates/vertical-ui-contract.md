# Vertical UI contract (frontend-quality level 2) — ONE scale for every real-UI scene in the 1080×1920 cut

Owner: «все размеры согласуй, все веб-страницы нормально адаптируй, используй наши правила для фронта». Today the UI scenes use different scales (c1 thread tiny, c2 Chrome/toasts small, c3 thread/desktop small, c5 profile 2×). Unify to this contract. Rules from github.com/23ag1/frontend-quality (cloned at <tmp>): contract first, then mechanical checks before "done".

## Tokens (screen px at 1080×1920)
- Page/viewport model: every web page is laid out as a real NARROW page 450 css px wide (mobile-like reflow: single column, avatar above form, wrapped lines, no horizontal scroll) and shown at 2.0× → 900 screen px content width.
- Type scale (screen px): body 26 (13 css), meta/timestamps/labels 20 (10 css), small print 18 (9 css, minimum — nothing readable below 18), headings 32–36 (16–18 css), page title 40–44.
- Browser/app chrome (tabs, URL bar, title bars, menus): native proportions at 2.0× (macOS Chrome tab bar ≈ 76 px, URL bar text 22–24 px; XP title bar 2× Luna; Win98 dialogs 2×; Bitcoin Core Qt 2×; Terminal mono 22–24 px).
- Cursor: native arrow/hand at 2.0× (≈ 36–40 px tall).

## Geometry
- Active window band: outer x 40–1040 (1000 px incl. chrome/border), inner content x 60–960. Readable text only inside x 60–960, y 220–1500 (platform overlays outside).
- Vertical fill: window top at y ≈ 170–200; the window/page continues to the bottom edge (or ≥ y 1760) with REAL in-world content (more posts, rows, list items, transactions, rules, comments). Below y 1500 content may be non-critical but never empty background. No empty wallpaper/black area larger than ~6% of the frame in UI scenes.
- Desktops (macOS / Win98 / XP): the active window occupies the band; other windows stack behind with ~24 px offsets; wallpaper only as edge peeks ≤ 60 px.
- Camera: framing on the active region with gentle moves; never pans text past the safe lines; never crops a heading by the frame edge.

## Consistency (verify-consistency spirit)
- The same thread markup (s_thread / c3_thread) looks identical in c1, c2 hand-off and c3: same type sizes, same column x 60–960, same colours.
- The same macOS Chrome window chrome in c2 (crypto/login) and c3 (saves): same tab bar/URL bar size.
- Hand-offs across chunk seams are continuous (c2→c3 thread at 29.90–30.0; skull lunge etc.).

## Mechanical checks before "done"
1. Every HTML page you render (e.g. assets/c5/prof/profile_m.html, any page HTML): run
   `node <FQ>/scripts/verify-ui.mjs --url file://<page> ` (or via the local server http://localhost:8431/...) at width 450 — fix overlaps, text escaping boxes, horizontal scroll, text below minimum size. (FQ = the cloned skills/frontend-quality dir; run `npm i` there once if node_modules missing.) Report the result lines.
2. Frame audit: for 3 frames per UI scene, measure (a) the smallest readable glyph height (≥ 18 px), (b) the bounding box of readable text (inside x 60–960 / y 220–1500), (c) empty-background fraction (≤ 6%). Script it (python/opencv on the rendered JPGs is fine) and report numbers per scene.
3. Landscape unchanged: 2 frames per scene diff vs render6/full13 = 0 (or noise).
