# graphic-flat

**Intent.** A bold printed poster: flat colour fields, hard two-step shadow shapes, one thick uniform outer line, five inks only, print grain.
Instantly readable at thumbnail size.

**Must**
- 5 colours only: cream #F4E9D2, red-orange #E8442C, mustard #F2B227, deep teal #1F6E78, ink #1C1B26
- exactly two steps (lit / hard shadow); shadow colour is the lit colour's designated partner in the palette (palette_pair)
- one thick uniform outer line (14 px at 1080) on characters AND props, no inner lines
- flat unlit-looking fields: textures flattened, flat sky and ground
- print grain over the frame

**Never**
- gradients, soft shadows, haze, glow
- more than the five inks (anti-aliased edges and grain excepted)
- inner detail lines

**Values** in `style.json`: cel 2 steps softness 0, snap_stage final + shadow_rule palette_pair (cream->mustard, red->ink, mustard->red, teal->ink),
role colours skin mustard / cloth red / hair+shoe+brows ink / ground teal / foliage mustard / wood red / stone cream; freestyle outer 14 px, taper 0;
key light hard (angle 1.5 deg, shadow softness 0.3), ambient 0.15; flat cream sky; post grain 0.35 + blotch 0.15, chromatic 0.12.

## Loop log
- Round 1: every dark prop snapped to ink (colour: nearest-palette snap has one dark colour; prop sub-roles added), shadows on skin snapped to ink
  (shading/colour: shadow multiply + snap lands on the wrong ink; new model `palette_pair`), line too thin at 9 px (-> 14 px), hair outline junk from card borders
  (line: hair gets its own external-contour-only lineset).
- Round 2: decimate 0.6 -> 1.0 (jagged), checked palette: without grain, 96.7-98.0 % of pixels are within 0.03 (sRGB) of the five inks
  (rest = edge anti-aliasing and line borders).

## Scores (1-10)
| layer | score | note |
|---|---|---|
| form | 5 | head 1.12 only; props are chunky because the source low-poly is |
| line | 8 | thick uniform ink outline, stable over the motion strip; no outline on the face interior (by design) |
| shading | 9 | hard two-step shapes, cast shadows share the palette, stable in motion |
| colour | 9 | strict 5-ink palette verified numerically |
| materials | 7 | flat fields + grain; no halftone used |
| light | 8 | one hard key, shadow shapes read |
| space | 7 | flat teal ground and cream sky are plain but on-style |
| post | 7 | print grain + slight misregistration fringe |
| **taste @200 px** | 8.5 | strongest of the three; instantly readable |

Known weaknesses: faces lose the eyes (palette snap turns the eye to a teal sliver); canopy facets form stair-step shadows; skin colour is mustard/red by design and may be too extreme for a casual audience.
