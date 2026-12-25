# 02. ComfyUI + Z-Image Turbo на Mac: реалистичные фото, банк LoRA, пресеты стилей

## 1. Что это и что получилось

Локальная фабрика картинок на Mac (Apple Silicon M5, 24 ГБ памяти, из них реально доступно GPU ~17,8 ГБ). Всё без облака и API.
Собрана 14–19.10.2026, потом расширялась (банк из 78+ LoRA, 42 пресета стилей, веб-«студия» без терминала, доводка кадров).

Что умеет:
- «Живые» фото в стиле любительского снимка (телефон, вспышка, дневной свет) на Z-Image Turbo: поры, зерно, не «пластик».
- Тёмные/неоновые кадры, аниме, мультики, игровая графика, иллюстрации, каждый стиль задан пресетом (LoRA + веса + сэмплер).
- Доводка выбранной картинки: кожа, лицо (FaceDetailer), апскейл SeedVR2 ×1.5, плёночное зерно.

Скорость (замеры автора): голая генерация 1344×768 ≈ 90 с; 1152×1536 ≈ 80–170 с; +FaceDetailer 40–80 с; +Detail Daemon 8 с;
пресет `neon` ≈ 8 мин, `day` ≈ 10 мин, «рецепт v6» ≈ 5 мин; Z-Image Base 1152×1536 / 30 шагов ≈ 30 мин (1024² / 24 шага ≈ 7 мин).
Для сравнения (оценка, не замер): аренда карты 4090 в ≈ 30 раз быстрее; 1000 кадров в месяц через полный конвейер ≈ $4 аренды.

Итоговые лабораторные серии: сиды 101 и 404, шесть версий пайплайна (v1…v6), лучший «★» пайплайн: ClownsharK res_2s + bong_tangent 8 шагов 1200×1600 → SeedVR2 ×1.5 → зерно.

## 2. Конвейер по шагам

Запуск движка (только loopback, перед тяжёлой генерацией выгрузить локальную LLM, иначе своп):
```bash
cd ~/comfyui
.venv/bin/python main.py --listen 127.0.0.1 --port 8188 --disable-smart-memory --cache-none --preview-method latent2rgb
```
Фоновые приложения закрыть; следить за `/system_stats` → `ram_free`.

Генерация без UI (скрипты в `files/scripts/` отправляют API-граф на `127.0.0.1:8188`):
```bash
# лучший пайплайн, два пресета (итог лаборатории)
python run_best.py --preset day  --prompt-file prompts/<промпт>.txt --seed 22  --tag x --width 1088 --height 1920   # дневные
python run_best.py --preset neon --prompt-file prompts/girl_clean.txt --seed 101 --tag y                            # тёмные/неон
# выбор сида: сначала --base-only на 3–4 сидах, потом --from-image <выбранная база>: детали так дешевле, чем перерисовка
# пайплайн автора воркфлоу с правками под Mac («рецепт v6»), ~5 мин
python run_zit.py --gguf --prompt-file prompts/girl_clean.txt --negative-file prompts/instagirl_neg.txt \
  --lora 1.0 --seed 101 --tag clean_s101 --soft-pre-upscale --face-prompt prompts/girl_face.txt \
  --face-denoise 0.5 --face-sampler euler --face-steps 8 --final-upscale 2 --grain 0.25
# универсальный раннер по пресету стиля (42 пресета)
python run_style.py --style photo_day --seed 42 --tag my/photo
python run_style.py --model zimage --lora realism/lenovo_ultrareal_zit_v1:0.5 --lora realism/skin_texture_zturbo_v4.5:0.35 \
  --prompt "head and shoulders portrait ..., natural skin texture" --size 1152x1536 --seed 7 --face --detail 0.12 --grain 0.05 --tag my/custom
python run_style.py --model anima --style anima_tag --seed 42 --tag my/anima          # аниме на Anima, теги Danbooru
python run_style.py --model sdxl --ckpt novaAnimeXL_ilV190.safetensors --prompt "masterpiece, best quality, 1girl, ..." \
  --size 832x1216 --steps 28 --cfg 5 --seed 42 --tag my/nova
```
Пресеты по шагам:
- `day`: Lenovo 0.5 + Snapshot v5 0.5 → проход по коже denoise 0.2 → SeedVR2 ×1.5 → зерно 0.06 (~10 мин).
- `neon`: Lenovo 0.9 → SeedVR2 ×1.5 → зерно 0.20 (~8 мин).
- База у обоих: ClownsharK `res_2s` + `bong_tangent`, 8 шагов, ~2 Мп (1200×1600).

Рабочая схема «выбрать сид → довести»:
1. `--base-only` на 3–4 сидах (быстро, ~2–5 мин на базу), выбрать глазами по контактному листу (`lab/sheet.py`).
2. `lab/phase3b.py <база> <тег> "<цепочка>"`: цепочка из шагов `skin` (проход по коже), `face` (FaceDetailer), `svr` (SeedVR2 ×1.5), `gNN` (зерно 0.NN). Каждый тяжёлый шаг идёт отдельным запуском, чтобы ZIT и SeedVR2 не сидели в памяти вместе.
3. Сравнить стадии рядом («все стадии в ряд»), забрать лучшую.
Студия без терминала: `studio/server.py` (порт 8190, очередь по одной, живое превью). Её код сюда не копировался.

## 3. Инструменты и версии

| Что | Версия / источник |
|---|---|
| ComfyUI | 0.40.0 (коммит 14.10.2026), https://github.com/comfyanonymous/ComfyUI ; Python 3.12, venv через uv, бэкенд MPS |
| Z-Image Turbo (GGUF Q8) | `unet/z-image-turbo-Q8_0.gguf`, HF `unsloth/Z-Image-Turbo-GGUF` (лицензия Apache 2.0) |
| Text encoder | `Qwen3-4B-Q8_0.gguf`, HF `unsloth/Qwen3-4B-GGUF` |
| VAE | `ae.safetensors` (Comfy-Org) |
| Z-Image Base (по желанию) | `z-image-Q8_0.gguf`: макс. реализм, в 4 раза медленнее, CFG 3.5–4 |
| Anima Turbo 1.1 | `diffusion_models/anima-turbo-v1.1.safetensors` + TE `qwen_3_06b_base` + VAE `qwen_image_vae` |
| Nova Anime XL IL v19 | SDXL-чекпоинт `novaAnimeXL_ilV190.safetensors` |
| SeedVR2 | `seedvr2_ema_3b-Q8_0.gguf` (HF `AInVFX/SeedVR2_comfyUI`) + `ema_vae_fp16.safetensors` (HF `numz/SeedVR2_comfyUI`), sha256 сверены |
| Апскейлеры | 4x_foolhardy_Remacri, 4x-UltraSharp, 4x_NMKD-Siax/Superscale, Real-ESRGAN x4plus |
| Детекторы | `face_yolov8m.pt`, `hand_yolov8s.pt` (ultralytics/bbox), SAM `sam_vit_b_01ec64.pth` |
| Воркфлоу-основа | «ZIT-Face Detailer» Егора Смышникова: видео https://youtu.be/XoJPC1QK-IQ , репозиторий https://github.com/Smyshnikof/ComfyUI (папки presets/apps) |
| Статья про ClownsharK-вариант | https://diffusiondoodles.substack.com/p/z-image-turbo-fast-and-functional |

Кастомные ноды (код не копировался, ставить по ссылкам):
- ComfyUI-GGUF https://github.com/city96/ComfyUI-GGUF (UnetLoaderGGUF, CLIPLoaderGGUF)
- RES4LYF (ClownsharK-сэмплеры) https://github.com/ClownsharkBatwing/RES4LYF
- ComfyUI-SeedVR2_VideoUpscaler https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler
- Impact Pack https://github.com/ltdrdata/ComfyUI-Impact-Pack и Subpack https://github.com/ltdrdata/ComfyUI-Impact-Subpack (FaceDetailer)
- ComfyUI-Detail-Daemon https://github.com/Jonseed/ComfyUI-Detail-Daemon
- CRT-Nodes https://github.com/PGCRT/CRT-Nodes (FilmGrainFX, часть импортов падает из-за triton, нужные ноды работают)
- ComfyUI_UltimateSDUpscale https://github.com/ssitu/ComfyUI_UltimateSDUpscale
- Comfyroll https://github.com/Suzie1/ComfyUI_Comfyroll_CustomNodes (CR Upscale Image)
- KJNodes https://github.com/kijai/ComfyUI-KJNodes , Florence2 https://github.com/kijai/ComfyUI-Florence2 , QwenVL https://github.com/1038lab/ComfyUI-QwenVL , RMBG https://github.com/1038lab/ComfyUI-RMBG
- Inspire Pack https://github.com/ltdrdata/ComfyUI-Inspire-Pack , Manager https://github.com/ltdrdata/ComfyUI-Manager , VideoHelperSuite https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite , rgthree https://github.com/rgthree/rgthree-comfy , WAS https://github.com/ltdrdata/was-node-suite-comfyui , ControlAltAI https://github.com/gseth/ControlAltAI-Nodes , Custom-Scripts https://github.com/pythongosssss/ComfyUI-Custom-Scripts

## 4. Модели и настройки

### Z-Image Turbo и остальные: базовые параметры
| | Z-Image Turbo | Z-Image Base | Anima Turbo | SDXL (Nova) |
|---|---|---|---|---|
| steps | 8 | 24–30 | 8–12 | 28 |
| CFG | 1.0 | 3.5–4.0 | 1.0 | 5.0 |
| sampler / scheduler | `res_multistep` / `simple` | то же | `er_sde` (или `euler`) / `simple` | `dpmpp_2m` / `karras` |
| shift | `ModelSamplingAuraFlow` 3.0 | 3.0 | нет | нет |
| негатив | игнорируется при CFG 1 | работает | работает | работает |
| промпт | естественный язык + теги качества | то же + негатив | Danbooru-теги, `masterpiece, best quality, score_7, safe,` | SDXL-теги |
| латент | `EmptySD3LatentImage` | то же | `EmptyLatentImage` | `EmptyLatentImage` |
Anima: `CLIPLoader` тип `stable_diffusion`, VAE Qwen-Image. Родное разрешение Z-Image ~2 Мп (1200×1600); 1152×1536 для быстрых кадров.

### Пайплайн автора (воркфлоу «ZIT-Face Detailer», из JSON)
База 1536×2048: UNETLoader → LoraLoader `lenovo_z` 1.0 → KSampler 9 шагов, cfg 1, euler/simple → ImageScaleBy 0.25 → VAEEncode → refine KSampler 4 шага, euler/simple, denoise 0.41 → Remacri ×1.5 → FaceDetailer (4 шага, dpmpp_2m/simple, denoise 0.45, feather 5, bbox 0.5) → финальный Remacri ×4 и CRT Post-Process (зерно/цвет).
У автора модель bf16 и `PathchSageAttentionKJ`: на Mac не работают (см. ошибки.md). `run_zit.py` переводит этот граф в API-JSON и меняет: GGUF-загрузчики, `LoraLoaderModelOnly`, тайловый VAE, `--soft-pre-upscale` (lanczos вместо Remacri перед refine), свой промпт лица, зерно после финала.

### Рецепты, которые работают
| Задача | Рецепт |
|---|---|
| Дневное фото | `lenovo` 0.5 + `Snapshot v5` 0.5 → кожа 0.2 → SeedVR2 ×1.5 → зерно 0.06 (preset day) |
| Тёмное/неон | `lenovo` 0.9 → SeedVR2 ×1.5 → зерно 0.20 (preset neon) |
| Самая живая фактура (A/B 11 комбинаций на одном сиде) | `dejpeg_detailed` 0.4 + `skin_texture_zturbo_v4.5` 0.25 + `grainscape_ultrareal` 0.15 |
| Editorial | `professional_photographer` 0.45 + `dejpeg` 0.25 + `skin_texture` 0.35 |
| Плёнка | `reversal_film` 0.4 + `dejpeg` 0.3 + `skin` 0.3 |
| Рекомендация авторов LoRA Lenovo | вес 0.8–0.9, euler + sgm_uniform (автор Mac-конвейера держал 1.0 / simple) |
| Realistic Snapshot v5 (Civitai) | вес 0.6–0.7; в паре с Lenovo обе по 0.5–0.6 |
| Общее правило | 2–3 LoRA, сумма весов 1.0–1.3; больше даёт пластик. `lenovo 0.9` соло — тоже пластик |
| FaceDetailer | denoise 0.3–0.5, `euler` 8 шагов (v5/v6); `--face-denoise 0.35` в пресетах |
| Detail Daemon | `--detail 0.12–0.2` (микротекстуры почти без роста времени) |
| Зерно FilmGrainFX | 0.05–0.15 в самом конце; текстуру кожи добавлять до апскейла, не после |
| Композиция | писать `head and shoulders`, `full head visible`, иначе макушку режет |
| SeedVR2 (параметры из `run_best.py`) | 3B Q8 GGUF, device mps, `offload_device` `none`, attention `sdpa`, тайлы VAE 1024/128, `color_correction` lab, ×1.5 |
| ClownsharK база | сэмплер `exponential/res_2s`, шедулер `bong_tangent`, 8 шагов, eta 0.5; на MPS только с `ClownOptions_ExtraOptions_Beta` (`default_dtype=float32`) |

### Таблица пресетов банка стилей (styles/bank.json, 42 шт.)
| Пресет | Кат. | Модель | LoRA (вес) | Размер | Шаги/CFG | Сэмплер/шедулер | Face | Detail | Grain |
|---|---|---|---|---|---|---|---|---|---|
| photo_day | realism | zimage | dejpeg_detailed 0.4, skin_texture_zturbo_v4.5 0.25, grainscape_ultrareal 0.15 | 1152x1536 | 8/1.0 | res_multistep/simple | 0.35 | 0.12 | 0.05 |
| photo_night_flash | realism | zimage | amateur_photography_zit_v1 0.7, 35mm_photo_zit_v0.2 0.35 | 1152x1536 | 8/1.0 | res_multistep/simple | 0.3 | 0.12 | 0.14 |
| photo_film | realism | zimage | 2000s_analog_core_zit_v1 0.65, sunbleached_photograph 0.35 | 1152x1536 | 8/1.0 | res_multistep/simple | 0.35 | 0.12 | 0.12 |
| photo_editorial | realism | zimage | professional_photographer_zit_v1 0.45, dejpeg_detailed 0.25, skin_texture_zturbo_v4.5 0.35 | 1024x1536 | 8/1.0 | res_multistep/simple | 0.3 | 0.15 | — |
| photo_flash_amateur | realism | zimage | aesthetic_amateur_photo 0.6, amateur_photography_zit_v1 0.45, skin_texture_zturbo_v4.5 0.3 | 1024x1536 | 8/1.0 | res_multistep/simple | 0.3 | 0.12 | 0.1 |
| photo_clean | realism | zimage | dejpeg_detailed 0.35 | 1024x1536 | 8/1.0 | res_multistep/simple | 0.35 | 0.12 | 0.04 |
| anime_tv | anime | zimage | zimage_anime_01 0.85 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| anime_25d | anime | zimage | zimage_25d_anime_01 0.85 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| anime_retro | anime | zimage | retro_scifi_90s_anime 0.85 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| anime_ghibli | anime | zimage | ghibli_style 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| anime_dark | anime | zimage | neurocore_shadow_circuit_zit 0.8 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_disney | cartoon | zimage | disney_studios_zit 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_pixar | cartoon | zimage | pixar_3d_cinematic_zit_v2.1 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_flat | cartoon | zimage | flat_color_zit_v2.1 0.8 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_comic | cartoon | zimage | comic_book_opus_v 0.8 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_saturday | cartoon | zimage | saturday_morning 0.85 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_anime_shot | cartoon | zimage | animation_shot_zit_v1 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| game_cg | game | zimage | 3d_game_cg_zit 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| game_concept | game | zimage | dnd_darkest_fantasy_zit 0.85 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| game_arcane | game | zimage | arcane_violet_zit 0.85 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| game_samurai | game | zimage | blue_eye_samurai 0.85 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| game_sheet | game | zimage | character_design_sheet_zit 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| ill_ink | illustration | zimage | zen_ink_wash_sumi_e 0.85 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| ill_pencil | illustration | zimage | hyperdetailed_colored_pencil 0.85 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| anime_redmond | anime | zimage | redmond_anime 0.8 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| anime_stranger | anime | zimage | anime_z_strangerzone 0.8 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_clay | cartoon | zimage | redmond_clay_animation 0.85 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_render3d | cartoon | zimage | redmond_3d_render 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| toon_cute | cartoon | zimage | redmond_cute_cartoon 0.8 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| game_iso | game | zimage | redmond_isometric 0.85 | 1024x1024 | 8/1.0 | res_multistep/simple | — | — | — |
| game_pixel | game | zimage | redmond_pixelart 0.85 | 1024x1024 | 8/1.0 | res_multistep/simple | — | — | — |
| ill_poster | illustration | zimage | redmond_poster 0.85 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| ill_watercolor | illustration | zimage | watercolor_opus_vii 0.8 | 896x1152 | 8/1.0 | res_multistep/simple | — | — | — |
| ill_impression | illustration | zimage | impressionism 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| ill_blueprint | illustration | zimage | industrial_blueprint_sheet 0.8 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| ill_filmstill | illustration | zimage | redmond_filmstill 0.7 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| game_ue5 | game | zimage | gemfx_ultra_realist_cgi_v2 0.7, 3d_game_cg_zit 0.4 | 1152x896 | 8/1.0 | res_multistep/simple | — | — | — |
| anima_tag | anime | anima | — | 1024x1024 | 12/1.0 | euler/simple | — | — | — |
| nova_anime | anime | sdxl | — | 832x1216 | 28/5.0 | dpmpp_2m/karras | — | — | — |
| photo_dejpeg | realism | zimage | dejpeg_detailed 0.45 | 1152x1536 | 8/1.0 | res_multistep/simple | 0.35 | 0.15 | 0.06 |
| photo_analog | realism | zimage | reversal_film_gravure_v2 0.4, dejpeg_detailed 0.3, skin_texture_zturbo_v4.5 0.3 | 1152x1536 | 8/1.0 | res_multistep/simple | 0.35 | 0.12 | 0.1 |
| photo_base | realism | zimage-base | — | 1024x1024 | 24/3.5 | res_multistep/simple | — | 0.1 | 0.05 |

### Таблица LoRA (89 файлов в models/loras/ — все под Z-Image Turbo)
Веса: если у LoRA есть пресет в банке, указан вес из пресета; иначе «0.7–0.9 (старт)», это общий стартовый диапазон, не подобранный. Триггер «—» значит, что автор LoRA не требует слова.
Отзыв автора проекта по результатам A/B: лучшая фактура — `dejpeg_detailed`+`skin_texture`+`grainscape`; `lenovo` 0.9 соло и сумма >1.3 дают пластик; проход по коже с `snapshot_v35` оставил строчку точек под глазом; `reversal_film` по автору LoRA держать на 0.5; остальные LoRA в «0.7–0.9» не оценивались по отдельности.
18+: LoRA с явно взрослой тематикой в таблицу не включались; в локальном банке таких не найдено (все 89 — стили, реализм, аниме, мультики, игры, иллюстрации).
| Категория | Файл (models/loras/…) | Вес (пресет банка) | Триггер | Источник | Заметка |
|---|---|---|---|---|---|
| anime | anime/anime_style04_runninghub.safetensors | 0.7–0.9 (старт) | Anime style | https://huggingface.co/RunningHubAI/rh-pipi-z-image-anime-style01-lora |  |
| anime | anime/anime_style_dream_v2.52.safetensors | 0.7–0.9 (старт) | anime style, illustrious style | https://civitai.com/models/2186398?modelVersionId=2540433 | [Z Image Turbo] Anime Style Lora |
| anime | anime/anime_z_strangerzone.safetensors | 0.8 (anime_stranger) | Anime-Z | https://huggingface.co/strangerzonehf/Anime-Z |  |
| anime | anime/dark_katana_anime.safetensors | 0.7–0.9 (старт) | DarKata style | https://civitai.com/models/832858?modelVersionId=2534815 | Anime art |
| anime | anime/ghibli_style.safetensors | 0.8 (anime_ghibli) | null | https://huggingface.co/Ttio2/Z-Image-Turbo-Ghibli-Style |  |
| anime | anime/illustria_anime_01.safetensors | 0.7–0.9 (старт) | — | https://civitai.com/models/2174309?modelVersionId=2448521 | Krea2+Qwen2511+Z-Image Illustria Anime 01 |
| anime | anime/neurocore_shadow_circuit_zit.safetensors | 0.8 (anime_dark) | in the style of cksc, | https://civitai.com/models/938811?modelVersionId=2459399 | Neurocore Anime Shadow Circuit by ChronoKnight - [FLUX, IL, ZIT, FLUX2 KLEIN 9B] |
| anime | anime/redmond_anime.safetensors | 0.8 (anime_redmond) | Anime, AnimedREDAF | https://huggingface.co/artificialguybr/ANIME-REDMOND-ZIMAGE | This LoRA was trained on Anime Style images. It generates high-quality anime sty |
| anime | anime/retro_scifi_90s_anime.safetensors | 0.85 (anime_retro) | retro_scifi_90s, retro_artstyle, retro, cyberpunk, | https://civitai.com/models/912942?modelVersionId=2463751 | Retro Sci-fi 90's anime style Krea2/IllustriousXL/Anima/ZImageTurbo/Flux/Chroma |
| anime | anime/sk_anime_style.safetensors | 0.7–0.9 (старт) | null | https://huggingface.co/Haruka041/z-image-anime-lora |  |
| anime | anime/velvet_anime_lines.safetensors | 0.7–0.9 (старт) | An1meL1nes | https://civitai.com/models/599757?modelVersionId=2466747 | Velvet's Mythic Fantasy Styles / Flux + Pony + illustrious + ZiT + Anima + Krea2 |
| anime | anime/velvet_detailed_anime.safetensors | 0.7–0.9 (старт) | D3tailed4nime | https://civitai.com/models/599757?modelVersionId=2504197 | Velvet's Mythic Fantasy Styles / Flux + Pony + illustrious + ZiT + Anima + Krea2 |
| anime | anime/zimage_25d_anime_01.safetensors | 0.85 (anime_25d) | — | https://civitai.com/models/2174436?modelVersionId=2448658 | Z-Image 2.5D Anime 01 |
| anime | anime/zimage_anime_01.safetensors | 0.85 (anime_tv) | anime style | https://civitai.com/models/2174642?modelVersionId=2448896 | Z-Image Anime 01 |
| cartoon | cartoon/animation_shot_zit_v1.safetensors | 0.8 (toon_anime_shot) | — | https://civitai.com/models/883914?modelVersionId=2473453 | Animation Shot ✨ |
| cartoon | cartoon/coloring_book.safetensors | 0.7–0.9 (старт) | c0l0ringb00k | https://huggingface.co/renderartist/Coloring-Book-Z-Image-Turbo-LoRA |  |
| cartoon | cartoon/comic_book_opus_v.safetensors | 0.8 (toon_comic) | cinematic comic-book artistry style | https://civitai.com/models/830230?modelVersionId=2550398 | Comic book / Tome 1 |
| cartoon | cartoon/disney_studios_zit.safetensors | 0.8 (toon_disney) | DisneyIZT,,, This image is a Disney-Pixar 3D animation style, featurin | https://civitai.com/models/404277?modelVersionId=2494747 | Definitive Disney Studios - STYLE - Z-IMAGE TURBO / Illustrious XL / PONY / FLUX |
| cartoon | cartoon/flat_color_zit_v2.1.safetensors | 0.8 (toon_flat) | — | https://civitai.com/models/1132089?modelVersionId=2616765 | Flat Color - Style |
| cartoon | cartoon/lucasarts_90s_adventure.safetensors | 0.7–0.9 (старт) | nbcstyle,`, `claymation,`, `horror,`, `puppet,`, `monster,, Handpainte | https://civitai.com/models/2176812?modelVersionId=2451323 | Z-Image - "LucasArts Style" (1990s PC Adventure Games) - Z-Image LoRA |
| cartoon | cartoon/mobile_kid_game.safetensors | 0.7–0.9 (старт) | — | https://civitai.com/models/774483?modelVersionId=2465544 | Mobile Kid Game Style |
| cartoon | cartoon/pixar_3d_cinematic_zit_v2.1.safetensors | 0.8 (toon_pixar) | Pixar cinematic style, 3D cinematic film style | https://civitai.com/models/1681943?modelVersionId=2540371 | Pixar 3D cinematic style F1D + Pony + Illu + zit |
| cartoon | cartoon/redmond_3d_render.safetensors | 0.8 (toon_render3d) | 3D Render Style, 3DRenderAF | https://huggingface.co/artificialguybr/3DRenderStyle-REDMOND-ZIMAGE | This LoRA was trained on 3D Render Style style images. It generates high-quality |
| cartoon | cartoon/redmond_clay_animation.safetensors | 0.85 (toon_clay) | Clay animation, Clay. | https://huggingface.co/artificialguybr/ClayAnimation-Redmond-ZIMAGE | This LoRA was trained on Clay Animation Style style images. It generates high-qu |
| cartoon | cartoon/redmond_cute_cartoon.safetensors | 0.8 (toon_cute) | CuteCartoonAF, Cute Cartoon. | https://huggingface.co/artificialguybr/CuteCartoon-Redmond-ZIMAGE | This LoRA was trained on Cute Cartoon Style style images. It generates high-qual |
| cartoon | cartoon/saturday_morning.safetensors | 0.85 (toon_saturday) | saturd4ym0rning | https://huggingface.co/renderartist/Saturday-Morning-Z-Image-Turbo | This LoRA is perfect for creating dynamic, expressive characters with a polished |
| cartoon | cartoon/stylized_3d_zit_v1.safetensors | 0.7–0.9 (старт) | 3dc4r1c4tur3, highly detailed stylized 3D cartoon character of | https://civitai.com/models/1359013?modelVersionId=2459873 | 3D Stylized Style |
| cartoon | cartoon/technically_color.safetensors | 0.7–0.9 (старт) | t3chnic4lly | https://huggingface.co/renderartist/Technically-Color-Z-Image-Turbo | This LoRA was trained on approximately 100+ stills to excel at generating images |
| cartoon | cartoon/toonz_zit.safetensors | 0.7–0.9 (старт) | toonz | https://civitai.com/models/2392626?modelVersionId=2690276 | Z Image ToonZ style by Loonalone |
| cartoon | cartoon/vintage_comic.safetensors | 0.7–0.9 (старт) | — | https://huggingface.co/lovis93/vintage-comic-style-zimage-lora | This LoRA captures the essence of vintage comic book and screen print illustrati |
| game | game/3d_game_cg_zit.safetensors | 0.8 (game_cg), 0.4 (game_ue5) | ultra-high resolution game rendering ray-traced image, 超高解析度遊戲渲染光追圖片 | https://civitai.com/models/1532972?modelVersionId=2486057 | 3D Game CG |
| game | game/arcane_style.safetensors | 0.7–0.9 (старт) | — | https://huggingface.co/DeverStyle/Z-Image-loras | The LoRAs in this repository are created for research purposes only and are not  |
| game | game/arcane_violet_zit.safetensors | 0.85 (game_arcane) | purpl3gr1m | https://civitai.com/models/2183167?modelVersionId=2458263 | Arcane Violet / Style Lora |
| game | game/archer_style.safetensors | 0.7–0.9 (старт) | — | https://huggingface.co/DeverStyle/Z-Image-loras | The LoRAs in this repository are created for research purposes only and are not  |
| game | game/blue_eye_samurai.safetensors | 0.85 (game_samurai) | — | https://huggingface.co/DeverStyle/Z-Image-loras | The LoRAs in this repository are created for research purposes only and are not  |
| game | game/character_design_sheet_zit.safetensors | 0.8 (game_sheet) | CharacterDesignIZT,, | https://civitai.com/models/100435?modelVersionId=2500612 | Character Design Sheet (HELPER) (3-PERSPECTIVES)+(COLOR PALETTE) - Z-IMAGE TURBO |
| game | game/dan_mumford_style.safetensors | 0.7–0.9 (старт) | — | https://huggingface.co/DeverStyle/Z-Image-loras | The LoRAs in this repository are created for research purposes only and are not  |
| game | game/devil_may_cry.safetensors | 0.7–0.9 (старт) | — | https://huggingface.co/DeverStyle/Z-Image-loras | The LoRAs in this repository are created for research purposes only and are not  |
| game | game/diorama_zit.safetensors | 0.7–0.9 (старт) | — | https://civitai.com/models/2318236?modelVersionId=2608073 | Z Image DIORAMA style by Loonalone |
| game | game/dnd_darkest_fantasy_zit.safetensors | 0.85 (game_concept) | dnddarkestfantasy | https://civitai.com/models/637882?modelVersionId=2561406 | DnD Darkest Fantasy |
| game | game/gemfx_ultra_realist_cgi_v2.safetensors | 0.7 (game_ue5) | gemfx | https://civitai.com/models/2192377?modelVersionId=2539884 | Ultra-Realist Style (Digital/CGI Illustrations) |
| game | game/inside_job.safetensors | 0.7–0.9 (старт) | — | https://huggingface.co/DeverStyle/Z-Image-loras | The LoRAs in this repository are created for research purposes only and are not  |
| game | game/lostark_mmorpg.safetensors | 0.7–0.9 (старт) | null | https://huggingface.co/DK9/3D_MMORPG_style_z-image-turbo_lora |  |
| game | game/low_poly_n64_zelda.safetensors | 0.7–0.9 (старт) | — | https://civitai.com/models/573101?modelVersionId=2455257 | Low Poly Zelda 64: Ocarina of Time Style + Characters / Nintendo N64 Style |
| game | game/pixel_art_tarn59.safetensors | 0.7–0.9 (старт) | Pixel art style. | https://huggingface.co/tarn59/pixel_art_style_lora_z_image_turbo |  |
| game | game/raz_dark_fantasy_zit.safetensors | 0.7–0.9 (старт) | nbcstyle,`, `claymation,`, `horror,`, `puppet,`, `monster,, Handpainte | https://civitai.com/models/2242801?modelVersionId=2579449 | Raz's Fantasy Style [FLUX+ZIT] |
| game | game/redmond_isometric.safetensors | 0.85 (game_iso) | ISOMETRIC, ISOMETRICREDM | https://huggingface.co/artificialguybr/ISOMETRIC-REDMOND-ZIMAGE | This LoRA was trained on Isometric Illustration style images. It generates high- |
| game | game/redmond_pixelart.safetensors | 0.85 (game_pixel) | Pixel Art, PixArFK | https://huggingface.co/artificialguybr/PIXELART-REDMOND-ZIMAGETURBO | This LoRA specializes in generating authentic pixel art style images with a nost |
| game | game/stylized_game_textures_zit.safetensors | 0.7–0.9 (старт) | A seamless tileable 2D texture pattern of  ---- Insert your prompt her | https://civitai.com/models/503877?modelVersionId=2550731 | Stylized Textures (Game Asset) [ZIT] |
| game | game/unreal_engine_zit_v2.1.safetensors | 0.7–0.9 (старт) | cinematic style, Unreal Engine, 3d | https://civitai.com/models/383452?modelVersionId=2653222 | Unreal Engine style F1D + XL + SD1.5 + zit |
| game | game/velvet_realistic_fantasy_zit.safetensors | 0.7–0.9 (старт) | R3alisticF | https://civitai.com/models/599757?modelVersionId=2547883 | Velvet's Mythic Fantasy Styles / Flux + Pony + illustrious + ZiT + Anima + Krea2 |
| illustration | illustration/anime_collage_poster.safetensors | 0.7–0.9 (старт) | Anime Art Collage Poster | https://civitai.com/models/2313914?modelVersionId=2603316 | ZImage-Anime-Collage-Poster-Style-LoRA |
| illustration | illustration/art_nouveau.safetensors | 0.7–0.9 (старт) | ArsMJStyle, art nouveau | https://civitai.com/models/562604?modelVersionId=2594229 | Art Nouveau |
| illustration | illustration/classic_painting.safetensors | 0.7–0.9 (старт) | null | https://huggingface.co/renderartist/Classic-Painting-Z-Image-Turbo-LoRA |  |
| illustration | illustration/comics_factory_opus_vib.safetensors | 0.7–0.9 (старт) | Bradhamel art style | https://civitai.com/models/1285927?modelVersionId=3017301 | Comics Factory / Tome 1 |
| illustration | illustration/hyperdetailed_colored_pencil.safetensors | 0.85 (ill_pencil) | ArsMJStyle, Colored pencil hyperdetailed realism | https://civitai.com/models/1155749?modelVersionId=2508741 | Hyperdetailed Colored Pencil |
| illustration | illustration/illustration_opus_x.safetensors | 0.7–0.9 (старт) | koumibouke art style | https://civitai.com/models/858800?modelVersionId=2793131 | Illustration / Tome 1 |
| illustration | illustration/impressionism.safetensors | 0.8 (ill_impression) | ArsMJStyle, Impressionism | https://civitai.com/models/545264?modelVersionId=2587574 | Impressionism |
| illustration | illustration/industrial_blueprint_sheet.safetensors | 0.8 (ill_blueprint) | Industrial design, reference sheet, multiple views, | https://civitai.com/models/264505?modelVersionId=2502961 | blueprint data sheet slider - leco train |
| illustration | illustration/redmond_analog.safetensors | 0.7–0.9 (старт) | AnalogRedmAF, ANALOG | https://huggingface.co/artificialguybr/ANALOG-REDMOND-ZIMAGETURBO | This LoRA specializes in generating authentic analog photography with that class |
| illustration | illustration/redmond_doodle.safetensors | 0.7–0.9 (старт) | Doodle, DoodleRedm | https://huggingface.co/artificialguybr/Doodle-Redmond-ZIMAGE | This LoRA was trained on Doodle Style images. It generates high-quality doodle s |
| illustration | illustration/redmond_filmstill.safetensors | 0.7 (ill_filmstill) | CINEMATIC, FILM STILL | https://huggingface.co/artificialguybr/CINEMATIC-FILMSTILL-REDMOND-ZIMAGE | This LoRA was trained on Film Still Cinematic style images. It generates high-qu |
| illustration | illustration/redmond_logo.safetensors | 0.7–0.9 (старт) | Logo, logoredmaf | https://huggingface.co/artificialguybr/LOGO-REDMOND-ZIMAGETURBO | This LoRA adapter has been trained specifically for generating logo style artwor |
| illustration | illustration/redmond_poster.safetensors | 0.85 (ill_poster) | Poster | https://huggingface.co/artificialguybr/POSTER-REDMOND-ZIMAGE | This LoRA was trained on Poster style images. It generates high-quality poster c |
| illustration | illustration/redmond_stickers.safetensors | 0.7–0.9 (старт) | Stickers, Sticker | https://huggingface.co/artificialguybr/STICKERS-REDMOND-ZIMAGETURBO |  |
| illustration | illustration/tarot.safetensors | 0.7–0.9 (старт) | trtcrd | https://huggingface.co/multimodalart/tarot-z-image-lora |  |
| illustration | illustration/watercolor_opus_vii.safetensors | 0.8 (ill_watercolor) | VarcoterolV7 art style | https://civitai.com/models/749060?modelVersionId=2796296 | Watercolor painting |
| illustration | illustration/yarn_art.safetensors | 0.7–0.9 (старт) | — | https://huggingface.co/linoyts/yarn-art-style |  |
| illustration | illustration/zen_ink_wash_sumi_e.safetensors | 0.85 (ill_ink) | ArsMJStyle, Zen Ink Wash Sumi-e | https://civitai.com/models/647926?modelVersionId=2600027 | Zen Ink Wash Sumi-e |
| realism | realism/2000s_analog_core_zit_v1.safetensors | 0.65 (photo_film) | — | https://civitai.com/models/1134895?modelVersionId=2456725 | 2000s Analog Core |
| realism | realism/35mm_photo_zit_v0.2.safetensors | 0.35 (photo_night_flash) | — | https://civitai.com/models/660731?modelVersionId=2466153 | 35mm Photo - Flux/Z-Turbo |
| realism | realism/aesthetic_amateur_photo.safetensors | 0.6 (photo_flash_amateur) | null | https://huggingface.co/thutes-gbr25/aesthetic_amateur_photo |  |
| realism | realism/amateur_photography_zit_v1.safetensors | 0.7 (photo_night_flash), 0.45 (photo_flash_amateur) | A photo taken by the photographer Deedeemegadoodo, raw, unedited | https://civitai.com/models/652699?modelVersionId=2524532 | Amateur Photography |
| realism | realism/dejpeg_detailed.safetensors | 0.4 (photo_day), 0.25 (photo_editorial), 0.35 (photo_clean), 0.45 (photo_dejpeg), 0.3 (photo_analog) | null | https://huggingface.co/wcde/Z-Image-Turbo-DeJPEG-Lora |  |
| realism | realism/dejpeg_lite.safetensors | 0.7–0.9 (старт) | null | https://huggingface.co/wcde/Z-Image-Turbo-DeJPEG-Lora |  |
| realism | realism/dejpeg_strong.safetensors | 0.7–0.9 (старт) | null | https://huggingface.co/wcde/Z-Image-Turbo-DeJPEG-Lora |  |
| realism | realism/detailed_perfection_zit_v1.1.safetensors | 0.7–0.9 (старт) | ultra detailed, cinematic, detailed photorealistic cinematic style | https://civitai.com/models/411088?modelVersionId=2577477 | Detailed Perfection style (Hands + Feet + Face + Body + All in one) XL + F1D + S |
| realism | realism/grainscape_ultrareal.safetensors | 0.15 (photo_day) | — | https://huggingface.co/Danrisi/GrainScape_UltraReal_ZImage |  |
| realism | realism/hands_zit_v2.1.safetensors | 0.7–0.9 (старт) | cinematic realistic style, detailed, hand | https://civitai.com/models/200255?modelVersionId=2534692 | Hands XL + SD 1.5 + F1D + Pony + Illustrious + zit + ZIB |
| realism | realism/historic_color.safetensors | 0.7–0.9 (старт) | HST photo | https://huggingface.co/AlekseyCalvin/HistoricColor_Z-image-Turbo-LoRA |  |
| realism | realism/lenovo_ultrareal_zit_v1.safetensors | 0.7–0.9 (старт) | l3n0v0 | https://civitai.com/models/1662740?modelVersionId=2452071 | Lenovo UltraReal |
| realism | realism/professional_photographer_zit_v1.safetensors | 0.45 (photo_editorial) | Jason_K | https://civitai.com/models/2222143?modelVersionId=2501671 | Trained on Replicate using: |
| realism | realism/realistic_snapshot_zit_v5.safetensors | 0.7–0.9 (старт) | — | https://civitai.com/models/2268008?modelVersionId=2617751 | Realistic Snapshot (Z-Image-Turbo + Krea 2) |
| realism | realism/reversal_film_gravure_v2.safetensors | 0.5 (по автору LoRA) | Reversal Film Gravure, analog film photography, Reversal Film Gravure, | https://huggingface.co/AIImageStudio/ReversalFilmGravure_z_Image_turbo_v2.0 | This LoRA is designed to generate portraits in the style of reversal film gravur |
| realism | realism/skin_texture_zturbo_v4.5.safetensors | 0.25 (photo_day), 0.35 (photo_editorial), 0.3 (photo_flash_amateur), 0.3 (photo_analog) | incredibly lifelike, cinematic, detailed | https://civitai.com/models/580857?modelVersionId=2674760 | Realistic Skin Texture style (Detailed Skin) XL + SD1.5 + F1D + Pony + Illu + ZI |
| realism | realism/suayptalha_realism.safetensors | 0.7–0.9 (старт) | Realism | https://huggingface.co/suayptalha/Z-Image-Turbo-Realism-LoRA |  |
| realism | realism/sunbleached_photograph.safetensors | 0.35 (photo_film) | Act1vate! | https://huggingface.co/Quorlen/z_image_turbo_Sunbleached_Protograph_Style_Lora |  |
| utility | utility/aesthetic_quality_zit_v3.2.safetensors | 0.7–0.9 (старт) | zoenyx | https://civitai.com/models/929497?modelVersionId=2622701 | Aesthetic Quality Modifiers - Masterpiece |
| utility | utility/pnte_negative_lora.safetensors | 0.7–0.9 (старт) | null | https://huggingface.co/DoctorDiffusion/Z-Image-Turbo-PNTE-Negative-LoRA | This LoRA is designed to be applied at **negative strength values** with diffusi |

Файлы в корне `models/loras/` (ранние копии с Civitai, дубли таблицы выше): `lenovo_z.safetensors` (Civitai модель 1662740, версия 2452071, триггер `l3n0v0`, https://civitai.com/models/1662740/lenovo-ultrareal — основная для day/neon), `snapshot_v35_photoreal` (Realistic Snapshot v3.5, версия 2600004), `snapshot_v5_reallife` и `RealisticSnapshot-Zimage-Turbov5` (v5 Real Life, версия 2617751, sha256 182d7f92…e556, рекомендованный вес 0.6–0.7, https://civitai.com/models/2268008/realistic-snapshot-z-image-turbo), `zit_detailed_perfection_v1.1`, `zit_skin_texture_v4.5`, `zit_realistic_skin_face`, `zit_lenovo_ultrareal`.

## 5. Промпты

Правило: естественный язык, 80–250 слов: субъект → поза → место → свет → камера/телефон → дефекты. Помогает: `on-camera flash`, `slightly overexposed`, `wide-angle front camera distortion`, `JPEG compression`, `amateur cellphone quality`. Вредит: `sensor noise / high ISO / grain` (превращается в точки на коже после апскейла), `8k, masterpiece` (глянец). Негатив при CFG 1 не работает, формулировать позитивом («matte skin»).

1. Неон-кадр (`files/prompts/girl_clean.txt`, пресет neon, сид 101): девушка с двухцветными волосами при свете монитора, «amateur cellphone quality, heavy HDR glow, blown-out highlight from the lamp, deeply crushed shadows». Версия без слова noise + зерно после финала = лучший результат (v6).
2. Промпт лица для FaceDetailer (`girl_face.txt`): «close-up of a young woman's face, ..., natural matte skin with fine visible pores, even clean complexion, soft purple and blue light from a computer screen on her face, realistic photo». Свой короткий промпт лица вместо общего даёт чище глаза и кожу.
3. Дневной пресет `photo_day`: «head and shoulders portrait of a young woman in a linen shirt on a sunlit city street, full head visible, looking at camera, natural skin texture, visible pores, slight smile, shallow depth of field, 50mm lens, soft afternoon light, realistic colors, photographic» + dejpeg 0.4 / skin 0.25 / grainscape 0.15.
4. Ночная вспышка `photo_night_flash`: «amateur flash photo at night, head and shoulders ..., harsh direct flash, dark background with neon bokeh, candid party snapshot, realistic skin» + amateur_photography 0.7 / 35mm_photo 0.35, зерно 0.14.
5. Банки промптов по категориям: `files/prompts/bank/*.txt` (realism, anime_zit, anime_anima, anime_nova, cartoon, game, illustration, negative) и поля `prompt` в `files/bank.json`.
6. Негатив из воркфлоу автора (`instagirl_neg.txt`, китайский + английский: «色调艳丽，过曝，…, censored, sunburnt skin»), при CFG 1 не действует, нужен только для Base.

## 6. Правила вкуса и решения автора

- Только GGUF Q8. Не качать модели без явного «да» автора; лицензию новой модели смотреть до установки (Z-Image и MOSS-Image: Apache 2.0; Qwen-Image 2.1: нет коммерческого применения; FLUX 3 Klein: до $5M выручки; Fibo 2.0: CC BY-NC).
- Не убивать процесс при первом росте свопа (автор просил «не обрубай так жёстко»); не закрывать браузер и другие сессии ради генерации; локальную LLM выгружать на время генерации и возвращать.
- Живое фото, а не «глянец»: поры, неровный свет, зерно после апскейла, никакого «воска». Текстуру кожи добавлять до апскейла.
- Детали после SeedVR2 плитками (tile-refine) не делать: полируют кожу до воска.
- Руки: если у модели кривые пальцы, отбирать из 4–6 вариантов, а не перерисовывать область (`fix_region.py` на руках плох).
- Выбор сида отдельно от доводки: сначала дешёвые базы, потом доводка только выбранной.
- Один персонаж на много кадров: PuLID/InstantID с Z-Image не работают; путь только свой LoRA (ai-toolkit, облако 1–2 ч), не делалось.

## 7. Файлы в files/

- `CLAUDE-comfyui.md`, `INSTRUCTION.md`, `realism-research.md`: рабочие заметки автора; `LORAS.md`, `lora_index.json`, `civitai_meta.json`: каталог LoRA (триггеры, ссылки, sha256).
- `bank.json`: 42 пресета стилей. `prompts/`: промпты банка, неон-кадр, негатив.
- `workflows/`: воркфлоу автора (ZIT, ZIT-Face Detailer, Z-Image Batch, Florence2/Qwen3VL для описания картинок) и официальные шаблоны Z-Image Turbo/Base, Anima.
- `scripts/`: `run_best.py`, `run_zit.py`, `run_style.py`, `run_clown.py`, `fix_region.py`, `lab/` (phase1–3b, sheet), `bank/` (проверка/индекс/скачивание LoRA). Скрипты рассчитаны на `~/comfyui` и API на 127.0.0.1:8188.
- `_sources.json`: откуда что скопировано. Не копировались: код кастомных нод, модели, студия `studio/`.

## 8. Ссылки

- Воркфлоу-основа: https://youtu.be/XoJPC1QK-IQ , https://github.com/Smyshnikof/ComfyUI
- Realistic Snapshot: https://civitai.com/models/2268008/realistic-snapshot-z-image-turbo ; Lenovo UltraReal: https://civitai.com/models/1662740/lenovo-ultrareal ; FameGrid: https://civitai.com/models/2088956 ; Low impact realism: https://civitai.com/models/2283998
- Сэмплеры/настройки Z-Image: https://zimage.run/blog/zi-174-z-image-sampler-scheduler-en-20260801 , https://github.com/capitan01R/ComfyUI-ZImageTurbo-FlowSampler , https://comfyui-wiki.com
- Обучение своей LoRA: https://github.com/ostris/ai-toolkit
- Зеркала LoRA: https://civarchive.com (страница модели содержит публичные HF-зеркала), HF-поиск `filter=base_model:adapter:Tongyi-MAI/Z-Image-Turbo`
- MOSS-Image на Mac (не проверялся автором): https://github.com/Bambushu/moss-image-mac-seedhunt , https://huggingface.co/Comfy-Org/MOSS-Image
