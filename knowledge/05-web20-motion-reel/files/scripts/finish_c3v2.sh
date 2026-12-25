#!/bin/zsh
# chunk 3: encode render6/c3 (frames 1800..2745) with web20.wav 30.0–45.7667 → temp → verify → ~/Desktop/web20-chunk3-v2.mp4; one ±3-frame event sheet
cd ~/films/showcase
F=/opt/homebrew/bin/ffmpeg
OUT=~/Desktop/web20-chunk3-v2.mp4; TMP=~/Desktop/.web20-chunk3-v2.tmp.mp4
N=$(ls render6/c3v2/*.jpg | wc -l | tr -d ' ')
$F -loglevel error -y -framerate 60 -start_number 1800 -i render6/c3v2/%05d.jpg -ss 30.0 -t $(echo "scale=6; $N/60" | bc) -i music/user/web20.wav \
  -map 0:v -map 1:a -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 320k -shortest -movflags +faststart $TMP || exit 1
ERR=$($F -v error -i $TMP -f null - 2>&1); if [ -n "$ERR" ]; then echo "VERIFY FAILED: $ERR"; exit 1; fi
mv -f $TMP $OUT && echo "OK $OUT frames=$N"
# event sheet: rows = events, columns = frames −3..+3 around the first frame that shows the event
EV=(30.046 30.195 30.355 31.233 32.320 32.487 32.905 34.301 34.524 35.462 35.598 37.319 38.074 40.521 41.632 41.943 42.397 42.877 43.850 45.269)
L=qa4/c3v2_events.txt; : > $L
for e in $EV; do f=$(python3 -c "import math;print(math.ceil($e*60-1e-6))"); for d in -3 -2 -1 0 1 2 3; do g=$((f+d)); printf "file '%s/render6/c3v2/%05d.jpg'\n" $PWD $g >> $L; done; done
$F -loglevel error -y -f concat -safe 0 -i $L -vf "scale=274:-1,tile=7x${#EV}:padding=4:color=black" -frames:v 1 qa4/chunk3v2_events.png && echo "SHEET qa4/chunk3_events.png"
