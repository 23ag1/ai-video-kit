#!/usr/bin/env python3
"""Universal style runner for the LoRA bank.

  python run_style.py --style anime_night --prompt "..." --seed 42 --tag test
  python run_style.py --model zimage --lora anime/zimage_anime_01:0.85 --prompt "..." --size 896x1152
  python run_style.py --model sdxl --ckpt novaAnimeXL_ilV190.safetensors --prompt "..." --face --grain 0.08

Z-Image Turbo: GGUF Q8 + Qwen3-4B Q8, official 8-step res_multistep/simple, CFG 1.
LoRA paths are relative to models/loras, without .safetensors.
"""
import argparse, json, os, sys, time, urllib.request, uuid

ROOT = os.path.dirname(os.path.abspath(__file__))
API = os.environ.get("COMFY_API", "http://127.0.0.1:8188")
ZIT_UNET = "z-image-turbo-Q8_0.gguf"
ZIT_CLIP = "Qwen3-4B-Q8_0.gguf"
ZIT_VAE = "ae.safetensors"

def post(path, data):
    import urllib.error
    req = urllib.request.Request(API + path, json.dumps(data).encode(), {"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        print("API ERROR", e.code, e.read().decode("utf-8", "ignore")[:4000]); raise

def get(path):
    return json.load(urllib.request.urlopen(API + path, timeout=60))

def lora_path(name):
    name = name.strip()
    if name.endswith(".safetensors"): name = name[:-12]
    rel = name + ".safetensors"
    p = os.path.join(ROOT, "models/loras", rel)
    if os.path.exists(p):
        return rel
    for base, _, files in os.walk(os.path.join(ROOT, "models/loras")):
        for f in files:
            if f == os.path.basename(name) + ".safetensors":
                return os.path.relpath(os.path.join(base, f), os.path.join(ROOT, "models/loras"))
    raise SystemExit(f"LoRA not found: {name}")

def chain_loras(g, model_src, loras):
    src = model_src
    for i, (name, strength) in enumerate(loras):
        key = f"lora{i}"
        g[key] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": src, "lora_name": lora_path(name), "strength_model": float(strength)}}
        src = [key, 0]
    return src

def zit_graph(a, prompt, negative):
    loras = [x for x in a.lora]
    g = {
        "unet": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": a.unet}},
        "clip": {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": ZIT_CLIP, "type": "lumina2"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": ZIT_VAE}},
    }
    model = chain_loras(g, ["unet", 0], loras)
    g["shift"] = {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": model, "shift": a.shift}}
    g["pos"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": prompt}}
    g["neg"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": negative}}
    g["latent"] = {"class_type": "EmptySD3LatentImage", "inputs": {"width": a.width, "height": a.height, "batch_size": 1}}
    if a.clown:
        g["opt"] = {"class_type": "ClownOptions_ExtraOptions_Beta", "inputs": {"extra_options": "default_dtype=float32\nnoise_dtype=float32"}}
        g["sampler"] = {"class_type": "ClownsharKSampler_Beta", "inputs": {
            "eta": 0.5, "sampler_name": a.sampler or "res_2s", "scheduler": a.scheduler or "bong_tangent",
            "steps": a.steps, "steps_to_run": -1, "denoise": 1.0, "cfg": 1.0, "seed": a.seed,
            "sampler_mode": "standard", "bongmath": True, "model": ["shift", 0],
            "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["latent", 0],
            "options_group.options0": ["opt", 0]}}
    elif a.detail:
        g["ksamsel"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": a.sampler or "res_multistep"}}
        g["detail"] = {"class_type": "DetailDaemonSamplerNode", "inputs": {
            "sampler": ["ksamsel", 0], "detail_amount": a.detail, "start": 0.2, "end": 0.8,
            "bias": 0.5, "exponent": 1.0, "start_offset": 0.0, "end_offset": 0.0,
            "fade": 0.0, "smooth": True, "cfg_scale_override": 0.0}}
        g["noise"] = {"class_type": "RandomNoise", "inputs": {"noise_seed": a.seed}}
        if a.cfg <= 1.01:
            g["guider"] = {"class_type": "BasicGuider", "inputs": {"model": ["shift", 0], "conditioning": ["pos", 0]}}
        else:
            g["guider"] = {"class_type": "CFGGuider", "inputs": {"model": ["shift", 0], "positive": ["pos", 0],
                                                                 "negative": ["neg", 0], "cfg": a.cfg}}
        g["sigmas"] = {"class_type": "BasicScheduler", "inputs": {
            "model": ["shift", 0], "scheduler": a.scheduler or "simple", "steps": a.steps, "denoise": 1.0}}
        g["sampler"] = {"class_type": "SamplerCustomAdvanced", "inputs": {
            "noise": ["noise", 0], "guider": ["guider", 0], "sampler": ["detail", 0],
            "sigmas": ["sigmas", 0], "latent_image": ["latent", 0]}}
    else:
        g["sampler"] = {"class_type": "KSampler", "inputs": {
            "model": ["shift", 0], "positive": ["pos", 0], "negative": ["neg", 0],
            "latent_image": ["latent", 0], "seed": a.seed, "steps": a.steps, "cfg": a.cfg,
            "sampler_name": a.sampler or "res_multistep", "scheduler": a.scheduler or "simple",
            "denoise": 1.0}}
    g["dec"] = {"class_type": "VAEDecodeTiled", "inputs": {
        "samples": ["sampler", 0], "vae": ["vae", 0], "tile_size": 512, "overlap": 64,
        "temporal_size": 64, "temporal_overlap": 8}}
    img = ["dec", 0]
    if a.face:
        g["bbox"] = {"class_type": "UltralyticsDetectorProvider", "inputs": {"model_name": "bbox/face_yolov8m.pt"}}
        g["sam"] = {"class_type": "SAMLoader", "inputs": {"model_name": "sam_vit_b_01ec64.pth", "device_mode": "AUTO"}}
        g["face"] = {"class_type": "FaceDetailer", "inputs": {
            "image": img, "model": ["shift", 0], "clip": ["clip", 0], "vae": ["vae", 0],
            "guide_size": a.face_guide, "guide_size_for": True, "max_size": 1024,
            "seed": a.seed + 1, "steps": a.steps, "cfg": a.cfg,
            "sampler_name": "euler", "scheduler": "simple", "positive": ["pos", 0], "negative": ["neg", 0],
            "denoise": a.face_denoise, "feather": 5, "noise_mask": True, "force_inpaint": False,
            "bbox_threshold": 0.5, "bbox_dilation": 10, "bbox_crop_factor": 3.0,
            "sam_detection_hint": "center-1", "sam_dilation": 0, "sam_threshold": 0.93,
            "sam_bbox_expansion": 0, "sam_mask_hint_threshold": 0.7, "sam_mask_hint_use_negative": "False",
            "drop_size": 10, "bbox_detector": ["bbox", 0], "wildcard": "", "cycle": 1,
            "sam_model_opt": ["sam", 0], "noise_mask_feather": 20,
            "tiled_encode": False, "tiled_decode": False}}
        img = ["face", 0]
    if a.upscale:
        g["upm"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": a.upscale_model}}
        g["up"] = {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["upm", 0], "image": img}}
        g["upscale"] = {"class_type": "ImageScaleBy", "inputs": {"image": ["up", 0], "upscale_method": "lanczos", "scale_by": a.upscale}}
        img = ["upscale", 0]
    if a.grain:
        g["grain"] = {"class_type": "FilmGrainFX", "inputs": {
            "image": img, "grain_amount": a.grain, "grain_size": 1.6, "grain_intensity": 0.55,
            "grain_density": 10.0, "grain_color": 0.3, "intensity_shadows": 1.0,
            "intensity_highlights": 0.6, "negative_noise_in_highlights": False,
            "preserve_original_color": True, "seed": a.seed}}
        img = ["grain", 0]
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": img, "filename_prefix": a.tag}}
    return g

def anima_graph(a, prompt, negative):
    g = {
        "unet": {"class_type": "UNETLoader", "inputs": {"unet_name": "anima-turbo-v1.1.safetensors", "weight_dtype": "default"}},
        "clip": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen_3_06b_base.safetensors", "type": "stable_diffusion"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
    }
    model = chain_loras(g, ["unet", 0], a.lora)
    g["pos"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": prompt}}
    g["neg"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": negative}}
    g["latent"] = {"class_type": "EmptyLatentImage", "inputs": {"width": a.width, "height": a.height, "batch_size": 1}}
    g["sampler"] = {"class_type": "KSampler", "inputs": {
        "model": model, "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["latent", 0],
        "seed": a.seed, "steps": a.steps, "cfg": a.cfg,
        "sampler_name": a.sampler or "er_sde", "scheduler": a.scheduler or "simple", "denoise": 1.0}}
    g["dec"] = {"class_type": "VAEDecodeTiled", "inputs": {
        "samples": ["sampler", 0], "vae": ["vae", 0], "tile_size": 512, "overlap": 64,
        "temporal_size": 64, "temporal_overlap": 8}}
    img = ["dec", 0]
    if a.face:
        raise SystemExit("FaceDetailer not wired for anima yet")
    if a.grain:
        g["grain"] = {"class_type": "FilmGrainFX", "inputs": {
            "image": img, "grain_amount": a.grain, "grain_size": 1.6, "grain_intensity": 0.55,
            "grain_density": 10.0, "grain_color": 0.3, "intensity_shadows": 1.0,
            "intensity_highlights": 0.6, "negative_noise_in_highlights": False,
            "preserve_original_color": True, "seed": a.seed}}
        img = ["grain", 0]
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": img, "filename_prefix": a.tag}}
    return g

def sdxl_graph(a, prompt, negative):
    g = {
        "ckpt": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": a.ckpt}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["ckpt", 1], "text": prompt}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["ckpt", 1], "text": negative}},
        "latent": {"class_type": "EmptyLatentImage", "inputs": {"width": a.width, "height": a.height, "batch_size": 1}},
    }
    model, clip = ["ckpt", 0], ["ckpt", 1]
    for i, (name, strength) in enumerate(a.lora):
        g[f"lora{i}"] = {"class_type": "LoraLoader", "inputs": {
            "model": model, "clip": clip, "lora_name": lora_path(name),
            "strength_model": float(strength), "strength_clip": float(strength)}}
        model, clip = [f"lora{i}", 0], [f"lora{i}", 1]
    g["pos"]["inputs"]["clip"] = clip; g["neg"]["inputs"]["clip"] = clip
    g["sampler"] = {"class_type": "KSampler", "inputs": {
        "model": model, "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["latent", 0],
        "seed": a.seed, "steps": a.steps, "cfg": a.cfg,
        "sampler_name": a.sampler or "dpmpp_2m", "scheduler": a.scheduler or "karras", "denoise": 1.0}}
    img = ["sampler", 0]
    if a.hires:
        g["hires_up"] = {"class_type": "LatentUpscaleBy", "inputs": {"samples": img, "upscale_method": "nearest-exact", "scale_by": a.hires}}
        g["hires"] = {"class_type": "KSampler", "inputs": {
            "model": model, "positive": ["pos", 0], "negative": ["neg", 0], "latent_image": ["hires_up", 0],
            "seed": a.seed + 1, "steps": max(12, a.steps // 2), "cfg": a.cfg,
            "sampler_name": a.sampler or "dpmpp_2m", "scheduler": a.scheduler or "karras", "denoise": 0.4}}
        img = ["hires", 0]
    g["dec"] = {"class_type": "VAEDecodeTiled", "inputs": {
        "samples": img, "vae": ["ckpt", 2], "tile_size": 512, "overlap": 64,
        "temporal_size": 64, "temporal_overlap": 8}}
    img = ["dec", 0]
    if a.face:
        g["bbox"] = {"class_type": "UltralyticsDetectorProvider", "inputs": {"model_name": "bbox/face_yolov8m.pt"}}
        g["sam"] = {"class_type": "SAMLoader", "inputs": {"model_name": "sam_vit_b_01ec64.pth", "device_mode": "AUTO"}}
        g["face"] = {"class_type": "FaceDetailer", "inputs": {
            "image": img, "model": model, "clip": clip, "vae": ["ckpt", 2],
            "guide_size": a.face_guide, "guide_size_for": True, "max_size": 1024,
            "seed": a.seed + 1, "steps": a.steps, "cfg": a.cfg, "sampler_name": "euler",
            "scheduler": "normal", "positive": ["pos", 0], "negative": ["neg", 0],
            "denoise": a.face_denoise, "feather": 5, "noise_mask": True, "force_inpaint": False,
            "bbox_threshold": 0.5, "bbox_dilation": 10, "bbox_crop_factor": 3.0,
            "sam_detection_hint": "center-1", "sam_dilation": 0, "sam_threshold": 0.93,
            "sam_bbox_expansion": 0, "sam_mask_hint_threshold": 0.7, "sam_mask_hint_use_negative": "False",
            "drop_size": 10, "bbox_detector": ["bbox", 0], "wildcard": "", "cycle": 1,
            "sam_model_opt": ["sam", 0], "noise_mask_feather": 20,
            "tiled_encode": False, "tiled_decode": False}}
        img = ["face", 0]
    if a.grain:
        g["grain"] = {"class_type": "FilmGrainFX", "inputs": {
            "image": img, "grain_amount": a.grain, "grain_size": 1.6, "grain_intensity": 0.55,
            "grain_density": 10.0, "grain_color": 0.3, "intensity_shadows": 1.0,
            "intensity_highlights": 0.6, "negative_noise_in_highlights": False,
            "preserve_original_color": True, "seed": a.seed}}
        img = ["grain", 0]
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": img, "filename_prefix": a.tag}}
    return g

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", help="preset from styles/bank.json (--list to show)")
    ap.add_argument("--list", action="store_true", help="list style presets")
    ap.add_argument("--model", choices=["zimage", "zimage-base", "sdxl", "anima"], default="zimage")
    ap.add_argument("--ckpt", default="novaAnimeXL_ilV190.safetensors")
    ap.add_argument("--prompt", default=None)
    ap.add_argument("--negative", default=None)
    ap.add_argument("--lora", action="append", default=[], help="category/name[:weight], repeatable")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--size", help="WxH")
    ap.add_argument("--width", type=int, default=None)
    ap.add_argument("--height", type=int, default=None)
    ap.add_argument("--steps", type=int, default=None)
    ap.add_argument("--cfg", type=float, default=None)
    ap.add_argument("--sampler", default=None)
    ap.add_argument("--scheduler", default=None)
    ap.add_argument("--shift", type=float, default=None)
    ap.add_argument("--face", action="store_true")
    ap.add_argument("--face-denoise", type=float, default=0.4)
    ap.add_argument("--face-guide", type=float, default=1024)
    ap.add_argument("--grain", type=float, default=0.0)
    ap.add_argument("--upscale", type=float, default=0.0, help="scale factor applied after 4x model, e.g. 0.5 -> 2x")
    ap.add_argument("--upscale-model", default="4x_ultrasharp.pth")
    ap.add_argument("--hires", type=float, default=0.0)
    ap.add_argument("--clown", action="store_true")
    ap.add_argument("--detail", type=float, default=0.0, help="Detail Daemon amount, e.g. 0.12")
    ap.add_argument("--tag", default=None)
    a = ap.parse_args()

    if a.list:
        bank = json.load(open(os.path.join(ROOT, "styles/bank.json")))["styles"]
        for k, v in bank.items():
            print(f"{k:22s} {v.get('category','?'):12s} {v.get('label','')}")
        return
    style = {}
    if a.style:
        bank = json.load(open(os.path.join(ROOT, "styles/bank.json")))
        style = bank["styles"].get(a.style)
        if not style: raise SystemExit(f"unknown style {a.style}; known: {', '.join(bank['styles'])}")
        a.model = style.get("model", a.model)
        a.ckpt = style.get("ckpt", a.ckpt)
    # defaults per model
    a.unet = "z-image-Q8_0.gguf" if a.model == "zimage-base" else ZIT_UNET
    if a.model == "zimage-base":
        a.model = "zimage"
        a.width = a.width or style.get("width", 1024); a.height = a.height or style.get("height", 1024)
        a.steps = a.steps or style.get("steps", 30); a.cfg = a.cfg if a.cfg is not None else style.get("cfg", 4.0)
        a.sampler = a.sampler or style.get("sampler", "res_multistep"); a.scheduler = a.scheduler or style.get("scheduler", "simple")
        a.shift = a.shift if a.shift is not None else style.get("shift", 3.0)
    elif a.model == "zimage":
        a.width = a.width or style.get("width", 1024); a.height = a.height or style.get("height", 1024)
        a.steps = a.steps or style.get("steps", 8); a.cfg = a.cfg if a.cfg is not None else style.get("cfg", 1.0)
        a.sampler = a.sampler or style.get("sampler", "res_multistep"); a.scheduler = a.scheduler or style.get("scheduler", "simple")
        a.shift = a.shift if a.shift is not None else style.get("shift", 3.0)
    elif a.model == "anima":
        a.width = a.width or style.get("width", 1024); a.height = a.height or style.get("height", 1024)
        a.steps = a.steps or style.get("steps", 10); a.cfg = a.cfg if a.cfg is not None else style.get("cfg", 1.0)
        a.sampler = a.sampler or style.get("sampler", "er_sde"); a.scheduler = a.scheduler or style.get("scheduler", "simple")
    else:
        a.width = a.width or style.get("width", 832); a.height = a.height or style.get("height", 1216)
        a.steps = a.steps or style.get("steps", 28); a.cfg = a.cfg if a.cfg is not None else style.get("cfg", 5.0)
        a.sampler = a.sampler or style.get("sampler", "dpmpp_2m"); a.scheduler = a.scheduler or style.get("scheduler", "karras")
    if a.size:
        a.width, a.height = map(int, a.size.lower().split("x"))
    loras = []
    for item in style.get("loras", []):
        loras.append((item[0], item[1]) if isinstance(item, list) else (item, 1.0))
    for item in a.lora:
        name, _, w = item.partition(":"); loras.append((name, float(w) if w else 1.0))
    a.lora = loras
    a.face = a.face or style.get("face", False)
    a.face_denoise = style.get("face_denoise", a.face_denoise)
    a.face_guide = style.get("face_guide", a.face_guide)
    a.grain = a.grain or style.get("grain", 0.0)
    a.upscale = a.upscale or style.get("upscale", 0.0)
    a.upscale_model = style.get("upscale_model", a.upscale_model)
    a.hires = a.hires or style.get("hires", 0.0)
    a.clown = a.clown or style.get("clown", False)
    a.detail = a.detail or style.get("detail", 0.0)
    a.tag = a.tag or (a.style or "style") + f"_s{a.seed}"
    prompt = a.prompt or style.get("prompt")
    if not prompt: raise SystemExit("--prompt or --style with prompt required")
    prompt = prompt.replace("{prompt}", a.prompt or "") if "{prompt}" in prompt else prompt
    negative = a.negative if a.negative is not None else style.get("negative", "")
    g = {"zimage": zit_graph, "sdxl": sdxl_graph, "anima": anima_graph}[a.model](a, prompt, negative)
    t0 = time.time()
    r = post("/prompt", {"prompt": g, "client_id": "run_style_" + uuid.uuid4().hex[:8]})
    pid = r["prompt_id"]
    print("queued", pid, "loras:", [f"{n}:{w}" for n, w in a.lora])
    while True:
        time.sleep(2)
        h = get(f"/history/{pid}")
        if pid in h:
            out = h[pid]
            files = [im["filename"] for im in out.get("outputs", {}).get("save", {}).get("images", [])]
            print(f"done in {time.time()-t0:.0f}s:", ", ".join(files))
            return
        if get("/queue").get("queue_running") == [] and get("/queue").get("queue_pending") == []:
            pass

if __name__ == "__main__":
    main()
