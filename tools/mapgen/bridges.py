"""Ko'priklar: boshqa yo'l (yoki temir yo'l) ustidan o'tadigan joyda yo'l ko'tariladi.
Balandlik OSM da yo'q (ele/height tegi yo'q) — TAXMINIY: kesishuvda H, undan yo'l grafi bo'ylab G qiyalik bilan pasayadi. Ostidagi yo'l kesishuvda 0 da qoladi.
Graf bo'yicha masofa ishlatilgani uchun tutashgan yo'llar (rampa, qo'shilish) balandligi har doim bir xil chiqadi."""
import collections, heapq, math
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point
G3 = .075                                                                          # yonma-yon rampaga tenglashgandan keyingi qiyalik
H, HR, G, G2, STEP, SLAB, OPEN = 5.9, 6.9, .06, .12, 3.0, .9, 4.7     # avtoyo'l usti, temir yo'l usti, qiyalik, siqilgan joydagi qiyalik, qadam, plita qalinligi, ostidan o'tish mumkin bo'lgan balandlik
isT = lambda r: r['tags'].get('tunnel') in ('yes', 'covered')
def _dist(adj, src, lim):
    """src: [(tugun, boshlang'ich qiymat)] -> tugun: eng kichik qiymat (graf bo'ylab)"""
    d = {}; q = [(v, n) for n, v in src]; heapq.heapify(q)
    while q:
        v, n = heapq.heappop(q)
        if n in d or v > lim: continue
        d[n] = v
        for m, w in adj[n]:
            if m not in d: heapq.heappush(q, (v + w, m))
    return d
def build(nodes, edges, rails):
    """-> [dict(id, p, s, h, w, cov, lanes, oneway, main, path)], hisobot"""
    E = [e for e in edges if not isT(e['road'])]; L = [LineString(e['c']) for e in E]; t = STRtree(L); flat = set(); small = lambda r: r['cls'] in ('service', 'residential', 'living_street', 'unclassified', 'road'); isB = lambda e: bool(e['road']['tags'].get('bridge')) or e['road']['layer'] > 0; lev = lambda e: max(e['road']['layer'], 1 if e['road']['tags'].get('bridge') else -9); X = []      # kesishuv: yuqori bo'lak, joyi, talab, yarim eni, pastki bo'lak, joyi, yarim eni, pastkisi yerda qolsinmi
    for i, j in zip(*t.query(L, predicate='crosses')):
        a, b = E[i], E[j]
        if lev(a) <= max(0, lev(b)) or {a['a'], a['b']} & {b['a'], b['b']}: continue
        if small(a['road']) and small(b['road']) and LineString(a['road']['c']).length < 40: flat.add((a['id'], b['id'])); continue      # hovli/mahalla yo'lidagi qisqa ko'prik: balandligi noma'lum, yerda qoladi (ro'yxatda)
        for q in shapely.get_parts(L[i].intersection(L[j])):
            if q.geom_type == 'Point': X.append([i, L[i].project(q), H, b['road']['w'] / 2 + 2.5, j, L[j].project(q), a['road']['w'] / 2 + 2.5, True])
    rl = [LineString(q['c']) for q in rails if q['cls'] in ('rail', 'light_rail', 'narrow_gauge') and not q['tags'].get('tunnel') and not q['tags'].get('bridge') and len(q['c']) > 1]
    if rl:
        for i, k in zip(*STRtree(rl).query(L, predicate='crosses')):
            if lev(E[i]) > 0:
                for q in shapely.get_parts(L[i].intersection(rl[k])):
                    if q.geom_type == 'Point': X.append([i, L[i].project(q), HR, 4.0, None, 0, 0, False])
    adj = collections.defaultdict(list); by = collections.defaultdict(list)
    for i, (e, l) in enumerate(zip(E, L)): adj[e['a']].append((e['b'], l.length)); adj[e['b']].append((e['a'], l.length)); by[e['id']].append(i)
    # uzun estakada: ikki uchidagi rampadan boshqa hamma joyi ko'tarilgan (kesishuvlar orasida pasaymaydi)
    V = []; have = collections.defaultdict(list)
    for x in X: have[E[x[0]]['id']].append(x)
    for r, xs in have.items():
        es = by[r]; off = {}; c = 0
        for i in es: off[i] = c; c += L[i].length                                   # bo'laklar yo'l tartibida
        ps = [off[x[0]] + x[1] for x in xs]; lo_, hi_ = min(min(ps), H / G if c > 2 * H / G else 1e9), max(max(ps), c - H / G if c > 2 * H / G else -1e9); tp = max(x[2] for x in xs)
        for i in es:
            a_, b_ = max(lo_, off[i]), min(hi_, off[i] + L[i].length)
            if b_ > a_ and isB(E[i]): V += [[i, v - off[i], min(tp, H), 6.0] for v in np.arange(a_, b_ + .01, max(1, min(10, (b_ - a_) / max(1, math.ceil((b_ - a_) / 10)))))]
    LO = []                                                                       # yonma-yon rampadan baland bo'lmaslik sharti: [bo'lak, joyi, balandlik]
    def solve():
        up, lo = collections.defaultdict(list), collections.defaultdict(list); hm = max(x[2] for x in X)
        for x in X:
            up[x[0]].append((x[1], (hm - x[2]) / G, x[3]))
            if x[7]: lo[x[4]].append((x[5], 0, x[6]))
        cp = collections.defaultdict(list)
        for v in LO: cp[v[0]].append((v[1], v[2] / G3, 0))
        for v in V: up[v[0]].append((v[1], (hm - v[2]) / G, v[3]))
        seeds = lambda pts: [(n, o + max(0, (s if n == E[i]['a'] else L[i].length - s) - f)) for i, l in pts.items() for s, o, f in l for n in (E[i]['a'], E[i]['b'])]
        du, dz, dc = _dist(adj, seeds(up), hm / G), _dist(adj, seeds(lo), hm / G2), _dist(adj, seeds(cp), hm / G3)
        def at(i, s):
            e, S = E[i], L[i].length
            def fld(d, own):
                v = np.minimum(d.get(e['a'], 1e9) + s, d.get(e['b'], 1e9) + S - s)
                for q, o, f in own: v = np.minimum(v, o + np.maximum(0, np.abs(s - q) - f))
                return v
            return np.clip(np.minimum(np.minimum(hm - G * fld(du, up.get(i, [])), G2 * fld(dz, lo.get(i, []))), G3 * fld(dc, cp.get(i, []))), 0, None)
        return at, up, du
    for it in range(8):
        at, up, du = solve(); ch = False; low = [x for x in X if float(at(x[0], np.array([x[1]]))[0]) < x[2] - .3]
        if not low: break
        # siqilgan joy: yaqinidagi "yerda qolsin" sharti olib tashlanadi, uning ustidagi ko'prik esa shuncha balandroq ko'tariladi (uch qavatli chorraha)
        P_ = [L[x[0]].interpolate(x[1]) for x in low]
        for y in X:
            if y[7] and any(L[y[4]].interpolate(y[5]).distance(p) < H / G2 + 12 for p in P_) and y not in low: y[7] = False; ch = True
        at, up, du = solve()
        for y in X:
            if y[4] is not None and not y[7]:
                need = H + float(at(y[4], np.array([y[5]]))[0])
                if need > y[2] + .1: y[2] = need; ch = True
        if not ch: break
    # qo'shilish/ajralish joyi: ikki ko'tarilgan yo'l tasmasi yonma-yon ustma-ust tushsa, pastrog'i balandrog'iga tenglashadi (zina bo'lmasin)
    cross = {(x[0], x[4]) for x in X} | {(x[4], x[0]) for x in X}; same = []           # bir sathda (tugunsiz) kesishadigan juftlar: rampaga kirish yo'li boshqa ko'cha ustidan o'tib qolishi mumkin
    for i, j in zip(*t.query(L, predicate='crosses')):
        if i < j and (i, j) not in cross and not {E[i]['a'], E[i]['b']} & {E[j]['a'], E[j]['b']}: same += [(i, L[i].project(q), j, L[j].project(q)) for q in shapely.get_parts(L[i].intersection(L[j])) if q.geom_type == 'Point']
    gside = set()
    for it in range(8):
        at, up, du = solve(); EL = [i for i in range(len(E)) if (i in up or E[i]['a'] in du or E[i]['b'] in du)]; smp = {}
        for i in EL:
            s = np.linspace(0, L[i].length, max(2, int(L[i].length) + 1)); h = at(i, s)
            if h.max() > .3: smp[i] = (s, h, shapely.line_interpolate_point(L[i], s))
        ks = list(smp); tr = STRtree([L[i] for i in ks]); add = []; side = set()
        for j in ks: side |= {int(i) for i in t.query(L[j], predicate='dwithin', distance=14) if i not in smp and not small(E[i]['road'])}      # yerdagi asosiy yo'l/qo'shilish yo'li ko'tarilgani bilan ustma-ust tushgan
        gside |= side
        for i in ks + sorted(side):
            if i in smp: s, h, p = smp[i]
            else: s = np.linspace(0, L[i].length, max(2, int(L[i].length) + 1)); h = at(i, s); p = shapely.line_interpolate_point(L[i], s)
            for k in tr.query(L[i], predicate='dwithin', distance=14):
                j = ks[k]
                if j == i or (i, j) in cross: continue
                near = shapely.distance(p, L[j]) < (E[i]['road']['w'] + E[j]['road']['w']) / 2 + .3
                if not near.any(): continue
                hj = at(j, shapely.line_locate_point(L[j], p)); q = near & ((h > .3) if small(E[i]['road']) else (shapely.distance(p, L[j]) < (E[i]['road']['w'] + E[j]['road']['w']) / 2 - .6) | (h > .3)) & (hj > h + .12) & (hj < (1.3 if i in gside else h + 3.2));      # yerdagi yo'l faqat rampa boshida birga ko'tariladi
                add += [[i, float(s[m]), float(hj[m]), 0.0] for m in np.flatnonzero(q)]
        V += add; at, up, du = solve(); more = False                                   # pastki rampa ko'tarilgan bo'lsa, ustidagi ko'prik ham shuncha ko'tariladi
        for y in X:
            if y[4] is None: continue
            lh = float(at(y[4], np.array([y[5]]))[0])
            if lh > .3 and y[2] < H + lh - .05: y[2] = H + lh; y[7] = False; more = True
        for z in list(same):
            i, si, j, sj = z; hi, hj = float(at(i, np.array([si]))[0]), float(at(j, np.array([sj]))[0])
            if max(hi, hj) < .3: continue
            if hi < hj: i, si, j, sj, hi, hj = j, sj, i, si, hj, hi
            X.append([i, si, H + (hj if hj > .3 else 0), E[j]['road']['w'] / 2 + 2.5, j, sj, E[i]['road']['w'] / 2 + 2.5, hj <= .3]); cross |= {(i, j), (j, i)}; same.remove(z); more = True
        if not add and not more: break
    # shunda ham farq qolsa (ostidan yo'l o'tgani uchun ko'tarib bo'lmasa) — balandrog'i pasayadi
    for it in range(3):
        at, up, du = solve(); add = []
        for i in [i for i in range(len(E)) if (i in up or E[i]['a'] in du or E[i]['b'] in du)]:
            s = np.linspace(0, L[i].length, max(2, int(L[i].length) + 1)); h = at(i, s)
            if h.max() < .3: continue
            p = shapely.line_interpolate_point(L[i], s)
            for j in t.query(L[i], predicate='dwithin', distance=14):
                if j == i or (i, j) in cross or not (E[j]['a'] in du or E[j]['b'] in du): continue
                near = shapely.distance(p, L[j]) < (E[i]['road']['w'] + E[j]['road']['w']) / 2 - .6
                if near.any(): hj = at(j, shapely.line_locate_point(L[j], p)); add += [[i, float(s[m]), float(hj[m])] for m in np.flatnonzero(near & (hj > .3) & (h > hj + .12) & (h < hj + .9))]
        if not add: break
        LO += add
    for it in range(4):                                                           # oraliq muhimroq: kesishuv yaqinidagi pasaytirish sharti bekor qilinadi
        at, up, du = solve(); bad = [L[x[0]].interpolate(x[1]) for x in X if float(at(x[0], np.array([x[1]]))[0]) < x[2] - .2]
        if not bad or not LO: break
        LO = [v for v in LO if all(L[v[0]].interpolate(v[1]).distance(b) > 30 + 25 * it + (H - v[2]) / G3 * .5 for b in bad)]
    at, up, du = solve()
    out = []; tight = [[E[x[0]]['id'], round(float(at(x[0], np.array([x[1]]))[0]), 1), round(x[2], 1)] for x in X if float(at(x[0], np.array([x[1]]))[0]) - (0 if x[4] is None else float(at(x[4], np.array([x[5]]))[0])) < H - .5]
    for i, (e, l) in enumerate(zip(E, L)):
        if not (i in up or e['a'] in du or e['b'] in du): continue
        S = l.length; n = max(2, int(math.ceil(S / STEP))); s = np.unique(np.round(np.concatenate([np.linspace(0, S, n + 1), [l.project(Point(c)) for c in e['c'][1:-1]]]), 3)); s = s[np.concatenate([[True], np.diff(s) > .25])]; s[-1] = S; g1 = np.linspace(0, S, max(3, int(S)) + 1); y = at(i, g1); k = min(13, len(y) - 1)      # silliqlash (27 m oyna); toq aks ettirish uchlardagi balandlikni aniq saqlaydi
        yy = np.concatenate([2 * y[0] - y[k:0:-1], y, 2 * y[-1] - y[-2:-k - 2:-1]]); ker = np.hanning(2 * k + 3)[1:-1]; h = np.clip(np.interp(s, g1, np.convolve(yy, ker / ker.sum(), 'valid')), 0, None)
        if h.max() < .25: continue
        r = e['road']; out.append(dict(id=e['id'], a=e['a'], b=e['b'], p=shapely.get_coordinates(shapely.line_interpolate_point(l, s)), s=s, h=h, w=round(r['w'] + (1.3 if r['w'] < 7 else .8), 2), rw=r['w'], cov=h >= OPEN, lanes=r['lanes'], oneway=r['oneway'], main=r['cls'].split('_')[0] not in ('service', 'residential', 'living'), path=l, name=r['tags'].get('name', '')))
    return out, dict(kesishuv=sorted({(E[x[0]]['id'], 'temir yo\'l' if x[4] is None else E[x[4]]['id']) for x in X}), past_qolgan=tight, tekis_qoldirilgan=sorted(flat), eng_baland=round(max(x[2] for x in X), 1))
def strip(d, mask, half):
    g = []; k = 0; n = len(d['s']) - 1; seg = [mask[i] or mask[i + 1] for i in range(n)]
    while k < n:
        if not seg[k]: k += 1; continue
        j = k
        while j < n and seg[j]: j += 1
        g.append(LineString(d['p'][k:j + 1]).buffer(half, cap_style='flat', join_style='mitre')); k = j
    return shapely.union_all(g) if g else shapely.Polygon()
