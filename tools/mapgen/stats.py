"""1-qadam hisoboti: pilot hududda nima haqiqiy, nima taxmin bo'ladi. Natija: data/build/stats.json"""
import collections, json, math, pathlib, sys
import duckdb, numpy as np, rasterio
from pyproj import Geod, Transformer
from shapely import wkb
from shapely.geometry import LineString, Point, Polygon, MultiPolygon, box
from shapely import transform as _tf
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree
sys.stdout.reconfigure(encoding='utf8')
ROOT = pathlib.Path(__file__).resolve().parents[2]; CFG = json.loads((pathlib.Path(__file__).parent / 'config.json').read_text(encoding='utf8'))
O = CFG['origin']; tr = Transformer.from_crs('EPSG:4326', f"+proj=tmerc +lat_0={O['lat']} +lon_0={O['lon']} +k=1 +x_0=0 +y_0=0 +ellps=WGS84 +units=m", always_xy=True)
P = lambda g: _tf(g, lambda c: np.column_stack(tr.transform(c[:, 0], c[:, 1])))
b = CFG['pilot']; ll = box(b['west'], b['south'], b['east'], b['north']); AREA = P(ll.segmentize(0.001))
D = json.loads((ROOT / 'data/build/osm.json').read_text(encoding='utf8')); W = D['ways']
DRIVE = ['motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service', 'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link', 'road']
R = {'osm_snapshot': D['snapshot'], 'area_km2': round(AREA.area / 1e6, 3)}
pct = lambda a, n: round(100 * a / n, 1) if n else 0

# --- yo'llar (uzunlik — hudud ichidagi qism) ---
rd = []; rl = []; foot = 0
for i, w in W.items():
    h = w['tags'].get('highway')
    if not h or len(w['nodes']) < 2 or w['tags'].get('area') == 'yes': continue
    L = P(LineString([n[1:] for n in w['nodes']])).intersection(AREA).length
    if L <= 0: continue
    if h in DRIVE: rd.append((h, L, w['tags'])); rl.append(P(LineString([n[1:] for n in w['nodes']])))
    else: foot += L
n = len(rd); km = sum(r[1] for r in rd) / 1000; cls = collections.defaultdict(lambda: [0, 0.0])
for h, L, _ in rd: cls[h][0] += 1; cls[h][1] += L / 1000
R['roads'] = {'count': n, 'km': round(km, 2), 'foot_and_other_km': round(foot / 1000, 2), 'by_class': {k: [v[0], round(v[1], 2)] for k, v in sorted(cls.items(), key=lambda x: -x[1][1])}}
for t in ['lanes', 'width', 'oneway', 'name', 'maxspeed', 'surface', 'turn:lanes', 'bridge', 'tunnel', 'layer']:
    k = [r for r in rd if t in r[2]]; R['roads']['pct_' + t] = [pct(len(k), n), pct(sum(r[1] for r in k) / 1000, km)]
main = [r for r in rd if r[0].split('_')[0] in ('motorway', 'trunk', 'primary', 'secondary', 'tertiary')]
R['roads']['main_roads_lanes_pct_km'] = pct(sum(r[1] for r in main if 'lanes' in r[2] or 'width' in r[2]), sum(r[1] for r in main))

# --- binolar ---
def poly_way(w):
    c = [x[1:] for x in w['nodes']]
    return Polygon(c) if len(c) >= 4 and w['nodes'][0][0] == w['nodes'][-1][0] else None
B = {}; bad = []; parts = 0; used = set()
for i, r in D['relations'].items():
    if r['tags'].get('type') != 'multipolygon' or not (set(r['tags']) & {'building', 'building:part'}): continue
    ring = lambda role: list(polygonize(unary_union([LineString([x[1:] for x in W[str(m[1])]['nodes']]) for m in r['members'] if m[0] == 'w' and str(m[1]) in W and (m[2] or 'outer') == role and len(W[str(m[1])]['nodes']) > 1])))
    o = unary_union(ring('outer')); inn = unary_union(ring('inner')); g = o.difference(inn) if not inn.is_empty else o
    if g.is_empty: bad.append('r' + i); continue
    if 'building' in r['tags']: B['r' + i] = (P(g), r['tags']); used |= {str(m[1]) for m in r['members'] if m[2] != 'inner'}
    else: parts += 1
for i, w in W.items():
    if 'building:part' in w['tags'] and 'building' not in w['tags']: parts += 1
    if 'building' not in w['tags'] or w['tags']['building'] == 'no' or i in used: continue
    g = poly_way(w)
    if g is None or not g.is_valid: g = g.buffer(0) if g is not None else None
    if g is None or g.is_empty: bad.append('w' + i); continue
    B['w' + i] = (P(g), w['tags'])
B = {k: v for k, v in B.items() if v[0].intersects(AREA)}
nb = len(B); has = lambda t: sum(1 for v in B.values() if t in v[1])
R['buildings_osm'] = {'count': nb, 'footprint_ha': round(sum(v[0].area for v in B.values()) / 1e4, 1), 'pct_height': pct(has('height'), nb), 'pct_levels': pct(has('building:levels'), nb), 'pct_height_or_levels': pct(sum(1 for v in B.values() if 'height' in v[1] or 'building:levels' in v[1]), nb), 'pct_name': pct(has('name'), nb), 'pct_colour': pct(has('building:colour'), nb), 'pct_material': pct(has('building:material'), nb), 'roof_shape': has('roof:shape'), 'parts': parts, 'invalid': bad, 'types': collections.Counter(v[1]['building'] for v in B.values()).most_common(14)}
if D['missing_node_ways']: R['missing_node_ways'] = D['missing_node_ways']

# --- Overture: faqat OSM binosi bilan kesishmaydiganlari qo'shiladi ---
rows = duckdb.sql(f"SELECT id, height, num_floors, sources, geometry FROM read_parquet('{(ROOT / 'data/raw' / CFG['sources']['overture']['file']).as_posix()}')").fetchall()
geoms = [v[0] for v in B.values()]; keys = list(B); tree = STRtree(geoms); add = []; src = collections.Counter(); hb = set(); ov_in = 0; part_ov = 0; skipped = []
for i, h, f, s, g in rows:
    g = wkb.loads(bytes(g)) if isinstance(g, (bytes, bytearray, memoryview)) else g
    g = P(g).buffer(0)
    if not g.intersects(AREA): continue
    ov_in += 1; ds = s[0]['dataset'] if s else '?'; src[ds] += 1; best = 0; bi = None
    for j in tree.query(g):
        a = geoms[j].intersection(g).area
        if a > best: best, bi = a, j
    if best > 0.5 * min(g.area, geoms[bi].area if bi is not None else 1e9) and bi is not None:
        if h is not None or f is not None: hb.add(keys[bi])
    elif ds == 'OpenStreetMap': skipped.append(s[0]['record_id'])          # OSM'da bino emas (masalan, bekat soyaboni) — OSM ustun
    elif best == 0: add.append((i, ds, g.area, h, f, g))
    else: part_ov += 1
noH = [k for k, v in B.items() if 'height' not in v[1] and 'building:levels' not in v[1]]
R['overture'] = {'in_area': ov_in, 'sources': src.most_common(), 'add_no_overlap': len(add), 'add_sources': collections.Counter(a[1] for a in add).most_common(), 'add_with_height': sum(1 for a in add if a[3] is not None), 'add_under_20m2': sum(1 for a in add if a[2] < 20), 'partial_overlap_not_added': part_ov, 'osm_non_buildings_skipped': skipped, 'add_crossing_road_centerline': sum(1 for a in add if any(q.intersects(a[5]) for q in rl)), 'fills_height_for_osm': sum(1 for k in noH if k in hb)}
tot = nb + len(add); known = nb - len(noH) + R['overture']['fills_height_for_osm'] + R['overture']['add_with_height']
R['merged_buildings'] = {'total': tot, 'height_known': known, 'pct_height_real': pct(known, tot), 'pct_height_estimated': pct(tot - known, tot)}

# --- nuqtalar ---
pt = [x['tags'] for x in D['nodes'].values() if AREA.contains(P(Point(x['lon'], x['lat'])))]
c = lambda k, v=None: sum(1 for t in pt if k in t and (v is None or t[k] == v))
R['points'] = {'trees': c('natural', 'tree'), 'traffic_signals': c('highway', 'traffic_signals'), 'crossings': c('highway', 'crossing'), 'bus_stops': c('highway', 'bus_stop'), 'metro_entrances': c('railway', 'subway_entrance'), 'shops': c('shop'), 'amenities': c('amenity'), 'street_lamps': c('highway', 'street_lamp'), 'fountains': c('amenity', 'fountain') + sum(1 for w in W.values() if w['tags'].get('amenity') == 'fountain' and poly_way(w) and P(poly_way(w)).intersects(AREA))}
ln = lambda k, v: [P(LineString([n[1:] for n in w['nodes']])).intersection(AREA).length for w in W.values() if w['tags'].get(k) == v and len(w['nodes']) > 1]
R['lines'] = {'tree_row_m': round(sum(ln('natural', 'tree_row'))), 'canal_m': round(sum(ln('waterway', 'canal')) + sum(ln('waterway', 'river')) + sum(ln('waterway', 'stream'))), 'ditch_drain_m': round(sum(ln('waterway', 'ditch')) + sum(ln('waterway', 'drain'))), 'tram_m': round(sum(ln('railway', 'tram'))), 'parks': sum(1 for w in W.values() if w['tags'].get('leisure') in ('park', 'garden') and poly_way(w) and P(poly_way(w)).intersects(AREA))}

# --- relyef ---
with rasterio.open(ROOT / 'data/raw' / CFG['sources']['dem']['file']) as ds:
    a = ds.read(1, window=ds.window(b['west'], b['south'], b['east'], b['north'])); R['dem'] = {'crs': str(ds.crs), 'cells': a.shape, 'min_m': round(float(a.min()), 1), 'max_m': round(float(a.max()), 1), 'median_m': round(float(np.median(a)), 1), 'nodata': int(np.isnan(a).sum())}
(ROOT / 'data/build/stats.json').write_text(json.dumps(R, indent=1, ensure_ascii=False), encoding='utf8'); print(json.dumps(R, indent=1, ensure_ascii=False))
