"""Apply 1-3 seeded imperfections (approved list) to every generated still -> assets/intro5/dirty/<name>.png"""
import glob, json, os, random, subprocess, sys
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
PY = os.path.expanduser("~/comfyui/.venv/bin/python"); PF = os.path.join(os.path.dirname(__file__), "postfx.py")
OPTS = [lambda r: {"flash": round(r.uniform(.35, .75), 2)}, lambda r: {"trails": round(r.uniform(.4, .8), 2), "trail_angle": r.choice([0, 15, 90, -20])},
        lambda r: {"noise": round(r.uniform(.3, .7), 2)}, lambda r: {"wb": r.choice(["green", "magenta", "cold"]), "wb_amt": round(r.uniform(.25, .5), 2)},
        lambda r: {"focus": [r.uniform(.3, .7), r.uniform(.3, .7), .25], "blur": r.choice([4, 6, 9])}, lambda r: {"ca": r.choice([3, 5, 8])},
        lambda r: {"jpeg": r.choice([12, 18, 25])}, lambda r: {"tilt": r.choice([-6, -3, 4, 7]), "crop": .9}]
for f in sorted(glob.glob(os.path.join(SRC, "*.png"))):
    n = os.path.basename(f); dst = os.path.join(OUT, n)
    if os.path.exists(dst) or "_ps2_" in n: continue
    r = random.Random(n); P = {"seed": r.randint(1, 999)}
    for o in r.sample(OPTS, r.choice([1, 2, 2, 3])): P.update(o(r))
    subprocess.run([PY, PF, f, dst, json.dumps(P)], check=False); print(n, P, flush=True)
