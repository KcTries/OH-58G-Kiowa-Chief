#!/bin/bash
# audit.sh : test every label of all liveries against seams, rivets, fittings and steps (about 35 s); pictures work/audit_{R,L,T}.png
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; W='C:/Users/user/Desktop/KiowaMod/work'; cd "$(dirname "$0")/../../blender"
"$B" -b --python-exit-code 1 -P kpaint.py -- "$W" "$W/texaud" livery_boscali_drab --audit </dev/null > ../work/audit.log 2>&1; grep -E "Error|line [0-9]+, in|AUDIT|dirty" ../work/audit.log | cut -c1-230
