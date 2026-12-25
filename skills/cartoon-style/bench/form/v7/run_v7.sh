#!/bin/bash
# v7 bodies: build, assemble (placeholder heads and real heads), sheets. usage: run_v7.sh [heads.blend]
B=/Applications/Blender.app/Contents/MacOS/Blender; D=$(cd "$(dirname "$0")" && pwd); CP=~/Desktop/cartoon-pipeline; BL=$CP/_work/v7/bodies.blend
HEADS=${1:-$CP/_work/v7/heads.blend}; STYLE=feature-film; [ -f ~/.claude/skills/cartoon-style/styles/feature-film/style.json ] || STYLE=feature-3d
cd "$D"
$B -b -P bodies_v7.py -- $BL
$B -b $BL -P v7_assemble.py -- none $CP/cast_v7/work_ph $STYLE
/usr/local/bin/python3 v7_sheet.py $CP/cast_v7/work_ph $CP/cast_v7/bodies_v7_1100.jpg $CP/cast_v7/numbers_placeholder.json
if [ -f "$HEADS" ]; then
  $B -b $BL -P v7_assemble.py -- $HEADS $CP/cast_v7/work_real $STYLE
  /usr/local/bin/python3 v7_sheet.py $CP/cast_v7/work_real $CP/cast_v7/cast_v7_1100.jpg $CP/cast_v7/body_numbers.json
fi
