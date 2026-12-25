"""6-qadam: yo'l grafi va yer yuzasining bir-birini qoplamaydigan bo'linmasi (yo'l, trotuar, maydon, o't, suv...)."""
import json, math, multiprocessing, pathlib, collections, time, concurrent.futures as cf
import numpy as np, shapely, bridges, tunnels
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, MultiPolygon, box
from shapely.ops import unary_union, substring, linemerge
ROOT = pathlib.Path(__file__).resolve().parents[2]; P = json.loads((ROOT / 'data/build/pilot.json').read_text(encoding='utf8')) if multiprocessing.parent_process() is None else {};      # yordamchi jarayonlarga butun shahar kerak emas
GS = 0.001
def cl(g):
    """aralash (poligon + chiziq qoldig'i) natijadan faqat poligonlar"""
    if g.geom_type != 'GeometryCollection': return g
    p = [q for q in shapely.get_parts(g) if q.geom_type == 'Polygon']; return shapely.union_all(p, grid_size=GS) if p else (g if len(shapely.get_parts(g)) and all('Line' in q.geom_type for q in shapely.get_parts(g)) else Polygon())
def _mv(g):
    """kesishda o'ziga tegib qolgan shaklni to'g'rilash (chiziqlar o'zgarmaydi)"""
    if g.is_empty or 'Polygon' not in g.geom_type: return g
    return cl(shapely.make_valid(g, method='structure', keep_collapsed=False))      # 'structure': teshik teshikligicha qoladi
def _op(f, a, b):
    a, b = cl(a), cl(b)
    try: return cl(f(a, b, grid_size=GS))
    except shapely.errors.GEOSException: return cl(f(_mv(a), _mv(b), grid_size=GS))
def U(g):
    g = [cl(q) for q in g]
    try: return cl(shapely.union_all(g, grid_size=GS))
    except shapely.errors.GEOSException: return cl(shapely.union_all([_mv(q) for q in g], grid_size=GS))
def grow(g, r, back=True, **kw):
    """g.buffer(r) (back: keyin -r). Natija TEKSHIRILADI: GEOS ba'zan katta poligonda bo'sh yoki ortiqcha bo'lakli natija beradi"""
    if g.is_empty: return g
    for q in (1, 1.004, .996, 1.011, .989):
        try:
            c = g.buffer(r * q, **kw); c = c.buffer(-r * q, **kw) if back else c
            if shapely.difference(g, c, grid_size=GS).area > max(.5, g.area * 2e-4): continue             # asl shakl yo'qolmasin
            if any(p.area > 1 and not p.buffer(-(r * 1.1 + .06)).is_empty for p in shapely.get_parts(shapely.difference(c, g, grid_size=GS)) if p.geom_type == 'Polygon'): continue      # r dan qalin ortiqcha bo'lak bo'lmasin
        except shapely.errors.GEOSException: continue
        return c
    raise RuntimeError(f"buffer natijasi tekshiruvdan o'tmadi: r={r}, chegara {g.bounds}")
def dissolve(gs):
    """bir-birini qoplamaydigan kataklar -> yaxlit qatlam. Yuza yig'indisi TEKSHIRILADI: GEOS juda katta birlashmada bo'lakni jimgina tashlab ketishi mumkin"""
    p = [q for g in gs for q in shapely.get_parts(g) if q.geom_type == 'Polygon' and not q.is_empty]; want = sum(q.area for q in p)
    if not p: return Polygon()
    for f in (lambda: shapely.union_all(p, grid_size=GS), lambda: shapely.union_all(p), lambda: shapely.union_all([_mv(q) for q in p], grid_size=GS / 2)):
        try: g = cl(f())
        except shapely.errors.GEOSException: continue
        if abs(g.area - want) < max(2.0, want * 2e-6): return g
    raise SystemExit(f"TO'XTADI: kataklar birlashmadi, yuza {want:.1f} m2 bo'lishi kerak edi")
def diff(a, b): return _op(shapely.difference, a, b)
def inter(a, b): return _op(shapely.intersection, a, b)
def only_poly(g): return U([p for p in shapely.get_parts(g) if p.geom_type == 'Polygon']) if not g.is_empty else Polygon()
def mk(p): return only_poly(shapely.make_valid(MultiPolygon([Polygon(q[0], q[1:]) for q in p])))
base = lambda c: c.replace('_link', ''); MAIN = ('motorway', 'trunk', 'primary', 'secondary', 'tertiary')

def near_close(g, z, r):
    """g.buffer(r).buffer(-r) faqat z zonalari ichida: har zona uchun atrofi kesib olinadi (natija o'sha, butun shahar buferlanmaydi)"""
    zs = np.array([p for p in shapely.get_parts(z) if p.geom_type == 'Polygon']); gp = np.array(shapely.get_parts(g))
    if not len(zs): return Polygon()
    m = 2 * r + 3; b = shapely.bounds(zs); t = STRtree(gp); out = []
    for q, (x0, z0, x1, z1) in zip(zs, b):
        w = box(x0 - m, z0 - m, x1 + m, z1 + m); k = t.query(w)
        if len(k): out.append(inter(only_poly(grow(U(shapely.clip_by_rect(gp[np.sort(k)], x0 - m, z0 - m, x1 + m, z1 + m)), r)), q))
    return U(out)
def utile(gs, size=250):
    """ko'p mayda poligonni birlashtirish: kataklar bo'yicha, keyin umumiy (bir-biriga tegmaydigan guruhlar tez qo'shiladi)"""
    d = collections.defaultdict(list)
    for q in gs: c = q.bounds; d[int(c[0] // size), int(c[1] // size)].append(q)
    return U(shapely.union_all(v, grid_size=GS) for v in d.values())
class Surf: pass
def graph():
    """Yo'l grafi: tugun = ikki yoki undan ortiq yo'l umumiy bo'lgan OSM nuqtasi yoki yo'l uchi. Ulanish faqat umumiy nuqta ID orqali."""
    cnt = collections.Counter(); ends = set()
    for r in P['roads']: cnt.update(r['n'] if r['n'][0] != r['n'][-1] else r['n'][:-1]); ends |= {r['n'][0], r['n'][-1]}
    nodes, edges = {}, []
    for r in P['roads']:
        cut = [i for i, n in enumerate(r['n']) if i in (0, len(r['n']) - 1) or cnt[n] > 1]
        for a, b in zip(cut, cut[1:]):
            c = r['c'][a:b + 1]; edges.append({'id': r['id'], 'a': r['n'][a], 'b': r['n'][b], 'c': c, 'road': r})
            nodes.setdefault(r['n'][a], c[0]); nodes.setdefault(r['n'][b], c[-1])
    return nodes, edges

def passages():
    """tunnel=yes, lekin aslida bino ostidagi darvozaxona: qisqa (<= 25 m) service yo'l, ikki uchi ochiq (yoki tunnel tegisiz, faqat layer=-1, <= 60 m yo'lak), ustidan yo'l o'tmaydi (bunday qisqa joyda yer ostiga tushib chiqib bo'lmaydi). XULOSA — ro'yxatga yoziladi"""
    use = collections.Counter(n for r in P['roads'] for n in set(r['n'])); L = {r['id']: LineString(r['c']) for r in P['roads']}; ids = list(L); t = STRtree([L[i] for i in ids]); out = []
    for r in P['roads']:
        g = L[r['id']]
        if r['cls'] != 'service' or not (r['tags'].get('tunnel') == 'yes' and g.length <= 25 and min(use[r['n'][0]], use[r['n'][-1]]) >= 2 or 'tunnel' not in r['tags'] and r['layer'] < 0 and g.length <= 60): continue
        if any(ids[k] != r['id'] and g.crosses(L[ids[k]]) for k in t.query(g)): continue
        r['tags'] = {**r['tags'], 'tunnel': 'building_passage'}; r['layer'] = 0; out.append(r['id'])
    return out

CORE, M1, M2, WORK = 500, 45, 12, 8
class Bag:
    """poligonlar qopi: katak atrofidagi bo'lagini tez kesib beradi"""
    def __init__(s, g): s.g = np.array([p for q in g for p in shapely.get_parts(q) if p.geom_type == 'Polygon' and not p.is_empty]); s.t = STRtree(s.g)
    def near(s, c, m):
        q = (c[0] * CORE - m, c[1] * CORE - m, (c[0] + 1) * CORE + m, (c[1] + 1) * CORE + m); k = np.sort(s.t.query(box(*q)))
        return [p for p in shapely.get_parts(shapely.clip_by_rect(s.g[k], *q)) if p.geom_type == 'Polygon'] if len(k) else []
core = lambda c: box(c[0] * CORE, c[1] * CORE, (c[0] + 1) * CORE, (c[1] + 1) * CORE)
u0 = lambda l: U(l) if len(l) else Polygon()
def _road(job):
    c, q = job; road = u0(q['road'])
    if road.is_empty: return Polygon()
    road = grow(road, 0.5, join_style='mitre')
    # chorraha burchaklari: faqat chorraha atrofida, haqiqiy birlashgan poligon ustida yumaloqlanadi (ajratkichlar yopilib ketmasin)
    for k, r in enumerate((7.0, 4.5, 2.5)):
        if len(q[f'j{k}']): road = U([road, near_close(road, u0(q[f'j{k}']), r)])
    road = U([diff(road, u0(q['b'])), u0(q['ar'])]); road = U(p for p in shapely.get_parts(road) if p.area > 2)
    road = U(Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > 5]) for p in shapely.get_parts(road) if p.geom_type == 'Polygon'); return only_poly(inter(diff(inter(shapely.simplify(road, 0.03), u0(q['region'])), u0(q['cut'])), core(c)))
def _fill(job):
    """katakdagi yo'ldan tashqari yer: qatlamlar tartib bilan bo'sh joyni egallaydi"""
    c, q = job; road, ar, take, C = u0(q['road']), u0(q['ar']), {}, core(c); free = diff(diff(diff(u0(q['region']), road), diff(u0(q['solid']), ar)), u0(q['cut']))
    def grab(n, g):
        nonlocal free
        a = inter(g, free); a = MultiPolygon([p for p in shapely.get_parts(a) if p.geom_type == 'Polygon' and p.area > 0.15]) if not a.is_empty else Polygon(); take[n] = a; free = diff(free, a) if not a.is_empty else free
    for n in ('canal', 'water', 'parking'): grab(n, u0(q[n]))
    low = grow(U([road, take['parking']]), 0.3, join_style='mitre'); low = only_poly(diff(low, diff(u0(q['b']), ar)))
    free = only_poly(diff(free, low)); take['parking'] = only_poly(diff(low, road)); grab('curb', diff(grow(low, 0.18, back=False, join_style='mitre', mitre_limit=2), low)); grab('median', u0(q['median'])); grab('under', diff(u0(q['under']), road))
    for n in ('sidewalk', 'plaza', 'path', 'field', 'pitch', 'wood', 'grass'): grab(n, u0(q[n]))
    take['yard'] = free; take['low'] = low; return {n: only_poly(inter(g, C)) for n, g in take.items()}

def build():
    t0 = time.time(); S = Surf(); S.passages = passages(); S.nodes, S.edges = graph(); roads = [r for r in P['roads'] if r['tags'].get('tunnel') not in ('yes', 'covered')]; S.dk, S.dkr = bridges.build(S.nodes, S.edges, P['rail']); print('  yuzalar: ko\'priklar', len(S.dk), round(time.time() - t0), 's')
    S.area = mk([[P['area']]]); buf = {r['id']: LineString(r['c']).buffer(r['w'] / 2, quad_segs=6) for r in P['roads']}
    B = {b['id']: mk(b['p']) for b in P['buildings']}; S.B = B; S.region = shapely.simplify(U([S.area.buffer(60, join_style='mitre'), *[g.buffer(26) for g in buf.values()]]).buffer(30).buffer(-30), 1.0)
    S.region = Polygon(S.region.exterior) if S.region.geom_type == 'Polygon' else S.region
    deg = collections.Counter(); wid = collections.defaultdict(float); kinds = collections.defaultdict(list)
    for e in S.edges:
        for n in (e['a'], e['b']): deg[n] += 1; wid[n] = max(wid[n], e['road']['w']); kinds[n].append(e['road'])
    S.junc = {n: dict(p=S.nodes[n], w=wid[n], deg=d, main=sum(1 for r in kinds[n] if r['cls'] != 'service')) for n, d in deg.items() if d >= 3}
    S.tun = tunnels.build(P, {b['id']: B[b['id']] for b in P['buildings'] if b['tags'].get('building') not in ('roof', 'carport')}, None); S.cut = U([tunnels.strip_poly(t, ~t['cov'] & (t['d'] > .02), t['w'] / 2 + .35) for t in S.tun] or [Polygon()])
    # ko'tarilgan qism yerdagi asfalt va trotuardan chiqadi; yopiq (ostidan o'tib bo'lmaydigan) rampa o'rni o'yma kabi bo'sh qoladi, uni ko'prik modeli to'ldiradi
    upz = collections.defaultdict(list)
    for d in S.dk: upz[d['id']].append(bridges.strip(d, d['h'] > .02, d['w'] / 2 + .5))
    upz = {k: shapely.union_all(v) for k, v in upz.items()}; gb = {r['id']: diff(buf[r['id']], upz[r['id']]) if r['id'] in upz else buf[r['id']] for r in roads}; gl = {r['id']: shapely.difference(LineString(r['c']), upz[r['id']].buffer(.1)) if r['id'] in upz else LineString(r['c']) for r in roads}
    S.cut = U([S.cut, *[bridges.strip(d, (d['h'] > .02) & ~d['cov'], d['w'] / 2 + .35) for d in S.dk]]); S.up = multi([bridges.strip(d, d['h'] > .3, d['w'] / 2 + .4) for d in S.dk])
    # yo'l-bino to'qnashuvlari: ro'yxatga olinadi, jimgina surilmaydi. Eni TAXMINIY yo'l bino devorigacha torayadi; o'qi bino ichidan o'tsa — arka (o'tish joyi)
    # ustunli soyabon (zapravka, avtoturargoh) yo'lni to'smaydi: yo'l uning ostidan o'tadi
    canopy = {b['id'] for b in P['buildings'] if b['tags'].get('building') in ('roof', 'carport')}; BW = {k: g for k, g in B.items() if k not in canopy}
    S.conf = []; S.arch = []; T = STRtree(list(BW.values())); keys = list(BW)
    for r in roads:
        L = gl[r['id']]
        if L.is_empty: continue
        for k in T.query(gb[r['id']]):
            g = B[keys[k]]; a = inter(gb[r['id']], g).area
            if a < 0.5: continue
            through = inter(L, g).length > 1.0; S.conf.append({'road': r['id'], 'building': keys[k], 'overlap_m2': round(a, 1), 'centerline_inside_m': round(inter(L, g).length, 1), 'road_width_estimated': 'width' in r['est'] or 'lane_width' in r['est'], 'action': "arka (bino ostidan o'tish)" if through else 'taxminiy yo\'l eni toraytirildi'})
            if through: S.arch.append((keys[k], inter(L.buffer(min(r['w'], 4.4) / 2, cap_style='flat'), g.buffer(0.05)), r['id']))
    akey = {(a[0], a[2]) for a in S.arch}                                         # arka tasmasi o'zi o'tmaydigan qo'shni binoga kirmasin
    S.arch = [(k, diff(g, U([B[keys[j]] for j in T.query(g) if keys[j] != k and (keys[j], i) not in akey] or [Polygon()])), i) for k, g, i in S.arch]
    ar = U([a[1] for a in S.arch]) if S.arch else Polygon(); S.arches = ar
    # 1-o'tish: yo'l yuzasi. Shahar CORE m li kataklarga bo'linadi, har katak atrofi (M1) bilan alohida jarayonda; keyin birlashtiriladi
    x0, z0, x1, z1 = S.region.bounds; cores = [(x, z) for x in range(int(x0 // CORE), int(x1 // CORE) + 1) for z in range(int(z0 // CORE), int(z1 // CORE) + 1) if S.region.intersects(box(x * CORE, z * CORE, (x + 1) * CORE, (z + 1) * CORE))]
    conds = ((7.0, lambda j: j['w'] >= 7 and j['main'] >= 3), (4.5, lambda j: j['main'] >= 2 and j['w'] < 7), (2.5, lambda j: j['main'] < 3))
    lay1 = dict(road=Bag(gb[r['id']] for r in roads), b=Bag(BW.values()), ar=Bag([ar]), region=Bag([S.region]), cut=Bag([S.cut]), **{f'j{k}': Bag(Point(j['p']).buffer(j['w'] / 2 + rr + 1.5) for j in S.junc.values() if cond(j)) for k, (rr, cond) in enumerate(conds)})
    ex = cf.ProcessPoolExecutor(WORK); print('  yuzalar: tayyorlash', round(time.time() - t0), 's')
    S.road = dissolve(ex.map(_road, [(c, {n: q.near(c, M1) for n, q in lay1.items()}) for c in cores], chunksize=2)); print('  yuzalar: yo\'l', round(time.time() - t0), 's')
    # qismlardan iborat (ustunli, soyabonli) va ochiq binolar ostida ham yer bo'ladi
    op = {q['of'] for q in P['parts'] if q['of']} | {b['id'] for b in P['buildings'] if b['tags'].get('building') in ('roof', 'carport')}; openb = [B[k] for k in op if k in B]; solidb = [g for k, g in B.items() if k not in op]
    lay = lambda f, l: [mk(a['p']) for a in P[l] if f(a['tags']) and int(float(a['tags'].get('layer', 0) or 0)) >= 0]
    # kanal va hovuzlar. Ko'prik (bridge=yes) ustida suv emas, trotuar. Faqat chiziq bo'lgan kanalning eni taxminiy
    deck = U([gl[r['id']].buffer(r['w'] / 2 + 2.4, cap_style='flat') for r in roads if r['tags'].get('bridge') and not gl[r['id']].is_empty] + [LineString(p['c']).buffer(1.6, cap_style='flat') for p in P['paths'] if p['tags'].get('bridge') and len(p['c']) > 1] or [Polygon()])
    still = lay(lambda t: 1, 'water'); chan = U([mk(a['p']) for a in P['water'] if a['tags'].get('natural') == 'water' and not a['tags'].get('amenity') and mk(a['p']).area > 2500] + [LineString(q['c']).buffer((float(q['tags']['width']) if q['tags'].get('width', '').replace('.', '').isdigit() else 7.0 if q['cls'] == 'canal' else 2.0) / 2, cap_style='flat') for q in P['waterways'] if q['cls'] in ('canal', 'river', 'stream', 'ditch', 'drain') and not q['tags'].get('tunnel')] or [Polygon()])
    chan = only_poly(chan); canw = [q for q in P['waterways'] if q['cls'] in ('canal', 'river', 'stream') and not q['tags'].get('tunnel')]; ct = shapely.union_all([LineString(q['c']) for q in canw]) if canw else Polygon(); chan = U([p for p in shapely.get_parts(only_poly(chan)) if p.intersects(ct) or p.area < 2500] or [Polygon()])
    parking = lay(lambda t: t.get('amenity') == 'parking' and t.get('parking') not in ('underground', 'multi-storey'), 'plazas')
    # ajratkich: yo'l ichidagi tor teshik — o't, trotuar emas
    holes = [Polygon(h) for p in shapely.get_parts(S.road) for h in p.interiors]; med = [h for h in holes if h.buffer(-4.2).is_empty]
    side = [gb[r['id']].buffer(3.4 if base(r['cls']) in ('primary', 'secondary') else 2.4 if base(r['cls']) == 'tertiary' else 1.7) for r in roads if r['cls'] != 'service']
    plaza = [*lay(lambda t: 'highway' in t or t.get('place') == 'square', 'plazas'), *[LineString(p['c']).buffer(3) for p in P['paths'] if p['cls'] == 'pedestrian' and p['tags'].get('tunnel') != 'yes' and len(p['c']) > 1]]
    pathp = [LineString(p['c']).buffer(float(p['tags']['width'].split()[0]) / 2 if str(p['tags'].get('width', '')).replace('.', '').isdigit() else 1.0 if p['tags'].get('footway') != 'sidewalk' else 1.3, cap_style='flat', quad_segs=3) for p in P['paths'] if p['cls'] in ('footway', 'path', 'steps', 'cycleway') and p['tags'].get('tunnel') is None and p['tags'].get('footway') != 'crossing' and p['tags'].get('indoor') != 'yes' and p['layer'] >= 0]
    soc = lambda t: t.get('leisure') == 'pitch' and ('soccer' in t.get('sport', '') or t.get('surface') == 'grass')
    lay2 = {k: Bag(v) for k, v in dict(road=[S.road], region=[S.region], cut=[S.cut], ar=[ar], b=list(BW.values()), solid=solidb, canal=[diff(chan, deck)], water=still, parking=parking, median=med, under=openb, sidewalk=[*side, deck], plaza=plaza, path=pathp, field=lay(soc, 'green'), pitch=lay(lambda t: t.get('leisure') in ('pitch', 'playground'), 'green'), wood=lay(lambda t: t.get('natural') in ('wood', 'scrub') or t.get('landuse') == 'forest', 'green'), grass=lay(lambda t: 1, 'green')).items()}
    res = list(ex.map(_fill, [(c, {n: q.near(c, M2) for n, q in lay2.items()}) for c in cores], chunksize=2)); print('  yuzalar: qatlamlar', round(time.time() - t0), 's')
    names = list(res[0]); DIS = ('low', 'water', 'canal'); take = {n: multi(q[n] for q in res) for n in names if n not in DIS}; take.update(zip(DIS, ex.map(dissolve, [[q[n] for q in res] for n in DIS])));      # cheti chiziladigan qatlamlargina yaxlit bo'lishi shart
    S.low = only_poly(take.pop('low')); take['road'] = S.road
    order = ['canal', 'water', 'parking', 'curb', 'median', 'under', 'sidewalk', 'plaza', 'path', 'field', 'pitch', 'wood', 'grass', 'yard', 'road']; S.take = {n: take[n] for n in order}; print('  yuzalar: birlashtirish', round(time.time() - t0), 's'); S.roads = roads; S.buf = buf; marks(S, ex, cores); ex.shutdown(); print('  yuzalar: chiziqlar', round(time.time() - t0), 's'); return S

# --------------------------------------------------------------- belgilar
def multi(gs): p = [q for g in gs for q in shapely.get_parts(g) if q.geom_type == 'Polygon' and not q.is_empty]; return MultiPolygon(p) if p else Polygon()
def _cellmarks(job):
    """katakdagi belgilar: birlashtirib, asfalt ichida qoldiriladi"""
    m, road = job; return only_poly(inter(U(m), U(road))) if m and road else Polygon()
def lines(r, cz_, last):
    """bitta yo'lning bo'ylama chiziqlari va strelkalari"""
    out = []; b = base(r['cls']); L = LineString(r['c']); w, n = r['w'], r['lanes']; cc = shapely.union_all(cz_) if cz_ else Polygon()
    def strip(L, dash, w=.13):
        if L.is_empty: return
        for l in shapely.get_parts(shapely.difference(L, cc)):
            if l.geom_type != 'LineString' or l.length < 2.5: continue
            if not dash: out.append(l.buffer(w / 2, cap_style='flat', quad_segs=2)); continue
            s = 1.0
            while s + dash[0] < l.length: out.append(substring(l, s, s + dash[0]).buffer(w / 2, cap_style='flat', quad_segs=2)); s += dash[0] + dash[1]
    def arrow(x, z, t, kinds):
        n = (-t[1], t[0]); f = lambda a, b: (x + t[0] * a + n[0] * b, z + t[1] * a + n[1] * b); g = [Polygon([f(-2.5, -.09), f(-2.5, .09), f(.6, .09), f(.6, -.09)])]
        for k in kinds:
            if k in ('through', '', 'none'): g += [Polygon([f(.5, -.09), f(.5, .09), f(1.5, .09), f(1.5, -.09)]), Polygon([f(1.4, -.42), f(1.4, .42), f(2.7, 0)])]
            else: q = 1 if 'right' in k else -1; g += [Polygon([f(.35, 0), f(.65, 0), f(1.05, .75 * q), f(.75, .75 * q)]), Polygon([f(.35, .68 * q), f(1.45, .68 * q), f(.9, 1.45 * q)])]
        return U(g)
    off = lambda d: L.offset_curve(d, quad_segs=4, join_style='mitre') if abs(d) > .01 else L
    if r['oneway']:
        for i in range(1, n): strip(off(-w / 2 + i * w / n), (3, 5))
        if b in ('primary', 'secondary'): strip(off(w / 2 - .3), None); strip(off(-w / 2 + .3), None)
    else:
        if n >= 4: strip(off(.12), None, .1); strip(off(-.12), None, .1)
        else: strip(L, (3, 5) if b == 'tertiary' else None)
        for i in range(1, n):
            if i * 2 != n and n > 2: strip(off(-w / 2 + i * w / n), (3, 5))
    tl = r['tags'].get('turn:lanes')
    if tl and r['oneway']:
        K = tl.split('|')
        for back in (last + 14, last + 42):
            if L.length < back + 6: continue
            p, q = L.interpolate(L.length - back), L.interpolate(L.length - back + 1); t = ((q.x - p.x), (q.y - p.y)); d = math.hypot(*t); t = (t[0] / d, t[1] / d)
            for i, k in enumerate(K):
                if len(K) != n or not k or k == 'none': continue
                o = -w / 2 + (i + .5) * w / n; out.append(arrow(p.x - t[1] * o, p.y + t[0] * o, t, k.split(';')))
    return out
def _lines(rs): return [lines(*q) for q in rs]
def marks(S, ex, cores):
    out = []; J = [Point(j['p']).buffer(j['w'] / 2 + 3.5) for j in S.junc.values() if j['main'] >= 3]; Z = []; S.zebra = []; S.stop = []
    byn = collections.defaultdict(list)
    for r in S.roads:
        for i, n in enumerate(r['n']): byn[n].append((r, i))
    def tang(r, i): a, b = r['c'][max(0, i - 1)], r['c'][min(len(r['c']) - 1, i + 1)]; d = math.dist(a, b) or 1; return (b[0] - a[0]) / d, (b[1] - a[1]) / d
    def quad(x, z, t, l, w): n = (-t[1], t[0]); return Polygon([(x + t[0] * l / 2 * a + n[0] * w / 2 * b, z + t[1] * l / 2 * a + n[1] * w / 2 * b) for a, b in ((1, 1), (1, -1), (-1, -1), (-1, 1))])
    for p in P['points']:
        if p['k'] != 'crossing' or p['tags'].get('crossing') in ('unmarked', 'informal', 'no'): continue
        rr = [q for q in byn.get(int(p['id'][1:]), []) if q[0]['cls'] != 'service'] or byn.get(int(p['id'][1:]), [])
        if not rr: continue
        r, i = max(rr, key=lambda q: q[0]['w']); t = tang(r, i); n = (-t[1], t[0]); w = r['w'] + 1.0; k = int(w / 1.0); l = 4.0 if base(r['cls']) in MAIN else 3.0; ok = []
        for q in range(k): o = -w / 2 + (q + .5) * w / k; ok.append(quad(p['x'] + n[0] * o, p['z'] + n[1] * o, t, l, .5))
        out += ok; Z.append(quad(p['x'], p['z'], t, l + 3.2, w + 2)); S.zebra.append({'id': p['id'], 'x': p['x'], 'z': p['z'], 't': t, 'w': r['w'], 'l': l, 'road': r['id']})
    zz = [Point(q['x'], q['z']) for q in S.zebra]; zt = STRtree(zz) if zz else None; S.signals = []
    for p in P['points']:
        if p['k'] != 'traffic_signals': continue
        for r, i in byn.get(int(p['id'][1:]), [])[:1]:
            t = tang(r, i); L = LineString(r['c']); s = L.project(Point(p['x'], p['z']))
            if r['oneway'] == -1: t = (-t[0], -t[1])
            elif not r['oneway'] and s < L.length / 2: t = (-t[0], -t[1])                       # ikki tomonlama: yaqin uchi — chorraha
            at = (p['x'], p['z']); near = [zz[k] for k in zt.query(Point(at).buffer(9)) if zz[k].distance(Point(at)) < 9 and S.zebra[k]['road'] == r['id']] if zt else []
            back = 3.6 + max([-((q.x - at[0]) * t[0] + (q.y - at[1]) * t[1]) for q in near], default=-2.6); n = (-t[1], t[0]); hw = r['w'] / 2; full = r['oneway'] != 0; o = 0 if full else hw / 2      # o'ng tomon: (x,z) da yurish yo'nalishidan o'ngga = (-tz, tx)
            c = (at[0] - t[0] * back + n[0] * o, at[1] - t[1] * back + n[1] * o); out.append(quad(*c, t, .4, (r['w'] if full else hw) - .4)); Z.append(quad(*c, t, 1.4, r['w']))
            S.signals.append({'id': p['id'], 'x': round(c[0] + t[0] * 1.0 + n[0] * ((hw if full else hw / 2) + .9), 2), 'z': round(c[1] + t[1] * 1.0 + n[1] * ((hw if full else hw / 2) + .9), 2), 'sx': round(c[0], 2), 'sz': round(c[1], 2), 't': [round(t[0], 4), round(t[1], 4)], 'road': r['id']})
    # zebradan chorraha markazigacha chiziq bo'lmaydi
    last = {}; rid = {r['id']: r for r in S.roads}
    for q in S.zebra:
        r = rid[q['road']]; L = LineString(r['c']); s = L.project(Point(q['x'], q['z']))
        for end, n in ((0, r['n'][0]), (L.length, r['n'][-1])):
            if n in S.junc and 0 < abs(end - s) < 32: Z.append(substring(L, min(s, end), max(s, end)).buffer(r['w'] / 2 + .4, cap_style='flat'))
        if L.length - s < 40: last[r['id']] = max(last.get(r['id'], 0), L.length - s)
    cp = np.array(J + Z or [Polygon()]); cz = STRtree(cp)      # chiziq kesiladigan zonalar: har yo'l faqat o'z atrofidagilar bilan ishlaydi
    # ikki qatnov qismi qo'shiladigan joyda chiziqlar bir-birini kesmasin
    mr = [r for r in S.roads if base(r['cls']) in MAIN]; fb = [LineString(r['c']).buffer(max(.5, r['w'] / 2 - .45), cap_style='flat') for r in mr]; ft = STRtree(fb)
    ix = {r['id']: i for i, r in enumerate(mr)}; jobs = []
    for r in mr:
        if LineString(r['c']).length < 6: continue
        me = ix[r['id']]; oth = [fb[k] for k in ft.query(fb[me], predicate='intersects') if k != me and fb[k].intersection(fb[me]).area > 6]; jobs.append(({k: r[k] for k in ('cls', 'c', 'w', 'lanes', 'oneway', 'tags', 'id')}, [*cp[cz.query(fb[me].buffer(3))], *oth], last.get(r['id'], 6)))
    for q in ex.map(_lines, [jobs[i:i + 60] for i in range(0, len(jobs), 60)]): out += [p for l in q for p in l]
    mb, rb = Bag(out), Bag([S.road]); S.marks = multi(ex.map(_cellmarks, [(mb.near(c, 0), rb.near(c, 0)) for c in cores], chunksize=4))
