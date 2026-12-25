# 01. Вертикальные ролики «истории из ИИ-картинок» (тру-крайм, городские легенды)

## 1. Что это и что получилось

Конвейер: одна команда превращает JSON-манифест (кадры, промпты, реплики) в готовый вертикальный mp4 со звуком.
Видео не генерируется: только статичные AI-кадры + движение камеры на монтаже (zoompan), закадровый голос, зерно/аналоговый грейд, атмосфера. Лиц в кадре нет никогда: показываются предметы, интерьеры, руки, спины.
Все истории вымышленные, русская провинция 80-х – 2000-х, сухой протокольный тон.

Сделано 9–10.09.2026 за два дня (всё локально на Mac M5, ~18 ГБ доступной памяти, платных API нет).

| Файл | Серия | Длина | Что это |
|---|---|---|---|
| ep01_sestra | sestra | 35,6 с | первая проба (бытовое «признание»); автор забраковал («в мусор») |
| ep02_olhovaya_p1 | Ольховая, 6, ч.1 | 71,3 с | первый ролик, прошедший все рубежи приёмки |
| ep03_olhovaya_p2 | Ольховая, ч.2 | 48,6 с | |
| ep04_olhovaya_p3 | Ольховая, ч.3 | 41,7 с | |
| ep05_dispetcher | «Ночная смена на 14-м» | 44,6 с | одночастёвка |
| ep06_kotelnaya_p1 | «Котельная на Заречной», ч.1 | 36,8 с | |
| ep07_kotelnaya_p2 | Котельная, ч.2 | 36,9 с | |
| ep08_chainik | «Ставь чайник» | не собран | манифест есть, сборка остановлена приёмкой по озвучке (15 перегенераций куска из 17) |

Формат: 1080×1920, 30 fps, h264 CRF 21, ~−16 LUFS, 9–23 МБ. Запланированная длина 30–40 с, реально 36–71 с (кадры растягиваются под голос, плотный текст в 40 с не влезает).
Время сборки (из каталога): эпизод целиком 16–30 мин (ep05: 980 с = кадры 661 + озвучка 276 + монтаж 37); пересборка с кэшем: 40–95 с.

## 2. Конвейер по шагам

```
идея → сюжет (пишет отдельная «голова», см. §5.1) → манифест JSON
→ проверка сценария (lint) → самопроверка детекторов (selftest)
→ кадры: draw-things-cli + Z-Image Turbo (кэш по номеру кадра)
→ рубеж 2: проверка кадров (лицо, нечитаемый текст, пустой кадр) с автоперегенерацией другим сидом
→ озвучка: ESpeech-TTS-1 podcaster (F5), клон голоса с образца, кусок за куском
→ рубеж 1: проверка каждого куска озвучки (акустика + распознавание), до 5 попыток с разными сидами
→ тайминги (кадр растягивается под реплику) → клипы (zoompan, зерно, аналоговый грейд) → concat копией
→ голос → атмосфера (синтез в ffmpeg, приседает под голосом) → сведение
→ рубеж 3: проверка готового mp4 (дорожка, громкость, тишина в начале) → каталог SQLite
```
Команды:
```bash
python build.py episodes/ep05_dispetcher.json            # всё
python build.py episodes/ep05_dispetcher.json --check    # проверить манифест, оценка длины
python build.py episodes/ep05_dispetcher.json --only 6   # перегенерить кадр 6
python build.py episodes/ep05_dispetcher.json --skip-gen # пересобрать монтаж без картинок
python build.py episodes/ep05_dispetcher.json --no-audio
python build.py episodes/ep05_dispetcher.json --allow-artifacts   # осознанно снять приёмку
```
Очередь: отдельным процессом (закрытие сессии её не обрывает). Картинки кэшируются по номеру кадра в `work/<id>/shots/`, куски озвучки по отпечатку «текст + голос + параметры» в `work/<id>/vo/`.

## 3. Инструменты и версии

| Что | Версия / источник |
|---|---|
| Генерация картинок | `draw-things-cli` v1.20260716.0 (версия должна совпадать с приложением Draw Things), https://github.com/drawthingsai/draw-things-community/releases ; модель `z_image_turbo_1.0_i8x.ckpt` (Z-Image Turbo, 8-бит, Apache 2.0); работает офлайн (`--offline --no-download-missing`) |
| Речь (основная) | ESpeech-TTS-1 «podcaster» (2,5 ГБ, архитектура F5, Apache 2.0), https://huggingface.co/ESpeech ; запуск через `f5-tts` 1.1.22 в отдельном venv `.venv-tts` (torch 2.14, MPS) |
| Ударения | `ruaccent` 1.5.8 (turbo3.1) + свой словарь `assets/stress.json` |
| Вокодер | Vocos mel-24khz |
| Речь (быстрая/запасная) | Silero TTS v4_ru (38 МБ), https://models.silero.ai/models/tts/ru/v4_ru.pt ; голоса aidar, baya, kseniya, xenia, eugene; SSML-разметка |
| Распознавание для приёмки | `mlx-whisper` 0.4.3 (whisper-large-v3-turbo, MLX) |
| Лица и текст в кадре | системный Vision (macOS) через `pipeline/vision.py`; положительный контроль `assets/qa/face_control.png` (в `files/` не копировался: картинка) |
| Монтаж | ffmpeg 9.0.2 (homebrew, без libfreetype), текстовые карточки Pillow 12.3 |
| Запасные бэкенды картинок | `dtscript` (JS в приложении), `drawthings` (HTTP API на :7860), `mflux` 0.19.1 (не читает модели Draw Things) |
| Python | 3.12; два окружения (`.venv`, `.venv-tts`) из-за конфликта зависимостей |
| Тестировалось и не взято | Qwen3-TTS (пакет `qwen-tts` 0.1.1; пример на CUDA/flash_attention, на Mac переводить на MPS+sdpa; 3,4 ГБ, медленно), ESpeech SFT-256K и RL-V2 (хуже podcaster по слуху автора) |

## 4. Модели и настройки

Картинки (Z-Image Turbo через Draw Things CLI):
| Параметр | Значение |
|---|---|
| steps | 8 |
| guidance / negative | не задаются: turbo дистиллирован без CFG, негатив игнорируется (в CLI уходит только если `guidance` задан явно) |
| размер генерации | 1152×2048 (кратно 64; 1080 не делится на 64), на монтаже доводка до 1080×1920 |
| seed | `seed_эпизода + номер_кадра` (ep02: 7719, ep03: 8823, ep04: 9161, ep05: 5507, ep06: 3344, ep07: 3345, ep08: 6104) |
| время | 80–100 с на кадр |
| LoRA | не использовались |
| апскейл | нет; монтаж через supersample + zoompan на 2160×3840 (нагружает процессор) |

Единый стиль сериала (`style_suffix`, пример ep02/ep06, «улика с плёнки»): `shot on expired 35mm film with a direct on-camera flash at night, harsh light falloff into pure black, deep crushed shadows, sickly green and amber colour cast, heavy film grain, damp peeling late-soviet interior, chipped paint, cold humid air, police evidence photograph, unglamorous, deteriorated, nobody present, no people, no faces, no bodies`. В ep08 добавлены привязки к эпохе: `…in 1996 … nothing modern anywhere, no plastic gadgets`.

Монтаж/грейд (`look` во всех эпизодах-триллерах):
| Параметр | Значение |
|---|---|
| grain / saturation / contrast | 14 / 0.62 / 1.12 |
| zoom_max / pan_zoom | 1.16 / 1.13 |
| crf / preset | 21 / по умолчанию |
| analog | softness 0.5, chroma_shift 3 px, smear 2 кадра tmix, flicker 0.035 (8.5 Гц), jitter 3 px, vignette 0.75, black_level 0.02 |
| текстовые карточки | Pillow, fontsize 74, line_spacing 20, зерно на карточках включено |
| чёрные кадры | проходят тот же грейд (ровная заливка посреди зерна читается как обрыв файла) |

Озвучка (`tts` ESpeech, из манифестов):
| Параметр | Значение |
|---|---|
| engine / checkpoint | `espeech` / `podcaster` (подменяются одним файлом: sft, sft95k, podcaster, rl1, rl2) |
| speed | 0.95 («тараторит» на 1.0; 0.9 вместе с другими правками дало вязкую речь) |
| nfe_step | 40 (в f5_synth по умолчанию 32; больше — чище и медленнее) |
| образец голоса | `assets/voice/reference.wav` 10–15 с + дословная расшифровка в `reference.text`; на данный момент образец временный (сгенерирован Silero), поэтому подача ровная; живая запись заменила бы его без правок кода |
| паузы | `pause_short` 220 мс, `pause_long` 520 мс, `breaks` {«,»: 90, «.»: 330}; `min_words` 4 (куски короче 4 слов приклеиваются к следующему) |
| tighten | подрезка только краёв куска (порог −55 дБ), внутри вставленные по манифесту паузы не трогаются |
| проверка куска | до 5 попыток: сиды (11, 777, 2024, 31337, 90210), темп ×(1.0, 0.88, 1.10, 0.95, 1.0) |
| lead / tail | 0.12 / 0.46 с тишины до и после реплики |

Звук (`audio`): `ambience_gain` 0.085, `duck: true` (sidechaincompress), слои: rumble 0.55, wind 0.3, vinyl 0.4, dust 0.3, dread 0.45, whine 0.14. Цепочка голоса: `highpass=f=85`, `equalizer=f=180:g=1.5`, `equalizer=f=2700:g=3`, `acompressor=threshold=0.06:ratio=4:attack=8:release=160:makeup=2`, `deesser=i=0.35`, `aecho=0.9:0.55:38|72|127:0.22|0.14|0.08`. Фон — максимально тихий, виниловый треск и пространственная реверберация (пожелание автора), не «радиопомехи».
Список слоёв атмосферы: room, air, hum, murmur (нейтральные); wind, rumble, hiss, whine, pulse, drip, vinyl, dust (мрачные); музыка dread/dread_high. Предметные звуки (посуда, шаги) шумом не подделать: брать файл CC0 (freesound.org с фильтром CC0, archive.org, Wikimedia Commons).

## 5. Промпты

### 5.1. Бриф для «головы-сценариста» (дан автору отдельным чатом; реально использованный)
Сюжеты пишет отдельный чат, не конвейер. Ключевое из брифа: ролик ≈ минута, людей в кадре нет, поэтому каждый поворот сюжета должен иметь предметное выражение (остывший чайник, снятая трубка, собранные сумки, детский сапог в яме). Что провалилось: загадка без жертвы (лифт, который вызвали с 14-го этажа в 13-этажном доме; котельная, где год крутился счётчик газа): «странность есть, пострадавшего нет»; детали перечислялись, а не нагнетались («каждая следующая деталь обязана делать хуже»; проверка: поменяй факты местами, если ничего не изменилось — это список). Обязательные элементы каждой истории: жертва с именем и одной очеловечивающей подробностью, обычное (нормальная жизнь до слома), слом (событие с датой и временем), цена (потеряно необратимо), нагнетание (3–4 факта по нарастанию), свидетель или запись, ровно одна несходящаяся деталь, которая нигде не объясняется, последствие. Нельзя: финал прямым вопросом зрителю, мистика вместо сюжета, больше одной необъяснённой линии, развязка «объясняющая всё», современные предметы в старом времени, инопланетяне. Структура: одна/две/три части (≈половина/треть/шестая часть потока), между частями открытая концовка = новый несходящийся факт, последняя часть без заявки на продолжение. Образец удачной завязки: мать и девятилетний сын, брат-освободившийся, собранные сумки в прихожей, чай в четырёх кружках при трёх жильцах, магнитофон с записью «не выключай».
Файл `files/CLAUDE.md` содержит полные правила эпизода.

### 5.2. Показательные промпты кадров (из манифестов, `files/episodes/`)
К каждому клеится `style_suffix`. Принцип: описывать только предметы и «нет людей», называть камеру («low three-quarter view…», «straight-on view…»).
1. ep02 кадр 2 (вход в дом, ночь): «low three-quarter view of the entrance to a five-storey grey panel apartment block at night, heavy steel door with a broken spring closer standing slightly open, one bare yellow bulb in a wire cage above it directly over the lens…» — реплика «Ольховая, шесть. Март девяносто седьмого.» Результат: принят приёмкой, лицо не нашлось.
2. ep02 кадр 7 (улика-магнитофон): «low view from floor level under a kitchen table, an old reel-to-reel tape recorder in a scuffed wooden case standing on worn herringbone parquet, its small indicator lamp still glowing dull orange, both reels motionless…» — ключевой предмет сюжета.
3. ep02 кадр 23 (человек без человека): «corner of a child's room, a school satchel propped against a folding cot, exercise books and a pencil case on a small desk, hand-drawn pictures pinned to floral wallpaper, a knitted blanket half slid onto the floor…» — жертва показана вещами.
4. ep02 кадр 4: «straight-on view of an apartment door numbered 14 on a dark stairwell landing, quilted brown dermantine upholstery split along one seam with grey wadding pushing out, a torn paper evidence seal…» — улика (печать).
5. ep08 кадр 3: «tiny kitchen of a soviet flat in 1996 at dusk, enamel kettle on a gas stove, oilcloth on the table, two cups set out, cheap net curtain, mid nineties fittings only, nothing modern, empty room, nobody present».
6. ep08 кадр 4: «close view of a black rotary dial telephone on a doily covered stand in a soviet hallway… 1996 interior, nothing modern nearby, harsh flash, nobody, no hands».
7. ep06 кадр 3 (интерьер котельной): «interior of a disused boiler house, two huge riveted boilers cold and rust streaked, pressure gauges at zero, thick pipes crossing overhead, puddles on concrete, deserted, nobody».
8. Антипример (ep08 кадр 6): «…warning plates without readable words…» — модель всё равно дорисовала таблички с абракадаброй («PAFPE IL», «BAKNA»); кадр ушёл на автоперегенерацию. Правило: предмет с надписью не называть вовсе, а если нужен по сюжету — «face down, blank reverse side, no writing».
9. Антипример для людей: `crowded table`, `blurred figures`, `guests` читаются как приглашение нарисовать лицо; писать, чего в кадре нет: `deserted`, `no people anywhere`, `only the object`.

### 5.3. Образцы реплик и разметка
Манифест `vo`: разговорный русский короткими фразами; `||` длинная пауза, `|` короткая, `_слово_` логическое ударение (работает только на Silero; для ESpeech разметка снимается), `+` перед ударной гласной: `зам+ок`. Примеры: «Митя собирал _голоса_. || Записывал радиоспектакли, разговоры соседей, голос матери.», «Соседи говорили: | Валя боялась не _брата_. || А _тех_, кто к нему ходил.»
Первый кадр — `text` с крючком («Дверь была\nзаперта изнутри.\n\nВнутри —\nникого.»), `black` в середине как пауза перед поворотом, `move` чередовать (два `in` подряд читаются как заедание).

## 6. Правила вкуса и решения автора

- Только предметы, интерьеры, руки, спины. Лиц нет никогда (блокируется автоматически).
- Истории вымышленные, не выдавать за реальные; без инопланетян; финал не вопросом зрителю («что бы сделал ты?» не работает), работает незакрытая деталь и одна внутрисюжетная нестыковка, которую приходят разбирать в комментариях.
- Плотность важнее длины: 15 кадров по 2–3 с лучше, чем 11 по 3,5–4 с. Не быстрее речь, а меньше пауз.
- Голос: подкастерский клон с образца; не радио/«шуми́т», фон = тихий винил с реверберацией. Автору не нравилось: монотонное чтение без акцентов, радиопомехи, слитные слова («голосай»), неверные ударения («валИн» вместо «вАлин», «кружкАх» вместо «крУжках»), призвук «ф» на конце («говорилиф»).
- Брак останавливает выпуск, а не превращается в предупреждение: автор требует ловить максимум артефактов автоматически и «не предупреждать, а ловить и переделывать».
- Если брак в одном куске, менять этот кусок, а не пересобирать весь эпизод (поэтому кэш озвучки на уровне куска).
- Один-два эпизода-пробы можно выбрасывать (ep01 «в мусор»); результат нужно отдавать, а не уходить в инфраструктуру («ТАК А ГДЕ ГОТОВЫЙ ВИДОС ТО»).
- Для серии: между частями новый факт, который не сходится; финальная часть без заявки на продолжение.

## 7. Файлы в files/

- `CLAUDE.md` (= AGENTS.md в оригинале), `README.md`: правила проекта и описание для проектирования платформы (стек, приёмка, грабли, формат манифеста, железо).
- `build.py`, `pipeline/*.py`, `tools/*.py`: код конвейера (манифест, бэкенды картинок, TTS, просодия, видео/звук, приёмка, Vision, каталог; синтез F5, проверка кусков f5_check, selftest).
- `episodes/*.json`: манифесты ep02–ep08 и первый `episode_01.json`.
- `assets/stress.json`: словарь ударений. `catalog_dump.md`: текстовая выгрузка каталога (сборки, время по стадиям, перегенерации, завязки).
- Не копировались: `assets/voice/reference.wav`, `.venv*`, mp4, база целиком, картинки.

## 8. Ссылки

- Draw Things CLI: https://github.com/drawthingsai/draw-things-community/releases
- ESpeech: https://huggingface.co/ESpeech (podcaster, RL-V2, SFT)
- F5-TTS: https://github.com/SWivid/F5-TTS ; ruaccent: https://github.com/Den4ikAI/ruaccent
- Silero models: https://models.silero.ai/models/tts/ru/v4_ru.pt
- Qwen3-TTS (пробовали, не взято): https://github.com/QwenLM/Qwen3-TTS
