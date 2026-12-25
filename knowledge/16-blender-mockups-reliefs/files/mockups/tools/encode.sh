#!/usr/bin/env bash
# Encode a rendered PNG sequence for the web.
#
#   tools/encode.sh out/lid 30 '#fafafa'
#
# Produces three files next to the sequence:
#   lid.mp4     H.264 over a flat background — the one to actually ship
#   lid.webm    VP9 with alpha — Chrome/Firefox only, Safari cannot play it
#   poster.png  the last frame, for the <video poster> and the live overlay
set -euo pipefail

DIR="${1:?usage: encode.sh <frame-dir> [fps] [background-hex]}"
FPS="${2:-30}"
BG="${3:-#fafafa}"
NAME="$(basename "$DIR")"

cd "$DIR"
LAST="$(ls frame_*.png | tail -1)"
cp "$LAST" poster.png

# Pad to even dimensions up front: libx264 and VP9 both reject odd width/height.
FIRST="$(ls frame_*.png | head -1)"
probe() { ffprobe -v error -select_streams v -show_entries stream=width,height \
  -of csv=p=0:s=x "$1"; }
if [ "$(probe "$FIRST")" != "$(probe "$LAST")" ]; then
  echo "error: ${FIRST} is $(probe "$FIRST") but ${LAST} is $(probe "$LAST")." >&2
  echo "       Leftover frames from an earlier render — clear ${DIR} and re-render." >&2
  exit 1
fi
W="$(ffprobe -v error -select_streams v -show_entries stream=width -of csv=p=0 "$LAST")"
H="$(ffprobe -v error -select_streams v -show_entries stream=height -of csv=p=0 "$LAST")"
W=$(( (W + 1) / 2 * 2 ))
H=$(( (H + 1) / 2 * 2 ))
echo "encoding ${DIR} at ${W}x${H} @ ${FPS}fps"

# Flattened H.264. Works everywhere including Safari and iOS, so this is the
# default deliverable; the flat background stands in for the page colour.
ffmpeg -y -framerate "$FPS" -i frame_%04d.png \
  -f lavfi -i "color=c=${BG}:s=${W}x${H}:r=${FPS}" \
  -filter_complex "[0:v]pad=${W}:${H}:0:0:color=#00000000[fg];[1:v][fg]overlay=shortest=1,format=yuv420p" \
  -c:v libx264 -crf 20 -movflags +faststart "../${NAME}.mp4"

# VP9 with a real alpha channel. -auto-alt-ref 0 is required: without it the
# alpha plane is dropped and the video renders opaque black.
ffmpeg -y -framerate "$FPS" -i frame_%04d.png \
  -vf "pad=${W}:${H}:0:0:color=#00000000" \
  -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 32 -auto-alt-ref 0 \
  "../${NAME}.webm"

echo "wrote ../${NAME}.mp4, ../${NAME}.webm and ${DIR}/poster.png"
