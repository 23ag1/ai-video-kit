#!/usr/bin/env python3
"""Этап 2: доводка готовой базы (без повторной генерации).
  a — lanczos x1.5 (контроль), b — SeedVR2 3B Q8,
  c/d — lanczos x1.5 + плитки 1024 res_multistep/beta (сэмплеры и расписания RES4LYF в KSampler дают float64 на MPS), сила 0.2 / 0.3.
Плитки по ~1 Мп, потому что вторая стадия целиком на 3 Мп с res_2s не влезает в 24 ГБ.

  python lab/phase2.py output/lab1/E_clown_res2s_bong_s101/1_stage1_00001_.png s101
"""
import json, os, shutil, sys, time, uuid
sys.path.insert(0, os.path.expanduser("~/comfyui"))
from run_zit import post, get

PROMPT = open(os.path.expanduser("~/comfyui/prompts/girl_clean.txt")).read().strip()


def loaders():
    return {
        "unet": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "z-image-turbo-Q8_0.gguf"}},
        "clip": {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": "Qwen3-4B-Q8_0.gguf", "type": "lumina2"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
        "lora": {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": ["unet", 0], "lora_name": "lenovo_z.safetensors", "strength_model": 0.9}},
        "pos": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": PROMPT}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": ""}},
    }


def variant(kind, img, tag, seed):
    g = {"img": {"class_type": "LoadImage", "inputs": {"image": img}}}
    lz = {"class_type": "ImageScaleBy", "inputs": {"image": ["img", 0], "upscale_method": "lanczos", "scale_by": 1.5}}
    if kind == "a":
        g["out"] = lz
    elif kind == "b":
        g["dit"] = {"class_type": "SeedVR2LoadDiTModel", "inputs": {
            "model": "seedvr2_ema_3b-Q8_0.gguf", "device": "mps", "blocks_to_swap": 0,
            "swap_io_components": False, "offload_device": "none", "cache_model": False, "attention_mode": "sdpa"}}
        g["svae"] = {"class_type": "SeedVR2LoadVAEModel", "inputs": {
            "model": "ema_vae_fp16.safetensors", "device": "mps", "encode_tiled": True, "encode_tile_size": 1024,
            "encode_tile_overlap": 128, "decode_tiled": True, "decode_tile_size": 1024, "decode_tile_overlap": 128,
            "tile_debug": "false", "offload_device": "none", "cache_model": False}}
        g["out"] = {"class_type": "SeedVR2VideoUpscaler", "inputs": {
            "image": ["img", 0], "dit": ["dit", 0], "vae": ["svae", 0], "seed": seed, "resolution": 1800,
            "max_resolution": 0, "batch_size": 1, "uniform_batch_size": False, "color_correction": "lab",
            "offload_device": "none"}}
    else:
        g.update(loaders())
        g["lz"] = lz
        g["out"] = {"class_type": "UltimateSDUpscaleNoUpscale", "inputs": {
            "upscaled_image": ["lz", 0], "model": ["lora", 0], "positive": ["pos", 0], "negative": ["neg", 0],
            "vae": ["vae", 0], "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "res_multistep",
            "scheduler": "beta", "denoise": {"c": 0.2, "d": 0.3}[kind], "mode_type": "Linear",
            "tile_width": 1024, "tile_height": 1024, "mask_blur": 16, "tile_padding": 64,
            "seam_fix_mode": "None", "seam_fix_denoise": 0.3, "seam_fix_width": 64, "seam_fix_mask_blur": 8,
            "seam_fix_padding": 16, "force_uniform_tiles": True, "tiled_decode": True, "batch_size": 1}}
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": ["out", 0], "filename_prefix": tag}}
    return g


def run(g):
    r = post("/prompt", {"prompt": g, "client_id": str(uuid.uuid4())})
    if "error" in r:
        print("ОШИБКА:", json.dumps(r, ensure_ascii=False)[:1500]); return
    pid, t0 = r["prompt_id"], time.time()
    while True:
        h = get(f"/history/{pid}")
        if pid in h:
            st = h[pid]["status"]
            print(f"   {time.time()-t0:.0f} с: {st.get('status_str')}", flush=True)
            for m in st.get("messages", []):
                if m[0] == "execution_error":
                    print("   ошибка:", m[1].get("exception_message", "")[:500])
            return
        time.sleep(5)


def main():
    src, seed_tag = sys.argv[1], sys.argv[2]
    kinds = sys.argv[3] if len(sys.argv) > 3 else "abcd"
    name = f"lab2_{seed_tag}.png"
    shutil.copy2(os.path.expanduser(f"~/comfyui/{src}"), os.path.expanduser(f"~/comfyui/input/{name}"))
    labels = {"a": "a_lanczos", "b": "b_seedvr2", "c": "c_tiles_d02", "d": "d_tiles_d03"}
    for k in kinds:
        print(f"== {labels[k]} {seed_tag}", flush=True)
        run(variant(k, name, f"lab2/{labels[k]}_{seed_tag}/out", int(seed_tag[1:])))


if __name__ == "__main__":
    main()
