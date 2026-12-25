#!/bin/bash
# Seamless loop from rendered frames: N frames of loop plus F more past its end. The first F output
# frames crossfade the frames past the end (N..N+F-1) into the loop's first ones (0..F-1), so the
# last frame of the loop runs straight on into the first. Flashes and bombs repeat every N frames,
# so they match on both sides; only the smoke blends.
#
#   make_loop.sh <frames dir> <prefix> <out.mp4> [N=300] [F=45] [fps=30]
set -euo pipefail
dir=$1; prefix=$2; out=$3; N=${4:-300}; F=${5:-45}; FPS=${6:-30}

ffmpeg -hide_banner -loglevel error -y -framerate "$FPS" -i "$dir/${prefix}_%04d.png" -filter_complex "
[0:v]format=gbrp,split=3[x][y][z];
[x]trim=start_frame=0:end_frame=$F,setpts=PTS-STARTPTS[head];
[y]trim=start_frame=$N:end_frame=$((N + F)),setpts=PTS-STARTPTS[tail];
[z]trim=start_frame=$F:end_frame=$N,setpts=PTS-STARTPTS[mid];
[tail][head]blend=all_expr='A*(1-N/$((F - 1)))+B*(N/$((F - 1)))'[mix];
[mix][mid]concat=n=2:v=1:a=0,format=yuv420p[v]" \
  -map '[v]' -c:v libx264 -preset slow -crf 16 -r "$FPS" -movflags +faststart "$out"
