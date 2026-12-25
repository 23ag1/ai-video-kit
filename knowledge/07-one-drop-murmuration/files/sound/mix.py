#!/usr/bin/env python3
"""Cue-driven mixer for "One Drop".
usage: python3 -I mix.py cues.json out.wav [--png out.png] [--music-wav-id]
cues.json:
{ "duration": 40, "sections":[{"name":"DROP","t0":0,"t1":9},...],
  "music": null | {"id":18,"start":90,"gain_db":0,"curve":[[t,dB],..]},     # optional Mixkit bed (candidates in music/cand)
  "master": {"lufs":-16, "tp":-1, "fade_out":0.5},
  "cues":[{"t":1.2,"type":"drop","strength":1.0,"variant":"a","pan":0, "dur":..., "seed":..}, ...]}
types: roomtone drop bloom brush wind flock creak swell drone bowl pluck land shimmer tick
 flock extra: density/pan/near = [[t_rel,v],...]; land extra: n, spread (cluster of soft landings);
 pluck extra: note (C D E F G A B), octave, style a|b|c; strength 1.0 = nominal level for that type, in linear amplitude."""
import json, os, subprocess, sys
import numpy as np
from scipy import signal
from scipy.io import wavfile
import pyloudnorm as pyln

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import synth
SR = synth.SR

# (mode, target dBFS pre-master, reverb send)   mode: peak of event / rms over the rendered event
LEVELS = {
    "roomtone": ("rms", -52, 0.0),
    "drop":     ("peak", -20, 0.10),
    "bloom":    ("peak", -28, 0.05),
    "brush":    ("peak", -31, 0.03),
    "wind":     ("rms", -41, 0.0),
    "flock":    ("rms", -38.5, 0.10),
    "creak":    ("peak", -29, 0.08),
    "swell":    ("rms", -36, 0.12),
    "drone":    ("rms", -43, 0.05),
    "bowl":     ("rms", -35, 0.40),
    "pluck":    ("peak", -25, 0.40),
    "land":     ("peak", -25, 0.12),
    "shimmer":  ("rms", -39, 0.45),
    "tick":     ("peak", -24, 0.08),
    "key":      ("peak", -37, 0.03),
    "enter":    ("peak", -31, 0.05),
    "crtburst": ("rms", -37, 0.08),
}


def render_cue(c, seed):
    ty = c["type"]
    v = c.get("variant", "a")
    dur = c.get("dur")
    if ty == "roomtone":
        return synth.room_tone(dur or 42, seed)
    if ty == "drop":
        return synth.ink_drop(v, seed)
    if ty == "bloom":
        return synth.ink_bloom(dur or 3.7, seed)
    if ty == "brush":
        return synth.brush(dur or 1.0, c.get("pressure", 0.5), c.get("dry", 0.2), seed, c.get("pan", 0.0))
    if ty == "wind":
        return synth.wind(dur or 10, seed)
    if ty == "flock":
        return synth.flock(dur or 13, seed, c.get("density"), c.get("pan_curve"), c.get("near"), c.get("spread", 0.5))
    if ty == "creak":
        return synth.paper_creak(dur or 1.4, seed)
    if ty == "swell":
        return synth.low_swell(dur or 7, seed, c.get("f0", 55.0))
    if ty == "drone":
        return synth.drone(dur or 30, seed, c.get("f0", 55.0))
    if ty == "bowl":
        return synth.gong(dur or 9, c.get("f0", 110.0), seed)
    if ty == "pluck":
        return synth.pluck(c.get("note", "A"), c.get("octave", 3), c.get("style", "a"), seed, c.get("t60", 4.5), dur or 5.5)
    if ty == "land":
        return synth.land_tap(v, seed)
    if ty == "shimmer":
        return synth.shimmer(dur or 1.8, seed, c.get("base", 880.0))
    if ty == "tick":
        return synth.tick(seed)
    if ty == "key":
        return synth.key_click(v, seed)
    if ty == "enter":
        return synth.key_click("b", seed, True)
    if ty == "crtburst":
        return synth.crt_burst(dur or 0.8, seed)
    raise ValueError("unknown cue type " + ty)


def expand(cues):
    """land clusters -> individual soft landings."""
    out = []
    rng = np.random.default_rng(99)
    for c in cues:
        if c["type"] == "land" and c.get("n", 1) > 1:
            n, sp = c["n"], c.get("spread", 0.6)
            for k in range(n):
                d = dict(c)
                d["n"] = 1
                d["t"] = c["t"] + rng.uniform(0, sp) ** 1.0
                d["strength"] = c.get("strength", 1.0) * rng.uniform(0.45, 1.0)
                d["variant"] = rng.choice(["a", "b", "c"])
                d["pan"] = float(np.clip(c.get("pan", 0.0) + rng.normal(0, 0.25), -1, 1))
                d["seed"] = int(rng.integers(1, 10 ** 6))
                out.append(d)
        else:
            out.append(c)
    return out


def make_ir(rng, t60=2.0, pre=0.012):
    n = int(t60 * 1.1 * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal((n, 2)) * np.exp(-6.9 * t / t60)[:, None]
    ir[: int(pre * SR)] = 0
    ir = signal.sosfilt(signal.butter(2, 4500, "lowpass", fs=SR, output="sos"), ir, axis=0)
    ir = signal.sosfilt(signal.butter(2, 150, "highpass", fs=SR, output="sos"), ir, axis=0)
    ir *= np.clip(t / 0.02, 0, 1)[:, None]
    return ir / np.sqrt((ir ** 2).sum(0, keepdims=True))


def load_music(m, total):
    p = os.path.join(HERE, "music", "cand", f"{m['id']}.mp3")
    r = subprocess.run(["/opt/homebrew/bin/ffmpeg", "-v", "error", "-ss", str(m.get("start", 0)), "-t", str(total + 1),
                        "-i", p, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    x = np.pad(x, ((0, max(0, int(total * SR) - len(x))), (0, 0)))[: int(total * SR)]
    x = signal.sosfilt(signal.butter(2, 45, "highpass", fs=SR, output="sos"), x, axis=0)
    return x


def curve_gain(pts, n):
    p = np.asarray(pts, float)
    return 10 ** (np.interp(np.arange(n) / SR, p[:, 0], p[:, 1]) / 20)


def true_peak_db(x):
    o = signal.resample_poly(x, 4, 1, axis=0)
    return 20 * np.log10(np.abs(o).max() + 1e-12)


def limit(x, ceil_db):
    """lookahead true-peak limiter (4x oversampled detection), iterated until under ceiling."""
    ceil = 10 ** (ceil_db / 20)
    for _ in range(6):
        o = signal.resample_poly(x, 4, 1, axis=0)
        pk = np.abs(o).max(1)
        pk = pk[: (len(pk) // 4) * 4].reshape(-1, 4).max(1)
        pk = np.pad(pk, (0, len(x) - len(pk)))
        need = np.minimum(1.0, ceil / np.maximum(pk, 1e-9))
        w = int(0.004 * SR)
        from scipy.ndimage import minimum_filter1d, uniform_filter1d
        g = minimum_filter1d(need, 2 * w + 1)
        g = uniform_filter1d(g, 2 * w + 1)
        x = x * g[:, None]
        if true_peak_db(x) <= ceil_db + 0.02:
            break
    return x


def mix(cfg, seed_base=1000):
    total = float(cfg["duration"])
    N = int(total * SR)
    dry = np.zeros((N, 2))
    wet = np.zeros((N, 2))
    fg = np.zeros(N)  # foreground env for ducking
    for i, c in enumerate(expand(cfg["cues"])):
        ty = c["type"]
        mode, tgt, send = LEVELS[ty]
        if "send" in c:
            send = c["send"]
        x = render_cue(c, c.get("seed", seed_base + i))
        if c.get("pan") is not None and ty not in ("brush",):
            x = x[:, 0:1] * 0 + x  # keep stereo
            pn = c["pan"]
            th = (pn + 1) * np.pi / 4
            m = x.mean(1)
            if ty in ("drop", "pluck", "land", "tick", "creak", "shimmer", "key", "enter"):
                x = np.stack([m * np.cos(th), m * np.sin(th)], 1) * np.sqrt(2)
        lvl = np.abs(x).max() if mode == "peak" else np.sqrt(np.mean(x ** 2))
        g = 10 ** (tgt / 20) / (lvl + 1e-12) * float(c.get("strength", 1.0)) * 10 ** (c.get("gain_db", 0) / 20)
        x = x * g
        if "fade_in" in c or "fade_out" in c:
            x = synth.fade(x, c.get("fade_in", 0.0), c.get("fade_out", 0.0))
        s0 = int(c["t"] * SR)
        if s0 >= N:
            continue
        e = min(N, s0 + len(x))
        dry[s0:e] += x[: e - s0]
        wet[s0:e] += send * x[: e - s0]
        if ty not in ("roomtone", "wind", "drone"):
            fg[s0:e] = np.maximum(fg[s0:e], np.abs(x[: e - s0]).max(1))
    rng = np.random.default_rng(5)
    ir = make_ir(rng)
    wetc = np.stack([signal.fftconvolve(wet[:, k], ir[:, k])[:N] for k in range(2)], 1)
    mus = np.zeros((N, 2))
    m = cfg.get("music")
    if m:
        mus = load_music(m, total)
        mus *= 10 ** (-34 / 20) / np.sqrt(np.mean(mus ** 2))
        mus *= curve_gain(m.get("curve", [[0, -90], [2, -60], [7, -3], [30, 0], [total, -30]]), N)[:, None]
        mus *= 10 ** (m.get("gain_db", 0) / 20)
        # duck 3 dB max under foreground events
        env = np.zeros(N // 240 + 1)
        f24 = fg[: len(env) * 240].reshape(-1, 240).max(1) if N % 240 == 0 else np.pad(fg, (0, len(env) * 240 - N)).reshape(-1, 240).max(1)
        a, r = 1 - np.exp(-1 / (0.03 * 200)), 1 - np.exp(-1 / (0.7 * 200))
        y = 0.0
        for k, v in enumerate(f24):
            y += (a if v > y else r) * (v - y)
            env[k] = y
        edb = 20 * np.log10(env + 1e-6)
        red = np.clip((edb + 45) / 15, 0, 1) * 3
        dg = 10 ** (-np.interp(np.arange(N) / 200 / 240 * 240, np.arange(len(red)) * 240 / SR * SR / SR, red) / 20) if False else \
            10 ** (-np.interp(np.arange(N) / SR, np.arange(len(red)) * 240 / SR, red) / 20)
        mus *= dg[:, None]
    mixd = dry + wetc + mus
    ms = cfg.get("master", {})
    mixd = signal.sosfilt(signal.butter(2, 20, "highpass", fs=SR, output="sos"), mixd, axis=0)
    mixd = synth.fade(mixd, 0.05, ms.get("fade_out", 0.5))
    target = ms.get("lufs", -16.0)
    ceil = ms.get("tp", -1.0)
    meter = pyln.Meter(SR)
    for _ in range(4):
        L = meter.integrated_loudness(mixd)
        mixd = mixd * 10 ** ((target - L) / 20)
        mixd = limit(mixd, ceil)
    stems = dict(dry=dry, wet=wetc, music=mus)
    return mixd, stems


def write24(path, x):
    tmp = path + ".f32.wav"
    wavfile.write(tmp, SR, x.astype(np.float32))
    subprocess.run(["/opt/homebrew/bin/ffmpeg", "-y", "-v", "error", "-i", tmp, "-c:a", "pcm_s24le", path], check=True)
    os.remove(tmp)


def measure(path):
    r = subprocess.run(["/opt/homebrew/bin/ffmpeg", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    t = r.stderr.split("Summary:")[-1]
    return t


def plot(cfg, x, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    total = cfg["duration"]
    colors = dict(roomtone="gray", drop="k", bloom="C0", brush="C1", wind="C2", flock="C3", creak="C4", swell="C5", drone="C6",
                  bowl="C7", pluck="C8", land="C9", shimmer="m", tick="r")
    fig, ax = plt.subplots(3, 1, figsize=(16, 9), sharex=True, gridspec_kw=dict(height_ratios=[1, 2.4, 1]))
    t = np.arange(len(x)) / SR
    ax[0].plot(t[::24], x[::24, 0], lw=0.3)
    ax[0].plot(t[::24], x[::24, 1], lw=0.3, alpha=0.6)
    ax[0].set_ylim(-1, 1)
    f, tt, S = signal.spectrogram(x.mean(1), SR, nperseg=4096, noverlap=3072)
    ax[1].pcolormesh(tt, f, 10 * np.log10(S + 1e-14), vmin=-130, vmax=-50, shading="auto")
    ax[1].set_yscale("symlog", linthresh=500)
    ax[1].set_ylim(30, 14000)
    for sct in cfg.get("sections", []):
        for a in ax:
            a.axvline(sct["t0"], color="w" if a is ax[1] else "k", lw=1.5, ls="-", alpha=0.7)
        ax[0].text(sct["t0"] + 0.1, 0.8, sct["name"], fontsize=9, weight="bold")
    seen = set()
    for c in expand(cfg["cues"]):
        col = colors.get(c["type"], "w")
        ax[1].axvline(c["t"], color=col, lw=0.6, alpha=0.8)
        if c["type"] in ("drop", "pluck", "tick", "shimmer", "bowl", "swell", "creak", "flock", "bloom") and (c["type"], round(c["t"])) not in seen:
            seen.add((c["type"], round(c["t"])))
            ax[1].text(c["t"], 9000 if hash(c["type"]) % 2 else 5000, c["type"], color=col, fontsize=7, rotation=90, va="top")
    # 0.4 s RMS (unweighted) as a loudness-shape guide
    w = int(0.4 * SR)
    r = np.sqrt(np.convolve((x ** 2).mean(1), np.ones(w) / w, "same"))
    ax[2].plot(t[::480], 20 * np.log10(r[::480] + 1e-7))
    ax[2].set_ylim(-80, -10)
    ax[2].set_ylabel("RMS 0.4s dBFS (unweighted)")
    ax[2].grid(alpha=0.3)
    ax[2].set_xlim(0, total)
    fig.tight_layout()
    fig.savefig(path, dpi=70)


if __name__ == "__main__":
    cfgp, outp = sys.argv[1], sys.argv[2]
    cfg = json.load(open(cfgp))
    x, st = mix(cfg)
    write24(outp, x)
    if "--png" in sys.argv:
        plot(cfg, x, sys.argv[sys.argv.index("--png") + 1])
    print(measure(outp))
