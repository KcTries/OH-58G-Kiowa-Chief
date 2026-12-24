#!/bin/bash
# shot.sh <livery> <outprefix> "name:x,y,z,tx,ty,tz,lens"|viewname ... [--flags] : painted close-ups on the graphics card (work/texprev textures)
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; W='C:/Users/user/Desktop/KiowaMod/work/before'; L=$1; O=$2; shift 2; N=(); F=()
for a in "$@"; do case $a in --*) F+=("$a");; *:*) N+=("${a%%:*}"); F+=("--v=$a");; *) N+=("$a");; esac; done
cd "$(dirname "$0")/../../blender"; "$B" -b --python-exit-code 1 -P kflareprev.py -- "$W" $L "$W/armed/$O" "$(IFS=,; echo "${N[*]}")" --gpu "${F[@]}" </dev/null 2>&1 | grep -E "Error|line [0-9]+, in|FLARE DONE"
