# Pitfalls: rules learned from real failures

Read this before any big change and again when an element keeps failing. Every rule below came from a
mistake that was actually made (mostly on the Mid-Autumn reference, the rain market and the Ma Yuan study
`examples/tage`). Format: rule — reason. "False words" (marks that read as something unintended) are collected
in one table near the end.

---

## 1. Process
- **Study before inventing.** Research the canon (Guo Xi, Xie He; MoXi, Curtis, Bousseau, Lingdong Huang's
  shan-shui-inf) and look at real paintings of the motif — three real 墨竹 fixed bamboo in one round where
  parameter tweaking had failed for many.
- **Crop the master's motif large before building it** (`sips -c` works without PIL) and copy its
  *construction*, not its silhouette — motifs built from a verbal idea ("pollarded willow", "rock") were wrong
  constructions that no tuning could save. Compare your crop and the master's at the same size; full frame hides it.
- **Motif study before multiplying** — one bad umbrella × 40 = a crowd of pebbles and pies.
- **When an element fails twice, stop tweaking: go back to the reference and rebuild the construction** —
  the willow and the near rocks each burned 4+ rounds tuning the wrong construction.
- **Simplest approach first.** Every elaborate trunk (contours + bark + knots + fork pieces) read worse than the
  plain recipe that already worked for the crown.
- **Read the complaint AND its screenshot.** The screenshot may show the GOOD example ("why are these fine and
  that is bad"); re-read or ask before rewriting what the user liked. "It is a stick" was about shape, not texture.
- **Keep what the user likes.** When fixing A, don't move B they praised; a change made to serve an element
  (a poem) is reverted when that element goes.
- **Change one thing, then look** — overcorrection both ways (sparse → overgrown, grey → empty, rocks → reeds).
- **Critique top-down, harshly, before the user does** — composition before detail: four detail rounds polished
  a ladder composition nobody had questioned.
- **Fix systemically** — haze, palette and softness as global rules keep new objects consistent.
- **Verify zoomed AND full frame** every round: beads, stitching, halos, floating boats, stray dots are invisible
  full-frame; after every local fix re-check the whole picture at thumbnail size and at the user's own viewport
  (an enlarged rock overran the composition; a new element over the figures made "eyes").
- **Screenshots lie:** right after a JS change the in-app browser may return a stale frame — take a second one.
  A hidden browser pane pauses `requestAnimationFrame` (animation frozen, screenshots stale) — keep it visible.
  Emulated viewports crop the page — use the real pane size. Inspection switches: `?s=3` (render scale),
  `?t=5` (freeze reveal), `?still` (skip reveal).
- **Painting over tooling** — no export buttons or UI unless asked; keep the project in a real folder under git.

## 2. Composition & tone
- **No fences, no ladders, for ANY subject** — evenly spaced similar peaks, or a street down the middle between
  mirrored rows of equal roof blocks, read as CG. Host/guest masses, a void, asymmetry; gate on a notan sketch.
- **Earn the void** — an interlocking edge, forms dissolving toward it with lost edges, no stray scraps in it.
- **After cleaning up, fill emptiness with depth, not objects** (pale far ranges, distant trees, a sail, a
  pagoda on a crest) — removing noise also removed fullness.
- **Check the masses in the notan, not the lines:** hetang's lower half held three stems and a small pod — lines only,
  so the picture hung from its top-right host. A pale far mass on the diagonal (a floating leaf, cut by the edge)
  answered it; the remaining corner then reads as water, not as a hole.
- **Don't park the subject dead centre** — put the boat in the moon's glitter path, on a diagonal with the building.
- **One text per picture** — plum + big title + poem columns + two seals + pagoda in one corner = crowded;
  title + poem = "too heavy". Title + one seal.
- **Grey mush:** every veil justified alone kills the range together (haze .36 + two mist bands + desaturation
  .7 + blur + halo). Working values: haze ~.24, mist ~.3, saturation ~.85, real blacks near, paper-white moon.
- **Value range beats detail** — a flat-glazed slab with texture stamps is cardboard; model with tone.
- **Moon: 烘云托月** — bare paper disc, wash ring around it; never grey on grey or a neon rim.
- **Sky:** isotropic blotchy cloud washes with definite edges, most sky left paper — stretched fbm
  (x·.0025, y·.011) reads as brushed metal.
- **Water:** paper + faint reflection + a few tapered ripple strokes + glints — per-row offsets read as scan lines.
- **Haze/mist placement:** haze as a function of (x, y), masked out of the title column (a y-band left top tiers
  crisp and veiled glyphs); mist at deck/water level, never across the main facade.
- **Colour:** red only on accents (plum, umbrella, seal) — the only saturated colour pulls all attention.

## 3. Depth, mist, layers & pipeline
- **Everything painted goes through the wash/ink canvases BEFORE diffusion and the paint pass.** A shape
  composited after the paint pass (an SDF tree overlay) reads as a vector cut-out. `kit/glsl/limbs.glsl` is for
  masks and silhouettes that feed the layers, never a final overlay.
- **Mass = wet ink on the wash layer; the crisp ink layer gets only narrow strokes.** Any wide stroke on the ink
  layer reads digital (rope, plank, stacked boards). Thick trunks and rock-plane tone: several broad wet strokes
  side by side, merged by diffusion — no canvas blur.
- **Softness from a wetness map, edges from anisotropic fibre diffusion** (+ halo, edge darkening) — one global
  blur is plastic, Gaussian edges are plastic.
- **A mark that leaves its occluder must carry depth with it.** Depth defaults to far (.95) where nothing wrote it,
  and far ink is veiled pale: a bird's tail, beak and legs outside its body came out grey wisps and the body's
  edge read as a black blob — until each stroke wrote depth along its path.
- **Mist adds wetness** (`oWet = max(wet, mist)`): everything in the mist band diffuses. A mist band across the
  lower third blurred a leaf and the stems there; keep it at the water.
- **Write depth for every mark at exactly its own shape/width, including hidden parts** (the start of a limb
  buried in the trunk). No depth → the mist veils near things as far (white gap at a joint, hazed leaves);
  too wide → halos and black silhouettes on things behind; round caps past the object → domes in the mist.
- **Depth edges must be soft** — a hard edge in the depth map prints a hard edge in the mist (a floating saucer).
- **Dissolving a form also fades its depth back to air** — otherwise the mist draws rectangles under peaks.
- **Grounding across mist = hiding the base, not adding ground.** A mid-distance grove gets nothing under it:
  lower trunks fade on an uneven per-tree line (a straight gradient cuts every tree at one height), mist rises
  over the feet, a faint soft tone under the crowns. A pale hill or dark undergrowth band under it floated.
- **Near things stand on something** — trees, reeds and grass growing from bare paper float: give them a bank
  or ground with undergrowth at the roots.
- **Occlusion:** each front object erases ink behind its silhouette (destination-out) and fills opaque paper on
  the wash layer — otherwise the pine shows through the wall.
- **Integrate, don't feature:** an object drawn more carefully than its neighbours (dense black lines, exact
  fills, saturated colour, crisp against haze) jumps out — looser washes offset from lines, fewer lines,
  systemic haze, muted palette.
- **Waterline:** a wide noisy seam, objects sinking gradually into the shallows, torn bank feet, seam haze —
  a 6 px switch with hard masks and straight bank bottoms is a cut.
- **Reflections start at the hull/stilts** — a gap or separate shadow plate makes the boat float.

## 4. Structure: trees
Reference: `examples/tage/scene/willow.js` (the final approach).
- **One growth graph, painted as one body.** Grow the tree as ONE graph: the trunk flows into the main limb as
  one chain, branches leave along the whole trunk and limbs, twigs on branches. Draw every chain as a tapered
  shape with an uneven edge and fill them all as ONE path: solid boneless ink, wet underneath, bristle texture
  and 飞白 clipped inside. Fine strands stay separate brush strokes.
- **Don't** (each tried and failed): a filled polygon trunk + dashes (plank; two languages in one tree with a
  brushed crown); an SDF smooth-union shader overlay (vector cut-out after the paint pass); one wide stroke
  (rope/plank); short side strokes (boards, hexagons); a bundle of separate strokes (cables); separate pieces
  for limbs or forks (seams, pinched necks, bandages).
- **Thickness continuity (Leonardo / data tree).** Cross-sections carry on: d² ≈ Σ dᵢ² (a 46-wide trunk → main
  limbs ~18–26 at their base, thinning gradually); the trunk does NOT narrow into the fork — it is thickest there.
  A thick trunk splitting into thin branches is impossible. Check widths at every fork, at every scale.
- **A branch's start width = min(parent width, ~.09 × its length)** — the data-tree rule alone gives short fat thorns.
- **Gravity sag by thickness:** bend per step ∝ distance from the branch base / (1 + thickness) — thick limbs
  hold their line, thin parts droop toward the tip; arches emerge, no hand-set curves.
- **Departures 30–50°**, narrower toward the parent's tip; branches longer low on the parent; a branch that would
  cross a big limb takes the other side or is dropped — no crossings.
- **A trunk is not a pole.** It stands on the ground: roots as chains spreading from the foot, a soft wet ground
  shadow, grass over it — never a flat cut-off bottom or a trunk entering from the frame edge with limbs only at
  its top (stick, broom on a stick). It bends (S), its width varies strongly (flared root, waist, swelling under
  the crown, rounded shoulder into the fork, a knot bulge); a thick limb may leave mid-trunk. Fix shape before texture.
- **Paint wood, don't shade it:** a cylinder gradient across a limb reads CG — wet dark shadow side with a ragged
  inner edge, dry bristle streaks in the middle, broken contour; thin limbs as plain dark lines (texture on a thin
  limb reads as nodes). No width ripple or strong dry cross-streaks on thick limbs (bamboo nodes).
- **Species character beats generic rules.** Branches all along the trunk with rising deer-antler (鹿角) twigs
  read as oak/elm. A **willow**: short, nearly bare, leaning trunk (one thin shoot at most); a pollard knuckle
  where the limbs leave together; limbs rise and arch over, crooked, never a clean arc; twigs are thin whips
  (width ~.055 × length) that barely rise and droop hard (high gravity); strands long (50–280) and dense, from the
  tips AND along the outer half of limbs, as curtains with gaps.
- **Willow strands:** bunches thrown along a stone's curve (out and a little up along the twig, then over and
  down), lengths and tones varied — straight hairs dropped from points on a line read as "a stick with hairs".
- **Ends:** stems end in thin shoots — a bare fork ending in two points is a slingshot. No small glued-on stubs.
- **Crowns:** not a round ball on a trunk (lollipop). Use kinds (Mi dots, umbrella pines, trunk + crown). Pine
  crowns are soft dark masses of short wet strokes on the wash layer that merge, overlapping along each branch,
  needles only on the upper rim — separate ink discs on sticks are umbrellas.
- **Plum:** angular segments, side brush, 飞白, knots, straight shoots — one smooth thick stroke with a halo is a
  cable. Many thin forks with blossoms along twigs, kept in its zone by bounds; depth by paler, smaller far
  blossoms (three sticks and an overgrown mass were both wrong). Blossoms: noisy blobs, front/side/bud kinds,
  black sepals — never identical circles.

- **Whole trees, not literal sparse copies:** copying a master's sparse pollard literally gave "a stick with three
  hairs". Build the envelope, the pipe-model split and the clumps first (`trees.md` §2).
- **Stump with sticks:** limbs much thinner than the trunk, starting at its flat top, in another ink style. Limbs
  as thick as the split (pipe model), starting inside the trunk, flared, same style at the joint.
- **Broken forks:** a continuing branch drawn as a new stroke from its parent's end, or a style chosen by width
  (it jumps at a fork) — continue the leader in the same stroke, vary style by path length.
- **Willow veil / umbrella:** whips on every bud of every branch = a uniform veil of rain; whips only at branch
  tips = an umbrella frame with a fringe. Clumps along the outer strokes, whole clumps kept or dropped.

## 5. Structure: rocks, mountains, figures, architecture, other motifs
**Rocks** (from a crop of Ma Yuan's own; failed first: cardboard slabs + stamps, Catmull-Rom eggs, inward-radiating
strokes = scallop shell, Western domes with spots):
- Faceted silhouette, only the corners softened; model with tone (渲染): near-black shadow edge into the lit face
  in soft overlapping bands (hard bands show seams).
- Write the form with LONG dry-brush sweeps from the upper contour, all running the same way down the slope,
  dark at the root, covering the face; the shadow face written densely so bristle gaps become light streaks.
- Plane tone from broad wet strokes on the wash layer starting at different heights; only some dry side-brush
  chops for grain (kit hairy brush, `tipSide` ±1). Random short chops = fish scales; chops hanging from a straight
  break = icicles/thatch. Mark a plane break with short broken touches, never a ruled lid line.
- A soft dark rim inside the contour, a dark cleft, the base sunk in a ground shadow.
- Keep rocks in the picture's weight — heavy faceted rocks sink an airy picture (a reed shallow may serve better);
  enlarging them to fix them overruns the composition.

**Axe-cut rocks as field strokes** (`kit/brush/rock.js`, tuned stroke by stroke against Ma Yuan's 踏歌图 at full
size — each line below was a real failure):
- A chop is a side brush: a constant belly that runs DRY, the tip edge straight, the head cut straight — a
  symmetric taper reads as an icicle, a teardrop or a shark fin.
- Heads spaced evenly along a ridge = a comb; cluster them by noise. Heads cut square to the stroke = a sawtooth;
  cut them parallel to the ridge they hang from.
- A dark plane is ONE wet mass of broad sweeps without a rim per stroke (rims drew a corrugated curtain); fan the
  angle slowly; vary lengths widely (one length = a fringe at one height); a lifted, ragged end (a round cap
  scalloped the foot of a plane).
- A big face of parallel sweeps reads as a curtain of drips: build a cliff of BLOCKS — each facet hangs its own
  strokes from its own upper edge, in its own direction and tone, silk left along the breaks.
- A cleft is a crooked wedge that opens at the ridge and closes to nothing (`cracks`), never a bar with parallel
  sides. A lit top outlined on both edges is a plank: line the silhouette, not the front edge of the top.
- Vector-hard edges on wide marks read as Paint: feather them (`feather.js`). A lab must set its depth near, or
  the aerial veil pales every mark and you tune against a lie.

**Pine** (`kit/brush/pine.js`, after Ma Yuan / Ma Lin): pads only at limb tips = a stick with puffballs (pads go
ALONG the limbs in tiers); needles all one length = a sea urchin (dense short core, sparse long fringe); a grey
wash larger than the needles = a helmet; a smooth pipe trunk = drawn with a ruler (lumpy edges, knots, collars);
limbs drawn across the trunk (erase limb ink inside the trunk body); a pale trunk with two outlines = a strip of
road (an opaque bark-toned body darker than the silk, a shadow band, dry bark streaks along it); a zig-zag of equal
legs = a lightning bolt (vary the legs); a depth ellipse per pad shows as a halo in the mist (record depth from the
ink itself). The moon in a pine picture is SMALL (2–3% of the width, Met 36055/36037), not a disc.

**Mountains:** broad shoulders, half-width ≳ .8 × height (255 high on 130 half-width was a spike); ridged fractal
crest + lumps, asymmetric half-widths, x-only silhouette wobble — never pure symmetric triangles.

**Figures** (`kit/brush/figure.js`, after Ma Yuan's scholars, Met 40086/36037 at full size): a contour is 2–3
strokes with gaps, not one closed outline; a pressed knob at every start bigger than ~40% of the width reads as a
row of balls; a sleeve held in front as a round bag reads as a basket (it hangs as a long narrow drape from the
forearm); edge roughness and a dry exit break a 2-px line into specks (scale them with the line's device width);
an attendant's load must not cross his face; darks (hair, shoes) and lines must write depth or the mist greys
them. Below ~110 units tall drop eye, ear and beard.
**Figures (tiny):** choose motifs that survive tiny scale (孤舟蓑笠翁 fisherman in a boat; silhouettes) — a tiny walking
figure became a mushroom ghost. A hat is one solid shallow cone with a dark underside hiding the head (not a
sombrero, lampshade, or a brim stroke over a head dot). Never place a new element over the focal figures.

**Architecture:**
- 界画 oblique projection, hip-and-gable roofs — a frontal box under a mushroom roof is clip art.
- A house is wall + roof + openings — roofs alone with barcode hatching are not houses.
- Ridges run ACROSS the street in a bird's-eye town — ridges along it read as stacked boxes.
- Facade vocabulary (lattice doors/windows, lamplit bay, columns, lintel, fretwork, couplets, moon windows,
  balcony, plaque), suggested and veiled; start facade bands at the eave line (details under the overhang vanish).
- Stilts reach the water with reflections, a deck shadow, banks to stand by, light base mist.
- No bare-paper sheen scratches on roofs — they read as white artifacts.

**Bamboo (墨竹):**
- Scale first: culm ≈ 8–10% of sheet width, leaves ≈ ¼, culms cropped by the edges — thin culms in an empty
  sheet don't read.
- Leaf = one stroke: thin entry, widest near 15%, holds, long sharp tail; width ~15–19% of length; nearly flat
  dark ink. Groups of 3–4 splayed like fingers (~.5 rad), leaving the twig a short stalk apart (one point = black
  hub), many groups along twigs. Not lens dabs, starbursts or tassels.
- Culm: nearly flat grey side-brush segments with pooled edges (a strong core = striped pipe); segment ends solid,
  飞白 in the middle; segments meet at the node, marked by two uneven dark touches (never a white band, never a
  closed ring). Twigs leave from the culm's EDGE at a node with a knot, thick at the base, tapering, never crossing it.

**Lotus (写意荷, from the hetang labs; Bada Met 49143 read at full size):**
- A leaf is NOT wedges round a hub: even sectors = an umbrella, clipped fans = a paper fan. It is a pale wet pass of
  side strokes landing dark on the rim and dragging in, spaced UNEVENLY (mostly overlapping, a seam of paper now
  and then, a wide sweep then two narrow ones), a dark pass only on the shadow half, two or three black accents.
- 干湿: a leaf at ONE sharpness is either out of focus (all blurred) or a sunburst of streaks (all crisp). The pale
  pass wet and merged (feather ~2.5, few dry hairs), the dark pass half-wet, the blacks and two lead veins dry and
  sharp on the ink layer on top; the other veins faint, half lost in the wet (Bada: soft grey masses, a few sharp
  darks). The pipeline's diffusion is only ~2–3 design units — it cannot make a wet mass by itself.
- Narrow sector strokes (14 round the leaf) still read as a sunburst however unevenly spaced: the hair streaks of
  every stroke point at the hub. A big leaf is 6–9 BROAD side-brush strokes (`broad`: each ~a radius wide), curved
  (the arm sweeps — straight wedges read as folded paper), almost no hair streaks, the tone graded ACROSS each
  stroke (tip side dark, belly pale) — that grading gives the pleats; no pooled edge on the pale strokes (edge
  lines between wedges = origami). The radiating lines come only from the veins.
- 水渍 backruns are a SHAPE with a FRONT, not a blur: paler middle, pigment piled at the water front (crisp outside,
  fading inward), the front a chain of uneven lobes, strong along part of the edge and gone elsewhere (a closed
  even ring = a drawn cell / cartoon cloud). A coarse wetness-gated diffusion pass was tried for 破墨 and only made
  the leaf look like a defocused photo — blur spreads both ways and has no front. 2–3 per big leaf, on the shadow
  half, away from the hub.
- Cover the whole silhouette with a pale base: bare paper inside the rim makes the rim accent read as an outline.
- A far leaf floating on the water (hetang's lower left): seen at a grazing angle (ry ≈ .27 rx), pale, far depth, and
  `far: true` — no veins, hub or black accents (with them it was a flat umbrella / a spider web on the water) — its
  far rim lifted off into the mist (a crisp edge all round = a plate). Paint it FIRST with its own rng: behind the
  stems, and the scene's running sequence untouched.
- The hub sits toward the FAR rim (a cup seen from the front); in the middle of the ellipse it is an umbrella.
  Veins: 5–7, each its own curve, starting a little off the hub, some broken once — straight full-length veins
  from one point = umbrella ribs; veins broken into many pieces = a dotted line.
- Arc strokes laid along the rim give rings; very wide short strokes give a cross-streak dome (streak length must
  scale with stroke length, hairs with width).
- Bud: a peach with a bent tip, the stroke loaded pale with a deep-rouge tip (dark point → pale base), little
  water (a wet bud melts into a pink cloud), a symmetric smooth drop = an icon; the receptacle is the stem
  swelling, not a dark disc. Do NOT clip the petal strokes to a smooth silhouette (a vector drop): the side
  strokes' outer edges are the contour. A few broken rouge veins base → point on the shadow and middle petals
  (lotus petals are ribbed; on every petal, evenly spaced = a striped melon).
- A rolled young leaf: two side strokes with the dark edge outside and a paper slit; veins on both halves = fishbone.
  At the scale of the whole picture it still read as a willow leaf or a pod — hetang uses a seed pod instead.
- Seed pod (莲蓬): an inverted cone with CONVEX sides rounding over a shoulder into the flat face (a spinning top at a
  tilt) — a straight cone is a funnel, and a concave bell flaring from a narrow neck (tried next) read as a trumpet /
  gramophone horn. Do not clip the body strokes to the smooth silhouette (a vector horn, as with the bud): clip them
  only below the face plane and outside the face (their round ends rose past the face as two lobes — a heart), so their
  own ragged edges are the contour. The two side strokes must overlap down the middle (a paper seam = a crack), and a
  second load must not run past the first (a pale double contour). The shadow side in real ink on the ink layer,
  loaded twice, with hair streaks along the length (one flat black wedge = cut paper; washes alone = a pale toy horn);
  a short neck stroke over the stem joint. Face: a wash with an uneven edge fading toward the far rim, the near rim
  two pressed touches with a gap — a closed elliptic outline is a dish. Seeds: few and large (radius ~.07–.13 of the
  face), uneven, each with a soft grey halo in the wet face, some only that, a few on the rim breaking it; a ring at
  most a short arc (a long hook curled into an @); small round dots = polka dots.
**Small birds (Bada):** value design first — black head and back as ONE mass, the belly paper closed by a single
line, tail dark flicks. Five overlapping grey strokes = a smudged pigeon. The mass is a silhouette (noisy, hair-
scale ragged edge — in design units, not scaled with the bird) filled by strokes along the feathers and clipped;
strokes running out of it (primaries, tail) must start thin inside the body (wide heads pile into a black blob at
the tail root). The bird OCCLUDES what is behind (wash and ink under its body) — a stem showed through the belly.

**Reeds:** clumps leaning both ways, broken stems — symmetric leaf pairs are a fence of palms.

**Text & seal:** glyphs written stroke by stroke on the ink layer (see §10: a font with jitter and dry streaks still
reads typeset), wet halo, worn seal edges — never typeset text over the art; no subtitle in the water (video caption); vertical inscription or none.

## 6. Joints
Joints were the most repeated failure. All of these hold:
- **A joint between separately painted shapes is always a seam or step.** Fill the parent and child as one path
  (one union). If pieces are unavoidable, a child paints only OUTSIDE its parent (clip with the parent path,
  even-odd) and never lays paper under itself — otherwise its end cap lies across the parent as a seam.
- **The join is the parent's own edge** — no outlined ring, pale ring or scrape at a joint (pipe collar, eye);
  no blurred "knot" dab over it (smudge); no separate joint pieces (pinched neck, bandages).
- **Collar:** the child's width flares over its first ~8%.
- **Thickness continuity:** start width = min(parent width, ~.09 × length); the trunk does not narrow into the
  fork; no thick trunk ending in a flat cut with boughs floating above it; boughs never start at full width
  as square blocks.
- **Every layer of a form follows the same profile** — a tonal under-layer that doesn't narrow with the trunk is
  a pale ghost block.
- **Strokes that must join start buried inside the parent** (pressed, ink over ink) — blunt starts mid-trunk show
  as steps and tongues; and the buried part still writes depth, or the mist opens a white gap.
- **A knot is a slanting scar** — a ring with a dot is an eye.
- **Along one chain, plain continuation** — swelling every segment joint makes bamboo nodes.

**Drawn clouds:** rows of round arches read as a fence, curling swells as scribbles — a cloud sea in this medium
is soft washed lobes (pale top, faint underside) under the mist, not lines.

## 7. Brush & marks
- **No flat single-tone strokes** (the biggest digital tell): belly + offset core (点墨), dryness along the length,
  pressed entry, thinning exit.
- **Sample width noise by arc length**, not point index (beads every 3–4 px); **broken-line gaps per stroke**,
  not per point (stitching).
- **No pen:** crisp even contours read as pen; brush feathering, halo, breaks. Ruled lines only for architecture.
- **Contours in soft-ended overlapping segments** — hard segment ends make saw teeth; square or pointed polygon
  ends and a pressed dark entry on wide strokes read as boards/hexagons.
- **飞白 comes from a hairy brush, not cut-out lines** — 2–4 white lines cut from a fill read as scratches. In the
  hairy model: only weak hairs dry out (all hairs breaking = broom); hairs as continuous tapered runs (short
  pieces = pixel stairs); no equal-length splits (horizontal bands) — ink varies by a gradient along each hair.
- **A side-held brush has a dark crisp tip edge and a dry heel** — `hairyStroke` models it with `tipSide`.
- **Limbs are brushed** (pale base + long wet strokes along the limb + one dry side-brush stroke on the shadow
  edge), never a flat fill with dashes on top (birch, bamboo, plastic tube).
- **`feathered` radius is a blur, not a brush edge**: 1.6–2.4 design units on wide leaf strokes erased every hair
  (the whole leaf out of focus at 1:1). Keep ≤ .5–.8 on strokes; softness comes from the wetness map. Wetness
  everywhere (.4) blurs too — wet the rim band, keep the body ~.2–.3.
- **Threshold gradient noise, never value noise.** Smoothstep value noise is flat on every lattice line, so a
  threshold on it (dry hairs, a ragged edge) snaps to the grid: dry streaks and stroke edges stepped sideways at
  every cell (stairs along every wide stroke). `brushShade` uses `gnoise` (Perlin, contrast-matched) for both.
- **Sample a curved stroke densely** (≥ 24 points for a long one): at each joint of a coarse polyline the hairs
  shift and the dry streaks step like stairs.
- **Cross-bands on a thick stroke read as bamboo nodes** — no width ripple, no strong dry cross-streaks.

## 8. False words
| Reading | Cause | Fix |
|---|---|---|
| Eyes / eyebrow | brim stroke over a head dot; ring with a dot as knot; pale ring at a joint | hat = solid cone hiding head; knot = slanting scar; no rings |
| Smiley, heart, lollipop, cartoon flower | dark blob or outlined circles as pollard head; ball crown on trunk | pollard knuckle in the limbs' own ink; crown kinds |
| Slingshot | bare fork ending in two points | end stems in thin shoots |
| Bamboo nodes | width ripple/dry cross-bands; swelling chain joints; texture on thin limbs | smooth width; fuse only at real forks; plain dark thin limbs |
| Pipe collar / washer | closed ring at a node or joint | two uneven touches; join = parent's edge |
| Plank, rope, cable | filled polygon trunk; one wide stroke; bundle of strokes | one graph filled as one path; mass on wash layer |
| Stacked boards, hexagons | short wide side strokes on the ink layer | wet mass + narrow strokes |
| Broom | all hairs breaking; branches only at the top of a pole | weak hairs dry; branches along the whole trunk |
| Stick, pole | even width, no base, limbs only on top | S-bend, varying width, roots, mid-trunk limb |
| Label | small glued-on stubs | leave them out |
| Short fat thorns | data-tree start width without length cap | min(parent, .09 × length) |
| Oak/elm (not willow) | generic rising antler twigs everywhere | willow whips, knuckle, curtains of strands |
| Pinched neck, bandages, smudge | separate fork pieces; blurred knot dab | one body; no dab |
| Pale ghost block | under-layer not following the profile | same profile for every layer |
| Cardboard / cut-out | flat glaze + outline + stamps; shape composited after paint pass | 渲染 tone; everything through the layers |
| Eggs, scallop shell | Catmull-Rom rock; strokes radiating inward | faceted silhouette; sweeps down one slope |
| Fish scales, icicles, thatch | random short chops; chops from a straight break | wet plane tone, few chops, broken plane touches |
| Umbrellas (pines) | separate ink discs on sticks | merged wet masses |
| Dome / saucer / rectangles in mist | depth caps; hard depth edge; dissolved form kept depth | exact soft depth, fade it with the form |
| Scratches | 飞白 cut as white lines; paper sheen streaks on roofs | hairy brush; no sheen scratches |
| Saw teeth | hard contour segment ends | soft overlapping ends |
| Striped pipe, black hub | strong side-brush core on culm; leaves from one point | flat grey culm; stalk-apart leaves |
| Lens dabs, starbursts, tassels | bamboo leaves as blobs / radiating needles | one tapered stroke per leaf, finger groups |
| Fence of palms | symmetric reed leaf pairs | clumps, lean, broken stems |
| Pebbles, pies | crowd/umbrellas multiplied before the motif worked | motif study first |
| Mushroom ghost, sombrero, lampshade | tiny walking figure; wrong hat profile | scale-tolerant motif; shallow cone |
| Clip art, stacked boxes, barcode | frontal box house; ridges along street; hatched roofs alone | 界画 oblique; ridges across; wall + openings |
| Brushed metal, scan lines | stretched fbm sky; per-row water offsets | blotchy isotropic washes; ripple strokes |
| Video caption | subtitle in the water | vertical inscription or none |
| Cookie stamps | identical circular blossoms | noisy varied blobs, sepals |

## 9. Animation (reveal, rain, steam, mist)
- **The painting is still.** Animate only water, mist, geese, petals, lamplight, rain, steam — camera push,
  parallax and per-frame effects shimmered the stipple and fought the stillness.
- **Painted motion, not CG:** no radial lantern glows, tiny petal specks, vector geese or vignettes.
- **Reveal = three whole states** (paper → all washes → finished) blended by ONE smooth arrival field independent
  of the objects. Per-object wash timing always produced outlines and cut-outs at object edges.
- **Arrival field:** a few BIG pools starting in scattered places and running together (low-frequency fbm) — not a
  top-to-bottom sweep, not confetti that tears objects into fragments.
- **Remap smoothly, never clamp** — clamping made plateaus that switched all at once with a hard step.
- **Deterministic blur from the mip chain** — per-pixel randomly rotated taps made shimmering sand as the radius
  changed every frame; blend sharp → blurred continuously (a hard switch drew a seam along every front).
- **No per-pixel "fibre" term from a position-dependent rotation** — it became white noise; the front dissolved
  into flickering sand. No rim outline on the front either.
- **Same wetness everywhere:** blur the washes, the finished image and the stroke-time mask by the same local
  wetness — a sharp final or sharp mask under still-wet paint showed as mottled ghost strokes/patches. Measure
  masks on a lightly smoothed mip (per-pixel paper grain flips them on and off).
- **White stripes:** ink covers thin strips of bare paper (between a slope's wash and its eave line, slope edges,
  under tile rows) that are paper-white in the washes-only state. Where the final will be darker than the washes,
  fill with a min filter of the surrounding wash (two rings, ridge gaps reach ~5 units) until the stroke arrives.
- **Lay a light atmosphere wash over the whole sheet first** — avoids glaring white holes mid-reveal; keep it pale
  (paper stays paper, no grey fog).
- **Ink follows the wash front locally** — strokes drawn in parallel, each with a random start and a time gradient
  entry → exit so the line travels (a stroke-time map); never bare roofs with white streaks waiting for ink.
- **A faint cool damp band runs just ahead of the front** (晕); the tint arrives pale and deepens to full tone.
- **Inscription and seal last**, after everything has settled — never part of the washes stage.
- **Rain and steam fade in after the reveal.** Rain: sparse tapered pale slanted streaks in two layers (near:
  longer/faster, far: fine/dense), darker than paper, lighter than wet roofs. Steam: a veil toward the mist colour
  (paper showing through) rising, leaning and swaying above its source.

## 10. Tooling
- **Every shader uniform must be set** — the kit runtime throws if a used uniform is missing.
- **GLSL:** reversed `smoothstep` edges are undefined (break on Metal); guard stipple at zero density (dots
  appear); watch duplicate identifiers.
- **Float targets:** readback and half-float diffusion need `EXT_color_buffer_float`; without it ridges and
  mountain brushwork are skipped.
- **Stale modules:** serve with no-store (`kit/serve.py`) or edited ES modules/shaders don't reload.
- **Determinism:** never insert `r()` calls into an existing sequence (later geometry, e.g. the plum branch,
  reshapes); seed each stroke from object seed + index, derive extra randomness from existing seeds.
- **Moving marks off the shared sequence:** give them their own `rng(objectSeed …)` AND burn the same number of draws
  from the shared one where they used to be — the hetang backruns went stable, but the veins drawn after them reshuffled
  into two curled "insect antennae" until the old draw count was restored. Spread several marks of one kind by slice
  (one per slice of the range + jitter), not by independent random picks: two backruns landed on each other and merged
  into one pale cartoon cloud.
- **Texture coordinates along a limb:** store arc length in the skeleton and continue it from the parent at each
  joint — `dot(p, dir)` jumps by |p|·Δangle where the limb turns and draws rings.
- **After filtering a polyline, split it where consecutive points are no longer adjacent** — a contour stroke
  bridged far-apart points straight through the rock.
- **Skeleton fields (`kit/glsl/limbs.glsl`, masks only):** weight a segment only alongside it (round caps of
  thick short segments give far points wrong frames → joint spots); plain min along a chain, smooth union only
  where a limb grows from another (`fuse`); take the max of per-segment values like knot darkness (averaging
  washes them out); anything drawn from it must also write depth.
- **Scripted edits:** a Python patch that fails halfway writes nothing — re-run it complete.
- **Writing writes near depth** (`drawInscription` does it now): unwritten depth is FAR, so the aerial veil and the
  mist greyed the inscription and the seal out like a distant hill.
- **Ma Shan Zheng has simplified characters only**: traditional ones fall back silently to a system Hei/Song face in
  the middle of the brush writing (a classical scroll in simplified characters is an anachronism too). For
  traditional text pass `font: 'LXGW WenKai TC', weight: .035` and load it in the page.
- **A font is never brush writing** (one flat fill, even weight, glyphs centred on a grid), and the "brush" web fonts
  don't fix it: Yuji Boku/Syuku/Mai are typeset Kai too, Zhi Mang Xing silently falls back on 風猶動鳥閒. Write the
  glyphs stroke by stroke instead: `await loadStrokes(text)` (`kit/brush/text.js`, Make Me a Hanzi stroke outlines +
  medians via hanzi-writer-data, traditional forms from AR PL UKai) before painting; `drawInscription` then lays each
  stroke as a brush body along its median clipped to its outline — own tone per stroke, darker crossings, the ink
  load running down the column (浓 → 枯, dry hairs at the end). UKai is a fine 小楷 hand: grow the outlines (`grow`,
  ~14 em units, the union of shifted copies) or the inscription goes thin and grey and stops being an accent. The font
  stays as the fallback (no network / no data).
- **`feathered(g, r, draw)` draws into a SCRATCH canvas** and composites it onto `g`: a `destination-out` inside
  `draw` erases only what the same `draw` painted, never what is already on the layer (the hetang bird's eye: the
  cut-out did nothing, ring and pupil vanished into the black head). Erase on the layer itself, outside.

## 11. Simulated paper (`kit/inkpaper.js`, `kit/brush/bristle.js`, lab: `examples/inklab`)
- **What it bought (07.12 lab):** bleeding with fibrous fronts, a dark touch blooming into a wet wash (破墨), a
  clear stroke into a damp one pushing the carbon to a dark front (the backrun), dry-brush 飞白 and ragged hair ends
  all come out of one model; none is painted. Side by side with the layered renderer the material reads as ink, not
  as a soft digital brush. The FORM did not improve by itself: the stroke plan is still the painter's job.
- **Water spreads by diffusion, not as a flood:** overdamped lattice-Boltzmann (drag, partial bounce-back) moves a
  front ~√t. With drying as fast as spreading the excess evaporated in place and a 3× wetter dab was no wider.
  Spreading must be ~50× faster than drying (evapA ≈ .0005/step); bleed is then set by the water load over the
  paper's capacity — a load at capacity stays crisp, the excess is what bleeds. That is the painter's control.
- **A dry cell pinned at too high a threshold never wets:** the just-wetted front cell soaks its water into the
  fibre and never reaches θ for the next one. θ ≈ .08 of capacity, absorption slow (.04/step).
- **Carbon must bind to the fibre on its own clock**, not only as the fibre dries: with slow drying the loose carbon
  diffused for the whole run and every dry streak looked motion-blurred. A steady bind rate (~1.5%/step) keeps the
  streaks and still leaves a window for backruns.
- **Pixel-level hash in the paper = sandpaper** once the tone reads it; keep the per-cell share small (~.12).
- **Simulate only where ink has been** (scissored rects round each deposit, kappa outside = 1): 4× faster; the
  margin must cover the bleed (160 px at s=2) or the front stops on a straight line.
- **rAF runs once a second in a covered window** — step the sheet on a timer.
- **Radial leaf wedges from the navel read as a fan or a flower**, whatever the material; wedges spaced by the
  ellipse parameter leave gaps at the short ends (space them by angle in the leaf's own frame).
- **A brush swung round a tight curve piles ink on the inside (07.12, `?study=leaf2`):** a stroke whose footprint
  half-width exceeds the path's radius of curvature makes the inner hairs loop back over themselves; the deposit
  doubled up, the sheet held ρ ≈ 20 there (`?debug&end=50`, `__probe`) and it dried as a dark round pool — the
  "cabbage"/"tree rings" look. Fix: a pivot swing, `bristleSweep(dep, heel, tip)`, the heel nearly still and the
  tip travelling, each hair depositing by its own travel (ρ there now ≈ .6). Probe the state before touching the
  look: three rounds were spent tuning water and drag for what was a deposit bug.
- **Five broad pivot swings round the navel still read as a four-petal flower / propeller, not a lotus leaf**, even
  with no pools, wet near half and dry far half. The joins between swings show as radial seams and each swing ends
  in a rounded petal tip; the layered renderer's leaf (many overlapping wedges, then a wavy rim, veins and blooms)
  reads as a leaf at a glance. Cap reached (3 rounds + the bug fix): the hetang port was deferred. Next attempt
  should paint the leaf the way a painter does — a few broad side-brush strokes ACROSS the disc (along the tilt,
  not from the navel), the rim as its own wet line, the veins last — not a radial plan.
- **What made the sheet's leaf read as a leaf (07.12, `?study=leaf3`, 3 rounds):** (1) the SILHOUETTE first — the
  brush is kept inside the leaf (`o.mask` in `bristle.js`: hairs past the rim are in the air and keep their load),
  so the rim is one continuous waving edge whatever the strokes inside do; the strokes start beyond the rim, so it
  cuts them at full width. (2) Then the textbook fan: 8–10 broad drags from the rim in toward the navel, lifting,
  each with the tip on one edge (the dark ribs), near half wet and dark, far half dry. (3) The fan must reach the
  navel dry and broken — a clean white disc round the navel is a flower's eye (morning glory). Strokes laid ACROSS
  the disc read as stacked planks. Wedges narrower than the gap between them reopen notches at the rim (a
  pinwheel): keep them ≥ 1.2× the spacing.
- **Laid into 荷塘 (main.js `paintSheet` + `shaders/simink.frag`):** the sheet's ink goes over the painted layers
  AFTER their diffusion (the layered spreading must not blur marks that spread in the sheet); what the leaf covers
  is cleared with `occlude` and its depth set near (the haze reads depth). Order is the catch: everything in the
  sheet sits ON TOP of the layers, so a layered mark in front of a sheet mark (the bird on the great stem) needs
  the sheet too, or a mask — why the stems, the pod and the bird were not moved yet. The regular fan converging
  on a centred navel, with a stem under it, reads as an UMBRELLA next to the old windblown leaf: the next step is
  irregularity — the navel off centre, a curled or torn near rim, a lost far edge.
- **荷塘 on the sheet, round two (07.12):** the navel moved to the FAR side made the ribs meet at the top — an umbrella
  seen from the side; a lotus leaf is a shallow cup, and seen from above its navel sits toward the NEAR rim, the
  ribs fanning up and out. A tear pointing at the navel reads as a water-lily pad's notch: tear the far rim.
  Stems: a thin bristle brush needs its hairs packed (`n` ≈ 5 per design unit of width) or it lays a pale streaky
  line; little water (≈ .5) or the drying line carries its carbon to both edges (a coffee ring) and reads as a pipe;
  pull it from the TOP down — the brush lands pressed at the pod or the bud and runs dry into the water (pulled up,
  it reached the pod dry: a thin pale neck under a heavy pod). The far floating leaf on the sheet (`?farsim`) read
  as standing up (its raised far lobes) and was left layered. Clear-water blooms (`blooms`) did not show in the
  painting in three tries: early, the strokes are still wet (the water only dilutes); later, the carbon has bound
  (bind .015/step: ~80% by 100 steps). A backrun needs a damp-but-unbound window — a slower bind for the leaf, or
  probe the state at the touch before trying again.

## 12. A many-motif scene (`examples/wandu`, 晚渡)
- **Far reads, near fails.** At thumbnail the hills, mist and village worked on the first render; every failure was
  in the near plane, at its true size. Check the near bank at 3-4× zoom before calling a scene done.
- **A block cut by the frame's corner is a stump.** One axe-cut rock with a flat lit top and vertical chops that
  fade above the ground read as a sawn stump, then (smaller) as crates/cakes. Low domed river stones (dark upper
  contour, shadow side washed, moss on the crown, foot never outlined) read as stones at figure scale.
- **A trunk must enter the ground.** The tree's chain starts with a round end: erase the ink at the foot with a soft
  gradient, then roots spreading into a wet earth smudge and grass (`rootFoot`). Otherwise: a post stood on the bank.
- **Scale props to the figures.** Reeds from another scene were taller than a man: stakes in the water. A diagonal
  plank jetty read as a seesaw; two mooring posts with ripple rings said "landing" with less.
- **A filled field reads as a plate; a filled strip as a shelf.** Grade land from its edge (the edge polyline
  offset inland pass by pass, each paler, as for hill ridges), then texture with dry strokes down the slope.
- **Paint order with occlusion:** `occlude` paints paper — call it before the motif's own washes (a pagoda drawn
  tiers-then-occlude came out as a white candle).
- **White robes on a pale ground are ghosts / salt shakers.** Grey robes and a dark one for the key figure (the
  ferryman) give the figures weight; a hood instead of a hair-knot dot (the dot read as an antenna).
- **A bridge's back must clear its arch:** with both as quadratic curves, the back's control point needs ≥ 2× the
  arch's rise or the opening pokes through and the bridge reads as a mound.
- **Any layered motif can go onto the simulated sheet** (`examples/wandu/scene/sheet.js`): paint its ink into a canvas
  of its own (`captureInk` swaps `c.l`), turn darkness back into carbon with the sheet's inverse tone law and inject it
  as an event (`inkEvent`), masking what stands in front (`occluder`). At water .5 the willow went to mush; water
  ≈ .26, dry .3, gain ≈ 1.1 keeps the strokes and still feathers them. Inject one motif after the other has settled
  (ferry t 0, willow t 240) or wet ink runs between them.
