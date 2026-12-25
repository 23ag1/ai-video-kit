# Исследование A: как профессионалы делают стилизованную анимацию и где в этом AI (на 2026-12-07)

Фокус по запросу владельца: только картинка — стиль, look персонажа, движение на экране, look сцены. Сюжет, сценарий, озвучка, липсинк к аудио и монтаж не разбираются.

Легенда: **[факт]** — есть ссылка на источник, проверено. **[вывод]** — моё предположение. **[не проверено]** — не подтверждено найденными источниками.

Ограничение метода: поиск дал много вторичных материалов (агрегаторы, вендорский блог, SEO-страницы). Первичных источников (YouTube-разборы, making-of, лицензии в репозиториях) открыто мало. Где не открылся первичный источник, это отмечено.

---

## 1. Визуальная разработка и стиль

**Что делают профессионалы руками.** Style frames, style bible, цветовые скрипты, ручные референсы художника. AI в этой роли — для исследования, не для финала. [вывод]

**Известные практики 2026:**
- Hakoniwa (ComfyUI, 2026): 4:20 анимированного шорта за три дня, сделан через Comfy Agent. Источник: [ComfyUI customer story](https://comfy.org/customers/hakoniwa-yui/) [факт, описание с вторичного изложения; детали процесса не проверены].
- Xindi Zhang (Oscar-shortlisted thesis, ComfyUI teardown 23.06.2026): SD 1.5 + IP-Adapter + ControlNet для style transfer, собственные LoRA на собственных фото городов, собственные иллюстрации как style guide. Источник: [blog.comfy.org](https://blog.comfy.org/p/the-tool-that-expands-my-art-xindi) [факт]. Важно: автор не описывает борьбу с мерцанием и не называет ограничения [факт из статьи].

**Style-reference методы (что известно):**
- IP-Adapter (h94/IP-Adapter): лицензия Apache-2.0, поддерживает SD 1.5 и SDXL; FLUX в карточке не упомянут. Источник: [huggingface.co/h94/IP-Adapter](https://huggingface.co/h94/IP-Adapter) [факт]. Коммерческое использование: отдельного заявления на карточке нет, только тег лицензии.
- InstantStyle: страница HF вернула 401, проверить не удалось [не проверено].
- Midjourney `--sref`: по официальным условиям бизнес с выручкой более $1M в год должен быть на плане Pro или Mega для владения и коммерческого использования. Free-план — некоммерческий. Источник: [docs.midjourney.com](https://docs.midjourney.com/docs/terms-of-service) (через поиск) [факт по поиску; цены по сторонним сайтам не проверены].
- FLUX.2 [klein]: модель 4B — Apache 2.0; модель 9B — FLUX Non-Commercial License (коммерческое использование без отдельного соглашения запрещено). Источники: [huggingface.co/black-forest-labs/FLUX.2-klein-4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), [FLUX.2-klein-9B LICENSE](https://huggingface.co/ModelsLab/FLUX.2-klein-9B/blob/main/LICENSE.md) (зеркало, не официальный) [факт].
- FLUX.1 Kontext dev: FLUX.1 [dev] Non-Commercial License. Страница заявляет, что выходы можно использовать коммерчески, но условия — по лицензии [факт; текст лицензии не читан].
- Qwen-Image-Edit-2509: Apache 2.0 (карточка). Требования к железу не указаны, пример кода переключается на `mps` для Apple [факт].
- Z-Image-Turbo (Tongyi-MAI): Apache 2.0; 6B, «fits comfortably within 16G VRAM»; Mac — только через Draw Things / DiffusionBee, явного заявления нет [факт]. Источник: [huggingface.co/Tongyi-MAI/Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo).

**Тренировка собственного style LoRA.** Практика есть (Xindi Zhang), но методики по времени/железу на Mac в найденных источниках нет [не проверено].

**Ограничения (Netflix, 08.2025).** Для партнёров Netflix: нецелевое использование (мудборды, референсы, временные мокапы) допустимо при предварительном уведомлении; готовые ассеты с GenAI в финале — нельзя (Netflix сам может); изменение персонажа или перформанса требует письменного одобрения; обучение на производственных данных запрещено. Источник: [Kidscreen](https://kidscreen.com/2025/08/28/netflix-releases-guidelines-for-using-generative-ai-in-content-production), [Tubefilter](https://www.tubefilter.com/2025/08/26/netflix-ai-guidelines/) [факт по вторичным пересказам; полный документ не читан]. Вывод для нас: как минимум лучше держать AI в референсах и заготовках, а не в финальных кадрах персонажа.

---

## 2. Персонажи: турнарунды, model sheet, 2D→3D

**Турнарунды и model sheet с AI.** Первичных кейсов с процессом не найдено [не проверено]. Практика, которая подтверждается косвенно: edit-модели (nano-banana-pro/edit, Seedream 5.0 Pro edit, GPT Image 2 edit, FLUX.2 klein edit) используются как «переделка первого кадра по референсам» в продакшн-примере fal.ai (ниже). Источник: [fal.ai blog, июль 2026](https://fal.ai/blog/from-clay-3d-render-to-a-real-action-short-a-3d-to-ai-pipeline-with-total-control) [факт].

**Ограничения edit-моделей (из fal.ai):** модели склонны «рекомпозировать» кадр (отъезжать, центрировать); помогли пространственные описания и формулировка «geometry-lock»; соотношение сторон референса переопределяло кадр; перспективный дрейф в keyframe переносится в видео. Источник: та же статья [факт].

**Image-to-3D (открытые модели):**
- Hunyuan3D 2.1 (Tencent, 13.06.2025): полностью открыт, PBR-модель, код обучения. Лицензия Tencent Community: **исключает ЕС, Великобританию и Южную Корею**; выше 1 млн MAU нужна отдельная лицензия. Текст не говорит явно о коммерческом использовании выходов, но «Tencent claims no rights in Outputs». Источники: [huggingface.co/tencent/Hunyuan3D-2.1 LICENSE](https://huggingface.co/tencent/Hunyuan3D-2.1/blob/main/LICENSE), [github Tencent-Hunyuan/Hunyuan3D-2.1](https://github.com/Tencent-Hunyuan/Hunyuan3D-2.1) [факт]. Требования: shape ~10 GB, texture ~21 GB, вместе ~29 GB [факт]. Mac: официального Apple Silicon нет; сообщество портировало (MPS, 16 GB минимум, 24 GB рекомендовано), текстуры на Mac по умолчанию отключены — выход обычно без текстуры [факт; сторонний репозиторий VladimirTalyzin/hunyuan3d-2.1-mac, не проверен по коду].
- Hunyuan3D 3.0 (16.09.2025): закрытые веса, открытый вариант — Omni, статус не подтверждён [факт по пресс-материалам; проверить на GitHub].
- TRELLIS.2-4B (Microsoft, карточка): MIT; выход — меш с PBR; нужна NVIDIA с 24 GB; только Linux [факт, huggingface.co/microsoft/TRELLIS.2-4B; github.com/microsoft/TRELLIS.2]. На Mac — не работает нативно; TRELLIS-Mac существует как порт [не проверено].
- Meshy: все платные планы — коммерческое право; бесплатные модели под CC BY 4.0 (атрибуция) [факт, docs.meshy.ai, через поиск].
- Tripo: противоречивые формулировки по бесплатному плану (help page говорит, что выходы бесплатного пользователя остаются за Tripo; блог — что Free некоммерческий) [факт по расхождению источников]. Для коммерции — только платный план, с записями.
- Rodin: условия не найдены [не проверено].

**Чистка после 3D (retopo, UV, sculpt).** Этот шаг профессионалы делают вручную (Blender/ZBrush/Maya). Инструмент для автоматизации в StableGen: LATO.2 (low-poly retopo) и Make Solid [факт, github sakalond/StableGen]. Качество для персонажей не проверено [не проверено].

---

## 3. Риг и движение

**Авто-риг:**
- UniRig (VAST / Tsinghua, SIGGRAPH'25): MIT (README); скелет + скиннинг; минимум 8 GB VRAM для генерации; Python 3.11 [факт, github VAST-AI-Research/UniRig]. Полных чекпойнтов на Rig-XL пока нет по README [факт, дата не указана].
- SkinTokens (VAST, arXiv 2602.04805, февраль 2026): MIT (карточка HF) [факт], но официальный GitHub не открылся напрямую — лицензия подтверждена через карточку и зеркало [частично проверено]. Нужен CUDA 12.1+ [факт, зеркало].
- AccuRIG 2.0 (Reallusion, июль 2025): бесплатный; форум-ответ сотрудника — можно коммерчески; но мотионы ActorCore только внутри AccuRIG, и у большинства мотионов коммерческая лицензия отдельная [факт, cgchannel и форум; условия EULA не читаны].
- Mixamo: официальный FAQ — персонажи и анимации бесплатны для коммерческого использования (личное, коммерческое, некоммерческое); AI/ML-ограничение в Additional Terms не подтверждено [факт/частично].

**Мокап из видео:**
- FreeMoCap: бесплатный, открытый, Windows/macOS/Linux [факт, по описанию в сравнениях; лицензию не читал].
- Move.ai: цены у сторонних сайтов расходятся, официальной 2026-цены не найдено [не проверено]. Качество по сравнениям: markerless видео — «fair–good», на быстром движении требует много чистки [факт, вторичный источник].
- Rokoko Vision: тарифы по минутам обработки; цены в источниках расходятся [не проверено]. Костюм Smartsuit Pro II ~ $2,295 [факт, вторичный].

**AI in-betweening:** ToonCrafter (ICCV/SIGGRAPH Asia 2024 цитируется, arXiv 2405.17933). Код — Apache-2.0; авторы прямо пишут, что это исследовательский проект, коммерческих продуктов нет [факт, github.com/Doubiiu/ToonCrafter]. Требования: ~24 GB (официально, A100), сообщество — ~10 GB [факт]. Для коммерции: риск — правовое поле неясно [вывод].

**Движение с видео (Wan Animate):** Wan 2.2 Animate-14B — Apache 2.0 (по ComfyUI hub; на HF не проверено) [частично]. Официальные Wan 2.2 TI2V-5B — 24 GB; A14B — 80 GB [факт, github Wan-Video/Wan2.2]. Mac-скорость не найдена [не проверено].

---

## 4. Гибрид: 3D-контроль + AI-картинка

**Общая схема (подтверждена несколькими источниками):** Blender отдаёт depth, normal, emission/object masks, cryptomatte, per-shot clay-рендер → ComfyUI (ControlNet или video-модель) переделывает кадры. Источники: [RunComfy, Mickmumpitz-workflow](https://runcomfy.com/comfyui-workflows/ai-rendering-3d-animations-with-blender-and-comfyui) (вторичный), [RunComfy Renderer 2.0](https://www.runcomfy.com/comfyui-workflows/blender-to-comfyui-ai-renderer-2-0-workflow-cinematic-video-output) [факт что схема описана; первичного видео Mickmumpitz не открыл].

**Wan VACE (video-to-video с depth/pose):** Apache-2.0 для 1.3B и 14B [факт, README ali-vilab/VACE]. Управление: depth, pose, face, inpainting [факт]. Mac: сообщество запускало на MPS; 1.3B — около 53 мин на M4 32 GB (ролик-референс сообщества, не проверен) [факт, вторичный]. 14B на Mac — не найдено.

**EbSynth (keyframe propagation):** лицензия — спорная. Официальные условия: если keyframe сделан через Generate Image на SDXL 1.0, применяется лицензия SDXL и она распространяется на видео; если keyframe нарисован вручную — условия EbSynth. Источники: [ebsynth.com/terms](https://ebsynth.com/terms), [CG Channel 2025](https://www.cgchannel.com/?p=170455) [факт]. Старые beta-условия (2020) говорят про бесплатное коммерческое использование — актуальность не подтверждена [факт, устарело]. Mac: нативной версии не проверял [не проверено].

**Blender-аддоны:**
- StableGen (sakalond/StableGen): **GPL-3.0**; работает через ComfyUI (локально или по сети); macOS на Apple Silicon поддерживается; Blender 4.2–4.5 и 5.1+; **Blender 5.0 не поддерживается** — важно для нашей версии Blender 5.2 [факт, github]. Возможности: texturing по камерам (SDXL / Qwen Image), Masked Edit, PBR-карты через Marigold, TRELLIS.2 меш, SkinTokens-риг, Export glTF/FBX. Минимум: SDXL ~8 GB VRAM, Qwen Image 16+ GB [факт]. Ограничение: Qwen Image 2.1 и FIBO 2.0 в списке некоммерческие [факт, из страницы проекта; проверить по каждой модели].
- Dream Textures: GPL-3.0; заявлено тестирование на Apple Silicon; статус поддержки неясен (189 коммитов, без даты релиза) [факт; обслуживание не подтверждено].

**Как борются с мерцанием:** Прямых данных от профессионалов не найдено [не проверено]. Из источников: Xindi Zhang — не описано [факт]; Dreamina (коммерческий гайд) — фиксировать стиль на keyframes, потом propagation; новые позы и открытые области нужно чинить вручную [факт, вендорский]; fal.ai — Blender держит геометрию и камеру, AI не должен её менять; ошибку в кадре чинят в Blender, а не промптом [факт]. Общий приём: depth/normal-контроль + единый референс + ограничение перекомпоновки через Blender [вывод].

**Студии и ML для линии:** Corridor Digital публично показывал AI-anime (2023, ProVideo Coalition) [факт]; их 2025-разбор Blender+AI не найден [не проверено]. Про ML для чернил в студиях ничего подтверждённого не нашёл [не проверено].

---

## 5. Текстуры и материалы

- StableGen: проекция диффузионных видов с камер на меш, PBR через Marigold [факт].
- Hunyuan3D 2.1 и TRELLIS.2 отдают PBR в меш [факт].
- Ограничение: проекционное текстурирование даёт швы; ручная доделка UV — стандарт [вывод].

---

## 6. Студии и компании (2025–2026)

- **Netflix INKubator** (запуск март 2026, подтверждён в мае): «GenAI-native» анимационная студия для коротких работ, с прицелом на фичи; по вакансиям — GenAI на development, visual development, production, post; Netflix заявляет, что полнометражные фильмы остаются на традиционных методах. Источник: [Cartoon Brew](https://www.cartoonbrew.com/artificial-intelligence/netflix-inkubator-artificial-intelligence-animation-studio-260906.html) [факт по вакансиям; руководство по данным неполное]. Цитат художников нет.
- **Toon Boom Ember** (Harmony 25 / Storyboard Pro 25, 2025): AI-маска, апскейл, AI Generative Fill (Harmony 25.2, дата в одном источнике — 25.03.2026). Провайдеры: Bria, Gemini, ElevenLabs; заявлено, что данные не используются для обучения. Источник: [docs.toonboom.com](https://docs.toonboom.com/help/harmony-25/premium/ai/ai-features.html) [факт]. TVPaint заявил, что генеративного AI не будет [факт, Cartoon Brew].
- **Dimension Studio:** end-to-end AI pipeline, короткий PoC «Mara & Milo» [факт, AWN; подробности не проверены].
- **Wētā FX + AWS:** AI VFX-инструменты [факт, заголовок Cartoon Brew; дата не видна].
- Японская студия (Cartoon Brew, ~год назад): «без AI неделя-десять дней, с AI 4–5 часов» [факт, одна студия, самоотчёт].
- Студии-гибриды: Higgsfield «Passport Rush» — 2D-сторибоард + Blender previs + AI-финал [факт, LinkedIn-пост; первичный ролик не открыт].

**Что говорят художники:** прямых цитат с плюсами/минусами, кроме Toon Boom («не замена художнику») и вышеупомянутых, не найдено [не проверено].

---

## 7. Творцы AI-шортов и их стек

| Кто | Стек (что подтверждено) | Источник |
|---|---|---|
| Xindi Zhang | ComfyUI, SD 1.5, IP-Adapter, ControlNet, LoRA на своих фото, Blender для 3D | blog.comfy.org, 23.06.2026 |
| Hakoniwa (YUI) | ComfyUI + Comfy Agent, 4:20 за 3 дня | comfy.org/customers/hakoniwa-yui |
| Mickmumpitz | Blender (Z-depth, emission masks) + ComfyUI, позже Wan VACE 14B в «Renderer 2.0» | RunComfy (вторичный); первичный YouTube не открыт |
| Higgsfield «Passport Rush» | 2D-сторибоард + Blender previs + AI-финал | LinkedIn (вторичный) |

Reddit (r/StableDiffusion, r/blender) через поиск не открылся — найденное там не использую [не проверено].

---

## Что взять нам

Ниже — комбинации, которые реалистично стыкуются с нашим Blender-треком (Blender 5.2 headless, free-модели, стилевой рендерер). Точка стыка указана в каждой.

1. **Clay/depth-пасс → Z-Image-Turbo (локально) как image-edit по стилевому референсу.** Стык: Blender выдаёт depth + lineart + маску объектов → ComfyUI-нода ControlNet → один кадр. Лицензия Z-Image — Apache 2.0. Плюс: работает на 24 GB Mac. Минус: нет подтверждённой видео-связки на Mac.
2. **Наш стилевой рендерер как «первый кадр» → Wan 2.1 VACE 1.3B (Apache-2.0) как video-to-video с depth-контролем.** Стык: кадры из Blender → VACE depth/pose. Минус: ~53 мин на M4 32 GB по одному источнику; нужен прогон на нашем M5 24 GB.
3. **StableGen как мост для текстур.** Стык: Blender-сцена → StableGen (GPL-3.0, Mac Apple Silicon, Blender 4.2–4.5 или 5.1+). **Внимание: Blender 5.0 не поддерживается; у нас 5.2 — совместимость с 5.2 не подтверждена, проверить.**
4. **Image-to-3D для реквизита/неглавных объектов: Hunyuan3D 2.1 или TRELLIS.2 вне ЕС/UK/Кореи.** Стык: AI-меш → ручной retopo/UV в Blender → наш стилевой материал. Для Mac: Hunyuan3D 2.1 без текстур (сообщество), TRELLIS.2 — только Linux/CUDA, значит нужно облако.
5. **Авто-риг UniRig / SkinTokens (MIT) для неочевидных персонажей.** Стык: меш → риг → Blender-анимация. Требует CUDA — значит облако или отдельная машина.
6. **EbSynth или keyframe-propagation для сцен с ручной рисовкой.** Стык: ключевые кадры из нашего стилевого рендерера → propagation. **Лицензия: если keyframe генерирован SDXL, условия SDXL распространяются на видео — держать keyframes из собственного рендера или нарисованные вручную.**
7. **Style-LoRA на собственных рендерах (FLUX.2 klein 4B Apache 2.0 или SDXL + IP-Adapter Apache 2.0).** Стык: наши стилевые кадры → обучение LoRA → применение к AI-кадрам. Выбирать 4B, не 9B (9B некоммерческая).

## Чего избегать

- **FLUX.2 klein 9B, FLUX.1 Kontext dev, Qwen Image 2.1 / FIBO для коммерции** — некоммерческие лицензии.
- **Hunyuan3D для ЕС, UK, Кореи** — лицензия их исключает.
- **Free-планы Tripo/Meshy/Midjourney для коммерческих ассетов** — либо нет права, либо CC BY 4.0 с атрибуцией, либо неясно.
- **EbSynth с SDXL-keyframes без проверки SDXL-лицензии.**
- **Mixamo-анимации как «чистые» для AI-обучения** — ограничение не подтверждено, но форумы указывают на риск.
- **ToonCrafter в коммерции** — авторы прямо говорят, что это исследовательский проект; Apache-2.0 не снимает вопроса.
- **Слепая вера в AI-клин-линии и текстуры без правки** — общий вывод по fal/Xindi: AI переделывает композицию, правки делаются в 3D.
- **Netflix-правило:** генеративные кадры персонажа в финале — требуют одобрения у заказчика; в нашем случае держать AI вне финального кадра персонажа, пока не решено.

## Открытые вопросы и пробелы

- Не открыты первичные видео: Corridor 2025, Mickmumpitz, Reddit. Выводы по ним — вторичные.
- Нет данных по Wan 2.2 Animate и VACE 14B на Mac M-серии.
- Нет первичных текстов лицензий: Mixamo Additional Terms, Reallusion EULA, Rodin.
- Hunyuan3D 3.0 Omni: открыт ли — не подтверждено.
- Скорости на M5 24 GB — не измерены; все цифры по Mac — от сторонних людей.
