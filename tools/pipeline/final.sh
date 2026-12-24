#!/bin/bash
# final.sh : everything after an export build: maps, all liveries, small sheets, cockpit, glass, tip lights, far model, copy to tex, Unity build + checks + package. Does NOT install.
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; W='C:\Users\user\Desktop\KiowaMod\work'; cd "$(dirname "$0")/../.."; T=$(date +%s)
bash tools/pipeline/post.sh || exit 1
(cd blender; bash ../tools/pipeline/audit.sh) & (cd blender; "$B" -b --python-exit-code 1 -P klod.py -- "$W" </dev/null 2>&1 | grep -E "LOD TOTAL|LOD EXPORTED|Error"); wait
n=0; for f in work/texprev/*.png; do g=work/tex/$(basename $f); [ -e "$g" ] && [ "$f" -nt "$g" ] && { cp -p "$f" "$g"; n=$((n+1)); }; done; echo "copied $n sheets, $(( $(date +%s)-T ))s"
bash tools/pipeline/pylons_full.sh; echo "exit $? total $(( $(date +%s)-T ))s"
