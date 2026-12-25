#!/usr/bin/env python
"""QA analysis of the 60 fps music video (JPG frames) against web20 audio/sync.
Analyse only: never writes to the frames or any video code. Re-runnable: `python analyze.py`.
Per-frame thumbnails/features are cached in qa4/final/cache/ keyed by (mtime, size) of each
symlink TARGET, so only re-rendered frames are decoded again.
"""
import argparse, glob, json, os, re, subprocess, sys, time
from multiprocessing import Pool
import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning)
import cv2
import numpy as np

cv2.setNumThreads(1)
FPS = 60.0
W, H = 320, 180
HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES_DIR = "~/films/showcase/render6/full13"
AUDIO = "~/films/showcase/music/user/web20.wav"
SYNC = "~/films/showcase/music/user/web20.sync.json"
FFMPEG = "/opt/homebrew/bin/ffmpeg"
SECTIONS = [(0.0, 15.28), (15.28, 30.0), (30.0, 45.77), (45.77, 60.07), (60.07, 1e9)]
SECTION_NAMES = ["0-15.28", "15.28-30.0", "30.0-45.77", "45.77-60.07", "60.07-83.9"]
WIN_LO, WIN_HI = -2, 1          # allowed (visual frame - audio frame) offset
LUMA_BINS, COLOR_BINS = 64, 8


# ----------------------------------------------------------------------------- helpers
def tc(f):
    """frame index -> mm:ss.ff (ff = frame within the second, 00..59)"""
    s, ff = divmod(int(f), 60)
    return f"{s // 60:02d}:{s % 60:02d}.{ff:02d}"


def tcf(t):
    return tc(int(round(t * FPS)))


def section_of(t):
    for i, (a, b) in enumerate(SECTIONS):
        if a <= t < b:
            return i
    return len(SECTIONS) - 1


# ----------------------------------------------------------------------------- 1. decode
def _decode(path):
    img = cv2.imread(path, cv2.IMREAD_REDUCED_COLOR_4)      # 480x270, fast JPEG DCT scaling
    if img is None:
        return None
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    edges = cv2.Canny(blur, 60, 150) > 0
    q = (img // (256 // COLOR_BINS)).astype(np.int32)
    idx = (q[..., 0] * COLOR_BINS + q[..., 1]) * COLOR_BINS + q[..., 2]
    chist = np.bincount(idx.ravel(), minlength=COLOR_BINS ** 3).astype(np.uint16)
    lhist = np.bincount((gray // (256 // LUMA_BINS)).ravel(), minlength=LUMA_BINS).astype(np.uint16)
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2Lab).reshape(-1, 3).astype(np.float32).mean(0)
    lab[1:] -= 128.0                                          # a,b centred on 0
    return gray, np.packbits(edges.ravel()), chist, lhist, lab


def load_features(frames_dir, cache_dir, use_cache=True, jobs=8):
    files = sorted(glob.glob(os.path.join(frames_dir, "[0-9][0-9][0-9][0-9][0-9].jpg")))
    n = len(files)
    keys = np.zeros((n, 2), np.int64)
    src = []
    for i, f in enumerate(files):
        rp = os.path.realpath(f)
        try:
            st = os.stat(rp)
            keys[i] = (st.st_mtime_ns, st.st_size)
        except OSError:
            keys[i] = (-1, -1)
        src.append(os.path.basename(os.path.dirname(rp)))
    os.makedirs(cache_dir, exist_ok=True)
    cpath = os.path.join(cache_dir, "features.npz")
    gray = np.zeros((n, H, W), np.uint8)
    edges = np.zeros((n, H * W // 8), np.uint8)
    chist = np.zeros((n, COLOR_BINS ** 3), np.uint16)
    lhist = np.zeros((n, LUMA_BINS), np.uint16)
    lab = np.zeros((n, 3), np.float32)
    todo = np.ones(n, bool)
    if use_cache and os.path.exists(cpath):
        try:
            c = np.load(cpath)
            m = min(n, len(c["keys"]))
            ok = (c["keys"][:m] == keys[:m]).all(1) & (keys[:m, 0] >= 0)
            gray[:m][ok], edges[:m][ok], chist[:m][ok] = c["gray"][:m][ok], c["edges"][:m][ok], c["chist"][:m][ok]
            lhist[:m][ok], lab[:m][ok] = c["lhist"][:m][ok], c["lab"][:m][ok]
            todo[:m] = ~ok
            todo[m:] = True
        except Exception as e:
            print("cache unreadable, recomputing:", e)
    idxs = np.nonzero(todo)[0]
    print(f"frames: {n}, to decode: {len(idxs)} (cached {n - len(idxs)})")
    if len(idxs):
        t0 = time.time()
        with Pool(jobs) as p:
            res = p.map(_decode, [files[i] for i in idxs], chunksize=16)
        for i, r in zip(idxs, res):
            if r is None:
                print("  unreadable frame", files[i]); continue
            gray[i], edges[i], chist[i], lhist[i], lab[i] = r
        print(f"decoded in {time.time() - t0:.1f}s")
        np.savez(cpath, keys=keys, gray=gray, edges=edges, chist=chist, lhist=lhist, lab=lab)
    return dict(files=files, src=src, gray=gray, edges=edges, chist=chist, lhist=lhist, lab=lab, n=n)


# ----------------------------------------------------------------------------- 2. visual metrics + classification
def tv(a, b):
    return 0.5 * np.abs(a - b).sum(-1)


def visual_metrics(d):
    from scipy.ndimage import median_filter
    n = d["n"]
    g = d["gray"]
    mad = np.zeros(n)
    for i in range(1, n):
        mad[i] = np.abs(g[i].astype(np.int16) - g[i - 1]).mean()
    ch = d["chist"].astype(np.float32)
    ch /= np.maximum(ch.sum(1, keepdims=True), 1)
    hd = np.zeros(n)
    hd[1:] = tv(ch[1:], ch[:-1])
    e = np.unpackbits(d["edges"], axis=1)
    ed = np.zeros(n)
    ed[1:] = (e[1:] != e[:-1]).mean(1) * 100
    mm = median_filter(mad, 61, mode="nearest")
    me = median_filter(ed, 61, mode="nearest")
    score = np.maximum(np.log((mad + 0.5) / (mm + 0.5)), np.log((ed + 0.3) / (me + 0.3)))
    score[0] = 0
    lh = d["lhist"].astype(np.float32)
    lh /= np.maximum(lh.sum(1, keepdims=True), 1)
    # dominant hue of the saturated pixels, from the 8x8x8 BGR histogram bin centres
    q = (np.arange(COLOR_BINS ** 3)); b_, g_, r_ = (q // 64) % 8, (q // 8) % 8, q % 8
    rgb = np.stack([r_, g_, b_], 1) * 32 + 16
    hsv = cv2.cvtColor(rgb.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(np.float32)
    sat_ok = (hsv[:, 1] > 70) & (hsv[:, 2] > 50)
    th_ = hsv[:, 0] * 2 * np.pi / 180.0
    wgt = ch * sat_ok[None, :]
    sat_frac = wgt.sum(1)
    vec = (wgt * np.exp(1j * th_)[None, :]).sum(1)
    hue_ang = np.angle(vec)
    hue_coh = np.abs(vec) / np.maximum(sat_frac, 1e-6)
    return dict(mad=mad, hd=hd, ed=ed, score=score, roll_mad=mm, ch=ch, lh=lh,
                luma=d["gray"].mean((1, 2)), lab=d["lab"], sat_frac=sat_frac, hue_ang=hue_ang, hue_coh=hue_coh)


def classify(d, m):
    from skimage.filters import threshold_otsu
    n = d["n"]
    mad, hd, ed, sc, ch = m["mad"], m["hd"], m["ed"], m["score"], m["ch"]
    big = hd[hd > 0.1]
    thr_cut = float(np.clip(threshold_otsu(big), 0.35, 0.70)) if len(big) > 10 else 0.5
    thr_static = float(max(np.percentile(mad[1:], 25), 0.05))
    mad_floor = float(np.percentile(mad[1:], 50))                    # a HIT must also move more than the median frame
    cand = (hd < thr_cut) & (mad > mad_floor)
    thr_hit = float(np.percentile(sc[cand], 90)) if cand.sum() else 2.0
    cls = np.array(["-"] * n, dtype=object)
    sub = np.array([""] * n, dtype=object)
    cls[mad < thr_static] = "STATIC"
    cls[0] = "-"
    cutlike = np.nonzero(hd >= thr_cut)[0]
    ret = set()
    for i in cutlike:                      # transient (flash/inversion): the frame that jumps back is a RETURN
        for j in range(i + 1, min(i + 4, n)):
            if hd[j] >= thr_cut * 0.8 and tv(ch[i - 1], ch[j]) < 0.3 * hd[i]:
                ret.add(j); break
    flash = {}
    for i in cutlike:
        if i in ret:
            cls[i], sub[i] = "RETURN", "return"
        else:
            back = any(tv(ch[i - 1], ch[j]) < 0.3 * hd[i] for j in range(i + 1, min(i + 4, n)) if hd[j] >= thr_cut * 0.8)
            if back:
                cls[i], sub[i] = "HIT", "flash"
            else:
                cls[i], sub[i] = "CUT", "cut"
    hit = (hd < thr_cut) & (sc >= thr_hit) & (mad > mad_floor)
    for i in np.nonzero(hit)[0]:
        cls[i], sub[i] = "HIT", "spike"
    th = dict(cut_hist_tv=thr_cut, hit_score=thr_hit, hit_mad_floor=mad_floor, static_mad=thr_static)
    return cls, sub, th


# ----------------------------------------------------------------------------- 3. inversions / hue flips
def find_inversions(d, m):
    n = d["n"]
    lh, luma, ch, lab = m["lh"], m["luma"], m["ch"], m["lab"]
    g = d["gray"].reshape(n, -1).astype(np.float32)
    ab = lab[:, 1:]
    chroma = np.hypot(ab[:, 0], ab[:, 1])
    ang = np.arctan2(ab[:, 1], ab[:, 0])
    inv, hue = [], []

    def mirrored(i, r):
        if abs(luma[i] - luma[r]) <= 25: return False
        plain = tv(lh[i], lh[r]); mir = tv(lh[i], lh[r][::-1])
        if plain > 0.3 and mir < 0.45 * plain: return True          # luma histogram is mirrored
        c = np.corrcoef(g[i], g[r])[0, 1]                          # or pixels anti-correlated
        return bool(np.isfinite(c) and c < -0.3)

    def angdiff(a, b):
        return abs((a - b + np.pi) % (2 * np.pi) - np.pi)

    sf, ha, hc = m["sat_frac"], m["hue_ang"], m["hue_coh"]

    def hue_flipped(i, r):
        return (sf[i] > 0.03 and sf[r] > 0.03 and hc[i] > 0.35 and hc[r] > 0.35
                and angdiff(ha[i], ha[r]) > np.deg2rad(120))

    for kind, test, store in (("inversion", mirrored, inv), ("hue_flip", hue_flipped, hue)):
        i = 1
        while i < n - 2:
            done = False
            for L in (3, 2, 1):
                b, a = i - 1, i + L
                if a >= n: continue
                if tv(ch[b], ch[a]) > 0.35:                        # must return to (about) the pre-state
                    continue
                if all(test(k, b) and test(k, a) for k in range(i, i + L)):
                    c = np.corrcoef(g[i], g[b])[0, 1]
                    store.append(dict(start=i, end=i + L - 1, len=L, kind=kind,
                                      luma_before=float(luma[b]), luma_in=float(luma[i]),
                                      pixcorr=float(c) if np.isfinite(c) else None,
                                      angle_deg=float(np.rad2deg(angdiff(ha[i] if kind == "hue_flip" else ang[i], ha[b] if kind == "hue_flip" else ang[b]))),
                                      t=i / FPS))
                    i += L; done = True; break
            if not done: i += 1
    return inv, hue


# ----------------------------------------------------------------------------- 4. audio
def _tv(x):
    return float(x["t"]) if isinstance(x, dict) else float(x)


def load_sync(path):
    s = json.load(open(path))
    ev = []

    def add(kind, items, label=None):
        for x in items:
            t = _tv(x)
            st = x.get("strength") if isinstance(x, dict) else None
            lab = label or (x.get("text") if isinstance(x, dict) and x.get("text") else kind)
            ev.append(dict(t=t, kind=kind, label=str(lab), sync_strength=st))

    add("kick", s.get("kicks_precise", []), "kick")
    add("snare", s.get("snares_precise", []), "snare")
    for w in s.get("words_precise", []):
        ev.append(dict(t=_tv(w), kind="word", label=str(w.get("text", "?")) if isinstance(w, dict) else "?", sync_strength=None))
    for key in ("ha_syllables", "ha2_syllables", "ha3_syllables", "ha4_syllables"):
        v = s.get(key)
        if not v: continue
        items = None
        if isinstance(v, dict):
            for k in v:
                if k.startswith("primary") and isinstance(v[k], list):
                    items = v[k]; break
            if items is None and isinstance(v.get("candidates"), list):
                items = v["candidates"]
        elif isinstance(v, list):
            items = v
        if items: add("ha", items, key.split("_")[0])
    ev.sort(key=lambda e: e["t"])
    return ev, s


def librosa_onsets(audio, sync_events):
    import librosa
    y, sr = librosa.load(audio, sr=22050, mono=True)
    hop = 128
    env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, n_fft=512, n_mels=64, lag=1, max_size=3)
    norm = float(np.percentile(env, 99)) or 1.0
    envn = env / norm
    pk = librosa.onset.onset_detect(onset_envelope=envn, sr=sr, hop_length=hop, backtrack=False,
                                    pre_max=int(0.03 * sr / hop), post_max=int(0.03 * sr / hop),
                                    pre_avg=int(0.1 * sr / hop), post_avg=int(0.1 * sr / hop),
                                    delta=0.08, wait=int(0.04 * sr / hop))
    ts = librosa.frames_to_time(pk, sr=sr, hop_length=hop)
    st = envn[pk]
    # systematic lag of the flux peak vs the precise kicks (flux peaks a little after the true attack)
    kt = np.array([e["t"] for e in sync_events if e["kind"] == "kick"])
    lags = []
    for t in kt:
        j = np.argmin(np.abs(ts - t)) if len(ts) else None
        if j is not None and abs(ts[j] - t) < 0.05: lags.append(ts[j] - t)
    lag = float(np.median(lags)) if lags else 0.0
    if abs(lag) > 0.03: lag = 0.0
    ts = ts - lag
    return dict(t=ts, strength=st, env=envn, hop_s=hop / sr, lag_s=lag, dur=len(y) / sr)


def env_at(a, t, win=0.02):
    i0 = int(max(0, (t - win) / a["hop_s"])); i1 = int((t + win) / a["hop_s"]) + 1
    return float(a["env"][i0:i1].max()) if i1 > i0 and i0 < len(a["env"]) else 0.0


def build_audio_events(sync_events, a):
    st = np.array([e["t"] for e in sync_events])
    for e in sync_events:
        e["onset_strength"] = round(env_at(a, e["t"]), 3)
        e["in_sync"] = True
    thr30 = float(np.percentile(a["strength"], 70)) if len(a["strength"]) else 1.0
    extra = []
    for t, s in zip(a["t"], a["strength"]):
        near = len(st) and np.abs(st - t).min() < 0.035
        if near: continue
        extra.append(dict(t=float(t), kind="onset", label="onset", sync_strength=None,
                          onset_strength=round(float(s), 3), in_sync=False))
    ev = sorted(sync_events + extra, key=lambda e: e["t"])
    for e in ev:
        e["frame"] = int(round(e["t"] * FPS))
        e["strong"] = e["kind"] in ("kick", "snare", "word", "ha") or (e["kind"] == "onset" and e["onset_strength"] >= thr30)
    return ev, thr30


# ----------------------------------------------------------------------------- 5. sync report
def visual_events(cls, sub, m):
    """Group CUT/HIT frames (gap<=1) into events. start = first frame, peak = strongest frame."""
    n = len(cls)
    idx = [i for i in range(n) if cls[i] in ("CUT", "HIT")]
    groups = []
    for i in idx:
        if groups and i - groups[-1][-1] <= 1: groups[-1].append(i)
        else: groups.append([i])
    out = []
    for gp in groups:
        mag = [m["hd"][i] * 3 + max(m["score"][i], 0) for i in gp]
        pk = gp[int(np.argmax(mag))]
        kinds = {sub[i] for i in gp}
        out.append(dict(start=gp[0], end=gp[-1], peak=pk, frames=gp, n=len(gp),
                        cls="CUT" if "cut" in kinds else "HIT", sub=sub[gp[0]],
                        mag=float(max(mag)), hd=float(m["hd"][pk]), mad=float(m["mad"][pk]), score=float(m["score"][pk])))
    return out


def sync_report(vevents, aev, cls, m):
    af = np.array([e["frame"] for e in aev])
    vframes = np.array(sorted(i for i in range(len(cls)) if cls[i] in ("CUT", "HIT")))
    off_beat = []
    for v in vevents:
        best = None; hit = False
        for f in {v["start"], v["peak"]}:
            offs = f - af
            inw = np.nonzero((offs >= WIN_LO) & (offs <= WIN_HI))[0]
            if len(inw): hit = True; break
        if hit: continue
        offs = v["start"] - af
        j = int(np.argmin(np.abs(offs)))
        off = int(offs[j]); e = aev[j]
        dist = (WIN_LO - off) if off < WIN_LO else (off - WIN_HI)
        off_beat.append(dict(frame=v["start"], t=v["start"] / FPS, cls=v["cls"], sub=v["sub"], n=v["n"], peak=v["peak"],
                             offset=off, dist_out=int(dist), nearest_kind=e["kind"], nearest_label=e["label"],
                             nearest_t=e["t"], nearest_frame=e["frame"], mag=v["mag"], hd=v["hd"], mad=v["mad"],
                             severity=v["mag"] * min(dist, 6)))
    missed = []
    for e in aev:
        if not e["strong"]: continue
        a = e["frame"]
        inw = vframes[(vframes >= a + WIN_LO) & (vframes <= a + WIN_HI)]
        if len(inw): continue
        j = int(np.argmin(np.abs(vframes - a))) if len(vframes) else None
        nv = int(vframes[j]) - a if j is not None else None
        lo, hi = max(a - 2, 0), min(a + 2, len(cls) - 1)
        w = {"kick": 1.0, "snare": 0.8, "ha": 0.9, "word": 0.6, "onset": 0.5}[e["kind"]]
        missed.append(dict(frame=a, t=e["t"], kind=e["kind"], label=e["label"], strength=e["onset_strength"],
                           sync_strength=e["sync_strength"], nearest_visual_offset=nv,
                           local_mad=float(m["mad"][lo:hi + 1].max()), severity=w * (0.3 + e["onset_strength"])))
    return off_beat, missed


# ----------------------------------------------------------------------------- 6. static stretches
def static_report(m, th, cls, aev, src):
    n = len(cls)
    mad = m["mad"]
    low = mad < th["static_mad"]
    low[0] = low[1] if n > 1 else False
    # tolerate tiny blips (<=2 frames)
    idx = np.nonzero(low)[0]
    runs = []
    for i in idx:
        if runs and i - runs[-1][1] <= 3: runs[-1][1] = i
        else: runs.append([i, i])
    at = np.array([e["t"] for e in aev]); strong = np.array([e["strong"] for e in aev])
    out = []
    for s, e in runs:
        dur = (e - s + 1) / FPS
        if dur < 0.5: continue
        inside = (at >= s / FPS) & (at < (e + 1) / FPS)
        k = int(inside.sum()); ks = int((inside & strong).sum())
        rate = k / dur
        if dur <= 0.8 and ks < 2: continue                       # 0.5..0.8 s only counts while onsets keep happening
        srcs = sorted(set(src[s:e + 1]))
        out.append(dict(start=int(s), end=int(e), t0=s / FPS, t1=(e + 1) / FPS, dur=dur, onsets=k, strong_onsets=ks,
                        onset_rate=rate, mean_luma=float(m["luma"][s:e + 1].mean()),
                        mean_mad=float(mad[s:e + 1].mean()), src=srcs,
                        severity=dur * (1 + ks)))
    return out


# ----------------------------------------------------------------------------- 7. strips (ffmpeg xstack)
def make_strip(args):
    files, out, w, h = args
    cmd = [FFMPEG, "-y", "-v", "error"]
    for f in files: cmd += ["-i", f]
    sc = ";".join(f"[{i}:v]scale={w}:{h}[s{i}]" for i in range(len(files)))
    lay = "|".join(f"{i * w}_0" for i in range(len(files)))
    ins = "".join(f"[s{i}]" for i in range(len(files)))
    cmd += ["-filter_complex", f"{sc};{ins}xstack=inputs={len(files)}:layout={lay}[o]", "-map", "[o]",
            "-frames:v", "1", "-q:v", "4", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    return out, r.returncode, r.stderr[-200:]


def build_strips(d, static, off_beat, out_dir, nstrips=15):
    from multiprocessing.pool import ThreadPool
    sdir = os.path.join(out_dir, "strips")
    os.makedirs(sdir, exist_ok=True)
    for f in glob.glob(os.path.join(sdir, "*.jpg")): os.remove(f)
    n = d["n"]; jobs = []; meta = {"static": [], "offbeat": []}
    ws = sorted(static, key=lambda s: -s["severity"])[:nstrips]
    for k, s in enumerate(ws, 1):
        fr = [int(round(x)) for x in np.linspace(s["start"], s["end"], 7)]
        o = os.path.join(sdir, f"static_{k:02d}_f{s['start']:05d}-{s['end']:05d}.jpg")
        jobs.append(([d["files"][i] for i in fr], o, 256, 144)); meta["static"].append((o, fr, s))
    wo = sorted(off_beat, key=lambda s: -s["severity"])[:nstrips]
    for k, s in enumerate(wo, 1):
        fr = [min(max(s["frame"] + dd, 0), n - 1) for dd in range(-3, 4)]
        o = os.path.join(sdir, f"offbeat_{k:02d}_f{s['frame']:05d}.jpg")
        jobs.append(([d["files"][i] for i in fr], o, 256, 144)); meta["offbeat"].append((o, fr, s))
    with ThreadPool(8) as p:
        for o, rc, err in p.imap_unordered(make_strip, jobs):
            if rc: print("ffmpeg failed", o, err)
    return meta


# ----------------------------------------------------------------------------- 8. timeline plot
def plot_timeline(path, m, cls, aev, a, static, inv, hue, vevents, dur):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rows = int(np.ceil(dur / 15.0))
    bg, fg, grid = "#12141a", "#d8dbe2", "#2a2e38"
    fig, axs = plt.subplots(rows, 1, figsize=(30, 3.3 * rows), facecolor=bg)
    axs = np.atleast_1d(axs)
    n = len(cls); t = np.arange(n) / FPS
    curve = np.log1p(m["mad"]); curve = curve / max(curve.max(), 1e-6)
    col = {"kick": "#ff5a4d", "snare": "#ffb02e", "word": "#4aa3ff", "ha": "#c77dff", "onset": "#6fd18b"}
    for r, ax in enumerate(axs):
        t0, t1 = r * 15.0, min((r + 1) * 15.0, dur)
        ax.set_facecolor(bg); ax.set_xlim(t0, r * 15.0 + 15.0); ax.set_ylim(-0.62, 1.12)
        for s in static:
            if s["t1"] > t0 and s["t0"] < t1:
                ax.axvspan(s["t0"], s["t1"], ymin=0, ymax=1, color="#2fb36b", alpha=0.22, lw=0)
        sel = (t >= t0) & (t <= t1 + 0.05)
        ax.fill_between(t[sel], 0, curve[sel], color="#6c8cff", alpha=0.55, lw=0, step="mid")
        ax.plot(t[sel], np.clip(m["hd"][sel], 0, 1), color="#ffffff", lw=0.5, alpha=0.5)
        for v in vevents:
            tt = v["start"] / FPS
            if t0 <= tt <= t1:
                if v["cls"] == "CUT": ax.plot(tt, 1.06, marker="v", color="#ff3b6b", ms=5, lw=0)
                else: ax.plot(tt, 1.06, marker="o", color="#ffd23f", ms=3, lw=0)
        for iv in inv:
            if t0 <= iv["t"] <= t1: ax.axvline(iv["t"], ymin=0.55, ymax=1, color="#ff00e5", lw=2)
        for hv in hue:
            if t0 <= hv["t"] <= t1: ax.axvline(hv["t"], ymin=0.55, ymax=1, color="#00e5ff", lw=1.2, ls=":")
        lanes = {"kick": (-0.12, -0.02), "snare": (-0.24, -0.14), "word": (-0.36, -0.26), "ha": (-0.48, -0.38), "onset": (-0.60, -0.50)}
        for e in aev:
            if t0 <= e["t"] <= t1:
                lo, hi = lanes[e["kind"]]
                ax.plot([e["t"], e["t"]], [lo, hi if e["strong"] else (lo + hi) / 2], color=col[e["kind"]], lw=1.0 if e["strong"] else 0.5)
        ax.tick_params(colors=fg, labelsize=8)
        for sp in ax.spines.values(): sp.set_color(grid)
        ax.set_xticks(np.arange(r * 15, r * 15 + 15.01, 1.0)); ax.set_xticklabels([f"{int(x)//60}:{int(x)%60:02d}" for x in np.arange(r * 15, r * 15 + 15.01, 1.0)])
        ax.set_yticks([-0.07, -0.19, -0.31, -0.43, -0.55, 0.5]); ax.set_yticklabels(["kick", "snare", "word", "ha", "onset", "change"], fontsize=7, color=fg)
        ax.grid(axis="x", color=grid, lw=0.4)
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color="#6c8cff", lw=6, alpha=0.6, label="log change (luma diff)"),
         Line2D([], [], color="white", lw=1, label="colour-hist jump"),
         Line2D([], [], marker="v", color="#ff3b6b", lw=0, label="CUT"), Line2D([], [], marker="o", color="#ffd23f", lw=0, label="HIT"),
         Line2D([], [], color="#ff00e5", lw=2, label="inversion"), Line2D([], [], color="#00e5ff", ls=":", label="hue flip"),
         Line2D([], [], color="#2fb36b", lw=6, alpha=0.4, label="STATIC")]
    axs[0].legend(handles=h, loc="upper right", ncol=7, fontsize=8, facecolor=bg, labelcolor=fg, edgecolor=grid)
    fig.tight_layout(pad=0.6)
    fig.savefig(path, dpi=70, facecolor=bg)
    plt.close(fig)


# ----------------------------------------------------------------------------- 9. markdown
def tcr(f0, f1=None):
    return f"{tc(f0)} f{f0}" if f1 is None else f"{tc(f0)}-{tc(f1 + 1)} f{f0}-{f1}"


def md_table(head, rows):
    if not rows: return "_none_\n"
    s = "| " + " | ".join(head) + " |\n|" + "|".join("---" for _ in head) + "|\n"
    return s + "\n".join("| " + " | ".join(str(c) for c in r) + " |" for r in rows) + "\n"


def write_md(path, ctx):
    L = []
    P = L.append
    sec = ctx["sections"]
    P("# QA report: web20 / render6/full13\n")
    P(f"Generated {time.strftime('%Y-%m-%d %H:%M:%S')}. Frames: {ctx['n']} ({ctx['n'] / FPS:.2f} s), audio {ctx['dur']:.2f} s. "
      f"Visual event is intended 1 frame BEFORE the audio transient; allowed offset (visual frame - audio frame) = {WIN_LO}..{WIN_HI}.\n")
    P("## Thresholds (taken from the data distribution)\n")
    th = ctx["thr"]
    P(md_table(["parameter", "value", "meaning"], [
        ["cut_hist_tv", f"{th['cut_hist_tv']:.3f}", "colour-histogram total-variation jump vs previous frame (Otsu on jumps >0.1, clamped 0.35..0.70) => CUT, or HIT/flash if the picture returns within 3 frames"],
        ["hit_score", f"{th['hit_score']:.2f}", "log-ratio of luma-diff or edge-change over its +-30-frame rolling median, 90th percentile of non-cut frames => HIT"],
        ["hit_mad_floor", f"{th['hit_mad_floor']:.2f}", "a HIT must also exceed the median luma diff of the whole video"],
        ["static_mad", f"{th['static_mad']:.3f}", "luma diff below the 25th percentile => STATIC frame"],
        ["librosa lag", f"{ctx['lag_ms']:.1f} ms", "median lag of librosa onset peaks vs sync kicks, subtracted"],
        ["strong onset", f"{ctx['thr30']:.2f}", "top-30% librosa onset strength (normalised to p99=1)"],
        ["chance coverage", f"{ctx['chance'] * 100:.0f}%", "share of random frames that fall within the window of SOME audio event: with this dense event list OFF-BEAT is only reported for the clearly detached ones, and MISSED HITS is a lenient test"],
    ]))
    P("\n## Summary per section\n")
    rows = []
    for i, nm in enumerate(SECTION_NAMES):
        s = sec[i]
        rows.append([nm, s["cut"], s["hit"], len(s["off_beat"]), len(s["missed"]), len(s["static"]), len(s["inv"]) + len(s["hue"])])
    rows.append(["TOTAL", ctx["n_cut"], ctx["n_hit"], len(ctx["off_beat"]), len(ctx["missed"]), len(ctx["static"]), len(ctx["inv"]) + len(ctx["hue"])])
    P(md_table(["section (s)", "CUT events", "HIT events", "OFF-BEAT", "MISSED HITS", "STATIC", "INVERSIONS+HUE"], rows))
    kinds = ["kick", "snare", "word", "ha", "onset"]
    P("\nMISSED HITS by audio kind:\n")
    krow = [[nm] + [sum(1 for x in sec[i]["missed"] if x["kind"] == k) for k in kinds] for i, nm in enumerate(SECTION_NAMES)]
    krow.append(["TOTAL"] + [sum(1 for x in ctx["missed"] if x["kind"] == k) for k in kinds])
    P(md_table(["section (s)"] + kinds, krow))
    P("\nCounts are events (consecutive CUT/HIT frames are one event; flash return frames are not counted).\n")
    P("## 15 worst STATIC stretches (strips in strips/)\n")
    P(md_table(["#", "strip", "time", "frames", "dur s", "onsets (strong)", "mean luma", "src"],
               [[k, os.path.basename(o), f"{tc(s['start'])}-{tc(s['end'] + 1)}", f"{s['start']}-{s['end']}", f"{s['dur']:.2f}",
                 f"{s['onsets']} ({s['strong_onsets']})", f"{s['mean_luma']:.0f}", ",".join(s["src"])]
                for k, (o, fr, s) in enumerate(ctx["strips"]["static"], 1)]))
    P("\nStrip frames = 7 evenly spaced across the stretch, left to right.\n")
    P("## 15 worst OFF-BEAT events (strips in strips/)\n")
    P(md_table(["#", "strip", "time", "frame", "type", "offset f", "nearest audio", "src"],
               [[k, os.path.basename(o), tc(s["frame"]), s["frame"], s["cls"] + ("/" + s["sub"]), f"{s['offset']:+d}",
                 f"{s['nearest_label']} ({s['nearest_kind']}) @{tc(s['nearest_frame'])}", ctx["src"][s["frame"]]]
                for k, (o, fr, s) in enumerate(ctx["strips"]["offbeat"], 1)]))
    P("\nStrip frames = event frame -3 ... +3 (event is the 4th). offset f = visual frame - nearest audio frame (target -1).\n")
    for i, nm in enumerate(SECTION_NAMES):
        s = sec[i]
        P(f"\n## Section {i + 1}: {nm} s\n")
        P(f"CUT {s['cut']}, HIT {s['hit']}; OFF-BEAT {len(s['off_beat'])}, MISSED {len(s['missed'])}, STATIC {len(s['static'])}, INVERSIONS {len(s['inv'])}, HUE FLIPS {len(s['hue'])}.\n")
        P(f"### OFF-BEAT ({len(s['off_beat'])})\n")
        ob = sorted(s["off_beat"], key=lambda x: x["frame"])
        P(md_table(["time", "frame", "type", "len f", "offset f", "nearest audio", "src"],
                   [[tc(x["frame"]), x["frame"], x["cls"] + "/" + x["sub"], x["n"], f"{x['offset']:+d}",
                     f"{x['nearest_label']} ({x['nearest_kind']}) @f{x['nearest_frame']}", ctx["src"][x["frame"]]] for x in ob]))
        mi = s["missed"]; cap = 60
        P(f"\n### MISSED HITS ({len(mi)}" + (f", showing {cap} strongest by priority" if len(mi) > cap else "") + ")\n")
        top = sorted(sorted(mi, key=lambda x: -x["severity"])[:cap], key=lambda x: x["frame"])
        P(md_table(["time", "frame", "audio", "onset str", "nearest visual hit offset f", "src"],
                   [[tc(x["frame"]), x["frame"], f"{x['label']} ({x['kind']})", f"{x['strength']:.2f}",
                     x["nearest_visual_offset"], ctx["src"][min(x["frame"], ctx["n"] - 1)]] for x in top]))
        P(f"\n### STATIC ({len(s['static'])})\n")
        P(md_table(["start", "end", "frames", "dur s", "onsets (strong)", "mean luma", "src"],
                   [[tc(x["start"]), tc(x["end"] + 1), f"{x['start']}-{x['end']}", f"{x['dur']:.2f}", f"{x['onsets']} ({x['strong_onsets']})",
                     f"{x['mean_luma']:.0f}", ",".join(x["src"])] for x in sorted(s["static"], key=lambda x: x["start"])]))
        P(f"\n### INVERSIONS and HUE FLIPS ({len(s['inv'])} + {len(s['hue'])})\n")
        rows = []
        for x in sorted(s["inv"] + s["hue"], key=lambda x: x["start"]):
            rows.append([tc(x["start"]), f"{x['start']}-{x['end']}" if x["len"] > 1 else x["start"], x["kind"], x["len"],
                         f"{x['luma_before']:.0f}->{x['luma_in']:.0f}", "" if x["pixcorr"] is None else f"{x['pixcorr']:.2f}",
                         f"{x['angle_deg']:.0f}", ctx["src"][x["start"]]])
        P(md_table(["time", "frames", "kind", "len", "luma before->in", "pixel corr", "hue shift deg", "src"], rows))
    open(path, "w").write("\n".join(L))


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default=FRAMES_DIR)
    ap.add_argument("--audio", default=AUDIO)
    ap.add_argument("--sync", default=SYNC)
    ap.add_argument("--out", default=HERE)
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--jobs", type=int, default=8)
    ar = ap.parse_args()
    t0 = time.time()
    d = load_features(ar.frames, os.path.join(ar.out, "cache"), not ar.no_cache, ar.jobs)
    n = d["n"]
    m = visual_metrics(d)
    cls, sub, th = classify(d, m)
    print("thresholds:", json.dumps({k: round(v, 4) for k, v in th.items()}))
    print("frame classes:", {k: int((cls == k).sum()) for k in ["CUT", "HIT", "RETURN", "STATIC", "-"]})
    inv, hue = find_inversions(d, m)
    print(f"inversions: {len(inv)}, hue flips: {len(hue)}")
    sev, sync_s = load_sync(ar.sync)
    a = librosa_onsets(ar.audio, sev)
    aev, thr30 = build_audio_events(sev, a)
    print(f"audio events: {len(aev)} (sync {sum(e['in_sync'] for e in aev)}, librosa-only {sum(not e['in_sync'] for e in aev)}, "
          f"strong {sum(e['strong'] for e in aev)}); librosa lag {a['lag_s'] * 1000:.1f} ms; strong-onset thr {thr30:.2f}")
    vev = visual_events(cls, sub, m)
    off_beat, missed = sync_report(vev, aev, cls, m)
    static = static_report(m, th, cls, aev, d["src"])
    afr = np.array([e["frame"] for e in aev])
    rnd = np.arange(n)
    chance = float(np.mean([((f - afr >= WIN_LO) & (f - afr <= WIN_HI)).any() for f in rnd]))
    print(f"visual events: {len(vev)}  OFF-BEAT: {len(off_beat)}  MISSED: {len(missed)}  STATIC: {len(static)}  chance coverage {chance * 100:.0f}%")

    sections = []
    for i, (lo, hi) in enumerate(SECTIONS):
        pick = lambda lst, key="frame": [x for x in lst if lo <= x[key] / FPS < hi]
        sections.append(dict(
            cut=sum(1 for v in vev if v["cls"] == "CUT" and lo <= v["start"] / FPS < hi),
            hit=sum(1 for v in vev if v["cls"] == "HIT" and lo <= v["start"] / FPS < hi),
            off_beat=pick(off_beat), missed=pick(missed), static=pick(static, "start"), inv=pick(inv, "start"), hue=pick(hue, "start")))
    strips = build_strips(d, static, off_beat, ar.out)
    plot_timeline(os.path.join(ar.out, "timeline.png"), m, cls, aev, a, static, inv, hue, vev, n / FPS)
    ctx = dict(sections=sections, n=n, dur=a["dur"], thr=th, thr30=thr30, lag_ms=a["lag_s"] * 1000, chance=chance,
               n_cut=sum(1 for v in vev if v["cls"] == "CUT"), n_hit=sum(1 for v in vev if v["cls"] == "HIT"),
               off_beat=off_beat, missed=missed, static=static, inv=inv, hue=hue, strips=strips, src=d["src"])
    write_md(os.path.join(ar.out, "report.md"), ctx)

    def clean(o):
        if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)): return [clean(v) for v in o]
        if isinstance(o, np.ndarray): return clean(o.tolist())
        if isinstance(o, (np.integer,)): return int(o)
        if isinstance(o, (np.floating,)): return round(float(o), 4)
        if isinstance(o, float): return round(o, 4)
        return o
    strip_meta = {k: [dict(file=os.path.relpath(o, ar.out), frames=fr) for o, fr, s in v] for k, v in strips.items()}
    js = dict(
        params=dict(fps=FPS, size=[W, H], window_frames=[WIN_LO, WIN_HI], thresholds=th, sections=SECTION_NAMES,
                    librosa_lag_ms=a["lag_s"] * 1000, strong_onset_thr=thr30, chance_coverage=chance, n_frames=n),
        counts=dict(frame_classes={k: int((cls == k).sum()) for k in ["CUT", "HIT", "RETURN", "STATIC", "-"]},
                    visual_events=len(vev), off_beat=len(off_beat), missed=len(missed), static=len(static),
                    inversions=len(inv), hue_flips=len(hue),
                    per_section=[dict(section=SECTION_NAMES[i], cut=s["cut"], hit=s["hit"], off_beat=len(s["off_beat"]), missed=len(s["missed"]),
                                      static=len(s["static"]), inversions=len(s["inv"]), hue_flips=len(s["hue"])) for i, s in enumerate(sections)]),
        visual_events=[{k: v for k, v in e.items() if k != "frames"} for e in vev],
        audio_events=aev, off_beat=off_beat, missed_hits=missed, static=static, inversions=inv, hue_flips=hue, strips=strip_meta,
        frames=dict(cls=list(cls), mad=np.round(m["mad"], 3), hist_tv=np.round(m["hd"], 4), edge=np.round(m["ed"], 3),
                    score=np.round(m["score"], 3), luma=np.round(m["luma"], 1), src=d["src"]),
    )
    json.dump(clean(js), open(os.path.join(ar.out, "events.json"), "w"))
    print(f"done in {time.time() - t0:.1f}s -> {ar.out}")


if __name__ == "__main__":
    main()
