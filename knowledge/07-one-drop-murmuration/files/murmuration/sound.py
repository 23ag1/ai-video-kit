"""Sound for Murmuration, synthesised from the film's own cues (cues.json).

Layers, all driven by what is on screen:
  rush    — the mass of wings: band-limited noise, loudness and brightness follow
            the flock's on-screen size, panned to where the flock is
  flutter — the same noise, amplitude-modulated at wingbeat rates
  flaps   — one soft "fff" per downstroke of a near bird (and every one of the hero's)
  set     — one tiny metal tick per bird landing in its cell: type being set
  glint   — a glassy partial set under the colour sweep, a bloom on the flash
  drone   — two low partials that swell with the murmuration and settle on the word
  period  — one wooden "tok" when the dot hits the baseline
"""

import json, sys, wave
import numpy as np

SR = 48000
c = json.load(open(sys.argv[1]))
out_path = sys.argv[2]
FPS, DUR = c["fps"], c["dur"]
N = int(DUR * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(23)


def frames_to_samples(arr, smooth_s=0.12):
    """Gaussian-smooth a per-frame curve, then resample it to audio rate."""
    a = np.asarray(arr, float)
    sig = max(1e-3, smooth_s * FPS)
    k = np.arange(-int(4 * sig) - 1, int(4 * sig) + 2)
    g = np.exp(-0.5 * (k / sig) ** 2); g /= g.sum()
    a = np.convolve(np.pad(a, len(k), mode='edge'), g, mode='same')[len(k):-len(k)]
    return np.interp(t, np.arange(len(a)) / FPS, a)


def band(x, lo, hi, soft=0.25):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo > 0:
        m *= 1 / (1 + (lo / np.maximum(f, 1)) ** (2 / soft))
    if hi < SR / 2:
        m *= 1 / (1 + (f / hi) ** (2 / soft))
    return np.fft.irfft(X * m, len(x))


def pan2(x, p):
    # equal power, p in [-1, 1]
    a = (np.clip(p, -1, 1) + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)], 1)


def norm(x):
    return x / (np.max(np.abs(x)) + 1e-9)


L = np.zeros((N, 2))

# --- rush + flutter ---------------------------------------------------------
energy = np.asarray(c["energy"], float)
e = frames_to_samples(energy / energy.max(), 0.18)
p = frames_to_samples(np.asarray(c["pan"]) * 1.6, 0.25)
white = rng.standard_normal(N)
low = norm(band(white, 260, 1400, 0.4))
air = norm(band(white, 1800, 7500, 0.5))
# wingbeat texture: noise AM'd by a slow random signal around 9–16 Hz
mod = norm(band(rng.standard_normal(N), 7, 18, 0.6))
flutter = air * (0.55 + 0.45 * mod)
bright = np.clip(e * 1.3, 0, 1)
rush = low * e**1.1 * 0.55 + flutter * (e**1.4) * (0.25 + 0.45 * bright)
L += pan2(rush, p)


# --- flaps -------------------------------------------------------------------
def grain(dur, lo, hi, attack, decay, seed):
    n = int(dur * SR)
    g = band(np.random.default_rng(seed).standard_normal(n * 4), lo, hi, 0.4)[:n]
    tt = np.arange(n) / SR
    env = np.minimum(1, tt / attack) * np.exp(-np.maximum(0, tt - attack) / decay)
    return norm(g * env)


FLAPS = [grain(0.11, 500, 3200, 0.008, 0.03, s) for s in range(8)]
for k, (ft, fp, fn) in enumerate(c["flaps"]):
    g = FLAPS[k % 8] * (0.10 + 0.32 * fn)
    i0 = int(ft * SR)
    i1 = min(N, i0 + len(g))
    L[i0:i1] += pan2(g[: i1 - i0], np.full(i1 - i0, fp * 1.6))


# --- set: one tick per landing bird -------------------------------------------
def tick(seed):
    r = np.random.default_rng(seed)
    n = int(0.025 * SR)
    tt = np.arange(n) / SR
    f = r.uniform(2600, 5200)
    tone = np.sin(2 * np.pi * f * tt) * 0.6 + np.sin(2 * np.pi * f * 1.51 * tt) * 0.3
    noise = band(r.standard_normal(n * 4), 2000, 9000, 0.5)[:n] * 0.5
    return norm((tone + noise) * np.exp(-tt / 0.0045))


TICKS = [tick(s) for s in range(16)]
for k, (lt, lp) in enumerate(c["lands"]):
    g = TICKS[k % 16] * rng.uniform(0.04, 0.09)
    i0 = int(lt * SR)
    i1 = min(N, i0 + len(g))
    L[i0:i1] += pan2(g[: i1 - i0], np.full(i1 - i0, lp * 1.7))
# lift-off: a softer, lower tick as each glyph breaks back into a bird
for k, (lt, lp) in enumerate(c["lifts"]):
    g = TICKS[(k + 5) % 16] * rng.uniform(0.015, 0.035)
    g = band(g, 0, 2500)
    i0 = int(lt * SR)
    i1 = min(N, i0 + len(g))
    L[i0:i1] += pan2(g[: i1 - i0], np.full(i1 - i0, lp * 1.7))

# --- glint + flash: glassy partials --------------------------------------------
PARTIALS = [880.0, 1318.5, 1760.0, 2217.5, 2637.0]  # A5 E6 A6 C#7 E7
gs, fl = c["glint"], c["flash"]
sweep = np.clip((t - gs) / 2.3, 0, 1)
sweep_env = np.sin(np.pi * sweep) ** 2 * (t < gs + 2.3)
flash_env = np.where(t >= fl, np.exp(-np.maximum(0, t - fl) / 0.9), 0) * np.minimum(
    1, np.maximum(0, t - fl) / 0.03
)
glass = np.zeros(N)
for j, f in enumerate(PARTIALS):
    ph = rng.uniform(0, 2 * np.pi)
    vib = 1 + 0.0015 * np.sin(2 * np.pi * (4.5 + j * 0.3) * t)
    glass += np.sin(2 * np.pi * f * vib * t + ph) / (1 + j * 0.6)
glass = norm(glass)
# the sweep travels left → right, so does the sound
sweep_pan = -0.8 + 1.6 * sweep
L += pan2(glass * sweep_env * 0.07, sweep_pan)
L += pan2(glass * flash_env * 0.11, np.zeros(N))

# --- drone ---------------------------------------------------------------------
mass = frames_to_samples(np.asarray(c["count"], float) / max(c["count"]), 0.8)
word = np.clip((t - 18.5) / 1.5, 0, 1) * np.clip((27.0 - t) / 1.5, 0, 1)
drone = (
    np.sin(2 * np.pi * 55 * t) * 0.6
    + np.sin(2 * np.pi * 82.41 * t) * 0.35
    + np.sin(2 * np.pi * 110 * t) * 0.2
)
drone_env = np.clip(mass * 0.9 + word * 0.6, 0, 1) ** 1.5 * np.clip(t / 4, 0, 1)
L += pan2(drone * drone_env * 0.045, np.zeros(N))

# --- the period ------------------------------------------------------------------
tok_t = 31.62 + 0.28 * 0.75
n = int(0.25 * SR)
tt = np.arange(n) / SR
tok = (
    np.sin(2 * np.pi * 740 * tt) * np.exp(-tt / 0.045) * 0.7
    + np.sin(2 * np.pi * 1310 * tt) * np.exp(-tt / 0.02) * 0.35
    + band(rng.standard_normal(n * 4), 300, 4000)[:n] * np.exp(-tt / 0.004) * 0.6
)
tok = norm(tok) * 0.42
i0 = int(tok_t * SR)
L[i0 : i0 + n] += pan2(tok, np.zeros(n))

# --- the address resolves: one soft tick per letter, outward from the dot
for k in range(8):
    if k == 4:
        continue
    tr = 31.98 + 0.07 * abs(k - 4)
    g = TICKS[(k * 3) % 16] * 0.16
    i0 = int(tr * SR); i1 = min(N, i0 + len(g))
    L[i0:i1] += pan2(g[:i1 - i0], np.full(i1 - i0, (k - 4) * 0.12))

# --- room tone, fades ---------------------------------------------------------------
room = norm(band(rng.standard_normal(N), 40, 900, 0.6)) * 0.006
L += pan2(room, np.zeros(N))
fade = np.clip(t / 0.3, 0, 1) * np.clip((DUR - t) / 0.8, 0, 1)
L *= fade[:, None]

peak = np.max(np.abs(L))
L = L / peak * 10 ** (-1.0 / 20)
pcm = (L * 32767).astype("<i2")
with wave.open(out_path, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
rms = np.sqrt(np.mean(L**2))
print("wrote", out_path, f"{DUR}s", f"rms {20*np.log10(rms):.1f} dBFS")
