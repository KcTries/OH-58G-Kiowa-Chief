#!/bin/bash
# maps.sh : texture-space geometry maps (the layout repacks on every export build), five jobs side by side, about 110 s
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; W='C:\Users\user\Desktop\KiowaMod\work'; cd "$(dirname "$0")/../../blender"; T=$(date +%s)
for k in pos nrm reg ao mms; do ( "$B" -b --python-exit-code 1 -P kgeo_maps.py -- "$W" $k </dev/null 2>&1 | grep -E "Error|line [0-9]+, in" ) & done; wait; echo "maps $(( $(date +%s)-T ))s"
