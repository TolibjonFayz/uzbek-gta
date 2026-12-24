#!/bin/bash
# v3.sh <id> [--fast ...] : modelni qurib, bosqichlar varag'ini yig'adi
id=$1; shift
"/c/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python-exit-code 1 --python tools/blender/cars3.py -- $id art/v3 "$@" 2>&1 | grep "\[v3\]\|Error\|line " | grep -v "render st"
python - $id <<'PY'
import sys
from PIL import Image
d='art/v3/'+sys.argv[1]+'/'
def sheet(fs,cols,name,w=900,h=540):
    s=Image.new('RGB',(cols*w,-(-len(fs)//cols)*h))
    for k,f in enumerate(fs): s.paste(Image.open(d+f).convert('RGB').resize((w,h)),((k%cols)*w,k//cols*h))
    s.save(d+name,quality=90)
sheet(['st4_detallar.png','st5_orqa.png','st5_yuz.png','st5_yon.png'],2,'korinish.jpg')
PY
