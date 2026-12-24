#!/bin/bash
# full rebuild: attachment check + export build, then the five geometry maps
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; W='C:\Users\user\Desktop\KiowaMod\work'; cd /c/Users/user/Desktop/KiowaMod/blender; S=$(date +%s)
( "$B" -b --python-exit-code 1 -P check_attached.py 2>&1 | grep -E "ATTACH|OPEN|Error|line [0-9]+, in" | grep -vE "mfd_btn|avionics|rear_floor|kick_panel|cyclic|collective|glareshield" ) &
"$B" -b --python-exit-code 1 -P build_kiowa.py -- "$W" --export 2>&1 | grep -E "Error|EXPORTED|line [0-9]+, in"; echo "build $(( $(date +%s)-S ))s"
for k in pos nrm reg ao mms; do ( "$B" -b --python-exit-code 1 -P kgeo_maps.py -- "$W" $k 2>&1 | grep -E "Error|line [0-9]+, in" ) & done; wait; echo "maps $(( $(date +%s)-S ))s"
