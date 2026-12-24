#!/bin/bash
# pylons_full.sh : rebuild after a pylon / weapon change, measure both sides, all checks, package, plugin. Does NOT install.
cd "$(dirname "$0")/../.."
bash tools/pipeline/unity.sh Import Build || exit 1
(timeout 60 node tools/make_tac_mock.js --built --worst 2>&1 | grep -E "texts|inside|CLIP") &
for s in R L; do KIOWA_SIDE=$s bash tools/pipeline/umounts.sh Run || exit 1; done; wait
grep -hE -A1 "box|NO SEAT" work/unity_mounts.txt work/unity_mounts_L.txt | sed 's/: box.*top is/ top/' | cut -c1-200
[ "$1" = nopackage ] && exit 0
touch work/.check_start; bash tools/pipeline/ucheck.sh Run || exit 1
[ work/unity_check.txt -nt work/.check_start ] || { echo "CHECK DID NOT RUN: unity_check.txt is old"; exit 1; }
grep -nE "BAD|: missing|MAST|CHECK FAILED" work/unity_check.txt | cut -c1-420
grep -hE "pylon weapons|jammer" work/unity_build_report.txt
bash tools/pipeline/unity.sh Package || exit 1
(cd plugin && dotnet build -c Release 2>&1 | grep -E " error |Elapsed" | sort -u | head -5)
node tools/check_package.js 2>&1 | grep "not reconnected"
ls -la --time-style=full-iso build/*.nobp plugin/bin/Release/netstandard2.1/OH58G_KiowaChief.dll; date
