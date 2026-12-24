#!/bin/bash
# ufilm.sh : plays the start-up film out of the finished package (build/*.nobp), the way the game loads it -> work/unity_film.txt, work/boot/film_*.png
W=C:/Users/user/Desktop/KiowaMod/work; rm -f $W/unity_film.txt
timeout 150 "/c/Program Files/Unity/Hub/Editor/6000.3.28f1/Editor/Unity.exe" -batchmode -projectPath C:/Users/user/Desktop/BlueprinterEditor_035/Blueprinter-Editor-0.35 -executeMethod KiowaFilm.Run -logFile $W/unity_film.log </dev/null; echo "film exit $?"
grep -E "error CS" $W/unity_film.log | sort -u | head -5; cat $W/unity_film.txt; rm -f $W/boot/film_test.lz4
