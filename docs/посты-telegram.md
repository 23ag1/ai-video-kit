# Посты Telegram: AI-видео, картинки, 3D, звук

Что это: посты публичных каналов по теме, май 2025 - декабрь 2026.
- «Вайб-кодинг»: https://t.me/vibecoding_tg
- «Киса | Deploy la Deploy»: https://t.me/deployladeploy
- Несколько постов из AI RANEZ (https://t.me/airanez) и «AI, больно!» (https://t.me/Ai_bolno_ml)

Как читать:
- Всё ниже это слова авторов постов. Сами инструменты мы не проверяли, если не написано «пользовались».
- «Примерно» у даты значит, что день не точный.
- Лимиты, цены и бесплатные тарифы быстро меняются. Перепроверять.
- Это выборка, а не вся история каналов.

## Содержание
1. Видео кодом и моушн
2. Видеомодели
3. ComfyUI, LoRA, Stable Diffusion
4. Картинки
5. 3D и Blender
6. Звук и голос
7. Монтаж
8. Разбор чужих видео и поиск идей
9. Прочее

---

## 1. Видео кодом и моушн

**Какой инструмент под какую задачу**
- 01.12.2026. Одна сцена, четыре инструмента у Claude. Python: графики и 2D-схемы. Remotion: вектор и массовые ролики по шаблону. Three.js: 3D в браузере. Blender: лучший свет и картинка, но около 20 с на кадр. Вывод автора: выбор инструмента важнее промпта. Пост: https://t.me/vibecoding_tg/4498
- 13.12.2026. Сравнение видео через Three.js и через C++ на GPT-6.3 Astra. C++ точнее и тратит меньше токенов. Источник: https://x.com/agi_aibusi/status/2131618129122136156 . Пост: https://t.me/vibecoding_tg/4650

**Remotion (пользовались)**
- 24.01.2026. Старт на Remotion. Нужен Node 22. Материалы класть в `public/`, код в `src/`, готовый mp4 будет в `out/`. Музыку автор делал отдельно в Suno. Готовый конвейер: https://github.com/prajwal-y/video_explainer . Пост: https://t.me/deployladeploy/1650
```
npx create-video@latest --blank
npx skills add remotion-dev/skills
npm run dev
```
- 22.01.2026. Remotion Agent Skills: видео кодом по промпту. Gist: https://gist.github.com/JonnyBurger/5b801182176f1b76447901fbeb5a84ac . Пост: https://t.me/vibecoding_tg/2493
- 2026. Стартер для Claude: https://github.com/jhartquist/claude-remotion-kickstart . Сам Remotion: https://remotion.dev, https://github.com/remotion-dev/remotion . Аниме-тизер примерно за $3 и 2 часа через ChatGPT Astra, MiniMax H3 и Remotion. Посты: https://t.me/deployladeploy/1789, https://t.me/deployladeploy/2128, https://t.me/deployladeploy/2215
- 20.03.2026. Стек документального ролика для YouTube, собранного Claude Code: Remotion и @remotion/transitions, схемы на CSS/SVG, ffmpeg, Silero VAD (убрать вздохи), RNNoise (шум), Whisper (синхронизация с речью), Puppeteer (обложка из HTML). Пост: https://t.me/deployladeploy/1785
- 13.08.2026. Полный стек автора. Kimi K3 собирает воркфлоу и промпты для ComfyUI, модели Krea2 и MiniMax H3, обложки из ChatGPT image и Pinterest, монтаж в ChatGPT и Remotion. Гайд: https://notkisa.notion.site/Remotion-3bb4814e502a80d1a552e5e4e3b0d3fe . Пост: https://t.me/deployladeploy/2130
- 16.02.2026. Связка Claude Code, Agentation и Remotion, короткое упоминание. Пост: https://t.me/deployladeploy/1698
- 13.09.2026. Скринкаст с монтажом на обновлённом Remotion, как пример результата: https://www.youtube.com/watch?v=Jh8XYoPpg6k . Пост: https://t.me/deployladeploy/2199
- 20.04.2026. Видеогайд по Codex: https://www.youtube.com/watch?v=KXIdYEdOPys . Ролик запуска на Remotion начинается с 54:08, музыка около 1:33 часа, финал 1:39:58. Пост: https://t.me/vibecoding_tg/3024

**Другие движки**
- 28.04.2026. HyperFrames от HeyGen: открытый фреймворк «видео как код». Плагин для Codex, работает с Claude Code. https://github.com/heygen-com/hyperframes . Пост: https://t.me/vibecoding_tg/3069
- 24.01.2026. Скилл для Manim: анимации в стиле 3Blue1Brown. Репозиторий adithya-s-k/manim_skill. Пост: https://t.me/vibecoding_tg/2516
- 14.06.2026. Скилл lottie (diffusionstudio/lottie): текст превращает в Lottie-анимацию. Пост: https://t.me/vibecoding_tg/3313
- Примерно 28.11.2026. Подборка для анимации: remotion-dev/skills, motion-canvas, motion, lottie-web, TweenJS. Пост: https://t.me/vibecoding_tg/4476
- 12.12.2026. 630 готовых стилей 3D-анимации: ролик на 6 секунд, код на C++ и промпт к каждому. https://cpp-3d-styles.petergostev.chatgpt.site, https://github.com/petergpt/cpp-3d-styles . Пост: https://t.me/vibecoding_tg/4634
- Примерно конец октября 2026. Гайд по пиксельным эффектам кодом, 232 анимации: https://spritefusion.com/blog/how-to-make-good-pixel-art-effects-with-claude . Пост: https://t.me/vibecoding_tg/4219

**Скиллы и агенты для роликов**
- 11.10.2026. Моушн через агентов, 15 репозиториев. Пост: https://t.me/vibecoding_tg/4073 . Полезное:
  - motion-graphics (Barty-Bart): ставит анимацию в моменты речи и отделяет человека от фона.
  - hyperframes-student-kit (nateherkai): вырезает паузы и оговорки.
  - claude-motion (whaleyxbt): пересматривает свои кадры и делает свои звуковые эффекты.
  - claude-motion-design (howseen-ai): попадает в ритм музыки.
  - animate (cth9191): 7 стилей и раскадровка.
  - Ещё названы product-launch-motion, motion-graphics-skills, claude-remotion-skill.
- 09.11.2026. reelmimic: до 6 агентов собирают ролик в стиле образца, с озвучкой, музыкой и субтитрами. https://github.com/edenfunf/reelmimic . Пост: https://t.me/vibecoding_tg/4301
- 17.11.2026. stick-scene: ролики с человечками, команда `/stick-scene`. https://github.com/nilbuild/stick-scene . Пост: https://t.me/vibecoding_tg/4361
- 20.11.2026. OpenMotion: 300+ шаблонов, 152 дизайн-системы, файл MOTION.md. Подключаются Seedance 2.5 и ElevenLabs, работает с 20+ агентами. Осторожно: шаблоны брендов воссозданы реверсом, с правами неясно. https://github.com/nexu-io/openmotion . Пост: https://t.me/vibecoding_tg/4382
- Ноябрь 2026. video-explainer (Peter Yang): обучающие ролики в трёх стилях. https://github.com/petergyang/video-explainer . Пост: https://t.me/vibecoding_tg/4453
- Примерно конец сентября 2026. brag (latent-spaces/brag): промо-ролик из репозитория за один запуск. Пост: https://t.me/vibecoding_tg/3958
- 18.12.2026. REA-Web: скилл воссоздаёт сайт вместе с анимациями. Пост: https://t.me/vibecoding_tg/4692
```
npx skills add Atharvsinh-codez/REA-Web
```
- 11.11.2026. Claude Data превращает метрики в короткие ролики с озвучкой. Пост: https://t.me/vibecoding_tg/4314

**Промпты и идеи**
- 03.10.2026. Идея Карпати: просить модель объяснить тему роликом в стиле 3Blue1Brown с озвучкой ElevenLabs. Пост: https://t.me/vibecoding_tg/4008
- 04.10.2026. Ролик на 3 минуты на Opus 5.5. Автор выложил папку с промптами и ассетами Midjourney, можно разобрать по шагам: https://drive.google.com/drive/folders/1aIbRs2f6sVpCxO4TGoBfBpaZXgHngphJ . Пост: https://t.me/vibecoding_tg/4018
- 02.10.2026. Модель Space Bunny (тогда бесплатная в OpenCode и OpenRouter) и промпт. Пост: https://t.me/vibecoding_tg/3999
```
создай динамичный 15-секундный ролик с моушн-графикой, который покажет, насколько ты крутой моушн-дизайнер …, будто это твой шоурил для резюме. Пожалуйста, выложись по полной
```
- 02.10.2026. Моушн на Opus 5.5 без подписки Claude: Genspark, 100 бесплатных кредитов в день, раздел Code, там Opus 5.5. Пост: https://t.me/vibecoding_tg/3997
- 29.12.2025. Демо-ролик: 10 секунд, первые 3 это хук. Проверять несколько хуков. Пост: https://t.me/vibecoding_tg/2324

## 2. Видеомодели
- 03.12.2026. h3-ncnn-vulkan: MiniMax H3 (видео сразу со стереозвуком) локально на 3 ГБ видеопамяти и 1,6 ГБ оперативной. Нужно 128 ГБ на SSD. Работает через Vulkan на NVIDIA, AMD, Intel и Apple Silicon, без CUDA и Python. Очень медленно: 5 с в 640x352 на RTX 3060 это 138,9 с на один шаг. https://github.com/nihui/h3-ncnn-vulkan . Пост: https://t.me/vibecoding_tg/4530
- 21.06.2026. Зацикленная анимация: картинка в Anima, потом Wan 2.2 loop. Настройки в разделе 3. Пост: https://t.me/deployladeploy/1969
- 10.08.2026. Связка: видео из Seedance по API, нарезка на кадры или маска слоя, догенерация в ComfyUI с сохранением лица и тела. Пост: https://t.me/deployladeploy/2115
- 14.01.2026. Google Vids, Ingredients to Video: вертикальные клипы из своих картинок и промпта на Veo 3.1. Пост: https://t.me/vibecoding_tg/2429
- 08.06.2025. Экономия: сначала проверить промпт на Veo 3 Fast, потом запускать дорогой Quality. Пост: https://t.me/vibecoding_tg/1598
- 25.06.2025. Gemini CLI вызывает Imagen и Veo прямо из терминала. https://github.com/google-gemini/gemini-cli . Пост: https://t.me/vibecoding_tg/1637
- 24.11.2026. gemini-api-cli: одна команда и один API-ключ на анализ видео, речь, музыку, видео и картинки. Ставится и как скилл для агента. https://github.com/google-gemini/gemini-api-cli . Пост: https://t.me/vibecoding_tg/4418
- 09.01.2026. Пробные 30 дней Gemini Enterprise с Veo 3. Работает ли сейчас, неизвестно. Пост: https://t.me/vibecoding_tg/2395
- 09.12.2026. В Google Ultra за $200 есть облачные видеокарты в Colab. По словам автора, около 900 часов L4 или более мощные карты под видео и локальные модели. Пост: https://t.me/deployladeploy/2487
- 10.12.2026. Kandinsky от Сбера: картинки и видео, хвалят за стиль. https://kandinskylab.ai/ . Пост: https://t.me/deployladeploy/2492
- 09.12.2026. Параллакс из картинки: nano-banana-parallax (google-gemini/demolab) и banana3-25d-parallax, видео 60 FPS с глубиной 2.5D. Посты: https://t.me/vibecoding_tg/4616, https://t.me/vibecoding_tg/4621
- 29.05.2026. AVTR-1: аватар в реальном времени по одному фото. Нужна NVIDIA. https://github.com/avaturn-live/avtr-1 . Пост: https://t.me/Ai_bolno_ml/101

## 3. ComfyUI, LoRA, Stable Diffusion
Почти всё из Deploy la Deploy. В «Вайб-кодинге» посты с LoRA только про текстовые модели, например дообучение Gemma 270M (https://t.me/vibecoding_tg/3515). К картинкам они не относятся.

- 30.05.2026. Anima (CircleStone Labs и Comfy Org, база NVIDIA Cosmos 2B). До 6 ГБ видеопамяти, LoRA учится даже на L4. Промпт это теги плюс обычный текст, стиль художника через @. Turbo-версии нужно меньше шагов. Воркфлоу собирает агент по ссылкам с Civitai и Hugging Face. https://huggingface.co/circlestone-labs/Anima . Пост: https://t.me/deployladeploy/1912 . Пользовались: anima-turbo-v1.1 стоит в `~/comfyui`.
- 2026. Реалистичные дотюны Danrisi: UltraReal fine-tune, MiaoMiao RealSkin. https://civitai.com/models/978314/ultrareal-fine-tune . Пост: https://t.me/deployladeploy/1957 . Пользовались: LoRA Lenovo UltraReal стоит в `~/comfyui`.
- 21.06.2026. Зацикленная анимация на Wan 2.2. Аренда RTX 6000 с диском 100 ГБ, около $1 в час, 20-40 минут на ролик. Потом обрезать 0,5 с. Воркфлоу экспортировать в API json, тогда агент запускает генерации сам. Пост: https://t.me/deployladeploy/1969
```
Motion Pass Steps: 2
Generation Steps: 8
Resolution Multiplier: 2
Video Frame Multiplier: 4
```
- Июнь-август 2026. Готовые workflow для Wan 2.2: Daxamur v1.21. Есть FLF2V, T2V, I2V, GGUF и «endless generation». https://civitai.red/models/1853617/daxamurs-wan-22-workflows-v121 . Аренда карт на vast.ai. Посты: https://t.me/deployladeploy/1969, https://t.me/deployladeploy/2128
- 26.07.2026. Kimi K3 собирает аккуратные воркфлоу ComfyUI. По мнению автора, на тот момент лучше GPT и Claude. Пост: https://t.me/deployladeploy/2062
- Публичный Notion с гайдами по ComfyUI и Remotion: https://notkisa.notion.site/2da4814e502a8073aeb6ee15d9af9903 . Посты: https://t.me/deployladeploy/1614, https://t.me/deployladeploy/1629, https://t.me/deployladeploy/1901
- 07.06.2026. Промпт для проверки диска: агент только читает и показывает, сколько заняли кэши, веса и папки ComfyUI. Пост: https://t.me/deployladeploy/1931
- 08.05.2025. Аренда видеокарты в облаке и подключение из VS Code: https://youtube.com/live/UIDLHRBoijk . Пост: https://t.me/Ai_bolno_ml/20

**Основы Stable Diffusion (теория, три части)**
- 31.07.2025. Для чего LoRA: поза, дизайн персонажа, одежда, сцена. Пример с раскадровкой манги: https://civitai.com/models/164614/lz-comics . Пост: https://t.me/deployladeploy/1320
- 02.08.2025. A1111 на слабой карте: ключи `--medvram --xformers`, 1024x840 и апскейл 1,5-2. Веса вида `(слово:1.2)`. PNG Info достаёт промпт из картинки. Пост: https://t.me/deployladeploy/1324
- 02.08.2025. Там же: DPM++ 2M или Euler a, 28 шагов, CFG 8-16, фиксированный seed, не больше 5 LoRA, триггер-слова записывать. Пост: https://t.me/deployladeploy/1325

## 4. Картинки

**Приёмы**
- 01.12.2025. Точный повтор стиля на Nano Banana Pro: картинку превратить в JSON-промпт с размерами и деталями, поправить поля, сгенерировать заново. Пост: https://t.me/vibecoding_tg/2074
- 21.06.2026. Точные правки: нарисовать стрелки и подписи в Excalidraw, отдать скриншот в Codex. Пост: https://t.me/vibecoding_tg/3344
- 09.12.2026. Nano Banana 3 через Gemini API в дизайн-цикле: иконки, логотипы с прозрачным фоном, многослойные SVG. В Google AI Pro входит $10 на API в месяц. Пост: https://t.me/vibecoding_tg/4612
```
Используй Nano Banana 3 через Gemini API, чтобы полностью переосмыслить дизайн этой страницы, а затем реализуй его
```
- 24.11.2025. Расшифровка лекции в шпаргалку-картинку 9:16 через Nano Banana, промпт в посте. Пост: https://t.me/vibecoding_tg/2045
- 13.10.2025. Команда агентов на Google ADK и Nano Banana: скриншот лендинга, замечания, улучшенный вариант. Пост: https://t.me/vibecoding_tg/1911
- 11.05.2026. Невидимые метки: GPT Image 2 и Nano Banana ставят SynthID и C2PA. По посту, они переживают скриншот, обрезку и сжатие. Учитывать при публикации. Пост: https://t.me/vibecoding_tg/3125

**Библиотеки промптов**
- 05.12.2025. awesome-nano-banana-pro-prompts (YouMind-OpenLab): 500+ промптов. Пост: https://t.me/vibecoding_tg/2101
- 13.12.2025. Nano Banana Pro: референсы, JSON-промпты, сотни топ-промптов. Аналог: Seedream 4.5 через wavespeed.ai. Посты: https://t.me/deployladeploy/1590, https://t.me/deployladeploy/1591
- 28.03.2026. Prompt Master: скилл пишет промпты под Midjourney, ElevenLabs и другие инструменты. https://github.com/nidhinjs/prompt-master . Пост: https://t.me/vibecoding_tg/2869

**Модели**
- 18.08.2026. Сравнение: ChatGPT image 2 лучший для обложек, схем и текста. Grok Image 2 умеет правки по слоям, но слабее его и Krea2. Пост: https://t.me/deployladeploy/2138
- Сентябрь 2026. Qwen-Image-2.1: открытая модель 7B, генерация и правка, до 10 референсов, прозрачность. Ускоренная версия viggle-turbo на 6 шагов. https://huggingface.co/Qwen/Qwen-Image-2.1, https://huggingface.co/Viggle/Qwen-Image-2.1-viggle-turbo . Посты: https://t.me/vibecoding_tg/3940, https://t.me/vibecoding_tg/3957 . Осторожно: по нашей заметке (ноя 2026) коммерческое использование запрещено. Проверить лицензию.
- 25.12.2025. Qwen-Image-Layered: раскладывает картинку на слои RGBA. Удобно для параллакса и анимации (догадка). https://huggingface.co/Qwen/Qwen-Image-Layered . Пост: https://t.me/airanez/159
- 19.08.2025. Первая Qwen Image, открытая модель генерации и правки. https://github.com/QwenLM/Qwen-Image . Пост: https://t.me/vibecoding_tg/1761
- Лето 2026. Krea-2-Turbo: открытые веса. https://huggingface.co/krea/Krea-2-Turbo . Посты: https://t.me/deployladeploy/2079, https://t.me/deployladeploy/2069
- 2025. Reve, генератор картинок с Enhance и Instruct: https://app.reve.com . Сравнения Nano Banana 2 и Pro, ChatGPT Images 2.0: https://youtu.be/wv50KJaJnvg, https://youtu.be/Z7j1NuXOFgA, https://youtu.be/bi-uI9gyyoY . Посты: https://t.me/airanez/115, https://t.me/airanez/186, https://t.me/airanez/207, https://t.me/Ai_bolno_ml/4, https://t.me/Ai_bolno_ml/9
- 24.09.2026. Qwen Mobile Creative Agent, статья: картинки примерно за 3 с. https://arxiv.org/abs/2608.16887 . Пост: https://t.me/vibecoding_tg/3934
- 28.06.2026. LocateAnything-3B (NVIDIA): находит объекты на картинке рамками. https://github.com/NVlabs/Eagle . Пост: https://t.me/vibecoding_tg/3379

**Картинки из агента**
- 03.11.2026. GIF в Codex: флаг `image_generation_animation`, задаются кадры и длительность, спрайт-лист собирается в GIF. Пост: https://t.me/vibecoding_tg/4257
- 30.10.2026. В OpenCode встроена генерация картинок через OpenAI, Gemini и Grok. Пост: https://t.me/vibecoding_tg/4213
- 16.12.2026. В ChatGPT Pro убрали безлимит на картинки и голос, теперь общий недельный лимит. Пост: https://t.me/vibecoding_tg/4669
- 18.01.2026. Скилл imagen (sanjay3290): иконки и картинки интерфейса через Gemini API. Пост: https://t.me/vibecoding_tg/2465
- 02.11.2026. dsh-image-gen: плагин картинок для DeepSeek Harness. Пост: https://t.me/vibecoding_tg/4240
- 28.10.2025. Claude Cookbooks: рецепт картинки через Stable Diffusion. https://github.com/anthropics/claude-cookbooks . Пост: https://t.me/vibecoding_tg/1964
- 24.07.2026. ODS: локальный ИИ одной установкой, включая картинки и голос. https://github.com/Osmantic/ODS . Пост: https://t.me/vibecoding_tg/3563
- 26.05.2026. lesson-generator (dair-ai/dair-academy-plugins): уроки в HTML с картинками Nano Banana. Пост: https://t.me/vibecoding_tg/3203

## 5. 3D и Blender

**Blender и агент**
- 25.10.2026. Анимированная акула. Модель и скелет из Tripo, плавание сделал Opus 5.5 через Blender MCP. Укус: рендер скелета на зелёном фоне с маркерами, Omni 1.1 делает из него видео, Opus переносит движение обратно на 3D. 45 минут, 7% недельной квоты. Пост: https://t.me/vibecoding_tg/4173
- Октябрь 2026. Blender MCP и Tripo3D: меш из Tripo, доводка и риг через Blender MCP. Доводка заняла 72 часа. https://studio.tripo3d.ai . Посты: https://t.me/deployladeploy/2288, https://t.me/deployladeploy/2299
- 11.08.2026. WorldClaw (Tencent Hunyuan): по описанию собирает сцену в Blender и сам ищет висящие и пересекающиеся предметы. Всё можно править. https://tencent-hunyuan.github.io/Hunyuan3D-WorldClaw/ . Пост: https://t.me/vibecoding_tg/3667
- 12.09.2026. MiniMax Design: через MCP управляет Photoshop, Blender и After Effects, ИИ-клипы превращает в редактируемый проект AE. https://design.minimax.io . Пост: https://t.me/vibecoding_tg/3844
- 10.11.2026. Fable 5.2 сделал ролик с нуля: код на Python, рендер в Blender. Пост: https://t.me/vibecoding_tg/4304
- 15.07.2026. GPT-5.6 Sol сам настроил Blender MCP и отрендерил парящий MacBook, автор Blender не открывал. Пост: https://t.me/vibecoding_tg/3486
- 04.09.2026. GPT-6 Astra: дом в Blender, потом прогулка по нему в Unreal Engine 5. Пост: https://t.me/vibecoding_tg/3803
- 13.12.2026. Baku: Blender без окна для агентов, снимки состояния и откат, скрипты на Psychoscript. https://anoma.ly/baku . Пост: https://t.me/vibecoding_tg/4644
- Примерно 04.12.2026. forma: «Blender на Rust», 1,1 МБ, со своим skill.md. Цифры авторские. https://github.com/wrong-nebula/forma . Пост: https://t.me/vibecoding_tg/4554
- 26.03.2026. CLI-Anything: превращает программы с окнами в команды для агентов. Идея для Blender и ComfyUI «только кодом». https://youtu.be/9or5Ob5ZBw4 . Пост: https://t.me/airanez/196

**Сцена или персонаж из картинки**
- 01.09.2026. Hyper3D WorldGen: одна картинка превращается в 3D-сцену с физикой. Предметы отдельные, импорт в Blender, Unity и Unreal. Приём: белую 3D-сцену отдать в Seedance 2.5 и получить киношные кадры. https://hyper3d.ai . Пост: https://t.me/vibecoding_tg/3784
- 12.12.2026. MetaHuman из одного ИИ-портрета: Nano Banana 3 даёт четыре ракурса, дальше Claude Code. Риг и мимика меньше чем за два часа. Пост: https://t.me/vibecoding_tg/4640
- 19.12.2026. humanoit: руководство по 3D-персонажам, по нему GPT-6.3 Astra строит модель человека. https://github.com/azakhary/humanoit . Пост: https://t.me/vibecoding_tg/4710
- 16.12.2026. OpenANImates: анимация 3D-персонажа в реальном времени. https://github.com/howdeploy/OpenANImates . Пост: https://t.me/deployladeploy/2543
- 17.10.2026. 2D-витубер: сгенерировать персонажа, нарезать на слои, собрать в Live2D. Пост: https://t.me/deployladeploy/2313
- 17.12.2026. Витуб-модель с нуля в Astra 6.3. Пост: https://t.me/deployladeploy/2545
- 2026. Live2D, Project AIRI, OpenANI-1: «тело» для агента. Посты: https://t.me/deployladeploy/2032, https://t.me/deployladeploy/2046, https://t.me/deployladeploy/2481
- 30.01.2026. Project Genie: фото превращается в мир, по которому можно ходить. Пост: https://t.me/vibecoding_tg/2554

**Three.js, игры, ассеты**
- 21.01.2026. threejs-skills (CloudAI-X): 10 скиллов Three.js. Пост: https://t.me/vibecoding_tg/2490
- Примерно 22.10.2026. 1300+ бесплатных 3D-моделей на Hugging Face: scenario-labs/3d-collection. Пост: https://t.me/vibecoding_tg/4162
- 02.01.2026. 3D-комната на Three.js с кликабельными видео, полный промпт в посте. Пост: https://t.me/vibecoding_tg/2353
- 30.10.2026. 10 репозиториев для игр. Для видео пригодятся Material Maker (текстуры) и Effekseer (частицы). Пост: https://t.me/vibecoding_tg/4199
- 24.10.2026. Больше 70 скиллов для Unity, Godot, Unreal и three.js, есть анимация персонажей. https://github.com/gamedev-skills/awesome-gamedev-agent-skills . Пост: https://t.me/vibecoding_tg/4166
- 10.09.2026. Плагин Unity для агентов, 29 навыков. В демо Blender MCP делает модель, скелет и анимацию. https://github.com/Unity-Technologies/unity-agent-plugin . Пост: https://t.me/vibecoding_tg/3836
- 11.12.2026. Unreal Engine 5.9: помощник для агентов и Python. По посту, для фильмов и роликов теперь бесплатно. Пост: https://t.me/vibecoding_tg/4622
- 30.10.2026. Kimi 3D Make: сцены, CAD и игры. Пост: https://t.me/vibecoding_tg/4206
- 18.12.2026. DeepSeek V4.1 Flash 1214 в three.js годится только для абстрактных анимаций. Пост: https://t.me/deployladeploy/2550

**CAD**
- 19.12.2026. NVIDIA NOCA (Apache 2.0): агент смотрит видео с CAD-моделью и повторяет деталь в SolveSpace. https://github.com/NVIDIA/NOCA . Пост: https://t.me/vibecoding_tg/4708
- 01.02.2026. onshape-mcp: картинка в CAD из Claude Code. https://github.com/clarsbyte/onshape-mcp . Пост: https://t.me/vibecoding_tg/2567

**Примеры для вдохновения**
- 26.10.2026. Учебник физики в 3D: https://t.me/vibecoding_tg/4174
- 14.10.2026. Игра за 16 дней на Opus 5.5, Tripo и Blender: https://t.me/vibecoding_tg/4089
- 13.12.2026. Afterlight, демо Astra в браузере: https://t.me/vibecoding_tg/4643
- 23.12.2026. Сайт-портфолио с 3D кодом: https://t.me/deployladeploy/2585

## 6. Звук и голос

**Звук под готовый ролик**
- 17.10.2026. Главный принцип: агент не слышит, поэтому всё измеряет. Мы пользуемся тем же правилом. Из промпта поста:
  - Доли найти через librosa и проверить на графике ниже 120 Гц. У автора поста была ошибка 0,22 с.
  - Сцены и заголовки ставить на доли.
  - Каждому движению свой готовый эффект.
  - Музыку приглушать под речь.
  - Итог -16 LUFS, пик ниже -4 dBFS. Мерить уже готовый MP4.
  - Пост: https://t.me/vibecoding_tg/4121
- 18.10.2026. Музыка только с лицензией. Поиск через Openverse API (https://api.openverse.org), около 590 тыс. аудио. Пост: https://t.me/vibecoding_tg/4122

**Озвучка**
- 05.12.2026. mimvox: локальная замена ElevenLabs. Клон голоса, 60+ языков, перевод и дубляж видео, подключается к Claude. https://github.com/tarpetos/mimvox . Пост: https://t.me/vibecoding_tg/4562
- 14.12.2026. irodori-cpu: озвучка без видеокарты. Клон голоса по записи или голос по описанию, длинный текст одним файлом. Есть ли русский, не проверено. https://github.com/nyosegawa/irodori-cpu . Пост: https://t.me/vibecoding_tg/4660
- 15.04.2026. Voxtral TTS (Mistral, 4B, открытые веса): около 70 мс, клон голоса по 3 с, 9 языков. https://huggingface.co/mistralai/Voxtral-4B-TTS-2603 . Пост: https://t.me/vibecoding_tg/2996
- 18.04.2026. VoxCPM: открытая многоязычная озвучка, голос по описанию и клон. https://github.com/OpenBMB/VoxCPM . Пост: https://t.me/vibecoding_tg/3017
- 28.10.2025. Gemini TTS: 30 голосов, стиль и темп задаются словами. Flash-версия была бесплатной, код в посте. Пост: https://t.me/vibecoding_tg/1967
- 2025. Телеграм-бот для озвучки, собранный только Claude: https://github.com/soloranez21/Text-to-Speech-TG-BOT, https://youtu.be/oA3AldZVtjI . Посты: https://t.me/airanez/112, https://t.me/airanez/158
- 28.05.2025. Google Gen AI SDK для JS: озвучка, картинки и видео из кода. https://github.com/googleapis/js-genai . Пост: https://t.me/vibecoding_tg/1581
- 14.11.2026. У DeepSeek API появились распознавание и озвучка речи. Пост: https://t.me/vibecoding_tg/4329
- 17.12.2026. Gemini Live 1 и Live Duplex 1: живой разговор голосом, 70 языков. Duplex стоит $0,09 за минуту, паузы тоже платные. Пост: https://t.me/vibecoding_tg/4678
- 27.12.2025. Learn Your Way (Google): PDF в слайды с озвучкой. Пост: https://t.me/vibecoding_tg/2298

**Распознавание речи и субтитры**
- 10.12.2026. GigaAM от Сбера: русская речь. Автор второй месяц использует вместо Whisper v3 и считает заметно лучше. https://github.com/salute-developers/GigaAM . Пост: https://t.me/deployladeploy/2492
- 12.12.2026. Gemini Transcribe 1: записи до 8 часов с временем каждого слова. Бесплатно 300 запросов в день, но данные идут в обучение. Платно около $0,19 за час. Пост: https://t.me/vibecoding_tg/4635
- 01.09.2025. Whisper локально для таймкодов. Пост: https://t.me/deployladeploy/1372
- 16.01.2026. claude-stt (jarrodwatts): голосовой ввод через локальный Whisper. Пост: https://t.me/vibecoding_tg/2453

**Музыка**
- 15.12.2026. Lyria 4 (Google): напетая мелодия превращается в трек до 5 минут. Правка отдельных кусков, смена жанра, своё аудио. Ставит метку SynthID. https://blog.google/innovation-and-ai/models-and-research/google-deepmind/lyria-4/ . Пост: https://t.me/vibecoding_tg/4667
- 14.04.2026. Три музыкальных скилла MiniMax: трек, инструментал или кавер по промпту. Нужен платный тариф. https://github.com/MiniMax-AI/skills . Пост: https://t.me/vibecoding_tg/2986
- 30.12.2025. Песня, сочинённая Claude, как пример. Пост: https://t.me/vibecoding_tg/2331

## 7. Монтаж
- 16.07.2026. freecut (walterlow): агент монтирует как монтажёр. Цвет, обрезка, переходы, субтитры, оверлеи. Оценивает рендер после каждого шага. https://github.com/walterlow/freecut . Пост: https://t.me/vibecoding_tg/3497
- 05.11.2026. ArtCraft: открытые бесплатные аналоги программ Adobe, управляются агентом через MCP. Есть и аналог Figma. Полезно, когда надо доделать руками. https://github.com/storytold/craft-anything . Пост: https://t.me/deployladeploy/2388
- 13.11.2026. Видеоразбор ArtCraft с примерами: https://youtu.be/4eQUukBodYw . Пост: https://t.me/deployladeploy/2417

**Какая модель лучше монтирует. Мнения автора Deploy la Deploy, быстро устаревают**
- 22.12.2026. Opus 5.6: монтаж, 2D и 3D заметно сильнее. Минус: сам залезает в папки других проектов и берёт оттуда звуки и 3D без спроса. Ограничивать папку. Пост: https://t.me/deployladeploy/2575
- 13.12.2026. GPT-6.3 Astra делает красивый монтаж с одного промпта, понимает видео и звук, сильна в 3D. Gemini 4 Neon точнее в 2D-правках и работе со слоями. Пост: https://t.me/deployladeploy/2517
- 18.12.2026. Astra 6.3 лучше DeepSeek V4.1 Flash в 2D-слоях. Пост: https://t.me/deployladeploy/2550
- 14.12.2026. Запись стрима с таймкодами, Astra в 3D и монтаже: https://www.youtube.com/live/UEsOqfFE2Zk . Пост: https://t.me/deployladeploy/2522
- Ноябрь-декабрь 2026. Ещё отзывы об Astra в монтаже и 2D-анимации. Посты: https://t.me/deployladeploy/2450, https://t.me/deployladeploy/2451, https://t.me/deployladeploy/2452, https://t.me/deployladeploy/2085

## 8. Разбор чужих видео и поиск идей
- 26.07.2026. claude-video (bradautomates): скилл смотрит видео по ссылке. YouTube, TikTok, Loom, локальные файлы, через yt-dlp. Для роликов длиннее 10 минут указывать `--start` и `--end`. Нет субтитров: Groq Whisper. https://github.com/bradautomates/claude-video . Пост: https://t.me/vibecoding_tg/3581
```
/plugin marketplace add bradautomates/claude-video
/plugin install watch@claude-video
```
- Примерно конец сентября 2026. 389 вирусных видео как референсы: https://skillry.dev/ai-videos/opus-5-5 . Пост: https://t.me/vibecoding_tg/3979
- 20.05.2026. Marlin-2B: маленькая модель описывает видео в JSON со сценами и таймкодами, находит момент по запросу. Для нарезки и субтитров. https://huggingface.co/NemoStation/Marlin-2B . Пост: https://t.me/vibecoding_tg/3174
- 19.12.2026. Muse Glimmer 1.5 (30B, Apache 2.0): понимает видео, запускается локально. Сама видео не делает. https://huggingface.co/collections/meta-models/muse-glimmer-15 . Пост: https://t.me/vibecoding_tg/4709
- 18.12.2026. Gemini Helium сам обрабатывает длинные видео, есть бесплатный тариф. Пост: https://t.me/vibecoding_tg/4706
- 12.12.2026. WeMM-Embedding (Tencent): поиск по своим видео, картинкам и звуку обычным текстом. https://github.com/Tencent/WeMM-Embedding . Пост: https://t.me/vibecoding_tg/4636
- 09.01.2026. Qwen3-VL-Embedding: поиск по картинкам и видео. https://github.com/QwenLM/Qwen3-VL-Embedding . Пост: https://t.me/vibecoding_tg/2391
- 08.12.2026. Monid: вирусные форматы и расшифровки из TikTok, YouTube и Reddit, 200 бесплатных запросов в день. https://github.com/monid-ai/monid . Пост: https://t.me/vibecoding_tg/4594
- 05.03.2026. Apify Agent Skills: тренды TikTok и Instagram, субтитры YouTube. https://github.com/apify/agent-skills . Пост: https://t.me/vibecoding_tg/2767
- 20.12.2025. Vision Agents: агент смотрит живое видео почти без задержки. https://github.com/GetStream/Vision-Agents . Пост: https://t.me/vibecoding_tg/2244

## 9. Прочее
- 28.11.2026. Продвижение: GIF с логотипом через канал бренда в Giphy. Пост: https://t.me/vibecoding_tg/4467
- 02.01.2026. Автоблог: Claude Skills пишет, Nano Banana рисует обложки, GitHub Actions публикует. https://github.com/davila7/claude-code-templates . Пост: https://t.me/vibecoding_tg/2351
- 19.02.2026. Видео про OpenClaw, генерация видео и картинок с 28:00: https://youtu.be/8kNv3rjQaVA . Пост: https://t.me/vibecoding_tg/2673
