#!/bin/bash
# run.sh build <script>   |  run.sh view <glb> <out.jpg> <spec> [opts...]
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; H="D:/Claude Code/MagicGG/art/blender/characters"; M="D:/Claude Code/MagicGG/apps/client/public/models"; P="D:/Claude Code/MagicGG/art/preview/characters"
if [ "$1" = build ]; then "$B" -b -P "$H/$2.py" 2>&1 | grep -vE "^(Blender|\s*$|Read|Info)|INFO|glTF import|Fra:" | tail -${3:-14}
else shift; g="$1"; o="$2"; s="$3"; shift 3; "$B" -b -P "$H/preview.py" -- "$M/$g.glb" "$P/$o.jpg" "$s" "$@" 2>&1 | grep -E "CHECK|SHEET|Error|error|line " ; fi
