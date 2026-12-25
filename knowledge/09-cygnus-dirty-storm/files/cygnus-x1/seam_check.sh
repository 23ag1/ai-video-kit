#!/bin/bash
# Seam check of a looping frame sequence: PSNR between each adjacent pair vs the wrap pair (last -> first).
#   seam_check.sh <frames dir> <prefix> <N> [out.txt]
set -euo pipefail
dir=$1; p=$2; N=$3; out=${4:-$dir/seam_psnr.txt}
ffmpeg -hide_banner -loglevel error -y -framerate 30 -i "$dir/${p}_%04d.png" -framerate 30 -start_number 1 -i "$dir/${p}_%04d.png" \
  -frames:v $((N - 1)) -lavfi "[0:v][1:v]psnr=stats_file=$out" -f null -
last=$(printf '%s/%s_%04d.png' "$dir" "$p" $((N - 1))); first=$(printf '%s/%s_%04d.png' "$dir" "$p" 0)
ffmpeg -hide_banner -i "$last" -i "$first" -lavfi psnr -f null - 2>&1 | grep -o 'average:[^ ]*' | head -1
python3 - "$out" <<'PY'
import re, sys, statistics
v = [float(m.group(1)) for l in open(sys.argv[1]) for m in [re.search(r'psnr_avg:(\S+)', l)] if m]
print(f'adjacent pairs {len(v)}: median PSNR {statistics.median(v):.2f} dB, min {min(v):.2f}, max {max(v):.2f}')
PY
