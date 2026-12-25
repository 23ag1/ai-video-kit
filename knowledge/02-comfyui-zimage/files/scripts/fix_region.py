#!/usr/bin/env python3
"""Точечная переделка кусков готовой картинки: детейлер для любой области без детекторов.
Прямоугольник (в долях кадра) → MaskToSEGS → DetailerForEach: кусок вырезается,
увеличивается до 1024, перерисовывается своим промптом с малой силой и вклеивается
с мягким краем. Несколько --fix выполняются по очереди.

  python fix_region.py --image output/x.png --tag fix/x \
    --fix "0.55,0.30,0.95,0.55|close-up of a woman's face, blue eyes, natural skin pores|0.35" \
    --fix "0.05,0.55,0.30,0.75|a woman's hand with five slender fingers, natural nails|0.5"
"""
import argparse, os, shutil
from PIL import Image
from run_clown import submit

LORAS = {"lenovo": "lenovo_z.safetensors", "snap5": "snapshot_v5_reallife.safetensors",
         "snap35": "snapshot_v35_photoreal.safetensors"}


def build(a):
    name = os.path.basename(a.image)
    shutil.copy2(a.image, os.path.expanduser(f"~/comfyui/input/{name}"))
    W, H = Image.open(a.image).size
    g = {
        "img": {"class_type": "LoadImage", "inputs": {"image": name}},
        "unet": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "z-image-turbo-Q8_0.gguf"}},
        "clip": {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": "Qwen3-4B-Q8_0.gguf", "type": "lumina2"}},
        "vae": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
        "neg": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": ""}},
        "zero": {"class_type": "SolidMask", "inputs": {"value": 0.0, "width": W, "height": H}},
    }
    model = ["unet", 0]
    for i, spec in enumerate(a.loras):  # "lenovo:0.9" "snap5:0.5"
        key, w = spec.split(":")
        g[f"lora{i}"] = {"class_type": "LoraLoaderModelOnly", "inputs": {
            "model": model, "lora_name": LORAS.get(key, key), "strength_model": float(w)}}
        model = [f"lora{i}", 0]
    image = ["img", 0]
    for i, f in enumerate(a.fix):
        box, prompt, denoise = f.split("|")
        x0, y0, x1, y1 = (float(v) for v in box.split(","))
        px, py, bw, bh = int(x0 * W), int(y0 * H), int((x1 - x0) * W), int((y1 - y0) * H)
        g[f"box{i}"] = {"class_type": "SolidMask", "inputs": {"value": 1.0, "width": bw, "height": bh}}
        g[f"mask{i}"] = {"class_type": "MaskComposite", "inputs": {
            "destination": ["zero", 0], "source": [f"box{i}", 0], "x": px, "y": py, "operation": "add"}}
        g[f"segs{i}"] = {"class_type": "MaskToSEGS", "inputs": {
            "mask": [f"mask{i}", 0], "combined": True, "crop_factor": a.crop, "bbox_fill": False,
            "drop_size": 1, "contour_fill": False}}
        g[f"pos{i}"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": prompt}}
        g[f"det{i}"] = {"class_type": "DetailerForEach", "inputs": {
            "image": image, "segs": [f"segs{i}", 0], "model": model, "clip": ["clip", 0], "vae": ["vae", 0],
            "guide_size": 1024, "guide_size_for": True, "max_size": 1024, "seed": a.seed + i,
            "steps": a.steps, "cfg": 1.0, "sampler_name": a.sampler, "scheduler": a.scheduler,
            "positive": [f"pos{i}", 0], "negative": ["neg", 0], "denoise": float(denoise),
            "feather": 24, "noise_mask": True, "force_inpaint": True, "wildcard": "", "cycle": 1,
            "inpaint_model": False, "noise_mask_feather": 24, "tiled_encode": False, "tiled_decode": False}}
        image = [f"det{i}", 0]
    g["save"] = {"class_type": "SaveImage", "inputs": {"images": image, "filename_prefix": a.tag}}
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--tag", default="fix/out")
    ap.add_argument("--fix", action="append", required=True, help='"x0,y0,x1,y1|промпт|сила" в долях кадра')
    ap.add_argument("--loras", nargs="*", default=["lenovo:0.9"])
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--steps", type=int, default=8)
    ap.add_argument("--sampler", default="res_multistep")  # родной ComfyUI: сэмплеры RES4LYF в KSampler падают на MPS
    ap.add_argument("--scheduler", default="beta")
    ap.add_argument("--crop", type=float, default=1.3, help="сколько контекста вокруг куска брать")
    submit(build(ap.parse_args()))


if __name__ == "__main__":
    main()
