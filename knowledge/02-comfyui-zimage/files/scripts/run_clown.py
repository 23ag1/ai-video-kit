#!/usr/bin/env python3
"""Двухстадийный ClownsharKSampler по статье Diffusion Doodles
(diffusiondoodles.substack.com/p/z-image-turbo-fast-and-functional):
DPM++2M / DDIM Uniform, 10 + 12 шагов, между стадиями латентный апскейл.

Из статьи точно: сэмплер, расписание, шаги, итог 1800x2400.
Угадано (у автора только на скриншотах): старт 1200x1600, сила 2-й стадии, eta.

  python run_clown.py --prompt-file prompts/girl_clean.txt --seed 101 --tag clown_s101
"""
import argparse, json, os, shutil, time, uuid
from run_zit import post, get, ancestors

CLOWN = {"sampler_name": "multistep/dpmpp_2m", "scheduler": "ddim_uniform", "cfg": 1.0,
         "steps_to_run": -1, "sampler_mode": "standard", "bongmath": True}


def _graph(a, prompt):
    g = {
        "unet": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "z-image-turbo-Q8_0.gguf"}},
        "clip": {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": "Qwen3-4B-Q8_0.gguf", "type": "lumina2"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
        "lora": {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["unet", 0], "lora_name": "lenovo_z.safetensors", "strength_model": a.lora}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": prompt}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": ""}},
        # RES4LYF по умолчанию считает сигмы и шум в float64 — MPS его не умеет
        "mps": {"class_type": "ClownOptions_ExtraOptions_Beta",
                "inputs": {"extra_options": "default_dtype=float32\nnoise_dtype=float32"}},
        "empty": {"class_type": "EmptySD3LatentImage", "inputs": {"width": a.width, "height": a.height, "batch_size": 1}},
        "s1": {"class_type": "ClownsharKSampler_Beta", "inputs": {**CLOWN,
            "model": ["lora", 0], "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["empty", 0],
            "steps": a.steps1, "denoise": 1.0, "eta": a.eta, "seed": a.seed,
            "sampler_name": a.sampler, "scheduler": a.scheduler,
            "options_group.options0": ["mps", 0]}},
        "up": {"class_type": "LatentUpscaleBy", "inputs": {"samples": ["s1", 0], "upscale_method": "bislerp", "scale_by": a.scale}},
        "s2": {"class_type": "ClownsharKSampler_Beta", "inputs": {**CLOWN,
            "model": ["lora", 0], "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["up", 0],
            "steps": a.steps2, "denoise": a.denoise2, "eta": a.eta2, "seed": a.seed + 1,
            "sampler_name": a.sampler2 or a.sampler, "scheduler": a.scheduler2 or a.scheduler,
            "options_group.options0": ["mps", 0]}},
    }
    if a.ksampler:
        # обычный KSampler вместо ClownsharK (для сравнения баз)
        g["s1"] = {"class_type": "KSampler", "inputs": {
            "model": ["lora", 0], "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["empty", 0],
            "seed": a.seed, "steps": a.steps1, "cfg": 1.0, "sampler_name": a.sampler,
            "scheduler": a.scheduler, "denoise": 1.0}}
    tiles = {"tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}
    outs = []
    for src, name in (("s1", "1_stage1"), ("s2", "2_stage2")):
        g[f"dec_{src}"] = {"class_type": "VAEDecodeTiled", "inputs": {"samples": [src, 0], "vae": ["vae", 0], **tiles}}
        g[f"save_{src}"] = {"class_type": "SaveImage", "inputs": {"images": [f"dec_{src}", 0], "filename_prefix": f"{a.tag}/{name}"}}
        outs.append(f"save_{src}")
    last = "dec_s2"
    if a.usdu:
        # UltimateSD: увеличить моделью и перерисовать плитками по ~1 Мп — родной размер Z-Image
        g["upm"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": "4x_foolhardy_Remacri.pth"}}
        g["usdu"] = {"class_type": "UltimateSDUpscale", "inputs": {
            "image": ["dec_s2", 0], "model": ["lora", 0], "positive": ["pos", 0], "negative": ["neg", 0],
            "vae": ["vae", 0], "upscale_model": ["upm", 0], "upscale_by": a.usdu, "seed": a.seed + 2,
            "steps": 8, "cfg": 1.0, "sampler_name": "dpmpp_2m", "scheduler": "ddim_uniform",
            "denoise": a.usdu_denoise, "mode_type": "Linear", "tile_width": 1024, "tile_height": 1024,
            "mask_blur": 16, "tile_padding": 64, "seam_fix_mode": "None", "seam_fix_denoise": 0.3,
            "seam_fix_width": 64, "seam_fix_mask_blur": 8, "seam_fix_padding": 16,
            "force_uniform_tiles": True, "tiled_decode": True, "batch_size": 1}}
        g["save_usdu"] = {"class_type": "SaveImage", "inputs": {"images": ["usdu", 0], "filename_prefix": f"{a.tag}/3_usdu"}}
        last = "usdu"
    if a.stage1_only:
        return ancestors(g, ["save_s1"])
    if a.grain:
        g["grain"] = {"class_type": "FilmGrainFX", "inputs": {
            "image": [last, 0], "grain_amount": a.grain, "grain_size": 1.6, "grain_intensity": 0.55,
            "grain_density": 10.0, "grain_color": 0.3, "intensity_shadows": 1.0, "intensity_highlights": 0.6,
            "negative_noise_in_highlights": False, "preserve_original_color": True, "seed": a.seed}}
        g["save_grain"] = {"class_type": "SaveImage", "inputs": {"images": ["grain", 0], "filename_prefix": f"{a.tag}/5_grain"}}
    return g


def graph(a, prompt):
    """Граф + вторая лора цепочкой после lenovo (все, кто брал модель из "lora", берут из "lora2")."""
    g = _graph(a, prompt)
    if getattr(a, "lora2", None) and "lora" in g:
        for v in g.values():
            for k, inp in v["inputs"].items():
                if inp == ["lora", 0]:
                    v["inputs"][k] = ["lora2", 0]
        g["lora2"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["lora", 0], "lora_name": a.lora2, "strength_model": a.lora2_strength}}
    return g


def submit(g):
    """Отправить граф в ComfyUI, дождаться и напечатать пути картинок."""
    # под id студии ComfyUI шлёт ей превью шагов (STUDIO_CLIENT_ID задаёт studio/server.py)
    cid = os.environ.get("STUDIO_CLIENT_ID") or str(uuid.uuid4())
    r = post("/prompt", {"prompt": g, "client_id": cid})
    if "error" in r:
        print("ОШИБКА:", json.dumps(r, ensure_ascii=False)[:2000]); raise SystemExit(1)
    pid, t0 = r["prompt_id"], time.time()
    print(f"в очереди {pid}", flush=True)
    paths = []
    while True:
        h = get(f"/history/{pid}")
        if pid in h:
            st = h[pid]["status"]
            print(f"готово за {time.time()-t0:.0f} с: {st.get('status_str')}")
            for m in st.get("messages", []):
                if m[0] == "execution_error":
                    print("ошибка:", json.dumps(m[1], ensure_ascii=False)[:1500])
            for o in h[pid]["outputs"].values():
                for im in o.get("images", []):
                    print(f"   ~/comfyui/output/{im['subfolder']}/{im['filename']}")
                    paths.append(os.path.expanduser(f"~/comfyui/output/{im['subfolder']}/{im['filename']}"))
            return paths
        time.sleep(5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--seed", type=int, default=101)
    ap.add_argument("--tag", default="clown")
    ap.add_argument("--lora", type=float, default=0.9)
    ap.add_argument("--width", type=int, default=1200)
    ap.add_argument("--height", type=int, default=1600)
    ap.add_argument("--scale", type=float, default=1.5)
    ap.add_argument("--steps1", type=int, default=10)
    ap.add_argument("--steps2", type=int, default=12)
    ap.add_argument("--denoise2", type=float, default=0.45)
    ap.add_argument("--eta", type=float, default=0.5)
    ap.add_argument("--grain", type=float, default=0.25)
    ap.add_argument("--usdu", type=float, default=0, help="UltimateSD апскейл, напр. 1.5 (0 — без него)")
    ap.add_argument("--usdu-denoise", type=float, default=0.3)
    ap.add_argument("--sampler", default="multistep/dpmpp_2m")
    ap.add_argument("--scheduler", default="ddim_uniform")
    ap.add_argument("--sampler2", help="сэмплер 2-й стадии (по умолчанию как у 1-й)")
    ap.add_argument("--scheduler2")
    ap.add_argument("--eta2", type=float, default=0.0, help="0 — 2-я стадия без нового шума, уточняет, а не перерисовывает")
    ap.add_argument("--ksampler", action="store_true", help="база на обычном KSampler (имена сэмплеров ComfyUI)")
    ap.add_argument("--stage1-only", action="store_true")
    ap.add_argument("--from-image", help="пропустить стадии 1-2: взять готовую картинку и сделать только UltimateSD")
    a = ap.parse_args()

    g = graph(a, open(a.prompt_file).read().strip())
    if a.from_image:
        # готовая стадия 2 вместо пересчёта: LoadImage читает из input/
        name = os.path.basename(a.from_image)
        shutil.copy2(a.from_image, os.path.expanduser(f"~/comfyui/input/{name}"))
        g["dec_s2"] = {"class_type": "LoadImage", "inputs": {"image": name}}
        g = ancestors(g, [k for k in g if k in ("save_usdu", "save_grain")])
    submit(g)


if __name__ == "__main__":
    main()
