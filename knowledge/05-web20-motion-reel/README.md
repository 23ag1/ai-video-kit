# 05 · Клип web20 и motion-reel (кадр = функция от t)

Ролик под трек «web 2.0» (тёмный принц & silver gloria) и до него — шоурил «23AG». Всё нарисовано кодом: WebGL2, Canvas2D, three.js, HTML-страницы. Картинки генерировались только как сырьё (ночные фото в стиле «found photo»), видео-генерации нет. Из этого клипа вырос скилл `skills/music-visual` — по нему и повторять, а здесь лежит то, чего в скилле нет: конкретные команды, настройки, промпты и история ошибок.

## 1. Что получилось

| Файл | Что | Длина | Размер кадра | fps | Дата |
|---|---|---|---|---|---|
| `web20-full.mp4` | горизонтальный клип, 5 чанков по ~15 с | 83,9 с | 1920×1080 | 60 | 17–19.10.2026 |
| `web20-vertical.mp4` | вертикаль 9:16 для TikTok/Reels, пересобрана сцена за сценой | 83,9 с (5034 кадра) | 1080×1920 | 60 | 17.10.2026 |
| `showcase-23ag-v2b/v3.mp4` | шоурил «motion-дизайн 23AG» (до перехода на трек) | 84–90 с | 1920×1080 | 60 | 16–17.10.2026 |

- Итераций много: у первого чанка `styleframes4v2…v23` (22 версии стиль-кадров), у второго `styleframes4c2b…z` (~25), каталоги рендера `render` … `render9`, сборка полного фильма в `render6/full13` ссылками.
- Результат в TikTok (17.10, 4 часа): 212 просмотров, 13 % лайков, но среднее время просмотра 8 с из 84, досмотрели 0,8 %. Причины названы в `ошибки.md` (почти чёрный первый кадр, слишком длинно для холодной аудитории). К 18.10 тот же ролик набрал ~1,5 тыс. просмотров.
- Что автор считает сильным: «спектакль с эскалацией и юмором» (фонтан пиксельных монет, шторм поп-апов, множащиеся окна, глобус и череп), а не настроение.

## 2. Конвейер по шагам

1. **Приём.** Трек в `<проект>/music/`, текст читать только ради тайминга, мир артиста по обложкам и альбомному концепту. Подробно — `skills/music-visual/SKILL.md` §1.
2. **Синхрон.** `librosa` (в venv ComfyUI): kicks (рост огибающей <150 Гц на 20 %), snares, вокальные онсеты (HPSS 250–4000 Гц), слова привязаны к онсетам ±150 мс, смешки `ha*_syllables`. Whisper (`mlx-community/whisper-large-v3-turbo`) даёт только черновик слов. Итог — `files/web20.sync.json` (образец формата: массивы времён в секундах).
3. **Мир и схема.** Один концепт («старый интернет: форумы, ASCII, немного крипты, Windows, шрифты и анимации эпохи») + `files/v4_scheme.json` (правила, чанки по ~15 с на границах секций, у сцены: время, строка, идея, зачем). Схему обновлять при каждом решении.
4. **Движок.** Каждая сцена — модуль `src/v4/<чанк>_<сцена>.js`, страница чанка `reel4cN.html` → `reelN.js` → `timelineN.js`. Страница выставляет `window.READY`, `window.seek(t)`, `window.renderAt(t)`; размер берётся из `?w=&h=`; все пиксельные константы умножаются на `W/1920`; сразу пишутся ветки `H > W` для вертикали. Примеры в `files/engine/`.
5. **Кадры.** Статический сервер + Playwright:
   ```
   python3 -m http.server 8431 --bind 127.0.0.1 --directory ~/films/showcase
   node render.mjs <moment> <t> out.png [w] [h]            # один кадр
   node frames4c3.mjs render6/c3v6 30.0 45.77 60 1920 1080  # диапазон, JPEG q=0.93
   ```
   Chrome запускается так: `chromium.launch({channel:'chrome', args:['--enable-gpu','--ignore-gpu-blocklist','--use-angle=metal']})`. Кадр забирается `canvas.toDataURL('image/jpeg', q)`. Для эффектов с хвостом (afterimage) перед диапазоном нужен pre-roll (`PRE` в `frames4c5.mjs`).
6. **Ворота «стиллы».** Перед полным рендером агент присылает стиль-кадры и ±2–3 кадра вокруг каждого события; рендер только после «да». Контактные листы — `files/scripts/mont.sh` (ffmpeg xstack).
7. **Сборка фильма.** Каталог `render6/full13/00000.jpg…` целиком из симлинков на нужные версии (`ln -sfn`); карта «какой каталог кормит какой диапазон» проверяется скриптом по `readlink` до любого мастер-рендера. Пример для вертикали — `files/vertical/assemble_vertical.py` + `assembly.json`.
8. **Кодирование.** Шаблон — `files/scripts/finish_c5.sh`:
   ```
   ffmpeg -framerate 60 -start_number N -i dir/%05d.jpg -ss T -i web20.wav -map 0:v -map 1:a \
     -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 320k -movflags +faststart tmp.mp4
   ffmpeg -v error -i tmp.mp4 -f null -      # должно быть тихо, только потом mv
   ```
   Полный фильм: `-af apad -t <длина>` (не `-shortest`, он срезал последние кадры тега).
9. **Финальный проход.** Скрипт-аудитор `skills/music-visual/scripts/analyze.py` (CUT/HIT/STATIC, OFF-BEAT, MISSED), листы каждые 0,5 с, исправления пачкой по чанкам. После «да» — вертикаль (шаблоны `skills/music-visual/templates/`), 1440p автор отменил.
10. **Звук после кодирования.** `ffmpeg -i out.mp4 -af ebur128=peak=true -f null -`; мастер трека −8,2 LUFS и +0,9 dBTP хрипел после AAC → дорожку опустили на 2 дБ (`volume=-2dB`, видео `-c:v copy`): пики −1,2 dBFS, −10,3 LUFS.

## 3. Инструменты и версии

| Что | Версия / источник |
|---|---|
| Node | 26.7.0 |
| Playwright + Chrome (channel chrome) | локальная установка, `--use-angle=metal` |
| ffmpeg | 9.0.2 (homebrew) |
| three.js | 0.186, через importmap (+ `examples/jsm` RoomEnvironment) — https://github.com/mrdoob/three.js |
| Монета 3D | glb с Sketchfab (CC BY, указать автора в посте) |
| Bitcoin Core 31.1 (arm64, regtest) | https://bitcoincore.org — настоящее окно кошелька для кадра, снимок `screencapture -l` |
| Окна Win98 | https://github.com/GreatBigFerg/Windows98 (идея и вид окон) |
| Met Open Access API v1.1 | `https://collectionapi.metmuseum.org/public/collection/v1.1/search`, только `isPublicDomain`; v1 search отвечает 410 |
| librosa, scikit-image, OpenCV, fontTools, spandrel | в `~/comfyui/.venv` |
| 4x_foolhardy_Remacri.pth | апскейл-модель для ComfyUI (скачана из OpenModelDB) |
| ComfyUI + Z-Image Turbo GGUF | https://github.com/comfyanonymous/ComfyUI, https://github.com/city96/ComfyUI-GGUF |
| Ornament (инструмент автора, `lab.23ag.one/ornament`) | см. проект 14; экспорт PNG ограничен 900 px, поэтому берётся SVG и растеризуется на странице |

## 4. Модели и настройки

Генерация (ночные плиты, аватары) — `files/gen/gen.py`, граф ComfyUI зашит в функции `graph`:

| Параметр | Значение |
|---|---|
| UNet | `z-image-turbo-Q8_0.gguf` (UnetLoaderGGUF) |
| Текстовая модель | `Qwen3-4B-Q8_0.gguf`, type `lumina2` (CLIPLoaderGGUF) |
| VAE | `ae.safetensors`, декод `VAEDecodeTiled` tile 512 / overlap 64 |
| Сэмплер | KSampler: `euler` / `simple`, 9 шагов, CFG 1, denoise 1 |
| Негатив | `ConditioningZeroOut` от позитива (негативного промпта нет) |
| Шифт | `ModelSamplingAuraFlow` shift 3 |
| Размер | 1024×576 (плиты), 512×512 (аватары); латент `EmptySD3LatentImage` |
| Сиды | вручную: 11, 12, 13 … (jobs), 401/977 (купола), 700–708 (аватары) — «a/b» на одном сиде не повторять |
| Скорость и память | 128 генераций, 127 успешных, медиана 57 с, диапазон 35–262 с на кадр; ComfyUI только GGUF Q8, своп до ~9,5 ГБ допустим |
| Апскейл | Remacri ×4 через spandrel на MPS, `half`, тайлы 256 с отступом 16, потом Lanczos до нужного размера (`files/gen/upscale.py`) |
| Постобработка | всё остальное делает движок: ASCII-проход, halftone «Газета», штрих «Гравюра», пороговый «Ксерокс», glitch-набор `c3_fx.js` |

LoRA не использовались (Z-Image Turbo «как есть»). Генерируются 4–6 сидов на сюжет, руки проверяются на 100 %.

## 5. Промпты (из `files/gen/jobs*.json`)

Все формата `[папка, имя, промпт, w, h, seed]`.

1. **Ночное found-photo (jobs6, `D_god/god_a`, сид 401):** «Creepy found photograph at night, lo-fi digital camera, harsh direct on-camera flash falling off into pitch black, heavy noise and grain, slight motion blur, desaturated sickly cyan-green tint, early-2000s Russian city at night atmosphere, no recognisable faces, an orthodox church golden onion cupola with a cross on top at night seen from below against a black sky, falling snow lit by the flash, bare tree branches». Результат: кадр, который стал основой «Бог/люди/рыбы/сукам» в чанке 4 после Remacri; префикс — шаблон для всей серии (вспышка, зерно, зелёно-голубой налёт, ранние 2000-е, «no recognisable faces»).
2. **Метро (jobs6, `D_people/people_a`):** тот же префикс + «a crowded night metro platform in Moscow, many people in dark winter jackets, faces smeared by motion blur, harsh flash, tiled wall, dim fluorescent light». Результат: ночная плита этой серии: такие плиты шли в «хук 1» (переключение обработок Ornament на 1/8 онсетах, любимая энергия автора) и в чанк 4.
3. **Лиминальный проход (jobs7, `C_c3x/passage_a`, сид 11):** «Creepy liminal found photograph at night, harsh on-camera flash…, cheap compact digital camera 2005, … wet surfaces, unsettling empty atmosphere, no visible faces, an empty night underground pedestrian passage, tiled walls, a long corridor vanishing into darkness, one flickering fluorescent tube». Результат: лестницы и переходы в чанке 3 («мрачно криповые» — автору нравились, но «не в тему к треку», см. ошибки).
4. **Колодец лестницы (jobs7, `well_a`):** «…a concrete stairwell seen from directly above, spiral of railings going down into darkness».
5. **Аватар вебкамеры (jobs_c5, `ava_1`, сид 700):** «lo-fi 2006 webcam photo, 640x480, heavy sensor noise and JPEG compression, dark bedroom at night lit only by the cold blue glow of a computer monitor, anonymous person, no recognisable face, no text, a young man in a dark hoodie, hood up, face hidden in shadow, looking down at the keyboard». Результат: 9 аватарок для страницы «принц» в чанке 5 (лица всегда скрыты).
6. **Хромовый текст (jobs, `A_text3d/text_a`, сид 11):** «Early-2000s 3D render of the word "WEB 2.0" in thick polished chrome letters with blue beveled edges and glossy reflections, floating on a pure black background, dramatic studio lighting, slightly tilted three-quarter view, 2003 CGI look, lo-fi». Результат: ранний черновой вариант заголовка; в финале слово делал движок (3D/ASCII), потому что генерация не держит буквы.

Остальные банки: `jobs.json` (24 задания, глобус/орб/текст), промпты остальных серий читать в самих json.

## 6. Правила вкуса и решения автора (кратко; полный список — в `skills/music-visual/SKILL.md` §6)

- Один цельный мир («старый интернет»); внутри мира годится всё, вне — ничего. Буквальные гэги по строкам — главный провал.
- Интерфейсы только настоящие, в родном масштабе, по скриншотам эпохи (phpBB 2007 Verdana 11 px, XP Luna Tahoma 8 pt, Chrome, Bitcoin Core Qt). «Интерфейсы реальные, этот слишком фейк».
- Текст не трясётся: акценты уходят в свет, фон и камеру. Штампы («[Тред закрыт]» штампом) — слоп.
- «Всё в меру»: вспышка на каждые полдоли дала «ничего не понятно, посыпался слоп»; вспышки только на сильных ударах, 2–3 кадра.
- Склейки и вспышки только на реальных онсетах; кики синкопированные, сетка восьмых даёт промахи.
- Кадр заполнен реальным содержимым; пустота — жалоба №1.
- Один и тот же ассет в двух сценах — нет («хватит пихать везде фотку эту»).
- Не пересматривать утверждённое: исправляя тайминг, восстанавливать утверждённую версию кода.
- Больше Opus разрешено на сложные сцены; но 12 и 8 прогонов рендера на правку — это «тумач»: правки копить и вносить пачкой.

Какие уроки клипа вошли в скилл `music-visual` (проверено по тексту скилла): порядок работы §0; синхрон (рассинхрон Whisper на повторном припеве, intro без регулярного кика); «концепт-мир сначала»; «стиллы — слайд-шоу»; «не повторять приёмы»; «дозировать вспышки»; «слепые вставки запрещены»; движок с первого дня независим от разрешения и ориентации; FX-гигиена (затухание RGB-сплита, overscan ≥4 %, красный на инверсии становится голубым); роль агентов и «ворота стиллов»; контракт вертикали (x 60–960 / y 220–1500); аудио-QA на готовом mp4; доставка в `~/Desktop/<проект>` + `~/Movies/<проект>`. В скилл **не** вошло и описано только здесь: параметры генерации Z-Image и апскейла (§4), список сцен/аппаратные приёмы конкретных чанков (в `files/showcase-CLAUDE.md`), точные цифры TikTok-результата, история поломок инструментов (`ошибки.md`).

## 7. Файлы в `files/`

| Путь | Что |
|---|---|
| `showcase-CLAUDE.md` | Dev Notes всех чанков: что сделано, внешние зависимости, QA-инструменты, решения «владелец сказал» по сценам |
| `v4_scheme.json` | схема клипа |
| `web20.sync.json` | образец синхрона трека |
| `scripts/` | рендер кадра/диапазона (Playwright), кодирование чанка, листы, пакетные скрипты |
| `gen/` | `gen.py` (txt2img через ComfyUI API), банки промптов, апскейл Remacri |
| `globe/` | сегментация швов фото-глобуса и развёртка в плоскую карту |
| `engine/` | страница-рендерер, таймлайн, 3D-ASCII, ASCII-рампы, glitch-набор, хелперы вертикали |
| `vertical/` | сборка вертикали по индексам кадров |
| `_sources.json` | откуда скопировано |

Не скопировано (слишком велико или чужое): кадры, mp4, ассеты Met, three.js (vendored), тексты трека.

## 8. Ссылки

- Скилл-родитель: `skills/music-visual/`; фронтенд-правила для страниц внутри видео: https://github.com/23ag1/frontend-quality
- Чужой mood-видео на тот же трек (только как референс подачи): https://youtu.be/XSE5Kwefwls
- Met Open Access: https://www.metmuseum.org/about-the-met/policies-and-documents/open-access
- Windows98 (окна): https://github.com/GreatBigFerg/Windows98
- three.js: https://github.com/mrdoob/three.js; Playwright: https://playwright.dev; librosa: https://librosa.org
