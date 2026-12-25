// Примеры проектов: slug, название, файлы [путь, подпись, чем сделано]
window.EXAMPLES=[
{
"slug": "01-vertical-episodes",
"name": "Вертикальные ролики «истории из ИИ-картинок» (тру-крайм, городские легенды)",
"items": [
[
"../examples/01-vertical-episodes/ep01-07-obzor-listom.jpg",
"Лист 4×2 с кадрами из всех 7 эпизодов (ep01 sestra, ep02–04 «Ольховая», ep05 «Диспетчер», ep06–07 «Котельная»); восьмая ячейка — второй кадр ep02. Лиц нет.",
"Статичные ИИ-кадры Z-Image Turbo (draw-things-cli), озвучка ESpeech-TTS-1 (F5), монтаж ffmpeg: zoompan, зерно, аналоговый грейд, синтезированная атмосфера; видео-модели не используются"
],
[
"../examples/01-vertical-episodes/ep02-olhovaya-5s.mp4",
"Отрывок 5 с без звука из ep02 «Ольховая», ч.1 (магнитофон, медленный наезд камеры), исходный звук вырезан",
"Статичные ИИ-кадры Z-Image Turbo (draw-things-cli), озвучка ESpeech-TTS-1 (F5), монтаж ffmpeg: zoompan, зерно, аналоговый грейд, синтезированная атмосфера; видео-модели не используются"
],
[
"../examples/01-vertical-episodes/ep06-kotelnaya-5s.mp4",
"Отрывок 5 с без звука из ep06 «Котельная на Заречной», ч.1 (котёл с цепью и замком)",
"Статичные ИИ-кадры Z-Image Turbo (draw-things-cli), озвучка ESpeech-TTS-1 (F5), монтаж ffmpeg: zoompan, зерно, аналоговый грейд, синтезированная атмосфера; видео-модели не используются"
]
]
},
{
"slug": "02-comfyui-zimage",
"name": "ComfyUI + Z-Image Turbo на Mac: реалистичные фото, банк LoRA, пресеты стилей",
"items": [
[
"../examples/02-comfyui-zimage/zimage-do.jpg",
"«До»: сид 101, базовый конвейер 1:1 как в исходном воркфлоу, финал ×4; на коже видны блёстки (артефакт жёсткого апскейла перед refine)",
"Z-Image Turbo (GGUF) + LoRA Lenovo UltraReal вес 1.0, генерация 768×1024 → апскейл+refine (Remacri) → FaceDetailer → финал ×4 (4608×6144, ужато до 900×1200)"
],
[
"../examples/02-comfyui-zimage/zimage-posle.jpg",
"«После»: тот же сид 101 и тот же образ, рецепт v6 из лаборатории — кожа чистая, без блёсток, зерно плёночное",
"Z-Image Turbo + ClownsharK sampler res_2s + scheduler bong_tangent, 8 шагов, 1200×1600 → SeedVR2 ×1.5 (3B Q8 GGUF, ужато до 900×1200) → плёночное зерно; LoRA Lenovo UltraReal"
],
[
"../examples/02-comfyui-zimage/zimage-lora-isometric.jpg",
"Пример одной LoRA из банка: изометрическая «комната на острове» (пресет game_iso)",
"Z-Image Turbo + LoRA redmond_isometric вес 0.85 (триггер ISOMETRIC / ISOMETRICREDM), 1024×1024, 8 шагов CFG 1.0, sampler res_multistep / scheduler simple"
]
]
},
{
"slug": "03-madk1d",
"name": "madk1d «Крипипасты»: музыкальный клип из ИИ-картинок + кодовый движок (Z-Image, Canvas2D/three.js)",
"items": [
[
"../examples/03-madk1d/madk1d-cloth-kadr.jpg",
"Кадр: логотип «MADK1D КРИПИПАСТЫ» на колышущейся бумаге-ткани, чёрный фон, людей в кадре нет",
"Кодовый движок клипа: HTML-страница с render(t), ткань-бумага на Verlet (paper.js, three.js/Canvas2D), рендер Playwright (Chrome) + ffmpeg; генеративных моделей в этом фрагменте нет"
],
[
"../examples/03-madk1d/madk1d-cloth-5s.mp4",
"Отрывок 5 с: тот же элемент в движении (тестовый рендер ткани 1080×1080, не финальный клип; финальные версии содержат кадры с людьми и не взяты)",
"Кодовый движок клипа: HTML-страница с render(t), ткань-бумага на Verlet (paper.js, three.js/Canvas2D), рендер Playwright (Chrome) + ffmpeg; генеративных моделей в этом фрагменте нет"
]
]
},
{
"slug": "04-marker-sketch",
"name": "Рисунки «маркером от руки» (xerox-линия) на Z-Image + LoRA Journal Sketching",
"items": [
[
"../examples/04-marker-sketch/marker-sketch-bag.jpg",
"Рисунок «маркером»: сумка-термокороб с лямками, после обработки xerox.py",
"Z-Image Turbo + LoRA Journal Sketching вес 0.9, триггер rfri10, промпт «rfri10, quick loose black ink line drawing of …, isolated on plain white paper, minimal lines, no shading, no color, monochrome»; затем xerox.py --thick 2 (чёрная «ксероксная» линия на прозрачном фоне, здесь положена на белый)"
],
[
"../examples/04-marker-sketch/marker-sketch-glasses.jpg",
"Рисунок «маркером»: солнцезащитные очки, после обработки xerox.py",
"Z-Image Turbo + LoRA Journal Sketching вес 0.9, триггер rfri10, промпт «rfri10, quick loose black ink line drawing of …, isolated on plain white paper, minimal lines, no shading, no color, monochrome»; затем xerox.py --thick 2 (чёрная «ксероксная» линия на прозрачном фоне, здесь положена на белый)"
]
]
},
{
"slug": "05-web20-motion-reel",
"name": "Клип web20 и motion-reel (кадр = функция от t)",
"items": [
[
"../examples/05-web20-motion-reel/web20-badge-kadr.jpg",
"Кадр из вертикальной версии: значок «WEB 2.0 beta» в стиле нулевых («моё тело содержит…»)",
"Всё нарисовано кодом: WebGL2, Canvas2D, three.js, HTML-страницы; кадры снимает Playwright, сборка ffmpeg, 60 fps; ИИ-картинки только как сырьё, видео-генерации нет"
],
[
"../examples/05-web20-motion-reel/web20-horizontal-5s.mp4",
"Отрывок 5 с из горизонтальной версии: страницы «сеть 2.0» (псевдо-соцсеть нулевых), без звука",
"Всё нарисовано кодом: WebGL2, Canvas2D, three.js, HTML-страницы; кадры снимает Playwright, сборка ffmpeg, 60 fps; ИИ-картинки только как сырьё, видео-генерации нет"
],
[
"../examples/05-web20-motion-reel/web20-vertical-5s.mp4",
"Отрывок 5 с из вертикальной версии 9:16: значок WEB 2.0 и паутина с сердцем, без звука",
"Всё нарисовано кодом: WebGL2, Canvas2D, three.js, HTML-страницы; кадры снимает Playwright, сборка ffmpeg, 60 fps; ИИ-картинки только как сырьё, видео-генерации нет"
]
]
},
{
"slug": "06-musicpage",
"name": "musicpage — lyric-ролики для музыкального TikTok на Remotion",
"items": [
[
"../examples/06-musicpage/musicpage-hand-v2-kadr.jpg",
"Кадр: слово «убил» собирается на чёрном поверх дождя на стекле (ручной ролик hand_v2)",
"Remotion (React) + движок приёмов проекта: текст по словам по выравниванию голоса (tools/align.py), ночная съёмка-подложка с зерном; ручной ролик «на уровне референса», сборка вручную; генерации картинок нет"
],
[
"../examples/06-musicpage/musicpage-hand-v2-5s.mp4",
"Отрывок 5 с: строка собирается по слову на чёрном, затем растворяется в зернистой ночной съёмке (без звука, людей нет)",
"Remotion (React) + движок приёмов проекта: текст по словам по выравниванию голоса (tools/align.py), ночная съёмка-подложка с зерном; ручной ролик «на уровне референса», сборка вручную; генерации картинок нет"
]
]
},
{
"slug": "07-one-drop-murmuration",
"name": "one-drop и murmuration: офлайн-кино из кода (GLSL-тушь, «комнаты», синтез звука)",
"items": [
[
"../examples/07-one-drop-murmuration/murmuration-kadr.jpg",
"Кадр: стая птиц садится в водяной знак «23AG» на белом фоне",
"Кодом: ASCII-птицы (2587 частиц) на WebGL/Canvas, страница film.html с FILM.renderFrame(t), рендер Playwright + ffmpeg через pipe; генеративных моделей нет"
],
[
"../examples/07-one-drop-murmuration/murmuration-5s.mp4",
"Отрывок 5 с: стая летит и складывается в буквы «23AG» (без звука)",
"Кодом: ASCII-птицы (2587 частиц) на WebGL/Canvas, страница film.html с FILM.renderFrame(t), рендер Playwright + ffmpeg через pipe; генеративных моделей нет"
]
]
},
{
"slug": "08-cartoon-blender",
"name": "Мультфильмы кодом: Blender 5.2 headless + MPFB + CC0-база",
"items": [
[
"../examples/08-cartoon-blender/styles-warm-ink-soft-clay-graphic-flat.jpg",
"Лист сравнения трёх стилей (warm-ink, soft-clay, graphic-flat) на одной сцене: общий, средний, крупный план, предмет, лента",
"Blender 5.2 в фоне (headless), своя система стилей из 8 слоёв, герой из MPFB; без генеративных моделей, всё кодом"
],
[
"../examples/08-cartoon-blender/genres-bulochki-4-zhanra.jpg",
"Сцена-панграмма «Булочки» (дед, соседка, внук на веранде) в четырёх жанровых стилях, итог раунда 6",
"Blender 5.2 headless, каст v7 (дед, внук, соседка), сравнение жанров скриптом compare.py; без генеративных моделей"
],
[
"../examples/08-cartoon-blender/s01-kadr.jpg",
"Кадр из старого шорта s01: герой в комбинезоне и шляпе идёт по лугу (вертикаль 9:16)",
"Blender headless, низкополигональный стиль, ранняя попытка от 07.12.2026"
],
[
"../examples/08-cartoon-blender/s01-5s.mp4",
"Весь шорт s01 целиком (5 с, 540x960 пересжато до 405x720, без звука)",
"Blender headless, рендер кадрами, сборка ffmpeg"
]
]
},
{
"slug": "09-cygnus-dirty-storm",
"name": "Кодовые петли WebGL2: cygnus-x1 (чёрная дыра) и dirty-storm (вулканическая гроза)",
"items": [
[
"../examples/09-cygnus-dirty-storm/cygnus-v3-kadr.jpg",
"Кадр петли «Cygnus X-1»: чёрная дыра с аккреционным диском, поток вещества от звезды-компаньона",
"чистый WebGL2 + GLSL в браузере, без библиотек; версия v3; видео собрано ffmpeg"
],
[
"../examples/09-cygnus-dirty-storm/cygnus-v3-5s.mp4",
"Отрывок 5 с из бесшовной 10-секундной петли «Cygnus X-1» v3",
"WebGL2 + GLSL, 1920x1080 исходник, здесь пересжато до 720 px по длинной стороне, без звука"
],
[
"../examples/09-cygnus-dirty-storm/dirty-storm-v6-kadr.jpg",
"Кадр петли «Грязная гроза»: ночное извержение вулкана, молния в столбе пепла, лава в воде",
"чистый WebGL2 + GLSL в браузере; версия v6; сначала 4K-стилл, потом бесшовная петля через ffmpeg"
],
[
"../examples/09-cygnus-dirty-storm/dirty-storm-v6-5s.mp4",
"Отрывок 5 с из 10-секундной петли «Грязная гроза» v6",
"WebGL2 + GLSL, 1920x1080 исходник, здесь 720 px по длинной стороне, без звука"
]
]
},
{
"slug": "10-ink-oil-painting",
"name": "Процедурная живопись в браузере: тушь, масло, «Арарат», девять стилей",
"items": [
[
"../examples/10-ink-oil-painting/tush-lotos-i-lastochka.jpg",
"Тушь: лотос, бутон и ласточка на рисовой бумаге, иероглифическая надпись и красная печать",
"процедурная живопись в браузере: WebGL2-шейдеры (диффузия туши по волокнам бумаги) + Canvas2D-мазки, скилл ink-wash-painting; без генерации картинок"
],
[
"../examples/10-ink-oil-painting/maslo-doroga-zakat.jpg",
"Масло в манере густого мазка: дорога через жёлтое поле с маками, кипарисы, закат, раунд 8",
"свой движок мазка oil-impasto (мазок по волоскам, Node + Canvas), сверка 1:1 с музейным CC0-фото; без генерации картинок"
],
[
"../examples/10-ink-oil-painting/ararat-den.jpg",
"Фон «Арарат» для Morning brief, дневная версия: гора, туман, монастырь Хор Вирап, цапля",
"Canvas 2D кодом, без библиотек; рельеф из открытых данных высот Terrarium (AWS), мазки по склону; версия r10"
]
]
},
{
"slug": "11-calligraphy",
"name": "Каллиграфия кодом: Python → SVG без шрифта",
"items": [
[
"../examples/11-calligraphy/kalligrafiya-grace.jpg",
"Слово Grace спенсерианским росчерком: тонкие связки, несколько переплетённых овалов",
"скилл calligraphy, Python (numpy, scipy, pillow) пишет путь и отдаёт SVG; здесь PNG-растр того же результата, без шрифта и референса"
],
[
"../examples/11-calligraphy/kalligrafiya-wild.jpg",
"Слово Wild тем же росчерком: крупная заглавная W с овалом, строчные мелкие",
"скилл calligraphy, Python движок engine.py; PNG-растр результата, вектор в Wild_0.svg"
]
]
},
{
"slug": "12-bereg-trailer",
"name": "Трейлер игры «Берег» (49 с, 17 планов, снят движком Godot 4.8)",
"items": [
[
"../examples/12-bereg-trailer/bereg-kadr-lavanda.jpg",
"Кадр трейлера игры «Берег»: лавандовое поле на закате, горы вдали",
"игровой движок Godot 4.8, съёмка планов камерой внутри игры, монтаж под трек"
],
[
"../examples/12-bereg-trailer/bereg-5s.mp4",
"Отрывок 5 с из начала трейлера «Берег»: машина едет по прибрежной дороге на закате",
"Godot 4.8, 1080p исходник (49 с, 17 планов), здесь 720 px, без звука"
]
]
},
{
"slug": "13-karuseli",
"name": "«Карусели»: визуальный и ИИ-подход (обложки, слайды, «Свет карусели», «Пометка» и «Без фона», шрифты, идея → карусель)",
"items": [
[
"../examples/13-karuseli/karuseli-svet-zastavka.jpg",
"Визуал A «Свет карусели»: веер обложек на мягком синем свечении, заставка приложения (обрезана без кнопок)",
"макет визуала для iPhone-приложения «Карусели», вырезка из общего листа макетов"
],
[
"../examples/13-karuseli/karuseli-oblozhka-sinyaya.jpg",
"Готовая обложка карусели: синий фон, плакатный шрифт, заголовок «Почему я перестала писать длинные посты»",
"шаблон обложки из приложения «Карусели», вырезка только карточки из макета без интерфейса"
]
]
},
{
"slug": "14-ornament",
"name": "Ornament: из фото в чистые линии, из линий в объём; и промо-ролик инструмента",
"items": [
[
"../examples/14-ornament/ornament-promo-kadr-zoloto.jpg",
"Кадр промо-ролика Ornament: фото машины превращено в золотой рельеф",
"эффект инструмента Ornament (фото в линии и рельеф), кадры Playwright, сборка ffmpeg; фото с Pexels"
],
[
"../examples/14-ornament/ornament-promo-5s.mp4",
"Отрывок 5 с из промо «One image. Ways to see it.»: переход из чёрно-белой гравюры в красную версию и титр WAYS",
"финал v7, рендер кадрами (Playwright, ffmpeg), 60 fps исходник, здесь 30 fps, 720 px, без звука"
],
[
"../examples/14-ornament/ornament-3d-zoloto-relief.jpg",
"Результат Ornament 3D: линии картинки превращены в золотой объёмный рельеф, вырезан только 3D-объект",
"страница Ornament 3D, свой рендерер на WebGL2 (gl.js, без three.js); вырезка из кадра промо без интерфейса"
]
]
}
];
