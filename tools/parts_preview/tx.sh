#!/bin/bash
# tx.sh [paint] [small] spec...  : paint textures then render previews, two per blender, 3 blenders
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; W='C:\Users\user\Desktop\KiowaMod\work'; cd /c/Users/user/Desktop/KiowaMod/blender; LIV=${LIV:-livery_boscali_drab}; F='Error|line [0-9]+, in|DONE|missing'
while [ "$1" = paint ] || [ "$1" = small ]; do [ "$1" = paint ] && { "$B" -b --python-exit-code 1 -P kpaint.py -- "$W" "$W\\texprev" $LIV 2>&1 | grep -E "$F" & } || { for a in mms rotor; do "$B" -b --python-exit-code 1 -P kpaint_small.py -- "$W" "$W\\texprev" $a 2>&1 | grep -E "$F" & done; }; shift; done; wait
O=(); L=(); for s in "$@"; do case $s in --*) O+=("$s");; *) L+=("$s");; esac; done
for k in 0 1 2; do Q=(); for i in "${!L[@]}"; do [ $((i%3)) = $k ] && Q+=("${L[$i]}"); done; [ ${#Q[@]} -gt 0 ] && "$B" -b --python-exit-code 1 -P kpaintprev.py -- "$W" "$W\\texprev" ${LIV%%,*} "${Q[@]}" "${O[@]}" 2>&1 | grep -E "Error|line [0-9]+, in" & done; wait; echo ok
