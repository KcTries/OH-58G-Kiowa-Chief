#!/bin/bash
# post.sh : after an export build (layout repacks every time): geometry maps, all liveries, small sheets, cockpit
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; W='C:\Users\user\Desktop\KiowaMod\work'; S="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; cd /c/Users/user/Desktop/KiowaMod/blender; T=$(date +%s)
for k in pos nrm reg ao mms; do ( "$B" -b --python-exit-code 1 -P kgeo_maps.py -- "$W" $k </dev/null 2>&1 | grep -E "Error|line [0-9]+, in" ) & done; wait; echo "maps $(( $(date +%s)-T ))s"
LIV=livery_boscali_drab,livery_boscali_navy,livery_primeva_black,livery_primeva_desert bash $S/tx.sh paint small; echo "paint $(( $(date +%s)-T ))s"
bash $S/cockmaps.sh . | grep -E "Error|line"; bash $S/cockpaint.sh .; echo "cockpit $(( $(date +%s)-T ))s"
"$B" -b --python-exit-code 1 -P kglass.py -- "$W" </dev/null 2>&1 | grep -E "GLASS|Error"; echo "glass $(( $(date +%s)-T ))s"
