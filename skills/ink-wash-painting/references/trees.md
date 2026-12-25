# Trees — structure first, then the species, then the brush

Trees failed more often than any other motif while building this skill (a plank trunk, a cartoon flower head, a
Y-slingshot, black pipes from a shader overlay, a rope of strokes, a broom on a stick, a thorn bush, an oak where a
willow was wanted). Every failure was **construction**, never a missing parameter. Work in this order and do not
go on while a step fails. Mechanics: `kit/brush/tree.js`, `kit/brush/crown.js`; worked example:
`examples/tage/scene/willow.js`. How procedural trees are generated elsewhere (code read, not guessed):
`technique-sources.md` "Procedural trees and brushwork in code".

## 1. Study the species (before any code)
- Crop the master's tree LARGE (3×) next to your render (`sips -c H W --cropOffset Y X in.png --out crop.png`).
  Write a structure note: trunk length and lean, where the first limbs leave, how many, their angles, how
  twigs behave (rise? droop?), leaves/strands, how the base meets the ground, what the painter simplifies.
- Look at the real tree too (photos). A verbal idea ("pollarded willow") is not a construction.
- If you are recreating a reference painting, measure positions on it (fraction of the sheet) and place by them.
- Learn how it is GENERATED, not only how it looks: read a working generator's code for the same kind of tree
  (shan-shui-inf, Leonxlnx/shanshui flora.js, Sapling presets). A literal copy of one master's sparse tree (Ma Yuan's
  pollard: 3 wands + one arm) read as "a stick with three hairs" — the user wanted a whole, believable tree.

## 2. Universal structure (every tree, every species)
- **Envelope first** (Runions 2007; planMaple): decide the crown's silhouette (an ellipse/dome, for a willow a dome
  with curtains below it) and grow every branch INTO it (`growCrown`: steer toward the centre, cut to the room
  left). Branches grown "anywhere" give a stick with hairs or a broom, never a crown.
- **Pipe model at the split**: the limbs' cross-sections add up to the trunk's (3 limbs of ~16 on a trunk of ~28:
  3·16² ≈ 28²). Limbs start INSIDE the trunk below its top and flare into it. A fat trunk with thin limbs out of
  its top read as "a stump with sticks".
- **The leader continues the same stroke** through every fork; only side branches start new strokes (Weber–Penn
  clones). A leader started as a new stroke at the parent's end showed a cut and a seam ("it broke here").
- **Anything that changes along the wood** (ink style, tone, dryness) is a function of the path length from the
  root (`seg.s0 + s`), continuous through forks — as a function of width it jumped at every fork.
- **One growth graph.** The trunk is a chain from the root that FLOWS ON into the main limb; every other limb,
  branch and twig is a chain growing out of a parent. Never assemble separate pieces (trunk + head + stuck-on limbs).
- **Thickness is continuous** (Leonardo; Ballot's data trees): along a chain it falls smoothly to a fine tip;
  a child starts at its parent's width where it leaves, capped by its own size —
  `w0 = min(parentWidth × .85, widthPerLen × length)`. The trunk does not narrow into the fork; a thin branch
  never comes straight out of a thick trunk; a short branch is thin even on a thick trunk (else fat thorns).
- **Gravity like a cantilever**: per step the direction turns toward down by `gravity · t / (1 + w / stiffness)`
  — thick limbs hold their line, thin parts droop more toward the tip. Arches emerge; never hand-draw the curve.
- **Departure** 30–50° (narrower toward the parent's tip), alternating sides at uneven spacing (no fishbone, no
  pairs, 二二并生), longer branches low on a parent (a cone), a slight lean to the light, limbs in all four
  directions including behind (护, paler) and in front (掩) — 树分四枝.
- **No crossings** through a big limb: try the other side or drop the branch (`crosses`).
- **Joints**: a collar — the child flares over its first ~8% (`collar`). Fill the whole tree as ONE path so
  joints have no seams. Never a ring, outlined oval, blurred dark dab or pale gap at a joint.
- **No inch straight** (树无一寸直): small crooks along every chain, an occasional kink; trunks bend (an S).
- **The base grows out of the ground**: a flare, roots as chains spreading over the bank, a soft wet ground
  shadow and grass over the foot. Never a flat cut, never a pole entering from the frame edge as the whole trunk.

## 3. Species character (decides more than the rules above)
Write the species' dials before building; generic branching reads as an oak/elm whatever the species.

| species | trunk | limbs & twigs | leaves / extras |
|---|---|---|---|
| weeping willow (柳) | short, leaning, gnarled; splits into 3 thick limbs (pipe model) + 2 smaller side limbs lower down | limbs rise and arch over a dome (`growCrown`, droop .3, taper .45, kink .45), thin ends droop | whips in CLUMPS (runs of 4 buds along the outer 2/3 of each stroke, 2–4 whips per bud, one length per clump, `keepClumps` .6 → paper between), leaving sideways (never a rising start: spikes), leaves small at the twig, full a third down, small at the end; a pale wet wash under each clump, peaking just below the branch (the mass); back clumps pale under the wood, front clumps over it |
| pine (松) | bent iron: zig-zag legs of unequal length, a dark bark-toned BODY with a shadow band and dry streaks along it, scales and knots, collars where limbs leave, roots gripping the rock | near-horizontal, elbowed; one dragging limb (拖枝) bends down past the trunk's foot; vines may hang from them | pads ALONG every limb in tiers, back tier paler; each pad a soft inner wash under fans of needles (dense short core, sparse long fringe) — `kit/brush/pine.js`, used in `examples/songya/scene/pine.js` |
| bare winter tree (枯树, 蟹爪) | crooked, dark | angular; tips claw "one up, one bent down", sharp (crab claw, northern school); or rising antlers (鹿角) | none; or a few dark leaf clusters (点叶) |
| plum (梅) | old, broken, hollowed, dry-brush | young shoots straight and long (a whip with no side twigs), old wood gnarled | blossoms as five dots/rings, sparse, on the shoots (`reference/`) |
| bamboo | NOT a tree graph: culm segments with joint marks, leaves as single strokes in groups (`examples/minimal-bamboo`) | | |

## 4. Painting the tree
- **Everything through the pipeline**: shapes go into the wash/ink canvases BEFORE diffusion and the paint pass.
  A tree composited after the paint pass (e.g. an SDF overlay) reads as a vector cut-out.
- **One body (没骨 boneless)**: `chainShape` per chain (uneven edge ≈ .08) added to ONE Path2D →
  occlude (paper under it) + depth (the exact shape) + a dark multiplied wash with wetness (it bleeds a little)
  + one ink fill + bristle texture (`hairyStroke` along thick chains, clipped to the body) + a few flying-white
  streaks lifted out on the lit side. No outlines.
- Do NOT paint wood as: a filled polygon with dashes (plank), one wide hairy stroke (rope/plank — wide strokes on
  the crisp ink layer always read digital), short wide side strokes (stacked boards, hexagon patches), a bundle of
  separate strokes (cables), outlined lumps (cartoon flower). If a texture is needed on thin parts, don't: thin
  chains are plain dark (texture on a thin limb reads as bamboo nodes).
- Strands/leaves after the body; write depth along ALL ink, including hidden starts (else the mist veils them).
- **Field-ink wood** (`field.js` `fieldBody` + `inkShade`): thick wood near the trunk written like the trunk
  (contour + pale belly), melting into a dark single stroke with path length; bark as lens marks along the wood
  (`barkMarks`, after shan-shui-inf barkify); underpaint the WHOLE body (a tone step at a fork reads as a seam).
- **Foliage mass in tiers** (planMaple): back tier pale, then the wood (its occlude hides what is behind), then
  the front tier darker over the wood, so limbs disappear into the foliage. Fine strokes alone never read as mass:
  a pale wash under each clump does.

## 5. Check (zoomed AND full frame), in this order
1. Silhouette at thumbnail: does it read as THIS species? (willow: curtain; pine: flat tiers; plum: angular, sparse)
   Mass: separate clumps with paper between — not a uniform veil of hatching (rain), not an empty frame of ribs.
2. Every fork: thickness continuous? collar? no neck, no thorn, no seam?
3. Base: grows from the ground? no flat cut?
4. Physics: do thin parts droop, thick parts hold? anything crossing through a limb?
5. False words (pitfalls.md §8): slingshot, broom, rope, plank, cables, thorns, mace, eye, flower, label.
