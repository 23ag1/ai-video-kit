# Final sync pass — brief for every chunk owner (owner: «разложи до самых мелких деталей попадание в бит; долго не меняющийся кадр — накинь глитчи или эффекты из Ornament; динамика и смена нужны; проверь инверсии; финальное ревью, чтобы было идеально»)

Source of truth: qa4/final/report.md (+ events.json, strips/). Re-run: `~/comfyui/.venv/bin/python qa4/final/analyze.py` (≈5 s, cached).

For YOUR time range only:
1. OFF-BEAT: every cut/flash listed as OFF-BEAT → move it to the nearest real onset (1 frame before the transient). If it was deliberately on a word that the tool mis-assigned, check by ear/onset curve and keep, noting why.
2. MISSED HITS: for strong kicks and strong snares with no visible event, add ONE measured, scene-appropriate accent (cut, Ornament-treatment flip, glitch tear/RGB split 1–2 frames, camera jolt, UI action). Not on every snare — prioritise kicks and loud snares; one idea per hit; no uniform zoom-pulse+shake.
3. STATIC stretches (>0.5 s with onsets inside): make them change on the onsets — treatment flips (Ornament exports where they exist; Ornament API is DOWN (502), so for missing ones use in-engine Газета/Гравюра/Ксерокс-style treatments), glitch accents, camera moves, UI actions. A deliberate freeze (e.g. CONTINUE frozen on «живой», final tag hold) stays frozen in content but gets CRT/glitch life on the hits.
4. INVERSIONS / hue flips: keep only deliberate impact inversions on real hits; no colour turning wrong (red→cyan). Nothing accidental.
5. Frame must be full at all times — no black edge bars from camera shake (overscan the content).
6. Don't change approved content/ideas; only timing, accents and life.
7. Render only changed frames into a NEW dir, ln -sfn into render6/full13 within your range, re-run analyze.py, and report: before/after counts for your range (OFF-BEAT / strong MISSED / STATIC), a strip image of 6–10 representative fixed moments, and anything you deliberately left. No full-film encode (the coordinator does it). rm is denied.
8. Resolution independence for the upcoming 4K master: while you're in the code, make sure every pixel constant in your scenes scales with W/1920 (canvas sized by W,H). Test 3 frames of your range at w=3840 h=2160 (frames script args) and fix anything that breaks. Report the result.
