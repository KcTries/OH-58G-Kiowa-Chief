#!/bin/bash
# uplay.sh : the Kiowa in Unity's play mode with the game's own scripts (KiowaPlay.Go) -> work/unity_play.txt
W=C:/Users/user/Desktop/KiowaMod/work; T=$(date +%s); rm -f $W/unity_play.txt
timeout ${LIMIT:-100} "/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe" -batchmode -projectPath C:/Users/user/Desktop/BlueprinterEditor_035/Blueprinter-Editor-0.35 -executeMethod KiowaPlay.${1:-Go} -logFile $W/unity_play.log </dev/null; echo "exit $? $(( $(date +%s)-T ))s"; grep -nE "error CS" $W/unity_play.log | head
