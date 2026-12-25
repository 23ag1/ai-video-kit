"""Depth maps for the stills pool: Depth Anything V2 Large (HF) on MPS -> assets/intro5/depth/<basename>.png (8-bit, white = near, same size as source)."""
import glob, json, os, sys
import numpy as np, torch
from PIL import Image
from transformers import pipeline
R = "~/films/madk1d/"; OUT = R + "assets/intro5/depth"; os.makedirs(OUT, exist_ok=True)
srcs = sys.argv[1:] or [R + p["src"] for p in json.load(open(R + "assets/intro5/pool.json")) if p["kind"] == "img"]
pipe = pipeline("depth-estimation", model="depth-anything/Depth-Anything-V2-Large-hf", device="mps" if torch.backends.mps.is_available() else "cpu")
for f in srcs:
    dst = os.path.join(OUT, os.path.splitext(os.path.basename(f))[0] + ".png")
    if os.path.exists(dst): continue
    im = Image.open(f).convert("RGB"); d = np.asarray(pipe(im)["predicted_depth"].squeeze().float().cpu().numpy())
    d = (d - np.percentile(d, 1)) / (np.percentile(d, 99) - np.percentile(d, 1) + 1e-6)
    Image.fromarray((np.clip(d, 0, 1) * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC).save(dst); print("ok", dst, flush=True)
