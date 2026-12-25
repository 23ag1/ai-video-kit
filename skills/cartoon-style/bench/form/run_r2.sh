#!/bin/zsh
# round 2 pipeline: geometry -> textures -> render -> sheet. usage: ./run_r2.sh [skip-base]
B=/Applications/Blender.app/Contents/MacOS/Blender; HERE=$(cd "$(dirname "$0")" && pwd); cd "$HERE"
W=~/Desktop/cartoon-pipeline/form/probe_base/_work
[ -f $W/r1/info_kid.json ] || cp $W/info_kid.json $W/r1/info_kid.json
$B -b -P cf_base.py -- geom 2>&1 | grep -E "GEOM|Error|Traceback|line [0-9]+" | head -20
/usr/local/bin/python3 cf_base.py tex 2>&1 | tail -5
$B -b -P cf_base.py -- render ${1:-kid} 2>&1 | grep -E "RENDER|Error|Traceback|line [0-9]+" | head -20
/usr/local/bin/python3 cf_base_sheet.py 2>&1 | tail -3 | cut -c1-2500
