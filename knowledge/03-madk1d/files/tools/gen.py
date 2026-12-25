#!/usr/bin/env python3
"""madk1d asset runner: Z-Image Turbo GGUF Q8 stills via ComfyUI API.
Jobs run strictly one after another (ComfyUI queue + we wait for each). Log -> LOG.json (append).
Job forms (jobs.json list):
  ["img", folder, name, prompt, w, h, seed(, lora_strength | {lora, sampler, scheduler, steps, shift, hires, hires_denoise, snap})]
"""
import json, os, re, shutil, subprocess, sys, time, urllib.request, uuid

S = "http://127.0.0.1:8188"
OUT = os.path.dirname(os.path.abspath(__file__))
COMFY = os.path.expanduser("~/comfyui")
LORA = "RealisticSnapshot-Zimage-Turbov5.safetensors"
SNAP = "amateur digital snapshot, candid, smartphone capture, direct on-camera flash, "   # no noise words: they render as a grid on skin/hair (grain is added at the end)


def post(p, b):
    req = urllib.request.Request(S + p, json.dumps(b).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def get(p):
    return json.load(urllib.request.urlopen(S + p, timeout=30))


def swap_mb():
    out = subprocess.run(["sysctl", "vm.swapusage"], capture_output=True, text=True).stdout
    m = re.search(r"used = ([\d.]+)M", out)
    return float(m.group(1)) if m else 0.0


def g_img(prompt, w, h, seed, o=None):
    """o: {"lora": strength, "sampler", "scheduler", "steps", "shift", "hires": scale, "hires_denoise", "hires_steps"}"""
    o = o or {}
    g = {
        "1": {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "z-image-turbo-Q8_0.gguf"}},
        "2": {"class_type": "CLIPLoaderGGUF", "inputs": {"clip_name": "Qwen3-4B-Q8_0.gguf", "type": "lumina2"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "ae.safetensors"}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["2", 0]}},
        "5": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["4", 0]}},
        "6": {"class_type": "EmptySD3LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "7": {"class_type": "ModelSamplingAuraFlow", "inputs": {"model": ["1", 0], "shift": o.get("shift", 3)}},
        "8": {"class_type": "KSampler", "inputs": {"model": ["7", 0], "seed": seed, "steps": o.get("steps", 9), "cfg": 1,
              "sampler_name": o.get("sampler", "euler"), "scheduler": o.get("scheduler", "simple"), "positive": ["4", 0], "negative": ["5", 0],
              "latent_image": ["6", 0], "denoise": 1}},
        "9": {"class_type": "VAEDecodeTiled", "inputs": {"samples": ["8", 0], "vae": ["3", 0], "tile_size": 512,
              "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}},
        "10": {"class_type": "SaveImage", "inputs": {"images": ["9", 0], "filename_prefix": "madk1d/img"}},
    }
    loras = o.get("loras") or ([[LORA, o["lora"]]] if o.get("lora") else [])   # chain: [[file, strength], ...]
    prev = ["1", 0]
    for n, (lf, ls) in enumerate(loras):
        g[f"L{n}"] = {"class_type": "LoraLoaderModelOnly", "inputs": {"model": prev, "lora_name": lf, "strength_model": ls}}
        prev = [f"L{n}", 0]
    g["7"]["inputs"]["model"] = prev
    if o.get("hires"):  # second pass: latent upscale + partial denoise
        g["12"] = {"class_type": "LatentUpscaleBy", "inputs": {"samples": ["8", 0], "upscale_method": "bicubic", "scale_by": o["hires"]}}
        g["13"] = {"class_type": "KSampler", "inputs": {"model": ["7", 0], "seed": seed + 1, "steps": o.get("hires_steps", 9), "cfg": 1,
              "sampler_name": o.get("sampler", "euler"), "scheduler": o.get("scheduler", "simple"), "positive": ["4", 0], "negative": ["5", 0],
              "latent_image": ["12", 0], "denoise": o.get("hires_denoise", .4)}}
        g["9"]["inputs"]["samples"] = ["13", 0]
    return g


def wait(pid_):
    sp_peak = swap_mb()
    while True:
        sp_peak = max(sp_peak, swap_mb())
        h = get("/history/" + pid_)
        if pid_ in h:
            return h[pid_], sp_peak
        time.sleep(1)


def run(job):
    kind, folder, name = job[0], job[1], job[2]
    if kind != "img":
        print("skip unknown job kind", kind, flush=True)
        return
    d = os.path.join(OUT, folder)
    os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, f"{name}.png")
    if os.path.exists(dst):
        print("skip", dst, flush=True)
        return
    _, _, _, prompt, w, h, seed = job[:7]
    o = job[7] if len(job) > 7 else {}
    o = {"lora": o} if isinstance(o, (int, float)) else o
    graph = g_img((SNAP + prompt) if (o.get("lora") or o.get("loras")) and o.get("snap", 1) else prompt, w, h, seed, o)
    sp0 = swap_mb()
    t0 = time.time()
    r = post("/prompt", {"prompt": graph, "client_id": str(uuid.uuid4())})
    if r.get("node_errors") or "error" in r:
        print("ERR", json.dumps(r)[:800], flush=True)
        return
    entry, sp_peak = wait(r["prompt_id"])
    sec = time.time() - t0
    ok = entry["status"].get("status_str") == "success"
    files = []
    for o in entry["outputs"].values():
        for im in o.get("images", []):
            files.append(os.path.join(COMFY, "output", im.get("subfolder", ""), im["filename"]))
    if ok and files:
        shutil.copy(files[0], dst)
    ent = {"kind": kind, "folder": folder, "name": name, "prompt": job[3], "seed": job[6], "size": [job[4], job[5]],
           "sec": round(sec, 1), "swap_before_mb": sp0, "swap_peak_mb": sp_peak, "ok": ok, "file": dst if ok else None}
    lp = os.path.join(OUT, "LOG.json")
    L = json.load(open(lp)) if os.path.exists(lp) else []
    L.append(ent)
    json.dump(L, open(lp, "w"), ensure_ascii=False, indent=1)
    print(kind, name, ent["sec"], "s swap", round(sp_peak), "ok" if ok else "FAIL", flush=True)


if __name__ == "__main__":
    for j in json.load(open(sys.argv[1])):
        run(j)
