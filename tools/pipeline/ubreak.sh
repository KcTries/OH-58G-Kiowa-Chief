#!/bin/bash
# ubreak.sh : how the covers come off (KiowaPlayBreak) -> work/play_BREAK.txt and a short list
cd /c/Users/user/Desktop/KiowaMod; KIOWA_MODS=OH58D_Kiowa KIOWA_BREAK=1 LIMIT=110 bash tools/pipeline/uplay.sh; cp work/unity_play.txt work/play_BREAK.txt; grep "patches\|BREAK TEST\|CALL" work/play_BREAK.txt | sort | uniq -c
awk '/^==/{p=($0 !~ /PLACEHOLDER/ && $0 !~ /fuselage_aft|engine/)} p' work/play_BREAK.txt | grep -v "^  0.10\|still joined\|^gear\| body \|^ERR" | grep -oE "^==.*|^  [0-9.]+s|cowl_[FA] (moved|thrown)[^,]*(, (solid|STILL)[^,]*)?" | sed 's/ turned/ t/g; s/ moved / /g' | awk '/^==/{printf "\n%s\n",$0;next} /^  [0-9]/{printf "\n %s ",$1;next} {printf "| %s ",$0}'
