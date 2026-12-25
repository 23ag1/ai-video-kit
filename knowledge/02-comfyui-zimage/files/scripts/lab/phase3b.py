#!/usr/bin/env python3
"""Лаборатория 3, этап Б: конструктор доводки одной и той же базы.
Вариант = цепочка шагов через «+», например skin+face+svr+t15+g06.
  skin  — проход по всему кадру в родном размере, сила 0.2, лоры lenovo 0.5 + Snapshot 0.6
  face  — детейлер лица (face_yolov8m), сила 0.3, те же лоры
  svr   — SeedVR2 x1.5;  svrN — SeedVR2 x1.5 с подмешиванием деталей (input noise 0.1)
  lz    — lanczos x1.5
  t15/t25 — плитки 1024, euler/simple 12 шагов, сила 0.15/0.25 (на текущем размере)
  g06/g20 — зерно FilmGrainFX 0.06/0.20

  PROMPT=prompts/x.txt python lab/phase3b.py base.png lab3b "svr+g20,skin+svr+g06"
"""
import os, shutil, sys
sys.path.insert(0, os.path.expanduser("~/comfyui"))
from run_clown import submit

PROMPT_FILE = os.environ.get("PROMPT", os.path.expanduser("~/comfyui/prompts/example.txt"))
LORAS = [("lenovo_z.safetensors", 0.5), ("snapshot_v5_reallife.safetensors", 0.6)]
if os.environ.get("LORAS"):  # "имя.safetensors:вес,имя2:вес" — лоры прохода по коже/лицу/плиткам
    LORAS = [(x.split(":")[0], float(x.split(":")[1])) for x in os.environ["LORAS"].split(",")]
DEFAULT = "svr+g20,svr+g06,svrN+g06,skin+svr+g06,face+svr+g06,svr+t15+g06,skin+face+svr+t15+g06"


class G:
    """Граф с ленивыми общими узлами (модель, промпты, SeedVR2 грузятся один раз)."""

    def __init__(self, img):
        self.g = {"img": {"class_type": "LoadImage", "inputs": {"image": img}}}
        self.n = 0

    def add(self, cls, **inputs):
        self.n += 1
        key = f"n{self.n}"
        self.g[key] = {"class_type": cls, "inputs": inputs}
        return [key, 0]

    def model(self):
        if "unet" not in self.g:
            self.g["unet"] = {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "z-image-turbo-Q8_0.gguf"}}
            self.g["clip"] = {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": "Qwen3-4B-Q8_0.gguf", "type": "lumina2"}}
            self.g["vae"] = {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}}
            self.g["pos"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": open(PROMPT_FILE).read().strip()}}
            self.g["neg"] = {"class_type": "CLIPTextEncode", "inputs": {"clip": ["clip", 0], "text": ""}}
            m = ["unet", 0]
            for name, w in LORAS:
                m = self.add("LoraLoaderModelOnly", model=m, lora_name=name, strength_model=w)
            self.m = m
        return self.m

    def seedvr_loaders(self):
        if "dit" not in self.g:
            self.g["dit"] = {"class_type": "SeedVR2LoadDiTModel", "inputs": {
                "model": "seedvr2_ema_3b-Q8_0.gguf", "device": "mps", "blocks_to_swap": 0,
                "swap_io_components": False, "offload_device": "none", "cache_model": False, "attention_mode": "sdpa"}}
            self.g["svae"] = {"class_type": "SeedVR2LoadVAEModel", "inputs": {
                "model": "ema_vae_fp16.safetensors", "device": "mps", "encode_tiled": True, "encode_tile_size": 1024,
                "encode_tile_overlap": 128, "decode_tiled": True, "decode_tile_size": 1024, "decode_tile_overlap": 128,
                "tile_debug": "false", "offload_device": "none", "cache_model": False}}


def step(G_, name, src, w):
    """Один шаг цепочки: возвращает (новый узел, новая ширина)."""
    if name == "skin":
        m = G_.model()
        enc = G_.add("VAEEncodeTiled", pixels=src, vae=["vae", 0], tile_size=512, overlap=64, temporal_size=64, temporal_overlap=8)
        ks = G_.add("KSampler", model=m, positive=["pos", 0], negative=["neg", 0], latent_image=enc, seed=11,
                    steps=12, cfg=1.0, sampler_name="euler", scheduler="simple", denoise=0.2)
        return G_.add("VAEDecodeTiled", samples=ks, vae=["vae", 0], tile_size=512, overlap=64, temporal_size=64, temporal_overlap=8), w
    if name == "face":
        m = G_.model()
        det = G_.add("UltralyticsDetectorProvider", model_name="bbox/face_yolov8m.pt")
        return G_.add("FaceDetailer", image=src, model=m, clip=["clip", 0], vae=["vae", 0], positive=["pos", 0],
                      negative=["neg", 0], bbox_detector=det, guide_size=1024, guide_size_for=True, max_size=1024,
                      seed=11, steps=12, cfg=1.0, sampler_name="euler", scheduler="simple", denoise=0.3, feather=16,
                      noise_mask=True, force_inpaint=True, bbox_threshold=0.5, bbox_dilation=10, bbox_crop_factor=2.5,
                      sam_detection_hint="center-1", sam_dilation=0, sam_threshold=0.93, sam_bbox_expansion=0,
                      sam_mask_hint_threshold=0.7, sam_mask_hint_use_negative="False", drop_size=10, wildcard="",
                      cycle=1, inpaint_model=False, noise_mask_feather=20, tiled_encode=False, tiled_decode=False), w
    if name in ("svr", "svrN"):
        G_.seedvr_loaders()
        noise = 0.1 if name == "svrN" else 0.0
        out = G_.add("SeedVR2VideoUpscaler", image=src, dit=["dit", 0], vae=["svae", 0], seed=11,
                     resolution=int(w * 1.5), max_resolution=0, batch_size=1, uniform_batch_size=False,
                     color_correction="lab", offload_device="none", input_noise_scale=noise, latent_noise_scale=noise / 2)
        return out, int(w * 1.5)
    if name == "lz":
        return G_.add("ImageScaleBy", image=src, upscale_method="lanczos", scale_by=1.5), int(w * 1.5)
    if name in ("t15", "t25"):
        m = G_.model()
        return G_.add("UltimateSDUpscaleNoUpscale", upscaled_image=src, model=m, positive=["pos", 0], negative=["neg", 0],
                      vae=["vae", 0], seed=11, steps=12, cfg=1.0, sampler_name="euler", scheduler="simple",
                      denoise=int(name[1:]) / 100, mode_type="Linear", tile_width=1024, tile_height=1024, mask_blur=16,
                      tile_padding=64, seam_fix_mode="None", seam_fix_denoise=0.3, seam_fix_width=64,
                      seam_fix_mask_blur=8, seam_fix_padding=16, force_uniform_tiles=True, tiled_decode=True,
                      batch_size=1), w
    if name.startswith("g") and name[1:].isdigit():
        return G_.add("FilmGrainFX", image=src, grain_amount=int(name[1:]) / 100, grain_size=1.4, grain_intensity=0.5,
                      grain_density=10.0, grain_color=0.25, intensity_shadows=1.0, intensity_highlights=0.5,
                      negative_noise_in_highlights=False, preserve_original_color=True, seed=11), w
    raise SystemExit(f"нет шага {name}")


def main():
    from PIL import Image
    src, phase = sys.argv[1], sys.argv[2]
    variants = (sys.argv[3] if len(sys.argv) > 3 else DEFAULT).split(",")
    width = Image.open(src).size[0]
    safe = phase.replace("/", "_")  # имя файла во входной папке движка, без подпапок
    img = f"{safe}_base.png"
    shutil.copy2(src, os.path.expanduser(f"~/comfyui/input/{img}"))
    for v in variants:
        # режем цепочку на отрезки «Z-Image» и «SeedVR2»: в одном запуске только одна большая модель
        segs, cur = [], []
        for s in v.split("+"):
            kind = "svr" if s.startswith("svr") else ("z" if s in ("skin", "face", "t15", "t25") else None)
            if cur and kind and cur[0][1] and cur[0][1] != kind:
                segs.append(cur); cur = []
            cur.append((s, kind or (cur[0][1] if cur else None)))
        segs.append(cur)
        print(f"== {v}", flush=True)
        src_img, w, out = img, width, f"{phase}/{v.replace('+', '_')}_s11"
        for k, seg in enumerate(segs):
            G_ = G(src_img)
            node = ["img", 0]
            for s, _ in seg:
                node, w = step(G_, s, node, w)
            last = k == len(segs) - 1
            G_.g["save"] = {"class_type": "SaveImage", "inputs": {"images": node,
                            "filename_prefix": f"{out}/{'final' if last else f'part{k}'}"}}
            paths = submit(G_.g)
            if not paths:
                break
            if not last:
                src_img = f"{safe}_{v.replace('+', '_')}_part{k}.png"
                shutil.copy2(paths[-1], os.path.expanduser(f"~/comfyui/input/{src_img}"))


if __name__ == "__main__":
    main()
