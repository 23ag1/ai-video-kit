#!/bin/zsh
# round 3 pipeline: geometry -> textures -> render (3 characters in parallel) -> sheet. usage: ./run_r3.sh [kid grandpa neighbor]
# genre mode: ./run_r3.sh --style feature-3d [tv-2d ...]  (style drives every layer of the cast; see cf_genre.py)
if [ "$1" = "--style" ]; then shift; exec "$(dirname "$0")/run_genres.sh" "$@"; fi
B=/Applications/Blender.app/Contents/MacOS/Blender; HERE=$(cd "$(dirname "$0")" && pwd); cd "$HERE"
if (( $# )); then CH=($@); else CH=(kid grandpa neighbor); fi
for c in $CH; do ($B -b -P cf_cast_base.py -- geom $c 2>&1 | grep -E "GEOM|Error|Traceback|line [0-9]+" | head -12) & done; wait
/usr/local/bin/python3 cf_cast_tex.py $CH 2>&1 | tail -5
for c in $CH; do ($B -b -P cf_cast_base.py -- render $c 2>&1 | grep -E "RENDER|Error|Traceback|line [0-9]+|rror" | head -14) & done; wait
[ -f cf_cast_sheet.py ] && /usr/local/bin/python3 cf_cast_sheet.py 2>&1 | tail -3 | cut -c1-3000
