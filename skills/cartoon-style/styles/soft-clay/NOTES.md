# soft-clay

**Intent.** A premium handmade toy: rounded, softened forms, no outlines at all, soft wrap-around light, gentle saturated pastels,
tactile matte surface; a touch of miniature depth of field. Friendly, calm, tactile.

**Must**
- no outlines; shape is carried by soft light only
- three soft tones per form, shadows tinted mauve (hue-shifted, not darker grey)
- pastel role colours: peach skin, sky cloth, mint foliage, butter/peach wood, lilac stone
- rounded props (weld + decimate + bevel + subsurf + smooth), softened body
- soft shadows on the ground, shallow depth of field, faint bloom

**Never**
- hard edges, ink lines, specular glare
- grey or black shadows
- noisy texture that reads as dirt (relief and grain stay faint)

**Values** in `style.json`: shading smooth_toon 3 steps softness 0.9, thresholds 0.2-0.85, shadow multiplier #C9A5BE, rim 0.22, soft spec 0.18;
form head 1.2 / hands 1.2 / arms 1.18, soften 3 iterations on skin, cloth, shoe, prop; light soft_wrap preset (sun angles 38-50 deg), ambient 0.30;
space: gradient sky, DOF f/3.2, simplified background 3 steps, haze 0.2; post: bloom 0.06, grain 0.1, vignette 0.12.

## Loop log
- Round 1: props were holes and dashes (form: decimate/smooth on split vertices -> Weld first, system fix); eyes black ovals and then mint
  (colour: palette snap hit eyes; later the fresh Image Texture node sampling the MPFB eye atlas returned black -> eye material now wraps the
  asset's own node tree); skin sandpaper (materials: bump 0.35 @ 90 -> 0.12 @ 40, grain 0.22 -> 0.1); everything one mint (colour: single palette snap
  -> prop sub-roles foliage/wood/stone).
- Round 2 (values): shadows deeper (#D2B3C6 -> #C9A5BE, thresholds 0.1/0.95 -> 0.2/0.85), ambient 0.45 -> 0.30, ground #B9DEC0, haze 0.35 -> 0.2, eye_scale 1.0.

## Scores (1-10) — круг 1, устарели
| layer | score | note |
|---|---|---|
| form | 6 | props are properly round blobs; body is softer but still a realistic human under a bigger head |
| line | n/a (10) | none by design |
| shading | 7 | soft 3-step wrap light on props is good; face is flat |
| colour | 6 | pastel mapping works; frame is too high-key, little value contrast between ground, sky and bushes |
| materials | 4 | bump/grain are barely visible - "tactile" is not achieved yet |
| light | 7 | soft ground shadows and wrap are right |
| space | 7 | DOF + haze give a toy-diorama feel |
| post | 5 | bloom/grain subtle; adds little |
| **taste @200 px** | 6 | clearly a different world, pleasant; character face (grey slit eyes) is the weak point |

Known weakness: eyes (see warm-ink); tactile surface needs a real normal/roughness model, not noise bump.

## Раунд 3 — каст в жанре «пластилин / стоп-моушн» (кадры 540x960, `cf_genre.py`)
Что поменяли: bump 0.12 -> 0.16, масштаб 60 (при 0.40/110 кожа стала «творожной» и в пятнах, отказались), DOF f/2.2 (миниатюра), ключ тёплый #FFE8CF мягкий 40°, `soft_wrap`,
цвет досок #F0CBA8 (был лососевый). Лицо — мягкий размытый пигмент вместо линий; форма каста не размягчается (`soften` отключён для каста, иначе плывёт текстура лица).
**Оценки по слоям (строго):** форма 4 (торсы острые, нет лепных скруглений), линия 9 (нет), затенение 5, цвет 6, материалы 4 (шум-bump = рябь, не отпечатки пальцев и не вмятины),
свет 6, пространство 6 (DOF читается), пост 5. **«как настоящий пластилин/стоп-моушн» — 5 из 10:** матовость, пастель и малая глубина резкости есть; лепки (швы, отпечатки, неровность форм) нет.

## Круг 2 — лепка, лампа, свет (листы: `cast_sheet_1100.jpg`, `genres_compare_r2_1100.jpg`)
**Что изменилось.** «Рябь» давали мелкозернистый цветной overlay (`grain 0.12 @ 220/м`) и мелкий bump 60/м, который ступени рампы превращали в точки. Теперь overlay выключен, форму лепки несёт высота в метрах (Bump-узел, объектное пространство):
`bump_lump 0.9 @ 6/м` (крупные мягкие бугры, диапазон 27 мм, типично +-5 мм при Fac 0.3-0.7, ~16 см длина волны), `bump_print 0.8, bump_print_cm 3.0` (вороной-чаши глубиной 3.2 мм, диаметр ~3 см, только на ~30 % ячеек = редкие отпечатки), `bump_strength 0.14` (микрорельеф 0.7 мм).
Рампа 5 ступеней, softness 1.0 (иначе ямки читаются пятнами-оспой). Матовость: `spec_strength 0.06`. Подповерхностное свечение: `sss_colour #D9B7AC`, `sss_roles [skin, cloth]`, поворот тени 6 град. Свет: малая лампа (источник 10 град против 40), ключ 0.95 с высотой 45, заполнение 0.2, ambient 0.18, AO 0.7 (0.1 м героям, 0.6 м стене), виньетка 0.22. Миниатюра: f/3.2 (f/1.4 и f/2.0 смазывали лицо).
Рама окна: `colour.mode keep`, рама остаётся кремовой (лавандовая роль stone больше не применяется). Зерно кадра 0.03.
**Числа.** Амплитуда bump: лепка +-5 мм (макс. +-13), отпечатки 3.2 мм, микро 0.7 мм. По картинке (std яркости кожи, полоса 3-14 px) 0.060 / 0.060 / 0.084 против feature-3d 0.068 / 0.063 / 0.077: заметной разницы нет, потому что по маске считаются и черты лица; рельеф читается глазами на бороде, жилете, рубашке, щеках.
**Оценки по слоям (1-10, строго):** форма 5 (тело не менялось) | линия n/a | затенение 6 | цвет 6 | материалы 5 (бугры и ямки есть, но ямки читаются как поры, а не пальцы; нет следов инструмента, швов) | свет 6 (лампа без спада, тень на стене мягкая) | пространство 6 (DOF одинаковый, не tilt-shift) | пост 5 | **«как пластилин / стоп-моушн» 5**.
**Что плохо.** Кожа лица мягкая, как аэрограф: лепка слабее, чем на ткани; отпечатки круглые, без колец; нет блика влажного пластилина и подповерхностного свечения у ушей/носа (только мягкий поворот оттенка); стена и стол по-прежнему гладкие доски.
