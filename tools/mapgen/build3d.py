"""5-8-qadam: yakuniy o'yin geometriyasi -> assets/map/*.  Bitta buyruq bilan qayta quriladi, natija har safar bir xil."""
import gzip, json, math, pathlib, struct, sys, time, collections, concurrent.futures as cf
import numpy as np, shapely
from rasterio import features
from rasterio.transform import from_origin
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
import bridges, geo, pack, surfaces as sf, terrain, buildings as bl
sys.stdout.reconfigure(encoding='utf8'); ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT / 'assets/map'; TS = geo.TILE; C = terrain.C; P = sf.P; U, inter, diff = sf.U, sf.inter, sf.diff
LAYER = dict(field=5, under=3, canal=10, road=0, parking=1, sidewalk=2, plaza=3, path=4, grass=5, wood=6, median=5, pitch=7, yard=8, curb=9, water=10, mark=11)
RID = dict(field=6, under=4, canal=10, yard=0, road=1, parking=2, sidewalk=3, plaza=4, path=5, grass=6, wood=6, median=6, pitch=7, curb=8, water=9)      # fizika rasteri
CURB = 0.12; WORK = 5
def main():
    t0 = time.time(); S = surfaces_cached(); T = terrain.Terrain(*S.region.bounds); print('yuzalar', round(time.time() - t0), 's'); tick = lambda n: print('  ' + n, round(time.time() - t0), 's', flush=True)
    tiles = {}; tile = lambda x, z: tiles.setdefault(geo.tile_of(x, z), dict(G=bl.Mesh(), M=bl.Mesh(), D=bl.Mesh(), walls=[], ids=[]))
    # svetofor ustuni hech qachon qatnov qismida turmaydi: o'ng chet -> uzoqroq o'ng -> chap
    shapely.prepare(S.low)
    for q in S.signals:
        n = (-q['t'][1], q['t'][0]); w = next(r['w'] for r in S.roads if r['id'] == q['road']); x, z = q['x'], q['z']
        for o in [0, .8, 1.6, 2.6, 4, 6, 8, -(w + 1.9), -(w + 3)]:
            if not S.low.intersects(Point(x + n[0] * o, z + n[1] * o).buffer(.45)): q['x'], q['z'] = round(x + n[0] * o, 2), round(z + n[1] * o, 2); break
        else: q['x'], q['z'] = None, None
    S.signals = [q for q in S.signals if q['x'] is not None]
    for q in S.signals:
        for d in S.dk:
            if d['id'] == q['road'] and d['path'].distance(Point(q['sx'], q['sz'])) < d['w']: q['h'] = round(float(np.interp(d['path'].project(Point(q['sx'], q['sz'])), d['s'], d['h'])), 2)
    def on_other(q):
        p = Point(q['x'], q['z']); return any(d['path'].distance(p) < d['w'] / 2 + .3 and abs(float(np.interp(d['path'].project(p), d['s'], d['h'])) - q.get('h', 0)) < 3 for d in S.dk)
    S.signals = [q for q in S.signals if not on_other(q)]                            # ustun ko'prik qatnovi o'rtasida qolmasin
    # --- yer: har poligon TIN uchburchaklari bo'yicha kesiladi -> yo'l va yer bitta tekislikda, choksiz
    ntri = 0; jobs = []
    def put_cell(tx, tz, lay, col, res):
        nonlocal ntri
        M = tile(tx * TS + 1, tz * TS + 1)['G']
        if res is None: return
        V, I = res; k0 = len(M.v); M.v += V; M.c += np.tile(np.array([*col, lay], np.uint8), len(V)); M.i += I + k0; ntri += len(I) // 3
    pooled = False
    def surface(g, lay, dy, col=(255, 255, 255)):
        cells = []; quarter(g, T.x0, T.z0, T.x0 + (T.nx - 1) * C, T.z0 + (T.nz - 1) * C, cells)
        if pooled:                                                          # kichik qo'shimcha yuzalar: darhol, shu jarayonda
            for tx, tz, a in cells: put_cell(tx, tz, lay, col, cell_mesh((tx, tz, a, lay, dy)))
        else: jobs.extend((tx, tz, a, lay, dy) for tx, tz, a in cells); cols.extend([col] * len(cells))
    cols = []
    for n, g in S.take.items(): surface(g, LAYER[n], 0 if n in ('road', 'parking') else -1.7 if n == 'canal' else CURB if n != 'water' else CURB - .22, (205, 225, 215) if n == 'canal' else (255, 255, 255))
    nj = len(jobs); surface(S.marks, LAYER['mark'], .012); ng = 0
    ap = [q.buffer(.4) for q in shapely.get_parts(S.arches) if not q.is_empty]
    # manbada yo'l o'qi bino burchagiga 1.2 m dan yaqin (yoki tegib) o'tgan joylar: kontur ham, yo'l ham surilmaydi, faqat TO'QNASHUV devori yo'lak bo'ylab ochiladi. Ro'yxat hisobotda
    bi0 = list(S.B); bg0 = [S.B[i] for i in bi0]; opn = {b['id'] for b in P['buildings'] if b['tags'].get('building') in ('roof', 'carport')}; bt0 = STRtree(bg0); opened = []; ad0 = {(a[2], a[0]) for a in S.arch}
    for r in S.roads:
        L_ = LineString(r['c'])
        for k in np.sort(bt0.query(L_, predicate='dwithin', distance=1.2)):
            if (r['id'], bi0[k]) in ad0 or bi0[k] in opn: continue
            ap += [q for q in shapely.get_parts(inter(L_.buffer(1.3, cap_style='flat'), bg0[k].buffer(.6))) if q.geom_type == 'Polygon']; opened.append([r['id'], bi0[k], round(L_.distance(bg0[k]), 2)])
    at = STRtree(ap); wall_n = 0; info = []; nb = [0, 0]
    def add_building(b):
        nonlocal wall_n
        g = b['g']; c = g.centroid; t = tile(c.x, c.y); ex_ = shapely.get_parts(g); xz = [[round(v, 2) for v in q] for q in max(ex_, key=lambda p: p.area).exterior.coords]; t['ids'].append([b['id'], len(t['M'].v), len(b['M'].v)])
        for j, (src, dst) in enumerate(((b['M'], t['M']), (b['D'], t['D']))): k = len(dst.v); dst.v += src.v; dst.n += src.n; dst.uv += src.uv; dst.c += src.c; dst.i += src.i.np().astype(np.int64) + k; nb[j] += len(src.i) // 3
        for w in b['walls']: tile(w[0], w[1])['walls'].append(w)
        wall_n += len(b['walls']); b['M'] = b['D'] = b['walls'] = None
        info.append({'id': b['id'], 's': b['src'][0], 'h': b['h'], 'l': b['l'], 'hs': b['hs'], 'st': b['style'], 'n': b['name'], 'y': b['y'], 'r': xz, **({'arch': b['arch']} if 'arch' in b else {})})
    # bo'laklar bir-biriga bog'liq emas: alohida jarayonlarda hisoblanadi, natija tartibi o'zgarmaydi
    with cf.ProcessPoolExecutor(WORK, initializer=_init, initargs=(T,)) as ex:
        bit = bl.make(S, ap, at, ex); it = ex.map(cell_mesh, jobs, chunksize=6); B = []
        for b in bit:                                                       # bino tayyor bo'lgan zahoti bo'lakka qo'shiladi, nusxasi xotirada qolmaydi
            add_building(b); B.append(b)
        tick('binolar')
        for k, ((tx, tz, _, lay, dy), res) in enumerate(zip(jobs, it)):
            if k == nj: ng = ntri
            put_cell(tx, tz, lay, cols[k], res)
    pooled = True; _init(T)
    print('yer uchburchaklari', ng, 'belgilar', ntri - ng, round(time.time() - t0), 's')
    # bordyurning tik yuzi
    def strip(rgs, lo, hi, lay, inward):
        for c in rgs:
            for a, b in zip(c, c[1:]):
                L = math.dist(a, b)
                if L < .02: continue
                for k in range(max(1, math.ceil(L / 6))):
                    n = max(1, math.ceil(L / 6)); p = [a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]; q = [a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n]; h = T.H([p[0], q[0]], [p[1], q[1]]); M = tile((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)['G']; i = len(M.v); M.v += [(p[0], h[0] + lo, p[1]), (p[0], h[0] + hi, p[1]), (q[0], h[1] + hi, q[1]), (q[0], h[1] + lo, q[1])]; M.c += [(225, 225, 225, lay)] * 4; M.i += [i, i + 2, i + 1, i, i + 3, i + 2] if inward else [i, i + 1, i + 2, i, i + 2, i + 3]
    strip([r for p in shapely.get_parts(S.low) if p.geom_type == 'Polygon' for r in bl.rings(p)], -.05, CURB, LAYER['curb'], True)
    strip([r for p in shapely.get_parts(S.take['water']) if p.geom_type == 'Polygon' for r in bl.rings(p)], CURB - .3, CURB + .32, LAYER['curb'], True); strip([r for p in shapely.get_parts(S.take['water']) if p.geom_type == 'Polygon' for r in bl.rings(p.buffer(.28, join_style='mitre'))], -.05, CURB + .32, LAYER['curb'], False)
    rim = diff(S.take['water'].buffer(.28, join_style='mitre'), S.take['water'])
    for p in shapely.get_parts(rim):
        if p.geom_type == 'Polygon' and p.area > .02: surface(p, LAYER['curb'], CURB + .32)
    canal_and_tunnels(S, T, tile, strip, CURB); decks(S, T, tile, CURB)
    # --- binolar
    low = S.low; shapely.prepare(low)
    def wall(a, b, y, h, kind):
        nonlocal wall_n
        L = math.dist(a, b)
        if L < .08: return
        x, z = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; tile(x, z)['walls'].append([round(x, 2), round(z, 2), round(L / 2, 2), round(math.atan2(b[1] - a[1], b[0] - a[0]), 4), round(y, 2), round(h, 2), kind]); wall_n += 1
    def wall_line(g, y0, h, kind, cut=None, seg=40):
        for l in shapely.get_parts(diff(g, cut) if cut is not None else g):
            if l.geom_type != 'LineString': continue
            c = list(l.simplify(.12).coords)
            for a, b in zip(c, c[1:]):
                n = max(1, math.ceil(math.dist(a, b) / seg))
                for k in range(n): p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n); q = (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n); y = float(min(T.H([p[0], q[0]], [p[1], q[1]]))) if y0 is None else y0; wall(p, q, y, h, kind)
    lowc = []; quarter(low, T.x0, T.z0, T.x0 + (T.nx - 1) * C, T.z0 + (T.nz - 1) * C, lowc); lowc = [p for _, _, g in lowc for p in shapely.get_parts(g) if p.geom_type == 'Polygon']; lc = np.concatenate([shapely.buffer(np.array(lowc), .3), [q.buffer(.3) for q in shapely.get_parts(S.cut) if not q.is_empty]]);      # to'siq yo'lda ham, tunnel rampasida ham uziladi
    lt = STRtree(lc); shapely.prepare(S.region)
    tick('bino qo\'shish')
    # to'siqlar: devor, panjara, jonli devor (yo'l kesgan joyida uzilgan)
    BAR = {'wall': (2.2, .22, (206, 196, 178), bl.ST['concrete']), 'fence': (1.7, .06, (92, 104, 100), bl.ST['metal']), 'hedge': (1.0, .7, (74, 118, 62), bl.ST['concrete']), 'block': (.6, .5, (200, 200, 196), bl.ST['concrete'])}
    for q in P['barriers']:
        if q['cls'] not in BAR or len(q['c']) < 2: continue
        h, w, col, lay = BAR[q['cls']]; h = float(q['tags']['height'].split()[0]) if q['tags'].get('height', '').replace('.', '').isdigit() else h; g = LineString(q['c']); g = g if S.region.contains(g) else inter(g, S.region); k_ = lt.query(g, predicate='intersects'); g = diff(g, shapely.union_all(lc[k_])) if len(k_) else g
        for l in shapely.get_parts(g):
            if l.geom_type != 'LineString' or l.length < .4: continue
            c = list(l.simplify(.05).coords)
            for a, b in zip(c, c[1:]):
                n = max(1, math.ceil(math.dist(a, b) / 8))
                for k in range(n):
                    p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n); e = (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n); L = math.dist(p, e); y = T.H([p[0], e[0]], [p[1], e[1]]); y0, y1 = float(y.min()) + CURB - .1, float(y.max()) + CURB + h; M = tile((p[0] + e[0]) / 2, (p[1] + e[1]) / 2)['M']; tt = ((e[0] - p[0]) / L, (e[1] - p[1]) / L)
                    if q['cls'] == 'fence':
                        for yy in (.35, h - .1): bl.bx(M, (p[0] + e[0]) / 2, (p[1] + e[1]) / 2, tt, y0 + yy, y0 + yy + .08, L, .05, col, lay)
                        for m in range(int(L / 2) + 1): bl.bx(M, p[0] + tt[0] * min(L, m * 2), p[1] + tt[1] * min(L, m * 2), tt, y0, y0 + h, .09, .09, col, lay)
                    else: bl.bx(M, (p[0] + e[0]) / 2, (p[1] + e[1]) / 2, tt, y0, y1, L + w * .5, w, col, lay)
        wall_line(g, None, h, 2 if q['cls'] != 'hedge' else 3)
    wall_line(LineString(S.region.exterior.coords), None, 6, 4)
    for p in shapely.get_parts(S.take['water']):
        if p.geom_type == 'Polygon': wall_line(LineString(p.exterior.coords), None, .5, 2)
    for l in S.rail: wall_line(l, None, 1.25, 2)                                    # kanal panjarasi
    # ikki tunnel tutashgan joyda birining devori ikkinchisining yo'lini to'smasin
    pt = STRtree([t['path'] for t in S.tun])
    def blocked(q):
        p = Point(q[0], q[1])
        for t in (S.tun[k] for k in np.sort(pt.query(p, predicate='dwithin', distance=9))):
            if t['path'].distance(p) < t['w'] / 2 - .15 and q[2] < 5:
                k = int(np.argmin(np.hypot(*(t['p'] - [q[0], q[1]]).T)))
                if t['d'][k] > .3 and q[4] - .3 < float(T.H(*t['p'][k])) - t['d'][k] + 1.5 and q[4] + q[5] > float(T.H(*t['p'][k])) - t['d'][k] + .5 and not t['dead'][0] | t['dead'][1]: return True
        return False
    S.twalls = [q for q in S.twalls if not blocked(q)]
    for w_ in S.twalls: tile(w_[0], w_[1])['walls'].append(w_); wall_n += 1
    tick('to\'siqlar')
    # --- daraxt, chiroq va boshqa buyumlar
    pr = collections.defaultdict(list); est = 0; blk = Block(([S.cut], 1.2), ([S.take['canal']], 1.4), (lowc, .9), ([S.up], 1.2), ([S.take['water']], 1), ([b['g'] for b in B], 1.6)); tick('to\'siq hududi'); put = []; KIND = ['chinor', 'terak', 'tut', 'orik', 'archa']
    def H(x, z, up=CURB): return round(float(T.H(x, z)) + up, 2)
    def tree(x, z, k, s, e, i): nonlocal est; pr[k].append([round(x, 2), round(z, 2), H(x, z), round(bl.rnd(i, 'a') * 6.28, 2), round(s, 2), e]); put.append((x, z)); est += e
    for p in P['points']:
        if p['k'] == 'tree' and not blk.contains(Point(p['x'], p['z'])): i = p['id']; r = bl.rnd(i); h = p['tags'].get('height', ''); k = 'archa' if 'icea' in str(p['tags']) or 'inus' in str(p['tags']) or 'oniferous' in str(p['tags']) else 'chinor' if r < .5 else 'tut' if r < .75 else 'terak' if r < .88 else 'archa'; tree(p['x'], p['z'], k, .9 + bl.rnd(i, 's') * .45, 0, i)
    grid = collections.defaultdict(list)
    def far(x, z, d):
        for i in range(-1, 2):
            for j in range(-1, 2):
                for q in grid[(int(x // 8) + i, int(z // 8) + j)]:
                    if (q[0] - x) ** 2 + (q[1] - z) ** 2 < d * d: return False
        return True
    for q in put: grid[(int(q[0] // 8), int(q[1] // 8))].append(q)
    def fill(x, z, k, s, i, d):
        if blk.contains(Point(x, z)) or not S.region.contains(Point(x, z)) or not far(x, z, d): return
        tree(x, z, k, s, 1, i); grid[(int(x // 8), int(z // 8))].append((x, z))
    for q in P['tree_rows']:
        L = LineString(q['c'])
        for k in range(int(L.length / 6) + 1): p = L.interpolate(min(L.length, k * 6)); fill(p.x, p.y, 'chinor', 1.05, f"{q['id']}.{k}", 3.5)
    nr = est; pa = Block(([S.take['path'], S.take['plaza'], S.take['pitch']], .7))
    for g in shapely.get_parts(S.take['wood']):
        x0, z0, x1, z1 = g.bounds
        for i in range(int((x1 - x0) / 7.5) + 1):
            for j in range(int((z1 - z0) / 7.5) + 1):
                k = f'w{round(x0)}.{round(z0)}.{i}.{j}'; x, z = x0 + (i + .2 + bl.rnd(k, 'x') * .6) * 7.5, z0 + (j + .2 + bl.rnd(k, 'z') * .6) * 7.5; r = bl.rnd(k)
                if g.contains(Point(x, z)) and not pa.contains(Point(x, z)): fill(x, z, 'chinor' if r < .55 else 'terak' if r < .7 else 'tut' if r < .85 else 'archa', .95 + r * .4, k, 5)
    for r in S.roads:                                                   # ko'cha bo'yi daraxtlari — taxminiy
        b = sf.base(r['cls'])
        if b not in ('primary', 'secondary', 'tertiary', 'residential'): continue
        L = LineString(r['c'])
        for side in (1, -1):
            if L.length < 14: continue
            o = L.offset_curve(side * (r['w'] / 2 + (4.6 if b in ('primary', 'secondary') else 2.6)))
            for l in shapely.get_parts(o):
                for k in range(int(l.length / 9)):
                    p = l.interpolate(k * 9 + 4); i = f"{r['id']}.{side}.{k}"
                    if not pa.contains(p): fill(p.x, p.y, ['chinor', 'chinor', 'tut', 'terak', 'orik'][int(bl.rnd(i) * 5)], .9 + bl.rnd(i, 's') * .4, i, 7)
    # hovli daraxtlari — taxminiy, siyrak (OSM da hovli ichi belgilanmagan)
    for g in shapely.get_parts(S.take['yard']):
        if g.area < 200: continue
        x0, z0, x1, z1 = g.bounds; shapely.prepare(g)
        for i in range(int((x1 - x0) / 17) + 1):
            for j in range(int((z1 - z0) / 17) + 1):
                k = f'y{round(x0)}.{round(z0)}.{i}.{j}'; x, z = x0 + (i + bl.rnd(k, 'x')) * 17, z0 + (j + bl.rnd(k, 'z')) * 17
                if bl.rnd(k) < .52 and g.contains(Point(x, z)) and not pa.contains(Point(x, z)): fill(x, z, ['chinor', 'tut', 'orik', 'terak', 'tut'][int(bl.rnd(k, 'k') * 5)], .8 + bl.rnd(k, 's') * .4, k, 8)
    tick('daraxtlar'); lamps = []; lg = collections.defaultdict(list); byid = collections.defaultdict(list); [byid[d['id']].append(d) for d in S.dk]
    def lift(r, p):
        for d in byid.get(r['id'], ()):
            if d['path'].distance(p) < .3: return float(np.interp(d['path'].project(p), d['s'], d['h']))
        return 0
    for r in S.roads:
        b = sf.base(r['cls'])
        if b == 'service': continue
        L = LineString(r['c']); sides = (1,) if r['oneway'] or r['w'] < 9 else (1, -1)
        for sd in sides:
            for k in range(int(L.length / 32) + 1):
                s = 9 + k * 32
                if s > L.length: continue
                p, q = L.interpolate(s), L.interpolate(min(L.length, s + .5)); t = (q.x - p.x, q.y - p.y); d = math.hypot(*t)
                if d < 1e-6: continue
                n = (-t[1] / d * sd, t[0] / d * sd); up_ = lift(r, p); of = .85 if up_ > .3 else .75; x, z = p.x + n[0] * (r['w'] / 2 + of), p.y + n[1] * (r['w'] / 2 + of)      # ko'prikda chiroq panjara ustida
                if up_ > .3 and level_other(S, T, x, z, up_, r['id']) or up_ <= .3 and low.contains(Point(x, z).buffer(.35)) or up_ <= .3 and low.intersects(Point(x, z).buffer(.3)) or any((x - u) ** 2 + (z - v) ** 2 < 16 ** 2 for i in (-1, 0, 1) for j in (-1, 0, 1) for u, v in lg[(int(x // 16) + i, int(z // 16) + j)]) : continue
                lamps.append((x, z)); lg[(int(x // 16), int(z // 16))].append((x, z)); pr['chiroq'].append([round(x, 2), round(z, 2), H(x, z, up_ if up_ > .3 else CURB), round(math.atan2(-n[0], -n[1]), 3), 1, 1])
    tick('chiroqlar'); lost = []; nl = [r for r in S.roads if r['cls'] != 'service']; ng_ = [LineString(r['c']) for r in nl]; nt = STRtree(ng_)
    def near(x, z): k = nt.nearest(Point(x, z)); return ng_[k].distance(Point(x, z)), nl[k]
    def face(x, z):
        d, r = near(x, z); L = LineString(r['c']); q = L.interpolate(L.project(Point(x, z))); return math.atan2(q.x - x, q.y - z), d, r, q
    for p in P['points']:
        x, z = p['x'], p['z']; k = {'bus_stop': 'bekat', 'subway_entrance': 'metro', 'amenity:bench': 'skameyka', 'amenity:waste_basket': 'urna'}.get(p['k'])
        if not k: continue
        a, d, r, q = face(x, z); need = r['w'] / 2 + (2.3 if k == 'bekat' else .9)
        if d < need and d > .01: x, z = q.x + (x - q.x) / d * need, q.y + (z - q.y) / d * need       # belgi yo'l o'qida bo'lsa — chetiga
        if low.contains(Point(x, z)):                                     # ikki qatnov orasida — ko'chaning tashqi tomoniga
            for sg in (1, -1):
                L = LineString(r['c']); s0 = L.project(Point(q.x, q.y)); q2 = L.interpolate(min(L.length, s0 + .5)); d2 = math.hypot(q2.x - q.x, q2.y - q.y)
                if d2 < 1e-6: break
                x, z = q.x - (q2.y - q.y) / d2 * need * sg, q.y + (q2.x - q.x) / d2 * need * sg
                if not low.contains(Point(x, z)): a = math.atan2(q.x - x, q.y - z); break
            if low.contains(Point(x, z)): lost.append(p['id']); continue
        pr[k].append([round(x, 2), round(z, 2), H(x, z), round(a, 3), 1, 0, p['id'], p['tags'].get('name', '')])
    for p in P['points']:
        if p['id'] == 'n377979982': pr['temur'].append([p['x'], p['z'], H(p['x'], p['z']), 0, 1, 0, p['id'], p['tags']['name']])
    # --- yozish
    OUT.mkdir(parents=True, exist_ok=True); order = [('yard', S.take['yard'])] + [(n, g) for n, g in S.take.items() if n != 'yard']; R = 0.5; N = int(TS / R); by = collections.defaultdict(list); print('joylashtirish', round(time.time() - t0), 's')
    for n, g in order:
        cs = []; quarter(g, T.x0, T.z0, T.x0 + (T.nx - 1) * C, T.z0 + (T.nz - 1) * C, cs); [by[a, b].append((q, RID[n])) for a, b, q in cs]
    def write(it):
        (tx, tz), t = it
        ox, oz = (tx + .5) * TS, (tz + .5) * TS; H_ = {'walls': t['walls'], 'ids': t['ids']}; ys = [f(t[k].v.np()[:, 1]) for k in 'GMD' if len(t[k].v) for f in (np.min, np.max)]; oy = round(float(max(ys) + min(ys)) / 2) if ys and max(map(abs, ys)) > 320 else 0       # int16 sm: juda baland inshoot (teleminora) uchun bo'lak balandligi siljitiladi
        if oy: H_['oy'] = oy
        for k in 'GMD':
            M = t[k]
            if not len(M.i): continue
            v = M.v.np(); q = np.round((v - [ox, oy, oz]) * 100); assert np.abs(q).max() < 32767, (tx, tz, k); m = {'pos': q.astype('<i2'), 'col': M.c.np().copy(), 'idx': M.i.np().astype('<u4')}
            if k != 'G': n = M.n.np().copy(); n[:, :3] *= 127; m['nrm'] = np.round(n).astype(np.int8); m['uv'] = np.round(np.clip(M.uv.np() * 64, -32768, 32767)).astype('<i2')
            H_[k] = m; t[k] = None                                             # xotirani bo'shatish
        sh = by[tx, tz]; H_['ras'] = features.rasterize(sh, out_shape=(N, N), transform=rasterT(tx * TS, tz * TS, R), fill=255, dtype='uint8') if sh else np.full((N, N), 255, np.uint8); return (tx, tz), H_
    with cf.ThreadPoolExecutor(WORK) as ex: packed = dict(ex.map(write, sorted(tiles.items())))
    nid = {n: k for k, n in enumerate(S.nodes)}; J = {str(nid[n]): 1 for n in S.junc}
    tid = {i for t in S.tun for i in t['ids']}; dkk = {(d['id'], d['a'], d['b']) for d in S.dk if d['h'].max() > .5}
    bg = [b['g'] for b in B]; bs = STRtree(bg); ad = {(a[2], a[0]) for a in S.arch}; srcc = {}      # manbaning o'zida yo'l o'qi devorga juda yaqin
    for r in S.roads:
        L = LineString(r['c'])
        for k in bs.query(L.buffer(2.2), predicate='intersects'):
            if (r['id'], B[k]['id']) not in ad: srcc.setdefault(r['id'], []).append([B[k]['id'], round(L.distance(bg[k]), 2)])
    MJ = {'v': 1, 'src_conf': srcc, 'origin': {k: geo.O[k] for k in ('lat', 'lon')}, 'snapshot': P['snapshot'], 'tile': TS, 'cell': C, 'ras': R, 'curb': CURB, 'zero_amsl': round(T.zero, 2), 'ter': {'x0': T.x0, 'z0': T.z0, 'nx': T.nx, 'nz': T.nz, 'h': [int(round(v * 1000)) for v in T.h.flatten()]},
          'nodes': [[round(c, 2) for c in p] for p in S.nodes.values()], 'edges': [{'i': e['id'], 'a': nid[e['a']], 'b': nid[e['b']], 'c': [[round(v, 2) for v in q] for q in e['c']], 'w': e['road']['w'], 'l': e['road']['lanes'], 'o': e['road']['oneway'], 'k': e['road']['cls'], 'e': len(e['road']['est']), **({'t': 1} if e['id'] in tid else {'t': 2} if (e['id'], e['a'], e['b']) in dkk else {}), **({'n': e['road']['tags']['name']} if 'name' in e['road']['tags'] else {}), **({'s': int(''.join(c for c in e['road']['tags']['maxspeed'] if c.isdigit()) or 0)} if e['road']['tags'].get('maxspeed', '')[:2].isdigit() else {})} for e in S.edges],
          'junc': J, 'tun': [{'w': t['w'], 'n': t['name'], 'i': t['ids'], 'c': [[round(float(a), 2), round(float(b), 2), round(float(d), 3), int(c)] for (a, b), d, c in zip(t['p'], t['d'], t['cov'])]} for t in S.tun] + [{'w': d['w'], 'n': d['name'], 'i': [d['id']], 'b': 1, 'c': [[round(float(a), 2), round(float(b), 2), -round(float(h), 3), int(c)] for (a, b), h, c in zip(d['p'], d['h'], d['cov'])]} for d in S.dk], 'signals': S.signals, 'zebra': [[q['x'], q['z'], round(q['t'][0], 3), round(q['t'][1], 3), q['w']] for q in S.zebra], 'props': pr, 'bld': info, 'conf': S.conf, 'region': [[round(v, 1) for v in q] for q in S.region.exterior.coords], 'side': [[[round(v, 1) for v in c] for c in q['c']] for q in P['paths'] if q['cls'] in ('footway', 'pedestrian') and not q['tags'].get('tunnel') and len(q['c']) > 1 and q['layer'] >= 0],
          'green': [[round(v, 1) for c in shapely.simplify(p, 1).exterior.coords for v in c] for g in ('grass', 'wood', 'pitch') for p in shapely.get_parts(S.take[g]) if p.area > 60], 'water': [[round(v, 1) for c in p.exterior.coords for v in c] for p in shapely.get_parts(S.take['water']) if p.geom_type == 'Polygon'], 'lm': {k: v for k, v in bl.LM.items()}}
    tot = pack.save(OUT, packed, MJ, TS, WORK); print('yozildi', round(time.time() - t0), 's')
    st = {'bo\'laklar': len(packed), 'hajm_MB': round(tot / 1e6, 2), 'yer_uchburchak': ntri, 'bino_uchburchak': nb[0], 'detal_uchburchak': nb[1], 'devor_kolliziya': wall_n, 'buyumlar': {k: len(v) for k, v in pr.items()}, 'daraxt_haqiqiy': len(put) - est, 'daraxt_taxminiy': est, 'joylashmagan_belgilar': lost, 'zebra': len(S.zebra), 'svetofor': len(S.signals), 'tunnel': [[t['ids'], t['name'], 'uzunligi', round(t['t'][1] - t['t'][0]), 'yopiq', round(float(t['cov'].mean() * t['s'][-1])), 'nishab_%', t['grade']] for t in S.tun], 'kanal_m2': round(S.take['canal'].area), 'yol_bino_toqnashuvi': len(S.conf), 'olinmagan_ML_bino': len(P['dropped_ml']), 'balandlik_manbai': collections.Counter(b['hs'] for b in B)}
    (ROOT / 'docs/xarita-qurish.json').write_text(json.dumps({**st, 'toqnashuvlar': S.conf, 'olinmagan_ML_binolar': P['dropped_ml'], 'yol_oqi_devorga_2.2m_dan_yaqin': srcc, 'devor_toqnashuvi_ochilgan_tor_joylar': opened, 'koprik': {'bolak': len(S.dk), 'km': round(sum(float(d['s'][-1]) for d in S.dk) / 1000, 1), **S.dkr}, 'tunnel_emas_darvozaxona_deb_olingan': S.passages}, ensure_ascii=False, indent=1), encoding='utf8'); print(json.dumps(st, ensure_ascii=False)); print('jami', round(time.time() - t0), 's, eng ko\'p xotira', peak(), 'GB')
def peak():
    """jarayonning eng ko'p ishlatgan xotirasi, GB (Windows)"""
    try:
        import ctypes, ctypes.wintypes as w
        class C(ctypes.Structure): _fields_ = [('cb', w.DWORD), ('pf', w.DWORD)] + [(n, ctypes.c_size_t) for n in ('peak', 'ws', 'a', 'b', 'c', 'd', 'pagefile', 'peakpagefile')]
        c = C(); c.cb = ctypes.sizeof(C); k = ctypes.windll.kernel32; k.GetCurrentProcess.restype = w.HANDLE; k.K32GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.c_void_p, w.DWORD]; k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(c), c.cb); return round(c.peak / 1e9, 2)
    except Exception: return '?'
class Block:
    """buyum qo'yib bo'lmaydigan joy: har guruh shakllaridan d metrgacha (hech narsa birlashtirilmaydi — katta shaharda ham tez)"""
    def __init__(s, *gr): s.t = [(STRtree([q for g in gs for q in shapely.get_parts(g) if not q.is_empty]), d) for gs, d in gr]
    def contains(s, p): return any(len(t.query(p, predicate='dwithin', distance=d)) for t, d in s.t)
def _init(T): global _T; _T = T; bl._T = T
def cell_mesh(job):
    """bitta bo'lakdagi bitta qatlam -> TIN bo'yicha kesilgan uchburchaklar"""
    tx, tz, a, lay, dy = job; T = _T; vs, ix, nv = [], [], 0
    for sx in range(5):
        b1 = shapely.clip_by_rect(a, tx * TS + sx * 50, tz * TS, tx * TS + sx * 50 + 50, (tz + 1) * TS)
        for sz in range(5):
            b = shapely.clip_by_rect(b1, tx * TS + sx * 50, tz * TS + sz * 50, tx * TS + sx * 50 + 50, tz * TS + sz * 50 + 50) if not b1.is_empty else b1
            if b.is_empty: continue
            fc = []
            for i in range(4):
                for j in range(4): x, z = tx * TS + sx * 50 + i * C, tz * TS + sz * 50 + j * C; fc += [Polygon([(x, z), (x + C, z), (x + C, z + C)]), Polygon([(x, z), (x + C, z + C), (x, z + C)])]
            if not shapely.is_valid(b): b = sf._mv(b)
            shapely.prepare(b); f = np.array(fc); f = f[shapely.intersects(b, f)]
            if not len(f): continue
            full = shapely.contains(b, f); part = f[~full]
            try: cut = shapely.intersection(b, part)
            except shapely.errors.GEOSException: b = sf._mv(b); full = shapely.contains(b, f); cut = shapely.intersection(b, f[~full], grid_size=.0005)      # kesishda o'ziga tegib qolgan katak
            ps = list(f[full]) + [p for p in shapely.get_parts(cut) if p.geom_type == 'Polygon' and p.area > 1e-4]
            for p in ps:
                pts, tr = bl.tri(p)
                if not pts: continue
                A = np.array(pts); cx, cz = p.representative_point().coords[0]; h = plane(T, cx, cz, A); vs.append(np.column_stack([A[:, 0], h + dy, A[:, 1]])); ix.append(np.array(tr, np.int64).ravel() + nv); nv += len(A)
    return (np.concatenate(vs), np.concatenate(ix)) if vs else None
def surfaces_cached():
    """yuzalar bosqichi sekin: kirish fayllari va kod o'zgarmagan bo'lsa keshdan olinadi"""
    import hashlib, pickle
    D = pathlib.Path(__file__).parent; h = hashlib.sha256(b''.join(f.read_bytes() for f in (ROOT / 'data/build/pilot.json', D / 'surfaces.py', D / 'tunnels.py', D / 'bridges.py'))).hexdigest(); f = ROOT / 'data/build/surfaces.pkl'
    if f.exists():
        k, d = pickle.loads(f.read_bytes())
        if k == h: S = sf.Surf(); S.__dict__ = d; print('yuzalar keshdan'); return S
    if '--yuzalar' not in sys.argv:                                               # alohida jarayon: tugagach xotirasi to'liq qaytadi
        import subprocess; subprocess.run([sys.executable, '-u', __file__, '--yuzalar'], check=True); return surfaces_cached()
    S = sf.build(); f.write_bytes(pickle.dumps((h, S.__dict__))); return S
def quarter(g, x0, z0, x1, z1, out):
    """poligonni bo'laklarga ketma-ket ikkiga bo'lib kesish (har bo'lak uchun butun shaharni qayta kesmaslik uchun)"""
    if g.is_empty: return
    if x1 - x0 <= TS + .01 and z1 - z0 <= TS + .01: out.append((round(x0 / TS), round(z0 / TS), g)); return
    if x1 - x0 >= z1 - z0: m = x0 + round((x1 - x0) / TS / 2) * TS; quarter(shapely.clip_by_rect(g, x0, z0, m, z1), x0, z0, m, z1, out); quarter(shapely.clip_by_rect(g, m, z0, x1, z1), m, z0, x1, z1, out)
    else: m = z0 + round((z1 - z0) / TS / 2) * TS; quarter(shapely.clip_by_rect(g, x0, z0, x1, m), x0, z0, x1, m, out); quarter(shapely.clip_by_rect(g, x0, m, x1, z1), x0, m, x1, z1, out)
def canal_and_tunnels(S, T, tile, strip, CURB):
    G = lambda x, z: tile(x, z)['G']; M_ = lambda x, z: tile(x, z)['M']; con, st = (196, 190, 178), bl.ST['concrete']; H = lambda x, z: float(T.H(x, z))
    # kanal qirg'og'i: tik tosh devor + parapet + panjara (ko'prik va yo'l kesgan joyda ham)
    S.rail = []
    for p in shapely.get_parts(S.take['canal']):
        if p.geom_type != 'Polygon' or p.area < 3: continue
        for r in bl.rings(p):
            strip([r], -2.0, CURB, LAYER['curb'], True); l = LineString(r); edge = diff(l, S.region.exterior.buffer(1)); S.rail.append(edge)
            for q in shapely.get_parts(edge):
                if q.geom_type != 'LineString' or q.length < .5: continue
                n = max(1, round(q.length / 2.6))
                for k in range(n):
                    a, b = q.interpolate(k / n, True), q.interpolate((k + 1) / n, True); L = a.distance(b)
                    if L < .05: continue
                    t = ((b.x - a.x) / L, (b.y - a.y) / L); y = H((a.x + b.x) / 2, (a.y + b.y) / 2) + CURB; M = M_(a.x, a.y); x, z = (a.x + b.x) / 2, (a.y + b.y) / 2
                    bl.bx(M, x, z, t, y - .02, y + .28, L + .05, .3, con, st); bl.bx(M, x, z, t, y + 1.02, y + 1.1, L, .07, (74, 92, 104), bl.ST['metal']); bl.bx(M, x, z, t, y + .64, y + .69, L, .05, (74, 92, 104), bl.ST['metal']); bl.bx(M, a.x, a.y, t, y + .28, y + 1.1, .08, .08, (74, 92, 104), bl.ST['metal'], 'nsew')
    # tunnellar
    S.twalls = []
    for t in S.tun:
        P2, d, cov, w, n = t['p'], t['d'], t['cov'], t['w'], len(t['s']); hw = w / 2 + .3; sg = np.diff(P2, axis=0); sg /= np.linalg.norm(sg, axis=1)[:, None] + 1e-9; g = np.vstack([sg[:1], sg[:-1] + sg[1:], sg[-1:]]); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; nr = np.stack([-g[:, 1], g[:, 0]], 1); ms = np.vstack([sg, sg[-1:]]); nr /= np.clip((nr * np.stack([-ms[:, 1], ms[:, 0]], 1)).sum(1), .6, 1)[:, None]; A, B = P2 - nr * hw, P2 + nr * hw; ya, yb = T.H(A[:, 0], A[:, 1]), T.H(B[:, 0], B[:, 1]); ym = T.H(P2[:, 0], P2[:, 1])
        fa, fb = ym - d, ym - d                                                  # yo'l sathi (ko'ndalang tekis)
        for i in range(n - 1):
            if max(d[i], d[i + 1]) < .02: continue
            c = (P2[i] + P2[i + 1]) / 2; m = G(*c); k = len(m.v); m.v += [(A[i][0], fa[i], A[i][1]), (B[i][0], fb[i], B[i][1]), (B[i + 1][0], fb[i + 1], B[i + 1][1]), (A[i + 1][0], fa[i + 1], A[i + 1][1])]; m.c += [(255, 255, 255, LAYER['road'])] * 4; m.i += [k, k + 1, k + 2, k, k + 2, k + 3]
            seg = math.dist(P2[i], P2[i + 1]); cv = bool(cov[i] and cov[i + 1]); M = M_(*c); tg = (P2[i + 1] - P2[i]) / max(seg, 1e-6)
            def mark(o, ww, a0, a1, dy=.02):
                q = [(P2[i] * (1 - f) + P2[i + 1] * f) + nr[i] * (o + s) for f, s in ((a0, -ww / 2), (a0, ww / 2), (a1, ww / 2), (a1, -ww / 2))]; h = [fa[i] * (1 - f) + fa[i + 1] * f + dy for f in (a0, a0, a1, a1)]; k = len(m.v); m.v += [(q[j][0], h[j], q[j][1]) for j in range(4)]; m.c += [(255, 255, 255, LAYER['mark'])] * 4; m.i += [k, k + 1, k + 2, k, k + 2, k + 3]
            if t['main']:
                mark(-w / 2 + .3, .13, 0, 1); mark(w / 2 - .3, .13, 0, 1)
                if i % 3 != 2:
                    for j in range(1, t['lanes']): mark(-w / 2 + j * w / t['lanes'], .13, 0, 1)
            for sd, Q, yy in ((-1, A, ya), (1, B, yb)):
                a, b = Q[i], Q[i + 1]; L = math.dist(a, b)
                if L < .02 or (not cv and min(d[i], d[i + 1]) < .3): continue            # boshida parapet yo'q: yondagi yo'lga chiqib turmasin
                nx, nz = -nr[i] * sd; f0, f1 = fa[i] - .15, fa[i + 1] - .15; t0, t1 = (yy[i] - .75, yy[i + 1] - .75) if cv else (yy[i] + CURB + .95, yy[i + 1] + CURB + .95); u = t['s'][i] * .3
                q = [(a[0], f0, a[1]), (a[0], t0, a[1]), (b[0], t1, b[1]), (b[0], f1, b[1])]; q = q if sd > 0 else q[::-1]; M.quad(q, (nx, 0, nz), [(u, 0), (u, (t0 - f0) * .3), (u + L * .3, (t1 - f1) * .3), (u + L * .3, 0)], (214, 206, 190), st)
                S.twalls.append([round((a[0] + b[0]) / 2, 2), round((a[1] + b[1]) / 2, 2), round(L / 2, 2), round(math.atan2(b[1] - a[1], b[0] - a[0]), 4), round(min(f0, f1), 2), round((max(t0, t1) if cv else min(t0, t1)) - min(f0, f1), 2), 5])
                if not cv:                                                    # yer ustidagi parapet: orqa yuzi va usti
                    o0, o1 = a + nr[i] * sd * .25, b + nr[i + 1] * sd * .25; q = [(o0[0], yy[i] - .1, o0[1]), (o0[0], t0, o0[1]), (o1[0], t1, o1[1]), (o1[0], yy[i + 1] - .1, o1[1])]; q = q[::-1] if sd > 0 else q; M.quad(q, (-nx, 0, -nz), [(u, 0), (u, .3), (u + L * .3, .3), (u + L * .3, 0)], con, st)
                    q = [(a[0], t0, a[1]), (o0[0], t0, o0[1]), (o1[0], t1, o1[1]), (b[0], t1, b[1])]; q = q[::-1] if sd < 0 else q; M.quad(q, (0, 1, 0), [(u, 0), (u, .1), (u + L * .3, .1), (u + L * .3, 0)], con, st)
            if cv:
                M.quad([(A[i][0], ya[i] - .75, A[i][1]), (A[i + 1][0], ya[i + 1] - .75, A[i + 1][1]), (B[i + 1][0], yb[i + 1] - .75, B[i + 1][1]), (B[i][0], yb[i] - .75, B[i][1])], (0, -1, 0), [(0, 0), (seg * .3, 0), (seg * .3, w * .3), (0, w * .3)], (170, 166, 158), st)
                if i % 3 == 0:                                                # shift chiroqlari
                    for o in ((-w / 4, w / 4) if w > 6 else (0,)): q = c + nr[i] * o; bl.bx(M, q[0], q[1], tg, ym[i] - .92, ym[i] - .78, 1.6, .3, (255, 250, 232), bl.ST['shop'] if False else st, 'nsewb', 2)
            if cov[i] != cov[i + 1]:                                              # tunnel og'zi: peshtoq va ustidagi to'siq
                q = P2[i + 1] if cov[i + 1] else P2[i]; h = H(*q); bl.bx(M, q[0], q[1], (nr[i][0], nr[i][1]), h - .8, h + CURB + .95, 2 * hw + .6, .45, (222, 214, 198), st, 'nsewtb'); S.twalls.append([round(q[0], 2), round(q[1], 2), round(hw + .2, 2), round(math.atan2(nr[i][1], nr[i][0]), 4), round(h - .7, 2), round(CURB + 1.6, 2), 5])
        for e, i in ((t['dead'][0], 0), (t['dead'][1], n - 1)):
            if e: q = P2[i]; h = H(*q); M = M_(*q); bl.bx(M, q[0], q[1], (nr[i][0], nr[i][1]), h - d[i] - .2, h - .6, 2 * hw + .4, .4, (200, 192, 178), st, 'nsewt'); S.twalls.append([round(q[0], 2), round(q[1], 2), round(hw, 2), round(math.atan2(nr[i][1], nr[i][0]), 4), round(h - d[i] - .2, 2), round(d[i] - .5, 2), 5])
def level_other(S, T, x, z, h, me):
    """ko'prik chirog'i qo'shni yo'l qatnoviga tushib qolmasinmi"""
    p = Point(x, z); return any(d['id'] != me and d['path'].distance(p) < d['w'] / 2 + .1 for d in S.dk)
def decks(S, T, tile, CURB):
    """ko'tarilgan yo'llar: plita, rampa (tirgak devorli), panjara, ustunlar. Yuza va to'qnashuv S.twalls orqali tunnellar bilan bir xil"""
    con, st = (204, 200, 190), bl.ST['concrete']; H = lambda q: T.H(q[:, 0], q[:, 1]); D = S.dk; dt = STRtree([d['path'] for d in D]) if D else None; S.dw = 0
    def level(q, y, me):
        """shu nuqtada shu balandlikda boshqa yo'l bormi (qo'shilish joyi): unda panjara qo'yilmaydi"""
        p = Point(q)
        for k in dt.query(p, predicate='dwithin', distance=14):
            o = D[k]
            if k == me or o['path'].distance(p) > o['w'] / 2 - .1: continue
            s = o['path'].project(p); c = o['path'].interpolate(s); hy = float(T.H(c.x, c.y)) + float(np.interp(s, o['s'], o['h']))
            if abs(hy - y) < 1.6: return True
        return y - float(T.H(*q)) < 1.3 and S.low.intersects(p)
    dg = collections.Counter(n for e in S.edges if e['road']['tags'].get('tunnel') not in ('yes', 'covered') for n in (e['a'], e['b'])); jn = {}
    for d in D:                                                                   # ko'tarilgan chorraha: burilish uchun panjara ochiq
        for nd, k in ((d['a'], 0), (d['b'], -1)):
            if dg[nd] >= 3: jn[nd] = max(jn.get(nd, (0,)), (d['w'] / 2 + 5.5, float(d['p'][k][0]), float(d['p'][k][1])))
    jn = list(jn.values()); jt = STRtree([Point(q[1], q[2]) for q in jn]) if jn else None
    atj = lambda q: jt is not None and any(math.hypot(jn[k][1] - q[0], jn[k][2] - q[1]) < jn[k][0] for k in jt.query(Point(q), predicate='dwithin', distance=20))
    disc = {}
    for di, d in enumerate(D):
        P2, h, w, n, cov = d['p'], d['h'], d['w'], len(d['s']), d['cov']; hw = w / 2; sg = np.diff(P2, axis=0); sg /= np.linalg.norm(sg, axis=1)[:, None] + 1e-9; g = np.vstack([sg[:1], sg[:-1] + sg[1:], sg[-1:]]); g /= np.linalg.norm(g, axis=1)[:, None] + 1e-9; nr = np.stack([-g[:, 1], g[:, 0]], 1); ms = np.vstack([sg, sg[-1:]]); nr /= np.clip((nr * np.stack([-ms[:, 1], ms[:, 0]], 1)).sum(1), .6, 1)[:, None]
        A, B = P2 - nr * hw, P2 + nr * hw; ym = H(P2); y = ym + h; low_ = y - bridges.SLAB; ga, gb_ = H(A), H(B)
        for nd, i in ((d['a'], 0), (d['b'], n - 1)):
            if h[i] > .3: disc[nd] = max(disc.get(nd, (0,)), (hw, P2[i][0], P2[i][1], y[i], bool(cov[i])))
        last = -99
        for i in range(n - 1):
            if max(h[i], h[i + 1]) < .02: continue
            c = (P2[i] + P2[i + 1]) / 2; t_ = tile(*c); m, M = t_['G'], t_['M']; seg = math.dist(P2[i], P2[i + 1]); cv = bool(cov[i] and cov[i + 1]); u = float(d['s'][i]) * .3
            if seg < 1e-3: continue
            def flat(q4, lay): k = len(m.v); m.v += q4; m.c += [(255, 255, 255, lay)] * 4; m.i += [k, k + 1, k + 2, k, k + 2, k + 3]
            flat([(A[i][0], y[i], A[i][1]), (B[i][0], y[i], B[i][1]), (B[i + 1][0], y[i + 1], B[i + 1][1]), (A[i + 1][0], y[i + 1], A[i + 1][1])], LAYER['road'])
            def mark(o, ww, dy=.02): flat([(q[0], yy + dy, q[1]) for q, yy in ((P2[i] + nr[i] * (o - ww / 2), y[i]), (P2[i] + nr[i] * (o + ww / 2), y[i]), (P2[i + 1] + nr[i + 1] * (o + ww / 2), y[i + 1]), (P2[i + 1] + nr[i + 1] * (o - ww / 2), y[i + 1]))], LAYER['mark'])
            if d['main']:
                rh = d['rw'] / 2; mark(-rh + .3, .13); mark(rh - .3, .13)
                if i % 3 != 2 or not d['oneway']:
                    for j in range(1, d['lanes']): mark(-rh + j * d['rw'] / d['lanes'], .13)
            for sd, Q, gy in ((-1, A, ga), (1, B, gb_)):
                a, b = Q[i], Q[i + 1]; L = math.dist(a, b)
                if L < .02: continue
                nx, nz = nr[i] * sd; b0, b1 = (low_[i], low_[i + 1]) if cv else (gy[i] - .6, gy[i + 1] - .6); mid = (a + b) / 2 - np.array([nx, nz]) * .05; ymid = (y[i] + y[i + 1]) / 2; par = not level(mid + np.array([nx, nz]) * .35, ymid, di) and not ((y[i] + y[i + 1] - ym[i] - ym[i + 1]) / 2 < 1.4 and S.low.dwithin(Point(mid + np.array([nx, nz]) * .9), .6)) and max(h[i], h[i + 1]) > .35 and not atj(mid); t0, t1 = (y[i] + .85, y[i + 1] + .85) if par else (y[i], y[i + 1])
                uv = lambda p0, p1, r0, r1: [(u, 0), (u, (r0 - p0) * .3), (u + L * .3, (r1 - p1) * .3), (u + L * .3, 0)]
                q = [(a[0], b0, a[1]), (a[0], t0, a[1]), (b[0], t1, b[1]), (b[0], b1, b[1])]; M.quad(q[::-1] if sd > 0 else q, (nx, 0, nz), uv(b0, b1, t0, t1), con, st)
                if par:                                                        # panjara (parapet): ichki yuzi va usti
                    ia, ib = a - nr[i] * sd * .28, b - nr[i + 1] * sd * .28; q = [(ia[0], y[i], ia[1]), (ia[0], t0, ia[1]), (ib[0], t1, ib[1]), (ib[0], y[i + 1], ib[1])]; M.quad(q if sd > 0 else q[::-1], (-nx, 0, -nz), uv(y[i], y[i + 1], t0, t1), con, st)
                    q = [(a[0], t0, a[1]), (ia[0], t0, ia[1]), (ib[0], t1, ib[1]), (b[0], t1, b[1])]; M.quad(q if sd > 0 else q[::-1], (0, 1, 0), [(u, 0), (u, .1), (u + L * .3, .1), (u + L * .3, 0)], con, st)
                lo_ = min(b0, b1) if not cv else min(y[i], y[i + 1]) - .25; hi_ = min(t0, t1) + .1 if par else min(y[i], y[i + 1]) - .35
                if hi_ - lo_ > .3 and par: S.twalls.append([round(mid[0], 2), round(mid[1], 2), round(L / 2, 2), round(math.atan2(b[1] - a[1], b[0] - a[0]), 4), round(lo_, 2), round(hi_ - lo_, 2), 6]); S.dw += 1
            if cv: M.quad([(A[i][0], low_[i], A[i][1]), (A[i + 1][0], low_[i + 1], A[i + 1][1]), (B[i + 1][0], low_[i + 1], B[i + 1][1]), (B[i][0], low_[i], B[i][1])], (0, -1, 0), [(0, 0), (seg * .3, 0), (seg * .3, w * .3), (0, w * .3)], (176, 172, 164), st)
            if cov[i] != cov[i + 1]:                                              # rampa tugab, ochiq qism boshlanadigan joy: ko'ndalang tirgak devor
                k = i if cov[i + 1] else i + 1; q = P2[k]; hy = float(low_[k]) + .3; bl.bx(M, q[0], q[1], (nr[i][0], nr[i][1]), float(ym[k]) - .6, hy, w, .5, con, st, 'nsewt'); ns = max(1, int(w))
                for o_ in ((np.arange(ns) + .5) / ns - .5) * w:                     # boshqa yo'l tasmasiga tushgan qismi to'smaydi
                    e_ = q + nr[i] * o_; pe = Point(e_)
                    if any(D[z]['path'].distance(pe) < D[z]['w'] / 2 + .2 for z in dt.query(pe, predicate='dwithin', distance=14) if z != di) or S.low.intersects(pe): continue
                    S.twalls.append([round(e_[0], 2), round(e_[1], 2), round(w / ns / 2, 2), round(math.atan2(nr[i][1], nr[i][0]), 4), round(float(ym[k]) - .6, 2), round(hy - float(ym[k]) + .4, 2), 6])
            if cv and d['s'][i] - last > 21:                                      # ustunlar: ostidagi qatnov qismiga tushmasin
                pw = min(w * .45, 5.5); foot = LineString([c - nr[i] * pw / 2, c + nr[i] * pw / 2]).buffer(.75)
                if not S.low.intersects(foot) and not any(D[k]['path'].distance(Point(c)) < D[k]['w'] / 2 + .8 and k != di and float(np.interp(D[k]['path'].project(Point(c)), D[k]['s'], D[k]['h'])) < h[i] - 1.5 for k in dt.query(Point(c), predicate='dwithin', distance=14)):
                    last = float(d['s'][i]); gy = float(T.H(*c)); bl.bx(M, c[0], c[1], (nr[i][0], nr[i][1]), gy - .4, float(low_[i]) + .05, pw, 1.1, (196, 192, 182), st, 'nsew'); S.twalls.append([round(c[0], 2), round(c[1], 2), round(pw / 2, 2), round(math.atan2(nr[i][1], nr[i][0]), 4), round(gy - .4, 2), round(float(low_[i]) - gy, 2), 6])
    for hw, x, z, y, cv in disc.values():                                          # tugunlar: burilishda plita uzilmasin
        m = tile(x, z)['G']; k = len(m.v); m.v += [(x, y - .012, z)] + [(x + math.cos(a) * hw, y - .012, z + math.sin(a) * hw) for a in np.arange(16) * math.pi / 8]; m.c += [(255, 255, 255, LAYER['road'])] * 17
        for a in range(16): m.i += [k, k + 1 + a, k + 1 + (a + 1) % 16]
def plane(T, cx, cz, A):
    """uchburchak TIN tekisligining davomi: chegaradagi nuqta ham shu tekislikdan"""
    i, j = int((cx - T.x0) // C), int((cz - T.z0) // C); u, v = (cx - T.x0) / C - i, (cz - T.z0) / C - j; a, b, c, d = T.h[i, j], T.h[i + 1, j], T.h[i, j + 1], T.h[i + 1, j + 1]; U_, V_ = (A[:, 0] - T.x0) / C - i, (A[:, 1] - T.z0) / C - j
    return a + (b - a) * U_ + (d - b) * V_ if u >= v else a + (d - c) * U_ + (c - a) * V_
def rasterT(x, z, r):
    from affine import Affine
    return Affine(r, 0, x, 0, r, z)
if __name__ == '__main__': surfaces_cached() if '--yuzalar' in sys.argv else main()
