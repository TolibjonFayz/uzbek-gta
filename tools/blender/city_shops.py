# Do'konlar va stansiyalar: oshxona, choyxona, fastfud, market, benzin, servis; ichki jihozlar: stol, javon, kassa; maydoncha
#   bash tools/blender/cb.sh city_shops.py oshxona,choyxona fastfud,market benzin,servis stol,javon,kassa,maydoncha
# Do'konlar birlik o'lchamda (W x D), o'yinda sx/sz bilan cho'ziladi. Eshik markazda (x = 0), oldi +f.
import bpy, math, os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city, city_buildings as cb
from city import tube, join
from city_buildings import B, Fr, C, frames, yulduz, valma_tom

C.update({'ichki': '#ece3cf', 'glass': '#9fc4d8', 'lamp': '#fff1cf', 'Suvoq': '#efe6d2', 'Kafel': '#cdbf9f', 'Kafel2': '#d9d6cd', 'Oymakor': '#7a4a28', 'Oymakor2': '#9a6538',
          'Qozon': '#1c1d1f', 'Osh': '#d99a3a', 'Chinni': '#f4f4ef', 'Chinni2': '#2c5fa8', 'Xrom': '#c3c9ce', 'Rezina': '#191a1c', 'Metall': '#9aa3aa', 'Sandvich': '#dfe3e6',
          'YashilB': '#1b8a4a', 'QizilB': '#cf2f2b', 'SariqB': '#efb52a', 'KokB': '#1f6fb8', 'Asfalt': '#4b4e52', 'BetonPol': '#8d8f90', 'Non': '#d8a869', 'Salat': '#6fae3e', 'Pomidor': '#d0402f',
          'M1': '#d64541', 'M2': '#e8b23d', 'M3': '#3d8ec9', 'M4': '#50a85a', 'M5': '#e07b39', 'M6': '#f2f2f2', 'Rezpol': '#b5553c', 'Taxmon': '#c9a878', 'Taxmon2': '#8fc4c0', 'Qum': '#dcc58e', 'Karton': '#b98d5a'})
MODELS = {}


def model(fn):
    MODELS[fn.__name__] = fn
    return fn


def finish(b, name, extra=()):
    o = b.obj(name); ex = [e for e in extra if e is not None]
    for e in ex:
        ca = e.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        for d in ca.data: d.color = (1, 1, 1, 1)
    if ex: o = join([o] + ex, name); o['tint'] = 1
    return o


def M(n): return city.mat(n, C[n])


def ravoq(fr, u0, u1, v0, vs, vt, wall, fill, d=0.25, w=0.0, seg=6, top=None, rim=None, uch=None):
    """nayzali (milliy) ravoq: [u0..u1] teshik, vs — ravoq boshlanishi, vt — cho'qqi; top — ustidagi devor chegarasi"""
    top = vt if top is None else top; n = 2 if city.LOD else seg; m = (u0 + u1) / 2; h = (u1 - u0) / 2
    L = [(m - h * math.cos(math.radians(90 * i / n)) ** 0.86 if i < n else m, vs + (vt - vs) * (0.86 * math.sin(math.radians(90 * i / n)) + 0.14 * i / n)) for i in range(n + 1)]
    if uch is not None: L = [(m - h * math.cos(math.radians(90 * i / n)), vs + (vt - vs) * ((1 - uch) * math.sin(math.radians(90 * i / n)) + uch * (1 - math.cos(math.radians(90 * i / n))))) for i in range(n + 1)]   # o'tkir uchli (timuriy) ravoq
    P = L + [(2 * m - u, v) for u, v in reversed(L[:-1])]
    b, nn = fr.b, (*fr.n, 0)
    for (a, va), (c, vc) in zip(P, P[1:]):
        b.quad([fr.P(a, va, w), fr.P(c, vc, w), fr.P(c, top, w), fr.P(a, top, w)], wall, nn)
        if d and not city.LOD: b.quad([fr.P(a, va, w), fr.P(c, vc, w), fr.P(c, vc, w - d), fr.P(a, va, w - d)], wall, ((a + c) / 2 < m and fr.u[0] or -fr.u[0], (a + c) / 2 < m and fr.u[1] or -fr.u[1], -1), 0.85)
        if fill: b.quad([fr.P(a, v0, w - d), fr.P(c, v0, w - d), fr.P(c, vc, w - d), fr.P(a, va, w - d)], fill, nn)
        if rim and not city.LOD: fr.bar(a, va, c, vc, 0.10, w, w + 0.05, rim)
    if d and not city.LOD:
        for u, k in ((u0, 1), (u1, -1)): b.quad([fr.P(u, v0, w), fr.P(u, vs, w), fr.P(u, vs, w - d), fr.P(u, v0, w - d)], wall, (fr.u[0] * k, fr.u[1] * k, 0), 0.9)
    if rim and not city.LOD:
        for u in (u0, u1): fr.bar(u, v0, u, vs, 0.10, w, w + 0.05, rim)


def korpus(b, W, D, H, tash, ich, pol):
    """pol, orqa va yon devorlar (ichi alohida rangda); old tomoni ochiq"""
    x, f, t = W / 2, D / 2, 0.3; ich = 'ichki'                 # tunda iliq yorishadigan ichki yuzalar
    b.box(-x, x, -f, f, 0, 0.3, pol)
    for a, c, e, g, out, inn in ((-x, x, -f, -f + t, 'K', 'F'), (-x, -x + t, -f, f, 'L', 'R'), (x - t, x, -f, f, 'R', 'L')):
        b.box(a, c, e, g, 0.3, H, tash, 'BT' + inn)
        # ichki yuz
        if inn == 'F': b.quad([(a, g, 0.3), (c, g, 0.3), (c, g, H), (a, g, H)], ich, (0, 1, 0))
        else: xx = c if inn == 'R' else a; b.quad([(xx, e, 0.3), (xx, g, 0.3), (xx, g, H), (xx, e, H)], ich, (1 if inn == 'R' else -1, 0, 0))
    b.quad([(-x, -f, H), (x, -f, H), (x, f, H), (-x, f, H)], ich, (0, 0, -1), 0.95)


def ustun(b, x, f, z0, z1, r=0.13, m='Oymakor'):
    """o'ymakor yog'och ustun: kuzagi, tana, muqarnas bosh"""
    if city.LOD: b.box(x - r * 0.8, x + r * 0.8, f - r * 0.8, f + r * 0.8, z0, z1, m, 'TB'); return
    H = z1 - z0; P = [(0, 1.5), (0.05, 1.5), (0.06, 0.9), (0.12, 1.45), (0.20, 1.35), (0.27, 0.75), (0.30, 1.0), (0.84, 0.72), (0.88, 1.1), (0.92, 1.25), (1.0, 1.9)]
    for (a, ra), (c, rc) in zip(P, P[1:]): b.cyl(x, f, z0 + a * H, z0 + c * H, r * ra, m, 10, r * rc, False)


def tuvak(b, x, f, z=0.0, seed=1):
    b.cyl(x, f, z, z + 0.5, 0.22, 'Gisht', 10, 0.30); R = random.Random(seed)
    if city.LOD: b.box(x - 0.25, x + 0.25, f - 0.25, f + 0.25, z + 0.5, z + 1.1, 'Barg'); return
    for i in range(16):
        a = R.uniform(0, 6.28); r = R.uniform(0.15, 0.42); h = R.uniform(0.35, 0.75); c, s = math.cos(a), math.sin(a)
        b.quad([(x - s * 0.05, f + c * 0.05, z + 0.5), (x + c * r * 0.6 - s * 0.11, f + s * r * 0.6 + c * 0.11, z + 0.5 + h * 0.7), (x + c * r, f + s * r, z + 0.5 + h), (x + c * r * 0.6 + s * 0.11, f + s * r * 0.6 - c * 0.11, z + 0.5 + h * 0.7)], R.choice(['Barg', 'Barg2']), (c, s, 1), R.uniform(0.85, 1.15))


def fonar(fr, u, v, w=0.0):
    if city.LOD: return
    fr.box(u - 0.04, u + 0.04, v + 0.3, v + 0.36, w, w + 0.28, 'Qora', ''); fr.box(u - 0.09, u + 0.09, v - 0.05, v + 0.26, w + 0.14, w + 0.32, 'lamp', ''); fr.box(u - 0.12, u + 0.12, v + 0.26, v + 0.31, w + 0.11, w + 0.35, 'Qora', '')


def qozon(b, x, f, z=0.0, r=0.55, osh=True):
    b.cyl(x, f, z, z + 0.62, r + 0.18, 'Gisht', 14, r + 0.14); b.cyl(x, f, z + 0.62, z + 0.80, r, 'Qozon', 16, r + 0.08, False)
    b.cyl(x, f, z + 0.70, z + 0.74, r, 'Osh', 14, r * 0.97)
    if city.LOD: return
    b.box(x - 0.18, x + 0.18, f + r + 0.02, f + r + 0.19, z + 0.05, z + 0.36, 'Qora')
    R = random.Random(int(x * 10))
    for i in range(14): a, q = R.uniform(0, 6.28), R.uniform(0, r * 0.75); b.box(x + q * math.cos(a) - 0.045, x + q * math.cos(a) + 0.045, f + q * math.sin(a) - 0.03, f + q * math.sin(a) + 0.03, z + 0.73, z + 0.79, R.choice(['Pomidor', 'M2', 'Oymakor']))


def lampalar(b, xs, fs, z):
    for x in xs:
        for f in fs:
            if not city.LOD: b.box(x - 0.01, x + 0.01, f - 0.01, f + 0.01, z, z + 0.8, 'Qora', 'TB'); b.cyl(x, f, z - 0.16, z + 0.04, 0.24, 'Oltin', 10, 0.07)
            b.cyl(x, f, z - 0.20, z - 0.15, 0.17, 'lamp', 8, 0.17); b.quad([(x - 0.14, f - 0.14, z - 0.20), (x + 0.14, f - 0.14, z - 0.20), (x + 0.14, f + 0.14, z - 0.20), (x - 0.14, f + 0.14, z - 0.20)], 'lamp', (0, 0, -1))


def milliy_old(b, W, D, H, wall, rom, ochiq=1.35):
    """ravoqli old devor: ikki yonda 2 tadan ravoq-deraza, o'rtada eshik"""
    fr = frames(b, W / 2, D / 2)['F']; L = fr.L; c = L / 2
    side = (c - ochiq - 0.45 - 0.5) ; aw = (side - 0.45) / 2; ops = []
    for s in (0, 1):
        for i in range(2):
            a = 0.5 + i * (aw + 0.45); u0, u1 = (a, a + aw) if s == 0 else (L - a - aw, L - a); ops.append((u0, u1, 0.75, 2.35, 3.25))
    ops.append((c - ochiq, c + ochiq, 0.3, 2.5, 3.55)); ops.sort(); x = 0; top = H
    for u0, u1, v0, vs, vt in ops:
        fr.rect(x, u0, 0.3, top, 0, wall); fr.rect(u0, u1, 0.3, v0, 0, wall) if v0 > 0.31 else None
        ravoq(fr, u0, u1, v0, vs, vt, wall, 'glass', 0.22, 0, 6, top, rom)
        if not city.LOD:
            n = 2 if v0 > 0.31 else 4
            for i in range(1, n): u = u0 + (u1 - u0) * i / n; fr.box(u - 0.035, u + 0.035, v0, vt - abs(i / n - 0.5) * 1.2 - 0.05, -0.24, -0.16, rom, 'TB')
            fr.box(u0, u1, vs - 0.05, vs + 0.05, -0.24, -0.15, rom, '')
            if v0 > 0.31: fr.box(u0 - 0.08, u1 + 0.08, v0 - 0.09, v0, 0, 0.12, 'Oq', '')
        x = u1
    fr.rect(x, L, 0.3, top, 0, wall)
    fr.box(-0.02, L + 0.02, 0, 0.3, 0, 0.05, 'Sokol', 'B')
    if not city.LOD:
        for u in (c - 0.10, c + 0.10): fr.box(u - 0.02, u + 0.02, 1.1, 1.6, -0.18, -0.10, 'Oltin', '')
    return fr


@model
def oshxona():
    """milliy oshxona 14 x 11: g'isht, ravoqlar, yog'och ayvon, qozonlar"""
    W, D, H = 14.0, 11.0, 4.5; b = B(101); korpus(b, W, D, H, 'Gisht', 'Suvoq', 'Kafel'); fr = milliy_old(b, W, D, H, 'Gisht', 'Oymakor')
    F = frames(b, W / 2, D / 2)
    for k in 'LR':                                    # yon devorda taxmon ravoqlar
        g = F[k]
        for i in range(3): u = 1.0 + i * 3.2; (ravoq(g, u, u + 2.4, 0.8, 2.4, 3.4, 'Gisht', 'Taxmon', -0.02, 0.04, 6, 3.4, 'Oymakor'), yulduz(g, u + 1.2, 2.1, 0.72, 0.06, 'Oymakor2', 'Suvoq', 'Oymakor')) if not city.LOD else None
    for k, g in F.items():
        g.box(-0.25, g.L + 0.25, H, H + 0.16, 0, 0.28, 'Oymakor', ''); g.box(-0.1, g.L + 0.1, H + 0.16, H + 0.62, -0.2, 0.12, 'paint', ''); g.box(-0.14, g.L + 0.14, H + 0.62, H + 0.70, -0.25, 0.18, 'Oq', '')
        if not city.LOD:
            n = int(g.L / 0.5); [g.box((i + 0.5) * g.L / n - 0.07, (i + 0.5) * g.L / n + 0.07, H - 0.18, H, 0, 0.22, 'Oymakor2', 'T') for i in range(n)]
    b.quad([(-W / 2, -D / 2, H + 0.3), (W / 2, -D / 2, H + 0.3), (W / 2, D / 2, H + 0.3), (-W / 2, D / 2, H + 0.3)], 'Tom', (0, 0, 1))
    # ayvon
    y0, y1 = D / 2, D / 2 + 1.6
    b.quad([(-6.6, y0, 4.15), (6.6, y0, 4.15), (6.6, y1 + 0.2, 3.62), (-6.6, y1 + 0.2, 3.62)], 'Cherepitsa', (0, 1, 3)); b.quad([(-6.6, y0, 4.05), (6.6, y0, 4.05), (6.6, y1 + 0.2, 3.52), (-6.6, y1 + 0.2, 3.52)], 'Oymakor2', (0, -1, -3))
    if not city.LOD:
        for i in range(27): x = -6.6 + 13.2 * i / 26; b.quad([(x - 0.05, y0, 4.20), (x + 0.05, y0, 4.20), (x + 0.05, y1 + 0.2, 3.67), (x - 0.05, y1 + 0.2, 3.67)], 'Cherepitsa', (0, 1, 3), 1.15)
    b.box(-6.6, 6.6, y1 + 0.05, y1 + 0.2, 3.38, 3.62, 'Oymakor', '')
    b.box(-6.7, 6.7, y0, y1 + 0.25, 0, 0.12, 'Kafel')
    for x in (-6.2, -3.6, -1.7, 1.7, 3.6, 6.2): ustun(b, x, y1 + 0.02, 0.12, 3.4)
    fonar(fr, W / 2 - 1.75, 2.5); fonar(fr, W / 2 + 1.75, 2.5)
    qozon(b, -4.9, y0 + 0.9, 0.12); qozon(b, 4.9, y0 + 0.9, 0.12)
    tuvak(b, -2.6, y0 + 0.6, 0.12, 2); tuvak(b, 2.6, y0 + 0.6, 0.12, 3)
    # ichi: peshtaxta, qozonlar, idishlar
    b.box(-3.5, 3.5, -4.8, -3.8, 0.3, 1.35, 'Oymakor2'); b.box(-3.65, 3.65, -4.9, -3.7, 1.35, 1.43, 'Oq', '')
    lampalar(b, (-4, 0, 4), (-1.5, 2.2), 3.4)
    if not city.LOD:
        for i in range(5): qozon(b, -5.9 + i * 0.0, -4.4 + i * 1.7, 0.3, 0.42)
        fb = Fr(b, (W / 2 - 0.3, -D / 2 + 0.31), (-W / 2 + 0.3, -D / 2 + 0.31))
        if fb.n[1] < 0: fb = Fr(b, (-W / 2 + 0.3, -D / 2 + 0.31), (W / 2 - 0.3, -D / 2 + 0.31))
        for u in (1.5, 11.9): yulduz(fb, u, 2.7, 0.8, 0, 'Feruza', 'Oq', 'Oltin')
        for i in range(8): b.cyl(-3 + i * 0.85, -4.3, 1.43, 1.46 + 0.02 * (i % 3), 0.2, 'Chinni', 10, 0.24)
    return finish(b, 'oshxona')


@model
def choyxona():
    """choyxona 14 x 11: loy suvoq, feruza naqsh, keng ayvon, nishabli tom, samovar"""
    W, D, H = 14.0, 11.0, 4.3; b = B(103); korpus(b, W, D, H, 'paint', 'Suvoq', 'Kafel'); fr = milliy_old(b, W, D, H, 'paint', 'Feruza'); F = frames(b, W / 2, D / 2)
    for k, g in F.items():                            # girih tasmasi
        g.box(0, g.L, 3.72, 4.25, 0, 0.05, 'KokB' if False else 'Feruza', '')
        if not city.LOD:
            n = int(g.L / 0.62)
            for i in range(n): yulduz(g, (i + 0.5) * g.L / n, 3.985, 0.21, 0.05, 'Oq', 'Oltin', 'Feruza')
        if k in 'LR' and not city.LOD:
            for i in range(3): u = 1.0 + i * 3.2; ravoq(g, u, u + 2.4, 0.8, 2.3, 3.3, 'paint', 'Taxmon2', -0.02, 0.04, 6, 3.3, 'Feruza'); yulduz(g, u + 1.2, 2.0, 0.72, 0.06, 'Oq', 'Feruza', 'Oltin')
    valma_tom(b, -W / 2, W / 2, -D / 2, D / 2 - 0.35, H + 0.12, 1.9, 'Shifer', 0.5, 0.45)
    y0, y1 = D / 2, D / 2 + 1.7
    b.box(-7.0, 7.0, y0, y1 + 0.2, 0, 0.14, 'Kafel'); b.box(-7.0, 7.0, y0 - 0.3, y1 + 0.35, 3.62, 3.74, 'Oymakor2', ''); b.box(-7.0, 7.0, y1 - 0.05, y1 + 0.13, 3.34, 3.62, 'Oymakor', '')
    b.box(-7.05, 7.05, y0 - 0.3, y1 + 0.40, 3.74, 3.80, 'Shifer', '')
    if not city.LOD:
        for i in range(20): x = -6.8 + 13.6 * i / 19; b.box(x - 0.05, x + 0.05, y1 + 0.13, y1 + 0.36, 3.50, 3.62, 'Oymakor', '')
    for x in (-6.7, -4.2, -1.75, 1.75, 4.2, 6.7): ustun(b, x, y1 + 0.03, 0.14, 3.36, 0.15)
    fonar(fr, W / 2 - 1.75, 2.4); fonar(fr, W / 2 + 1.75, 2.4)
    for s in (-1, 1):                                 # ayvondagi so'rilar
        x = s * 4.6; b.box(x - 1.5, x + 1.5, y0 + 0.15, y0 + 1.35, 0.42, 0.52, 'Oymakor2', ''); b.box(x - 1.42, x + 1.42, y0 + 0.2, y0 + 1.3, 0.52, 0.60, 'QizilB')
        if city.LOD: continue
        for dx in (-1.4, 1.4):
            for f in (0.22, 1.28): b.box(x + dx - 0.05, x + dx + 0.05, y0 + f - 0.05, y0 + f + 0.05, 0.14, 0.42, 'Oymakor', 'TB')
        b.box(x - 1.5, x + 1.5, y0 + 0.10, y0 + 0.15, 0.52, 0.95, 'Oymakor', ''); b.box(x - 0.45, x + 0.45, y0 + 0.5, y0 + 1.0, 0.60, 0.82, 'Oymakor', '')
        b.cyl(x, y0 + 0.75, 0.82, 0.98, 0.09, 'Chinni2', 8, 0.05); [b.cyl(x + q, y0 + 0.62, 0.82, 0.87, 0.04, 'Chinni', 6, 0.06) for q in (-0.28, 0.28)]
        for q in (-1.05, 1.05): b.box(x + q - 0.28, x + q + 0.28, y0 + 0.35, y0 + 1.15, 0.60, 0.68, 'KokB' if q < 0 else 'SariqB')
    b.box(-3.5, 3.5, -4.8, -3.8, 0.3, 1.35, 'Oymakor2'); b.box(-3.65, 3.65, -4.9, -3.7, 1.35, 1.43, 'Oymakor', '')
    if not city.LOD:
        for x in (-2.4, 2.4): b.cyl(x, -4.3, 1.43, 1.55, 0.16, 'Oltin', 12, 0.12); b.cyl(x, -4.3, 1.55, 2.05, 0.13, 'Oltin', 12, 0.24); b.cyl(x, -4.3, 2.05, 2.15, 0.24, 'Oltin', 12, 0.12); b.cyl(x, -4.3, 2.15, 2.32, 0.07, 'Oltin', 8, 0.09)
        for i in range(6): b.cyl(-1.3 + i * 0.5, -4.3, 1.43, 1.60, 0.10, 'Chinni2' if i % 2 else 'Chinni', 8, 0.05)
    lampalar(b, (-4, 0, 4), (-1.5, 2.2), 3.3)
    return finish(b, 'choyxona')


def shisha_old(b, W, D, H, vt, rom='RomQ', step=1.7, eshik=1.5):
    """zamonaviy shisha old devor, o'rtada surma eshik"""
    fr = frames(b, W / 2, D / 2)['F']; L = fr.L; c = L / 2
    fr.rect(0.0, L, 0.3, vt, -0.08, 'glass')
    fr.rect(0, L, vt, H, 0, 'paint'); fr.box(0, L, 0, 0.3, 0, 0.04, 'Sokol', 'B'); fr.box(0, L, vt - 0.07, vt + 0.05, -0.14, 0.03, rom, '')
    n = max(1, int(round((c - eshik) / step))); us = [(c - eshik) * i / n for i in range(n + 1)]
    for u in us + [L - u for u in us]: u = min(max(u, 0.06), L - 0.06); fr.box(u - 0.05, u + 0.05, 0.3, vt, -0.14, 0.03, rom, 'TB')
    if not city.LOD:
        fr.box(c - 0.035, c + 0.035, 0.3, 2.75, -0.12, 0.02, rom, 'TB'); fr.box(c - eshik, c + eshik, 2.70, 2.80, -0.14, 0.05, rom, '')
        for u in (c - 0.16, c + 0.16): fr.box(u - 0.02, u + 0.02, 1.0, 1.7, 0, 0.07, 'Xrom', '')
        for u0, u1 in ((0, c - eshik), (c + eshik, L)): fr.box(u0, u1, 0.3, 0.42, -0.13, 0.02, rom, '')
    return fr


@model
def fastfud():
    """fastfud 14 x 11: shisha old, brend rangi, tomda ulkan lavash"""
    W, D, H = 14.0, 11.0, 4.5; b = B(105); R = b.R; korpus(b, W, D, H, 'Sandvich', 'Oq', 'Kafel2'); fr = shisha_old(b, W, D, H, 3.35); F = frames(b, W / 2, D / 2)
    for k, g in F.items():
        g.box(-0.12, g.L + 0.12, H - 0.75, H + 0.75, 0 if k != 'F' else 0.0, 0.14, 'paint', ''); g.box(-0.16, g.L + 0.16, H + 0.75, H + 0.85, -0.2, 0.2, 'Qora', '')
        if k != 'F':
            for i in range(3): g.box(g.L * 0.12 + i * 0.9, g.L * 0.12 + i * 0.9 + 0.45, 0, H - 0.75, 0, 0.03, 'paint', 'B') if not city.LOD or i == 1 else None
            if not city.LOD: [g.rect(0, g.L, 0.75 * i - 0.012, 0.75 * i + 0.012, 0.012, 'Metall') for i in range(1, 5)]
    fr.box(-0.1, W + 0.1, H - 0.84, H - 0.76, 0.02, 0.22, 'lamp', '')
    b.box(-W / 2 - 0.1, W / 2 + 0.1, D / 2, D / 2 + 1.3, 3.36, 3.52, 'Qora', '')
    b.quad([(-W / 2, -D / 2, H + 0.3), (W / 2, -D / 2, H + 0.3), (W / 2, D / 2, H + 0.3), (-W / 2, D / 2, H + 0.3)], 'Tom', (0, 0, 1))
    b.box(3.2, 5.6, -3.6, -1.4, H + 0.3, H + 1.5, 'Metall')
    # peshtaxta va menyu
    b.box(-3.5, 3.5, -4.8, -3.8, 0.3, 1.35, 'paint'); b.box(-3.6, 3.6, -4.9, -3.7, 1.35, 1.42, 'Qora', '')
    lampalar(b, (-4, 0, 4), (-1.8, 2.4), 3.5)
    if not city.LOD:
        for x in (-2.2, 0, 2.2): b.box(x - 0.2, x + 0.2, -4.4, -4.1, 1.42, 1.75, 'Qora')
        for x in (-5.6, 5.6): b.box(x - 0.45, x + 0.45, -5.1, -4.4, 0.3, 2.2, 'QizilB' if x < 0 else 'KokB'); b.quad([(x - 0.36, -4.39, 0.7), (x + 0.36, -4.39, 0.7), (x + 0.36, -4.39, 2.05), (x - 0.36, -4.39, 2.05)], 'lamp', (0, 1, 0))
        tuvak(b, -6.3, D / 2 + 0.7, 0, 5); tuvak(b, 6.3, D / 2 + 0.7, 0, 6)
    # ulkan lavash (qiya turgan o'rama): qog'oz, non, ichidagi masalliq
    ex = []; x0, f0, z0 = -4.6, 0.6, H + 0.3; dx, dz = 0.42, 1.0; P = lambda t: (x0 + dx * t, f0, z0 + dz * t)
    ex += [tube('qogoz', [P(0), P(0.05), P(1.2), P(1.35)], 0.50, M('paint'), 16, 0.62), tube('non', [P(1.3), P(2.0), P(2.5), P(2.6)], 0.56, M('Non'), 16, 0.60)]
    if not city.LOD:
        for i in range(15): a = R.uniform(0, 6.28); q = R.uniform(0, 0.42); c = P(2.62); ex.append(tube('ich', [(c[0] + q * math.cos(a), f0 + q * math.sin(a), c[2] - 0.10 - q * math.cos(a) * 0.4), (c[0] + q * math.cos(a) * 1.15 + 0.03, f0 + q * math.sin(a) * 1.15, c[2] + R.uniform(0.10, 0.28) - q * math.cos(a) * 0.4)], 0.12, M(R.choice(['Salat', 'Pomidor', 'Oymakor2', 'Salat', 'Oq'])), 6, 0.08))
        for t in (0.25, 0.65, 1.05): ex.append(tube('chiziq', [P(t), P(t + 0.16)], 0.515 + t * 0.09, M('Oq'), 16, 0.53 + t * 0.09))
    return finish(b, 'fastfud', ex)


@model
def market():
    """supermarket 22 x 15: katta brend tasmasi, kirish peshtoqi, aravachalar, tomda konditsionerlar"""
    W, D, H = 22.0, 15.0, 4.5; b = B(107); R = b.R; korpus(b, W, D, H, 'Sandvich', 'Oq', 'Kafel2'); fr = shisha_old(b, W, D, H, 3.3, 'RomQ', 2.2, 1.8); F = frames(b, W / 2, D / 2); c = W / 2
    for k, g in F.items():
        g.box(-0.15, g.L + 0.15, H - 0.95, H + 0.9, 0, 0.18, 'paint', ''); g.box(-0.2, g.L + 0.2, H + 0.9, H + 1.0, -0.25, 0.24, 'Oq', '')
        g.box(-0.16, g.L + 0.16, H - 1.12, H - 0.95, 0, 0.16, 'Oq', '')
        if k != 'F' and not city.LOD:
            for i in range(1, int(g.L / 1.1)): g.rect(i * 1.1 - 0.012, i * 1.1 + 0.012, 0.3, H - 1.1, 0.012, 'Metall')
        if k in 'LR':                                 # yon devordagi plakatlar
            for i, m in enumerate(('M4', 'M2', 'M5')):
                u = 1.6 + i * 4.3; g.box(u, u + 3.2, 0.9, 2.9, 0, 0.07, m, ''); g.rect(u + 0.25, u + 1.9, 2.2, 2.6, 0.08 if not city.LOD else 0.12, 'Oq')
                if not city.LOD: g.b.quad([g.P(u + 2.45 + 0.5 * math.cos(j * math.pi / 5), 1.6 + 0.5 * math.sin(j * math.pi / 5), 0.085) for j in range(10)], ('Pomidor', 'QizilB', 'Salat')[i], (*g.n, 0))
    b.quad([(-W / 2, -D / 2, H + 0.4), (W / 2, -D / 2, H + 0.4), (W / 2, D / 2, H + 0.4), (-W / 2, D / 2, H + 0.4)], 'Tom', (0, 0, 1))
    for x in (-6, 0, 6): b.box(x - 1.3, x + 1.3, -3.4, -1.0, H + 0.4, H + 1.7, 'Metall'); b.cyl(x, -2.2, H + 1.7, H + 1.85, 0.8, 'Kul', 14)
    # peshtoq
    b.box(-3.0, 3.0, D / 2, D / 2 + 1.9, 3.35, 3.65, 'paint', ''); b.box(-2.7, 2.7, D / 2 + 0.2, D / 2 + 1.7, 3.30, 3.35, 'lamp', '')
    for x in (-2.8, 2.8): b.box(x - 0.13, x + 0.13, D / 2 + 1.6, D / 2 + 1.86, 0, 3.35, 'Xrom', 'TB')
    b.box(-3.4, 3.4, D / 2, D / 2 + 2.1, 0, 0.12, 'Kafel2')
    # sovutgichlar, non va meva peshtaxtalari
    nx = 4 if city.LOD else 12
    for i in range(nx):
        w = (W - 1.4) / nx; x = -W / 2 + 0.7 + i * w; b.box(x, x + w - 0.04, -D / 2 + 0.3, -D / 2 + 1.1, 0.3, 2.5, 'Qora', 'BK'); b.quad([(x + 0.06, -D / 2 + 1.105, 0.5), (x + w - 0.1, -D / 2 + 1.105, 0.5), (x + w - 0.1, -D / 2 + 1.105, 2.3), (x + 0.06, -D / 2 + 1.105, 2.3)], 'win', (0, 1, 0), 1.3)
        if not city.LOD:
            for r in range(4):
                for j in range(6): u = x + 0.12 + j * (w - 0.3) / 6; b.quad([(u, -D / 2 + 1.12, 0.6 + r * 0.42), (u + 0.17, -D / 2 + 1.12, 0.6 + r * 0.42), (u + 0.17, -D / 2 + 1.12, 0.9 + r * 0.42), (u, -D / 2 + 1.12, 0.9 + r * 0.42)], R.choice(['M1', 'M2', 'M3', 'M4', 'M5', 'M6']), (0, 1, 0))
    if not city.LOD:
        for k in range(3):                            # meva qutilari
            for j in range(4):
                x, f = 7.2 + j * 0.85, 5.9 - k * 0.8; b.box(x - 0.38, x + 0.38, f - 0.34, f + 0.34, 0.3 + k * 0.22, 0.95 + k * 0.22, 'Karton')
                m = ['Pomidor', 'M5', 'Salat', 'M2'][(j + k) % 4]
                for q in range(9): b.box(x - 0.3 + (q % 3) * 0.21, x - 0.12 + (q % 3) * 0.21, f - 0.28 + (q // 3) * 0.2, f - 0.11 + (q // 3) * 0.2, 0.95 + k * 0.22, 1.08 + k * 0.22 + R.uniform(0, 0.05), m)
        for i in range(5):                            # aravachalar qatori
            x, f = -5.2 - i * 0.32, D / 2 + 0.75
            for z, e in ((0.35, 0.22), (0.95, 0.30)):
                b.box(x - 0.45, x + 0.45, f - e, f - e + 0.03, z, z + 0.03, 'Xrom', ''); b.box(x - 0.45, x + 0.45, f + e - 0.03, f + e, z, z + 0.03, 'Xrom', '')
            for q in range(7): a = x - 0.45 + q * 0.15; b.box(a - 0.008, a + 0.008, f - 0.29, f - 0.27, 0.35, 0.96, 'Xrom', 'TB'); b.box(a - 0.008, a + 0.008, f + 0.27, f + 0.29, 0.35, 0.96, 'Xrom', 'TB')
            b.box(x + 0.45, x + 0.62, f - 0.3, f + 0.3, 1.02, 1.07, 'QizilB', ''); [b.box(x + a - 0.05, x + a + 0.05, f + e - 0.02, f + e + 0.02, 0, 0.11, 'Rezina') for a in (-0.38, 0.38) for e in (-0.24, 0.24)]; b.box(x - 0.4, x + 0.4, f - 0.24, f + 0.24, 0.14, 0.18, 'Xrom', '')
    for f in (-4.5, -1.0, 2.5): b.box(-W * 0.42, W * 0.42, f - 0.09, f + 0.09, H - 0.30, H - 0.24, 'lamp', '')
    return finish(b, 'market')


@model
def benzin():
    """yoqilg'i shoxobchasi 22 x 16: soyabon (ustunlar ±7, ±4), 2 orolcha, do'kon, narx stelasi"""
    b = B(109); R = b.R
    b.quad([(-11, -8, 0.05), (11, -8, 0.05), (11, 8, 0.05), (-11, 8, 0.05)], 'Asfalt', (0, 0, 1))
    if not city.LOD:
        for x in (-6.9, 0, 6.9): b.quad([(x - 0.07, -3.4, 0.065), (x + 0.07, -3.4, 0.065), (x + 0.07, 7.6, 0.065), (x - 0.07, 7.6, 0.065)], 'SariqB', (0, 0, 1))
        for x0, x1, f0, f1 in ((-11, 11, -8, -7.8), (-11, -10.8, -8, 8), (10.8, 11, -8, 8)): b.box(x0, x1, f0, f1, 0, 0.16, 'Beton')
    # soyabon
    b.box(-9, 9, -5.5, 5.5, 4.95, 5.12, 'Oq', 'T'); cf = {k: v for k, v in frames(b, 9.0, 5.5).items()}
    for k, g in cf.items():
        g.box(-0.05, g.L + 0.05, 4.9, 5.75, -0.1, 0.08, 'Oq', ''); g.box(-0.08, g.L + 0.08, 4.9, 5.12, 0, 0.12, 'YashilB', ''); g.box(-0.08, g.L + 0.08, 5.17, 5.24, 0, 0.12, 'SariqB', '')
    b.quad([(-9, -5.5, 5.6), (9, -5.5, 5.6), (9, 5.5, 5.6), (-9, 5.5, 5.6)], 'Tom', (0, 0, 1))
    for x in (-6, -2, 2, 6):
        for f in (-2.8, 0, 2.8): b.box(x - 0.55, x + 0.55, f - 0.3, f + 0.3, 4.90, 4.95, 'lamp', 'T')
    for x in (-7, 7):
        for f in (-4, 4): b.box(x - 0.24, x + 0.24, f - 0.24, f + 0.24, 0, 4.95, 'Oq', 'TB'); b.box(x - 0.27, x + 0.27, f - 0.27, f + 0.27, 0, 1.0, 'YashilB', 'B')
    for x in (-3.5, 3.5):                             # orolcha va kolonka
        b.box(x - 0.75, x + 0.75, -2.2, 2.2, 0.05, 0.22, 'Beton'); b.box(x - 0.38, x + 0.38, -0.55, 0.55, 0.22, 1.95, 'Oq'); b.box(x - 0.42, x + 0.42, -0.6, 0.6, 1.95, 2.3, 'YashilB', ''); b.box(x - 0.42, x + 0.42, -0.6, 0.6, 0.22, 0.42, 'YashilB', 'B')
        if city.LOD: continue
        for s in (-1, 1):
            g = Fr(b, (x + s * 0.38, -s * 0.55), (x + s * 0.38, s * 0.55)); 
            if g.n[0] * s < 0: g = Fr(b, (x + s * 0.38, s * 0.55), (x + s * 0.38, -s * 0.55))
            g.box(0.15, 0.95, 1.35, 1.85, 0, 0.03, 'Qora', ''); g.rect(0.22, 0.88, 1.62, 1.78, 0.035, 'lamp'); g.rect(0.22, 0.88, 1.42, 1.54, 0.035, 'lamp', 0.8)
            for i, m in enumerate(('YashilB', 'SariqB', 'QizilB')): u = 0.25 + i * 0.3; g.box(u - 0.09, u + 0.09, 0.85, 1.22, 0, 0.10, 'Qora', ''); g.box(u - 0.05, u + 0.05, 1.0, 1.3, 0.10, 0.17, m, '')
        for f in (-1.9, 1.9): b.cyl(x, f, 0.22, 1.1, 0.07, 'SariqB', 8)
        b.box(x - 0.2, x + 0.2, 1.15, 1.45, 0.22, 0.95, 'QizilB')
    # do'kon 8 x 4 (kollayder shu)
    g = {k: Fr(b, (v.o[0], v.o[1] - 6), (v.o[0] + v.u[0] * v.L, v.o[1] - 6 + v.u[1] * v.L)) for k, v in frames(b, 4.0, 2.0).items()}
    for k, q in g.items():
        if k == 'F':
            q.rect(0, 8, 0, 0.35, 0, 'YashilB'); q.rect(0, 8, 2.7, 3.5, 0, 'Oq'); q.rect(0, 8, 0.35, 2.7, -0.06, 'win', 1.25)
            for u in (0.05, 1.6, 3.2, 4.8, 6.4, 7.95): q.box(u - 0.05, u + 0.05, 0.35, 2.7, -0.08, 0.03, 'RomQ', 'TB')
            if not city.LOD: q.box(3.95, 4.05, 0.1, 2.6, -0.05, 0.02, 'RomQ', ''); q.box(3.7, 3.76, 1.0, 1.6, 0, 0.07, 'Xrom', '')
        else: q.rect(0, q.L, 0, 3.5, 0, 'Oq'); q.box(0, q.L, 1.0, 1.35, 0, 0.03, 'YashilB', '')
        q.box(-0.15, q.L + 0.15, 3.5, 3.8, -0.1, 0.25, 'YashilB', '')
    b.quad([(-4, -8, 3.7), (4, -8, 3.7), (4, -4, 3.7), (-4, -4, 3.7)], 'Tom', (0, 0, 1))
    # narx stelasi
    b.box(8.9, 10.5, 6.4, 6.8, 0, 6.6, 'Oq'); b.box(8.85, 10.55, 6.35, 6.85, 5.4, 6.65, 'YashilB', '')
    for s, f in ((1, 6.85), (-1, 6.35)):
        for i, m in enumerate(('YashilB', 'SariqB', 'QizilB', 'KokB')):
            z = 4.5 - i * 0.95; y = f + s * (-0.03 if city.LOD else -0.04); b.quad([(9.05, y, z), (10.35, y, z), (10.35, y, z + 0.7), (9.05, y, z + 0.7)], 'Qora', (0, s, 0))
            if city.LOD: continue
            y += s * 0.02; b.quad([(9.1, y, z + 0.1), (9.4, y, z + 0.1), (9.4, y, z + 0.6), (9.1, y, z + 0.6)], m, (0, s, 0))
            for j in range(4): xx = 9.52 + j * 0.2 if s < 0 else 9.52 + j * 0.2; b.quad([(xx, y, z + 0.15), (xx + 0.13, y, z + 0.15), (xx + 0.13, y, z + 0.55), (xx, y, z + 0.55)], 'lamp', (0, s, 0))
    if not city.LOD:
        for f in (-6.6, -5.6): b.cyl(9.6, f, 0.05, 1.2, 0.35, 'Metall', 12)
        b.box(-10.2, -9.2, -6.6, -6.2, 0.05, 1.5, 'KokB'); tuvak(b, -4.8, -3.7, 0.05, 7); tuvak(b, 4.8, -3.7, 0.05, 8)
    return finish(b, 'benzin')


def shina(b, x, f, z, r=0.33, n=1, ex=None):
    for i in range(n):
        z0 = z + i * 0.23; b.cyl(x, f, z0, z0 + 0.03, r * 0.92, 'Rezina', 14, r, False); b.cyl(x, f, z0 + 0.03, z0 + 0.19, r, 'Rezina', 14, r, False); b.cyl(x, f, z0 + 0.19, z0 + 0.22, r, 'Rezina', 14, r * 0.92)
    b.cyl(x, f, z + n * 0.23 - 0.02, z + n * 0.23, r * 0.55, 'Metall', 10)


@model
def servis():
    """avtoservis: devorlar x ±6, orqa -5; oldi ochiq (mashina kiradi). Tom balandligi 5"""
    b = B(111); R = b.R
    b.quad([(-8, -7, 0.05), (8, -7, 0.05), (8, 7, 0.05), (-8, 7, 0.05)], 'Asfalt', (0, 0, 1)); b.quad([(-5.5, -4.5, 0.06), (5.5, -4.5, 0.06), (5.5, 4.5, 0.06), (-5.5, 4.5, 0.06)], 'BetonPol', (0, 0, 1))
    b.box(-6.5, 6.5, -5.5, -4.5, 0, 5.0, 'Sandvich', 'BTF'); b.quad([(-5.5, -4.5, 0), (5.5, -4.5, 0), (5.5, -4.5, 5), (-5.5, -4.5, 5)], 'Oq', (0, 1, 0))
    for s in (-1, 1):
        x0, x1 = (5.5, 6.5) if s > 0 else (-6.5, -5.5); b.box(x0, x1, -5.5, 4.5, 0, 5.0, 'Sandvich', 'BT' + ('L' if s > 0 else 'R')); xx = 5.5 * s; b.quad([(xx, -4.5, 0), (xx, 4.5, 0), (xx, 4.5, 5), (xx, -4.5, 5)], 'Oq', (-s, 0, 0))
        b.quad([(xx - 0.01 * s, -4.5, 0), (xx - 0.01 * s, 4.5, 0), (xx - 0.01 * s, 4.5, 1.2), (xx - 0.01 * s, -4.5, 1.2)] if not city.LOD else [(xx - 0.05 * s, -4.5, 0), (xx - 0.05 * s, 4.5, 0), (xx - 0.05 * s, 4.5, 1.2), (xx - 0.05 * s, -4.5, 1.2)], 'KokB', (-s, 0, 0))
        # sariq-qora ogohlantirish ustuni
        for i in range(10): b.box(x0 - 0.03, x1 + 0.03, 4.5, 4.56, i * 0.3, i * 0.3 + 0.3, 'SariqB' if i % 2 else 'Qora', 'BT') if not city.LOD or i < 1 else None
        if city.LOD: b.box(x0 - 0.03, x1 + 0.03, 4.5, 4.56, 0, 3.0, 'SariqB', 'B')
    b.box(-6.8, 6.8, -5.8, 5.0, 5.0, 5.35, 'Kul', ''); b.box(-6.53, 6.53, 4.25, 4.58, 4.1, 5.0, 'SariqB', 'T'); b.box(-6.85, 6.85, 4.9, 5.1, 4.95, 5.55, 'SariqB', '')
    b.box(-5.5, 5.5, 4.0, 4.25, 4.35, 4.75, 'Metall', '')      # yig'ilgan jalyuzi
    for x in (-3, 3): b.box(x - 0.12, x + 0.12, -3.6, 3.2, 4.72, 4.80, 'lamp', '')
    # ikki ustunli ko'targich
    for s in (-1, 1): b.box(s * 2.1 - 0.16, s * 2.1 + 0.16, -2.95, -2.6, 0.06, 3.5, 'KokB'); b.box(min(s * 0.7, s * 2.0), max(s * 0.7, s * 2.0), -2.85, -2.7, 0.35, 0.45, 'SariqB', '')
    b.box(-2.1, 2.1, -2.85, -2.7, 3.35, 3.5, 'KokB', '')
    # dastgoh, asbob taxtasi, shinalar
    b.box(-5.2, -1.6, -4.45, -3.75, 0.85, 0.95, 'Oymakor2', ''); b.box(1.4, 5.2, -4.45, -3.95, 0.06, 2.3, 'QizilB')
    if not city.LOD:
        for x in (-5.1, -3.4, -1.7): b.box(x - 0.05, x + 0.05, -4.4, -3.8, 0.06, 0.85, 'Metall', 'TB')
        b.box(-5.2, -1.6, -4.49, -4.46, 1.2, 2.5, 'Karton', '')
        for i in range(14): x = -5.0 + i * 0.24; h = R.uniform(0.3, 0.8); b.box(x - 0.03, x + 0.03, -4.45, -4.42, 2.35 - h, 2.35, R.choice(['Metall', 'Qora', 'QizilB', 'SariqB']), ''); b.box(x - 0.06, x + 0.06, -4.45, -4.41, 2.3 - h, 2.42 - h, 'Metall', '')
        for i in range(4):
            z = 0.25 + i * 0.5; b.box(1.5, 5.1, -3.95, -3.93, z, z + 0.42, 'Kul', ''); b.box(2.9, 3.7, -3.93, -3.89, z + 0.3, z + 0.34, 'Xrom', '')
        for x in (-4.6, -3.9): b.box(x - 0.2, x + 0.2, -4.3, -4.0, 0.95, 1.2, R.choice(['QizilB', 'KokB']))
        for z in (0.5, 1.4, 2.3): b.box(5.0, 5.48, -2.6, 1.8, z, z + 0.05, 'Metall', '')
        for z in (0.55, 1.45, 2.35):
            for i in range(9): f = -2.4 + i * 0.48; b.cyl(5.24, f, z, z + 0.24, 0.23, 'Rezina', 10) if R.random() < 0.8 else None
        b.cyl(-4.9, 3.0, 0.06, 0.95, 0.28, 'QizilB', 12); b.cyl(-4.9, 2.2, 0.06, 0.95, 0.28, 'KokB', 12)
        fb = frames(b, 6.5, 5.5)['K']; [fb.rect(i * 0.9 - 0.012, i * 0.9 + 0.012, 0, 5, 0.012, 'Metall') for i in range(1, 14)]
        b.box(3.0, 5.4, -2.0, -0.2, 5.35, 6.0, 'Metall')
    shina(b, 7.2, 3.6, 0.05, 0.34, 4); shina(b, 7.2, 2.7, 0.05, 0.34, 3); shina(b, -7.2, 3.6, 0.05, 0.34, 3)
    return finish(b, 'servis')


# ------------------------------------------------------------------ ichki jihozlar
@model
def stol():
    """stol va ikki stul (x = ±1.15), ustida choynak-piyola va osh"""
    b = B(113); b.cyl(0, 0, 0.96, 1.04, 0.75, 'Oymakor2', 18); b.cyl(0, 0, 1.04, 1.045, 0.70, 'Oq', 18); b.cyl(0, 0, 0.34, 0.96, 0.07, 'Qora', 10); b.cyl(0, 0, 0.30, 0.36, 0.36, 'Qora', 14, 0.10)
    for s in (-1, 1):
        x = s * 1.15; b.box(x - 0.23, x + 0.23, -0.23, 0.23, 0.72, 0.78, 'QizilB', ''); b.box(x + s * 0.19 - 0.02, x + s * 0.19 + 0.02, -0.22, 0.22, 0.90, 1.32, 'Oymakor', '')
        for dx in (-0.2, 0.2):
            for f in (-0.2, 0.2): b.box(x + dx - 0.02, x + dx + 0.02, f - 0.02, f + 0.02, 0.30, 0.72 if dx * s < 0 else 1.3, 'Oymakor', 'B')
        b.cyl(s * 0.38, 0, 1.045, 1.07, 0.14, 'Chinni', 14, 0.21); b.cyl(s * 0.38, 0, 1.068, 1.12, 0.15, 'Osh', 10, 0.05); b.box(s * 0.38 - 0.03, s * 0.38 + 0.03, -0.03, 0.03, 1.10, 1.15, 'Pomidor')
        b.cyl(s * 0.12, 0.38 * s, 1.045, 1.10, 0.035, 'Chinni', 8, 0.055)
    b.cyl(0, -0.28, 1.045, 1.12, 0.07, 'Chinni2', 10, 0.095); b.cyl(0, -0.28, 1.12, 1.20, 0.095, 'Chinni2', 10, 0.04); b.cyl(0, -0.28, 1.20, 1.23, 0.02, 'Oltin', 6)
    b.cyl(0, 0.30, 1.045, 1.075, 0.13, 'Non', 12, 0.14); b.cyl(0, 0.30, 1.075, 1.08, 0.07, 'Oymakor2', 8)
    return finish(b, 'stol')


@model
def javon():
    """supermarket javoni 1.2 x 8 m (f bo'ylab), ikki tomoni mahsulot"""
    b = B(115); R = b.R; b.box(-0.6, 0.6, -4, 4, 0.30, 0.45, 'Kul'); b.box(-0.03, 0.03, -4, 4, 0.45, 2.1, 'Oq'); b.box(-0.6, 0.6, -4.03, -4, 0.45, 2.15, 'QizilB', ''); b.box(-0.6, 0.6, 4, 4.03, 0.45, 2.15, 'QizilB', '')
    for z in (0.45, 0.88, 1.31, 1.74):
        b.box(-0.55, 0.55, -4, 4, z, z + 0.03, 'Oq', ''); 
        for s in (-1, 1):
            f = -3.95
            while f < 3.8:
                k = R.randint(2, 5); w = R.uniform(0.13, 0.24); h = R.uniform(0.20, 0.36); m = R.choice(['M1', 'M2', 'M3', 'M4', 'M5', 'M6', 'Karton'])
                if f + k * w > 3.95: break
                b.box(min(s * 0.12, s * 0.50), max(s * 0.12, s * 0.50), f, f + k * w - 0.03, z + 0.03, z + 0.03 + h, m)
                b.quad([(s * 0.505, f + 0.03, z + 0.03 + h * 0.3), (s * 0.505, f + k * w - 0.06, z + 0.03 + h * 0.3), (s * 0.505, f + k * w - 0.06, z + 0.03 + h * 0.62), (s * 0.505, f + 0.03, z + 0.03 + h * 0.62)], 'Oq', (s, 0, 0)); f += k * w + 0.02
            b.quad([(s * 0.555, -4, z), (s * 0.555, 4, z), (s * 0.555, 4, z + 0.05), (s * 0.555, -4, z + 0.05)], 'SariqB', (s, 0, 0))
    return finish(b, 'javon')


@model
def kassa():
    b = B(117); b.box(-1.1, 1.1, -0.5, 0.5, 0.3, 1.1, 'YashilB'); b.box(-1.15, 1.15, -0.55, 0.55, 1.1, 1.16, 'Oq', ''); b.box(-0.2, 1.0, -0.32, 0.32, 1.16, 1.18, 'Rezina', ''); b.box(-0.85, -0.45, -0.2, 0.2, 1.16, 1.42, 'Qora'); b.box(-0.80, -0.76, -0.22, 0.22, 1.42, 1.78, 'Qora', '')
    b.quad([(-0.755, -0.18, 1.46), (-0.755, 0.18, 1.46), (-0.755, 0.18, 1.74), (-0.755, -0.18, 1.74)], 'lamp', (1, 0, 0)); b.cyl(-1.0, 0.4, 1.16, 2.4, 0.025, 'Xrom', 6); b.box(-1.2, -0.8, 0.36, 0.44, 2.4, 2.7, 'lamp', '')
    for i, m in enumerate(('M1', 'M2', 'M3', 'M4')): b.box(0.0 + i * 0.24, 0.15 + i * 0.24, -0.1, 0.1, 1.18, 1.36 + 0.05 * (i % 2), m)
    return finish(b, 'kassa')


@model
def maydoncha():
    """bolalar maydonchasi 12 x 9: gorka, arg'imchoq, qumdon, tirmashgich, skameyka"""
    b = B(119); R = b.R; ex = []
    b.box(-6, 6, -4.5, 4.5, 0, 0.08, 'Rezpol'); b.box(-5.6, -0.4, -4.1, -0.4, 0.08, 0.10, 'YashilB') if not city.LOD else None
    for x0, x1, f0, f1 in ((-6.1, 6.1, -4.6, -4.45), (-6.1, 6.1, 4.45, 4.6), (-6.1, -5.95, -4.5, 4.5), (5.95, 6.1, -4.5, 4.5)): b.box(x0, x1, f0, f1, 0, 0.16, 'Beton')
    # minora + gorka
    for x in (-4.6, -3.2):
        for f in (-3.4, -2.0): b.box(x - 0.06, x + 0.06, f - 0.06, f + 0.06, 0.08, 3.0, 'SariqB', 'TB')
    b.box(-4.7, -3.1, -3.5, -1.9, 1.45, 1.55, 'Oymakor2', ''); valma_tom(b, -4.6, -3.2, -3.4, -2.0, 3.0, 0.8, 'QizilB', 0.25, 0.4)
    b.box(-4.65, -4.60, -3.4, -2.0, 1.55, 2.3, 'KokB', ''); b.box(-4.6, -3.2, -3.45, -3.40, 1.55, 2.3, 'KokB', '')
    P = [(-3.1, 1.55), (-2.6, 1.45), (-1.2, 0.55), (-0.5, 0.32), (0.0, 0.30)]
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        b.quad([(x0, -3.0, z0), (x1, -3.0, z1), (x1, -2.4, z1), (x0, -2.4, z0)], 'KokB', (0, 0, 1)); b.quad([(x0, -3.0, z0 - 0.04), (x1, -3.0, z1 - 0.04), (x1, -2.4, z1 - 0.04), (x0, -2.4, z0 - 0.04)], 'KokB', (0, 0, -1))
        for f, n in ((-3.0, -1), (-2.4, 1)):
            for m in (n, -n): b.quad([(x0, f + 0.01 * m, z0 - 0.04), (x1, f + 0.01 * m, z1 - 0.04), (x1, f + 0.01 * m, z1 + 0.2), (x0, f + 0.01 * m, z0 + 0.2)], 'QizilB', (0, m, 0))
    if not city.LOD:
        for i in range(5): z = 0.35 + i * 0.27; b.box(-4.4, -3.4, -1.95 + (4 - i) * 0.12, -1.90 + (4 - i) * 0.12, z, z + 0.05, 'SariqB', '')
        for x in (-4.4, -3.4): ex.append(tube('narvon', [(x, -1.4, 0.1), (x, -1.92, 1.5), (x, -1.95, 2.2)], 0.03, M('SariqB'), 6))
    # arg'imchoq
    for x in (1.2, 5.0): ex += [tube('oyoq', [(x, -3.7, 0.08), (x, -2.7, 2.6)], 0.05, M('QizilB'), 8), tube('oyoq', [(x, -1.7, 0.08), (x, -2.7, 2.6)], 0.05, M('QizilB'), 8)]
    ex.append(tube('ustki', [(1.1, -2.7, 2.6), (3.1, -2.7, 2.6), (5.1, -2.7, 2.6)], 0.055, M('KokB'), 8))
    for c, a in ((2.2, 0.0), (4.0, 0.45)):
        b.box(c - 0.28, c + 0.28, -2.85 + a, -2.55 + a, 0.6 + a * 0.15, 0.65 + a * 0.15, 'SariqB', '')
        if not city.LOD: [ex.append(tube('zanjir', [(c + s, -2.7, 2.6), (c + s, -2.7 + a, 0.64 + a * 0.15)], 0.012, M('Metall'), 4)) for s in (-0.25, 0.25)]
    # qumdon
    b.box(-5.0, -2.0, 1.0, 3.8, 0.08, 0.32, 'Oymakor2'); b.quad([(-4.85, 1.15, 0.325), (-2.15, 1.15, 0.325), (-2.15, 3.65, 0.325), (-4.85, 3.65, 0.325)] if not city.LOD else [(-4.85, 1.15, 0.36), (-2.15, 1.15, 0.36), (-2.15, 3.65, 0.36), (-4.85, 3.65, 0.36)], 'Qum', (0, 0, 1))
    if not city.LOD: b.cyl(-3.9, 2.6, 0.32, 0.62, 0.38, 'Qum', 10, 0.05); b.cyl(-2.9, 1.9, 0.32, 0.52, 0.09, 'QizilB', 8, 0.12)
    # tirmashgich (yarim halqalar)
    for i, m in enumerate(('YashilB', 'SariqB', 'QizilB', 'KokB')):
        ex.append(tube('halqa', [(1.6 + i * 0.75, 2.4 + 1.25 * math.cos(math.radians(a)), 0.08 + 1.75 * math.sin(math.radians(a))) for a in range(0, 181, 20)], 0.04, M(m), 6))
    if not city.LOD: [ex.append(tube('kondalang', [(1.6, 2.4 + 1.25 * math.cos(math.radians(a)), 0.08 + 1.75 * math.sin(math.radians(a))), (3.85, 2.4 + 1.25 * math.cos(math.radians(a)), 0.08 + 1.75 * math.sin(math.radians(a)))], 0.028, M('Metall'), 6)) for a in (40, 65, 90, 115, 140)]
    b.box(-0.9, 0.9, 3.75, 4.15, 0.45, 0.52, 'Oymakor2', ''); [b.box(x - 0.05, x + 0.05, 3.78, 4.12, 0.08, 0.45, 'Qora', 'TB') for x in (-0.7, 0.7)]
    return finish(b, 'maydoncha', ex)


if __name__ == '__main__':
    city.run(MODELS, (), {'stol', 'javon', 'kassa'})
