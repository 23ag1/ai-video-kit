---
name: calligraphy
description: Write any single Latin word as flourished script lettering (tattoo/Spencerian style with large interlocking ovals) and output a smooth vector SVG, with no font and no reference image. Use when the owner asks for a calligraphic word, script lettering, a flourished title, or says "напиши каллиграфией".
---

# Flourished script lettering

Run the engine, look at the candidates, pick by eye. The score filters defects; it does not judge taste.

```bash
~/.claude/skills/calligraphy/scripts/write.sh OUT_DIR Word
```

`SEEDS=1500 TOP=3` control the search. First run creates `.venv` and installs numpy, scipy, pillow.
Output: `OUT_DIR/Word_0.svg` and `.png`, one per composition scheme (the first differs from word to word), plus `OUT_DIR/sheet.png`.

## Workflow

1. Run with `TOP=3`, read `sheet.png`, choose the best by eye. Top score is often not the prettiest.
2. Check the word reads, stems flow into ovals with no knee, the tail has no tight curl.
3. Open the chosen SVG itself, not just the PNG preview. On macOS, `qlmanage -t` crops to a square, so wrap it in a square viewBox first.
4. Tell the owner honestly what is weak. This is below a master letterer's work.

## Scope

- One Latin word, first letter capital or all lowercase. Spaces, digits, punctuation and Cyrillic stop with a clear error.
- A second capital inside a word is not supported.
- Default colour `COLOR` and proportions `XH, SLANT, STRETCH, GAP, HAIR, SHADE` are constants in `scripts/engine.py`.

## How it works

- `letters.py`, `letters2.py`: lowercase as pen movements. `caps2.py`: capitals drawn whole with their ovals, in page space. `caps.py` is the older fallback set, used only by letters missing from `caps2.py`.
- `engine.py`: pointed-pen model. Width comes from stroke direction: pressed along the slant, hairline otherwise.
- Curves: the big oval and the tail grow out of a straight stem as true ellipses, by integrating curvature, starting on the oval's flat side so the turn is long and even. Never stretch hand-placed points. Fairing (`engine.fair`) stays light: strong fairing rings around tight turns and bends straight stems into waves. `compose.unnatural` rejects elbows and waves. Width is capped by the turn radius, pressed ends are cut along a horizontal, free ends fade.
- `compose.py`: random search within five schemes (`ARCHES`), taken from the references: classic (ovals low, tail under), slant (long oval along the slant, Nostalgia), wrap (one line round the word, Devotion), top (flat oval from the capital, Godspeed), rise (tail curls over the word's end, Aeternum). Each `Word_k` is a different scheme. A scheme far below the word's best never comes first.

## Lessons from the owner's review

- Nothing floats: every flourish grows out of a letter as one continuous line. Two shaded strokes never cross; lines cross openly. These are penmen's rules, and the search scores them.
- No kinks, wobbles or stubs at any zoom. Check the real SVG close up, not only the PNG sheet.
- Style references: steep slant, sharp cut stems, tiny lowercase, several interlocking ovals forming one figure.
- A capital must be drawn as a figure including its ovals. A letter skeleton with attached arcs gets unreadable at this slant.
- Plain rounded script reads as "primitive", the owner rejected it.
- Capitals must read. Their own thin strokes are heavier than a true hairline (`engine.CAP_HAIR`), the big oval keeps a true hairline. Bars are drawn right to left so the pen presses them.
- Letters that share a silhouette need different structures, not thicker strokes. Only J, G and Y descend; F, I, T have a foot turning right with the oval's tip running under it; Z is bar, diagonal, foot, with the foot running into the oval; V and W have straight stems ending in a narrow turn, their rising arms heavier through the stroke's `lift` (5th item of a stroke tuple).
- Never butt two cut strokes together at a base. The owner's verdict: "от руки так не пишут". A hand makes one movement: down, pressure released, narrow turn, hairline up. Draw that as one stroke.
- Z and lowercase z are one movement too; B, R and K ease into a narrow turn at the waist. In lowercase x only one stroke is pressed, the other is a thin crossing hairline. Lowercase z is still the weakest letter: smooth, but it closes up towards a loop at this slant.
- A thin stroke's cut end goes inside the stem it joins, or a step shows at the corner when zoomed. Two collinear cut ends leave a white seam: make them one stroke.
- A nib opens gradually: pressure grows at `engine.ATTACK` per sample, it never starts at full width after a reversal. Tops of `o` and the bowl are a small rounded turn. The owner rejected blunt ends there: "не как от ручки".
- Ink unevenness lives only near stroke ends (`INK_ZONE`, `INK_AMP`) and on the edge of flat cuts (`CUT_EDGE`), in the outline, seeded by position so it is repeatable. Keep it small: visible when zoomed, not at reading size.
- Real letterforms: `~/Desktop/calligraphy-engine/books/`. Best page is Zaner's capitals plate, `lessonsinornamen00zane.pdf` PDF page 82 (printed 78, rotated). `Zanerian_Script_Cuts.pdf` page 24 has a monoline alphabet, pages 18-20 large headings. Take the structure of a letter from these, never hand-placed guesses. C, D, I, O, Q, W follow Zaner: `O` has an eye and an exit flick, `I` is a tall narrow loop with no bar, `C` a small top loop and an open bowl, `D` a bowl crossing the stem at the base.
- Design round letters square and slant them with `caps2.sl`. A stroke that owns the big oval has to start above the cut line (y > .1), or `compose` cuts at its first point and grows the oval from the wrong place.
- All capitals are now compared with Zaner. E, K, P, R, U, V, Y follow his structure: `U` has a turn at the base and a separate thin second stem and does not descend, `Y` is the same top with a descender, `P` closes its bowl across the stem, `R` and `K` legs swing below the line, `V` ends in a soft flick.
- The book is not always right for this slant. Zaner's G, J and X were tried and read worse (0 of 2 readers on each), so the older forms stayed. His loop-topped J was confused with I, and his two-part X flattens into a K at slant 1.55. A, B, F, H, L, M, N, S, T, Z differ from him or match loosely and were left, since they read.
- Measure capital legibility blind: shuffled sheets read by agents against a key, at least two reads, since one is noise. Last measured set (with Zaner's G, J, X, since reverted): 14/26 and 20/26. The installed set has not been measured. Reads vary a lot. I, O and Q remain unreliable. Check by eye when a word starts with one.
