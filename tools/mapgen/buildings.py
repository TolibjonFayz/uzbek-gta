"""7-qadam: binolar. Aniq kontur (hovlilari bilan) ko'tariladi; balandlik: height -> levels x 3 m -> taxmin (ID dan doimiy tasodif).
Fasad uslubi tuman, teg, shakl va balandlikdan; deraza qatorlari soni = qavatlar soni."""
import array, itertools
import hashlib, json, math, collections
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point, Polygon, MultiPolygon, box
import surfaces as sf
U, diff, inter = sf.U, sf.diff, sf.inter
# teksturadagi qatlam raqamlari (js/real/textures.js bilan bir xil tartib)
ST = dict(panel=0, panjara=1, brick=2, stalin=3, glass=4, modern=5, office=6, shop=7, house=8, blank=9, public=10, roof=11, tile=12, metal=13, concrete=14, glass2=15)
LM = {k: v for k, v in json.loads((sf.ROOT / 'data/landmarks.json').read_text(encoding='utf8')).items() if k[0] != '_'}
def rnd(i, k=''): return int.from_bytes(hashlib.sha1((str(i) + k).encode()).digest()[:4], 'big') / 2 ** 32
def num(t, k):
    try: return float(str(t[k]).replace(',', '.').split(';')[0].replace('m', '').strip())
    except (KeyError, ValueError): return None
CSS = {'white': (238, 236, 230), 'yellow': (226, 200, 130), 'brown': (140, 105, 80), 'red': (170, 80, 66), 'grey': (160, 160, 158), 'gray': (160, 160, 158), 'beige': (222, 205, 172), 'blue': (96, 130, 170), 'green': (110, 140, 105), 'black': (50, 50, 52), 'orange': (214, 140, 80), 'cyan': (110, 170, 180)}
def color(v):
    if not v: return None
    v = v.strip().lower()
    if v.startswith('#') and len(v) == 7: return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
    return CSS.get(v)

def heights(S):
    """-> id: (balandlik, qavat, manba)"""
    B = sf.P['buildings']; out = {}; cen = {b['id']: S.B[b['id']].centroid for b in B}; known = []
    for b in B:
        t = b['tags']; h, l = num(t, 'height'), num(t, 'building:levels')
        if h: out[b['id']] = (h, max(1, round(l) if l else round(h / 3.3)), 'height')
        elif l: out[b['id']] = (l * 3.0 + (0.6 if l > 1 else 0.4), max(1, round(l)), 'levels')
        if b['id'] in out: known.append(b['id'])
    tr = STRtree([cen[k] for k in known])
    for b in B:
        i = b['id']
        if i in out: continue
        g = S.B[i]; a = g.area; q = shapely.minimum_rotated_rectangle(g); c = list(q.exterior.coords) if q.geom_type == 'Polygon' else [(0, 0)] * 5; e = sorted((math.dist(c[0], c[1]), math.dist(c[1], c[2]))); kind = b['tags'].get('building'); r = rnd(i, 'h')
        near = [out[known[k]][1] for k in tr.query(cen[i].buffer(140)) if S.B[known[k]].area > 180 and out[known[k]][2] != 'est']; med = int(np.median(near)) if near else 4
        if kind in ('garage', 'garages', 'carport', 'roof', 'shed', 'kiosk') or a < 45: l = 1
        elif kind in ('school', 'kindergarten'): l = 2 + (r > .5)
        elif b['tags'].get('amenity') == 'place_of_worship' or kind == 'mosque': l = 1 if a < 300 else 2
        # teglangan 104 ta kichik uy bo'yicha: 120 m2 gacha 95 %, 120-200 m2 69 % bir qavatli
        elif a < 120: l = 1 + (r > .95)
        elif kind == 'house' or a < 200: l = 1 + (r > .69)
        elif 9 <= e[0] <= 18 and e[1] > 32: l = 9 if med >= 8 else 5 if r > .45 else 4                     # uzun "panel" shakl
        elif a < 600: l = max(1, min(med, 2 + int(r * 3)))
        else: l = max(2, min(med, 6))
        out[i] = (l * 3.0 + (0.6 if l > 1 else 0.3), l, 'est')
    return out

def styles(S, H):
    shops = [Point(p['x'], p['z']) for p in sf.P['points'] if p['k'].startswith('shop') or p['k'] in ('amenity:cafe', 'amenity:restaurant', 'amenity:fast_food', 'amenity:bank', 'amenity:pharmacy', 'amenity:bar')]; st = STRtree(shops)
    mainb = U([S.buf[r['id']].buffer(26) for r in S.roads if sf.base(r['cls']) in ('primary', 'secondary')]); out = {}
    for b in sf.P['buildings']:
        i, t = b['id'], b['tags']; g = S.B[i]; h, l, _ = H[i]; a = g.area; k = t.get('building'); r = rnd(i, 's'); q = shapely.minimum_rotated_rectangle(g); c = list(q.exterior.coords) if q.geom_type == 'Polygon' else [(0, 0)] * 5; e = sorted((math.dist(c[0], c[1]), math.dist(c[1], c[2]))); slab = 9 <= e[0] <= 20 and e[1] > 30 and a / max(1, e[0] * e[1]) > .6
        near = shapely.intersects(mainb, g); shop = any(shops[n].distance(g) < 4 for n in st.query(g.buffer(4))); name = (t.get('name', '') + t.get('name:en', '')).lower(); m = t.get('building:material')
        if k in ('garage', 'garages', 'carport', 'shed') or a < 30: s = 'metal' if r > .5 else 'blank'
        elif k == 'roof': s = 'metal'
        elif m == 'glass': s = 'glass'
        elif k in ('mosque', 'church') or t.get('amenity') == 'place_of_worship': s = 'blank'                  # g'ishtli devor; OSM dagi church/mosque tegidan qat'i nazar
        elif k == 'stadium': s = 'public'
        elif 6 < a < 90 and h / math.sqrt(a) > 2.2: s = 'blank'                    # ingichka baland minora: derazasiz
        elif l >= 14: s = 'glass' if r < .6 else 'glass2'
        elif l >= 10 and k == 'apartments': s = 'modern'
        elif l >= 10: s = 'glass' if r > .35 else 'glass2'
        elif k in ('hotel',): s = 'modern'
        elif any(w in name for w in ('vazirlig', 'universitet', 'institut', 'teatr', 'театр', 'palata', 'senat', 'bank', 'галере', 'galerey', 'министер', 'agency', 'агентств')) or k in ('university', 'civic', 'museum', 'school', 'public'): s = ('stalin' if l <= 5 else 'office') if r < .62 else 'public'
        elif b['src'] == 'microsoft' and a < 240 or l <= 2 and a < 260: s = 'house' if r < .75 else 'blank'
        elif k == 'apartments' or slab: s = 'stalin' if l <= 4 and near and r < .55 else 'panjara' if l >= 7 and r < .6 else 'panel' if r < .72 else 'brick'
        elif k in ('commercial', 'office', 'retail'): s = 'office' if r < .5 else 'glass2'
        elif l <= 3: s = 'public' if r < .5 else 'brick'
        else: s = ['office', 'stalin', 'public', 'modern', 'panel', 'brick'][int(r * 6)]
        pal = {'panel': [(226, 218, 200), (214, 208, 196), (222, 205, 176), (205, 212, 214)], 'panjara': [(232, 224, 206), (220, 214, 202), (226, 208, 178)], 'brick': [(196, 150, 118), (206, 176, 140), (184, 140, 112)], 'stalin': [(228, 206, 160), (232, 218, 186), (216, 190, 150), (236, 228, 208), (222, 196, 172)], 'glass': [(150, 178, 196), (128, 164, 178), (142, 158, 176)], 'glass2': [(176, 186, 190), (160, 176, 186)], 'modern': [(236, 232, 224), (222, 216, 206), (206, 196, 184)], 'office': [(216, 214, 208), (204, 206, 206), (226, 216, 196)], 'house': [(226, 208, 176), (214, 190, 154), (232, 222, 200), (204, 178, 146)], 'blank': [(206, 200, 188), (190, 184, 172)], 'public': [(230, 220, 198), (222, 210, 188), (214, 214, 208)], 'metal': [(170, 174, 176), (150, 160, 166)]}[s]
        if t.get('amenity') == 'place_of_worship' or k == 'mosque': pal = [(210, 182, 138), (218, 194, 152), (204, 174, 130)]
        col = color(t.get('building:colour')) or pal[int(rnd(i, 'c') * len(pal))]; out[i] = dict(style=s, col=col, shop=(shop or near and l >= 3 and s in ('panel', 'panjara', 'brick', 'modern') and r > .35) and l >= 2 and s not in ('glass', 'metal', 'house'), slab=slab, near=near, shop_src='osm' if shop else 'est')
    return out

class Rows:
    """ro'yxat kabi ishlaydigan ixcham massiv (qatorda k ta son): millionlab kortej o'rniga ~6 marta kam xotira"""
    __slots__ = ('a', 'k')
    def __init__(s, t, k): s.a, s.k = array.array(t), k
    def __len__(s): return len(s.a) // s.k
    def __iadd__(s, r):
        if isinstance(r, Rows): s.a.extend(r.a)
        elif isinstance(r, np.ndarray): s.a.frombytes(r.astype(s.a.typecode).tobytes())
        elif s.k == 1: s.a.extend(r)
        else: s.a.extend(itertools.chain.from_iterable(r))
        return s
    def append(s, r): s.a.extend(r if s.k > 1 else (r,))
    def __iter__(s): return iter(s.a) if s.k == 1 else zip(*[iter(s.a)] * s.k)
    def np(s): q = np.frombuffer(s.a, dtype=s.a.typecode) if len(s.a) else np.zeros(0, s.a.typecode); return q if s.k == 1 else q.reshape(-1, s.k)
class Mesh:
    __slots__ = ('v', 'n', 'uv', 'c', 'i')
    def __init__(s): s.v, s.n, s.uv, s.c, s.i = Rows('f', 3), Rows('f', 4), Rows('f', 2), Rows('B', 4), Rows('I', 1)
    def quad(s, p, n, uv, col, lay, flag=0):
        k = len(s.v); s.v += p; s.n += [(*n, flag)] * 4; s.uv += uv; s.c += [(*col, lay)] * 4; s.i += [k, k + 1, k + 2, k, k + 2, k + 3]
    def tris(s, pts, tri, y, up, col, lay, sc=.25, flag=0):
        k = len(s.v); s.v += [(x, y, z) for x, z in pts]; s.n += [(0, up, 0, flag)] * len(pts); s.uv += [(x * sc, z * sc) for x, z in pts]; s.c += [(*col, lay)] * len(pts)
        for a, b, c in tri: s.i += [k + a, k + b, k + c] if up > 0 else [k + a, k + c, k + b]
def tri(poly):
    """-> nuqtalar, uchburchaklar (tepaga qaragan: (x,z) da soat mili bo'yicha)"""
    pts, idx, out = [], {}, []
    for p in shapely.get_parts(poly):
        if p.geom_type != 'Polygon' or p.area < .01: continue
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
            c = list(t.exterior.coords)[:3]
            if (c[1][0] - c[0][0]) * (c[2][1] - c[0][1]) - (c[2][0] - c[0][0]) * (c[1][1] - c[0][1]) > 0: c = [c[0], c[2], c[1]]
            f = []
            for q in c:
                q = (round(q[0], 3), round(q[1], 3))
                if q not in idx: idx[q] = len(pts); pts.append(q)
                f.append(idx[q])
            out.append(f)
    return pts, out
def rings(p): p = shapely.geometry.polygon.orient(p, 1); return [list(p.exterior.coords)] + [list(r.coords) for r in p.interiors]    # tashqi: (x,z) da + yo'nalish; tashqi normal = (dz, -dx)

def walls(M, p, y0, y1, l, sty, col, shop, flag, blank=False, bay=3.2, seed=0, detail=None, info=None):
    """bitta poligon devorlari: chiziqdosh qirralar zanjiri bo'yicha butun sonli deraza oralig'i"""
    lay = ST['blank'] if blank else ST[sty]; gh = min(3.9 if y1 - y0 > 7 else y1 - y0, y1 - y0); fl = max(1, l)
    for R in rings(p):
        E = [(R[k], R[k + 1]) for k in range(len(R) - 1) if math.dist(R[k], R[k + 1]) > .02]
        if not E: continue
        ang = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in E]; d = lambda k: abs((ang[k] - ang[k - 1] + math.pi) % (2 * math.pi) - math.pi); st = [k for k in range(len(E)) if d(k) > .33] or [0]
        for q, k0 in enumerate(st):
            k1 = st[(q + 1) % len(st)]; ch = [(k0 + j) % len(E) for j in range(((k1 - k0 - 1) % len(E)) + 1)]; L = sum(math.dist(*E[k]) for k in ch); n = max(1, round(L / bay)); solid = L < 1.7; s = 0; sd = int(rnd(seed, str(q)) * 16)
            for k in ch:
                a, b = E[k]; e = math.dist(a, b); nx, nz = (b[1] - a[1]) / e, -(b[0] - a[0]) / e; u0, u1 = (sd + (1 - s / L) * n, sd + (1 - (s + e) / L) * n) if not solid else (sd + .02, sd + .06); s += e
                F = lambda ya, yb, va, vb, ly, cl: M.quad([(a[0], ya, a[1]), (a[0], yb, a[1]), (b[0], yb, b[1]), (b[0], ya, b[1])], (nx, 0, nz), [(u0, va), (u0, vb), (u1, vb), (u1, va)], cl, ly, flag)
                M.quad([(a[0], y0 - .7, a[1]), (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y0 - .7, b[1])], (nx, 0, nz), [(s * .3, 0), (s * .3, .5), ((s + e) * .3, .5), ((s + e) * .3, 0)], (150, 146, 138), ST['concrete'], flag)
                if shop and not solid and fl > 1: ys = y0 + (y1 - y0) / fl * 1.12; F(y0, ys, 0, 1, ST['shop'], (235, 232, 226)); F(ys, y1, 1, fl, lay, col)
                else: F(y0, y1, 0, fl, lay, col)
            if detail and not solid and L > 6: detail(E, ch, L, n, info)

def ring_slab(M, p, d, y, th, col, lay, flag=0):
    """karniz / parapet: konturdan d m tashqariga chiqqan tasma"""
    o = p.buffer(d, join_style='mitre', mitre_limit=2); o = max(shapely.get_parts(o), key=lambda g: g.area); g = diff(o, p.buffer(-.02))
    pts, t = tri(g); M.tris(pts, t, y + th, 1, col, lay, flag=flag); M.tris(pts, t, y, -1, col, lay, flag=flag)
    for a, b in zip(o.exterior.coords if o.exterior.is_ccw else list(o.exterior.coords)[::-1], (list(o.exterior.coords) if o.exterior.is_ccw else list(o.exterior.coords)[::-1])[1:]):
        e = math.dist(a, b)
        if e > .02: M.quad([(a[0], y, a[1]), (a[0], y + th, a[1]), (b[0], y + th, b[1]), (b[0], y, b[1])], ((b[1] - a[1]) / e, 0, -(b[0] - a[0]) / e), [(0, 0), (0, .3), (e * .3, .3), (e * .3, 0)], col, lay, flag)
def bx(M, x, z, t, y0, y1, l, w, col, lay=None, faces='nsewt', flag=0):
    lay = ST['concrete'] if lay is None else lay; n = (-t[1], t[0]); c = [(x + t[0] * l / 2 * a + n[0] * w / 2 * b, z + t[1] * l / 2 * a + n[1] * w / 2 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in range(4):
        a, b = c[k], c[(k + 1) % 4]; e = math.dist(a, b); M.quad([(a[0], y0, a[1]), (a[0], y1, a[1]), (b[0], y1, b[1]), (b[0], y0, b[1])], ((b[1] - a[1]) / e, 0, -(b[0] - a[0]) / e), [(0, 0), (0, (y1 - y0) * .3), (e * .3, (y1 - y0) * .3), (e * .3, 0)], col, lay, flag)
    if 't' in faces: M.quad([(q[0], y1, q[1]) for q in (c[0], c[3], c[2], c[1])], (0, 1, 0), [(0, 0), (0, w * .3), (l * .3, w * .3), (l * .3, 0)], col, lay, flag)
    if 'b' in faces: M.quad([(q[0], y0, q[1]) for q in c], (0, -1, 0), [(0, 0), (l * .3, 0), (l * .3, w * .3), (0, w * .3)], col, lay, flag)

def pitched(M, p, y, rise, col, lay, shape, flag, over=.45):
    """to'rtburchakka yaqin kontur uchun qiya tom; boshqasida None"""
    q = shapely.minimum_rotated_rectangle(p)
    if q.geom_type != 'Polygon' or p.area / q.area < .86: return False
    c = list(shapely.geometry.polygon.orient(q.buffer(over, join_style='mitre'), 1).exterior.coords)[:4]
    if math.dist(c[0], c[1]) < math.dist(c[1], c[2]): c = c[1:] + c[:1]
    L, W = math.dist(c[0], c[1]), math.dist(c[1], c[2]); m = lambda a, b, k: (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k); r0, r1 = m(c[0], c[3], .5), m(c[1], c[2], .5); ins = 0 if shape == 'gabled' else min(.5, W / 2 / L); a, b = m(r0, r1, ins), m(r0, r1, 1 - ins); y1 = y + rise; y -= .12
    def face(ps):
        v = np.array(ps); n = np.cross(v[1] - v[0], v[2] - v[0]); n = n / (np.linalg.norm(n) or 1)
        if n[1] < 0: ps = ps[::-1]; n = -n
        k = len(M.v); d = np.array([ps[-1][0] - ps[0][0], 0, ps[-1][2] - ps[0][2]]); d = d / (np.linalg.norm(d) or 1); M.v += ps; M.n += [(*n, flag)] * len(ps); M.uv += [(float((q[0] - ps[0][0]) * d[0] + (q[2] - ps[0][2]) * d[2]) * .5, (q[1] - y) * .7) for q in ps]; M.c += [(*col, lay)] * len(ps)
        for j in range(1, len(ps) - 1): M.i += [k, k + j, k + j + 1]
    P3 = lambda q, h: (q[0], h, q[1]); face([P3(c[0], y), P3(a, y1), P3(b, y1), P3(c[1], y)]); face([P3(c[2], y), P3(b, y1), P3(a, y1), P3(c[3], y)])
    if ins: face([P3(c[1], y), P3(b, y1), P3(c[2], y)]); face([P3(c[3], y), P3(a, y1), P3(c[0], y)])
    else:
        for e0, e1, t in ((c[1], c[2], b), (c[3], c[0], a)): e = math.dist(e0, e1); k = len(M.v); M.v += [P3(e0, y), P3(t, y1), P3(e1, y)]; n = ((e1[1] - e0[1]) / e, 0, -(e1[0] - e0[0]) / e, flag); M.n += [n] * 3; M.uv += [(0, 0), (.5, .5), (1, 0)]; M.c += [(*col, ST['blank'])] * 3; M.i += [k, k + 1, k + 2]
    pts, t = tri(Polygon(c)); M.tris(pts, t, y, -1, (150, 146, 140), ST['concrete'], flag=flag); return True

def dome(M, cx, cz, R, y, rise, col, lay, flag=0, seg=40, rows=10):
    k = len(M.v)
    for j in range(rows + 1):
        f = j / rows * math.pi / 2
        for i in range(seg + 1): a = i / seg * 2 * math.pi; x, z = math.cos(a), math.sin(a); M.v.append((cx + x * R * math.cos(f), y + rise * math.sin(f), cz + z * R * math.cos(f))); n = np.array([x * math.cos(f) / R, math.sin(f) / rise, z * math.cos(f) / R]); n /= np.linalg.norm(n); M.n.append((*n, flag)); M.uv.append((i / seg * 10, j / rows * 3)); M.c.append((*col, lay))
    for j in range(rows):
        for i in range(seg): a = k + j * (seg + 1) + i; M.i += [a, a + seg + 1, a + seg + 2, a, a + seg + 2, a + 1]

_T = None                                                                          # yordamchi jarayonda relyef (build3d._init o'rnatadi)
def wall_rows(line, y, h, kind, seg=40):
    """to'qnashuv devorlari: [x, z, yarim uzunlik, burilish, y, balandlik, tur]"""
    out = []
    for l in shapely.get_parts(line):
        if l.geom_type != 'LineString': continue
        c = list(l.simplify(.12).coords)
        for a, b in zip(c, c[1:]):
            n = max(1, math.ceil(math.dist(a, b) / seg))
            for k in range(n):
                p = (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n); q = (a[0] + (b[0] - a[0]) * (k + 1) / n, a[1] + (b[1] - a[1]) * (k + 1) / n); L = math.dist(p, q)
                if L >= .08: out.append([round((p[0] + q[0]) / 2, 2), round((p[1] + q[1]) / 2, 2), round(L / 2, 2), round(math.atan2(q[1] - p[1], q[0] - p[0]), 4), round(y, 2), round(h, 2), kind])
    return out
def many(js): return [one(*j) for j in js]
def one(b_, g_, H_, s_, parts_, arch_, carve_):
    """bitta bino: boshqalariga bog'liq emas, shuning uchun alohida jarayonda"""
    T = _T; i = b_['id']; parts = {i: parts_}; arch = {i: arch_} if arch_ else {}; out = []; skip = ()
    for b, g, (h, l, src), s in [(b_, g_, H_, s_)]:
        t = b['tags']
        if i in LM: s.update(style=LM[i]['style'], col=tuple(LM[i]['col']), shop=False); l = LM[i].get('l', l)
        if t.get('building') == 'stadium' and i not in LM: l = max(2, round(h / 7))
        fl = 1 if src == 'est' else 0; M, D = Mesh(), Mesh(); ex = np.array([c for p in shapely.get_parts(g) if p.geom_type == 'Polygon' for c in p.exterior.coords]); y0 = float(T.H(ex[:, 0], ex[:, 1]).min()) + .12; rec = dict(id=i, src=b['src'], h=round(h, 2), l=l, hs=src, style=s['style'], name=t.get('name', ''), y=round(y0, 2), M=M, D=D, g=g, lm=i in skip); out.append(rec)
        if i in skip: continue
        def balcony(E, ch, L, n, inf):
            if L < 14 or inf['l'] < 3: return
            fh = (inf['y1'] - inf['y0']) / inf['l']; pat = 3 if rnd(i, 'b') > .5 else 2; s0 = 0
            for k in ch:
                a, b2 = E[k]; e = math.dist(a, b2); tt = ((b2[0] - a[0]) / e, (b2[1] - a[1]) / e); nn = (tt[1], -tt[0])
                for w in range(n):
                    c = (w + .5) / n * L - s0
                    if c < 1.6 or c > e - 1.6: continue
                    x, z = a[0] + tt[0] * c, a[1] + tt[1] * c
                    for f in range(1, inf['l']):
                        y = inf['y0'] + f * fh; r = rnd(i, f'{k}.{w}.{f}')
                        if w % pat == 1: bx(D, x + nn[0] * .5, z + nn[1] * .5, tt, y + .05, y + 1.1, 2.7, 1.0, tuple(int(v * (.9 if r > .5 else 1)) for v in inf['col']), ST['concrete'], 'nsewtb')
                        elif r < .16: bx(D, x + tt[0] * 1.25 + nn[0] * .18, z + tt[1] * 1.25 + nn[1] * .18, tt, y + .5, y + 1.05, .8, .34, (225, 226, 224), ST['metal'])
                s0 += e
        def solid(p, ya, yb, lv, sty, col, shop, bl=False, det=None, roof=True):
            for q in shapely.get_parts(p):
                if q.geom_type != 'Polygon' or q.area < .5: continue
                q = Polygon(q.exterior, [r for r in q.interiors if Polygon(r).area > .5]); flat = roof; shape = t.get('roof:shape')
                small = q.area < 330 and lv <= 2 and sty in ('house', 'brick', 'blank', 'public') and rnd(i, 'r') < .8
                if roof and (shape in ('gabled', 'hipped', 'pyramidal') or shape is None and small) and q.area > 24: flat = not pitched(M, q, yb, num(t, 'roof:height') or min(3.2, 1.2 + math.sqrt(q.area) * .1), color(t.get('roof:colour')) or [(168, 84, 62), (120, 126, 132), (150, 96, 74), (96, 116, 104)][int(rnd(i, 'k') * 4)], ST['tile'], 'gabled' if shape == 'gabled' else 'hipped', fl)
                par = flat and roof and q.area > 70 and sty != 'metal'; top = yb + (.8 if par else 0); walls(M, q, ya, yb, lv, sty, col, shop, fl, bl, seed=i, detail=det, info=dict(y0=ya, y1=yb, l=lv, col=col))
                if flat and roof:
                    cr = color(t.get('roof:colour')) or [(150, 146, 138), (120, 120, 122), (168, 160, 146)][int(rnd(i, 'f') * 3)]; pts, tr = tri(q); M.tris(pts, tr, yb + .02, 1, cr, ST['roof'], .2, fl)
                    if par:
                        inn = q.buffer(-.3, join_style='mitre'); w = diff(q, inn) if not inn.is_empty else None
                        if w is not None and not w.is_empty:
                            pts, tr = tri(w); M.tris(pts, tr, top, 1, tuple(int(v * .93) for v in col), ST['concrete'], flag=fl)
                            for R in rings(q):
                                for a, c2 in zip(R, R[1:]):
                                    e = math.dist(a, c2)
                                    if e > .02: M.quad([(a[0], yb, a[1]), (a[0], top, a[1]), (c2[0], top, c2[1]), (c2[0], yb, c2[1])], ((c2[1] - a[1]) / e, 0, -(c2[0] - a[0]) / e), [(0, 0), (0, .3), (e * .3, .3), (e * .3, 0)], tuple(int(v * .93) for v in col), ST['concrete'], fl)
                            for k2 in shapely.get_parts(inn):
                                if k2.geom_type == 'Polygon':
                                    for R in rings(k2):
                                        for c2, a in zip(R, R[1:]):
                                            e = math.dist(a, c2)
                                            if e > .02: M.quad([(a[0], yb, a[1]), (a[0], top, a[1]), (c2[0], top, c2[1]), (c2[0], yb, c2[1])], ((c2[1] - a[1]) / e, 0, -(c2[0] - a[0]) / e), [(0, 0), (0, .3), (e * .3, .3), (e * .3, 0)], tuple(int(v * .82) for v in col), ST['concrete'], fl)
                        if sty in ('stalin', 'public') and len(q.exterior.coords) < 80: ring_slab(M, Polygon(q.exterior), .55, yb - .15, .35, tuple(min(255, int(v * 1.06)) for v in col), ST['concrete'], fl); ring_slab(M, Polygon(q.exterior), .18, ya + (yb - ya) / lv * 1.05, .22, tuple(min(255, int(v * 1.06)) for v in col), ST['concrete'], fl)
                        # tomdagi narsalar: lift xonasi, konditsioner bloklari (taxminiy bezak)
                        rr = shapely.minimum_rotated_rectangle(q); c = list(rr.exterior.coords); a, c1 = (c[0], c[1]) if math.dist(c[0], c[1]) > math.dist(c[1], c[2]) else (c[1], c[2]); LL = math.dist(a, c1); tt = ((c1[0] - a[0]) / LL, (c1[1] - a[1]) / LL); o = rr.centroid
                        for m in range(max(1, int(LL / 24))):
                            x, z = o.x + tt[0] * (m - (max(1, int(LL / 24)) - 1) / 2) * 24, o.y + tt[1] * (m - (max(1, int(LL / 24)) - 1) / 2) * 24
                            if lv >= 4 and q.buffer(-3).contains(Point(x, z)): bx(D, x, z, tt, yb, yb + 2.5, 4.2, 3.2, tuple(int(v * .9) for v in col), ST['concrete'])
                            for u in range(3):
                                x2, z2 = x + (rnd(i, f'q{m}{u}') - .5) * 14, z + (rnd(i, f'w{m}{u}') - .5) * 8
                                if q.buffer(-2).contains(Point(x2, z2)) and lv >= 3: bx(D, x2, z2, tt, yb + .2, yb + 1.3, 1.5, 1.0, (196, 200, 202), ST['metal'])
        pp = [q for q in parts.get(i, [])]; cov = U([sf.mk(q['p']) for q in pp]) if pp else Polygon()
        det = balcony if s['style'] in ('panel', 'panjara', 'brick') and s['slab'] else None; body = g
        if pp:
            for q in pp:
                qt = q['tags']; ph, pl, mh, ml = num(qt, 'height'), num(qt, 'building:levels'), num(qt, 'min_height') or 0, num(qt, 'building:min_level'); mh = mh or (ml or 0) * 3; ph = ph or (pl * 3 + .6 if pl else h); pg = inter(sf.mk(q['p']), g.buffer(1.5))
                if ph <= mh: ph = mh + 3
                rs = qt.get('roof:shape'); col = color(qt.get('building:colour')) or s['col']; lv = max(1, round((ph - mh) / 3.3)); ps = 'glass' if lv >= 12 and s['style'] not in ('glass', 'glass2', 'modern', 'panjara', 'blank') else s['style']; thin = ph - mh < 2.2 or pg.area < 7
                if rs == 'dome' or rs == 'onion':
                    rh = num(qt, 'roof:height') or min(ph - mh, math.sqrt(pg.area / math.pi)); c = pg.centroid
                    if ph - mh - rh > .3: solid(pg, y0 + mh, y0 + ph - rh, max(1, round((ph - mh - rh) / 3.3)), s['style'], col, False, roof=False)
                    dome(M, c.x, c.y, math.sqrt(pg.area / math.pi), y0 + ph - rh, max(.5, rh), color(qt.get('roof:colour')) or (70, 130, 150), ST['tile'], fl)
                else: solid(pg, y0 + mh, y0 + ph, lv, ps, (150, 172, 190) if ps != s['style'] else col, s['shop'] and mh == 0, bl=thin)
                if mh > 0:
                    pts, tr = tri(pg); M.tris(pts, tr, y0 + mh, -1, (170, 168, 162), ST['concrete'], flag=fl)
                rec['h'] = max(rec['h'], round(ph, 2))
            body = diff(g, cov); rec['parts'] = len(pp)
            if body.area < .15 * g.area: body = None
        if body is not None and not body.is_empty:
            ar = U(arch[i]) if i in arch and t.get('building') not in ('roof', 'carport') else None      # ustunli soyabon ostidan yo'l o'tsa ham u ochiq qoladi
            if ar is not None and h > 5:
                ca = 4.4; lowp = diff(body, ar.buffer(.02)); solid(lowp, y0, y0 + ca, max(1, round(l * ca / h)), s['style'], s['col'], False, roof=False); solid(body, y0 + ca, y0 + h, max(1, l - round(l * ca / h)), s['style'], s['col'], False, det=None); pts, tr = tri(inter(body, ar.buffer(.05))); M.tris(pts, tr, y0 + ca, -1, (180, 176, 168), ST['concrete'], flag=fl); rec['arch'] = 1
            elif ar is not None:                                                  # past darvozaxona: ustida soyabon qoladi, ostidan mashina o'tadi
                solid(diff(body, ar.buffer(.02)), y0, y0 + max(h, 3.6), l, s['style'], s['col'], False, roof=False); solid(body, y0 + max(3.4, h - .4), y0 + max(3.9, h + .1), 1, s['style'], s['col'], False, bl=True); pts, tr = tri(body); M.tris(pts, tr, y0 + max(3.4, h - .4), -1, (180, 176, 168), ST['concrete'], flag=fl); rec['arch'] = 2
            elif t.get('building') in ('roof', 'carport'): solid(body, y0 + max(2.6, h - .5), y0 + max(3.1, h), 1, 'metal', s['col'], False, bl=True); pts, tr = tri(body); M.tris(pts, tr, y0 + max(2.6, h - .5), -1, (180, 180, 180), ST['metal'], flag=fl); rec['open'] = 1
            else:
                solid(body, y0, y0 + h, l, s['style'], s['col'], s['shop'], det=det)
                if t.get('roof:shape') in ('dome', 'onion') and not pp:             # manbada gumbaz: qavatlar (devor) ustida; ko'tarilishi teg bo'lmasa taxminiy
                    mic = shapely.maximum_inscribed_circle(body); R = mic.length; c = Point(mic.coords[0]); R = min(math.sqrt(body.area / math.pi) * .985, R * 1.02); rh = num(t, 'roof:height') or R * .36
                    dome(M, c.x, c.y, R, y0 + h, rh, color(t.get('roof:colour')) or (64, 140, 158), ST['tile'], fl); rec['h'] = round(h + rh, 2)
    rec = out[0]; rec['walls'] = []
    if not rec.get('open'):
        for p in shapely.get_parts(rec['g']):
            if p.geom_type == 'Polygon':
                for r in [p.exterior, *p.interiors]: ln = LineString(r.coords); rec['walls'] += wall_rows(diff(ln, shapely.union_all(carve_)) if carve_ else ln, rec['y'] - .5, rec['h'] + .5, 1)
    return rec

def make(S, ap, at, ex):
    """-> har bino: dict(id, main Mesh, detail Mesh, ma'lumot)"""
    H = heights(S); SY = styles(S, H); parts = collections.defaultdict(list); arch = collections.defaultdict(list)
    for q in sf.P['parts']:
        if q['of']: parts[q['of']].append(q)
    for k, g, _ in S.arch: arch[k].append(g)
    # manbada ustma-ust chizilgan binolar (poydevor + minora): pastrog'i 6 sm ichkariga — devorlar bir tekislikda miltillamasin
    ids = [b['id'] for b in sf.P['buildings']]; gg = [S.B[i] for i in ids]; bt = STRtree(gg); inset = set()
    for a, c in zip(*bt.query(gg, predicate='intersects')):
        if a < c and shapely.intersection(gg[a], gg[c]).area > .3 * min(gg[a].area, gg[c].area): inset.add(ids[a] if (H[ids[a]][0], gg[a].area) < (H[ids[c]][0], gg[c].area) else ids[c])
    js = []
    for b in sf.P['buildings']:
        i = b['id']; g = S.B[i]; g = g.buffer(-.06, join_style='mitre') if i in inset else g; js.append((dict(id=i, tags=b['tags'], src=b['src']), g, H[i], SY[i], parts.get(i, []), arch.get(i), [ap[k] for k in at.query(g, predicate='intersects')]))
    return itertools.chain.from_iterable(ex.map(many, [js[k:k + 120] for k in range(0, len(js), 120)]))
