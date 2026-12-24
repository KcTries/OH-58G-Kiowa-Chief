#!/bin/bash
# build.sh [--export] : model build, log in work/build_opt.log, problems and counts on screen
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; cd /c/Users/user/Desktop/KiowaMod/blender; T=$(date +%s)
"$B" -b --python-exit-code 1 -P build_kiowa.py -- "C:/Users/user/Desktop/KiowaMod/work" "$@" </dev/null > ../work/build_opt.log 2>&1; R=$?; echo "exit $R $(( $(date +%s)-T ))s"
grep -E "Error|line [0-9]+, in|WARN|TIDY|LEAN" ../work/build_opt.log | head -30
awk -F'\t' '$2!="Kiowa_Cockpit"&&$2!="Kiowa_SimpleInterior"&&$2!="Kiowa_Guts"{T+=$4} {A+=$4} END{print "outside pieces",T,"all",A}' ../work/pieces.tsv
exit $R
