#!/usr/bin/env python3
"""Download Civitai LoRAs through HuggingFace mirrors indexed by CivArchive.
For each target model version: read CivArchive page -> mirrors -> prefer public HF -> download.
Also records triggers/base model/sha into bank/manifest_lora.json."""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request
import concurrent.futures as cf

ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
META=json.load(open(os.path.join(ROOT,"bank/civitai_meta.json")))
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"
HDR={"User-Agent":UA}

ITEMS={
 2674760:("realism","skin_texture_zturbo_v4.5"),
 2534692:("realism","hands_zit_v2.1"),
 2577477:("realism","detailed_perfection_zit_v1.1"),
 2617751:("realism","realistic_snapshot_zit_v5"),
 2524532:("realism","amateur_photography_zit_v1"),
 2501671:("realism","professional_photographer_zit_v1"),
 2456725:("realism","2000s_analog_core_zit_v1"),
 2466153:("realism","35mm_photo_zit_v0.2"),
 2452071:("realism","lenovo_ultrareal_zit_v1"),
 2622701:("utility","aesthetic_quality_zit_v3.2"),
 2448896:("anime","zimage_anime_01"),
 2448658:("anime","zimage_25d_anime_01"),
 2540433:("anime","anime_style_dream_v2.52"),
 2448521:("anime","illustria_anime_01"),
 2459399:("anime","neurocore_shadow_circuit_zit"),
 2463751:("anime","retro_scifi_90s_anime"),
 2534815:("anime","dark_katana_anime"),
 2504197:("anime","velvet_detailed_anime"),
 2466747:("anime","velvet_anime_lines"),
 2494747:("cartoon","disney_studios_zit"),
 2616765:("cartoon","flat_color_zit_v2.1"),
 2550398:("cartoon","comic_book_opus_v"),
 2540371:("cartoon","pixar_3d_cinematic_zit_v2.1"),
 2473453:("cartoon","animation_shot_zit_v1"),
 2690276:("cartoon","toonz_zit"),
 2451323:("cartoon","lucasarts_90s_adventure"),
 2465544:("cartoon","mobile_kid_game"),
 2459873:("cartoon","stylized_3d_zit_v1"),
 2486057:("game","3d_game_cg_zit"),
 2653222:("game","unreal_engine_zit_v2.1"),
 2500612:("game","character_design_sheet_zit"),
 2561406:("game","dnd_darkest_fantasy_zit"),
 2579449:("game","raz_dark_fantasy_zit"),
 2458263:("game","arcane_violet_zit"),
 2550731:("game","stylized_game_textures_zit"),
 2455257:("game","low_poly_n64_zelda"),
 2547883:("game","velvet_realistic_fantasy_zit"),
 2608073:("game","diorama_zit"),
 2539884:("game","gemfx_ultra_realist_cgi_v2"),
 2793131:("illustration","illustration_opus_x"),
 2796296:("illustration","watercolor_opus_vii"),
 2600027:("illustration","zen_ink_wash_sumi_e"),
 2587574:("illustration","impressionism"),
 2594229:("illustration","art_nouveau"),
 2603316:("illustration","anime_collage_poster"),
 3017301:("illustration","comics_factory_opus_vib"),
 2502961:("illustration","industrial_blueprint_sheet"),
 2508741:("illustration","hyperdetailed_colored_pencil"),
}

def check(path):
    if not os.path.exists(path) or os.path.getsize(path)<1_000_000: return False
    try:
        with open(path,"rb") as f: n=int.from_bytes(f.read(8),"little")
        return 100<n<50_000_000
    except Exception: return False

def page(mid,vid):
    url=f"https://civarchive.com/models/{mid}?modelVersionId={vid}"
    h=urllib.request.urlopen(urllib.request.Request(url,headers=HDR),timeout=40).read().decode("utf-8","ignore")
    m=re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',h,re.S)
    if not m: return None
    return json.loads(m.group(1))

def extract(d):
    ver=d.get("props",{}).get("pageProps",{}).get("model",{}).get("version",{})
    files=ver.get("files") or []
    mirrors=[]
    for f in files:
        if f.get("type") not in (None,"Model"): continue
        for mi in f.get("mirrors") or []:
            u=mi.get("url") or ""
            if u.endswith(".safetensors") and "huggingface.co" in u and not mi.get("is_gated"):
                mirrors.append(mi)
        if f.get("download_url"): mirrors.append({"url":f["download_url"],"source":"civitai","filename":f.get("name"),"sha":f.get("sha256")})
    return ver,mirrors

def dl(url,path):
    tmp=path+".part"
    if os.path.exists(tmp): os.remove(tmp)
    r=subprocess.run(["curl","-L","-A",UA,"--fail","--retry","3","--retry-delay","2","-o",tmp,url],capture_output=True,text=True)
    if check(tmp): os.replace(tmp,path); return True,r.stderr[-150:]
    if os.path.exists(tmp): os.remove(tmp)
    return False,r.stderr[-200:]

def worker(vid):
    cat,slug=ITEMS[vid]; meta=META[str(vid)]
    path=os.path.join(ROOT,"models/loras",cat,slug+".safetensors")
    os.makedirs(os.path.dirname(path),exist_ok=True)
    if check(path): return {"ver":vid,"slug":slug,"cat":cat,"status":"skip","path":path}
    rec=dict(ver=vid,slug=slug,cat=cat,model=meta.get("model"),version=meta.get("version"),
             base=meta.get("base"),trigger=meta.get("words"),sha=meta.get("sha"),
             civitai_url=f"https://civitai.com/models/{meta.get('modelId')}?modelVersionId={vid}")
    try:
        d=page(meta["modelId"],vid); ver,mirrors=extract(d) if d else ({},[])
        rec["trigger"]=ver.get("trigger") or rec["trigger"]
        rec["base"]=ver.get("base_model") or rec["base"]
        for mi in mirrors:
            ok,err=dl(mi["url"],path)
            if ok:
                rec.update(status="ok",path=path,source=mi["url"],filename=mi.get("filename"))
                return rec
        rec.update(status="NO_MIRROR",mirrors=mirrors[:3])
        return rec
    except Exception as e:
        rec.update(status="ERR",error=str(e)[:200]); return rec

def main():
    out=[]
    with cf.ThreadPoolExecutor(max_workers=4) as ex:
        for r in ex.map(worker,ITEMS):
            print(r.get("status"),r["cat"],r["slug"],r.get("source","")[:90],flush=True); out.append(r)
    json.dump(out,open(os.path.join(ROOT,"bank/manifest_lora.json"),"w"),ensure_ascii=False,indent=1)
    print(json.dumps({k:sum(1 for x in out if x["status"]==k) for k in ("ok","skip","NO_MIRROR","ERR")}))

if __name__=="__main__": main()
