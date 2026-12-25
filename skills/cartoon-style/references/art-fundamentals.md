# Art fundamentals for the agent — rules plus how to measure them on a render

Read when: designing or judging a style, palette, line, composition, or any frame that "feels off" and you need to say why in numbers.
Tags: [S] from a cited source · [C] widely taught convention, no single authority found · [H] heuristic starting value: calibrate on the bench, record the calibrated number in NOTES.md.
Most numeric thresholds here are [H]. They are tripwires for review, not laws; a style may break one on purpose if NOTES.md says so.

## 0. Measurement conventions (use everywhere)
- Convert frames to **OKLab/OKLCH** for any perceptual number: L (0-1 lightness), C (chroma), h (hue angle) [S: Ottosson]. Never judge colour in raw RGB or HSV when comparing.
- Contrast ratio between two colours = (Lmax+0.05)/(Lmin+0.05) on WCAG relative luminance [S: WCAG]. Use it for "does A separate from B": >=3:1 clear, 1.5:1 subtle [H].
- Work at two sizes: full frame and **200 px tall thumbnail** (SKILL.md taste rule). A claim must hold on both.
- Frame-relative units: sizes as % of frame height (H), areas as % of frame pixels. Pixel widths are quoted at 1080p; scale by H/1080.
- Masks you need from the renderer (cheap, from passes): subject mask (object index), background mask, line-only layer, depth. Render them once per test frame.
- Squint filter = Gaussian blur sigma ~2% of H. What survives the squint is the design; what vanishes was detail.

## 1. Shape language and silhouette
Rules
- Circle/oval reads soft, friendly, safe; square/rectangle stable, strong, stubborn; triangle/diagonal dynamic, sharp, threatening [C; sources agree on the associations, none is a standard]. Choose one dominant family per character, one secondary for contrast, and one accent at most.
- Silhouette first: fill the subject solid black on white; if identity, pose and action do not read, no amount of interior detail will save it [S: shape-language guides].
- Keep gaps (negative space) between limbs and body readable; overlapping arms in front of the torso merge into one blob.
- Different characters need different silhouettes (distinct head shape + body mass + one signature feature), checked in a lineup.
- Interior detail must not carry identity: grayscale must still read [S].
Measure on a render
- Silhouette mask at 200 px tall: connected components == expected (no stray islands < 0.05% of area), solidity = area / convex-hull area. Readable posed characters usually sit 0.55-0.85; > 0.9 = blob, < 0.45 = fragmented [H].
- Lineup test: pairwise silhouette IoU (after scale-normalising to equal height, aligned at feet) < 0.6 between different characters [H].
- Smallest meaningful feature (eye, hand, prop) >= 1.5% of H at the intended shot scale and >= 3 px at the 200 px thumbnail [H]; otherwise enlarge or drop it.
- Shape-family dominance: share of major masses (>1% of silhouette area) whose fitted shape is rounded vs rectangular vs triangular; the dominant family should hold >= 60% [H].

## 2. Proportion, exaggeration, appeal
Rules
- Exaggerate to push reality toward a clearer idea; keep it restrained and balanced across elements, otherwise the result is confusing [S: twelve principles]. One primary exaggeration axis per style (head size, eye size, limb length, hand size, torso taper) and at most two secondary.
- Stylised head-to-body ratios cluster around 3-6 heads tall; 2-3 reads "chibi/toy"; ~7.5 is naturalistic [C]. Pick a number and keep it for the cast, vary within +/-15% for character [H].
- Push a chosen proportion 1.3-2x away from the naturalistic value; < 1.2x reads as a mistake, > 2.5x needs a deliberate reason [H].
- Avoid mirror-image twins: perfect left/right symmetry looks lifeless in poses (faces at rest may be near symmetric) [S: solid drawing].
- Appeal = the audience finds the character interesting and believable, villains included. Symmetrical or baby-like faces suit likable characters; complicated, hard-to-read faces reduce appeal [S: twelve principles]. Large eyes, large forehead vs small lower face, soft curves read cute [C].
- Stay original: take proportions from your own fingerprint (section 9), not from a known character.
Measure
- Ratios from a T-pose/front render: head height : total height, eye width : face width, hand length : face height, limb length : torso. Record in `character.json`; fail when a shot's measured pose-neutral ratios drift > 5% from the sheet [H].
- Pose asymmetry: mirror the silhouette, IoU with the original < 0.9 in action poses [H].

## 3. Line quality
Rules
- Hierarchy: thickest on outer contour, medium on major inner contours/creases, thinnest on detail and texture. Add weight where a front form overlaps a rear one, where an edge is in shadow or occlusion, at contact points [S: line-weight tutorials]. Foreground heavier, distance lighter [S].
- Keep to <= 4 distinct weights in one image [S: IBM illustration line style].
- Constant-width "clear line" is a legitimate alternative: uniform weight, flat colour, shading carried by colour not hatching, cast shadows often lighter rather than darker [S: ligne claire summaries]. Decide per style; never mix both logics in one frame.
- Taper: strokes thin toward free ends and thicken in the body; never end in a blunt block unless the style wants a stamp look [C].
- Line colour: pure black is one choice; darkened local colour (L - 0.25..0.35, same hue) is softer and usually prettier on flat colour [H].
- Closed shapes: gaps in outer contours read as errors; gaps in inner lines (highlight side) read as light [C].
Measure (line-only layer, 1080p)
- Width histogram by distance-transform of the line mask. Outer median 3-6 px, inner 1.5-3 px, detail 1-1.5 px; outer:inner ratio 1.5-3.0 [H]. Minimum line width >= 0.15% of H so it survives downscale to 480p [H].
- Distinct width clusters <= 4 (k-means on widths).
- Width stability across a 3-frame strip: median width change per line < 15% [H].
- Junk lines: line pixels outside any object's expected silhouette/crease set, or connected components < 8 px long > 0 -> fail. Line coverage 2-12% of the frame for "full line" styles [H].
- Dangling gaps: outer contour closed (flood-fill from outside stops at the contour) [H].

## 4. Value structure (notan and three-value grouping)
Rules
- Plan the picture as 2-3 large value masses before detail: light, middle, dark. Painters plan with three tones and ignore detail; merge similar-value neighbours into one mass ("shapewelding") [S: Gurney on Lovell].
- Notan = the picture as a two-value light/dark pattern; it must be attractive on its own, before colour [C].
- Unequal areas: one dominant value >= 50% of the frame, a second ~25-35%, the third small and used for emphasis; avoid thirds-of-thirds equal splits [C/H].
- The focal point gets the greatest value contrast in the picture (darkest dark next to lightest light) [C].
- Separate subject from background in value OR hue/chroma, not neither: mean L difference >= 0.15 OKLab, or contrast ratio >= 3:1 on the subject's edge band [H].
- Shadows are shapes: keep them as few connected masses, with clean edges, joined to cast-shadow shapes where possible.
Measure
- Quantise L into 3 bins (multi-Otsu). Report area % per bin; flag any bin < 5% (unused) or all within 25-40% (unstructured) [H].
- Mass count: connected components with area > 1% of frame, expect 3-12; islands < 0.1% of frame should total < 2% of area (noise) [H].
- Squint test: after blur sigma 2% H, the focal region (subject bbox) still holds the max local L-range of the frame.
- Thumbnail test: 200 px tall, convert to grayscale; subject silhouette still separable (edge-band contrast ratio >= 2:1) [H].
- Value range: 1st-99th percentile of L spans >= 0.55 for normal styles; low-key/high-key styles state their own range in NOTES.md [H].

## 5. Colour: temperature, harmony, saturation hierarchy, light vs shadow
Rules
- Harmony schemes (analogous, complementary, split-complementary, triadic, monochrome) are hue-arc patterns; pick one per style/sequence, and 1 neutral family. <= 3 hue families + neutrals per shot [C].
- Saturation hierarchy: most of the frame low-to-mid chroma, the highest chroma reserved for the focal point or story accent, in a small area (<= 10-15% of the frame) [C/H]. Equal saturation everywhere = no focal point.
- Warm vs cool temperature contrast strengthens the sense of light on top of value contrast [S: Gurney colour-temperature posts].
- Colour of light vs shadow: a shadow is not the lit colour darkened. Shadow takes the colour of the other light in the scene (sky/ground/bounce). Out of doors, upward-facing shadowed planes pick up cool sky, downward-facing planes pick up warm ground [S: Gurney]. Every surface mixes ALL the lights hitting it [S].
- Rule of thumb for stylised shadows: relative to the lit colour, shadow = L - 0.15..0.30, hue rotated 10-35 degrees toward the opposite temperature of the key, C x 0.9-1.2; never pure black [H; saturated-and-hue-shifted shadows are a common animation-lighting tip, second-hand source].
- Colour script: one small frame per sequence/beat giving key L, C, hue and light colour; abrupt palette changes suit drama or comedy, gradual ones smooth mood change [S: Blender Studio colour scripting, CGWire]. Muted/dark for low beats, brighter for high beats is a convention, not a law [S].
- Colour in a cartoon is a limited, designed palette: assign roles (base, shadow, light, accent, line, background, sky) and map assets onto roles (SKILL layer 4).
Measure
- OKLCH hue histogram (36 bins, weight by C): count peaks above 8% of mass -> <= 3 hue families; peaks' mutual angles identify the scheme (~180 complementary, 20-40 analogous) [H].
- Chroma map: top-5% C pixels should lie within the focal region and cover <= 15% of the frame [H].
- Palette fidelity: for palette-mapped styles, share of pixels within dE_OK <= 0.03 of a palette entry >= 90% (excluding gradients intended by shading ramp and post grain) [H]. Distinct colour clusters (k-means, merge at dE_OK 0.03) <= ~12-16 for flat styles [H].
- Shadow rule check: sample matching lit/shadow pairs from the shading AOV; report dL, dh, dC per material role; dL in [0.15,0.30], |dh| in [10,35] deg, no pure black (L >= 0.12) [H].
- Colour-script check: shot mean L/C/h vs sequence key within dL 0.08, dC 0.04, dh 20 deg [H].
- Display sanity: palette HEX must come out near the HEX (see `3d-stylization.md` colour management warning).

## 6. Composition
Rules
- One focal point. It wins by combining several hierarchy tools: value contrast, chroma, size, isolation (empty space around), edge sharpness/detail density, direction of lines [S: composition guides]. Visual weight grows with size, bright colour, high contrast, saturation, texture, focus [S].
- Leading lines (real or implied) converge on the focal point; converging perspective lines add depth [S]. Framing devices (arches, foliage, windows) hold attention but must lead the eye in, not trap it [S].
- Thirds/centre are placement sanity checks, not laws; symmetrical centred layouts are fine when intentional [C].
- Give looking/moving subjects space in front (lead room); avoid tangents (edges that kiss the frame edge or another silhouette) [C].
- Keep important content inside the central 90% of the frame (safe margin) [H].
- Background supports: less contrast and detail than the subject, never competing with the focal point [C].
Measure
- Local-contrast saliency: compute per-block (5% of H) L range + chroma range; the maximum block must fall inside the subject bbox; subject block contrast >= 1.5x frame median [H].
- Edge-density map: border 20% density <= 60% of the centre's density, unless the style is deliberately all-over [H].
- Subject centroid within +/- 8% of a thirds intersection or the centre line; report which [H].
- Edge-touch test: subject mask touches the frame edge only where intended (crops listed in shot data).
- Tangent detector: pairs of contour points from different objects closer than 2 px over > 5% of the contour length -> warn [H].
- Depth separation: foreground/mid/background mean L differ by >= 0.08 each, or hue/chroma steps carry the separation [H].

## 7. Simplification: what to leave out
- Every mark must earn its place: it describes form, material, depth, or story. Otherwise delete.
- Keep detail density hierarchical: highest at the focal point, medium on the secondary subject, lowest at the periphery/background. Detail shapes that are smaller than 2x the minimum line width are noise: remove or merge.
- Texture/pattern only where it explains a material and only as large as the style's marks; do not tile fine noise everywhere.
- Merge small same-value shapes into a mass; replace many small objects with one grouped silhouette.
- Test by subtraction: remove a layer (texture, then secondary lines, then rim); if the image still reads equally well, the layer was decoration.
Measure
- Detail budget: edge pixels / frame pixels (line + shading boundaries): flat styles 3-10%, painterly 8-20% [H]; background <= 50% of subject-region density [H].
- Entropy of the 8-bit L channel after 3-level quantisation should be low (< 1.5 bits) for cel styles [H].
- Shape count: connected same-colour regions > 0.05% area per shot <= ~150 for flat styles [H].
- Subtraction test automated: re-render without layer X, compute SSIM on the 200 px thumbnail; SSIM > 0.97 means layer X contributes nothing visible at thumbnail scale [H].

## 8. Appeal checklist (final pass)
1. Reads at 200 px (silhouette, face, action). 2. One idea per style; layers agree. 3. One focal point, clear first read. 4. No pure-black dead shadows, no unmotivated noise. 5. Warm/cool and value structure intentional. 6. Shapes feel designed (a dominant family, repeated rhythms, varied sizes: big/medium/small). 7. Edges: a mix of hard and soft where the style allows. 8. The frame is pleasant with the sound off and the colour off (grayscale).

## 9. Staying original
- Build the style from independent axes: shape family, proportion rule, line logic (uniform vs hierarchy; colour of line), shading steps, palette logic (scheme + saturation hierarchy + shadow rule), texture, light, post. A style is the combination; copying one axis from anywhere is normal, copying the combination is not.
- Reference ledger in NOTES.md: for each reference, record only the measured quality bar taken (e.g. "outer:inner line 2:1"), never "make it like X".
- Originality gate: compute the style fingerprint (line median px, outer:inner ratio, shading steps, shadow dL/dh, chroma percentile, hue families, value masses, edge density) and require >= 3 layers to differ materially from every existing style in `styles/` and from the neutral base.

## 10. Checks an agent can run (summary)
`metrics.py` should produce per frame: silhouette solidity + IoU lineup; thumbnail grayscale separation; line width histogram and distinct widths; 3-bin value areas, mass count, noise-island area; hue peaks, chroma-top5% location, palette fidelity, shadow dL/dh/dC; saliency peak inside subject; border vs centre edge density; detail budget; subtraction SSIM. Write results into the manifest `metrics`; fail items outside tolerance unless NOTES.md lists a justified override.

## Sources
- Gurney, three-value study (Lovell): https://gurneyjourney.blogspot.com/2008/06/three-value-study.html [read]
- Gurney, colour temperature in shadow: https://gurneyjourney.blogspot.com/2014/05/color-temperature-in-shadow-out-of-doors.html [snippet]
- Gurney, induced colour: https://gurneyjourney.blogspot.com/2008/05/induced-color.html [snippet]
- Twelve basic principles (solid drawing, appeal, exaggeration, staging): https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation [read]
- Shape language: https://blog.cg-wire.com/character-shape-language/ , https://rocketbrush.com/blog/shape-language-in-game-character-design-how-to-make-characters-readable-and-consistent [snippets]
- Line weight: https://tips.clip-studio.com/en-us/articles/3772 , https://www.ibm.com/design/language/illustration/line-style/design/ , https://cursa.app/en/page/digital-drawing-on-a-tablet-clean-line-art-techniques-line-weight-tapers-and-corners [snippets; secondary tutorials]
- Ligne claire: https://en.wikipedia.org/wiki/Ligne_claire [snippet]
- Colour scripts: https://studio.blender.org/blog/color-scripting/ [snippet; page 403], https://animation.binus.ac.id/2025/12/09/lighting-keys-and-the-power-of-color-scripting/ [snippet]
- Composition and visual weight: https://www.adobe.com/creativecloud/photography/discover/emphasis-in-photography.html , https://mediasmarts.ca/digital-media-literacy/general-information/visual-media/guiding-eye-visual-media [snippets; photography-oriented]
- OKLab: https://bottosson.github.io/posts/oklab/ [M]
- WCAG contrast ratio definition: https://www.w3.org/TR/WCAG21/#dfn-contrast-ratio [M]
