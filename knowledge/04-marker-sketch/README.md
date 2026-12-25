# 04. Рисунки «маркером от руки» (xerox-линия) на Z-Image + LoRA Journal Sketching

## 1. Что это и что получилось

Цель: получать наивные «мини-наброски маркером под ксерокс» (чёрная линия на прозрачном фоне) для сайта, видео и будущей 3D-сцены, где можно перемещаться между рисунками (вместе с тушью, скилл ink-wash-painting). Ориентир: 8 карт-рисунков из чужого короткого клипа (вырезаны в `05_source/clip`, сами картинки в пакет не копировались). Дальнейшая цель: собрать датасет и обучить СВОЮ LoRA под Z-Image.
Сделано 12–13.11.2026 за один вечер и утро. Результат на 13.11: обработка `xerox.py` работает и хороша (линия «как копир»); генерация через Journal Sketching даёт аккуратные «рисунки художника», а не небрежные наброски из клипа. Датасет Journal собран на 26 из 70 картинок и остановлен; картинки из этого датасета признаны непригодными для обучения (см. ошибки.md). Вывод: слова и вес LoRA это не лечат, нужна LoRA, обученная прямо на нужном стиле.

## 2. Конвейер по шагам

1. Референс: вырезать 8 рисунков из клипа, собрать контактный лист.
2. Поиск готовых LoRA: Civitai (Journal Sketching 2420808, Sketchy Sharpie 129362, Sketchit 303330, Doodle.Redmond 303582, doodle-lineArt 455714) + листы-превью.
3. Генерация на одинаковых 6 сюжетах из клипа (бутылка с бокалами и свечой, пепельница, термосумка курьера, очки, люди за столом сверху, тарелки) для сравнения.
4. Обработка: `xerox.py` превращает генерацию в чистую чёрную линию на альфе:
   `python xerox.py in.png out.png --thick 2 [--rough 0.12] [--thr 0.55] [--wobble 4..8 --cell 60] [--seed 0]`
5. Лист сравнения (слева оригинал из клипа, в середине/справа варианты).
6. Датасет под свою LoRA: `./run_dataset.sh journal` (70 сюжетов: предметы, еда, одежда, места, руки, лица; готовые пропускает, продолжает с 27-го).
Генерация идёт через раннер `run_style.py` из проекта 02 (ComfyUI, Z-Image Turbo GGUF Q8, ~1,7 мин на кадр 1024×1024).

## 3. Инструменты и версии

| Что | Ссылка / версия |
|---|---|
| Z-Image Turbo GGUF Q8 + ComfyUI 0.40 | см. 02-comfyui-zimage |
| Journal Sketching (ZIT, 166 МБ, триггер `rfri10`) | https://civitai.com/models/2420808/journal-sketching?modelVersionId=2721691 ; без коммерческого использования |
| Doodle.Redmond (версия под Z-Image) | https://civitai.com/models/303582 ; HF `artificialguybr/Doodle-Redmond-ZIMAGE` ; коммерческие картинки разрешены |
| Sketchy Sharpie (SDXL) | https://civitai.com/models/129362 ; 456 МБ; нужна SDXL-база |
| Sketchit (SDXL) | https://civitai.com/models/303330 ; коммерция не указана = нельзя |
| doodle-lineArt (SDXL) | https://civitai.com/models/455714 ; нельзя коммерчески |
| Обработка | Python, Pillow, NumPy (venv ComfyUI) |
| Обучение своей LoRA (план) | https://github.com/ostris/ai-toolkit , облачная видеокарта (несколько долларов) |

## 4. Модели и настройки

| Вариант | Модель | LoRA и вес | Промпт-ядро | Размер | Итог |
|---|---|---|---|---|---|
| journal (база) | Z-Image Turbo | `illustration/journal_sketching_zit` 0.9 | `rfri10, quick loose black ink line drawing of <предмет>, single subject, isolated on plain white paper, minimal lines, no shading, no color, monochrome` | 1024×1024 | лучшее из тестов; линия «как от руки» (двойные контуры, концы перелетают, прямые кривоватые), но рисует аккуратнее и подробнее клипа, людей рисует кашей |
| redmond | Z-Image Turbo | `illustration/doodle_redmond_zit` 0.9 | `DoodleRedm, doodle, naive black marker drawing of …` | 1024×1024 | клипарт с заливками, рука не чувствуется, дописывает «Redm» в кадр: отклонён |
| sharpie | SDXL (novaAnimeXL, база аниме) | `sketchy_sharpie_sdxl` 1.0 | `black and white drawing, sharpie marker doodle of …, simple naive sketch, white paper background, monochrome`; negative: `color, shading, gradient, anime, realistic, photo, text, watermark, signature` | 1024×1024, 28 шагов, CFG 5 | «не похоже, не в тему, полноценные рисунки, а не мини-рисуночек»: отклонён |
| rough | Z-Image | Journal 0.7 | `clumsy shaky felt-tip pen doodle of …, wobbly uneven lines, crooked perspective, lopsided shapes, dark scribbled fills, drawn fast by a non-artist, imprecise naive sketch, small drawing in the middle of plain white paper, no colour` | 1024×1024 | формы всё ещё завершены, цвет прорывается: мимо |
| soft | Z-Image | Journal 0.7 | `…drawn with a soft black grease pencil, grainy smudgy charcoal lines…` | 1024×1024 | то же; на картинке появилась подпись `rfri10` (триггер просочился в кадр) |
| unfin | Z-Image | Journal 0.6 | `unfinished rough sketch of …, only a few broken strokes, open unclosed shapes, parts of the object missing, lines stop halfway…` | 1024×1024 | модель поняла как дизайнерский эскиз с линиями построения: ещё дальше от клипа |
Сид: сюжет № = сид 1…6 в тестах; в датасете `100 + индекс`. Время: ≈20 мин на 11 картинок.
Обработка `xerox.py`: Journal + `--thick 2` = «очень близко к клипу»; диапазон: `thick` 0–3 px (2–3 маркер), `rough` 0.12 по умолчанию (зерно бумаги перед порогом, рваный край), `thr` 0.55 (порог яркости), `wobble` 4–8 px и `cell` 60 (медленная волна, не мелкий шум: мелкий выдаёт подделку).

## 5. Промпты

Показательные из скриптов (полностью — `files/run_*.sh`):
1. База Journal (лучшая): `rfri10, quick loose black ink line drawing of a wine bottle, two wine glasses and a candle, single subject, isolated on plain white paper, minimal lines, no shading, no color, monochrome`. Результат: узнаваемая «рука», но с деталями.
2. Датасет: тот же шаблон + `simple, few lines, minimal details`, 70 сюжетов (кофейная чашка, лампа, телефон, кроссовки, велосипед, кот, гитара, автобус, бургер, лапша, чемодан, пальма, дом, руль, касса, игральная карта, кости, череп, рука с жестом мира и т.д.).
3. «Корявый»: `rfri10, clumsy shaky felt-tip pen doodle of …` (вес 0.7), результат: цвет и завершённые формы, не годится.
4. «Незаконченный»: `rfri10, unfinished rough sketch…` (вес 0.6), результат: эскиз профессионала с линиями построения.

## 6. Правила вкуса и решения автора

- Нужен именно быстрый мини-набросок как в клипе: форма не замкнута, части предмета отсутствуют, очки без дужек, тарелки обрывками, люди чёрными кляксами; НИКАКОГО цвета; линия мягкая и зернистая (жирный карандаш/уголь), а не тонкий гелевый лайнер.
- «Чёткость» рисунка — не про толщину линии и дрожание, а про завершённость: незаконченный рисунок выглядит живым, законченный выглядит как «аккуратный скетч художника».
- Автор выбрал только Journal; Sharpie отклонён («полноценные рисунки»); Sharpie и Redmond были бы нужны только для коммерческой безопасности.
- Лицензии: Journal Sketching и Sketchit без коммерции. Проект некоммерческий («потом кто знает»); LoRA, обученная на датасете из некоммерческих моделей, формально наследует ограничение. Помощь в сокрытии происхождения LoRA не оказывалась: условие автора модели — условие использования, а не вопрос «поймают ли».
- Людей в стиле клипа лучше делать не рисованием, а фото под порог (чёрные силуэты).
- Цель на будущее: свои рисунки автора/датасет, обучить LoRA напрямую на рисунках клипа (они чужие, для некоммерческого проекта это решение автора; для коммерции не годится).

## 7. Файлы в files/

- `xerox.py`: обработка (прозрачная линия с ксероксным краем).
- `run_test.sh`, `run_dataset.sh`, `run_rough.sh`, `run_soft.sh`, `run_unfin.sh`, `run_sharpie.sh`: тестовые прогоны и датасет (используют `run_style.py` из проекта 02; пути `~/ComfyUI` из старой установки).
- `memory-marker-sketch.md`: заметка автора (выводы, лицензии, где остановились).
- Не копировались: изображения (генерации, листы сравнения, 8 карт из клипа, 130 превью из Wikimedia Commons).

## 8. Ссылки

- Journal Sketching https://civitai.com/models/2420808/journal-sketching ; Sketchy Sharpie https://civitai.com/models/129362 ; Doodle.Redmond https://civitai.com/models/303582 ; Sketchit https://civitai.com/models/303330
- ai-toolkit (обучение LoRA) https://github.com/ostris/ai-toolkit
- Wikimedia Commons API (единственный источник готовых рисунков, пустивший без браузера; почти всё мимо: гравюры, схемы): https://commons.wikimedia.org
