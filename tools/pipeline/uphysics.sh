#!/bin/bash
# unity.sh Method... : run KiowaBuild methods one after another in batch mode, stop at the first failure
W=C:/Users/user/Desktop/KiowaMod/work
for m in "$@"; do T=$(date +%s); "/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe" -batchmode -quit -projectPath C:/Users/user/Desktop/BlueprinterEditor_035/Blueprinter-Editor-0.35 -executeMethod KiowaPhysics.$m -logFile $W/unity_physics_$m.log </dev/null; R=$?
echo "$m exit $R $(( $(date +%s)-T ))s"; grep -nE "error CS|Exception|^Error|\[Kiowa\] (WARN|Import done|Build done|Package done)" $W/unity_physics_$m.log | grep -v "Licens" | head -12; [ $R -ne 0 ] && exit 1; done; exit 0
