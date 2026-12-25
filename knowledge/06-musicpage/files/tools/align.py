# align.py — known lyrics → word timings that land on the voice.
# Whisper transcription drifts 0.4–1 s on rap over a beat, so we don't transcribe: demucs pulls the vocal stem out,
# then stable-ts force-aligns the given text (faster-whisper large-v3) to that stem. Lines of lyrics.txt = on-screen lines.
#
#   PYTHONPATH=.pydeps ~/comfyui/.venv/bin/python tools/align.py <track.wav> <lyrics.txt> <out.json> [--start S --end E]
#
# out.json: [{w, t0, t1, line}] with times in seconds of the full track; line = index of the lyrics line.
import argparse, json, re, subprocess, sys, tempfile
from pathlib import Path

import numpy as np, torch
from demucs.apply import apply_model
from demucs.pretrained import get_model
import stable_whisper

PAD = 1.0  # extra audio around the excerpt so the first/last word isn't clipped by the cut


def cut(src, start, end, dst):
    args = ["ffmpeg", "-v", "error", "-y", "-ss", str(max(0.0, start)), "-i", src]
    if end is not None:
        args += ["-t", str(end - max(0.0, start))]
    subprocess.run(args + ["-ac", "2", "-ar", "44100", dst], check=True)


def vocals(src, dst):
    model = get_model("htdemucs").eval()
    sr = 44100  # cut() writes 44.1 kHz stereo; raw f32 through ffmpeg avoids torchaudio's codec backends
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"], check=True, capture_output=True).stdout
    wav = torch.from_numpy(np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).T.copy())
    ref = wav.mean(0)
    x = (wav - ref.mean()) / ref.std()
    with torch.no_grad():
        out = apply_model(model, x[None], device="mps" if torch.backends.mps.is_available() else "cpu")[0]
    voc = out[model.sources.index("vocals")] * ref.std() + ref.mean()
    pcm = voc.cpu().numpy().T.astype(np.float32).tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(sr), "-i", "-", dst], input=pcm, check=True)


def norm(s):
    return re.sub(r"[^\w-]", "", s.lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("track"); ap.add_argument("lyrics"); ap.add_argument("out")
    ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--end", type=float)
    ap.add_argument("--lang", default="ru"); ap.add_argument("--model", default="large-v3")
    a = ap.parse_args()

    lines = [l.strip() for l in Path(a.lyrics).read_text().splitlines() if l.strip()]
    tokens = [(w, i) for i, l in enumerate(lines) for w in l.split()]
    if not tokens:
        sys.exit("lyrics file is empty")

    t_from = max(0.0, a.start - PAD)
    with tempfile.TemporaryDirectory() as tmp:
        clip, voc = f"{tmp}/clip.wav", f"{tmp}/vocals.wav"
        cut(a.track, t_from, None if a.end is None else a.end + PAD, clip)
        vocals(clip, voc)
        model = stable_whisper.load_faster_whisper(a.model, device="cpu", compute_type="int8")
        res = model.align(voc, " ".join(w for w, _ in tokens), language=a.lang)

    got = [w for seg in res.segments for w in seg.words]
    # stable-ts keeps the given words in order; map them back to lyrics tokens by order, check by spelling
    if len(got) != len(tokens):
        sys.exit(f"aligner returned {len(got)} words for {len(tokens)} lyrics words")
    out = []
    for (w, line), g in zip(tokens, got):
        if norm(g.word) != norm(w):
            sys.exit(f"word mismatch: lyrics '{w}' vs aligned '{g.word.strip()}'")
        out.append({"w": w, "t0": round(g.start + t_from, 3), "t1": round(g.end + t_from, 3), "line": line})
    Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"{len(out)} words, {len(lines)} lines → {a.out}")


if __name__ == "__main__":
    main()
