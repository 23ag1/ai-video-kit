"""Render sfx/*.wav (float32, 48k stereo, peak-normalised to -6 dBFS for impulsive, RMS -30 for textures),
a QC table and sfx_contact_*.png."""
import os, json, sys
import numpy as np
from scipy.io import wavfile
from scipy import signal
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import synth

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "sfx")
os.makedirs(OUT, exist_ok=True)
TEXTURES = {"room_tone_paper", "wind_gentle", "drone_A", "flock_far_to_near", "flock_small_landing"}

lib = synth.library()
qc = {}
for name, x in lib.items():
    if name in TEXTURES:
        rms = np.sqrt(np.mean(x ** 2))
        x = x * (10 ** (-30 / 20) / rms)
    else:
        x = x * (10 ** (-6 / 20) / np.abs(x).max())
    x = x - x.mean(0)  # no DC
    x = np.clip(x, -1, 1)
    lib[name] = x
    wavfile.write(os.path.join(OUT, name + ".wav"), synth.SR, x.astype(np.float32))
    k = int(0.02 * synth.SR)
    qc[name] = dict(
        dur=round(len(x) / synth.SR, 2),
        peak_db=round(20 * np.log10(np.abs(x).max()), 1),
        rms_db=round(20 * np.log10(np.sqrt(np.mean(x ** 2))), 1),
        first_abs=float(np.abs(x[0]).max()), last_abs=float(np.abs(x[-1]).max()),
        head20ms_peak=float(np.abs(x[:k]).max()), tail20ms_peak=float(np.abs(x[-k:]).max()),
        max_step=float(np.abs(np.diff(x, axis=0)).max()),
    )
json.dump(qc, open(os.path.join(HERE, "sfx_qc.json"), "w"), indent=1)

names = list(lib)
chunks = [names[:12], names[12:]]
for ci, ch in enumerate(chunks):
    cols, rows = 3, int(np.ceil(len(ch) / 3))
    fig = plt.figure(figsize=(18, 3.1 * rows))
    gs = fig.add_gridspec(rows * 2, cols, height_ratios=[1, 2] * rows, hspace=0.35)
    for i, nm in enumerate(ch):
        r, c = divmod(i, cols)
        x = lib[nm]
        m = x.mean(1)
        t = np.arange(len(m)) / synth.SR
        a1 = fig.add_subplot(gs[2 * r, c])
        a1.plot(t[::20], x[::20, 0], lw=0.4, color="C0")
        a1.plot(t[::20], x[::20, 1], lw=0.4, color="C1", alpha=0.7)
        a1.set_title(f"{nm}  {qc[nm]['dur']}s  pk {qc[nm]['peak_db']} rms {qc[nm]['rms_db']}", fontsize=8)
        a1.set_xlim(0, t[-1]); a1.set_ylim(-1, 1); a1.tick_params(labelsize=6)
        a2 = fig.add_subplot(gs[2 * r + 1, c])
        f, tt, S = signal.spectrogram(m, synth.SR, nperseg=2048, noverlap=1536)
        a2.pcolormesh(tt, f, 10 * np.log10(S + 1e-14), vmin=-120, vmax=-40, shading="auto")
        a2.set_ylim(0, 10000); a2.tick_params(labelsize=6)
    fig.savefig(os.path.join(HERE, f"sfx_contact_{ci + 1}.png"), dpi=55, bbox_inches="tight")
    plt.close(fig)
print(json.dumps(qc, indent=0)[:3000])
