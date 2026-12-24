# pc.sh <dir under work> [--half] : paint the cockpit
B="/c/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe"; cd /c/Users/user/Desktop/KiowaMod/blender; W="C:\\Users\\user\\Desktop\\KiowaMod\\work\\$1"; shift
timeout 250 "$B" -b --python-exit-code 1 -P kpaint_cockpit.py -- "$W" 'C:\Users\user\Desktop\KiowaMod\work\texprev' "$@" </dev/null 2>&1 | grep -E "PAINT|Error|line [0-9]+"
