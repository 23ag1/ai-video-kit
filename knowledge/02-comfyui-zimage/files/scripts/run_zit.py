#!/usr/bin/env python3
"""Запуск воркфлоу «ZIT-Face Detailer» (Smyshnikov) через API ComfyUI.

UI-формат воркфлоу (nodes/links/widgets_values) переводится в API-формат
по реестру /object_info. Отличия от оригинала — только то, что на маке
не работает или нужно для сравнения:
  * PathchSageAttentionKJ убран: SageAttention есть только под NVIDIA,
    модель идёт напрямую в LoraLoader. На картинку не влияет.
  * LoraLoader всегда включён; вариант «без лоры» — вес 0.
  * Ноды-просмотрщики (Image Comparer, Preview) не исполняются.
  * Сохранение каждой стадии, чтобы видеть вклад каждого шага.

  python run_zit.py --prompt-file p.txt --negative-file n.txt --lora 0|1 --tag name
"""
import argparse, json, os, sys, time, urllib.request, uuid

SERVER = "http://127.0.0.1:8188"
WF = os.path.expanduser("~/comfyui/user/default/workflows/ZIT-Face Detailer.json")
DISPLAY = {"Image Comparer (rgthree)", "PreviewImage", "Note", "MarkdownNote", "Reroute"}
PRIMITIVE = {"INT", "FLOAT", "STRING", "BOOLEAN"}


def get(path):
    return json.load(urllib.request.urlopen(SERVER + path, timeout=30))


def post(path, body):
    req = urllib.request.Request(SERVER + path, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=30))


def widget_inputs(spec):
    """Имена входов-виджетов в порядке, в каком они лежат в widgets_values."""
    out = []
    for group in ("required", "optional"):
        for name, val in (spec["input"].get(group) or {}).items():
            typ = val[0]
            opts = val[1] if len(val) > 1 and isinstance(val[1], dict) else {}
            if isinstance(typ, list) or typ in PRIMITIVE or typ == "COMBO":
                out.append(name)
                # у сидов фронтенд хранит лишнее значение «randomize/fixed»
                if opts.get("control_after_generate") or (typ == "INT" and name in ("seed", "noise_seed")):
                    out.append("__control__")
    return out


def to_api(wf, oi):
    nodes = {n["id"]: n for n in wf["nodes"]}
    links = {l[0]: l for l in wf["links"]}
    api = {}
    for nid, n in nodes.items():
        t = n["type"]
        if t in DISPLAY or t not in oi:
            continue
        inputs = {}
        names = widget_inputs(oi[t])
        vals = list(n.get("widgets_values") or [])
        if isinstance(vals, dict):  # некоторые ноды хранят словарь
            inputs.update(vals); vals = []
        for name, v in zip(names, vals):
            if name != "__control__":
                inputs[name] = v
        for inp in n.get("inputs") or []:
            if inp.get("link") is not None:
                l = links[inp["link"]]
                inputs[inp["name"]] = [str(l[1]), l[2]]
        api[str(nid)] = {"class_type": t, "inputs": inputs}
    return api, nodes


def ancestors(api, outs):
    keep, stack = set(), list(outs)
    while stack:
        k = stack.pop()
        if k in keep or k not in api:
            continue
        keep.add(k)
        for v in api[k]["inputs"].values():
            if isinstance(v, list) and len(v) == 2 and isinstance(v[0], str):
                stack.append(v[0])
    return {k: api[k] for k in keep}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--negative-file")
    ap.add_argument("--lora", type=float, default=0.0)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--tag", default="zit")
    ap.add_argument("--final-upscale", type=float, default=4.0)
    ap.add_argument("--base-only", action="store_true")
    ap.add_argument("--gguf", action="store_true")
    ap.add_argument("--face-prompt")
    ap.add_argument("--face-denoise", type=float)
    ap.add_argument("--face-sampler")
    ap.add_argument("--face-steps", type=int)
    ap.add_argument("--soft-pre-upscale", action="store_true")
    ap.add_argument("--grain", type=float, help="сила зерна FilmGrainFX, напр. 0.25")
    a = ap.parse_args()

    oi = get("/object_info")
    wf = json.load(open(WF))
    api, nodes = to_api(wf, oi)

    by_type = lambda t: [k for k, v in api.items() if v["class_type"] == t]
    # промпты: позитив и негатив опознаём по связям с KSampler#6
    ks = api["6"]
    pos, neg = ks["inputs"]["positive"][0], ks["inputs"]["negative"][0]
    api[pos]["inputs"]["text"] = open(a.prompt_file).read().strip()
    if a.negative_file:
        api[neg]["inputs"]["text"] = open(a.negative_file).read().strip()

    # SageAttention долой: UNET напрямую в LoRA
    for k in by_type("PathchSageAttentionKJ"):
        src = api[k]["inputs"]["model"]
        for v in api.values():
            for name, inp in v["inputs"].items():
                if inp == [k, 0]:
                    v["inputs"][name] = src
        del api[k]

    # GGUF Q8 вместо bf16: на 24 ГБ bf16-модель и энкодер вместе не влезают
    if a.gguf:
        for k in by_type("UNETLoader"):
            api[k] = {"class_type": "UnetLoaderGGUF", "inputs": {"unet_name": "z-image-turbo-Q8_0.gguf"}}
        for k in by_type("CLIPLoader"):
            api[k] = {"class_type": "CLIPLoaderGGUF",
                      "inputs": {"clip_name": "Qwen3-4B-Q8_0.gguf", "type": api[k]["inputs"]["type"]}}

        # VAE целиком на 1536×2048 даёт скачок памяти — декодируем плитками
        tiles = {"tile_size": 512, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8}
        for k in by_type("VAEDecode"):
            api[k] = {"class_type": "VAEDecodeTiled", "inputs": {**api[k]["inputs"], **tiles}}
        for k in by_type("VAEEncode"):
            api[k] = {"class_type": "VAEEncodeTiled", "inputs": {**api[k]["inputs"], **tiles}}

    lora = by_type("LoraLoader")[0]
    api[lora]["inputs"]["strength_model"] = a.lora
    api[lora]["inputs"]["strength_clip"] = a.lora
    if a.gguf:
        # У lenovo_z только ключи diffusion_model — на энкодер лора не действует.
        # LoraLoader держит энкодер (4.4 ГБ) до конца графа, потому что отдаёт
        # его вместе с моделью; ModelOnly отпускает энкодер после промптов.
        clip_src = api[lora]["inputs"]["clip"]
        for v in api.values():
            for name, inp in v["inputs"].items():
                if inp == [lora, 1]:
                    v["inputs"][name] = clip_src
        api[lora] = {"class_type": "LoraLoaderModelOnly",
                     "inputs": {"lora_name": api[lora]["inputs"]["lora_name"],
                                "strength_model": a.lora, "model": api[lora]["inputs"]["model"]}}

    seed = a.seed if a.seed is not None else int(time.time()) % 2**31
    for k in by_type("KSampler") + by_type("FaceDetailer"):
        api[k]["inputs"]["seed"] = seed

    # Отдельный промпт для лица: общий («sensor noise», «HDR glow») на увеличенном
    # лице превращается в россыпь блестящих точек на коже
    for k in by_type("FaceDetailer"):
        if a.face_prompt:
            api[k]["inputs"]["wildcard"] = open(a.face_prompt).read().strip()
        if a.face_denoise is not None:
            api[k]["inputs"]["denoise"] = a.face_denoise
        if a.face_sampler:
            api[k]["inputs"]["sampler_name"] = a.face_sampler
        if a.face_steps:
            api[k]["inputs"]["steps"] = a.face_steps

    # Remacri перед refine превращает шум матрицы в резкие точки, а FaceDetailer
    # раздувает их в «блёстки». Lanczos увеличивает без выдуманных деталей.
    if a.soft_pre_upscale:
        for k in by_type("CR Upscale Image"):
            if api[k]["inputs"]["image"][0] == "7":
                api[k] = {"class_type": "ImageScaleBy",
                          "inputs": {"image": ["7", 0], "upscale_method": "lanczos",
                                     "scale_by": api[k]["inputs"]["rescale_factor"]}}

    for k in by_type("CR Upscale Image"):
        if api[k]["inputs"].get("rescale_factor") == 4:
            api[k]["inputs"]["rescale_factor"] = a.final_upscale

    # сохраняем каждую стадию
    def save(src_node, name):
        sid = f"save_{name}"
        api[sid] = {"class_type": "SaveImage",
                    "inputs": {"images": [src_node, 0], "filename_prefix": f"{a.tag}/{name}"}}
        return sid
    outs = [save("7", "1_base"), save("41", "2_refine"),
            save(by_type("FaceDetailer")[0], "3_face"),
            save([k for k in by_type("CR Upscale Image") if api[k]["inputs"]["image"][0] != "7"][0], "4_upscaled")]
    # Зерно поверх финала: настоящий шум «камеры» без того, чтобы модель
    # рисовала его на коже точками (для этого «noise» убирается из промпта)
    if a.grain:
        api["grain"] = {"class_type": "FilmGrainFX", "inputs": {
            "image": [api[outs[3]]["inputs"]["images"][0], 0],
            "grain_amount": a.grain, "grain_size": 1.6, "grain_intensity": 0.55,
            "grain_density": 10.0, "grain_color": 0.3, "intensity_shadows": 1.0,
            "intensity_highlights": 0.6, "negative_noise_in_highlights": False,
            "preserve_original_color": True, "seed": seed}}
        outs.append(save("grain", "5_grain"))
    if a.base_only:
        outs = outs[:1]
    api = ancestors(api, outs)

    json.dump(api, open(f"/tmp/{a.tag}_api.json", "w"), ensure_ascii=False, indent=1)
    r = post("/prompt", {"prompt": api, "client_id": str(uuid.uuid4())})
    if "error" in r:
        print("ОШИБКА:", json.dumps(r, ensure_ascii=False, indent=1)[:3000]); sys.exit(1)
    pid = r["prompt_id"]
    print(f"поставлено в очередь: {pid}, seed {seed}, lora {a.lora}", flush=True)
    t0 = time.time()
    while True:
        h = get(f"/history/{pid}")
        if pid in h:
            st = h[pid].get("status", {})
            print(f"готово за {time.time()-t0:.0f} с, статус: {st.get('status_str')}")
            for msg in st.get("messages", []):
                if msg[0] == "execution_error":
                    print("ошибка:", json.dumps(msg[1], ensure_ascii=False)[:1500])
            for nid, o in h[pid].get("outputs", {}).items():
                for img in o.get("images", []):
                    print("  ", os.path.expanduser(f"~/comfyui/output/{img['subfolder']}/{img['filename']}"))
            break
        time.sleep(5)


if __name__ == "__main__":
    main()
