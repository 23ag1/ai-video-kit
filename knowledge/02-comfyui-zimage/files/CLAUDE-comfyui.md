# ComfyUI на Mac — реалистичные фото (Z-Image Turbo)

Клон ComfyUI 0.40, Apple Silicon 24 ГБ (доступно ~18 ГБ), MPS. venv `.venv` (uv, Python 3.12).
Цель: 1:1 воркфлоу Егора Смышникова «ZIT-Face Detailer» (youtu.be/XoJPC1QK-IQ) с правками под мак.

## Запуск
```
.venv/bin/python main.py --listen 127.0.0.1 --port 8188 --disable-smart-memory --cache-none
# ★ пресеты (итог lab/ 1–3). База везде ClownsharK res_2s+bong_tangent 8 шагов, ~2 Мп
#   day  — дневные: lenovo 0.5 + Snapshot v5 0.5 → проход по коже 0.2 → SeedVR2 x1.5 → зерно 0.06, ~10 мин
#   neon — тёмные/неон: lenovo 0.9 → SeedVR2 x1.5 → зерно 0.20, ~8 мин
.venv/bin/python run_best.py --preset day --prompt-file prompts/<промпт>.txt --seed 22 --tag x --width 1088 --height 1920
.venv/bin/python run_best.py --preset neon --prompt-file prompts/girl_clean.txt --seed 101 --tag y
# выбор сида: --base-only на 3–4 сидах, потом --from-image <база> (руки/детали так дешевле, чем перерисовка)
# пайплайн Смышникова с правками (v6), ~5 мин
.venv/bin/python run_zit.py --gguf --prompt-file prompts/girl_clean.txt \
  --negative-file prompts/instagirl_neg.txt --lora 1.0 --seed 101 --tag clean_s101 \
  --soft-pre-upscale --face-prompt prompts/girl_face.txt --face-denoise 0.5 \
  --face-sampler euler --face-steps 8 --final-upscale 2 --grain 0.25
.venv/bin/python organize.py   # раскладка на ~/Desktop/Проекты/art/lab/Z-Image девушка
```
run_zit.py без флагов-правок — пайплайн автора как есть. run_clown.py — статья Diffusion Doodles
(ClownsharK 10+12 + UltimateSD), на маке 38+20 мин и ломает структуру — оставлен для сравнения.

## Студия (без терминала)
Двойной клик по ~/Desktop/Студия.command → http://127.0.0.1:8190. Пресет → шаги (кожа/лицо/апскейл/зерно) → формат → промпт →
«Сгенерировать». Живой предпросмотр шагов (движок запускается с --preview-method latent2rgb, превью идут по websocket
под id студии — STUDIO_CLIENT_ID в run_clown.submit). Очередь по одной; история — studio/history.json.

## Файлы
| Файл | Зачем |
|---|---|
| run_zit.py | UI-воркфлоу → API через /object_info, правки под мак, сохранение всех стадий |
| studio/server.py | студия: очередь, пресеты с шагами, приём превью; запускает run_best.py и lab/phase3b.py |
| studio/web/ | страница студии (контракт экрана — в шапке index.html; проверена frontend-quality) |
| lab/picker.py | страница отбора кадров для любой папки PNG |
| run_best.py | лучший пайплайн (lab): база ClownsharK + SeedVR2 + зерно |
| run_clown.py | граф с нуля: ClownsharK/KSampler база, 2-я стадия, UltimateSD; `submit()` для всех |
| fix_region.py | перерисовка прямоугольника (MaskToSEGS+DetailerForEach); на руках/одежде работает плохо |
| lab/ | эксперименты: phase1.sh (6 баз), phase2.py (доводка), sheet.py (листы сравнения) |
| organize.py | папка на генерацию, шаги по порядку + полоска стадий |
| prompts/ | girl.txt (исходный), girl_clean.txt (без noise), girl_face.txt (для FaceDetailer) |
| user/default/workflows/ | воркфлоу автора (github.com/Smyshnikof/ComfyUI presets/apps) |
| .planning/realism-research.md | ресерч лор, моделей, сэмплеров, промптов |
| run_style.py | универсальный раннер стилей (ZIT/Anima/SDXL, LoRA, face, detail, grain, upscale) |
| styles/bank.json | 42 пресета стилей |
| bank/ | LoRA-банк: LORAS.md, lora_index.json, скрипты загрузки/проверки |
| docs/INSTRUCTION.md | полная инструкция по установке и работе |

## Банк стилей и LoRA (новое)
```
styles/bank.json          42 пресета: realism / anime / cartoon / game / illustration
run_style.py              универсальный раннер: --style | --model zimage|anima|sdxl, --lora, --face, --detail, --grain, --upscale
bank/LORAS.md             каталог 78 LoRA: путь, триггер, вес, источник
bank/lora_index.json      машинный индекс (repo, triggers, weight)
bank/check_loras.py       проверка обрезанных safetensors
bank/build_index.py       пересборка индекса из HF README
lab/bank_test.sh          прогон стилей: ./lab/bank_test.sh photo_day anime_tv
docs/INSTRUCTION.md       полная инструкция (запуск, модели, флаги, траблшутинг)
prompts/bank/*.txt        промпт-банки по категориям + negative.txt
workflows/library/        официальные шаблоны Z-Image / Anima + ZIT-Face Detailer
```
Модели: `models/diffusion_models/anima-turbo-v1.1.safetensors` + TE `qwen_3_06b_base` + VAE `qwen_image_vae`
(Anima: CLIPLoader type `stable_diffusion`, 8–12 шагов, CFG 1, `er_sde/simple`);
`models/checkpoints/novaAnimeXL_ilV190.safetensors` (SDXL, 28 шагов, CFG 5, `dpmpp_2m/karras`).
Detail Daemon установлен: `custom_nodes/ComfyUI-Detail-Daemon` (`--detail 0.12–0.2`).
ZIT: официальный граф — `ModelSamplingAuraFlow shift 3.0` + 8 шагов CFG 1; face detailer и Detail Daemon совместимы.

## Скачивание LoRA (Civitai gated)
Прямые ссылки Civitai отдают логин (307) без токена. Рабочий обход: CivArchive-страница содержит
`__NEXT_DATA__` → `files[].mirrors[]` с публичными HF-ссылками (`bank/download_civarchive.py`).
HF-поиск по базе: `filter=base_model:adapter:Tongyi-MAI/Z-Image-Turbo`. Для имён с `[]` — `curl --globoff`.
Все скачанные файлы проверять `bank/check_loras.py`.

## Ограничения
- Никаких bf16 весов в пайплайне: не влезают в 24 ГБ (было 36 ГБ процесса и 32 ГБ свопа).
- SageAttention/Triton/FlashAttention/fp8 — только NVIDIA; узел SageAttention скрипт удаляет.
- Негатив при CFG 1 игнорируется. Шум/зерно не писать в промпт — только FilmGrainFX в конце.
- RES4LYF на MPS: только через ClownsharK с `ClownOptions_ExtraOptions_Beta` (`default_dtype=float32`);
  его сэмплеры/расписания (res_2s_ode, bong_tangent) в обычном KSampler падают на float64.
- Вторая стадия целиком на ≥3 Мп с res_2s не влезает; на 4 Мп перерисовывает сетку/глаза. Доводка — плитки.
- SeedVR2 на маке: offload_device только "none"/"mps". Z-Image и SeedVR2 в одном графе не держать —
  phase3b режет цепочку на отдельные запуски (иначе своп до 20 ГБ).
- Детали после SeedVR2 (плитки) полируют кожу до воска; текстуру — только до увеличения.
- Тестов нет; проверка — глазами по сохранённым стадиям.

## Dev Notes
**Модели (models/):** unet/z-image-turbo-Q8_0.gguf (HF unsloth/Z-Image-Turbo-GGUF),
text_encoders/Qwen3-4B-Q8_0.gguf (HF unsloth/Qwen3-4B-GGUF), vae/ae.safetensors (Comfy-Org),
loras/lenovo_z.safetensors (Civitai 1662740, версия 2452071), upscale_models/4x_foolhardy_Remacri.pth,
ultralytics/bbox/face_yolov8m.pt, sams/sam_vit_b_01ec64.pth,
SEEDVR2/seedvr2_ema_3b-Q8_0.gguf (HF AInVFX/SeedVR2_comfyUI), SEEDVR2/ema_vae_fp16.safetensors (HF numz/SeedVR2_comfyUI), sha256 сверены. bf16-версии ещё лежат, можно удалить (~20 ГБ).

**Ноды:** ComfyUI-GGUF (UnetLoaderGGUF, CLIPLoaderGGUF), Impact Pack (FaceDetailer), CRT-Nodes
(FilmGrainFX; импорт частично падает из-за triton — нужные ноды есть), Comfyroll (CR Upscale Image), RES4LYF,
ComfyUI_UltimateSDUpscale (github ssitu, a5547db), ComfyUI-SeedVR2_VideoUpscaler.

**Как работает run_zit.py:**
- читает UI-JSON, раскладывает widgets_values по именам из /object_info, связи → [id, слот];
- `--gguf`: GGUF-загрузчики, тайловый VAE, LoraLoaderModelOnly (энкодер отпускается после промптов);
- `--soft-pre-upscale`: lanczos вместо Remacri перед refine (иначе «блёстки» на коже);
- `--face-*`: свой промпт/сила/сэмплер FaceDetailer; `--grain`: FilmGrainFX после финала;
- шлёт /prompt, ждёт /history, печатает пути. В zsh аргументы не хранить в одной переменной.
