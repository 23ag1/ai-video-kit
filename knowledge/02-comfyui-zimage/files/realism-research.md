# Ресерч: фотореализм в ComfyUI на Mac (24 ГБ, MPS) — 15.10.2026

Источники: Civitai, Hugging Face, зеркала Reddit. Своих тестов нет, кроме раздела «проверено».

## Проверено на практике
- bf16 Z-Image + энкодер не влезают в 24 ГБ → GGUF Q8 (модель 6.9 ГБ + Qwen3-4B 4.1 ГБ).
- Лора через LoraLoaderModelOnly: у lenovo_z только ключи diffusion_model, а обычный
  LoraLoader держит энкодер (4.4 ГБ) в памяти до конца графа.
- VAE тайловый, иначе скачок памяти на декодировании.
- «Блёстки» на коже: «sensor noise» в промпте → Remacri перед refine делает из шума точки →
  FaceDetailer раздувает. Лечение: lanczos вместо Remacri перед refine + noise убрать из
  промпта + зерно FilmGrainFX после финала (версия v6 — лучшая).
- Батч на маке почти не ускоряет и ест ~+2.5 ГБ на картинку — очередь по одной лучше.
- lenovo_z грузится целиком (0 предупреждений «lora key not loaded»).

## Топ-5 что попробовать
1. Лора по рекомендации автора: вес 0.8–0.9, euler + sgm_uniform (у нас 1.0 / simple). 0 ГБ.
   https://civitai.com/models/1662740/lenovo-ultrareal
2. Сэмплер dpmpp_sde + ddim_uniform, 9 шагов; Detail Daemon (detail_amount ≤0.3–0.5). 0 ГБ.
   https://diffusiondoodles.substack.com/p/z-image-turbo-fast-and-functional
   https://github.com/Jonseed/ComfyUI-Detail-Daemon
3. Realistic Snapshot v5 (ZIT), 0.6–0.7; в паре с Lenovo обе ~0.5–0.6. Нужна загрузка.
   https://civitai.com/models/2268008/realistic-snapshot-z-image-turbo
4. Z-Image Base (CFG 4, работает негатив) → Turbo вторым проходом. ~7 ГБ Q8, в 4× медленнее.
5. Один персонаж на всех фото: своя лора на Z-Image Base / De-Turbo, учить в облаке
   (RunPod + ai-toolkit, 1–2 ч). PuLID/InstantID с Z-Image не работают.
   https://github.com/ostris/ai-toolkit

## Другие лоры
- FameGrid (Qwen / Krea 2 / ZIT), триггеры IGMODEL, rlskn, famegrid — https://civitai.com/models/2088956
- NiceGirls UltraReal (ZIT) ~0.6 в стеке; «Low impact realism» — https://civitai.com/models/2283998

## Другие модели (под 24 ГБ)
- Krea 2 (Q5 9.2 / Q8 13.6 ГБ) — нужен форк ComfyUI-GGUF от molbal, тянет в 3D, лицензия <$1M выручки.
- Flux.2 Klein 9B (Q8 10 ГБ) — мульти-референс, но некоммерческая лицензия (4B — Apache).
- Qwen Image 2512 (Q4 13 ГБ + 7B энкодер) — на грани и медленно, только ради FameGrid.

## Промпты для Z-Image Turbo
- Естественный язык, 80–250 слов: субъект → поза → место → свет → камера/телефон → дефекты.
- Помогает: «on-camera flash», «slightly overexposed», «wide-angle front camera distortion», «JPEG compression».
- Избегать: «sensor noise / high ISO / grain» (→ точки), «8k, masterpiece» (→ глянец).
- Негатив при CFG 1 игнорируется — формулировать позитивом («matte skin»).
- Расширитель промптов: шаблон pe.py из HF Space Z-Image-Turbo → через QwenVL или llama-swap.

## На Mac не работает
SageAttention, Triton, FlashAttention, fp8/nvfp4-ядра, NVIDIA VSR.
Работают: RES4LYF, Detail Daemon, KJNodes, GGUF, SeedVR2 (заявлен MPS).
