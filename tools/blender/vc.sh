#!/bin/bash
# vc.sh <chiqish.png> <gradus> nom1 nom2 ...   (art/city/<nom>.glb)
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; o=$1; a=$2; shift 2
"$B" -b --factory-startup --python-exit-code 1 --python tools/blender/view_city.py -- "$o" "$a" $(for n in "$@"; do echo art/city/$n.glb; done) </dev/null 2>&1 | grep "\[view\]\|Error"
