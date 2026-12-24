#!/bin/bash
# cb.sh <skript.py> nom1,nom2 nom3,nom4 ...  — guruhlarni parallel quradi
B="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"; s=$1; shift
for g in "$@"; do "$B" -b --factory-startup --python-exit-code 1 --python tools/blender/$s -- $g </dev/null 2>&1 | grep "\[city\]\|Error\|line " & done; wait
