#!/bin/bash
# v3game.sh <id>... : v3 modellarni o'yin formatiga o'tkazadi (art/<id>.glb + _lod), 4 tadan parallel
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; export B
one() { "$B" -b --factory-startup --python-exit-code 1 --python tools/blender/cars3.py -- $1 art/v3 --game 2>&1 | grep "Error\|line "
"$B" -b --factory-startup --python-exit-code 1 --python tools/blender/import_named.py -- art/v3/$1/$1_game.glb art/$1.glb 16000 --v3 2>&1 | grep "eksport\|Error\|line "; }
export -f one; printf '%s\n' "$@" | xargs -P 4 -I{} bash -c 'one {}'
