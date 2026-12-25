"""assets/gen/manifest.json: every generated asset with prompt, seed, time, status (pick/alt/reject/bank) and draft usage."""
import json, os, re
R = "~/films/madk1d"
log = json.load(open(f"{R}/assets/gen/LOG.json"))
picks = json.load(open(f"{R}/assets/pick/picks.json"))
tl = open(f"{R}/src/timeline.js").read()
rej = picks["_rejected"]
def draft_times(key):
    return [float(m) for m in re.findall(r"t0: ([\d.]+)[^\n]*" + re.escape(key), tl)] + \
           [float(m) for m in re.findall(r"t: ([\d.]+), img: P\('" + re.escape(key), tl)]
out = []
for e in log:
    n = e["name"]
    it = {k: e[k] for k in ("kind", "name", "prompt", "seed", "size", "sec", "ok")}
    it["file"] = os.path.relpath(e["file"], R) if e["file"] else None
    if e["kind"] == "img" and e["folder"] == "stills":
        base, sd = n.rsplit("_s", 1)
        if base in rej: it["status"] = "reject"; it["why"] = rej[base]
        elif picks.get(base) == int(sd): it["status"] = "pick"
        else: it["status"] = "alt"
        it["draft_t"] = draft_times(base) if it["status"] == "pick" else []
    elif e["folder"] == "sheets":
        sid = {"B01_sheet_parking_s5": "parking", "B03_sheet_room_s77": "room"}.get(n)
        it["status"] = "pick" if sid else ("reject" if n.startswith("B02") else "alt")
        if n.startswith("B02"): it["why"] = rej["B02_sheet_stairs"]
        if sid: it["sliced"] = f"assets/seq2/up/{sid}_cell_00..08.jpg (Remacri 4x)"; it["draft_t"] = draft_times(f"SEQ('{sid}')")
    else:
        it["status"] = "bank"
    out.append(it)
tot = {"stills_sec": round(sum(x["sec"] for x in log if x["kind"] == "img"), 1),
       "count": {"img": sum(1 for x in log if x["kind"] == "img")}}
json.dump({"totals": tot, "assets": out}, open(f"{R}/assets/gen/manifest.json", "w"), ensure_ascii=False, indent=1)
from collections import Counter
print(tot, Counter(x["status"] for x in out))
