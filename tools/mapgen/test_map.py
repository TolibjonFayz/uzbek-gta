"""9-qadam: yakuniy O'YIN fayllari (assets/map) -> lat/lon -> xom OSM bilan solishtirish. Talab bajarilmasa chiqish kodi 1."""
import collections, gzip, json, math, pathlib, struct, sys, time
import numpy as np, shapely
from PIL import Image, ImageDraw
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, MultiPolygon
from shapely.ops import polygonize, unary_union
import geo
sys.stdout.reconfigure(encoding='utf8'); ROOT = pathlib.Path(__file__).resolve().parents[2]; A = ROOT / 'assets/map'; t0 = time.time(); bad = 0; OUT = {}
import os, subprocess
PART = os.environ.get('PART')
if not PART:                                                                      # ikki mustaqil qism parallel
    t_ = time.time(); ps = [subprocess.Popen([sys.executable, __file__], env={**os.environ, 'PART': k, 'PYTHONIOENCODING': 'utf8'}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for k in '12']; o_ = [p.communicate()[0].decode('utf8', 'replace') for p in ps]; ln = '\n'.join(o_).splitlines(); [print(l) for l in sorted(l for l in ln if l.startswith(('  OK', '  XATO'))) ]; er = any(p.returncode for p in ps); [print(l) for l in ln if er and not l.startswith(('  OK', '  XATO'))]
    R_ = {}; [R_.update(json.loads((pathlib.Path(__file__).resolve().parents[2] / f'data/build/test_{k}.json').read_text(encoding='utf8'))) for k in '12' if not er]
    if R_: (pathlib.Path(__file__).resolve().parents[2] / 'docs/xarita-9-qadam.json').write_text(json.dumps(dict(sorted(R_.items())), ensure_ascii=False, indent=1), encoding='utf8')
    print('jami', round(time.time() - t_), 's', 'XATO BOR' if er else "hammasi o'tdi"); sys.exit(int(er))
def ck(n, ok, info):
    global bad; bad += not ok; OUT[n] = {'ok': bool(ok), 'natija': info}; print(('  OK   ' if ok else '  XATO ') + n + ': ' + info)
import pack; M = pack.load(A); D = json.loads((ROOT / 'data/build/osm.json').read_text(encoding='utf8')); W, RL = D['ways'], D['relations']; PJ = json.loads((ROOT / 'data/build/pilot.json').read_text(encoding='utf8')); FIX = json.loads((ROOT / 'data/corrections.json').read_text(encoding='utf8'))
DRIVE = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'service', 'road'}; b = geo.CFG['pilot']; AREA = Polygon([(e, -n) for e, n in [geo.to_en(lo, la) for lo, la in geo.area_ll().segmentize(.0005).exterior.coords]])
TR = M['ter']; hh = np.array(TR['h']).reshape(TR['nx'], TR['nz']) / 1000; ground = lambda x, z: hh[np.clip(((x - TR['x0']) / M['cell']).round().astype(int), 0, TR['nx'] - 1), np.clip(((z - TR['z0']) / M['cell']).round().astype(int), 0, TR['nz'] - 1)]
G = {}; roadT, deepT, foot = [], [], {}
for tx, tz, _ in M['tiles']:
    h = pack.read_tile((A / f't_{tx}_{tz}.bin').read_bytes()); ox, oz = (tx + .5) * geo.TILE, (tz + .5) * geo.TILE
    arr = lambda k, m: (h[k]['pos'] / 100 + [ox, h['oy'], oz], h[k]['col'], h[k]['idx'].reshape(-1, 3))
    if 'G' in h:
        p, c, i = arr('G', 0); f = i[c[i[:, 0], 3] == 0]; yy = p[f][:, :, 1].mean(1); cc = p[f][:, :, [0, 2]].mean(1); roadT.append(p[f][:, :, [0, 2]]); deepT.append((yy < ground(cc[:, 0], cc[:, 1]) - .4) | (yy > ground(cc[:, 0], cc[:, 1]) + 2.5)); G[(tx, tz)] = (p, c, i)
    if 'M' in h:
        p, c, i = arr('M', 0); nr = h['M']['nrm']
        for bid, s, k in h['ids']: foot[bid] = (p[s:s + k], nr[s:s + k], i[(i[:, 0] >= s) & (i[:, 0] < s + k)] - s)
road = np.concatenate(roadT); deep = np.concatenate(deepT); RT = shapely.polygons(road); ok_ = shapely.area(RT) > 1e-5; RS = STRtree(RT[ok_ & ~deep]); RSg = RT[ok_ & ~deep]; RT = RT[ok_]; rt = STRtree(RT); print('fayllar o\'qildi', round(time.time() - t0), 's')
# 1. yo'l o'qi
src = {'w' + i: w for i, w in W.items() if w['tags'].get('highway', '').replace('_link', '') in DRIVE and w['tags'].get('area') != 'yes' and len(w['nodes']) > 1}; src = {i: w for i, w in src.items() if LineString([(lambda q: (q[0], q[1]))(geo.to_game(n[1], n[2])) for n in w['nodes']]).intersects(AREA)}
ge = collections.defaultdict(list); [ge[e['i']].append(e) for e in M['edges']]
if PART == '1':
    err, samp = [], []
    for i, w in src.items():
        if i not in ge: continue
        g = shapely.union_all([LineString(e['c']) for e in ge[i]]); L = LineString([geo.to_game(n[1], n[2]) for n in w['nodes']])
        for s in np.arange(0, L.length + .01, 2.0):
            q = L.interpolate(s); p = g.interpolate(g.project(q)) if g.geom_type == 'LineString' else shapely.shortest_line(q, g).coords[1]; p = p if isinstance(p, tuple) else p.coords[0]; lo, la = geo.to_ll(*p); lo2, la2 = geo.to_ll(q.x, q.y); err.append(geo.GEOD.inv(lo, la, lo2, la2)[2]); samp.append((q.x, q.y))
    err = np.array(err); ck("1a. Yo'l o'qi xatosi (95% < 1 m)", np.percentile(err, 95) < 1, f'{len(err)} nuqta: o\'rtacha {err.mean()*100:.2f} sm, 95% {np.percentile(err,95)*100:.2f} sm, eng katta {err.max()*100:.1f} sm')
    sp = shapely.points(np.array(samp)); hit = np.zeros(len(sp), bool); hit[np.unique(rt.query(sp, predicate='dwithin', distance=.05)[0])] = True; miss = np.array(samp)[~hit]; ck("1b. Yo'l o'qi haqiqatan asfalt yuzasida (o'yin meshi)", hit.mean() > .9999, f'{hit.mean()*100:.2f}% nuqta asfaltda; {len(miss)} tasi yo\'q')
# 2. bino konturi (devor poydevoridan tiklangan)
S = {}; ring = lambda c: [geo.to_game(n[1], n[2]) for n in c]
for x in PJ['buildings']: S[x['id']] = shapely.make_valid(MultiPolygon([Polygon(q[0], q[1:]) for q in x['p']]))
raw = {}
for i, w in W.items():
    if 'w' + i in S and w['nodes'][0][0] == w['nodes'][-1][0]: raw['w' + i] = shapely.make_valid(Polygon(ring(w['nodes'])))
for i, r in RL.items():
    if 'r' + i in S:
        f = lambda role: unary_union(list(polygonize(unary_union([LineString(ring(W[str(m[1])]['nodes'])) for m in r['members'] if m[0] == 'w' and str(m[1]) in W and (m[2] or 'outer') == role])))) if any((m[2] or 'outer') == role for m in r['members']) else Polygon(); raw['r' + i] = f('outer').difference(f('inner'))
import duckdb; from shapely import wkb
for i, g in duckdb.sql(f"SELECT id, geometry FROM read_parquet('{(ROOT / 'data/raw' / geo.CFG['sources']['overture']['file']).as_posix()}')").fetchall():
    if i in S: raw[i] = shapely.transform(geo.geom_en(wkb.loads(bytes(g))).buffer(0), lambda c: c * [1, -1])
if PART == '2':
    iou = {}; low = []
    for k, (p, nr, i) in foot.items():
        if len(p) == 0 or k not in raw: continue
        hz = nr[:, 1] == 0; seg = []; y = p[:, 1]
        for q in range(0, len(p) - 3):                                           # devor to'rtburchagi: pastki qirra
            if hz[q] and hz[q + 3] and abs(p[q, 0] - p[q + 1, 0]) < .011 and abs(p[q, 2] - p[q + 1, 2]) < .011 and p[q + 1, 1] > p[q, 1] and abs(p[q + 2, 0] - p[q + 3, 0]) < .011 and p[q + 2, 1] > p[q + 3, 1] and (p[q, [0, 2]] != p[q + 3, [0, 2]]).any(): seg.append(LineString([p[q, [0, 2]], p[q + 3, [0, 2]]]))
        if not seg: continue
        up = i[nr[i[:, 0], 1] > 20]; tr = shapely.polygons(p[up][:, :, [0, 2]]) if len(up) else np.array([]); tt = STRtree(tr[shapely.area(tr) > 1e-4]) if len(tr) else None; iou[k] = 0
        ends = shapely.points(np.unique(np.round(np.concatenate([np.array(l.coords) for l in seg]), 3), axis=0)); et = STRtree(ends); seg += [LineString([ends[a_], ends[b_]]) for a_, b_ in zip(*et.query(ends, predicate='dwithin', distance=.03)) if a_ < b_]      # manbadagi 1-3 sm li mikro-qirra
        for gs in (.02, .05):                                                     # manbada 1 sm li mikro-qirra bo'lsa kontur 2 sm da yopilmaydi
            if iou[k] > .9: break
            fc = [f for f in polygonize(shapely.union_all(seg, grid_size=gs)) if f.area > .05]; g = shapely.union_all([f for f in fc if tt is not None and len(tt.query(f.representative_point(), predicate='intersects'))]) if fc else Polygon()
            iou[k] = max(iou[k], g.intersection(raw[k]).area / max(1e-6, g.union(raw[k]).area))
        if iou[k] < .95: low.append((k, round(iou[k], 3)))
    v = np.array(list(iou.values())); ck('2. Bino konturi IoU (o\'rtacha >= 0.95)', v.mean() >= .95 and len(v) == len(S), f'{len(v)}/{len(S)} bino, o\'rtacha {v.mean():.4f}, eng kichik {v.min():.3f}, 0.95 dan past: {len(low)} {sorted(low, key=lambda q: q[1])[:6]}'); OUT['2. Bino konturi IoU (o\'rtacha >= 0.95)']['past'] = low
if PART == '1':
    # 3-4
    no = [i for i in src if i not in ge and not FIX['objects'].get(i, {}).get('drop')]; ck("3. Har manba yo'li o'yinda bor", not no, f'{len(src) - len(no)}/{len(src)}; yetishmaydi: {no}')
    ex = [i for i in ge if i not in src] + [q['id'] for q in M['bld'] if q['id'] not in raw and not any(a['id'] == q['id'] for a in FIX['add_buildings'])]; nt = sum(1 for k in ('chinor', 'terak', 'tut', 'orik', 'archa') for q in M['props'][k]); ne = sum(q[5] for k in ('chinor', 'terak', 'tut', 'orik', 'archa') for q in M['props'][k]); ck("4. Manbasiz yo'l/bino yo'q", not ex, f'ortiqcha {len(ex)}; daraxtlar: {nt - ne} haqiqiy, {ne} "taxminiy" belgili; balandligi taxminiy bino {sum(q["hs"] == "est" for q in M["bld"])}/{len(M["bld"])}')
    # 5
    cen = lambda i: Polygon(next(q for q in M['bld'] if q['id'] == i)['r']).centroid.coords[0]; mt = sorted(M['props']['metro']); PT = {'Mehmonxona': (cen('w44491343'), raw['w44491343'].centroid), 'Navoiy teatri': (cen('w31962395'), raw['w31962395'].centroid), 'Temuriylar muzeyi': (cen('w31972619'), raw['w31972619'].centroid), 'Forumlar saroyi': (cen('w44351799'), raw['w44351799'].centroid), 'Kurantlar': (cen('w83581462'), raw['w83581462'].centroid), 'Milliy kutubxona': (cen('r14662350'), raw['r14662350'].centroid)}; k = list(PT); wr = 0; tx = []
    for a, c in [(0, 1), (0, 2), (1, 5), (3, 4), (2, 5)]:
        ga, gc = PT[k[a]][0], PT[k[c]][0]; m = math.dist(ga, gc); la, lc = geo.to_ll(PT[k[a]][1].x, PT[k[a]][1].y), geo.to_ll(PT[k[c]][1].x, PT[k[c]][1].y); d = geo.GEOD.inv(*la, *lc)[2]; e = abs(m / d - 1) * 100; wr = max(wr, e); tx.append(f'{k[a]}–{k[c]} {d:.1f}/{m:.1f} m')
    ck('5. 5 juft masofa (< 0.5%)', wr < .5, f'eng katta xato {wr:.4f}% | ' + '; '.join(tx))
    # 6. graf: xom manbadan mustaqil qurilgan graf bilan
    cnt = collections.Counter(); ends = set()
    for w in src.values(): ids = [n[0] for n in w['nodes']]; cnt.update(ids[:-1] if ids[0] == ids[-1] else ids); ends |= {ids[0], ids[-1]}
    E1 = collections.Counter(); pos = {}
    for i, w in src.items():
        ids = [n[0] for n in w['nodes']]; cut = [j for j, n in enumerate(ids) if j in (0, len(ids) - 1) or cnt[n] > 1]
        for n in w['nodes']: pos[n[0]] = tuple(round(v, 1) for v in geo.to_game(n[1], n[2]))
        for a, c in zip(cut, cut[1:]): E1[(i, *sorted((pos[ids[a]], pos[ids[c]])))] += 1
    E2 = collections.Counter((e['i'], *sorted((tuple(round(v, 1) for v in M['nodes'][e['a']]), tuple(round(v, 1) for v in M['nodes'][e['b']])))) for e in M['edges']); near = lambda a, B: any(a[0] == q[0] and (math.dist(a[1], q[1]) < .25 and math.dist(a[2], q[2]) < .25 or math.dist(a[1], q[2]) < .25 and math.dist(a[2], q[1]) < .25) for q in B)
    d1 = [e for e in E1 if e not in E2 and not near(e, [q for q in E2 if q[0] == e[0]])]; d2 = [e for e in E2 if e not in E1 and not near(e, [q for q in E1 if q[0] == e[0]])]
    def comps(E):
        p = {}
        def f(x):
            while p.setdefault(x, x) != x: p[x] = p[p[x]] if p[x] in p else p[x]; x = p[x]
            return x
        for a, c in E: p[f(a)] = f(c)
        return len({f(x) for x in list(p)})
    c1 = comps([(q[1], q[2]) for q in E1]); c2 = comps([(e['a'], e['b']) for e in M['edges']]); LS = [LineString(e['c']) for e in M['edges']]; lt = STRtree(LS); X = []
    for a, c in zip(*lt.query(LS, predicate='crosses')):
        if a < c and not {M['edges'][a]['a'], M['edges'][a]['b']} & {M['edges'][c]['a'], M['edges'][c]['b']}: X.append((M['edges'][a]['i'], M['edges'][c]['i']))
    sys.setrecursionlimit(9999); ck("6. Graf ulanishi manba bilan bir xil", not d1 and not d2 and abs(c1 - c2) <= 0, f"bo'laklar {sum(E1.values())}/{len(M['edges'])}, farq {len(d1)}+{len(d2)}, bog'langan qismlar {c1}/{c2}; umumiy tugunsiz kesishgan yo'llar (ulanmagan holda qoldirilgan): {X}")
if PART == '2':
    # 7
    con = []; CAN = {b['id'] for b in PJ['buildings'] if b['tags'].get('building') in ('roof', 'carport')}
    for k, g in raw.items():
        if k not in foot or k in CAN: continue                                      # soyabon ostidan yo'l o'tishi mumkin
        q = RSg[RS.query(g, predicate='intersects')]; a = shapely.area(shapely.intersection(q, g)).sum()
        if a > 2: con.append((k, round(float(a), 1)))
    arch = {c['building'] for c in M['conf'] if 'arka' in c['action']}; KN = json.loads((ROOT / 'data/known_conflicts.json').read_text(encoding='utf8')); cbad = [c for c in con if c[0] not in arch and c[0] not in KN]; kn = [c for c in con if c[0] not in arch and c[0] in KN]
    ck("7. Bino asfalt ustiga chiqmagan (arkadan tashqari)", not cbad, f"arka/o'tish joyi {len(con) - len(cbad) - len(kn)} ta; ma'lum manba ziddiyati {kn}; XATO {cbad}; eni toraytirilgan yo'llar {sum(1 for c in M['conf'] if 'tor' in c['action'])} ta — ro'yxat docs/xarita-qurish.json")
    # 9. ustma-ust rasm
    s = 1.5; X0, Z0, X1, Z1 = geo.view(); im = Image.new('RGB', (int((X1 - X0) * s), int((Z1 - Z0) * s)), 'white'); d = ImageDraw.Draw(im); px = lambda c: [((x - X0) * s, (z - Z0) * s) for x, z in c]
    for g in raw.values():
        for p in shapely.get_parts(g):
            if p.geom_type == 'Polygon': d.polygon(px(p.exterior.coords), fill=(150, 185, 255))
    for w in src.values(): d.line(px(ring(w['nodes'])), fill=(20, 60, 230), width=7)
    for t in road: d.polygon(px(t), outline=(255, 190, 190))
    for q in M['bld']: d.line(px(q['r']), fill=(225, 0, 0), width=2)
    for e in M['edges']: d.line(px(e['c']), fill=(225, 0, 0), width=2)
    im.save(ROOT / 'data/build/overlay_game.png')
if PART == '1':
    # 10. ko'priklar: manbada bridge/layer > 0 yo'l boshqa yo'l ustidan (umumiy tugunsiz) o'tgan har joyda haqiqiy oraliq
    LV = lambda t: max(int(float(t.get('layer', 0) or 0)) if str(t.get('layer', '0')).lstrip('-').isdigit() else 0, 1 if t.get('bridge') else -9); K = [i for i in src]; LL = {i: LineString(ring(src[i]['nodes'])) for i in K}; KT = STRtree([LL[i] for i in K]); DK = collections.defaultdict(list)
    for u in M['tun']:
        if u.get('b'): DK[u['i'][0]].append((LineString([c[:2] for c in u['c']]), np.array([[c[2]] for c in u['c']])[:, 0]))
    def hgt(i, p):
        o = 0
        for l, d in DK.get(i, ()):
            if l.distance(p) < .3: cs = [l.project(Point(q)) for q in l.coords]; o = max(o, float(np.interp(l.project(p), cs, -d)))
        return o
    nb, low10, mn, flat10 = 0, [], 99, []
    for a, b in zip(*KT.query([LL[i] for i in K], predicate='crosses')):
        i, j = K[a], K[b]; ti, tj = src[i]['tags'], src[j]['tags']
        if tj.get('tunnel') in ('yes', 'covered') or LV(ti) <= max(0, LV(tj)) or {n[0] for n in src[i]['nodes']} & {n[0] for n in src[j]['nodes']}: continue
        sm = lambda q: src[q]['tags']['highway'] in ('service', 'residential', 'living_street', 'unclassified', 'road')
        if sm(i) and sm(j) and LL[i].length < 40: flat10.append((i, j)); continue
        for p in shapely.get_parts(LL[i].intersection(LL[j])):
            if p.geom_type != 'Point' or not AREA.contains(p): continue
            nb += 1; cl = hgt(i, p) - hgt(j, p) - .9; mn = min(mn, cl)
            if cl < 4.4: low10.append((i, j, round(cl, 1)))
    ck("91. Ko'prik ostidagi oraliq (>= 4.4 m)", not low10, f"{nb} kesishuv, eng kichik oraliq {mn:.2f} m; past: {low10[:12]}; kichik yo'llarda yerga tekis qoldirilgan: {flat10}")
(ROOT / f'data/build/test_{PART}.json').write_text(json.dumps(OUT, ensure_ascii=False), encoding='utf8'); print('qism', PART, round(time.time() - t0), 's'); sys.exit(bad > 0)
