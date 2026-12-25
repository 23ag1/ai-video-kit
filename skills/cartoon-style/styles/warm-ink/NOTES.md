# warm-ink

**Intent.** An ink-and-watercolour storybook that has come alive: warm brown ink line, two warm tones per form
(light and a plum-leaning shadow, never grey), soft hazy colour washes behind the characters, paper grain over everything.
Calm, kind, clean. Source: `~/Desktop/blender-shorts/.planning/STYLE.md` (palette HEX, ink #2B2118).

**Must**
- ink #2B2118 line, thicker on the outer silhouette, tapered ends, tiny wobble; inked only on the near plane
- exactly two tones per form (soft-edged cel, 2 steps), shadow = warm plum-tinted multiply
- palette paper #F3EADB, terracotta #C8664A, saffron #E0A43A, indigo #34477A, sage #8BA388, plum #6E4A6B
- background = flat colour washes with soft mottled edges, lighter and paler with distance
- paper grain + blotch + faint vignette on the whole frame

**Never**
- grey or black shadows, chrome-like speculars
- ink lines on background props, mesh-detail noise, fabric micro-folds
- dirty/aged texture (grain must be pleasant, not dirty)

**Values** in `style.json`. Key choices: freestyle full 6.5 px (at 1080), taper 0.6, wobble 1.1 px, far_ratio 0.55; cel 2 steps softness 0.5,
shadow multiplier #C9A3A8; colour remap (skin/hair/cloth/shoe/props by role, unlisted character roles stay native), snap_stage albedo;
space: gradient paper sky, painted_flat background with mottle 0.55, haze 0.32; post: Kuwahara 2, grain 0.45 + blotch 0.5, vignette 0.2, split-tone.

## Loop log (bench renders, sheet in `~/Desktop/cartoon-pipeline/styles/warm-ink/sheet.jpg`)
- Round 1 (look, name by layer): purple blotches on ground and foliage (colour: mottle ran before palette snap, snap sent dark green to plum);
  eyes snapped to blue (colour: remap snapped unlisted character roles); neon coral cloth (colour); haze 0.5 buried the ground (space);
  tears/grids in props (form: Smooth modifier on split-vertex glTF meshes). All five were MODEL faults and were fixed in the system:
  mottle after snap, prop sub-roles foliage/wood/stone, remap keeps native character roles, Weld modifier before soften/decimate.
- Round 2 (values): line 5 -> 6.5 px, haze 0.5 -> 0.32, role colours for props, hair #5A3E2B, eye_scale 1.12 -> 1.0 (larger eyes poke through lids).

## Scores (1-10; honest) — круг 1, устарели
| layer | score | note |
|---|---|---|
| form | 5 | head 1.18 / thin neck read; little else changes, forms are still MPFB realistic |
| line | 6 | tapered brown ink is visible, wobble works; at sheet size it is thin and inner lines are sparse; hair silhouette only |
| shading | 5 | 2 soft tones OK; face gets muddy red-brown, no iris detail |
| colour | 6 | washes and palette good; character cloth still too saturated coral |
| materials | 6 | paper overlay + grain read as paper; no real watercolour edge pooling (post.edge_darkening is TODO) |
| light | 5 | side-front soft key works; no visible rim |
| space | 7 | hazy washes, paper sky, depth falloff are the best part |
| post | 7 | Kuwahara + grain + vignette stable, no swim |
| **taste @200 px** | 5.5 | reads as a soft illustration, character is dull next to the washes; face lacks eyes |

Known weakness: eyes are the native MPFB eye lifted to a flat grey-white (iris not visible); needs the Character stage.

## Раунд 3 — каст в жанре «книжка: тушь и акварель» (кадры 540x960, `cf_genre.py`)
Что поменяли: линия тёплой туши #3B2819, 12 px при 1080, нажим по теневой стороне 0.9, сужение 0.7, дрожание 1.4 px; тень тёплая прозрачная (множитель #DDA98E, мягкость 0.55);
небо бумажно-голубое #B7CFDA, haze с 3 м; цвета ролей фона (доски #C4905C, рама #E3D6BC); бумага 0.30. Лицо героев рисуется штрихами с нажимом цветом туши (у соседки #2A1710).
Были неудачи: при ширине 6.5–9 px линия на фоне заливок не читалась (казалось «цифровой гуашью»); 12 px читается как кисть.
**Оценки по слоям (строго, прошлые завышены):** форма 4, линия 6 (нажим виден, но линия местами рвётся из-за дрожания), затенение 5, цвет 5, материалы 5 (бумага есть, нет подтёков пигмента:
`post.edge_darkening` всё ещё TODO), свет 5, пространство 6, пост 5. **«как настоящая книжка тушь+акварель» — 4.5 из 10:** бумага и тёплая линия есть, акварели (прозрачность, краевые подтёки, наложение слоёв) нет.

## Круг 2 — прозрачные заливки, пигмент по краю, цвета неба и сада (листы: `cast_sheet_1100.jpg`, `genres_compare_r2_1100.jpg`)
**Что изменилось.** Рыже-коричневый монохром был от `colour.mode remap` (все доски, стол, рама = один цвет роли, `tint #FFF4E6` желтил всё) и от `shadow_multiplier #DDA98E` (на тёмной коже даёт кирпично-красные пятна).
Теперь: `mode keep` (фон сохраняет собственные цвета: доски, стол, рама, зелень; герои красятся через `cs_ovr`), tint белый, `black_lift 0.08` (светлее, бумага просвечивает), тень = стеклянный слой `#E0CCCC` (почти нейтральное потемнение),
небо `sky_horizon #C5E0EE / zenith #78B4DD` (раньше белёсое), дымка 0.16, `bg_saturation 0.9`.
Новое: `materials.wash_unevenness 0.4 @ 6/м` (плотность пигмента гуляет низкой частотой, объектное пространство), `post.edge_darkening 0.85, edge_width_px 2.2` (кайма пигмента: |img - размытие| -> маска краёв -> img^2, мягкий градиент 2-3 px, перед зерном).
Линия туши с нажимом осталась (`pressure shadow_side 0.9`, конус 0.7, дрожь 1.4).
**Числа** (A/B: тот же кадр с `edge_darkening 0` и 0.85): доля пикселей темнее более чем на 2 % яркости — **14.5 %** (трио), **17.0 %** (внук); темнее на 5 % — 8.5 % / 9.5 %; среднее потемнение 7-8 %, максимум 21 %; светлее нигде. Кайма видна на кустах (тёмный зелёный край), веках, бровях, рубашке.
**Оценки по слоям (1-10, строго):** форма 5 | линия 6 (одинаково чёрная и жирная, не кисть; нажим есть, но заметен только на V-вырезе) | затенение 6 | цвет 6 (небо и сад вернулись; стена всё ещё тёплая коричневая) | материалы 7 (разводы, кайма, бумага) | свет 5 | пространство 7 | пост 7 | **«как книжка тушь и акварель» 6**.
**Что плохо.** Стол в трио пятнистый и грязноватый (крупные объекты берут одну низкочастотную маску целиком); гранулирования пигмента и мокрой кромки внутри теней нет; кайма считается по картинке, поэтому подсвечивает и край чернил (ореол у линий); волосы соседки светлее, чем должны (черный лифт).
