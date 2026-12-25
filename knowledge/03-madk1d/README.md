# 03. madk1d «Крипипасты»: музыкальный клип из ИИ-картинок + кодовый движок (Z-Image, Canvas2D/three.js)

## 1. Что это и что получилось

Клип под трек «Крипипасты» (130,02 BPM, «полутемп», тёмная 808-стена): портрет молодёжной тусовки через её ЗНАКИ (ночь, вспышка, ноутбуки до рассвета, винтажная и «архивная» одежда), без пересказа текста строка в строку. Идея сценария: сквозной образ «лишнего человека», которого никто не помнит на групповой фотографии, каждый раз ближе к компании.
Сделано 17–27.10.2026. Формат: 1920×1080, 60 fps (рендер по кадрам), jpeg-кадры → h264 CRF 17, звук 256k aac.
Что получилось на 27.10: черновик v1 (0–44,6 с), потом 50+ версий припева (13,93–43,42 с) по модулям; интро и ряд приёмов автор принял («норм», «круто»), но итог припева, концовка и игровая сцена автором не приняты («халтура», «слишком статично»). Клип не закончен: куплеты (после 44,35 с) не делались. Ценность проекта для друга: техника получения «непластикового» фото на Z-Image, постобработка «несовершенств», движок «каждый кадр = render(t)», и подробный список того, что автор отвергал.

## 2. Конвейер по шагам

1. Анализ трека: `music/sync.json` строится из `sync.py` / `voc.py` / `grid.py` (librosa): BPM 130.02, фаза 0.053, сильные кики (энергия ≥ 0.62), снейры (полутемп: 0.976 + n·1.84588 с), секции, примерные границы строк. Проверка сетки по волне <120 Гц.
   Правило: жёсткие склейки только на сильных 808; каждый акцент рисуется за 1 кадр до транзиента.
2. Сценарий/мир (`planning/scenario.md`, `MOTION_BRIEF.md`).
3. Кадры: `tools/gen.py` (последовательный раннер ComfyUI API): список задач `["img", папка, имя, промпт, w, h, seed, опции]`; по одному за раз, с контролем свопа. ~85–90 с на кадр.
4. Отбор: контактные листы (`slice.py`), `picks.json`/`manifest.json` (выбран / альтернатива / отклонён / банк + причины отказа).
5. «Дожатие» одного кадра (`tools/fullpipe.py`): A база с LoRA → B второй проход (hires) → C Remacri ×4 (или SeedVR2) → D постэффекты несовершенств (`postfx.py`) → E LUT → F 2.5D параллакс-клип по карте глубины (`depth.py`, Depth Anything V2).
6. Движок: HTML-страница, функция `render(t)` рисует кадр целиком (Canvas2D; для 3D-сцен three.js, ткань Verlet в `paper.js`); модули по сценам (`src/*.js`, `src/modules/*.js`).
7. Рендер: Playwright (Chrome, `--use-angle=metal`) снимает каждый кадр JPEG q 0.93; `finish.sh t0 t1 версия` = рендер диапазона + ffmpeg (CRF 17, preset slow, звук обрезается и фейдится) + проверка декодирования `ffmpeg -v error -i f -f null -` + доставка по папкам (`01_images`, `02_video-gen`, `03_processed`, `04_renders/{intro,drafts,tests}`, `05_source`).
   Запуск: `python3 -m http.server 8471 --bind 127.0.0.1 --directory <проект>` затем `zsh finish.sh 0 44.6 v1`.

## 3. Инструменты и версии

| Что | Версия / ссылка |
|---|---|
| ComfyUI | 0.40.0, локально (см. раздел 02), Mac M5 24 ГБ |
| Z-Image Turbo GGUF Q8 | `z-image-turbo-Q8_0.gguf`; ~85–90 с на кадр 768×1344 |
| LoRA | Realistic Snapshot v5 (Real Life) https://civitai.com/models/2268008/realistic-snapshot-z-image-turbo (162 МБ, sha256 сверен); Lenovo UltraReal https://civitai.com/models/1662740/lenovo-ultrareal ; skin_texture v4.5 |
| Апскейл | 4x_foolhardy_Remacri через spandrel; SeedVR2 3B Q8 https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler |
| Глубина | Depth Anything V2 (`tools/depth.py`); вырезка SAM (`vit_b`) |
| Анализ звука | librosa, OpenCV (cv2) в venv ComfyUI |
| Рендер | Playwright + Chrome, ffmpeg (homebrew), three.js |
| 3D-вставки | модели с Sketchfab, скачаны автором вручную (часть под CC-BY: кредит обязателен), материал перекрыт хромом |
| Шрифты | Tahoma Bold, Impact через `local()`; гравированные гигантские надписи (typo.js) |
| LUT | `hypnosis_rebuilt_33.cube` (свой), ffmpeg `lut3d` |

## 4. Модели и настройки

Z-Image (из `jobs/` и `tools/gen.py`):
| Параметр | Значение |
|---|---|
| Размеры | 768×1344 (вертикальные «снапшоты»), 1344×768, интро 1088×1920 (≈2 Мп) |
| Шаги / CFG | 9 (по умолчанию в раннере) / 1.0 |
| Сэмплер / шедулер | `res_multistep` / `simple` (для проверок также `euler`) |
| LoRA | Snapshot v5 0.65 по умолчанию (≈95 из ~120 задач с настройками); варианты 0.5, 0.55, 0.6; стек `lenovo_z` 0.4–0.45 + Snapshot v5 0.4–0.45 (+ skin_texture 0.35) для интро J06; 0 — контроль без LoRA (6 задач) |
| Второй проход (hires) | латент ×1.5, denoise 0.28 (6 задач); в полном конвейере 1152×2016 |
| Префикс стиля | `amateur digital snapshot, candid, smartphone capture, direct on-camera flash, ` и обязательно `unbranded, no logos, no text, clearly adult`; слова про шум/grain в промпт НЕ писать (дают сетку на коже и волосах), зерно добавляется в конце |
| Негатив | не используется (CFG 1) |
| Апскейл | Remacri ×2…×4 (1 мин) вместо SeedVR2 (8,5 мин: почти не отличим для вертикали 1080) |
| Постобработка | `postfx.py`: 1–3 эффекта на кадр, ключи `flash`, `trails` (slow-sync), `focus` [x,y,r], `wb` (green/magenta/cold) + `wb_amt`, `ca`, `noise`, `jpeg` (+`passes`), `tilt`, `crop` |
| LUT | на кожу слабо: сильный LUT делает кожу мертвенно-бледной и пятнистой; на вспышечных кадрах LUT не применять (постеризует) |

## 5. Промпты (только предметные кадры; люди из выборки убраны)

Полный отфильтрованный список: `files/jobs/*.json` (34 задачи без людей), сводка настроек: `files/jobs/_generation_options_used.txt`.
1. Монитор в падении: «an old beige CRT computer monitor falling through the night air past the windows of a Soviet panel building, shot from below, motion blur, cable trailing, harsh direct on-camera flash at night, deep black background falloff…» (кадры 768×1344, Snapshot 0.65): часть «ночного» монтажа v42, который автор позже отверг как «слайдшоу».
2. Разбитый CRT во дворе: «…smashed on a snowy asphalt courtyard at night, glass shards flying, low angle close to the ground…».
3. Красные стоп-огни в выхлопе: «red tail lights of an old car glowing through thick exhaust smoke and blowing snow at night, everything drenched in red light…».
4. Машина боком в снегу: «an old black Lada sedan sliding sideways through deep snow in an empty parking lot at night, huge spray of snow from the wheels, headlights glare, motion blur…».
5. Стол сверху: «top-down flash photo of a messy table: two phones with cracked screens, crumpled cash out of focus, silver rings, neon green and orange disposable vapes, ashtray, shot on a cheap point-and-shoot camera with harsh on-camera flash at night, amateur party snapshot, unbranded…».
6. Ботинки на липком полу клуба: «black leather platform boots and split-toe boots on a sticky club floor covered in confetti and cups, flash from above…».
7. Груда одноразовых вейпов: «pile of bright neon pink, lime and electric blue disposable vapes, silver rings and a cracked phone on black velvet, top-down flash…» (вейпы: яркие глянцевые одноразки, не мод-боксы).
8. Пластиковые карты: «top-down photo of a small stack of plain blank unbranded plastic bank cards bound with a red rubber band on a dark scratched desk…» (читаемые надписи и ПИН запрещены).
Приём «несовершенства по причине кадра»: клуб → slow-sync; афтепати на рассвете → неверный баланс белого + шум; стол → промах фокуса; не всё сразу и не одинаковая комбинация везде.
Генерируемые люди: восточноевропейская молодёжь, «сырые», не глянцевые модели (Z-Image по умолчанию рисует K-pop-лица, это нужно прямо оговаривать в промптах).

## 6. Правила вкуса и решения автора

Жёсткие правила (каждое = отказ автора): кадр заполнен целиком, ничего не обрезано краями; текст не трясётся; никаких штампов/подписей/пояснений; монтаж и акценты на реальных онсетах (сильные 808, снейры), визуально на 1 кадр раньше; без реальных логотипов и защищённых персонажей; все люди явно взрослые, лица по возможности скрыты; не копировать клипы артиста (зелёный фильтр, леопардовые капюшоны, парковка, коридоры складов были отвергнуты как «калька»; нужен свой сеттинг под крипипасты).
Смесь «в меру»: ~60–70 % «грязная ночная жизнь» (фото + короткое видео), PS2-вставки 3–5 коротких вспышек, готика 2–3 момента, крипипаста 2–3 глитча; «один объект — одно действие на кадр», как в предыдущем проекте web 2.0.
Принято: гравированная типографика на весь кадр («круто»), поп-арт-стена с разными эффектами, случайные эффекты на летящих 3D-объектах, 3D-объекты, скачанные автором, «лавина серебра», общий перестроенный припев v46. Не принято: страбоскоп/негативы/флипы на каждый удар («смерть эпилептика»), повтор одного приёма (два раза «рой объектов»), Win98/BSOD-концовка («другой мир»), CG-примитивы («стрёмная»), фото-слайдшоу, вставки «из кусочков» («криво и ужасно — не вставляй, если не можешь»), кляксовые SAM-вырезки, «движение = всё случайно летает».
Процесс, который автор потребовал: сначала режиссёрская идея в 3 строки (о чём момент, один герой, одна идея камеры), затем раскадровка 6–8 ключевых кадров в полном качестве стоп-кадрами, показать автору ДО анимации, и только потом двигать; каждый новый кадр сразу делать качественно, а не 12 версий подряд; героическую работу делает главная сессия, агенты только механику.
Текст песни никогда не рендерится; в клипе допустимы лишь «внутримировые» строки, редко.
Ограничения по содержанию: наркотические и «скам»-элементы только как атмосфера и размытый фон, никогда не предмет и не инструкция; реальные логотипы и бренды не использовать.

## 7. Файлы в files/

- `CLAUDE.md`, `MOTION_BRIEF.md`, `planning/*.md`: рабочие документы (имена реальных людей из открытых источников заменены; сюжет про реальных людей из проекта не берётся).
- `tools/gen.py`, `tools/fullpipe.py`, `tools/postfx*.py`, `tools/depth.py`, `tools/manifest.py`, `finish.sh`: ключевая автоматизация.
- `src/*.js`, `src/modules/*.js`: движок и часть модулей сцен (типографика, поп-арт-стена, ткань-бумага, ночные сцены).
- `jobs/`: отфильтрованные списки задач (без людей, без темы веществ) и `_generation_options_used.txt`.
- Не копировались: изображения, видео, музыка, HTML-страницы версий (по 100–150 КБ), код про реальных людей.

## 8. Ссылки

- Realistic Snapshot: https://civitai.com/models/2268008/realistic-snapshot-z-image-turbo ; Lenovo UltraReal: https://civitai.com/models/1662740/lenovo-ultrareal
- ComfyUI-GGUF: https://github.com/city96/ComfyUI-GGUF
- SeedVR2: https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler ; Depth Anything V2: https://github.com/DepthAnything/Depth-Anything-V2
- Playwright: https://playwright.dev ; three.js: https://threejs.org
