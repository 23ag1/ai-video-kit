# Vertical 9:16 version (TikTok / Reels) — brief for every chunk owner

Owner approved the 1080p horizontal cut (render6/full13 = the reference for content and timing). Now a vertical 1080×1920, 60 fps version. NOT a centre crop — recompose each scene for portrait, same content, same timing, same hits.

Rules
- Render via the same scripts with w=1080 h=1920 (layouts scale with W/1920 — in portrait that makes things tiny; you must add a portrait layout path: e.g. `const portrait = H > W` and per-scene framing). Never change the landscape output (re-render 2 landscape frames per scene at the end and diff vs full13 to prove it).
- Platform safe zones: keep key text/faces/hero objects inside x 60–960, y 220–1500 (top ~11% = status/search, bottom ~22% = caption/buttons, right ~10% = like/comment icons). Backgrounds fill the full 1080×1920 — never black bars, never letterbox.
- NOTHING readable crosses the safe lines or the frame edge (owner: «вылезает много что»). Reflow UI pages to a phone-width layout (~880 px wide at ~1.7×: avatar above form, single column, wrapped lines) instead of panning a desktop-width page.
- Real UIs (browser, forum, Bitcoin Core, XP messenger, profile, terminal, desktops): keep NATIVE UI scale (same px text size relative to 1080 width as landscape relative to 1920 is too small) → use a phone-legible scale: UI rendered so body text is ~1.6–1.8× its landscape on-screen size, camera framing on the active region (the same region the landscape camera features), following the action. Fill the frame vertically with real content (more rows/posts/list items, or stack windows), not empty space.
- Photo plates: choose a portrait crop per shot with the subject inside the safe zone (hood figure, hands gap, stairs). Where a plate is too narrow/low-res for portrait, extend with the plate's own continuation (generate an outpaint only if necessary: local ComfyUI Z-Image GGUF Q8, no downloads) or use a tighter crop.
- ASCII 3D (skull, padlock, spider, capsule, globe, heart): adjust camera/fov so the object fills the portrait frame; constant cell size rules unchanged; nothing clipped except deliberate lunges.
- Full-screen type (ПРИНЦ, ЕБАНЫЙ laser, ОТБРОС, БАБЛО, WEB 2.0, badge, tag 23AG): stack/re-break words for portrait where needed (e.g. «WEB / 2.0», «23 / AG» — the tag stays the same glyph style), sized to the safe zone width.
- Hands GIF (Creation of Adam, horizontal composition): rotate the composition to vertical (his hand from the top, the real hand from the bottom) or tighter crop on the gap — keep the gap readable.
- Same hits, same accents, no new content. Text never shakes.

Process (hard limits)
1. One implementation pass for your range.
2. Stills: 8–12 portrait stills of your key moments → qa4/vertical/<chunk>/ + _sheet.jpg (sheet of portrait frames side by side). Self-check against the rules. STOP and report; wait for go.
3. After go: render your range at 1080×1920 into render8/vert/<chunk>/ (frame numbers = same as full13), verify frame count, prove landscape unchanged (2 diffs per scene), report. The coordinator assembles and encodes.
