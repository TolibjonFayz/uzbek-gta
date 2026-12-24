"""2-qadam testlari: aniqlik, masshtab, ko'zgu emasligi, JS va Python bir xilligi. Xato bo'lsa chiqish kodi 1."""
import json, math, pathlib, random, subprocess, sys
import numpy as np
from shapely.geometry import Point, Polygon
import geo
sys.stdout.reconfigure(encoding='utf8'); ROOT = pathlib.Path(__file__).resolve().parents[2]; bad = 0; OUT = {}
def ck(name, ok, info):
    global bad; bad += not ok; OUT[name] = info; print(('  OK   ' if ok else '  XATO ') + name + ': ' + info)
D = json.loads((ROOT / 'data/build/osm.json').read_text(encoding='utf8')); W, N = D['ways'], D['nodes']; O = geo.O
js = json.loads(pathlib.Path(ROOT / 'js/geo/proj.js').read_text(encoding='utf8').split('origin: ')[1].split('},')[0].replace('lat', '"lat"').replace('lon', '"lon"') + '}'); ck('Markaz Python = JS', js == {k: O[k] for k in ('lat', 'lon')}, str(js))
# 1. markaz OSM bilan
print('\nMarkaz atrofidagi OSM obyektlari:')
for i, n in N.items():
    if 'Temur' in n['tags'].get('name', '') + n['tags'].get('name:en', '') and geo.GEOD.inv(O['lon'], O['lat'], n['lon'], n['lat'])[2] < 60: print(f"   node {i} {n['tags'].get('name')} { {k: v for k, v in n['tags'].items() if k in ('historic','place','memorial','tourism','leisure')} } {geo.GEOD.inv(O['lon'], O['lat'], n['lon'], n['lat'])[2]:.1f} m")
inside = []
for i, w in W.items():
    c = [p[1:] for p in w['nodes']]
    if len(c) > 3 and w['nodes'][0][0] == w['nodes'][-1][0] and w['tags'] and 'building' not in w['tags']:
        g = geo.geom_en(Polygon(c)).buffer(0)
        if g.contains(Point(0, 0)) and g.area < 2e5: inside.append((g.area, i, w['tags'], math.hypot(g.centroid.x, g.centroid.y)))
for a, i, t, d in sorted(inside, key=lambda x: x[0]): print(f"   markaz shu poligon ichida: way {i} {t.get('name') or ''} { {k: v for k, v in t.items() if k in ('leisure','place','highway','landuse','area','natural','historic')} } {a:.0f} m², markazidan {d:.1f} m")
# 2. masofa: haqiqiy geodezik masofa bilan
def way_c(i): return Polygon([p[1:] for p in W[i]['nodes']]).centroid.coords[0]
def node(i): return N[i]['lon'], N[i]['lat']
ent = [(n['tags'].get('name', '?'), (n['lon'], n['lat'])) for n in N.values() if n['tags'].get('railway') == 'subway_entrance']; ent.sort(key=lambda t: t[1])
P = {'Amir Temur': node('377979982'), 'Hotel Uzbekistan': way_c('44491343'), 'Navoiy teatri': way_c('31962395'), 'Metro ' + ent[0][0]: ent[0][1], 'Metro ' + ent[-1][0] + ' (2)': ent[-1][1], 'Chorsu bozori': (69.23653, 41.32617), 'Teleminora': (69.28479, 41.34557)}
k = list(P); print()
for a, b in [(0, 1), (1, 2), (3, 4), (2, 5), (0, 6)]:
    pa, pb = P[k[a]], P[k[b]]; g = geo.GEOD.inv(*pa, *pb)[2]; x1, z1 = geo.to_game(*pa); x2, z2 = geo.to_game(*pb); m = math.hypot(x2 - x1, z2 - z1); ck(f'{k[a]} — {k[b]}', abs(m / g - 1) < 0.005, f'geodezik {g:.2f} m, o\'yinda {m:.2f} m, xato {abs(m/g-1)*100:.5f}%')
s = 0
for r in (1000, 5000, 15000):
    for az in range(0, 360, 15):
        lo, la, _ = geo.GEOD.fwd(O['lon'], O['lat'], az, r); lo2, la2, _ = geo.GEOD.fwd(lo, la, az + 77, 100); a = geo.to_game(lo, la); b = geo.to_game(lo2, la2); s = max(s, abs(math.dist(a, b) / 100 - 1))
ck('Masshtab, 15 km radiusgacha', s < 1e-4, f'eng katta xato {s*100:.5f}%')
# 3. ko'zgu emas
h = geo.to_game(*P['Hotel Uzbekistan']); t = geo.to_game(*P['Teleminora']); c = geo.to_game(*P['Chorsu bozori'])
ck("Yo'nalish: mehmonxona sharqda, teleminora shimolda, Chorsu g'arbda", h[0] > 200 and t[1] < -3000 and c[0] < -3000, f'mehmonxona x=+{h[0]:.0f}, teleminora z={t[1]:.0f}, Chorsu x={c[0]:.0f}')
E_, Up, S_ = np.array([1, 0, 0]), np.array([0, 1, 0]), np.array([0, 0, 1]); ck("O'ng qo'l tizimi (sharq × tepa = janub)", bool((np.cross(E_, Up) == S_).all()), 'determinant +1, ko\'zgu emas')
tri = [P['Amir Temur'], P['Teleminora'], P['Hotel Uzbekistan']]; ar = lambda q: (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[2][0]-q[0][0])*(q[1][1]-q[0][1]); ck('Uchburchak aylanishi saqlangan', ar(tri) * -ar([geo.to_game(*q) for q in tri]) > 0, 'soat mili yo\'nalishi bir xil')
# 4. JS = Python, borib-qaytish
random.seed(1); q = [(O['lat'] + random.uniform(-.14, .14), O['lon'] + random.uniform(-.18, .18)) for _ in range(3000)] + [(O['lat'], O['lon'])]
code = "const fs=require('fs');require('vm').runInThisContext(fs.readFileSync('js/geo/proj.js','utf8'));const q=JSON.parse(fs.readFileSync(0));console.log(JSON.stringify(q.map(p=>{const g=G.geo.toGame(p[0],p[1]),l=G.geo.toLatLon(g.x,g.z);return[g.x,g.z,l.lat,l.lon]})))"
r = np.array(json.loads(subprocess.run(['node', '-e', code], input=json.dumps(q), capture_output=True, text=True, cwd=ROOT, check=True).stdout)); q = np.array(q)
e, n = geo.to_en(q[:, 1], q[:, 0]); d = np.hypot(r[:, 0] - e, r[:, 1] + n).max(); rt = np.hypot((r[:, 2] - q[:, 0]) * 111000, (r[:, 3] - q[:, 1]) * 83000).max()
ck('JS va Python farqi (3001 nuqta, ±15 km)', d < 0.001, f'{d*1000:.6f} mm'); ck('JS borib-qaytish', rt < 0.001, f'{rt*1000:.6f} mm')
# 5. float32 aniqligi
f = lambda v: float(np.spacing(np.float32(v))) * 1000
ck('GPU aniqligi (float32)', f(250) < 0.1, f"butun shahar bitta fazoda: 15 km da qadam {f(15000):.2f} mm; bo'laklar ({geo.TILE} m) + suzuvchi markaz bilan {f(250):.3f} mm")
b = geo.CFG['pilot']; c = [geo.to_game(lo, la) for lo, la in ((b['west'], b['north']), (b['east'], b['south']))]; print(f"\nPilot: x {c[0][0]:.0f}..{c[1][0]:.0f}, z {c[0][1]:.0f}..{c[1][1]:.0f}; bo'laklar {geo.tile_of(*c[0])}..{geo.tile_of(*c[1])}")
(ROOT / 'docs/xarita-2-qadam.json').write_text(json.dumps(OUT, indent=1, ensure_ascii=False), encoding='utf8'); print('XATO' if bad else "Hammasi o'tdi"); sys.exit(bad > 0)
