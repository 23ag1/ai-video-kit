#!/bin/bash
# v7.2 cast sheet: re-assemble + re-render from heads.blend.  usage: run_v72.sh <out_name> [heads.blend]
# -> cast_v7/<out_name>_1100.jpg, cast_v7/body_numbers_<out_name without leading cast_>.json, cast_v7/work72_<out_name>/ (needs _work/v7/bodies_v72.blend)
B=/Applications/Blender.app/Contents/MacOS/Blender; D=$(cd "$(dirname "$0")" && pwd); CP=~/Desktop/cartoon-pipeline
N=${1:?usage: run_v72.sh <out_name> [heads.blend]}; HEADS=${2:-$CP/_work/v7/heads.blend}
[ -f "$HEADS" ] || { echo "no heads: $HEADS"; exit 1; }
age=$(( $(date +%s) - $(stat -f %m "$HEADS") )); [ $age -lt 125 ] && { echo "heads.blend is ${age}s old, waiting"; sleep $((125-age)); }
STYLE=feature-film; [ -f ~/.claude/skills/cartoon-style/styles/feature-film/style.json ] || STYLE=feature-3d
cd "$D" && $B -b $CP/_work/v7/bodies_v72.blend -P v72_assemble.py -- "$HEADS" $CP/cast_v7/work72_$N $STYLE > $CP/cast_v7/work72_$N.log 2>&1 || { tail -5 $CP/cast_v7/work72_$N.log; exit 1; }
/usr/local/bin/python3 v7_sheet.py $CP/cast_v7/work72_$N $CP/cast_v7/${N}_1100.jpg $CP/cast_v7/body_numbers_${N#cast_}.json | tail -1
