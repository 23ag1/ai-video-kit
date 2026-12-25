#!/bin/zsh
# usage: ./run_genres.sh <style...> [--keep]   styles: feature-3d tv-2d warm-ink soft-clay  (cast of 3 in ONE scene, 4 shots each) -> ~/Desktop/cartoon-pipeline/styles/<style>/frames
B=/Applications/Blender.app/Contents/MacOS/Blender; HERE=$(cd "$(dirname "$0")" && pwd); cd "$HERE"
ST=(); while (( $# )) && [[ $1 != --* ]]; do ST+=($1); shift; done; KEEP=("$@")
for s in $ST; do $B -b -P cf_genre.py -- $s $KEEP 2>&1 | grep -E "GENRE|MODELCHECK|SHOT|FLAGGED|GTEX|Error|Traceback|rror|line [0-9]+" | head -30; done
