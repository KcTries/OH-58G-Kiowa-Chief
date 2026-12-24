#!/bin/bash
# sync_unity.sh : copy the Unity editor scripts into unity/ so they are saved with the repo (they are worked on inside the Blueprinter project)
S="/c/Users/user/Desktop/BlueprinterEditor_035/Blueprinter-Editor-0.35/Assets/KiowaBuild"; D="$(cd "$(dirname "$0")/../.." && pwd)/unity/KiowaBuild"
mkdir -p "$D/Editor" && cp "$S/Editor.meta" "$D/" && cp "$S"/Editor/* "$D/Editor/" && ls "$D/Editor" | wc -l
