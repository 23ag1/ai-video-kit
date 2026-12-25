#!/usr/bin/env python3
"""Лучший пайплайн по итогам лаборатории (lab/, 15.10.2026):
  база ClownsharK res_2s + bong_tangent, 8 шагов, 1200x1600 (~2 Мп — родной размер Z-Image)
  → SeedVR2 3B Q8 до 1800x2400 (увеличивает без перерисовки — структура не ломается)
  → зерно FilmGrainFX.
Почему не вторая стадия целиком: на 24 ГБ она либо не влезает (res_2s), либо
перерисовывает сетку/ресницы/глаза. Плитки 0.3 дают чуть живее кожу, но в 5 раз дольше.

  python run_best.py --prompt-file prompts/girl_clean.txt --seed 101 --tag best_s101
"""
import argparse, os, shutil, sys
from run_clown import graph as clown_graph
from run_zit import ancestors
import run_clown


def build(a, prompt):
    a.sampler, a.scheduler, a.steps1, a.eta = "exponential/res_2s", "bong_tangent", 8, 0.5
    a.ksampler, a.stage1_only, a.usdu, a.grain = False, True, 0, 0
    g = clown_graph(a, prompt)  # только стадия 1: s1 → dec_s1 → save_s1
    g["dit"] = {"class_type": "SeedVR2LoadDiTModel", "inputs": {
        "model": "seedvr2_ema_3b-Q8_0.gguf", "device": "mps", "blocks_to_swap": 0,
        "swap_io_components": False, "offload_device": "none", "cache_model": False, "attention_mode": "sdpa"}}
    g["svae"] = {"class_type": "SeedVR2LoadVAEModel", "inputs": {
        "model": "ema_vae_fp16.safetensors", "device": "mps", "encode_tiled": True, "encode_tile_size": 1024,
        "encode_tile_overlap": 128, "decode_tiled": True, "decode_tile_size": 1024, "decode_tile_overlap": 128,
        "tile_debug": "false", "offload_device": "none", "cache_model": False}}
    g["svr"] = {"class_type": "SeedVR2VideoUpscaler", "inputs": {
        "image": ["dec_s1", 0], "dit": ["dit", 0], "vae": ["svae", 0], "seed": a.seed,
        "resolution": int(a.width * a.up), "max_resolution": 0, "batch_size": 1,
        "uniform_batch_size": False, "color_correction": "lab", "offload_device": "none"}}
    g["save_svr"] = {"class_type": "SaveImage", "inputs": {"images": ["svr", 0], "filename_prefix": f"{a.tag}/2_seedvr2"}}
    g["grain"] = {"class_type": "FilmGrainFX", "inputs": {
        "image": ["svr", 0], "grain_amount": a.grain_amount, "grain_size": 1.6, "grain_intensity": 0.55,
        "grain_density": 10.0, "grain_color": 0.3, "intensity_shadows": 1.0, "intensity_highlights": 0.6,
        "negative_noise_in_highlights": False, "preserve_original_color": True, "seed": a.seed}}
    g["save_grain"] = {"class_type": "SaveImage", "inputs": {"images": ["grain", 0], "filename_prefix": f"{a.tag}/3_final"}}
    if a.base_only:
        return ancestors(g, ["save_s1"])
    if a.from_image:
        # выбранная база вместо новой генерации: LoadImage читает из input/
        name = os.path.basename(a.from_image)
        shutil.copy2(a.from_image, os.path.expanduser(f"~/comfyui/input/{name}"))
        g["dec_s1"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        return ancestors(g, ["save_svr", "save_grain"])
    return ancestors(g, ["save_s1", "save_svr", "save_grain"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--seed", type=int, default=101)
    ap.add_argument("--tag", default="best")
    ap.add_argument("--lora", type=float, default=0.9)
    ap.add_argument("--width", type=int, default=1200)
    ap.add_argument("--height", type=int, default=1600)
    ap.add_argument("--up", type=float, default=1.5, help="во сколько раз увеличивает SeedVR2")
    ap.add_argument("--grain-amount", type=float, default=0.2)
    ap.add_argument("--lora2", help="вторая лора, напр. snapshot_v5_reallife.safetensors")
    ap.add_argument("--lora2-strength", type=float, default=0.6)
    ap.add_argument("--base-only", action="store_true", help="только база — для выбора сида")
    ap.add_argument("--from-image", help="готовая база: только SeedVR2 + зерно")
    ap.add_argument("--preset", choices=["neon", "day"],
                    help="neon — тёмные/неоновые сцены (лора lenovo 0.9, SeedVR2, зерно 0.20); "
                         "day — дневные (lenovo 0.5 + Snapshot v5 0.5, проход по коже, SeedVR2, зерно 0.06)")
    a = ap.parse_args()
    # поля, которые graph() читает, но здесь не используются
    a.scale, a.steps2, a.denoise2, a.eta2, a.sampler2, a.scheduler2, a.usdu_denoise = 1, 1, 0, 0, None, None, 0
    if a.preset == "neon":
        a.lora, a.lora2, a.grain_amount = 0.9, None, 0.2
    if a.preset == "day":
        # итог лаборатории 3: текстура кожи добавляется в родном размере ДО увеличения
        a.lora, a.lora2, a.lora2_strength = 0.5, "snapshot_v5_reallife.safetensors", 0.5
        if not a.from_image:
            a.base_only = True
            base = run_clown.submit(build(a, open(a.prompt_file).read().strip()))
            if not base or a.base_only and "--base-only" in sys.argv:
                return
            a.from_image = base[-1]
        os.environ["PROMPT"] = a.prompt_file
        sys.argv = ["phase3b", a.from_image, a.tag, "skin+svr+g06"]
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "lab"))
        import phase3b
        phase3b.main()
        return
    run_clown.submit(build(a, open(a.prompt_file).read().strip()))


if __name__ == "__main__":
    main()
