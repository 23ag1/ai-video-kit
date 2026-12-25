# ComfyUI: реализм + банк стилей (Z-Image / Anima / SDXL)

Mac Apple Silicon, 24 ГБ всего, **доступно реально ~18 ГБ** (остальное — система и приложения). Перед тяжёлыми генерациями закрывайте лишние приложения; следить: `ComfyUI API /system_stats` → `ram_free`. ComfyUI 0.40 в `~/comfyui`, venv `.venv` (Python 3.12).
Всё локально, без API. Основная модель — **Z-Image Turbo** (GGUF Q8), плюс **Anima Turbo** (аниме) и **Nova Anime XL** (SDXL-чекпоинт).

## 1. Запуск и остановка

```bash
cd ~/comfyui
# запуск (превью шагов в студии)
nohup .venv/bin/python main.py --listen 127.0.0.1 --port 8188 \
  --disable-smart-memory --cache-none --preview-method latent2rgb > /tmp/comfy.log 2>&1 &
# проверить
curl -s http://127.0.0.1:8188/system_stats | head -c 200
# остановить
kill $(pgrep -f "main.py --listen 127.0.0.1 --port 8188")
```

Студия без терминала: http://127.0.0.1:8190 (если не запущена: `.venv/bin/python studio/server.py`).
Перед тяжёлой генерацией выгрузить LLM: `launchctl bootout gui/$(id -u)/com.a1.llama-swap`.

## 2. Модели и папки

| Что | Файл |
|---|---|
| Z-Image Turbo (unet, GGUF Q8) | `models/unet/z-image-turbo-Q8_0.gguf` |
| Z-Image BASE (макс. реализм, медленно) | `models/unet/z-image-Q8_0.gguf` |
| Z-Image TE | `models/text_encoders/Qwen3-4B-Q8_0.gguf` |
| Z-Image VAE | `models/vae/ae.safetensors` |
| Anima Turbo 1.1 | `models/diffusion_models/anima-turbo-v1.1.safetensors` |
| Anima TE | `models/text_encoders/qwen_3_06b_base.safetensors` |
| Anima VAE (Qwen-Image) | `models/vae/qwen_image_vae.safetensors` |
| Nova Anime XL IL v19 (SDXL) | `models/checkpoints/novaAnimeXL_ilV190.safetensors` |
| Face/hand детекторы | `models/ultralytics/bbox/face_yolov8m.pt`, `hand_yolov8s.pt` |
| SAM | `models/sams/sam_vit_b_01ec64.pth` |
| Апскейлеры | `models/upscale_models/4x_ultrasharp.pth`, `4x_nmkd_*`, `4x_foolhardy_Remacri.pth` |
| SeedVR2 | `models/SEEDVR2/seedvr2_ema_3b-Q8_0.gguf` + `ema_vae_fp16.safetensors` |

LoRA: `models/loras/<категория>/<имя>.safetensors` — 78 шт. Каталог с триггерами: **`bank/LORAS.md`**.
Проверка целостности: `python bank/check_loras.py` (обрезанные файлы ломают загрузку).

## 3. Быстрый старт: `run_style.py`

```bash
# по готовому пресету (42 стиля в styles/bank.json)
.venv/bin/python run_style.py --style photo_day --seed 42 --tag my/photo

# свой промпт + LoRA (путь без .safetensors, вес через :)
.venv/bin/python run_style.py --model zimage \
  --lora realism/lenovo_ultrareal_zit_v1:0.5 --lora realism/skin_texture_zturbo_v4.5:0.35 \
  --prompt "head and shoulders portrait ..., natural skin texture" \
  --size 1152x1536 --seed 7 --face --detail 0.12 --grain 0.05 --tag my/custom

# аниме на Anima (10 шагов, CFG 1, теги Danbooru)
.venv/bin/python run_style.py --model anima --style anima_tag --seed 42 --tag my/anima

# аниме на SDXL-чекпоинте Nova
.venv/bin/python run_style.py --model sdxl --ckpt novaAnimeXL_ilV190.safetensors \
  --prompt "masterpiece, best quality, 1girl, solo, ..." --size 832x1216 --steps 28 --cfg 5 \
  --seed 42 --tag my/nova
```

Полезные флаги: `--face` (FaceDetailer), `--face-denoise 0.35`, `--detail 0.1–0.2` (Detail Daemon),
`--grain 0.05–0.2` (FilmGrainFX), `--upscale 0.5` (4x-модель → 2x), `--hires 1.5` (SDXL),
`--clown` (RES4LYF res_2s/bong_tangent, медленно), `--sampler`, `--scheduler`, `--steps`, `--cfg`, `--shift`.

## 4. Настройки по моделям

| | Z-Image Turbo | Z-Image Base | Anima Turbo | SDXL (Nova) |
|---|---|---|---|---|
| steps | 8 | 24–30 | 8–12 | 28 |
| CFG | 1.0 | 3.5–4.0 | 1.0 | 5.0 |
| sampler | `res_multistep` | `res_multistep` | `er_sde` (или `euler`) | `dpmpp_2m` |
| scheduler | `simple` | `simple` | `simple` | `karras` |
| shift | `ModelSamplingAuraFlow 3.0` | 3.0 | нет | нет |
| негатив | игнорируется (CFG 1) | работает | работает | работает |
| промпт | нат. язык + теги качества | нат. язык + негатив | Danbooru-теги, `masterpiece, best quality, score_7, safe,` | SDXL-теги |
| латент | `EmptySD3LatentImage` | `EmptySD3LatentImage` | `EmptyLatentImage` | `EmptyLatentImage` |

Z-Image Base (не Turbo): 24–50 шагов, CFG 3.5–5, негатив работает. 1152×1536/30 шагов ≈ 30 мин на MPS; 1024×1024/24 шага ≈ 7 мин (проверено, лежит в output/bank/base_preset_00001_.png); при свободной памяти < 12 ГБ (свободная RAM в момент старта): не запускать Base, брать Turbo. Качество кожи/асимметрии лучше Turbo.
Anima: `CLIPLoader` тип **`stable_diffusion`** (так в официальном шаблоне), VAE — Qwen-Image.
Официальные графы: `workflows/library/image_z_image_turbo.json`, `image_anima_base_v1.json`.

## 5. Банк стилей (`styles/bank.json`)

42 пресета: `photo_day`, `photo_night_flash`, `photo_film`, `photo_editorial`, `photo_flash_amateur`, `photo_clean`, `photo_dejpeg`, `photo_analog`, `photo_base`,
`anime_tv`, `anime_25d`, `anime_retro`, `anime_ghibli`, `anime_dark`, `anime_redmond`, `anime_stranger`,
`anima_tag`, `nova_anime`, `toon_disney`, `toon_pixar`, `toon_flat`, `toon_comic`, `toon_saturday`, `toon_anime_shot`,
`toon_clay`, `toon_render3d`, `toon_cute`, `game_cg`, `game_concept`, `game_arcane`, `game_samurai`, `game_sheet`,
`game_iso`, `game_pixel`, `game_ue5`, `ill_ink`, `ill_pencil`, `ill_watercolor`, `ill_impression`, `ill_blueprint`,
`ill_poster`, `ill_filmstill`.

Тестовые листы: `output/bank/contact1.jpg`, `contact2.jpg`. Полный прогон: `./lab/bank_test.sh`
(или `./lab/bank_test.sh photo_day anime_tv toon_clay`).

Промпт-банки: `prompts/bank/{realism,anime_zit,anime_anima,anime_nova,cartoon,game,illustration,negative}.txt`.

## 6. Реализм: что реально работает

1. База 1152×1536 (или 1200×1600), 8 шагов, CFG 1, `res_multistep/simple`.
2. 2–3 LoRA: фактура кожи + снапшот/плёночность, суммарно 1.0–1.3. Больше — пластик.
3. **FaceDetailer** (`--face`, denoise 0.3–0.4) — глаза/ресницы/губы.
4. **Detail Daemon** (`--detail 0.12–0.2`) — микротекстуры, почти без роста времени.
5. **FilmGrainFX** 0.05–0.15 в конце — убивает «воск».
6. Апскейл: 4x-модель ×0.5 (2x) или SeedVR2 x1.5 через `run_best.py`; текстуру добавлять **до** апскейла.
7. Композиция: писать `head and shoulders`, `full head visible` — иначе ZIT режет макушку.

Итог A/B-тестов (11 комбинаций, один сид): лучшая фактура — `dejpeg_detailed 0.4 + skin_texture 0.25 + grainscape 0.15`;
editorial — `professional_photographer 0.45 + dejpeg 0.25 + skin_texture 0.35`; плёнка — `reversal_film 0.4 + dejpeg 0.3 + skin 0.3`.
`lenovo 0.9` даёт пластик; 3+ LoRA с суммой >1.3 — тоже. Листы: `output/bank/contact_ab.jpg`, `contact_ab2.jpg`.

Готовый тяжёлый пайплайн: `run_best.py --preset day|neon` (ClownsharK + SeedVR2 + зерно, 8–10 мин).
Студия: http://127.0.0.1:8190.

## 7. Скачивание LoRA (важно)

- Civitai API отдаёт метаданные с браузерным User-Agent, но файлы чаще всего **gated** (`307` → логин). Токена нет.
- Обход: страница `https://civarchive.com/models/<modelId>?modelVersionId=<versionId>` содержит `__NEXT_DATA__`
  с `props.pageProps.model.version.files[].mirrors[]` — публичные HF-зеркала. Скрипт: `bank/download_civarchive.py`.
- Прямые HF-загрузки: `bank/download_hf.py`, `bank/retry_redmond.py` (для имён с `[]` нужен `curl --globoff`).
- Проверять файлы `bank/check_loras.py`; битые `.part`/HTML удалять.
- Метаданные/триггеры: `python bank/build_index.py` → `bank/lora_index.json` + `bank/LORAS.md`.

## 8. Траблшутинг

| Симптом | Причина / решение |
|---|---|
| `value_not_in_list: lora_name` | в графе имя без `.safetensors`; `run_style.py` уже добавляет |
| `incomplete metadata, file not fully covered` | обрезанная LoRA → `python bank/check_loras.py`, удалить/перекачать |
| OOM / своп | закрыть LLM, генерировать по одной, не держать ZIT и SeedVR2 в одном графе |
| RES4LYF float64 на MPS | только `ClownOptions_ExtraOptions_Beta` с `default_dtype=float32` |
| FaceDetailer не находит лицо | `bbox/face_yolov8m.pt` в `models/ultralytics/bbox`, порог 0.5 |
| Медленно | 1152×1536 ≈ 80–170 с; FaceDetailer +40–80 с; Detail Daemon +8 с |
| ComfyUI не видит новые модели | перезапустить сервер (списки кэшируются при старте) |

## 9. Ограничения

- Z-Image Turbo при CFG 1 не понимает негатив — не тратить на него время.
- Anima не умеет реализм (так задумано), слабый текст/высокое разрешение.
- Civitai-загрузки без токена — только через зеркала; часть LoRA недоступна (`NO_MIRROR`).
- SDXL-банк LoRA не собран (только чекпоинт Nova); ZIT-банк — основной.
