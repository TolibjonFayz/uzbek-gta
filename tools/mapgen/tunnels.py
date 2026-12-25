"""Yer osti yo'llari: OSM tunnel=yes / layer<0 -> chuqurlik profili. Ustidan o'tgan yo'l va binolar ostida to'liq chuqurlik,
undan tashqarida qiya tushish (ochiq o'yma, tirgak devorli). Chuqurlik OSM da yo'q — taxminiy (est)."""
import collections, math
import numpy as np, shapely
from shapely import STRtree
from shapely.geometry import LineString, Point
STEP = 3.0
def build(P, bld, deg):
    R = P['roads']; isT = lambda r: r['tags'].get('tunnel') in ('yes', 'covered') or (r['layer'] < 0 and r['tags'].get('tunnel') != 'building_passage'); T = [r for r in R if isT(r)]; at = collections.defaultdict(list); atT = collections.defaultdict(list)
    for r in R:
        for n in (r['n'][0], r['n'][-1]): (atT if isT(r) else at)[n].append(r)
    mid = collections.Counter(n for r in R for n in r['n'][1:-1]); midT = collections.Counter(n for r in T for n in r['n'][1:-1]); used = set(); out = []
    surf = [r for r in R if not isT(r)]; SL = [LineString(r['c']) for r in surf]; st = STRtree(SL); bk = list(bld); bt = STRtree([bld[k] for k in bk])
    jn = {n for r in T for n in (r['n'][0], r['n'][-1]) if midT[n]}                 # boshqa tunnel o'rtasiga ulanadigan tugunlar: chuqurlik bir xil qolishi shart
    for r0 in T:
        if r0['id'] in used: continue
        ch = [(r0, False)]; used.add(r0['id'])                                       # tunnel yo'llari zanjiri
        for end in (1, 0):
            while True:
                r, rev = ch[-1] if end else ch[0]; n = r['n'][-1] if (end == 1) != rev else r['n'][0]; q = [x for x in atT[n] if x['id'] not in used]
                if len(q) != 1 or at[n] or mid[n]: break
                x = q[0]; used.add(x['id']); rv = (x['n'][0] != n) if end else (x['n'][-1] != n); ch.append((x, rv)) if end else ch.insert(0, (x, rv))
        c = []; w = max(r['w'] for r, _ in ch)
        for r, rev in ch: p = r['c'][::-1] if rev else r['c']; c += p if not c else p[1:]
        main = ch[0][0]['cls'].split('_')[0] not in ('service', 'residential'); D = 5.6 if main else 4.7; g = .06 if main else .12; a0 = 0.0; ends = []; ids = [r['id'] for r, _ in ch]; app = []
        def approach(n, lim):
            """tunnel og'zidan tashqaridagi yo'l: chorrahagacha yoki lim metr"""
            pts, L = [], 0; prev = set(ids)
            while L < lim:
                q = [x for x in at[n] if x['id'] not in prev]
                if len(q) != 1 or mid[n] or len(atT[n]) + len(at[n]) > 2: break
                x = q[0]; prev.add(x['id']); f = x['n'][0] == n; nn = x['n'] if f else x['n'][::-1]; cc = x['c'] if f else x['c'][::-1]
                if not pts: pts.append(cc[0])
                stop = False
                for k in range(1, len(cc)):
                    d = math.dist(cc[k - 1], cc[k]); m = min(1, (lim - L) / d) if d else 1; pts.append([cc[k - 1][0] + (cc[k][0] - cc[k - 1][0]) * m, cc[k - 1][1] + (cc[k][1] - cc[k - 1][1]) * m]); L += d * m
                    if L >= lim - 1e-6 or (k < len(cc) - 1 and (mid[nn[k]] > 1 or at[nn[k]] or atT[nn[k]])): stop = True; break
                app.append(x['id'])
                if stop: break
                n = nn[-1]
            return pts, L
        lim = D / g + 12; n0 = ch[0][0]['n'][-1 if ch[0][1] else 0]; n1 = ch[-1][0]['n'][0 if ch[-1][1] else -1]; dead0 = len(at[n0]) + len(atT[n0]) + mid[n0] == 1; dead1 = len(at[n1]) + len(atT[n1]) + mid[n1] == 1
        # uchi boshqa TUNNELga ulansa yuzaga chiqmaydi: chuqurligi o'sha tunnelniki bilan bir xil qoladi
        join = lambda n: not at[n] and (midT[n] > 0 or len(atT[n]) > 1); real = (dead0, dead1); dead0, dead1 = dead0 or join(n0), dead1 or join(n1)
        p0, L0 = ([], 0) if dead0 else approach(n0, lim); p1, L1 = ([], 0) if dead1 else approach(n1, lim); TL = LineString(c).length; path = LineString((p0[::-1][:-1] if len(p0) > 1 else []) + c + (p1[1:] if len(p1) > 1 else [])); S = path.length; t0, t1 = L0, L0 + TL
        iv = []
        for k in st.query(path, predicate='intersects'):
            if surf[k]['id'] in app: continue
            x = path.intersection(SL[k])                                          # qiya kesishsa ham butun yo'l eni qoplansin
            for q in shapely.get_parts(x):
                s = path.project(q.centroid)
                if not t0 + .5 < s < t1 - .5: continue
                z = path.intersection(SL[k].intersection(q.centroid.buffer(60)).buffer(surf[k]['w'] / 2 + w / 2 + 1.5)); ss = [path.project(Point(c_)) for c_ in shapely.get_coordinates(z)]
                if ss: iv.append((max(t0, min(ss)), min(t1, max(ss))))
        core = path.buffer(w / 2 + .6, cap_style='flat')                          # o'qi tunnel tasmasi ustidan (kesmasdan ham) o'tgan yo'l
        for k in st.query(core, predicate='intersects'):
            if surf[k]['id'] in app: continue
            for q in shapely.get_parts(SL[k].intersection(core)):
                if q.length < 1.5: continue
                ss = [path.project(Point(c_)) for c_ in shapely.get_coordinates(q)]
                if n0 in surf[k]['n'] and max(ss) < t0 + 9 or n1 in surf[k]['n'] and min(ss) > t1 - 9: continue      # og'zi shu ko'chaga chiqadi: bu ustidan o'tish emas
                a_, b_ = min(ss) - 4, max(ss) + 4
                if b_ > t0 + 2 and a_ < t1 - 2: iv.append((max(t0, a_), min(t1, b_)))
        for k in bt.query(path.buffer(w / 2), predicate='intersects'):
            x = path.intersection(bld[bk[k]].buffer(w / 2 + .5))
            if not x.is_empty:
                ss = [path.project(Point(q)) for q in shapely.get_coordinates(x)]
                if max(ss) > t0 + 1 and min(ss) < t1 - 1: iv.append((max(t0, min(ss)), min(t1, max(ss))))
        if iv: lo, hi = min(q[0] for q in iv), max(q[1] for q in iv)
        else: ins = min(TL * (.75 if dead0 != dead1 else .25), D / g + 6); lo, hi = t0 + ins, t1 - ins       # bir uchi berk: rampa uchun ko'proq joy
        # tashqarida to'liq rampa uchun joy bor: manbada tunnel deb belgilangan butun qism yopiq bo'ladi
        if L0 >= D / g: lo = min(lo, t0)
        if L1 >= D / g: hi = max(hi, t1)
        if dead0: lo = 0
        if dead1: hi = S
        # tushish katta ko'chaning qatnov qismidan CHIQQANDAN keyin boshlanadi
        others = shapely.union_all([SL[k].buffer(surf[k]['w'] / 2 + 1.2) for k in st.query(path.buffer(1)) if surf[k]['id'] not in app] or [Point(1e9, 1e9)]); clear = lambda f: next((v for v in np.arange(0, min(45, S / 3), 1.0) if not others.contains(path.interpolate(f(v)))), 0); b0, b1 = 0 if dead0 else clear(lambda v: v), 0 if dead1 else clear(lambda v: S - v)
        lo, hi = max(0 if dead0 else b0 + 3, lo), min(S if dead1 else S - b1 - 3, hi); g0 = max(g, D / max(4, lo - b0)) if not dead0 else g; g1 = max(g, D / max(4, S - b1 - hi)) if not dead1 else g
        if max(g0, g1) > .16 and not main and not (join(n0) or join(n1) or any(midT[n] for r, _ in ch for n in (r['n'][0], r['n'][-1])) or any(at_ in jn for r, _ in ch for at_ in r['n'])):      # joy tor: sayozroq (4.0 m) — qiyalik kamayadi
            D = 4.0; g0 = max(g, D / max(4, lo - b0)) if not dead0 else g; g1 = max(g, D / max(4, S - b1 - hi)) if not dead1 else g
        n = max(2, int(math.ceil(S / STEP))); s = np.linspace(0, S, n + 1); vs = [path.project(Point(c_)) for c_ in path.coords[1:-1]]; s = np.unique(np.round(np.concatenate([[v for v in s if v in (0, S) or all(abs(v - u) > .8 for u in vs)], vs]), 3));      # burilish nuqtalari saqlanadi: devor burchakni kesmasin
        u = np.linspace(0, S, max(8, int(S / .5)) + 1); d = np.minimum(D, np.maximum(0, D - np.where(u < lo, (lo - u) * g0, 0) - np.where(u > hi, (u - hi) * g1, 0)))      # silliqlash MASOFA bo'yicha (0.5 m teng qadam, 18 m oyna)
        run = min([9.0] + ([(lo - b0) / 3] if not dead0 else []) + ([(S - b1 - hi) / 3] if not dead1 else [])); kn = 2 * max(1, int(round(run / (u[1] - u[0])))) + 1;      # qisqa rampada kichik oyna: oxirida zina hosil bo'lmasin
        pad = np.pad(d, kn // 2 + 1, mode='edge'); sm = np.interp(s, u, np.convolve(pad, np.ones(kn) / kn, 'same')[kn // 2 + 1:-(kn // 2 + 1)]); e = np.minimum(np.minimum(np.maximum(0, s - b0) if not dead0 else 99, np.maximum(0, S - b1 - s) if not dead1 else 99), 9) / 9; d = np.clip(sm * np.minimum(1, e * 3), 0, D)
        cov = (d >= D * .92) & (s >= t0 - .1) & (s <= t1 + .1); pt = shapely.get_coordinates(shapely.line_interpolate_point(path, s)); out.append(dict(ids=ids, app=sorted(set(app)), w=w, D=D, p=pt, d=d, cov=cov, s=s, path=path, lanes=ch[0][0]['lanes'], oneway=ch[0][0]['oneway'], main=main, grade=round(float(max(g0 if not dead0 else 0, g1 if not dead1 else 0)) * 100, 1), t=(t0, t1), dead=real, name=ch[0][0]['tags'].get('name', '')))
    return out
def strip_poly(t, mask, half):
    """mask segmentlari bo'yicha tasma poligoni"""
    g = []; k = 0; n = len(t['s']) - 1; seg = [mask[i] or mask[i + 1] for i in range(n)]
    while k < n:
        if not seg[k]: k += 1; continue
        j = k
        while j < n and seg[j]: j += 1
        g.append(LineString(t['p'][k:j + 1]).buffer(half, cap_style='flat', join_style='mitre')); k = j
    return shapely.union_all(g) if g else shapely.Polygon()
