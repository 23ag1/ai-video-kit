#!/usr/bin/env python3
import json, os, re, sys, urllib.request, concurrent.futures as cf, importlib.util
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load_mod(p):
    spec=importlib.util.spec_from_file_location("m_"+os.path.basename(p)[:-3],p)
    m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
files={}
for cat,slug,repo,fn in load_mod(os.path.join(ROOT,"bank/retry_redmond.py")).L:
    files[(cat,slug)]={"repo":repo,"file":fn}
for cat,slug,url in load_mod(os.path.join(ROOT,"bank/download_hf.py")).L:
    m=re.match(r"https://huggingface.co/([^/]+/[^/]+)/resolve/main/(.+)",url)
    if m: files[(cat,slug)]={"repo":m.group(1),"file":m.group(2)}
for line in open(os.path.join(ROOT,"bank/civarchive.log")):
    if line.startswith("ok "):
        _,cat,slug,url=line.split(None,3)
        m=re.match(r"https://huggingface.co/([^/]+/[^/]+)/resolve/main/(.+)",url.strip())
        if m and (cat,slug) not in files: files[(cat,slug)]={"repo":m.group(1),"file":m.group(2)}
def fetch(repo):
    try:
        r=urllib.request.Request(f"https://huggingface.co/{repo}/raw/main/README.md",headers={"User-Agent":"Mozilla/5.0"})
        return repo, urllib.request.urlopen(r,timeout=20).read().decode("utf-8","ignore")
    except Exception as e: return repo,""
repos=sorted({v["repo"] for v in files.values()})
cards={}
with cf.ThreadPoolExecutor(8) as ex:
    for repo,txt in ex.map(fetch,repos): cards[repo]=txt
out={}
for (cat,slug),v in files.items():
    p=os.path.join(ROOT,"models/loras",cat,slug+".safetensors")
    if not os.path.exists(p): continue
    txt=cards.get(v["repo"],"")
    trig=[]
    m=re.search(r"^instance_prompt:\s*(.+)$",txt,re.M)
    if m: trig.append(m.group(1).strip().strip("'\" "))
    for m in re.finditer(r"(?i)(trigger(?:\s*words?)?|activation(?:\s*words?)?)\s*[:\-]\s*(.+)",txt):
        t=m.group(2).strip().strip("`*_ ").split("\n")[0]
        if t and len(t)<160: trig.append(t)
    weight=None
    for m in re.finditer(r"(?i)(?:recommended\s+)?(?:lora\s+)?(?:weight|strength)\s*[:\-]?\s*(0?\.\d+|\d\.\d+)",txt):
        weight=float(m.group(1)); break
    out[slug]={"category":cat,"path":os.path.relpath(p,os.path.join(ROOT,"models/loras")),
      "repo":v["repo"],"file":v["file"],"url":f"https://huggingface.co/{v['repo']}",
      "triggers":trig[:4],"weight":weight,
      "notes":next((l.strip() for l in txt.splitlines() if l.lower().startswith(("this lora","the lora","trained on"))), "")[:300]}
json.dump(out,open(os.path.join(ROOT,"bank/lora_index.json"),"w"),indent=1,ensure_ascii=False)
print("indexed",len(out),"of",len(files),"mapped files")
