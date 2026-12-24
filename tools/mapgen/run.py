"""Bitta buyruq: tools/mapgen/.venv/Scripts/python tools/mapgen/run.py  — barcha tayyor qadamlar ketma-ket."""
import pathlib, subprocess, sys
D = pathlib.Path(__file__).parent
for s in ['fetch.py', 'extract.py', 'stats.py', 'test_geo.py', 'process.py', 'osm_image.py', 'render2d.py', 'build3d.py', 'test_map.py']:
    if subprocess.run([sys.executable, str(D / s)]).returncode: sys.exit(s + ' xato bilan to\'xtadi')
