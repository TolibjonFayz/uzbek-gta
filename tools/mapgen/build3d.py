"""5-8-qadam: yakuniy o'yin geometriyasi -> assets/map/*.  Bitta buyruq bilan qayta quriladi, natija har safar bir xil."""
import gzip, json, math, pathlib, struct, sys, time, collections
import numpy as np, shapely
from rasterio import features
from rasterio.transform import from_origin
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, box
import geo, surfaces as sf, terrain, buildings as bl
sys.stdout.reconfigure(encoding='utf8'); ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT / 'assets/map'; TS = geo.TILE; C = terrain.C; P = sf.P; U, inter, diff = sf.U, sf.inter, sf.diff
LAYER = dict(under=3, road=0, parking=1, sidewalk=2, plaza=3, path=4, grass=5, wood=6, median=5, pitch=7, yard=8, curb=9, water=10, mark=11)
RID = dict(under=4, yard=0, road=1, parking=2, sidewalk=3, plaza=4, path=5, grass=6, wood=6, median=6, pitch=7, curb=8, water=9)      # fizika rasteri
CURB = 0.12
def main():
    t0 = time.time(); S = sf.build(); T = terrain.Terrain(*S.region.bounds); print('yuzalar', round(time.time() - t0), 's'); B = bl.make(S, T)
    tiles = {}; tile = lambda x, z: tiles.setdefault(geo.tile_of(x, z), dict(G=bl.Mesh(), M=bl.Mesh(), D=bl.Mesh(), walls=[], ids=[]))
    # svetofor ustuni hech qachon qatnov qismida turmaydi: o'ng chet -> uzoqroq o'ng -> chap
    shapely.prepare(S.low)
    for q in S.signals:
        n = (-q['t'][1], q['t'][0]); w = next(r['w'] for r in S.roads if r['id'] == q['road']); x, z = q['x'], q['z']
        for o in [0, .8, 1.6, 2.6, 4, 6, 8, -(w + 1.9), -(w + 3)]:
            if not S.low.intersects(Point(x + n[0] * o, z + n[1] * o).buffer(.45)): q['x'], q['z'] = round(x + n[0] * o, 2), round(z + n[1] * o, 2); break
        else: q['x'], q['z'] = None, None
    S.signals = [q for q in S.signals if q['x'] is not None]
    # --- yer: har poligon TIN uchburchaklari bo'yicha kesiladi -> yo'l va yer bitta tekislikda, choksiz
    ntri = 0
    def surface(g, lay, dy, col=(255, 255, 255)):
        nonlocal ntri
        for tx in range(int(T.x0 // TS), int((T.x0 + (T.nx - 1) * C) // TS)):
            for tz in range(int(T.z0 // TS), int((T.z0 + (T.nz - 1) * C) // TS)):
                a = shapely.clip_by_rect(g, tx * TS, tz * TS, (tx + 1) * TS, (tz + 1) * TS)
                if a.is_empty: continue
                M = tile(tx * TS + 1, tz * TS + 1)['G']
                for sx in range(5):
                    b1 = shapely.clip_by_rect(a, tx * TS + sx * 50, tz * TS, tx * TS + sx * 50 + 50, (tz + 1) * TS)
                    for sz in range(5):
                        b = shapely.clip_by_rect(b1, tx * TS + sx * 50, tz * TS + sz * 50, tx * TS + sx * 50 + 50, tz * TS + sz * 50 + 50) if not b1.is_empty else b1
                        if b.is_empty: continue
                        fc = []
                        for i in range(4):
                            for j in range(4): x, z = tx * TS + sx * 50 + i * C, tz * TS + sz * 50 + j * C; fc += [Polygon([(x, z), (x + C, z), (x + C, z + C)]), Polygon([(x, z), (x + C, z + C), (x, z + C)])]
                        shapely.prepare(b); f = np.array(fc); f = f[shapely.intersects(b, f)]
                        if not len(f): continue
                        full = shapely.contains(b, f); q = np.where(full, f, None); part = f[~full]; ps = list(f[full]) + [p for p in shapely.get_parts(shapely.intersection(b, part)) if p.geom_type == 'Polygon' and p.area > 1e-4]
                        for p in ps:
                            pts, tr = bl.tri(p)
                            if not pts: continue
                            A = np.array(pts); cx, cz = p.representative_point().coords[0]; h = plane(T, cx, cz, A); k = len(M.v); M.v += [(A[n, 0], h[n] + dy, A[n, 1]) for n in range(len(A))]; M.c += [(*col, lay)] * len(A); M.i += [k + v for t in tr for v in t]; ntri += len(tr)
    for n, g in S.take.items(): surface(g, LAYER[n], 0 if n in ('road', 'parking') else CURB if n != 'water' else CURB - .22)
    ng = ntri; surface(S.marks, LAYER['mark'], .012); print('yer uchburchaklari', ng, 'belgilar', ntri - ng, round(time.time() - t0), 's')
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
    # --- binolar
    wall_n = 0; low = S.low; shapely.prepare(low); info = []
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
    carve = S.arches.buffer(.4) if not S.arches.is_empty else None
    for b in B:
        g = b['g']; c = g.centroid; t = tile(c.x, c.y); a = t['M']; ex = shapely.get_parts(g); xz = [[round(v, 2) for v in q] for q in max(ex, key=lambda p: p.area).exterior.coords]
        t['ids'].append([b['id'], len(t['M'].v), len(b['M'].v)])
        for src, dst in ((b['M'], t['M']), (b['D'], t['D'])): k = len(dst.v); dst.v += src.v; dst.n += src.n; dst.uv += src.uv; dst.c += src.c; dst.i += [k + v for v in src.i]
        if not b.get('open'):
            for p in ex:
                if p.geom_type == 'Polygon':
                    for r in [p.exterior, *p.interiors]: wall_line(LineString(r.coords), b['y'] - 1.5, b['h'] + 1.5, 1, carve)
        info.append({'id': b['id'], 's': b['src'][0], 'h': b['h'], 'l': b['l'], 'hs': b['hs'], 'st': b['style'], 'n': b['name'], 'y': b['y'], 'r': xz, **({'arch': b['arch']} if 'arch' in b else {})})
    # to'siqlar: devor, panjara, jonli devor (yo'l kesgan joyida uzilgan)
    BAR = {'wall': (2.2, .22, (206, 196, 178), bl.ST['concrete']), 'fence': (1.7, .06, (92, 104, 100), bl.ST['metal']), 'hedge': (1.0, .7, (74, 118, 62), bl.ST['concrete']), 'block': (.6, .5, (200, 200, 196), bl.ST['concrete'])}; lc = low.buffer(.3)
    for q in P['barriers']:
        if q['cls'] not in BAR or len(q['c']) < 2: continue
        h, w, col, lay = BAR[q['cls']]; h = float(q['tags']['height'].split()[0]) if q['tags'].get('height', '').replace('.', '').isdigit() else h; g = diff(inter(LineString(q['c']), S.region), lc)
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
    # --- daraxt, chiroq va boshqa buyumlar
    pr = collections.defaultdict(list); est = 0; blk = U([low.buffer(.9), U(b['g'] for b in B).buffer(1.6), S.take['water'].buffer(1)]); shapely.prepare(blk); put = []; KIND = ['chinor', 'terak', 'tut', 'orik', 'archa']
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
    nr = est; pa = U([S.take['path'], S.take['plaza'], S.take['pitch']]).buffer(.7); shapely.prepare(pa)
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
    lamps = []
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
                n = (-t[1] / d * sd, t[0] / d * sd); x, z = p.x + n[0] * (r['w'] / 2 + .75), p.y + n[1] * (r['w'] / 2 + .75)
                if low.contains(Point(x, z).buffer(.35)) or low.intersects(Point(x, z).buffer(.3)) or any((x - u) ** 2 + (z - v) ** 2 < 16 ** 2 for u, v in lamps) : continue
                lamps.append((x, z)); pr['chiroq'].append([round(x, 2), round(z, 2), H(x, z), round(math.atan2(-n[0], -n[1]), 3), 1, 1])
    lost = []; near = lambda x, z: min(((LineString(r['c']).distance(Point(x, z)), r) for r in S.roads if r['cls'] != 'service'), key=lambda q: q[0])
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
    OUT.mkdir(parents=True, exist_ok=True); [f.unlink() for f in OUT.glob('*')]; order = [('yard', S.take['yard'])] + [(n, g) for n, g in S.take.items() if n != 'yard']; R = 0.5; N = int(TS / R); tot = 0; idx = []
    for (tx, tz), t in sorted(tiles.items()):
        ox, oz = (tx + .5) * TS, (tz + .5) * TS; blob = b''; H_ = {'walls': t['walls'], 'ids': t['ids']}
        def add(a):
            nonlocal blob
            o = len(blob); blob += a.tobytes(); blob += b'\0' * (-len(blob) % 4); return o
        for k in 'GMD':
            M = t[k]
            if not M.i: continue
            v = np.array(M.v, float); q = np.round((v - [ox, 0, oz]) * 100); assert np.abs(q).max() < 32767, (tx, tz, k); m = {'n': len(v), 'c': len(M.i), 'pos': add(q.astype('<i2')), 'col': add(np.array(M.c, np.uint8))}
            if k != 'G': n = np.array(M.n, float); n[:, :3] *= 127; m['nrm'] = add(np.round(n).astype(np.int8)); m['uv'] = add(np.round(np.clip(np.array(M.uv) * 64, -32768, 32767)).astype('<i2'))
            m['idx'] = add(np.array(M.i, '<u4')); H_[k] = m
        w = box(tx * TS, tz * TS, (tx + 1) * TS, (tz + 1) * TS); sh = [(g2, RID[n]) for n, g in order for g2 in [inter(g, w)] if not g2.is_empty]
        ra = features.rasterize(sh, out_shape=(N, N), transform=from_origin(tx * TS, 0, R, R) * from_origin(0, 0, 1, -1) if False else rasterT(tx * TS, tz * TS, R), fill=255, dtype='uint8') if sh else np.full((N, N), 255, np.uint8); H_['ras'] = add(ra); hd = json.dumps(H_, separators=(',', ':')).encode(); hd += b' ' * (-(len(hd) + 4) % 4)
        z = gzip.compress(struct.pack('<I', len(hd)) + hd + blob, 7, mtime=0); (OUT / f't_{tx}_{tz}.bin').write_bytes(z); tot += len(z); idx.append([tx, tz, len(z)])
    nid = {n: k for k, n in enumerate(S.nodes)}; J = {str(nid[n]): 1 for n in S.junc}
    MJ = {'v': 1, 'origin': {k: geo.O[k] for k in ('lat', 'lon')}, 'snapshot': P['snapshot'], 'tile': TS, 'cell': C, 'ras': R, 'curb': CURB, 'zero_amsl': round(T.zero, 2), 'tiles': idx, 'ter': {'x0': T.x0, 'z0': T.z0, 'nx': T.nx, 'nz': T.nz, 'h': [int(round(v * 1000)) for v in T.h.flatten()]},
          'nodes': [[round(c, 2) for c in p] for p in S.nodes.values()], 'edges': [{'i': e['id'], 'a': nid[e['a']], 'b': nid[e['b']], 'c': [[round(v, 2) for v in q] for q in e['c']], 'w': e['road']['w'], 'l': e['road']['lanes'], 'o': e['road']['oneway'], 'k': e['road']['cls'], 'e': len(e['road']['est']), **({'n': e['road']['tags']['name']} if 'name' in e['road']['tags'] else {}), **({'s': int(''.join(c for c in e['road']['tags']['maxspeed'] if c.isdigit()) or 0)} if e['road']['tags'].get('maxspeed', '')[:2].isdigit() else {})} for e in S.edges],
          'junc': J, 'signals': S.signals, 'zebra': [[q['x'], q['z'], round(q['t'][0], 3), round(q['t'][1], 3), q['w']] for q in S.zebra], 'props': pr, 'bld': info, 'conf': S.conf, 'region': [[round(v, 1) for v in q] for q in S.region.exterior.coords], 'side': [[[round(v, 1) for v in c] for c in q['c']] for q in P['paths'] if q['cls'] in ('footway', 'pedestrian') and not q['tags'].get('tunnel') and len(q['c']) > 1 and q['layer'] >= 0],
          'green': [[round(v, 1) for c in shapely.simplify(p, 1).exterior.coords for v in c] for g in ('grass', 'wood', 'pitch') for p in shapely.get_parts(S.take[g]) if p.area > 60], 'water': [[round(v, 1) for c in p.exterior.coords for v in c] for p in shapely.get_parts(S.take['water']) if p.geom_type == 'Polygon'], 'lm': {k: v for k, v in bl.LM.items()}}
    z = gzip.compress(json.dumps(MJ, ensure_ascii=False, separators=(',', ':')).encode(), 7, mtime=0); (OUT / 'map.json.gz').write_bytes(z)
    st = {'bo\'laklar': len(idx), 'hajm_MB': round((tot + len(z)) / 1e6, 2), 'yer_uchburchak': ntri, 'bino_uchburchak': sum(len(b['M'].i) // 3 for b in B), 'detal_uchburchak': sum(len(b['D'].i) // 3 for b in B), 'devor_kolliziya': wall_n, 'buyumlar': {k: len(v) for k, v in pr.items()}, 'daraxt_haqiqiy': len(put) - est, 'daraxt_taxminiy': est, 'joylashmagan_belgilar': lost, 'zebra': len(S.zebra), 'svetofor': len(S.signals), 'yol_bino_toqnashuvi': len(S.conf), 'olinmagan_ML_bino': len(P['dropped_ml']), 'balandlik_manbai': collections.Counter(b['hs'] for b in B)}
    (ROOT / 'docs/xarita-qurish.json').write_text(json.dumps({**st, 'toqnashuvlar': S.conf, 'olinmagan_ML_binolar': P['dropped_ml']}, ensure_ascii=False, indent=1), encoding='utf8'); print(json.dumps(st, ensure_ascii=False)); print('jami', round(time.time() - t0), 's')
def plane(T, cx, cz, A):
    """uchburchak TIN tekisligining davomi: chegaradagi nuqta ham shu tekislikdan"""
    i, j = int((cx - T.x0) // C), int((cz - T.z0) // C); u, v = (cx - T.x0) / C - i, (cz - T.z0) / C - j; a, b, c, d = T.h[i, j], T.h[i + 1, j], T.h[i, j + 1], T.h[i + 1, j + 1]; U_, V_ = (A[:, 0] - T.x0) / C - i, (A[:, 1] - T.z0) / C - j
    return a + (b - a) * U_ + (d - b) * V_ if u >= v else a + (d - c) * U_ + (c - a) * V_
def rasterT(x, z, r):
    from affine import Affine
    return Affine(r, 0, x, 0, r, z)
if __name__ == '__main__': main()
