"""Procedural foley/SFX for "One Drop". All functions return float64 stereo (n,2) at 48 kHz,
raw (un-normalised level, but smooth-faded at both ends). mix.py normalises to target levels.
Deterministic: every function takes a seed."""
import numpy as np
from scipy import signal

SR = 48000
NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def _rng(seed):
    return np.random.default_rng(seed)


def _sos(kind, f, order=2):
    return signal.butter(order, f, btype=kind, fs=SR, output="sos")


def bp(x, lo, hi, order=2):
    hi = min(hi, SR * 0.45)
    return signal.sosfilt(_sos("bandpass", [lo, hi], order), x, axis=0)


def lp(x, f, order=2):
    return signal.sosfilt(_sos("lowpass", f, order), x, axis=0)


def hp(x, f, order=2):
    return signal.sosfilt(_sos("highpass", f, order), x, axis=0)


def fade(x, fin=0.01, fout=0.05):
    """raised-cosine fades (seconds) on (n,) or (n,2)."""
    n = len(x)
    g = np.ones(n)
    a, b = min(int(fin * SR), n // 2), min(int(fout * SR), n // 2)
    if a > 0:
        g[:a] = 0.5 - 0.5 * np.cos(np.pi * np.arange(a) / a)
    if b > 0:
        g[n - b:] = 0.5 + 0.5 * np.cos(np.pi * np.arange(b) / b)
    return x * (g[:, None] if x.ndim == 2 else g)


def pan_st(m, pan=0.0):
    """equal-power pan of a mono signal, pan in [-1,1]."""
    th = (pan + 1) * np.pi / 4
    return np.stack([m * np.cos(th), m * np.sin(th)], 1)


def _noise2(n, rng):
    return rng.standard_normal((n, 2))


def _decor(n, rng, corr_env):
    """stereo noise whose inter-channel correlation follows corr_env (n,) in [0,1]."""
    m = rng.standard_normal(n)
    l, r = rng.standard_normal(n), rng.standard_normal(n)
    c = corr_env
    k = np.sqrt(1 - c ** 2)
    return np.stack([c * m + k * l, c * m + k * r], 1)


def _impulses(n, rate, rng, amp_sigma=0.8):
    """Poisson impulse train, rate may be scalar or (n,) per-second array."""
    lam = np.broadcast_to(np.asarray(rate, float), (n,)) / SR
    hit = rng.random(n) < lam
    a = np.exp(rng.standard_normal(n) * amp_sigma) * hit
    a *= rng.choice([-1, 1], n)
    return a


def _smooth_noise(n, rng, fc, order=1):
    """slow random modulator, zero-mean unit-std."""
    x = signal.sosfilt(_sos("lowpass", fc, order), rng.standard_normal(n))
    return x / (x.std() + 1e-12)


def _pitch_resample(x, ratio_curve):
    """read x at variable speed; ratio_curve is per-output-sample speed (n_out,)."""
    pos = np.concatenate([[0], np.cumsum(ratio_curve)[:-1]])
    pos = pos[pos < len(x) - 1]
    return np.interp(pos, np.arange(len(x)), x)


# ----------------------------------------------------------------- ink drop
DROP_VARIANTS = {
    "a": dict(f0=2300, f1=1500, tau=0.050, body=190, bt=0.060, amp_b=0.35),
    "b": dict(f0=1500, f1=2100, tau=0.070, body=160, bt=0.080, amp_b=0.45),  # rising, as measured for real bubbles
    "c": dict(f0=2900, f1=1900, tau=0.035, body=260, bt=0.045, amp_b=0.30),
}


def ink_drop(variant="a", seed=1):
    p = DROP_VARIANTS[variant]
    rng = _rng(seed)
    n = int(1.1 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    # contact tick (surface tension break)
    k = int(0.0018 * SR)
    out[:k] += hp(rng.standard_normal(k), 2500) * np.hanning(k) * 0.25
    # entrained bubble: pitch glide + exponential decay (starts ~6 ms after contact)
    t0 = 0.006
    tb = np.clip(t - t0, 0, None)
    f = p["f1"] + (p["f0"] - p["f1"]) * np.exp(-tb / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    att = np.clip(tb / 0.0015, 0, 1)
    env = att * np.exp(-tb / p["tau"]) * (t >= t0)
    out += env * (np.sin(ph) + 0.15 * np.sin(2.7 * ph + 0.5) * np.exp(-tb / 0.015))
    # water body thump (deep, soft)
    fb = p["body"] * (1 + 0.35 * np.exp(-t / 0.03))
    pb = 2 * np.pi * np.cumsum(fb) / SR
    out += p["amp_b"] * np.sin(pb) * np.clip(t / 0.003, 0, 1) * np.exp(-t / p["bt"])
    # splash crown
    sp = bp(rng.standard_normal(n), 2500, 7500) * np.exp(-t / 0.018) * np.clip(t / 0.001, 0, 1)
    out += 0.22 * sp
    # satellite micro-droplets
    for _ in range(rng.integers(3, 6)):
        ts = rng.uniform(0.05, 0.35)
        fs = rng.uniform(3200, 4800)
        tt = np.clip(t - ts, 0, None)
        out += rng.uniform(0.03, 0.07) * np.sin(2 * np.pi * fs * tt) * np.exp(-tt / 0.007) * (t >= ts) * np.clip(tt / 0.001, 0, 1)
    out = lp(out, 9500)
    out = fade(out, 0.0, 0.15)
    st = pan_st(out, 0.0)
    st[:, 1] = np.roll(st[:, 1], 14)  # 0.3 ms Haas: closeness / width
    return st


# --------------------------------------------------------------- ink bloom
def ink_bloom(dur=3.7, seed=2):
    rng = _rng(seed)
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    swell = np.sin(np.pi * np.clip(u / 0.55, 0, 1) * 0.5) ** 2 * np.where(u < 0.55, 1, np.exp(-(u - 0.55) / 0.22))
    corr = np.clip(0.9 - 0.8 * u, 0.1, 1)  # widens as ink spreads
    hiss = bp(_decor(n, rng, corr), 3200, 9500) * swell[:, None] * 0.25
    body = bp(_decor(n, rng, corr), 140, 650) * (swell ** 1.5)[:, None] * 0.55
    # wet crackle: micro-pops, rate follows the swell
    rate = 2 + 40 * swell
    pops = np.zeros((n, 2))
    for ch in range(2):
        imp = _impulses(n, rate, rng)
        pops[:, ch] = bp(signal.lfilter([1], [1, -0.55], imp), 1800, 7000)
    out = hiss + body + pops * 0.55 * swell[:, None] ** 0.5
    return fade(out, 0.04, 0.9)


# ------------------------------------------------------------------ brush
def brush(dur=1.0, pressure=0.5, dry=0.2, seed=3, pan=0.0):
    rng = _rng(seed)
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    v = u ** 0.55 * (1 - u) ** 0.95
    v = v / v.max()
    v *= 1 + 0.12 * _smooth_noise(n, rng, 6)
    v = np.clip(v, 0, None)
    w = rng.standard_normal(n)
    hi = bp(w, 1500, 7000)
    lo = bp(rng.standard_normal(n), 220, 1100)
    bright = 0.25 + 0.75 * v
    sig = hi * (v ** 1.3) * bright * (0.55 + 0.9 * dry) + lo * (v ** 1.0) * (1 - 0.6 * dry) * 0.7
    # stick-slip texture
    am = 1 + 0.55 * dry * _smooth_noise(n, rng, 110)
    sig *= np.clip(am, 0.05, None)
    if dry > 0:
        rate = (20 + 260 * v) * dry
        imp = _impulses(n, rate, rng, 0.7)
        cr = hp(signal.lfilter([1], [1, -0.6], imp), 1800)
        sig += cr * 2.2 * (0.3 + v)
    sig *= (0.4 + pressure)
    sig = fade(sig, 0.02, 0.06)
    st = pan_st(sig, pan)
    # decorrelate a little
    st[:, 1] = 0.9 * st[:, 1] + 0.1 * np.roll(st[:, 0], 29)
    return st


# ------------------------------------------------------------- textures
def water(dur=30.0, seed=4):
    rng = _rng(seed)
    n = int(dur * SR)
    bed = bp(_noise2(n, rng), 180, 2400, 2)
    mod = np.stack([1 + 0.35 * _smooth_noise(n, rng, 2.2) for _ in range(2)], 1)
    bed *= np.clip(mod, 0.2, None)
    hiss = bp(_noise2(n, rng), 3500, 8000) * 0.12
    out = bed + hiss
    # tiny rising bubble plinks
    t = np.arange(int(0.05 * SR)) / SR
    for ch in range(2):
        cnt = int(dur * 9)
        for tt in rng.uniform(0, dur - 0.1, cnt):
            f0 = rng.uniform(350, 1800)
            tau = rng.uniform(0.008, 0.025)
            s = np.sin(2 * np.pi * f0 * (t + 25 * t * t) ) * np.exp(-t / tau) * np.clip(t / 0.002, 0, 1)
            i = int(tt * SR)
            out[i:i + len(t), ch] += s * rng.uniform(0.05, 0.28)
    out = out + 0.25 * lp(_noise2(n, rng), 90)
    return fade(out, 0.5, 0.5)


def rain(dur=30.0, seed=5):
    rng = _rng(seed)
    n = int(dur * SR)
    wash = bp(_noise2(n, rng), 600, 6500, 2) * 0.35
    wash += lp(_noise2(n, rng), 450) * 0.25
    out = wash
    for ch in range(2):
        imp = _impulses(n, 300, rng, 0.9)
        out[:, ch] += hp(signal.lfilter([1], [1, -0.5], imp), 2000) * 1.0
        # roof/tile pings
        ping = _impulses(n, 7, rng, 0.8)
        out[:, ch] += bp(signal.lfilter([1], [1, -0.97], ping) * 0.05, 700, 1800, 2) * 2.0
    out = lp(out, 6000)  # distance
    out *= (1 + 0.15 * _smooth_noise(n, rng, 0.3))[:, None]
    return fade(out, 0.6, 0.6)


def wind(dur=30.0, seed=6):
    rng = _rng(seed)
    n = int(dur * SR)
    out = np.zeros((n, 2))
    for fc, q, a in ((260, 2.5, 1.0), (520, 3.0, 0.8), (930, 3.0, 0.5)):
        band = bp(_noise2(n, rng), fc * (1 - 0.3 / q), fc * (1 + 0.3 / q), 2)
        mod = np.stack([np.clip(1 + 0.8 * _smooth_noise(n, rng, rng.uniform(0.08, 0.3)), 0.02, None) for _ in range(2)], 1)
        out += band * mod * a * 3
    out += lp(_noise2(n, rng), 110) * 0.3
    return fade(out, 0.8, 0.8)


def room_tone(dur=42.0, seed=7):
    rng = _rng(seed)
    n = int(dur * SR)
    w = _noise2(n, rng)
    # pink-ish: -3 dB/oct via FFT shaping
    F = np.fft.rfft(w, axis=0)
    fr = np.fft.rfftfreq(n, 1 / SR)
    F /= np.sqrt(np.maximum(fr, 40))[:, None]
    bed = np.fft.irfft(F, n, axis=0)
    bed = bp(bed, 90, 9000, 2)
    bed /= bed.std()
    out = bed * 0.5
    # paper rustle: tiny fibre ticks and soft scuffs
    for ch in range(2):
        for tt in rng.uniform(0.1, dur - 0.3, int(dur * 1.1)):
            ln = int(rng.uniform(0.006, 0.05) * SR)
            s = bp(rng.standard_normal(ln), 2500, 9000) * np.hanning(ln) ** 1.5
            i = int(tt * SR)
            out[i:i + ln, ch] += s * np.exp(rng.standard_normal() * 0.7) * 0.25
        for tt in rng.uniform(0.5, dur - 0.5, int(dur * 0.12)):
            ln = int(rng.uniform(0.12, 0.35) * SR)
            s = bp(rng.standard_normal(ln), 1200, 6500) * np.hanning(ln) ** 2
            i = int(tt * SR)
            out[i:i + ln, ch] += s * 0.25
    return fade(out, 1.0, 1.0)


# ------------------------------------------------------------------ guqin
def pluck(note="D", octave=3, style="a", seed=8, t60=5.0, dur=6.5):
    """Karplus-Strong + wooden body. style: a plain, b slide-up (hua), c harmonic (san yin)."""
    rng = _rng(seed)
    f = 440.0 * 2 ** ((NOTES[note] - 9 + 12 * (octave - 4)) / 12)
    if style == "c":
        f *= 2
        t60 = min(t60, 4.0)
    N = int(round(SR / f))
    sr_eff = f * (N + 0.5)
    L = int((dur + 0.5) * sr_eff)
    ex = np.zeros(L)
    ln = N
    burst = rng.standard_normal(ln)
    burst = signal.lfilter([1], [1, -0.55 if style != "c" else -0.2], burst)  # soft silk/finger excitation
    p = max(1, int(0.16 * N))
    burst[p:] = burst[p:] - 0.8 * burst[:-p]  # pluck position comb
    ex[:ln] = burst * np.hanning(2 * ln)[ln:][::-1] ** 0.0  # flat
    g = 10 ** (-3 * (N / sr_eff) / t60)
    den = np.zeros(N + 2)
    den[0] = 1
    den[N] = -g / 2
    den[N + 1] = -g / 2
    y = signal.lfilter([1], den, ex)
    y = signal.resample(y, int(len(y) * SR / sr_eff))[: int(dur * SR)]
    n = len(y)
    if style == "b":
        t = np.arange(n) / SR
        cents = 140 * np.clip((t - 0.12) / 0.5, 0, 1) ** 2 * (3 - 2 * np.clip((t - 0.12) / 0.5, 0, 1))
        y = _pitch_resample(y, 2 ** (cents / 1200))
        y = np.pad(y, (0, max(0, n - len(y))))[:n]
    # wooden body
    body = y.copy()
    for fc, q, gain in ((110, 6, 0.9), (215, 5, 0.7), (480, 4, 0.5), (900, 3, 0.25)):
        b, a = signal.iirpeak(fc, q, fs=SR)
        body += gain * signal.lfilter(b, a, y)
    body = lp(body, 4800 if style != "c" else 7000)
    # nail/finger tick
    k = int(0.012 * SR)
    body[:k] += bp(rng.standard_normal(k), 900, 4500) * np.hanning(k) * (0.12 * np.abs(body).max())
    body = hp(body, 40)
    body = fade(body, 0.002, 0.6)
    st = pan_st(body, 0.0)
    st[:, 1] = np.roll(st[:, 1], 17)
    return st


# ----------------------------------------------------------------- carving
CARVE = {
    "a": dict(tok=1250, scr=(2500, 7500), ln=0.06, tk=0.006),
    "b": dict(tok=950, scr=(1800, 6500), ln=0.17, tk=0.008),
    "c": dict(tok=620, scr=(1200, 4200), ln=0.11, tk=0.011),
}


def carve(variant="a", seed=9):
    p = CARVE[variant]
    rng = _rng(seed)
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    out += 0.6 * np.sin(2 * np.pi * p["tok"] * t) * np.exp(-t / p["tk"]) * np.clip(t / 0.0005, 0, 1)
    out += 0.25 * np.sin(2 * np.pi * p["tok"] * 1.9 * t) * np.exp(-t / (p["tk"] * 0.6))
    ln = int(p["ln"] * SR)
    s = bp(rng.standard_normal(ln), *p["scr"])
    e = np.clip(np.arange(ln) / (0.003 * SR), 0, 1) * np.exp(-np.arange(ln) / (ln * 0.45))
    e *= 1 + 0.5 * _smooth_noise(ln, rng, 300)
    out[:ln] += s * np.clip(e, 0, None) * 0.9
    # fibre pops
    for _ in range(rng.integers(3, 7)):
        i = int(rng.uniform(0.003, p["ln"] * 1.6) * SR)
        m = int(0.0015 * SR)
        out[i:i + m] += hp(rng.standard_normal(m), 3000) * np.hanning(m) * rng.uniform(0.15, 0.4)
    out = fade(out, 0.0, 0.1)
    return pan_st(out, 0.0)


# ------------------------------------------------------------------ brayer
def brayer(dur=1.2, seed=10):
    rng = _rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    rev = 7.0
    ph = (t * rev) % 1.0
    env = np.where(ph < 0.7, (ph / 0.7) ** 1.5, np.exp(-(ph - 0.7) / 0.05)) * 0.7 + 0.3
    out = np.zeros((n, 2))
    for ch in range(2):
        tack = bp(rng.standard_normal(n), 900, 4200) * env
        pops = hp(signal.lfilter([1], [1, -0.5], _impulses(n, 90 + 220 * (ph > 0.7), rng, 0.8)), 2500) * 1.6
        low = bp(rng.standard_normal(n), 90, 300) * 0.5
        out[:, ch] = tack * 0.8 + pops + low
    return fade(out, 0.08, 0.15)


# ------------------------------------------------------------------- peel
def peel(dur=1.8, seed=11):
    rng = _rng(seed)
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    rate = 15 + 90 * u ** 1.6
    out = np.zeros((n, 2))
    for ch in range(2):
        imp = _impulses(n, rate, rng, 0.9)
        cr = bp(signal.lfilter([1], [1, -0.4], imp), 2200, 9000) * 2.0
        fib = bp(rng.standard_normal(n), 1500, 8000) * (0.1 + 0.45 * u ** 1.5) * np.clip(1 + 0.7 * _smooth_noise(n, rng, 25), 0, None)
        out[:, ch] = cr + fib
    # soft flap as the sheet comes free
    i = int(0.84 * dur * SR)
    m = int(0.2 * SR)
    for ch in range(2):
        fl = bp(rng.standard_normal(m), 250, 1400) * np.hanning(m) ** 1.5
        out[i:i + m, ch] += fl * 0.8 * (1 if ch == 0 else 0.8)
    return fade(out, 0.06, 0.25)


# -------------------------------------------------------------------- seal
SEAL = {"a": dict(thud=1.0, paper=0.6), "b": dict(thud=0.7, paper=1.0)}


def seal(variant="a", seed=12):
    p = SEAL[variant]
    rng = _rng(seed)
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    f = 52 + 45 * np.exp(-t / 0.05)
    ph = 2 * np.pi * np.cumsum(f) / SR
    out = p["thud"] * 0.9 * np.sin(ph) * np.clip(t / 0.006, 0, 1) ** 2 * np.exp(-t / 0.10)
    out += 0.18 * np.sin(2 * np.pi * 118 * t) * np.exp(-t / 0.25) * np.clip(t / 0.01, 0, 1)
    comp = bp(rng.standard_normal(n), 250, 1900) * np.clip(t / 0.014, 0, 1) * np.exp(-t / 0.055)
    out += p["paper"] * 0.4 * comp
    k = int(0.004 * SR)
    out[:k] += bp(rng.standard_normal(k), 1500, 3200) * np.hanning(k) * 0.1
    out = fade(out, 0.0, 0.3)
    return pan_st(out, 0.0)


# -------------------------------------------------------------------- gong
def gong(dur=9.0, f0=146.83, seed=13):
    rng = _rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    parts = [(1.0, 1.0, 5.0), (2.0, 0.7, 4.2), (2.71, 0.45, 3.4), (4.1, 0.25, 2.6), (5.2, 0.14, 2.0), (0.5, 0.35, 6.0)]
    swell = (1 - np.exp(-t / 0.75)) ** 2
    for k, (r, a, tau) in enumerate(parts):
        for d, side in ((-0.45, 0), (0.55, 1)):
            fr = f0 * r + d * (1 + 0.4 * k)
            s = np.sin(2 * np.pi * fr * t + rng.uniform(0, 6.28)) * a * swell * np.exp(-t / tau) * 0.5
            w = 0.5 + 0.35 * (1 if side else -1) * (1 if k % 2 == 0 else -1)
            out[:, 0] += s * np.sqrt(1 - w)
            out[:, 1] += s * np.sqrt(w)
    # rolled-mallet shimmer in the swell
    roll = bp(_noise2(n, rng), 300, 1600) * (np.clip(t / 1.2, 0, 1) * np.exp(-t / 1.0))[:, None] * 0.05
    out += roll
    return fade(out, 0.01, 2.0)


# ------------------------------------------------- v2 story: flock / form / mark
def _curve(pts, n, dur, default=0.0):
    """piecewise-linear curve from [[t_rel_s, value],...] sampled at n points over dur seconds."""
    if not pts:
        return np.full(n, default)
    p = np.asarray(pts, float)
    return np.interp(np.linspace(0, dur, n), p[:, 0], p[:, 1])


def flock(dur=13.0, seed=14, density=None, pan=None, near=None, spread=0.5):
    """Murmuration: sum of tens of thousands of soft wingbeats.
    density 0..1 -> event rate + loudness; pan -1..1 -> flock centre; near 0..1 -> individual flaps more
    distinct/brighter and stereo spread wider (flock passes close)."""
    rng = _rng(seed)
    n = int(dur * SR)
    D = _curve(density or [[0, 0.5], [dur, 0.5]], n, dur)
    P = _curve(pan or [[0, 0]], n, dur)
    NR = _curve(near or [[0, 0.3]], n, dur)
    # grain kernels = individual wingbeat 'fff' (soft attack, 18-45 ms)
    kernels = []
    for fc, ln in ((1100, 0.040), (1900, 0.030), (3000, 0.022), (700, 0.045)):
        m = int(ln * SR)
        g = bp(rng.standard_normal(m), fc * 0.6, fc * 1.6) * np.sin(np.pi * np.linspace(0, 1, m)) ** 2
        kernels.append(g / np.abs(g).max())
    out = np.zeros((n, 2))
    rate = 40 + 1400 * D ** 1.3  # events/s (far = fused texture, near = audible flaps)
    for k, ker in enumerate(kernels):
        imp = np.zeros(n)
        hit = rng.random(n) < (rate / 4) / SR
        idx = np.nonzero(hit)[0]
        pj = np.clip(P[idx] + rng.standard_normal(len(idx)) * (0.15 + spread * (0.3 + 0.7 * NR[idx])), -1, 1)
        a = np.exp(rng.standard_normal(len(idx)) * 0.5) * (0.15 + D[idx] ** 0.8) * (0.6 + 0.8 * NR[idx] * (k == 2 or k == 1))
        th = (pj + 1) * np.pi / 4
        for ch, gch in enumerate((np.cos(th), np.sin(th))):
            v = np.zeros(n)
            v[idx] = a * gch
            out[:, ch] += signal.fftconvolve(v, ker)[:n]
    # diffuse fused bed + slow flock-wide flutter (8-14 Hz beat clusters)
    bed = bp(_noise2(n, rng), 500, 4200, 2)
    flut = np.clip(1 + 0.35 * _smooth_noise(n, rng, 11) + 0.25 * _smooth_noise(n, rng, 2.0), 0.1, None)
    th = (P + 1) * np.pi / 4
    gl, gr = np.cos(th) ** 0.5 + 0.35, np.sin(th) ** 0.5 + 0.35
    bed[:, 0] *= D ** 1.2 * flut * gl * 0.9
    bed[:, 1] *= D ** 1.2 * flut * gr * 0.9
    out = out * 0.02 + bed * 0.5
    # air displaced when the flock passes close
    out += lp(_noise2(n, rng), 320) * (NR ** 2 * D)[:, None] * 0.8
    k = 2.5 * np.sqrt(np.mean(out ** 2))  # soft-limit grain peaks: a flock is a wash, not clicks
    out = np.tanh(out / k) * k
    return fade(out, 0.8, 1.2)


def paper_creak(dur=1.5, seed=15):
    """paper stretching under tension: stick-slip pulse train through wooden-ish resonance."""
    rng = _rng(seed)
    n = int(dur * SR)
    u = np.linspace(0, 1, n)
    f = (70 + 70 * np.sin(np.pi * u) + 25 * _smooth_noise(n, rng, 3)) * (1 + 0.04 * rng.standard_normal(n).cumsum() / 200)
    ph = np.cumsum(np.clip(f, 30, 220)) / SR
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    pulses *= np.exp(rng.standard_normal(n) * 0.5)
    s = signal.lfilter([1], [1, -0.7], pulses)
    c = bp(s, 260, 1300, 2) * 1.0
    c += bp(rng.standard_normal(n), 500, 2500) * 0.08 * (np.sin(np.pi * u) ** 2)
    env = np.sin(np.pi * u) ** 1.5 * np.clip(1 + 0.6 * _smooth_noise(n, rng, 9), 0.1, None)
    c *= env
    return fade(pan_st(c, rng.uniform(-0.3, 0.3)), 0.12, 0.3)


def low_swell(dur=7.0, seed=16, f0=55.0):
    """single deep slow swell: stacked A-E-A with slow beating; rises ~45 %, long release."""
    rng = _rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    env = np.where(u < 0.45, np.sin(0.5 * np.pi * u / 0.45) ** 2, np.cos(0.5 * np.pi * (u - 0.45) / 0.55) ** 2)
    out = np.zeros((n, 2))
    for r, a, d in ((1, 1.0, 0.0), (1.5, 0.6, 0.0), (2, 0.55, 0.0), (3, 0.2, 0.0), (1, 0.8, 0.27), (2, 0.35, 0.41)):
        s = np.sin(2 * np.pi * (f0 * r + d) * t + rng.uniform(0, 6.28)) * a
        w = rng.uniform(0.3, 0.7)
        out[:, 0] += s * np.sqrt(1 - w)
        out[:, 1] += s * np.sqrt(w)
    out *= env[:, None]
    out += bp(_noise2(n, rng), 55, 260) * (env ** 2)[:, None] * 0.25
    return fade(out, 0.2, 0.5)


def drone(dur=30.0, seed=17, f0=55.0):
    """restrained tonal bed: A1 / E2 / A2, slow independent level drift, soft lowpass. Very quiet by design."""
    rng = _rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = np.zeros((n, 2))
    for r, a, dt in ((1, 1.0, 0.13), (1.5, 0.45, -0.17), (2, 0.5, 0.21), (3, 0.12, 0.31), (4, 0.06, -0.2)):
        for d in (-0.12, 0.15):
            m = np.clip(1 + 0.45 * _smooth_noise(n, rng, 0.12), 0.1, None)
            s = np.sin(2 * np.pi * (f0 * r * (1 + dt * 1e-3) + d) * t + rng.uniform(0, 6.28)) * a * m
            w = rng.uniform(0.25, 0.75)
            out[:, 0] += s * np.sqrt(1 - w)
            out[:, 1] += s * np.sqrt(w)
    out = lp(out, 700)
    return fade(out, 3.0, 3.0)


LAND = {"a": dict(f=170, fc=(350, 2200), tau=0.022), "b": dict(f=210, fc=(500, 2800), tau=0.018), "c": dict(f=140, fc=(300, 1800), tau=0.028)}


def land_tap(variant="a", seed=18):
    """soft landing pat: feathery noise puff + tiny low thump, no hard edge."""
    p = LAND[variant]
    rng = _rng(seed)
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    puff = bp(rng.standard_normal(n), *p["fc"]) * np.clip(t / 0.004, 0, 1) * np.exp(-t / p["tau"])
    th = np.sin(2 * np.pi * p["f"] * t) * np.clip(t / 0.003, 0, 1) * np.exp(-t / 0.03) * 0.7
    return fade(pan_st(puff + th, 0.0), 0.0, 0.08)


def shimmer(dur=1.8, seed=19, base=880.0):
    """rainbow glint: rising cloud of tiny glassy partials (harmonics 6-14 of A, not a scale), swelling then dissolving."""
    rng = _rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    out = np.zeros((n, 2))
    cnt = 22
    for k in range(cnt):
        t0 = (k / cnt) ** 1.3 * dur * 0.75 + rng.uniform(0, 0.05)
        fr = base / 2 * rng.choice([6, 7, 8, 9, 10, 11, 12, 14]) * (1 + rng.uniform(-0.002, 0.002))
        tt = np.clip(t - t0, 0, None)
        s = np.sin(2 * np.pi * fr * tt) * np.exp(-tt / rng.uniform(0.12, 0.3)) * np.clip(tt / 0.004, 0, 1) * (t >= t0)
        w = rng.uniform(0.15, 0.85)
        a = 0.06 * (0.4 + np.sin(np.pi * np.clip(u, 0, 1)) ** 1.5)
        out[:, 0] += s * np.sqrt(1 - w) * a
        out[:, 1] += s * np.sqrt(w) * a
    out = lp(out, 12000)
    return fade(out, 0.0, 0.5)


def tick(seed=20):
    """the last bird becomes the dot: one small, dry, quiet tick."""
    rng = _rng(seed)
    n = int(0.12 * SR)
    t = np.arange(n) / SR
    c = bp(rng.standard_normal(n), 2200, 5200) * np.exp(-t / 0.0015) * np.clip(t / 0.0003, 0, 1)
    r = np.sin(2 * np.pi * 3100 * t) * np.exp(-t / 0.012) * 0.35 * np.clip(t / 0.0005, 0, 1)
    x = c * 0.6 + r
    return fade(pan_st(x, 0.0), 0.0, 0.03)


KEYS = {"a": dict(fc=(1800, 4200), f=175, tau=0.0016, tb=0.012), "b": dict(fc=(1500, 3600), f=150, tau=0.0018, tb=0.014),
        "c": dict(fc=(2100, 4800), f=200, tau=0.0014, tb=0.010)}


def key_click(variant="a", seed=30, enter=False):
    """quiet laptop-keyboard click: short filtered-noise snap + short low body thump. enter=True: a little deeper and longer."""
    p = KEYS[variant]
    rng = _rng(seed)
    n = int((0.09 if enter else 0.06) * SR)
    t = np.arange(n) / SR
    k = 1.7 if enter else 1.0
    snap = bp(rng.standard_normal(n), p["fc"][0] / (1.3 if enter else 1), p["fc"][1]) * np.exp(-t / (p["tau"] * k)) * np.clip(t / 0.0002, 0, 1)
    body = np.sin(2 * np.pi * p["f"] / (1.25 if enter else 1) * t) * np.exp(-t / (p["tb"] * k)) * np.clip(t / 0.0006, 0, 1)
    x = snap * 0.55 + body * (0.8 if enter else 0.5)
    return fade(pan_st(x, 0.0), 0.0, 0.02)


def crt_burst(dur=0.8, seed=40):
    """CRT interference: band-limited noise with 50 Hz-ish buzz, gated in stepped bursts (tearing bands)."""
    rng = _rng(seed)
    n = int(dur * SR)
    t = np.arange(n) / SR
    u = t / dur
    nz = bp(_noise2(n, rng), 300, 7000, 2)
    gate = np.zeros(n)
    i = 0
    while i < n:
        L = int(rng.uniform(0.01, 0.07) * SR)
        gate[i:i + L] = rng.uniform(0.15, 1.0) if rng.random() < 0.75 else 0.0
        i += L
    env = np.sin(np.pi * u) ** 1.2
    buzz = np.sin(2 * np.pi * 100 * t) * 0.25 + np.sin(2 * np.pi * 15734 * t) * 0.05
    out = nz * gate[:, None] * env[:, None] + buzz[:, None] * env[:, None] * 0.5
    return fade(out, 0.03, 0.12)


# ------------------------------------------------------------------ library
def library():
    """name -> stereo array. Defaults for the sfx/ folder."""
    lib = {}
    lib["room_tone_paper"] = room_tone()
    for v, s in (("a", 21), ("b", 22), ("c", 23)):
        lib[f"ink_drop_{v}"] = ink_drop(v, s)
    lib["ink_bloom"] = ink_bloom()
    lib["brush_wet_long"] = brush(1.4, 0.6, 0.05, 31, -0.1)
    lib["brush_dry_crackle"] = brush(1.1, 0.5, 0.9, 33, 0.0)
    lib["flock_far_to_near"] = flock(13, 14, [[0, .05], [2, .4], [5, .8], [8, 1], [10, .6], [13, .1]],
                                     [[0, -.1], [4, -.6], [7, 0], [10, .7], [13, .8]], [[0, 0], [5, .3], [7.5, 1], [10, .4], [13, 0]])
    lib["flock_small_landing"] = flock(4, 24, [[0, .45], [2, .2], [4, 0]], [[0, .3], [4, 0]], [[0, .6], [4, .6]], 0.3)
    lib["wind_gentle"] = wind()
    lib["paper_creak_a"] = paper_creak(1.5, 15)
    lib["paper_creak_b"] = paper_creak(1.1, 25)
    lib["low_swell"] = low_swell()
    lib["drone_A"] = drone()
    lib["bowl_swell_A2"] = gong(9.0, 110.0)
    lib["string_pluck_A3"] = pluck("A", 3, "a", 42, 4.5, 5.5)
    lib["string_pluck_E4"] = pluck("E", 4, "a", 44, 4.0, 5.0)
    lib["string_pluck_D4_harmonic"] = pluck("D", 4, "c", 43)
    for v, s in (("a", 81), ("b", 82), ("c", 83)):
        lib[f"land_tap_{v}"] = land_tap(v, s)
    lib["shimmer_glint"] = shimmer()
    lib["tick_last_bird"] = tick()
    for v, sd in (("a", 61), ("b", 62), ("c", 63)):
        lib[f"key_click_{v}"] = key_click(v, sd)
    lib["key_enter"] = key_click("b", 64, True)
    lib["crt_burst"] = crt_burst()
    return lib
