"""Full quality/realism pipeline on ONE still, every stage saved:
A base (LoRA) -> B hires 2nd pass -> C1 SeedVR2 3B Q8 upscale (short edge 2160) / C2 Remacri 4x -> D postfx imperfections -> E LUT -> F depth 2.5D parallax clip."""
import json, os, shutil, subprocess, sys, time, urllib.request, uuid
import numpy as np, cv2
from PIL import Image
NAME = sys.argv[1]; R = "~/films/madk1d/"; G = R + "assets/gen/intro2026/"; O = R + f"assets/fullpipe/{NAME}/"; os.makedirs(O, exist_ok=True)
S = "http://127.0.0.1:8188"; COMFY = os.path.expanduser("~/comfyui"); PY = os.path.expanduser("~/comfyui/.venv/bin/python")
def post(b): return json.load(urllib.request.urlopen(urllib.request.Request(S + "/prompt", json.dumps(b).encode(), {"Content-Type": "application/json"}), timeout=60))
def run(graph):
    pid = post({"prompt": graph, "client_id": str(uuid.uuid4())})["prompt_id"]
    while True:
        h = json.load(urllib.request.urlopen(S + "/history/" + pid, timeout=60))
        if pid in h: break
        time.sleep(3)
    e = h[pid]; assert e["status"].get("status_str") == "success", e["status"]
    im = [i for o in e["outputs"].values() for i in o.get("images", [])][0]
    return os.path.join(COMFY, "output", im.get("subfolder", ""), im["filename"])
A = G + NAME + ".png"; B = G + NAME + "_H.png"
while not os.path.exists(B): time.sleep(10)
shutil.copy(A, O + "A_base.png"); shutil.copy(B, O + "B_hires.png")
shutil.copy(B, os.path.join(COMFY, "input", "fullpipe_" + NAME + ".png"))
t = time.time()
if not os.path.exists(O + "C1_seedvr2.png"):
    f = run({"1": {"class_type": "LoadImage", "inputs": {"image": "fullpipe_" + NAME + ".png"}},
             "2": {"class_type": "SeedVR2LoadDiTModel", "inputs": {"model": "seedvr2_ema_3b-Q8_0.gguf", "device": "mps"}},
             "3": {"class_type": "SeedVR2LoadVAEModel", "inputs": {"model": "ema_vae_fp16.safetensors", "device": "mps", "encode_tiled": True, "decode_tiled": True}},
             "4": {"class_type": "SeedVR2VideoUpscaler", "inputs": {"image": ["1", 0], "dit": ["2", 0], "vae": ["3", 0], "seed": 42, "resolution": 2160, "max_resolution": 3840, "batch_size": 1, "uniform_batch_size": False, "color_correction": "lab"}},
             "5": {"class_type": "SaveImage", "inputs": {"images": ["4", 0], "filename_prefix": "madk1d/seedvr"}}})
    shutil.copy(f, O + "C1_seedvr2.png"); print("seedvr2", round(time.time() - t), "s", flush=True)
if not os.path.exists(O + "C2_remacri.png"):
    f = run({"1": {"class_type": "LoadImage", "inputs": {"image": "fullpipe_" + NAME + ".png"}},
             "2": {"class_type": "UpscaleModelLoader", "inputs": {"model_name": "4x_foolhardy_Remacri.pth"}},
             "3": {"class_type": "ImageUpscaleWithModel", "inputs": {"upscale_model": ["2", 0], "image": ["1", 0]}},
             "4": {"class_type": "ImageScale", "inputs": {"image": ["3", 0], "upscale_method": "lanczos", "width": 2160, "height": 3780, "crop": "disabled"}},
             "5": {"class_type": "SaveImage", "inputs": {"images": ["4", 0], "filename_prefix": "madk1d/remacri"}}})
    shutil.copy(f, O + "C2_remacri.png")
# D: imperfections (approved list, 2 effects) on the SeedVR2 result
subprocess.run([PY, R + "tools/postfx.py", O + "C1_seedvr2.png", O + "D_postfx.png", json.dumps({"seed": 7, "flash": .35, "noise": .35, "ca": 3})], check=True)
# E: LUT
subprocess.run(["/opt/homebrew/bin/ffmpeg", "-v", "error", "-y", "-i", O + "D_postfx.png", "-vf", "lut3d=" + R + "assets/lut/hypnosis_rebuilt_33.cube", O + "E_lut.png"], check=True)
# F: 2.5D parallax clip from E + depth of B (resized)
dep = R + f"assets/intro5/depth/{NAME}.png"
img = cv2.imread(O + "E_lut.png"); H, W = img.shape[:2]
d = cv2.resize(cv2.imread(dep, cv2.IMREAD_GRAYSCALE), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
d = cv2.GaussianBlur(d, (0, 0), 6)
outW, outH = 1080, 1920; fr = O + "F_frames"; os.makedirs(fr, exist_ok=True)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
for i in range(90):                       # 3 s @ 30 fps: slow push + lateral drift, near layers move more
    p = i / 89; ease = p * p * (3 - 2 * p)
    z = 1.06 + .05 * ease; ox = (-.5 + ease) * .018 * W; oy = -.006 * H * ease
    mx = (xx - W / 2) / z + W / 2 - ox * (d - .35); my = (yy - H / 2) / z + H / 2 - oy * (d - .35)
    f = cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    cv2.imwrite(f"{fr}/{i:03d}.jpg", cv2.resize(f, (outW, outH), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 94])
subprocess.run(["/opt/homebrew/bin/ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", f"{fr}/%03d.jpg", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", O + "F_parallax.mp4"], check=True)
print("done", O, flush=True)
