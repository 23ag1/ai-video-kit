#!/usr/bin/env python3
"""Минимальный txt2img Z-Image Turbo GGUF Q8 через ComfyUI API + лог в LOG.json."""
import json, os, re, subprocess, sys, time, urllib.request, uuid, shutil
S="http://127.0.0.1:8188"; OUT="~/films/showcase/assets/gen"
def post(p,b): return json.load(urllib.request.urlopen(urllib.request.Request(S+p,json.dumps(b).encode(),{"Content-Type":"application/json"}),timeout=30))
def get(p): return json.load(urllib.request.urlopen(S+p,timeout=30))
def comfy_pid():
    o=subprocess.run("pgrep -f 'main.py --listen'",shell=True,capture_output=True,text=True).stdout.split()
    return o[0] if o else None
def rss_mb(pid):
    try: return int(subprocess.run(["ps","-o","rss=","-p",pid],capture_output=True,text=True).stdout)/1024
    except: return 0
def swap_mb():
    m=re.search(r"used = ([\d.]+)M",subprocess.run(["sysctl","vm.swapusage"],capture_output=True,text=True).stdout); return float(m.group(1)) if m else 0
def graph(prompt,w,h,seed):
    return {"1":{"class_type":"UnetLoaderGGUF","inputs":{"unet_name":"z-image-turbo-Q8_0.gguf"}},
    "2":{"class_type":"CLIPLoaderGGUF","inputs":{"clip_name":"Qwen3-4B-Q8_0.gguf","type":"lumina2"}},
    "3":{"class_type":"VAELoader","inputs":{"vae_name":"ae.safetensors"}},
    "4":{"class_type":"CLIPTextEncode","inputs":{"text":prompt,"clip":["2",0]}},
    "5":{"class_type":"ConditioningZeroOut","inputs":{"conditioning":["4",0]}},
    "6":{"class_type":"EmptySD3LatentImage","inputs":{"width":w,"height":h,"batch_size":1}},
    "7":{"class_type":"ModelSamplingAuraFlow","inputs":{"model":["1",0],"shift":3}},
    "8":{"class_type":"KSampler","inputs":{"model":["7",0],"seed":seed,"steps":9,"cfg":1,"sampler_name":"euler","scheduler":"simple","positive":["4",0],"negative":["5",0],"latent_image":["6",0],"denoise":1}},
    "9":{"class_type":"VAEDecodeTiled","inputs":{"samples":["8",0],"vae":["3",0],"tile_size":512,"overlap":64,"temporal_size":64,"temporal_overlap":8}},
    "10":{"class_type":"SaveImage","inputs":{"images":["9",0],"filename_prefix":"assetlab"}}}
def run(folder,name,prompt,w,h,seed):
    d=f"{OUT}/{folder}"; os.makedirs(d,exist_ok=True)
    dst=f"{d}/{name}_raw.png"
    if os.path.exists(dst): print("skip",dst); return
    pid=comfy_pid(); r=post("/prompt",{"prompt":graph(prompt,w,h,seed),"client_id":str(uuid.uuid4())})
    if "error" in r: print("ERR",r); return
    t0=time.time(); peak=0; sp0=swap_mb(); spk=sp0
    while True:
        pid=comfy_pid() or pid; peak=max(peak,rss_mb(pid)); spk=max(spk,swap_mb())
        h_=get("/history/"+r["prompt_id"])
        if r["prompt_id"] in h_: break
        time.sleep(1)
    el=time.time()-t0; st=h_[r["prompt_id"]]["status"]
    ok=st.get("status_str")=="success"; files=[]
    for o in h_[r["prompt_id"]]["outputs"].values():
        for im in o.get("images",[]): files.append(os.path.expanduser(f"~/comfyui/output/{im['subfolder']}/{im['filename']}"))
    if ok and files: shutil.copy(files[0],dst)
    ent={"folder":folder,"name":name,"prompt":prompt,"seed":seed,"size":[w,h],"steps":9,"sec":round(el,1),"peak_rss_mb":round(peak),"swap_before_mb":sp0,"swap_peak_mb":spk,"ok":ok,"file":dst if ok else None}
    lp=f"{OUT}/LOG.json"; L=json.load(open(lp)) if os.path.exists(lp) else []
    L.append(ent); json.dump(L,open(lp,"w"),ensure_ascii=False,indent=1); print(ent,flush=True)
if __name__=="__main__":
    for it in json.load(open(sys.argv[1])): run(*it)
