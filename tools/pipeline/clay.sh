#!/bin/bash
# clay.sh out "x,y,z,tx,ty,tz,lens" ... : quick untextured GPU pictures of work/kiowa_kspace.blend (glass dark blue)
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; O=$1; shift
"$B" -b --python-exit-code 1 -P /c/Users/user/Desktop/KiowaMod/blender/kclay.py -- "$O" "$@" </dev/null 2>&1 | grep -E "Error|line [0-9]+|CLAY"
