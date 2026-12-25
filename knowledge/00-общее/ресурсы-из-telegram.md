# Что посмотреть: посты из Telegram-каналов про вайб-кодинг (видео, картинки, 3D, голос)

Выборка из публичных каналов «Вайб-кодинг» (@vibecoding_tg), «Киса | Deploy la Deploy» (@deployladeploy), AI RANEZ (@airanez), «AI, больно!» (@Ai_bolno_ml) за 12.2025–13.12.2026: только посты, которые часто пересылали. Автор это в основном **смотрел**; пометка «→ использовали» значит, что то же самое есть в его проектах (см. knowledge/). Даты со знаком «≈» восстановлены по номеру поста. Ссылки на закрытые чаты убраны.

### «Вайб-кодинг» (@vibecoding_tg)

**Видео кодом и монтаж**
- 22.01.2026 — Remotion Agent Skills: видео кодом по промпту, `npx skills add remotion-dev/skills`; gist.github.com/JonnyBurger/5b801182176f1b76447901fbeb5a84ac — https://t.me/vibecoding_tg/2493 → использовали Remotion (musicpage, stickman-shorts/engine).
- 28.04.2026 — HyperFrames (HeyGen): открытый фреймворк «видео как код», плагин для Codex, работает с Claude Code; github.com/heygen-com/hyperframes — https://t.me/vibecoding_tg/3069
- 16.07.2026 — freecut (walterlow): агент монтирует как монтажёр (цвет, обрезка, переходы, субтитры, оверлеи), оценивает рендер после каждого шага; github.com/walterlow/freecut — https://t.me/vibecoding_tg/3497
- 26.07.2026 — claude-video (bradautomates): скилл разбирает видео по ссылке (YouTube, TikTok, Loom, локальные; через yt-dlp); github.com/bradautomates/claude-video — https://t.me/vibecoding_tg/3581
- ≈конец 09.2026 — brag (latent-spaces/brag): скилл делает промо-ролик из репозитория за один запуск — https://t.me/vibecoding_tg/3958
- ≈конец 09.2026 — 389 вирусных видео как референсы: skillry.dev/ai-videos/opus-5-5 — https://t.me/vibecoding_tg/3979
- 11.10.2026 — моушн-дизайн через агентов, 15 репозиториев: product-launch-motion, motion-graphics-skills, claude-motion-design, hyperframes-student-kit, motion-graphics, claude-remotion-skill и др. (2750 пересылок) — https://t.me/vibecoding_tg/4073
- 17–18.10.2026 — звук к видео от Opus 5.5: «ты не слышишь — всё измеряй», музыка только с лицензией, поиск через Openverse API (api.openverse.org, ~590 тыс. аудио) — https://t.me/vibecoding_tg/4121, https://t.me/vibecoding_tg/4122 → тот же принцип в скилле music-visual.
- ≈ноябрь 2026 — видео-скиллы: reelmimic (разбор референсного видео → новая 2D-анимация в том же ритме) https://t.me/vibecoding_tg/4301; stick-scene (объяснения со стикменами) https://t.me/vibecoding_tg/4361; OpenMotion (300+ шаблонов, бренд-шаблоны воссозданы реверсом — юридически осторожно) https://t.me/vibecoding_tg/4382; video-explainer (Peter Yang, обучающие ролики в трёх стилях, github.com/petergyang/video-explainer) https://t.me/vibecoding_tg/4453
- ≈28.11.2026 — подборка анимации: remotion-dev/skills, motion-canvas, motion, lottie-web, TweenJS — https://t.me/vibecoding_tg/4476
- 14.06.2026 — lottie-скилл (diffusionstudio/lottie): текст → Lottie-анимация — https://t.me/vibecoding_tg/3313
- 24.01.2026 — Manim-скилл (adithya-s-k/manim_skill): анимации в стиле 3Blue1Brown — https://t.me/vibecoding_tg/2516
- ≈конец 10.2026 — гайд по пиксельным эффектам кодом (232 анимации): spritefusion.com/blog/how-to-make-good-pixel-art-effects-with-claude — https://t.me/vibecoding_tg/4219
- 12.12.2026 — 630 готовых стилей 3D-анимаций (6-секундный ролик, код на C++ и промпт к каждому): cpp-3d-styles.petergostev.chatgpt.site, github.com/petergpt/cpp-3d-styles — https://t.me/vibecoding_tg/4634
- 13.12.2026 — сравнение: видео через Three.js и через C++ (GPT-6.3 Astra); C++ точнее и тратит меньше токенов; x.com/agi_aibusi/status/2131618129122136156 — https://t.me/vibecoding_tg/4650

**Картинки**
- 01.12.2025 — Nano Banana Pro: картинка → JSON-промпт с размерами и деталями, правка полей, повторная генерация (приём точного повтора стиля) — https://t.me/vibecoding_tg/2074
- 05.12.2025 — awesome-nano-banana-pro-prompts (YouMind-OpenLab), 500+ промптов — https://t.me/vibecoding_tg/2101
- 26.05.2026 — lesson-generator (dair-ai/dair-academy-plugins): уроки как HTML с картинками nano-banana — https://t.me/vibecoding_tg/3203
- ≈09.2026 — Qwen-Image-2.1: открытая 7B-модель генерации и редактирования, до 10 референсов, прозрачность; ускоренная viggle-turbo (6 шагов); huggingface.co/Qwen/Qwen-Image-2.1, huggingface.co/Viggle/Qwen-Image-2.1-viggle-turbo — https://t.me/vibecoding_tg/3940, https://t.me/vibecoding_tg/3957. По заметке владельца от 13.11 Qwen 2.1 нельзя коммерчески — перепроверить.
- 09.12.2026 — Nano Banana 3 через Gemini API в дизайн-цикле (иконки, логотипы с прозрачным фоном, многослойные SVG); рядом nano-banana-parallax (google-gemini/demolab) и banana3-25d-parallax (картинка → видео 60 FPS с 2.5D-глубиной) — https://t.me/vibecoding_tg/4612, https://t.me/vibecoding_tg/4616, https://t.me/vibecoding_tg/4621
- 12.12.2026 — MetaHuman из одного ИИ-портрета (Nano Banana 3, четыре ракурса, затем Claude Code, риг и мимика меньше чем за два часа) — https://t.me/vibecoding_tg/4640

**3D и Blender**
- 21.01.2026 — threejs-skills (CloudAI-X), 10 скиллов Three.js — https://t.me/vibecoding_tg/2490
- ≈22.10.2026 — 1300+ бесплатных 3D-моделей на Hugging Face (scenario-labs/3d-collection) — https://t.me/vibecoding_tg/4162
- ≈04.12.2026 — forma: «Blender на Rust», 1,1 МБ, с skill.md, цифры авторские; github.com/wrong-nebula/forma — https://t.me/vibecoding_tg/4554
- 13.12.2026 — Baku: Blender без GUI для агентов, снимки состояния и откат, скрипты на Psychoscript; anoma.ly/baku — https://t.me/vibecoding_tg/4644

**Озвучка, голос, звук**
- 15.04.2026 — Voxtral TTS (Mistral, 4B, открытые веса): ~70 мс, клон голоса по 3 с, 9 языков; huggingface.co/mistralai/Voxtral-4B-TTS-2603 — https://t.me/vibecoding_tg/2996
- 16.01.2026 — claude-stt (jarrodwatts): голосовой ввод через локальный Whisper — https://t.me/vibecoding_tg/2453 (смежное)
- 12.12.2026 — Gemini Transcribe 1 / Live 1 (распознавание речи) — https://t.me/vibecoding_tg/4635 (смежное)

**LoRA и дообучение**
- Дообучение Gemma 270M с LoRA на устройстве (46 % → 90 %, видео youtu.be/-TiET_K-E_g) — https://t.me/vibecoding_tg/3515. Это LoRA для текстовой модели, к картинкам не относится. LoRA для картинок в выборке «Вайб-кодинга» нет.

### Киса | Deploy la Deploy (@deployladeploy)
- 24.01.2026 и далее — ★ Remotion: монтаж и тизеры кодом, стартер jhartquist/claude-remotion-kickstart, video_explainer; аниме-тизер за ~$3 и 2 часа через ChatGPT Astra + MiniMax H3 + Remotion; гайд в Notion автора. Ссылки: remotion.dev, github.com/remotion-dev/remotion, github.com/jhartquist/claude-remotion-kickstart, notkisa.notion.site/Remotion-3bb4814e502a80d1a552e5e4e3b0d3fe — t.me/deployladeploy/1650, 1789, 2128, 2215 → использовали Remotion.
- 13.12.2025 — Nano Banana Pro: референсы, JSON-промпты, сотни топ-промптов; аналог Seedream 4.5 через wavespeed.ai — t.me/deployladeploy/1590, 1591
- 2025 — локальный Stable Diffusion/A1111 + Civitai (3 части): чекпоинты, LoRA, сэмплеры, ControlNet/IP-Adapter (теория) — t.me/deployladeploy/1320, 1324, 1325, 1591
- 2026 — Anima (аниме-база) и реалистичные дотюны Danrisi (UltraReal fine-tune, MiaoMiao RealSkin): civitai.com/models/978314/ultrareal-fine-tune, huggingface.co/circlestone-labs/Anima — t.me/deployladeploy/1912, 1957 → использовали: anima-turbo-v1.1 и LoRA lenovo/UltraReal лежат в ~/comfyui.
- 06–08.2026 — анимация в ComfyUI: Wan 2.2 workflows (Daxamur v1.21: FLF2V/T2V/I2V, GGUF, «endless generation»), аренда GPU на vast.ai, гайды ComfyUI в Notion: civitai.red/models/1853617/daxamurs-wan-22-workflows-v121 — t.me/deployladeploy/1969, 2128
- 10.2026 — Blender MCP + Tripo3D: меш из Tripo, доводка и риг через Blender MCP (72 часа доводки) — studio.tripo3d.ai — t.me/deployladeploy/2288, 2299
- лето 2026 — Krea-2-Turbo (картинки, открытые веса): huggingface.co/krea/Krea-2-Turbo — t.me/deployladeploy/2079, 2069
- 11–12.2026 — мнение автора: ChatGPT 6.3 Astra сильна в монтаже и 2D-анимации (быстро устаревает) — t.me/deployladeploy/2085, 2450–2452
- Публичный Notion автора с гайдами по ComfyUI и Remotion: notkisa.notion.site/2da4814e502a8073aeb6ee15d9af9903 — t.me/deployladeploy/1614, 1629, 2128, 1901
- Смежное: Whisper локально для таймкодов (t.me/deployladeploy/1372, 01.09.2025); Live2D, Project AIRI, OpenANI-1 — «тело» агента (t.me/deployladeploy/2032, 2046, 2481); голос ElevenLabs в OpenClaw.

### AI RANEZ и «AI, больно!»
- 08.05.2025 — аренда GPU в облаке и подключение из VS Code (для ComfyUI и тяжёлых моделей): youtube.com/live/UIDLHRBoijk — https://t.me/Ai_bolno_ml/20
- 2025 — Reve (генератор картинок, Enhance/Instruct); сравнения Nano Banana 2 vs Pro и ChatGPT Images 2.0: app.reve.com, youtu.be/wv50KJaJnvg, youtu.be/Z7j1NuXOFgA, youtu.be/bi-uI9gyyoY — https://t.me/airanez/115, /186, /207; https://t.me/Ai_bolno_ml/4, /9
- 25.12.2025 — ★ Qwen-Image-Layered: раскладывает картинку на RGBA-слои; huggingface.co/Qwen/Qwen-Image-Layered — https://t.me/airanez/159
- 2025 — TG-бот text-to-speech, собранный только Claude: github.com/soloranez21/Text-to-Speech-TG-BOT, youtu.be/oA3AldZVtjI — https://t.me/airanez/112, /158
- 26.03.2026 — CLI-Anything: GUI-приложения → CLI для агентов (идея для Blender/ComfyUI «только кодом»): youtu.be/9or5Ob5ZBw4 — https://t.me/airanez/196
- 29.05.2026 — AVTR-1: аватар в реальном времени по одному фото (нужна NVIDIA): github.com/avaturn-live/avtr-1 — https://t.me/Ai_bolno_ml/101
- 07–09.2026 — игры на Three.js одним промптом (Claude-of-Duty): github.com/mshumer/Claude-of-Duty
- 07.2026 — scroll-world: скилл для 3D-лендингов с прокруткой, github.com/oso95/scroll-world
- 14.08.2026 — MiniMax Music 3: открытая модель музыки, треки до 10 минут; huggingface.co/MiniMaxAI/MiniMax-Music3
- 20.09.2026 — Qwen-Image-2.1 (до 10 референсов, точный текст в кадре); лицензия только для исследований
- 11.10.2026 — Anatomy: скилл-инфографика с анимацией, github.com/wheresryan22/anatomy
- 16.11.2026 — Abyssal Garden: подводный мир кодом в одном HTML на 97 КБ, github.com/Noniv/abyssal-garden
- 12.12.2026 — видеообзор GPT 6.3 Astra: youtu.be/JIBVrZCggns
