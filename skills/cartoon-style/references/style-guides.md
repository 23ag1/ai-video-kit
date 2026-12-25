# Style guides — how studios document a look, and the template for `styles/<name>/NOTES.md`

Read when: writing or reviewing a style's NOTES.md, building sheets for the owner, or deciding what a downstream stage must obey.
Tags: [S] cited source · [C] widely used convention · [H] heuristic, calibrate.
Scope: picture-making only (look, characters' look rules, light, colour, lines, post). Story/sound/edit are not documented here.

## 1. What a style guide is for
- A style guide compiles the approved design material into one reference so every artist produces the same look; it often holds model sheets, background and colour guides, and rules for any type/logos [S: Wikipedia model sheet]. It is made during concept/pre-production, before expensive work, to solve design problems early [S].
- Output = decisions + proof (renders) + tests. The reader is the next stage's code and the owner's eyes. A style that exists only as adjectives cannot be checked.
- Studios publish them as production documents; the Blender Studio published a style guide for an open movie (page returned 403 to the fetcher, so structure was not read; treat its existence as a pointer only): https://studio.blender.org/blog/sprite-fright-style-guide
- Never write a guide that says "like <existing title>". Refer to measurable properties only.

## 2. The standard parts (studio vocabulary -> our files)
| Part | Content | Why it matters | Ours |
|---|---|---|---|
| Intent / pillars | mood, audience, 1-sentence fingerprint, must/never | keeps every decision on one idea | NOTES §1-2 |
| Shape language | dominant shape family, proportion rules, silhouette rules | readability + cast consistency | NOTES §4 Form |
| Line spec | method, widths per role, taper, colour, behaviour at distance | the most recognisable layer | §4 Line + calibration table |
| Shading spec | model, steps, thresholds, shadow colour rule, rim, spec | form description | §4 Shading |
| Palette | HEX list with roles and proportions, forbidden colours | colour discipline | §5 |
| Colour script | per sequence/mood key colours and values [S: purpose = map the emotional arc through colour; abrupt changes suit drama/comedy, gradual shifts build mood change] | pacing of look | §7 |
| Lighting keys | rig presets by time of day/mood with ratios and directions [S: light direction, shadow hardness, atmosphere per shot/sequence] | lighting continuity | §8 |
| Model sheet set | turnaround (front, 3/4, side, back), expression sheet, pose/silhouette sheet, colour sheet with labelled codes, props with scale, annotations [S: CGWire] | on-model drawing; shared by every department | stage 2 `character.json`; style contributes the "style turnaround" test (below) |
| Do / Don't sheets | paired renders: correct vs common failure | fastest way to communicate limits | §6 |
| Backgrounds | simplification level, depth/haze, ground treatment | foreground/background harmony | §4 Space |
| Failure catalogue | known artefacts and their fixes | stops regressions | §9 |

## 3. Sheets the bench should produce (standardised so styles are comparable)
1. **Sheet A (SKILL.md)**: wide, medium, close-up head, props/background detail, 3-frame motion strip.
2. **Style turnaround**: the same test character/prop at 4 camera angles (front, 3/4, side, back) under one fixed light: proves shading and lines hold as view changes (the turnaround's purpose is to solve problems before animation [S]).
3. **Lighting keys**: same subject under the rig presets (day, golden hour, night, tension), identical camera: proves palette/ramp survive light changes.
4. **Do/Don't pairs**: for each of the 3 "never" traits one rendered counter-example next to the correct frame.
5. **Line-at-distance strip**: subject at 4 distances (close, medium, far, tiny) showing line width and readability.
6. **Silhouette + thumbnail strip**: black fill and 200 px thumbnail of each hero frame (readability test).
7. **Palette chip sheet**: each palette role rendered as a flat swatch next to the same colour as it comes out lit/shadowed (proves colour management).
8. **Colour-script strip** (8-12 small frames) once a style is meant for a film, not only a test.
Each sheet carries a footer: style name, version, sha256 of style.json, Blender version, date.

## 4. Template: `styles/<name>/NOTES.md` (copy this skeleton)
```
# <name> — NOTES
status: draft|checked|shown|approved|locked   version: v001   round: 1/3
style.json sha256: <...>   bench scene: <version>   blender: 5.2.1   date: <...>

## 1. Intent (one paragraph)
Mood, audience, what makes it recognisable in ONE frame. Fingerprint sentence: "<...>".
No existing titles/studios named.

## 2. Must (3-5) / Never (3)
- Must: ... (each testable: name the metric)
- Never: ... (each with a Don't render in sheets)

## 3. One-idea check
The single idea; list the layers that serve it; list any layer that contradicts it and why it stays or goes.

## 4. Layer decisions
| Layer | Decision | Numbers (units) | Why | Test |
| Form | proportion dials, simplification, bevel | head x, eye x, bevel % | ... | silhouette solidity, lineup IoU |
| Line | method, widths outer/inner/detail px@1080p, taper, colour, distance rule | 4.5/2.2/1.2 px; screen-const | ... | width histogram, strip stability |
| Shading | model, steps, thresholds, softness, rim, spec | 3 steps @0.25/0.65 soft 0.01 | ... | ramp test |
| Colour | palette ref, shadow rule, saturation hierarchy | dL -0.2, dh +25, C top5% <=12% | ... | palette fidelity |
| Materials/texture | roles, overlay, contrast | paper +/-4% L | ... | swim test |
| Light | rig preset, ratios, key dir | 3:1, key 45/35 deg | ... | key-dir constancy |
| Space | sky, haze, DoF, background treatment | haze colour, start/end | ... | depth separation dL |
| Post | grade, bloom, painterly, grain, fps feel | Kuwahara 3 px | ... | order check |

## 5. Palette (roles)
| Role | HEX | OKLCH | Share of frame | Notes |
base / shadow / light / accent / line / background / sky / forbidden

## 6. Do / Don't pairs
For each failure: image paths (correct, wrong), one-line rule, metric that detects it.

## 7. Colour script
Per mood or sequence key: mean L, mean C, dominant hue, light colour, grade values; transition rule (abrupt/gradual).

## 8. Lighting keys
Presets: name, key/fill/rim ratio, directions (deg), colours/temperature, shadow softness, ambient colour.

## 9. Known failure modes and guards
Boil, terminator wobble, line pop, aliasing, banding, shower-door; guard parameter for each.

## 10. Check results (auto-filled by bench)
| Metric | Threshold | Measured | Pass | Override reason |

## 11. Scores (1-10 per layer) + taste check
Per-layer scores; "pleasant and recognisable at 200 px thumbnail": yes/no; owner decision + date.

## 12. Originality statement
Axes chosen (shape family, line logic, shading steps, palette logic, texture, light, post). Nearest existing style in styles/ and the layers that differ (>= 3). Reference ledger: what measured quality bar was taken from what (no recipes, no titles).

## 13. Downstream contracts
What stages 2-5 must obey: min feature size, silhouette rules, allowed palette roles, line widths per distance, light presets allowed, forbidden effects, how to call apply_style.

## 14. Credits and licences
Assets, fonts, textures with licence and source (also in CREDITS.txt).
```

## 5. Writing rules for the guide's content
- Every adjective gets a number or a pair of renders. "Soft shadows" -> "shadow edge softness 0.08 ramp width; rendered in sheet 3".
- State the contradiction you rejected: the layer you could have chosen and why not (this is what stops drift in later rounds).
- Record what changed per round (layer, value, before->after, effect on metrics). Max 3 rounds per visual detail, then show the owner.
- Do/Don't pairs must differ in ONE variable so the rule is clear.
- Pin versions: any change to style.json increments the version and re-runs the checks; dependants become `stale`.
- Keep the guide short enough to read in 10 minutes; push raw metrics to `metrics.json`.

## 6. Checks an agent can run
1. Lint NOTES.md: all 14 headings present; status/version/sha header present; sha equals current style.json hash.
2. Must/Never counts: 3-5 Must, exactly 3 Never; each Must names a metric key that exists in the bench output; each Never links an existing Don't image.
3. Palette table: >= 6 roles incl. base, shadow, light, line, background, forbidden; all HEX valid (`^#[0-9a-fA-F]{6}$`); shares sum to ~100% (+/-5).
4. Layer table: all 8 layers filled; every numeric cell has a unit; no empty "Test" cell.
5. Sheets present: A, turnaround, keys, Do/Don't, line-at-distance, silhouette/thumbnail, palette chips (files exist, footer hash matches).
6. Metrics table: every row has threshold and measured value; failures have an override reason.
7. Banned-names lint: grep NOTES.md against `references/banned-titles.txt` (a list of film/show/studio names kept by the owner or agent); zero hits. Also reject phrases "like <Capitalised Name>", "in the style of", "copy".
8. Originality gate: fingerprint vector (line median px, outer:inner ratio, shading steps, shadow dL/dh, chroma top-5%, hue families, value masses, edge density) differs materially (>= 3 layers) from every other `styles/*/style.json`; report the nearest style.
9. Round counter: the change log shows <= 3 rounds per detail before the "shown" status.
10. Thumbnail gate: sheet A thumbnails exist at 200 px and pass the silhouette + value-group checks in `art-fundamentals.md` §1 and §4.

## Sources
- Model sheet / style guide definition: https://Www.wikipedia.org/wiki/Model_sheet [snippet]
- Character sheet components and consistency rules: https://blog.cg-wire.com/character-sheet-animation [read]
- Colour scripting: https://studio.blender.org/blog/color-scripting/ [snippet; page 403]; https://animation.binus.ac.id/2025/12/09/lighting-keys-and-the-power-of-color-scripting/ [snippet; student/teaching source]
- Style guide of an open movie (title only; page 403): https://studio.blender.org/blog/sprite-fright-style-guide
- Model sheet practice: https://www.clipstudio.net/how-to-draw/archives/164740 , https://wherecreativityworks.com/model-sheets/ [snippets]
- Production gates and review rounds: https://blog.cg-wire.com/stages-of-an-animation-production-or-how-to-better-anticipate-problems/ [read]
