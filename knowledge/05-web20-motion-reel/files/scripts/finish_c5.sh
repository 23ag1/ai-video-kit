#!/bin/zsh
# chunk 5 (run ONLY after the owner's «go» and after render6/c5 is complete):
#  1) encode render6/c5 (frames 3604..5033) with web20.wav from 60.066667 → temp → verify → ~/Desktop/web20-chunk5.mp4 (+ copy to ~/Movies/web20)
#  2) link render6/full13 frames 3604+ to render6/c5, encode the FULL film 0–83.9 with audio from 0 → render6/web20-full.mp4 (+ Desktop + ~/Movies/web20)
#  3) one ±3-frame event sheet qa4/chunk5_events.png
# Step 2 must wait until the chunk-3/4 encoders are finished: refuses to run while another ffmpeg or frames4c*.mjs is alive (except our own).
cd ~/films/showcase
F=/opt/homebrew/bin/ffmpeg; MV=~/Movies/web20; mkdir -p $MV
N=$(ls render6/c5f/*.jpg | wc -l | tr -d ' '); [ "$N" -ne 1430 ] && { echo "render6/c5f has $N frames, expected 1430"; exit 1; }
OUT=~/Desktop/web20-chunk5.mp4; TMP=~/Desktop/.web20-chunk5.tmp.mp4
$F -loglevel error -y -framerate 60 -start_number 3604 -i render6/c5f/%05d.jpg -ss 60.066667 -t $(echo "scale=6; $N/60" | bc) -i music/user/web20.wav \
  -map 0:v -map 1:a -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 320k -shortest -movflags +faststart $TMP || exit 1
ERR=$($F -v error -i $TMP -f null - 2>&1); [ -n "$ERR" ] && { echo "VERIFY FAILED: $ERR"; exit 1; }
mv -f $TMP $OUT && cp -f $OUT $MV/ && stat -f "%N %z bytes %Sm" $OUT $MV/web20-chunk5.mp4
# event sheet
EV=(60.067 60.543 60.864 62.036 62.416 62.977 63.201 63.862 64.629 64.805 66.208 67.483 68.107 68.257 71.463 72.245 73.376 73.823 74.331 74.501 75.263 75.963 76.238 77.283 79.003 79.565 81.929)
L=qa4/c5_events.txt; : > $L
for e in $EV; do f=$(python3 -c "import math;print(math.ceil($e*60-1e-6))"); for d in -3 -2 -1 0 1 2 3; do g=$((f+d)); [ $g -gt 5033 ] && g=5033; [ $g -lt 3604 ] && g=3604; printf "file '%s/render6/c5f/%05d.jpg'\n" $PWD $g >> $L; done; done
$F -loglevel error -y -f concat -safe 0 -i $L -vf "scale=274:-1,tile=7x${#EV}:padding=4:color=black" -frames:v 1 qa4/chunk5_events.png && echo "SHEET qa4/chunk5_events.png"
# full film (only with FULL=1; the coordinator builds it after chunk 4)
[ -z "$FULL" ] && { echo 'full film skipped (set FULL=1)'; exit 0; }
if pgrep -fl "frames4c[0-9]*\.mjs|ffmpeg" | grep -v $$ | grep -q .; then echo "other encoders/renders running — full film NOT encoded yet; rerun later"; pgrep -fl "frames4c[0-9]*\.mjs|ffmpeg"; exit 2; fi
for f in $(seq 3604 5033); do ln -sf $PWD/render6/c5f/$(printf %05d $f).jpg render6/full13/$(printf %05d $f).jpg; done
NF=$(ls render6/full13/*.jpg | wc -l | tr -d ' '); [ "$NF" -ne 5034 ] && { echo "full13 has $NF frames, expected 5034"; exit 1; }
FO=render6/web20-full.mp4; FT=render6/.web20-full.tmp.mp4
$F -loglevel error -y -framerate 60 -start_number 0 -i render6/full13/%05d.jpg -i music/user/web20.wav -t 83.9 \
  -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -c:a aac -b:a 320k -shortest -movflags +faststart $FT || exit 1
ERR=$($F -v error -i $FT -f null - 2>&1); [ -n "$ERR" ] && { echo "VERIFY FAILED (full): $ERR"; exit 1; }
mv -f $FT $FO && cp -f $FO ~/Desktop/web20-full.mp4 && cp -f $FO $MV/web20-full.mp4 && stat -f "%N %z bytes %Sm" ~/Desktop/web20-full.mp4 $MV/web20-full.mp4
