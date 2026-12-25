"""3-qadam: osm.json + Overture -> data/build/pilot.json — o'yin metridagi (x sharq, z janub) toza qatlamlar.
Qoidalar: geometriya soddalashtirilmaydi; har obyektda manba ID bor; tegda yo'q qiymat hisoblangan bo'lsa `est` ro'yxatida turadi.
Chegarani kesgan yo'l va bino butun saqlanadi."""
import json, pathlib, sys
import duckdb, shapely
from shapely import wkb
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree
import geo
sys.stdout.reconfigure(encoding='utf8'); ROOT = pathlib.Path(__file__).resolve().parents[2]; CFG = geo.CFG
b = CFG['pilot']; AREA = geo.geom_en(box(b['west'], b['south'], b['east'], b['north']).segmentize(0.0005))
D = json.loads((ROOT / 'data/build/osm.json').read_text(encoding='utf8')); W, N, RL = D['ways'], D['nodes'], D['relations']
FIX = json.loads((ROOT / 'data/corrections.json').read_text(encoding='utf8')); used_fix = set()
def fix(i, t):
    f = FIX['objects'].get(i)
    if not f: return t
    used_fix.add(i); return None if f.get('drop') else {**t, **f.get('set', {})}
# (yo'nalishlar soni ikki tomonlama, bir tomonlama) — faqat width ham, lanes ham bo'lmaganda
LANES = {'motorway': (6, 3), 'trunk': (6, 3), 'primary': (4, 2), 'secondary': (4, 2), 'tertiary': (2, 1), 'unclassified': (2, 1)}
FIXW = {'residential': 6.0, 'living_street': 6.0, 'service': 4.0, 'road': 6.0}
num = lambda s: float(str(s).replace(',', '.').replace('m', '').split(';')[0])
def road_width(h, t):
    """-> kenglik (m), qatorlar soni, taxminiy maydonlar"""
    one = t.get('oneway') in ('yes', '-1', '1') or t.get('junction') == 'roundabout'; lw = 3.0 if h in FIXW else 3.5; est = []; base = h.replace('_link', '')
    try: lanes = int(num(t['lanes']))
    except (KeyError, ValueError): lanes = None
    try: return num(t['width']), lanes or max(1, round(num(t['width']) / lw)), [] if lanes else ['lanes']
    except (KeyError, ValueError): pass
    if lanes: return lanes * lw, lanes, ['lane_width']
    if h.endswith('_link'): n = 1 if one else 2; return max(4.0, n * lw), n, ['width', 'lanes']
    if base in LANES: n = LANES[base][one]; return n * lw, n, ['width', 'lanes']
    w = FIXW[h]; return w, 1 if w < 5 or one else 2, ['width', 'lanes']
xz = lambda c: [[round(x, 3), round(-y, 3)] for x, y in c]
poly = lambda g: [[xz(r.coords) for r in [p.exterior, *p.interiors]] for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.geom_type == 'Polygon']
def line(w): return geo.geom_en(LineString([n[1:] for n in w['nodes']]))
closed = lambda w: len(w['nodes']) > 3 and w['nodes'][0][0] == w['nodes'][-1][0]
def way_poly(w): g = geo.geom_en(Polygon([n[1:] for n in w['nodes']])); return g if g.is_valid else g.buffer(0)
def rel_poly(r):
    def ring(role): return unary_union(list(polygonize(unary_union([line(W[str(m[1])]) for m in r['members'] if m[0] == 'w' and str(m[1]) in W and (m[2] or 'outer') == role and len(W[str(m[1])]['nodes']) > 1]))))
    o, i = ring('outer'), ring('inner'); return o.difference(i) if not i.is_empty else o

roads, paths, plazas, B, parts, water, wlines, green, rail, treerows, barriers = [], [], [], [], [], [], [], [], [], [], []
skip = {}
def area_layers(i, t, g):
    """poligon obyekt -> qatlam. Bino emas."""
    if g.is_empty or not g.intersects(AREA): return
    rec = {'id': i, 'p': poly(g), 'tags': {k: v for k, v in t.items() if k in ('name', 'amenity', 'leisure', 'landuse', 'natural', 'surface', 'highway', 'place', 'layer', 'parking', 'historic', 'sport')}}
    if t.get('natural') == 'water' or t.get('waterway') == 'riverbank' or t.get('amenity') == 'fountain': water.append(rec)
    elif t.get('leisure') in ('park', 'garden', 'pitch', 'playground', 'stadium', 'swimming_pool') or t.get('landuse') in ('grass', 'forest', 'flowerbed', 'recreation_ground', 'village_green', 'cemetery', 'meadow', 'greenery') or t.get('natural') in ('wood', 'scrub', 'grassland', 'grass', 'tree_group'): green.append(rec)
    elif t.get('highway') or t.get('place') == 'square' or t.get('amenity') == 'parking' or t.get('man_made') == 'bridge': plazas.append(rec)
    else:
        for k in ('landuse', 'amenity', 'tourism', 'leisure', 'historic', 'man_made', 'office', 'shop'):
            if k in t: skip[f"{k}={t[k]}"] = skip.get(f"{k}={t[k]}", 0) + 1; break
relw = set()
for i, r in RL.items():
    t = r['tags']
    if t.get('type') != 'multipolygon': continue
    g = rel_poly(r); t = fix('r' + i, t)
    if t is None: continue
    if 'building' in t and t['building'] != 'no':
        relw |= {str(m[1]) for m in r['members'] if m[2] != 'inner'}
        if g.intersects(AREA): B.append(('r' + i, t, g, 'osm'))
    elif 'building:part' in t: parts.append(('r' + i, t, g))
    else: area_layers('r' + i, t, g)
for i, w in W.items():
    if w.get('member_only') or len(w['nodes']) < 2: continue
    t = fix('w' + i, w['tags'])
    if not t: continue
    h = t.get('highway')
    if 'building' in t and t['building'] != 'no' and i not in relw and closed(w):
        g = way_poly(w)
        if g.intersects(AREA): B.append(('w' + i, t, g, 'osm'))
        continue
    if 'building:part' in t and closed(w): parts.append(('w' + i, t, way_poly(w))); continue
    if closed(w) and (t.get('area') == 'yes' or not h and not t.get('barrier') and 'railway' not in t and t.get('waterway') in (None, 'riverbank')): area_layers('w' + i, t, way_poly(w)); continue
    L = line(w)
    if not L.intersects(AREA): continue
    if h and h.replace('_link', '') in LANES or h in FIXW:
        wd, ln, est = road_width(h, t)
        roads.append({'id': 'w' + i, 'cls': h, 'c': xz(L.coords), 'n': [n[0] for n in w['nodes']], 'w': round(wd, 2), 'lanes': ln, 'est': est, 'oneway': -1 if t.get('oneway') == '-1' else int(t.get('oneway') in ('yes', '1') or t.get('junction') == 'roundabout'), 'layer': int(num(t.get('layer', 0))), 'tags': {k: v for k, v in t.items() if k.startswith(('name', 'turn:lanes', 'lanes', 'sidewalk', 'parking')) or k in ('maxspeed', 'surface', 'bridge', 'tunnel', 'junction', 'service', 'access', 'lit', 'ref')}})
    elif h in ('proposed', 'construction', 'platform', 'corridor', 'elevator'): skip['highway=' + h] = skip.get('highway=' + h, 0) + 1
    elif h: paths.append({'id': 'w' + i, 'cls': h, 'c': xz(L.coords), 'layer': int(num(t.get('layer', 0))), 'tags': {k: v for k, v in t.items() if k in ('name', 'tunnel', 'bridge', 'surface', 'width', 'footway', 'crossing', 'indoor')}})
    elif 'waterway' in t: wlines.append({'id': 'w' + i, 'cls': t['waterway'], 'c': xz(L.coords), 'tags': {k: v for k, v in t.items() if k in ('name', 'width', 'tunnel', 'layer')}})
    elif 'railway' in t: rail.append({'id': 'w' + i, 'cls': t['railway'], 'c': xz(L.coords), 'tags': {k: v for k, v in t.items() if k in ('name', 'tunnel', 'layer', 'bridge')}})
    elif t.get('natural') == 'tree_row': treerows.append({'id': 'w' + i, 'c': xz(L.coords)})
    elif 'barrier' in t: barriers.append({'id': 'w' + i, 'cls': t['barrier'], 'c': xz(L.coords), 'tags': {k: v for k, v in t.items() if k == 'height'}})
# Overture: OSM binosiga umuman tegmaydiganlari
tree = STRtree([q[2] for q in B]); nosm = len(B)
# Microsoft konturi (sun'iy yo'ldosh + ML) OSM yo'li o'qiga 1.5 m dan yaqin bo'lsa — OSM ustun: bino olinmaydi, lekin RO'YXATGA yoziladi
axes = [LineString([(x, -z) for x, z in r['c']]) for r in roads if r['layer'] >= 0]; at = STRtree(axes); dropped = []
for i, s, g in duckdb.sql(f"SELECT id, sources, geometry FROM read_parquet('{(ROOT / 'data/raw' / CFG['sources']['overture']['file']).as_posix()}') ORDER BY id").fetchall():
    if s and s[0]['dataset'] == 'OpenStreetMap': continue
    g = geo.geom_en(wkb.loads(bytes(g))).buffer(0)
    if not g.intersects(AREA) or any(B[j][2].intersects(g) for j in tree.query(g)): continue
    t = fix(i, {'building': 'yes'}); k = at.nearest(g); dd = axes[k].distance(g)
    if t and dd < 1.5 and i not in FIX['objects']: dropped.append({'id': i, 'road': [r for r in roads if r['layer'] >= 0][k]['id'], 'dist_m': round(dd, 2), 'area_m2': round(g.area)}); continue
    if t: B.append((i, t, g, 'microsoft'))
for a in FIX['add_buildings']: B.append((a['id'], a.get('tags', {'building': 'yes'}), geo.geom_en(Polygon(a['ring'])), 'user')); used_fix.add(a['id'])
bt = STRtree([q[2] for q in B]); pout = []; orphan = []
for i, t, g in parts:
    if not g.intersects(AREA) and not any(B[j][2].intersects(g) for j in bt.query(g)): continue
    own = max(((B[j][2].intersection(g).area, B[j][0]) for j in bt.query(g)), default=(0, None))
    if own[0] < 0.5 * g.area: orphan.append(i)
    pout.append({'id': i, 'of': own[1] if own[0] >= 0.5 * g.area else None, 'p': poly(g), 'tags': t})
keepb = lambda t: {k: v for k, v in t.items() if not k.startswith(('addr', 'contact', 'phone', 'website', 'opening', 'wiki', 'source', 'check', 'image', 'email'))}
buildings = [{'id': i, 'src': s, 'p': poly(g), 'tags': keepb(t), 'est': [] if 'height' in t or 'building:levels' in t else ['height']} for i, t, g, s in B]
KIND = [('highway', 'traffic_signals'), ('highway', 'crossing'), ('highway', 'stop'), ('highway', 'give_way'), ('highway', 'bus_stop'), ('highway', 'street_lamp'), ('railway', 'subway_entrance'), ('natural', 'tree'), ('amenity', 'fountain'), ('historic', None), ('shop', None), ('amenity', None), ('tourism', None), ('barrier', None)]
points = []
for i, n in N.items():
    t = fix('n' + i, n['tags'])
    if not t: continue
    e, no = geo.to_en(n['lon'], n['lat'])
    if not AREA.contains(Point(e, no)): continue
    for k, v in KIND:
        if k in t and (v is None or t[k] == v): points.append({'id': 'n' + i, 'k': v or f'{k}:{t[k]}', 'x': round(e, 3), 'z': round(-no, 3), 'tags': {q: z for q, z in t.items() if q in ('name', 'height', 'crossing', 'species', 'genus', 'direction', 'crossing:signals', 'cuisine', 'traffic_signals:direction', 'material')}}); break
un = set(FIX['objects']) - used_fix
if un: sys.exit("TO'XTADI: corrections.json dagi ID topilmadi: " + ', '.join(sorted(un)))
P = {'snapshot': D['snapshot'], 'origin': {k: geo.O[k] for k in ('lat', 'lon')}, 'area': xz(AREA.exterior.coords), 'roads': roads, 'paths': paths, 'plazas': plazas, 'buildings': buildings, 'parts': pout, 'water': water, 'waterways': wlines, 'green': green, 'rail': rail, 'tree_rows': treerows, 'barriers': barriers, 'points': points, 'dropped_ml': dropped}
P['view'] = geo.view()
(ROOT / 'data/build/pilot.json').write_text(json.dumps(P, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
for k, v in P.items():
    if isinstance(v, list) and k != 'area': print(f'{k:10} {len(v)}')
print('yo\'l ustiga tushgan Microsoft binolari (olinmadi):', len(dropped)); print('OSM bino', nosm, '| egasiz building:part', len(orphan), orphan[:8]); print('yo\'llar: kengligi/qatori tegdan', sum(1 for r in roads if 'lanes' not in r['est']), '/', len(roads)); print('chizilmaydigan hududlar:', dict(sorted(skip.items(), key=lambda q: -q[1])[:14]))
