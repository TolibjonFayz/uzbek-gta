# Yirik inshootlar: humo, bunyodkor, olimp, muzsaroy, magic, charx, charxoyoq, megaplanet, vokzal, perron, afrobosh, afrovagon,
#                   aeroport, aerominora, samolyot, istiqlol, sportmaydon, hovuz
#   bash tools/blender/cb.sh city_yirik.py humo,megaplanet bunyodkor olimp,muzsaroy magic,charx,charxoyoq vokzal,perron ...
import bpy, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city, city_markaz, city_eski
from city import tube, link, activate
from city_buildings import B, Fr, C, frames, yulduz, outline
from city_shops import finish, M
from city_eski import aylana, ravoq, koshin, gumbaz, egri
from city_markaz import yozuv, haykal, ell, q

C.update({'Metal1': '#aab0b4', 'Metal2': '#969da2', 'HumoK': '#1d4f9c', 'HumoK2': '#2f86c8', 'Maysa1': '#4a8a3c', 'Maysa2': '#3f7a34', 'Chiziq': '#eef0ea', 'Orin1': '#2f8a4c', 'Orin2': '#e6e8e4', 'Orin3': '#d8a52c', 'Orin4': '#b93a30', 'Orin5': '#2f62a8', 'Yugurish': '#b4553c', 'Membran': '#eeeeea', 'Muz1': '#a9d3e4', 'Muz2': '#86bcd4', 'Muz3': '#d6ecf3',
          'Qalqon': '#d9c6a6', 'Qalqon2': '#c4ad89', 'QalaK': '#5f8aa4', 'KonusK': '#2f5f9e', 'Pushti': '#c86f92', 'MegaK': '#27507c', 'MegaT': '#e07b1a', 'Afro': '#eef1f3', 'AfroY': '#1c7a45', 'AfroK': '#1f5f9f', 'Terminal': '#c9cdd0', 'Terminal2': '#8d949a', 'SamOq': '#eef1f4', 'SamK': '#1f7fa8', 'SamY': '#2f9a5a', 'Havza': '#3a8fc0', 'Parket': '#b8743c', 'Kabina1': '#c8392f', 'Kabina2': '#2f8a55', 'Kabina3': '#2f62a8', 'Kabina4': '#dda22a'})
MODELS = {}
cos, sin, pi = math.cos, math.sin, math.pi


def model(fn):
    MODELS[fn.__name__] = fn
    return fn


def oquad(b, ps, m, n, t=1.0): b.quad(ps, m, n, t)


# ------------------------------------------------------------------ stadionlar
def stadion(b, A, Bf, n, orin, tom=True, yugur=False, D1=11.0, D2=20.0, z1=6.4, z2=13.6):
    """oval kosa: A, Bf — ichki yarim o'qlar; +f tomonda tunnel (eni ~7 m). n / 4 yarim son bo'lsin (30, 34): tunnel bitta segment o'rtasiga tushadi. orin(i, qator, yarus) -> rang"""
    E = lambda d, a: ((A + d) * cos(a), (Bf + d) * sin(a)); da = 2 * pi / n; R = b.R
    gate = lambda i: abs(((i + 0.5) * da - pi / 2)) < da * 0.51
    def halqa(d0, za, d1, zb, m, out, skip=False, t=1.0):
        for i in range(n):
            if skip and gate(i): continue
            a, c = i * da, (i + 1) * da; mid = (cos((a + c) / 2), sin((a + c) / 2)); nn = {'o': (*mid, 0), 'i': (-mid[0], -mid[1], 0), 'u': (0, 0, 1), 'd': (0, 0, -1), 's': (-mid[0], -mid[1], 1.6), 'p': (mid[0], mid[1], 1)}[out]
            b.quad([(*E(d0, a), za), (*E(d0, c), za), (*E(d1, c), zb), (*E(d1, a), zb)], m if isinstance(m, str) else m(i), nn, t)
    # maydon
    b.quad([(*E(1, i * da), 0.07) for i in range(n)], 'Yugurish' if yugur else 'Maysa2', (0, 0, 1)); px, pf = A - (8 if yugur else 4), Bf * 0.62; k = 4 if city.LOD else 10
    for i in range(k): x0, x1 = -px + 2 * px * i / k, -px + 2 * px * (i + 1) / k; b.quad([(x0, -pf, 0.10), (x1, -pf, 0.10), (x1, pf, 0.10), (x0, pf, 0.10)], 'Maysa1' if i % 2 else 'Maysa2', (0, 0, 1))
    if not city.LOD:
        L = lambda x0, x1, f0, f1: b.quad([(x0, f0, 0.125), (x1, f0, 0.125), (x1, f1, 0.125), (x0, f1, 0.125)], 'Chiziq', (0, 0, 1)); w = 0.09
        mx, mf = px - 1.2, pf - 1.2; L(-mx, mx, -mf, -mf + w * 2); L(-mx, mx, mf - w * 2, mf); L(-mx, -mx + w * 2, -mf, mf); L(mx - w * 2, mx, -mf, mf); L(-w, w, -mf, mf)
        for i in range(28): a, c = 2 * pi * i / 28, 2 * pi * (i + 1) / 28; r = mf * 0.30; b.quad([(r * cos(a), r * sin(a), 0.125), (r * cos(c), r * sin(c), 0.125), ((r - 0.18) * cos(c), (r - 0.18) * sin(c), 0.125), ((r - 0.18) * cos(a), (r - 0.18) * sin(a), 0.125)], 'Chiziq', (0, 0, 1))
        for s in (-1, 1):
            for hx, hf in ((mx * 0.16, mf * 0.58), (mx * 0.06, mf * 0.28)): x = s * mx; xi = s * (mx - hx * 2); a, c = sorted((x, xi)); L(a, c, -hf, -hf + 0.18); L(a, c, hf - 0.18, hf); L(xi - 0.09, xi + 0.09, -hf, hf)
            gx = s * mx; [b.box(gx - 0.06, gx + 0.06, f - 0.06, f + 0.06, 0, 2.4, 'Oq', 'TB') for f in (-3.6, 3.6)]; b.box(gx - 0.06, gx + 0.06, -3.6, 3.6, 2.34, 2.46, 'Oq', '')
    # tribunalar
    halqa(1, 0, 1, 1.4, 'Oq', 'i', True)
    for ya, (d0, d1, za, zb) in enumerate(((1.0, D1, 1.4, z1), (D1 + 1.6, D2, z1 + 2.4, z2))):
        r = 2 if city.LOD else 8
        for j in range(r):
            a0, a1 = d0 + (d1 - d0) * j / r, d0 + (d1 - d0) * (j + 1) / r; h0, h1 = za + (zb - za) * j / r, za + (zb - za) * (j + 1) / r
            if city.LOD: halqa(a0, h0, a1, h1, lambda i, j=j, ya=ya: orin(i, j * 4, ya), 's', ya == 0); continue
            halqa(a0, h0, a0, h1, lambda i, j=j, ya=ya: orin(i, j, ya), 'i', ya == 0, 0.86); halqa(a0, h1, a1, h1, lambda i, j=j, ya=ya: orin(i, j, ya), 'u', ya == 0)
    halqa(D1, z1, D1 + 1.6, z1, 'Beton', 'u'); halqa(D1 + 1.6, z1, D1 + 1.6, z1 + 2.4, lambda i: 'winlit' if i % 2 else 'win', 'i')
    halqa(D2, z2, D2 + 1.2, z2, 'Beton', 'u'); halqa(D2 + 1.2, 6.6, D2 + 1.2, z2 + 1.2, 'Oq', 'o'); halqa(D2 + 1.2, z2, D2 + 1.2, z2 + 1.2, 'Oq', 'i')
    # tunnel devorlari va shifti
    i0 = next(i for i in range(n) if gate(i))
    for i, s in ((i0, 1), (i0 + 1, -1)):
        a = i * da; P = [E(1, a), E(D2 + 1.2, a)]; nx = (-1 if P[0][0] > 0 else 1); b.quad([(*P[0], 0), (*P[1], 0), (*P[1], 6.6), (*P[0], 6.6)], 'Orin2', (nx, 0, 0), 0.8)
        b.quad([(*P[0], 0), (*P[1], 0), (*P[1], z1), (*E(D1, a), z1), (*P[0], 1.4)], 'Beton', (-nx, 0, 0))
    a, c = i0 * da, (i0 + 1) * da; b.quad([(*E(D1, a), z1 - 0.1), (*E(D1, c), z1 - 0.1), (*E(D2 + 1.2, c), 6.5), (*E(D2 + 1.2, a), 6.5)], 'Beton', (0, 0, -1), 0.8)
    b.quad([(*E(1, a), 0.09), (*E(1, c), 0.09), (*E(D2 + 6, c), 0.09), (*E(D2 + 6, a), 0.09)], 'Yugurish', (0, 0, 1))
    return E, halqa, gate, da


@model
def bunyodkor():
    """Bunyodkor stadioni: oq chodir-gulbarglar halqasi, ustunlar, shisha vestibyul (x ±60, f ±50)"""
    b = B(401); ex = []; n = 30; A, Bf = 32.0, 22.0; D2 = 20.0
    E, halqa, gate, da = stadion(b, A, Bf, n, lambda i, j, y: ('Orin1' if (i + j // 3) % 4 else 'Orin2') if y == 0 else ('Orin2' if (i * 3 + j) % 7 == 0 else 'Orin1'))
    # ichki qavat: shisha, plitalar, zinalar
    halqa(D2 - 1, 0, D2 - 1, 3.0, lambda i: 'winlit' if i % 3 == 0 else 'win', 'o', True); halqa(D2 - 1, 3.0, D2 + 3.2, 3.0, 'Beton', 'd', True); halqa(D2 + 3.2, 3.0, D2 + 3.2, 3.5, 'Oq', 'o', True); halqa(D2 - 1, 3.5, D2 + 3.2, 3.5, 'Beton', 'u', True)
    halqa(D2 + 0.6, 3.5, D2 + 0.6, 6.6, lambda i: 'win' if i % 4 else 'winlit', 'o', True); halqa(D2 + 0.6, 6.6, D2 + 3.0, 6.6, 'Beton', 'd'); halqa(D2 + 3.0, 6.6, D2 + 3.0, 7.2, 'Oq', 'o'); halqa(D2 + 1.2, 7.2, D2 + 3.0, 7.2, 'Beton', 'u')
    per = [math.dist(E(D2 + 7, i * da), E(D2 + 7, (i + 1) * da)) for i in range(n)]
    for i in range(n):
        a = i * da; x, f = E(D2 + 7.0, a); w = (per[i] + per[i - 1]) / 4 * 1.02
        b.cyl(x, f, 0, 0.5, 1.0, 'Oq', 12); b.cyl(x, f, 0.5, 7.2, 0.42, 'Oq', 8, 0.5, False)
        P = [(0.55, 7.0), (0.75, 8.2), (1.35, 9.8), (w * 0.55, 11.6), (w * 0.82, 13.0), (w * 1.0, 14.2), (w * 0.99, 14.8), (w * 0.62, 16.4), (w * 0.36, 18.2), (w * 0.18, 20.2), (0.22, 22.6)]
        ex.append(aylana(P, 'Membran', (x, f, 0), 24)); b.cyl(x, f, 22.5, 24.0, 0.12, 'Metall', 5) if not city.LOD else None
        if not city.LOD:
            for s in (-0.28, 0.28):
                p = E(D2 + 2.0, a + s * da); ex.append(tube('st', [(x, f, 23.2), (*p, 15.6)], 0.14, M('Metall'), 5))
    # tom halqasi
    halqa(D2 + 7.2, 14.4, D2 * 0.40, 17.4, 'Membran', 'p'); halqa(D2 + 7.2, 14.3, D2 * 0.40, 17.2, 'Orin2', 'd', False, 0.9); halqa(D2 * 0.40, 17.0, D2 * 0.40, 17.7, 'Metall', 'i')
    if not city.LOD: halqa(D2 * 0.40 + 0.4, 17.0, D2 * 0.40 + 1.1, 16.98, 'lamp', 'd')
    return finish(b, 'bunyodkor', ex)


@model
def olimp():
    """Olimpiya stadioni: oq romb panjarali fasad, qizil halqa, yugurish yo'lagi (x ±64, f ±54)"""
    b = B(403); ex = []; n = 34; A, Bf = 38.0, 28.0; pal = ['Orin4', 'Orin3', 'Orin2', 'Orin5']; D2 = 18.0
    E, halqa, gate, da = stadion(b, A, Bf, n, lambda i, j, y: pal[(i // 2 + j // 4) % 4] if (i + j) % 5 else 'Orin2', yugur=True, D1=10.0, D2=D2)
    halqa(D2 + 1.4, 0, D2 + 1.4, 6.6, lambda i: 'winlit' if i % 3 == 0 else 'win', 'o', True, 0.9); halqa(D2 + 1.4, 6.6, D2 + 1.4, 13.8, lambda i: 'winlit' if i % 4 == 0 else 'win', 'o', False, 0.9); O = D2 + 6.5
    if not city.LOD:
        halqa(D2 + 1.45, 3.2, D2 + 1.6, 3.7, 'Oq', 'o', True); halqa(D2 + 1.45, 6.4, D2 + 1.7, 7.0, 'Orin4', 'o'); halqa(D2 + 1.45, 10.0, D2 + 1.6, 10.5, 'Oq', 'o')
    for i in range(n * (1 if city.LOD else 2)):
        k = da / (1 if city.LOD else 2); a = i * k
        for s in (-1, 1):
            if gate(int(a / da)) and not city.LOD: P0 = E(O - 2.6, a + 0.5 * k); z0 = 6.8
            else: P0 = E(O - 4.4, a); z0 = 0
            P1 = E(O, a + s * k * 0.9); ex.append(tube('p', [(*P0, z0), (*P1, 16.0)], 0.26, M('Oq'), 5, 0.2))
    halqa(O - 0.4, 15.6, O + 1.2, 16.4, 'Orin4', 'd'); halqa(O + 1.2, 16.4, O + 1.0, 18.0, 'Orin4', 'o'); halqa(O + 1.0, 18.0, D2 * 0.42, 19.4, 'Membran', 'p'); halqa(O - 0.4, 15.8, D2 * 0.42, 19.1, 'Orin2', 'd', False, 0.9); halqa(D2 * 0.42, 18.9, D2 * 0.42, 19.7, 'Orin4', 'i')
    if not city.LOD: halqa(D2 * 0.42 + 0.5, 18.8, D2 * 0.42 + 1.2, 18.78, 'lamp', 'd')
    # mash'ala
    x, f = 0, Bf + O + 6; ex.append(aylana([(1.6, 0), (1.1, 1), (0.8, 8), (1.0, 14), (2.2, 17), (2.5, 18)], 'Oq', (30, -(Bf + 12), 0), 14)) if False else None
    return finish(b, 'olimp', ex)


@model
def humo():
    """Humo Arena: kumushrang metall qobiq, to'q oyna tasmasi, ko'k Humo belgisi, keng zina (x ±35, f ±28)"""
    b = B(405); ex = []; n = 24 if city.LOD else 96; A, Bf = 34.0, 25.0
    prof = [(0.86, 4.6), (0.95, 5.6), (1.0, 8.0), (1.0, 10.5), (0.965, 12.6), (0.90, 14.2), (0.78, 15.7), (0.60, 16.9), (0.38, 17.7), (0.16, 18.0), (0.0, 18.05)]
    se = lambda v: abs(v) ** 0.82 * (1 if v >= 0 else -1)
    def P(k, z, a): x, f = A * k * se(cos(a)), Bf * k * se(sin(a)); return (x, f, z + 1.7 * (x / A) * max(0, (z - 5) / 13))
    for j in range(len(prof) - 1):
        (k0, z0), (k1, z1) = prof[j], prof[j + 1]
        for i in range(n):
            a, c = 2 * pi * i / n, 2 * pi * (i + 1) / n; m = (a + c) / 2; oyna = j == 3 and (0.10 * pi < m < 0.62 * pi or 1.05 * pi < m < 1.75 * pi)
            ps = [P(k0, z0, a), P(k0, z0, c), P(k1, z1, c), P(k1, z1, a)]; b.quad(ps if k1 > 0 else ps[:3], ('winlit' if (i // 3) % 4 == 0 else 'win') if oyna else 'Metal1', (cos(m) * (1 if j < 8 else 0.2), sin(m) * (1 if j < 8 else 0.2), 0.05 if j < 3 else 1.2 if j > 4 else 0.4), 1.0 if city.LOD else (1.04 if i % 2 else 0.90))
    b.quad([P(0.86, 4.6, 2 * pi * i / n) for i in range(n)], 'Metal2', (0, 0, -1), 0.7)
    for i in range(n):                                         # pastki shisha vestibyul
        a, c = 2 * pi * i / n, 2 * pi * (i + 1) / n; m = (a + c) / 2; X = lambda k, t, z: (A * k * se(cos(t)), Bf * k * se(sin(t)), z)
        b.quad([X(0.80, a, 0), X(0.80, c, 0), X(0.80, c, 4.7), X(0.80, a, 4.7)], 'winlit' if (i // 4) % 3 == 0 else 'win', (cos(m), sin(m), 0))
        if not city.LOD and i % 4 == 0: x, f, _ = X(0.90, a, 0); ex.append(tube('ust', [(x, f, 0), (x * 1.04, f * 1.04, 5.2)], 0.28, M('Oq'), 6))
    for i in range(6): d = 6 - i; b.box(-13 - d * 0.0, 13, Bf * 0.80, Bf * 0.80 + 1.2 + d * 0.75, i * 0.22, (i + 1) * 0.22, 'GranitK', 'BK')
    b.box(-15, 15, Bf * 0.82, Bf * 0.82 + 6.4, 5.0, 5.5, 'Oq', ''); [b.box(x - 0.2, x + 0.2, Bf * 0.82 + 5.6, Bf * 0.82 + 6.0, 0, 5.0, 'Oq', 'TB') for x in (-14.4, -5, 5, 14.4)]
    # Humo belgisi: qanotli disk
    p0, p1 = P(1.0, 8.4, pi * 0.60)[:2], P(1.0, 8.4, pi * 0.72)[:2]; g = Fr(b, p0, p1); g = g if g.n[1] > 0 else Fr(b, p1, p0); c0, v0 = g.L / 2, 8.6
    def yoy(r0, r1, a0, a1, m, w, k=0.0):
        s = 5 if city.LOD else 14
        for i in range(s):
            a, c = math.radians(a0 + (a1 - a0) * i / s), math.radians(a0 + (a1 - a0) * (i + 1) / s); th = lambda t: r0 + (r1 - r0) * (1 - k * (t - math.radians(a0)) / math.radians(a1 - a0))
            b.quad([g.P(c0 + r0 * cos(a), v0 + r0 * sin(a), w), g.P(c0 + r0 * cos(c), v0 + r0 * sin(c), w), g.P(c0 + th(c) * cos(c), v0 + th(c) * sin(c), w), g.P(c0 + th(a) * cos(a), v0 + th(a) * sin(a), w)], m, (*g.n, 0))
    yoy(1.2, 2.8, 100, 400, 'HumoK', 0.45, 0.55); yoy(0.5, 1.05, 140, 420, 'HumoK2', 0.47, 0.4); yoy(1.85, 2.2, 120, 330, 'Oq', 0.49, 0.7); yoy(2.8, 3.6, 25, 95, 'HumoK2', 0.45, -0.3)
    ex.append(yozuv('HUMO ARENA', 2.3, (4, Bf * 0.82 + 6.45, 6.75), 'HumoK', 0.12, res=3))
    return finish(b, 'humo', ex)


@model
def muzsaroy():
    """Muz saroyi 70 x 54: qirrali muzdek gumbazli qobiq, oq qovurg'alar"""
    b = B(407); ex = []; nx, na = (7, 6) if city.LOD else (14, 12); X, Rf, Rz, z0 = 34.0, 26.0, 21.0, 2.0
    def P(i, j):
        u = -1 + 2 * i / nx; k = math.sqrt(max(0, 1 - (abs(u) * 0.86) ** 2.6)); a = pi * j / na; jit = 0 if j in (0, na) else 0.9 * (1 if (i + j) % 2 else -1) * (0 if city.LOD else 1)
        return (X * u, (Rf + jit) * k * cos(a), z0 + (Rz * k + jit) * sin(a))
    R = random.Random(4)
    for i in range(nx):
        for j in range(na):
            p = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]; m = [sum(t[k] for t in p) / 4 for k in range(3)]; nn = (0.05 * m[0], m[1], m[2] - z0 + 1)
            for tri in ((p[0], p[1], p[2]), (p[0], p[2], p[3])): r = R.random(); b.quad(list(tri), 'winlit' if r < 0.12 else 'Muz1' if r < 0.55 else 'Muz2' if r < 0.85 else 'Muz3', nn, R.uniform(0.9, 1.1))
    for i in range(0, nx + 1, 1 if city.LOD else 2): ex.append(tube('qov', [tuple(P(i, j)[k] * (1.012 if k else 1) for k in range(3)) for j in range(na + 1)], 0.42, M('Oq'), 6))
    for s in (0, nx): b.quad([P(s, j) for j in range(na + 1)], 'win', (1 if s else -1, 0, 0), 1.2)
    b.box(-35, 35, -27, 27, 0, 2.0, 'Muz3'); b.box(-9, 9, 24, 30, 0, 6.0, 'win', 'BK'); b.box(-10, 10, 23, 31, 6.0, 6.8, 'Oq', ''); [b.box(x - 0.25, x + 0.25, 30.0, 30.5, 0, 6, 'Oq', 'TB') for x in (-9.4, -3.2, 3.2, 9.4)]
    # muz kristallari
    for x, f, h, t in ((-16, 29, 7, 0.4), (-18.5, 28, 4.5, -0.3), (16, 29, 7.5, -0.4), (19, 28, 5, 0.35)):
        k = 5; r = h * 0.16
        for i in range(k): a, c = 2 * pi * i / k, 2 * pi * (i + 1) / k; q0, q1 = (x + r * cos(a), f + r * sin(a), 0), (x + r * cos(c), f + r * sin(c), 0); T = lambda p, e: (p[0] + t * h * 0.3, p[1], h * e); b.quad([q0, q1, T(q1, 0.72), T(q0, 0.72)], 'Muz1' if i % 2 else 'Muz3', (cos((a + c) / 2), sin((a + c) / 2), 0)); b.quad([T(q0, 0.72), T(q1, 0.72), (x + t * h * 0.42, f, h)], 'Muz3', (cos((a + c) / 2), sin((a + c) / 2), 1))
    ex.append(yozuv('MUZ SAROYI', 2.2, (0, 31.0, 8.0), 'HumoK', 0.12, res=2))
    return finish(b, 'muzsaroy', ex)


# ------------------------------------------------------------------ MAGIC CITY
def minoracha(b, ex, x, f, z0, H, r, kon, kh=2.4, dera=2, m='Qalqon', bayroq=False):
    n = 8 if city.LOD else 14; b.cyl(x, f, z0, z0 + H, r, m, n, None, False); b.cyl(x, f, z0 + H, z0 + H + 0.5, r * 1.12, 'Qalqon2', n, r * 1.28, False); b.cyl(x, f, z0 + H + 0.5, z0 + H + 1.1, r * 1.28, m, n)
    if not city.LOD:
        for i in range(10): a = 2 * pi * i / 10; cx, cf = x + r * 1.2 * cos(a), f + r * 1.2 * sin(a); b.box(cx - r * 0.16, cx + r * 0.16, cf - r * 0.16, cf + r * 0.16, z0 + H + 1.1, z0 + H + 1.1 + r * 0.32, 'Qalqon2')
        for i in range(dera):
            v = z0 + H * (0.35 + 0.42 * i / max(1, dera - 1)) if dera > 1 else z0 + H * 0.6
            for a in (pi / 2, pi / 2 + 1.1, pi / 2 - 1.1, -pi / 2): g = Fr(b, (x + r * 1.01 * cos(a - 0.22), f + r * 1.01 * sin(a - 0.22)), (x + r * 1.01 * cos(a + 0.22), f + r * 1.01 * sin(a + 0.22))); g = g if g.n[0] * cos(a) + g.n[1] * sin(a) > 0 else Fr(b, (x + r * 1.01 * cos(a + 0.22), f + r * 1.01 * sin(a + 0.22)), (x + r * 1.01 * cos(a - 0.22), f + r * 1.01 * sin(a - 0.22))); ravoq(g, 0, g.L, v, v + g.L * 1.5, v + g.L * 2.3, m, 'winlit', 0.0, 0.03, 5, v + g.L * 2.3, 'Qalqon2')
    zt = z0 + H + 1.1; ex.append(aylana([(r * 1.18, 0), (r * 0.80, r * kh * 0.30), (r * 0.42, r * kh * 0.64), (0.05, r * kh)], kon, (x, f, zt), 16)); t = zt + r * kh
    if not city.LOD: b.cyl(x, f, t - 0.2, t + 1.0, 0.05, 'Zarhal', 5); b.cyl(x, f, t + 0.1, t + 0.4, 0.16, 'Zarhal', 6)
    if bayroq and not city.LOD: b.quad([(x, f, t + 1.0), (x + 1.3, f, t + 0.75), (x, f, t + 0.5)], 'QizilB', (0, 1, 0)); b.quad([(x, f, t + 1.0), (x + 1.3, f, t + 0.75), (x, f, t + 0.5)], 'QizilB', (0, -1, 0))


@model
def magic():
    """Magic City qal'asi: qo'sh ravoqli darvoza, baland markaziy minora, ko'k konus tomlar, yon qanotlar (x ±32, f -7..+7)"""
    b = B(409); ex = []; W = 'Qalqon'
    def devor(x0, x1, f0, f1, z0, z1, m=W, tish=True):
        b.box(x0, x1, f0, f1, z0, z1, m); b.box(x0 - 0.2, x1 + 0.2, f0 - 0.2, f1 + 0.2, z1 - 0.5, z1, 'Qalqon2', '')
        if tish and not city.LOD:
            for f in (f0, f1 - 0.4):
                n = max(2, int((x1 - x0) / 1.4)); [b.box(x0 + (i + 0.2) * (x1 - x0) / n, x0 + (i + 0.75) * (x1 - x0) / n, f, f + 0.4, z1, z1 + 0.7, W) for i in range(n)]
    # darvoza bloki: ikki ravoqli o'tish yo'li (x ±1.2 .. ±7)
    for f, s in ((5.0, 1), (-5.0, -1)):
        g = Fr(b, (-10, f), (10, f)); g = g if g.n[1] * s > 0 else Fr(b, (10, f), (-10, f)); L = g.L; x = 0
        for a, c in ((3.0, 8.7), (11.3, 17.0)): g.rect(x, a, 0, 13, 0, W); ravoq(g, a, c, 0, 5.2, 8.4, W, None, 5.0, 0, 9, 13, 'Qalqon2'); x = c
        g.rect(x, L, 0, 13, 0, W); g.box(0, L, 9.4, 9.9, 0, 0.3, 'Qalqon2', '')
        if not city.LOD: [g.box(i * L / 14 + 0.25, i * L / 14 + 0.75, 8.8, 9.4, 0, 0.25, 'Qalqon2', 'T') for i in range(14)]; koshin(g, 1.0, L - 1.0, 10.4, 12.0, 0.04, 1.5, ('QalaK', 'Qalqon', 'Zarhal'))
    for x in (-10, 10): b.quad([(x, -5, 0), (x, 5, 0), (x, 5, 13), (x, -5, 13)], W, (1 if x > 0 else -1, 0, 0))
    b.quad([(-10, -5, 13), (10, -5, 13), (10, 5, 13), (-10, 5, 13)], 'Qalqon2', (0, 0, 1)); devor(-10, 10, -5, 5, 12.6, 13.2)
    # markaziy hajm: uchburchak peshtoq, katta minora
    b.box(-5.5, 5.5, -3.5, 3.8, 13, 19, W, 'B')
    for f, s in ((3.8, 1), (-3.5, -1)): b.quad([(-5.5, f, 19), (5.5, f, 19), (0, f, 25)], W, (0, s, 0)); g = Fr(b, (-5.5, f), (5.5, f)); g = g if g.n[1] * s > 0 else Fr(b, (5.5, f), (-5.5, f)); ravoq(g, 3.4, 7.6, 14, 17, 20, W, 'winlit', 0.0, 0.08, 9, 20.2, 'Zarhal'); [g.box(5.5 + d - 0.06, 5.5 + d + 0.06, 14, 18.6, 0.08, 0.14, 'Qalqon2', 'TB') for d in (-0.7, 0.7)] if not city.LOD else None
    for s in (-1, 1): b.quad([(s * 6.1, -4.0, 18.4), (s * 6.1, 4.3, 18.4), (0, 4.3, 25.3), (0, -4.0, 25.3)], 'KonusK', (s, 0, 1))
    minoracha(b, ex, 1.5, -1.5, 19, 17, 2.9, 'KonusK', 5.2, 3, bayroq=True); minoracha(b, ex, 5.2, -2.5, 30, 4.0, 1.0, 'KonusK', 4.2, 1); minoracha(b, ex, -4.6, 0.5, 19, 6.5, 1.5, 'KonusK', 3.6, 1)
    for s in (-1, 1):
        minoracha(b, ex, s * 11.6, 2.5, 0, 17.0, 2.7, 'KonusK', 3.2, 3, 'QalaK'); minoracha(b, ex, s * 11.2, -3.6, 0, 20.5, 2.0, 'KonusK', 3.8, 3); minoracha(b, ex, s * 16.6, 1.0, 0, 12.5, 1.9, 'KonusK', 3.2, 2)
        # yon qanot
        x0, x1 = sorted((s * 14, s * 30)); b.box(x0, x1, -4, 4, 0, 7.2, 'QalaK', 'B'); b.box(x0 - 0.2, x1 + 0.2, -4.3, 4.3, 7.2, 7.8, 'Qalqon2', ''); devor(x0, x1, -4, 4, 7.8, 8.6)
        for f, k in ((4.0, 1), (-4.0, -1)):
            g = Fr(b, (x0, f), (x1, f)); g = g if g.n[1] * k > 0 else Fr(b, (x1, f), (x0, f))
            for i in range(4): m = 2.4 + i * 3.75; ravoq(g, m - 1.45, m + 1.45, 0.3, 3.4, 5.4, W, 'winlit' if i % 2 else 'win', 0.0, 0.10, 8, 6.4, 'Qalqon2'); g.box(m - 1.9, m - 1.55, 0, 6.6, 0, 0.3, W, 'B'); g.box(m + 1.55, m + 1.9, 0, 6.6, 0, 0.3, W, 'B')
        minoracha(b, ex, s * 30.4, 2.6, 0, 9.5, 1.7, 'KonusK', 3.0, 1); minoracha(b, ex, s * 30.4, -2.8, 0, 11, 1.7, 'KonusK', 3.0, 1)
    b.box(-6.4, 6.4, 5.0, 5.3, 10.0, 12.4, 'KonusK', ''); b.box(-6.6, 6.6, 5.0, 5.2, 9.85, 12.55, 'Zarhal', ''); ex.append(yozuv('MAGIC CITY', 1.75, (0, 5.36, 11.2), 'Oq', 0.10, res=3))
    return finish(b, 'magic', ex)


@model
def charx():
    """charxpalak g'ildiragi: markaz (0, 0, 0), o'q f bo'ylab, R 15 — o'yinda aylanadi"""
    b = B(411); ex = []; N = 16; R = 15.0
    for f in (-1.0, 1.0):
        ex.append(tube('h', [(R * cos(a), f, R * sin(a)) for a in [2 * pi * i / 48 for i in range(49)]], 0.16, M('Oq'), 6)); ex.append(tube('h2', [(R * 0.86 * cos(a), f, R * 0.86 * sin(a)) for a in [2 * pi * i / 40 for i in range(41)]], 0.10, M('HumoK2'), 5))
        for i in range(N): a = 2 * pi * i / N; ex.append(tube('sp', [(0.8 * cos(a), f * 1.3, 0.8 * sin(a)), (R * cos(a), f, R * sin(a))], 0.07, M('Oq'), 4))
    ex.append(tube('oq', [(0, -2.2, 0), (0, 2.2, 0)], 1.0, M('QizilB'), 12))
    for i in range(N):
        a = 2 * pi * i / N; x, z = R * cos(a), R * sin(a); ex.append(tube('k', [(x, -1.0, z), (x, 1.0, z)], 0.09, M('Metall'), 5)); m = 'Kabina%d' % (i % 4 + 1)
        b.cyl(x, 0, z - 1.0, z - 0.2, 0.85, m, 10); b.cyl(x, 0, z - 1.05, z - 1.0, 0.85, m, 10); b.cyl(x, 0, z - 0.2, z + 0.55, 0.80, 'win', 10, None, False); b.cyl(x, 0, z + 0.55, z + 0.95, 0.95, m, 10, 0.25)
        b.box(x - 0.12, x + 0.12, 1.1, 1.25, z - 0.12, z + 0.12, 'lamp', '')
    return finish(b, 'charx', ex)


@model
def charxoyoq():
    """charxpalak tayanchi: o'q balandligi 17 m"""
    b = B(413); ex = [tube('o', [(s * 7.5, f * 3.4, 0), (0, f * 2.0, 17)], 0.42, M('Oq'), 8, 0.3) for s in (-1, 1) for f in (-1, 1)]; ex += [tube('t', [(-4.4, f * 2.8, 7), (4.4, f * 2.8, 7)], 0.2, M('Oq'), 6) for f in (-1, 1)]
    b.box(-10, 10, -5, 5, 0, 0.35, 'Kafel'); b.box(-3, 3, 3.6, 5, 0.35, 1.0, 'QizilB'); b.box(4.5, 7.5, 3.2, 5, 0.35, 3.0, 'Kabina4'); b.box(4.2, 7.8, 2.9, 5.3, 3.0, 3.3, 'QizilB', ''); b.quad([(4.8, 5.02, 1.3), (7.2, 5.02, 1.3), (7.2, 5.02, 2.6), (4.8, 5.02, 2.6)], 'winlit', (0, 1, 0))
    if not city.LOD:
        for x in [-9.7 + i * 1.02 for i in range(20)]:
            for f in (-4.9, 4.9): b.box(x - 0.03, x + 0.03, f - 0.03, f + 0.03, 0.35, 1.35, 'Metall', 'TB') if not (f > 0 and -3.2 < x < 7.9) else None
    return finish(b, 'charxoyoq', ex)


@model
def megaplanet():
    """Mega Planet savdo markazi 60 x 40: ko'k shisha, to'lqinli to'q sariq tasma, tomda globus va halqa"""
    b = B(415); ex = []; X, Y, H = 30.0, 20.0, 15.0; F = frames(b, X, Y); R = b.R
    for k, g in F.items():
        L = g.L; n = int(L / 2.5); s = L / n
        for i in range(n):
            u = i * s
            for v0, v1, m in ((0.4, 4.4, 'winlit' if (i % 3) else 'win'), (5.4, 9.4, 'winlit' if R.random() < 0.3 else 'win'), (10.2, 14.2, 'winlit' if R.random() < 0.25 else 'win')): g.rect(u, u + s, v0, v1, 0, m, R.uniform(0.85, 1.1))
            if not city.LOD: g.box(u - 0.06, u + 0.06, 0.4, H, 0, 0.16, 'Oq', 'TB')
        g.rect(0, L, 0, 0.4, 0, 'GranitT'); g.rect(0, L, 4.4, 5.4, 0.03, 'MegaK'); g.rect(0, L, 9.4, 10.2, 0.03, 'MegaK'); g.rect(0, L, 14.2, H, 0.03, 'MegaK'); g.box(-0.3, L + 0.3, H, H + 0.9, -0.4, 0.4, 'Oq', '')
        m = 10 if city.LOD else 40                             # to'lqinli tasma
        w = lambda t: 6.8 + 2.4 * sin(t * 2 * pi * 1.5 + (0.6 if k in 'FK' else 0)); T = 1.5
        for i in range(m): t0, t1 = i / m, (i + 1) / m; b.quad([g.P(L * t0, w(t0), 0.7), g.P(L * t1, w(t1), 0.7), g.P(L * t1, w(t1) + T, 0.7), g.P(L * t0, w(t0) + T, 0.7)], 'MegaT', (*g.n, 0)); b.quad([g.P(L * t0, w(t0) + T, 0), g.P(L * t1, w(t1) + T, 0), g.P(L * t1, w(t1) + T, 0.7), g.P(L * t0, w(t0) + T, 0.7)], 'MegaT', (0, 0, 1)); b.quad([g.P(L * t0, w(t0), 0), g.P(L * t1, w(t1), 0), g.P(L * t1, w(t1), 0.7), g.P(L * t0, w(t0), 0.7)], 'MegaT', (0, 0, -1))
    b.quad([(-X, -Y, H + 0.4), (X, -Y, H + 0.4), (X, Y, H + 0.4), (-X, Y, H + 0.4)], 'Tom', (0, 0, 1))
    # kirish portali
    b.box(-8, 8, Y - 0.5, Y + 5.5, 0, 0.15, 'Kafel'); b.box(-9, -7.4, Y, Y + 5.0, 0, 13.0, 'Oq'); b.box(7.4, 9, Y, Y + 5.0, 0, 13.0, 'Oq'); b.box(-9, 9, Y, Y + 5.0, 11.2, 13.0, 'Oq', ''); b.box(-7.4, 7.4, Y + 0.5, Y + 0.8, 5.4, 11.2, 'winlit', 'B'); b.box(-7.4, 7.4, Y, Y + 4.4, 4.9, 5.4, 'MegaT', '')
    b.quad([(-6.6, Y + 0.86 if not city.LOD else Y + 1.0, 6.2), (6.6, Y + 0.86 if not city.LOD else Y + 1.0, 6.2), (6.6, Y + 0.86 if not city.LOD else Y + 1.0, 10.6), (-6.6, Y + 0.86 if not city.LOD else Y + 1.0, 10.6)], 'HumoK2', (0, 1, 0))
    if not city.LOD: [b.quad([(-6 + i * 2.1, Y + 0.9, 6.8), (-4.6 + i * 2.1, Y + 0.9, 6.8), (-4.6 + i * 2.1, Y + 0.9, 7.6 + (i % 3)), (-6 + i * 2.1, Y + 0.9, 7.6 + (i % 3))], ('MegaT', 'lamp', 'M4')[i % 3], (0, 1, 0)) for i in range(6)]
    ex.append(yozuv('MEGA PLANET', 1.75, (0, Y + 5.05, 12.1), 'MegaT', 0.12, res=3))
    # globus
    b.cyl(0, 0, H + 0.4, H + 3.0, 5.0, 'Oq', 24, 2.6); zc = H + 9.6; r = 7.2; bpy.ops.mesh.primitive_uv_sphere_add(segments=12 if city.LOD else 32, ring_count=8 if city.LOD else 18, radius=r, location=(0, 0, zc)); g = bpy.context.active_object; bpy.ops.object.transform_apply(location=True); g.data.materials.append(M('MegaT')); bpy.ops.object.shade_smooth(); ex.append(g)
    if not city.LOD:
        for la in (-45, -20, 0, 20, 45): rr = r * cos(math.radians(la)) + 0.03; ex.append(tube('p', [(rr * cos(a), rr * sin(a), zc + r * sin(math.radians(la))) for a in [2 * pi * i / 36 for i in range(37)]], 0.09, M('Oq'), 4))
        for lo in range(0, 180, 30): c, s = cos(math.radians(lo)), sin(math.radians(lo)); ex.append(tube('m', [((r + 0.03) * cos(a) * c, (r + 0.03) * cos(a) * s, zc + (r + 0.03) * sin(a)) for a in [2 * pi * i / 36 for i in range(37)]], 0.09, M('Oq'), 4))
    for r0, r1, m in ((9.4, 10.6, 'Zarhal'), (10.9, 11.5, 'Oq')):
        n = 16 if city.LOD else 48; t = 0.36
        for i in range(n):
            a, c = 2 * pi * i / n, 2 * pi * (i + 1) / n; S = lambda rr, q_, d: (rr * cos(q_), rr * sin(q_) * cos(t), zc + rr * sin(q_) * sin(t) + d)
            b.quad([S(r0, a, 0.12), S(r0, c, 0.12), S(r1, c, 0.12), S(r1, a, 0.12)], m, (0, -sin(t), 1)); b.quad([S(r0, a, -0.12), S(r0, c, -0.12), S(r1, c, -0.12), S(r1, a, -0.12)], m, (0, sin(t), -1))
    for x, f in ((-20, -10), (20, -10), (-20, 8), (21, 9)): b.box(x - 2.4, x + 2.4, f - 1.6, f + 1.6, H + 0.4, H + 2.4, 'Metall')
    return finish(b, 'megaplanet', ex)


# ------------------------------------------------------------------ VOKZAL
@model
def vokzal():
    """Toshkent vokzali 52 x 20: uch ulkan shisha ravoq, feruza koshin, soatli markaz; ikki tomoni bir xil (+f va -f)"""
    b = B(417); ex = []; W = 'OqMar'; X, Y, H = 26.0, 9.0, 10.5; c = ('Koshin', 'Koshin2', 'Koshin3'); cx = 12.0; HC = 18.0
    for k, g in frames(b, X, Y).items():
        L = g.L; g.rect(0, L, 0, H, 0, W) if k in 'RL' else None
        if k in 'RL': [ravoq(g, L * (i + 0.5) / 3 - 1.9, L * (i + 0.5) / 3 + 1.9, 0.8, 5.0, 7.8, W, 'winlit' if i == 1 else 'win', 0.0, 0.10, 8, 8.6, c[1]) for i in range(3)]
        else:
            x = 0; us = [(1.0 + i * 4.4, 1.0 + i * 4.4 + 3.4) for i in range(3)]; us += [(L - e, L - a) for a, e in reversed(us)]
            for a, e in us: g.rect(x, a, 0, H, 0, W); ravoq(g, a, e, 0.4, 4.6, 7.4, W, 'winlit' if int(a) % 2 else 'win', 0.45, 0, 9, H, c[1]); g.rect(a, e, 0, 0.4, 0, 'GranitQ'); [g.box((a + e) / 2 + d - 0.05, (a + e) / 2 + d + 0.05, 0.4, 6.6, -0.42, -0.34, 'Oq', 'TB') for d in (-0.85, 0, 0.85)] if not city.LOD else None; x = e if abs(e - 13.2) > 0.1 else L - 13.2
            g.rect(x, L, 0, H, 0, W)
        g.box(-0.1, L + 0.1, 0, 0.9, 0, 0.14, 'GranitQ', 'B'); koshin(g, 0.4, L - 0.4, H - 1.9, H - 0.6, 0.05, 1.2, c); g.box(-0.3, L + 0.3, H - 0.3, H + 0.5, -0.4, 0.4, W, '')
        if not city.LOD: n = int(L / 0.9); [g.box((i + 0.5) * L / n - 0.16, (i + 0.5) * L / n + 0.16, H - 0.6, H - 0.3, 0, 0.3, W, 'T') for i in range(n)]
    b.quad([(-X, -Y, H + 0.2), (X, -Y, H + 0.2), (X, Y, H + 0.2), (-X, Y, H + 0.2)], 'Tom', (0, 0, 1))
    # markaziy blok
    for f, s in ((Y + 1.6, 1), (-Y - 1.6, -1)):
        g = Fr(b, (-cx, f), (cx, f)); g = g if g.n[1] * s > 0 else Fr(b, (cx, f), (-cx, f)); L = g.L; x = 0
        for i in range(3):
            a, e = 1.4 + i * 7.4, 1.4 + i * 7.4 + 6.4; g.rect(x, a, 0, HC, 0, W); ravoq(g, a, e, 0, 8.4, 13.0, W, None, 1.0, 0, 12, HC, c[1]); x = e; nn = 4 if city.LOD else 12
            for j in range(nn): u0, u1 = a + (e - a) * j / nn, a + (e - a) * (j + 1) / nn; b.quad([g.P(u0, 0, -1.0), g.P(u1, 0, -1.0), g.P(u1, egri(a, e, 8.4, 13.0, u1) + 0.2, -1.0), g.P(u0, egri(a, e, 8.4, 13.0, u0) + 0.2, -1.0)], 'winlit' if (j // 3 + i) % 2 else 'win', (*g.n, 0), 1.15)
            if not city.LOD:
                for j in range(1, 6): u = a + (e - a) * j / 6; g.box(u - 0.06, u + 0.06, 0, egri(a, e, 8.4, 13.0, u), -1.0, -0.88, 'Oq', 'TB')
                for v in (3.4, 6.2, 9.0): g.box(a, e, v - 0.06, v + 0.06, -1.0, -0.90, 'Oq', 'LR')
                koshin(g, a - 0.1, e + 0.1, 8.6, 14.0, 0.05, 1.0, c, lambda u, v, r, a=a, e=e: v - r > max(egri(a, e, 8.4, 13.0, min(max(u - r, a), e)), egri(a, e, 8.4, 13.0, max(min(u + r, e), a))) + 0.1, asos=False)
            nn = 4 if city.LOD else 16; gg = 0.04 if not city.LOD else 0.15
            for j in range(nn): u0, u1 = a + (e - a) * j / nn, a + (e - a) * (j + 1) / nn; b.quad([g.P(u0, egri(a, e, 8.4, 13.0, u0) + 0.05, gg), g.P(u1, egri(a, e, 8.4, 13.0, u1) + 0.05, gg), g.P(u1, 14.0, gg), g.P(u0, 14.0, gg)], c[0], (*g.n, 0))
        g.rect(x, L, 0, HC, 0, W); g.box(-0.3, L + 0.3, HC - 0.3, HC + 0.6, -0.4, 0.4, W, ''); g.box(0, L, 14.4, 14.7, 0, 0.2, W, '')
        ex.append(yozuv('TOSHKENT', 2.3, (0, s * (Y + 1.75), 16.2), 'HumoK', 0.12, 0 if s > 0 else 180, 3))
        b.box(-cx, cx, *(sorted((f, f + s * 4.2))), 4.4, 4.7, 'HumoK2', ''); [b.box(x_ - 0.16, x_ + 0.16, f + s * 3.7 - 0.16, f + s * 3.7 + 0.16, 0, 4.4, 'Oq', 'TB') for x_ in (-11.4, -3.7, 3.7, 11.4)]
        b.box(-cx - 1, cx + 1, *(sorted((f, f + s * 4.6))), 0, 0.12, 'GranitK')
    for x in (-cx, cx): b.quad([(x, -Y - 1.6, 0), (x, Y + 1.6, 0), (x, Y + 1.6, HC), (x, -Y - 1.6, HC)], W, (1 if x > 0 else -1, 0, 0))
    b.quad([(-cx, -Y - 1.6, HC + 0.2), (cx, -Y - 1.6, HC + 0.2), (cx, Y + 1.6, HC + 0.2), (-cx, Y + 1.6, HC + 0.2)], 'Tom', (0, 0, 1))
    b.cyl(0, 0, HC + 0.2, HC + 3.2, 6.4, W, 12 if city.LOD else 28); [0 for _ in ()]; gumbaz(ex, b, 0, 0, HC + 3.2, 6.2, 'GumbazF', 0.62, 36)
    for sx in (-1, 1):
        for sf in (-1, 1): b.cyl(sx * 25, sf * 8, H, H + 3.4, 1.3, W, 10); gumbaz(ex, b, sx * 25, sf * 8, H + 3.4, 1.35, 'GumbazF', 0.95, 16)
    return finish(b, 'vokzal', ex)


@model
def perron():
    """perron soyaboni bo'lagi 28 m (x bo'ylab), eni 9 m; platforma sathi 0.5"""
    b = B(419); ex = []
    for s in (-1, 1): b.quad([(-14, 0, 4.5), (14, 0, 4.5), (14, s * 4.6, 5.4), (-14, s * 4.6, 5.4)], 'Oq', (0, -s * 0.2, 1)); b.quad([(-14, 0, 4.38), (14, 0, 4.38), (14, s * 4.6, 5.28), (-14, s * 4.6, 5.28)], 'Metal1', (0, s * 0.2, -1)); b.box(-14, 14, s * 4.6 - 0.06, s * 4.6 + 0.06, 5.2, 5.5, 'HumoK2', '')
    for x in (-9.5, 0, 9.5):
        b.box(x - 0.2, x + 0.2, -0.2, 0.2, 0.5, 4.5, 'HumoK', 'TB'); b.box(x - 0.3, x + 0.3, -0.3, 0.3, 0.5, 1.1, 'Kul', 'B')
        if not city.LOD: [ex.append(tube('t', [(x, 0, 3.4), (x, s * 1.6, 4.35), (x, s * 4.2, 5.2)], 0.09, M('HumoK'), 6)) for s in (-1, 1)]
    b.box(-13, 13, -0.12, 0.12, 4.25, 4.32, 'lamp', '')
    if not city.LOD:
        for x in (-4.7, 4.7): b.box(x - 1.3, x + 1.3, -0.55, -0.1, 0.92, 1.0, 'Oymakor2', ''); b.box(x - 1.3, x + 1.3, 0.1, 0.55, 0.92, 1.0, 'Oymakor2', ''); b.box(x - 1.3, x + 1.3, -0.05, 0.05, 1.0, 1.5, 'Oymakor2', ''); [b.box(x + d - 0.05, x + d + 0.05, -0.4, 0.4, 0.5, 0.92, 'Metall', 'TB') for d in (-1, 1)]
        b.box(-1.6, 1.6, 0.25, 0.35, 3.0, 3.8, 'HumoK', ''); b.quad([(-1.4, 0.36, 3.2), (1.4, 0.36, 3.2), (1.4, 0.36, 3.6), (-1.4, 0.36, 3.6)], 'lamp', (0, 1, 0))
    return finish(b, 'perron', ex)


def vagon(b, ex, L, bosh=False):
    """Afrosiyob vagoni: f = 0 (old) .. -L (orqa), eni 3.0, balandligi 3.5; bosh vagonda o'rdak tumshuq (f = 0 dan +4.6 gacha)"""
    n = 6 if city.LOD else 12; S = lambda k, w=1.5, zb=0.75, zt=3.55: [(w * k * abs(cos(a)) ** 0.42 * (1 if cos(a) > 0 else -1), (zb + zt) / 2 + (zt - zb) / 2 * abs(sin(a)) ** 0.5 * (1 if sin(a) > 0 else -1)) for a in [2 * pi * (i + 0.5) / (2 * n) for i in range(2 * n)]]
    def seg(P, f0, Q_, f1, rang):
        for i in range(len(P)):
            j = (i + 1) % len(P); (x0, z0), (x1, z1), (x2, z2), (x3, z3) = P[i], P[j], Q_[j], Q_[i]; zc = (z0 + z1) / 2
            b.quad([(x0, f0, z0), (x1, f0, z1), (x2, f1, z2), (x3, f1, z3)], rang(zc, (x0 + x1) / 2), ((x0 + x1) / 2, 0, zc - 2.1))
    kuz = lambda z, x: 'Tom' if z > 3.45 else 'Afro' if z > 1.25 or z < 0.95 else 'AfroY'
    P = S(1.0); e = 0.35; seg(P, -L + e, P, -e if not bosh else 0.0, kuz); b.quad([(x, -L + e, z) for x, z in P], 'Kul', (0, -1, 0)); 
    if not bosh: b.quad([(x, -e, z) for x, z in P], 'Kul', (0, 1, 0))
    for s in (-1, 1):                                          # oyna tasmasi, eshiklar, chiziqlar
        x = s * 1.515; Q4 = lambda f0, f1, z0, z1, m, d=0.0: b.quad([(x + s * d, f0, z0), (x + s * d, f1, z0), (x + s * d, f1, z1), (x + s * d, f0, z1)], m, (s, 0, 0)); d0 = 0.05 if city.LOD else 0.0
        Q4(-L + 1.4, -1.4 if not bosh else -5.4, 1.95, 2.75, 'winlit', d0); Q4(-L + 0.6, -0.6 if not bosh else 0, 1.62, 1.72, 'AfroK', d0)
        if not city.LOD:
            k = int((L - 2.8) / 1.5); [Q4(-L + 1.4 + i * 1.5 - 0.05, -L + 1.4 + i * 1.5 + 0.05, 1.95, 2.75, 'Afro', 0.008) for i in range(1, k) if not (bosh and -L + 1.4 + i * 1.5 > -5.5)]
            for f in ((-L + 0.95,) if bosh else (-L + 0.95, -0.95)): Q4(f - 0.42, f + 0.42, 0.95, 2.95, 'AfroK', 0.012); Q4(f - 0.22, f + 0.22, 1.9, 2.6, 'win', 0.02)
        for f in (-L * 0.2, -L * 0.8):
            for d in (-0.8, 0.8): ex.append(tube('g', [(s * 0.72, f + d, 0.46), (s * 0.86, f + d, 0.46)], 0.42, M('Kul'), 14))
    for f in (-L * 0.2, -L * 0.8): b.box(-1.1, 1.1, f - 1.5, f + 1.5, 0.35, 0.80, 'Qora')
    b.box(-0.9, 0.9, -L * 0.6, -L * 0.4, 3.5, 3.72, 'Metal2')
    if bosh:
        sect = [(0.0, 1.0, 0.75, 3.55), (1.0, 0.98, 0.72, 3.38), (2.0, 0.93, 0.70, 2.95), (3.0, 0.84, 0.68, 2.40), (4.0, 0.68, 0.70, 1.90), (4.8, 0.44, 0.78, 1.52), (5.2, 0.16, 0.95, 1.30)]
        for (f0, k0, a0, t0), (f1, k1, a1, t1) in zip(sect, sect[1:]): seg(S(k0, 1.5, a0, t0), f0, S(k1, 1.5, a1, t1), f1, lambda z, x, f0=f0: 'win' if (0.9 <= f0 < 3.0 and z > (t0 + a0) / 2 + (t0 - a0) * 0.27 and abs(x) < 1.25) else 'AfroY' if z < 1.25 else 'Afro')
        b.quad([(x, 5.2, z) for x, z in S(0.16, 1.5, 0.95, 1.30)], 'AfroY', (0, 1, 0))
        for s in (-1, 1): b.quad([(s * 0.62, 4.35, 1.62), (s * 1.02, 4.05, 1.56), (s * 1.04, 4.02, 1.34), (s * 0.64, 4.42, 1.40)], 'lamp', (s * 0.4, 1, 0.4)) if city.LOD else b.box(min(s * 0.62, s * 0.98), max(s * 0.62, s * 0.98), 4.05, 4.42, 1.36, 1.60, 'lamp', '')
        ex.append(yozuv('AFROSIYOB', 0.42, (0, 0, 0), 'AfroK', 0.012)) if False else None
        ex += [tube('pan', [(0, -L * 0.55, 3.7), (0, -L * 0.55 - 1.0, 4.4), (0, -L * 0.55 - 0.1, 5.0)], 0.04, M('Qora'), 4), tube('pan2', [(-0.8, -L * 0.55 - 0.1, 5.0), (0.8, -L * 0.55 - 0.1, 5.0)], 0.04, M('Qora'), 4)]


@model
def afrobosh():
    b = B(421); ex = []; vagon(b, ex, 16.0, True); return finish(b, 'afrobosh', ex)


@model
def afrovagon():
    b = B(423); ex = []; vagon(b, ex, 14.4); return finish(b, 'afrovagon', ex)


# ------------------------------------------------------------------ AEROPORT
@model
def aeroport():
    """terminal 90 x 24: to'lqinli katta tom, shisha old; ikki tomonda yozuv; +f tomonda teletraplar"""
    b = B(425); ex = []; X, Y = 45.0, 11.0; n = 16 if city.LOD else 60; R = b.R; zt = lambda x: 10.5 + 3.2 * cos(x / X * pi * 0.95) + 0.9 * cos(x / X * pi * 3)
    for s in (1, -1):
        g = Fr(b, (-X, s * Y), (X, s * Y)); flip = g.n[1] * s < 0; g = Fr(b, (X, s * Y), (-X, s * Y)) if flip else g
        for i in range(n):
            u0, u1 = 2 * X * i / n, 2 * X * (i + 1) / n; x0, x1 = g.P(u0, 0, 0)[0], g.P(u1, 0, 0)[0]; m = 'winlit' if R.random() < 0.45 else 'win'
            g.rect(u0, u1, 0, 0.5, 0, 'Terminal2'); g.rect(u0, u1, 0.5, 4.6, 0, 'winlit' if i % 4 < 2 else 'win'); g.rect(u0, u1, 4.6, 5.4, 0.05, 'Terminal'); b.quad([g.P(u0, 5.4, 0), g.P(u1, 5.4, 0), g.P(u1, zt(x1) - 0.4, 0), g.P(u0, zt(x0) - 0.4, 0)], m, (*g.n, 0), R.uniform(0.9, 1.1))
            if not city.LOD and i % 3 == 0: g.box(u0 - 0.10, u0 + 0.10, 0, zt(x0) - 0.4, 0, 0.35, 'Oq', 'TB')
        if not city.LOD: g.box(0, 2 * X, 7.6, 7.75, 0, 0.12, 'Oq', 'LR')
        g.box(X - 34, X + 34, 4.5, 4.9, 0, 4.4, 'Terminal2', ''); [g.box(X + d - 0.18, X + d + 0.18, 0, 4.5, 3.6, 3.96, 'Oq', 'TB') for d in range(-32, 33, 8)]
        ex.append(yozuv("TOSHKENT XALQARO AEROPORTI" if s < 0 else "TOSHKENT", 2.4 if s < 0 else 3.0, (0, s * (Y + 4.3), 6.4 if s < 0 else 6.7), 'Oq', 0.12, 0 if s > 0 else 180, 2))
    for sx in (-1, 1): b.quad([(sx * X, -Y, 0), (sx * X, Y, 0), (sx * X, Y, zt(X) - 0.4), (sx * X, -Y, zt(X) - 0.4)], 'Terminal', (sx, 0, 0))
    for i in range(n):                                         # tom: ustki va ostki sirt, chekka
        x0, x1 = -X - 2 + (2 * X + 4) * i / n, -X - 2 + (2 * X + 4) * (i + 1) / n; z0, z1 = zt(x0), zt(x1); d = Y + 5.0
        b.quad([(x0, -d, z0 + 0.4), (x1, -d, z1 + 0.4), (x1, d, z1 + 0.4), (x0, d, z0 + 0.4)], 'Oq', (0, 0, 1), 1.0 if i % 2 or city.LOD else 0.94); b.quad([(x0, -d, z0 - 0.4), (x1, -d, z1 - 0.4), (x1, d, z1 - 0.4), (x0, d, z0 - 0.4)], 'Terminal', (0, 0, -1))
        for s in (-1, 1): b.quad([(x0, s * d, z0 - 0.4), (x1, s * d, z1 - 0.4), (x1, s * d, z1 + 0.4), (x0, s * d, z0 + 0.4)], 'HumoK2', (0, s, 0))
    for sx in (-1, 1): z = zt(X + 2); b.quad([(sx * (X + 2), -Y - 5, z - 0.4), (sx * (X + 2), Y + 5, z - 0.4), (sx * (X + 2), Y + 5, z + 0.4), (sx * (X + 2), -Y - 5, z + 0.4)], 'HumoK2', (sx, 0, 0))
    for x in (-38, 38):                                        # teletraplar (+f)
        b.box(x - 1.5, x + 1.5, Y, Y + 13, 3.6, 6.4, 'Terminal', ''); b.box(x - 1.52, x + 1.52, Y + 1, Y + 12, 4.6, 5.6, 'win', 'TB'); b.box(x - 2.0, x + 2.0, Y + 12, Y + 15, 3.4, 6.8, 'HumoK2', ''); [b.box(x - 0.4, x + 0.4, f - 0.4, f + 0.4, 0, 3.6, 'Terminal2', 'TB') for f in (Y + 6, Y + 13)]
    return finish(b, 'aeroport', ex)


@model
def aerominora():
    """boshqaruv minorasi 30 m"""
    b = B(427); ex = [aylana([(3.6, 0), (2.4, 3), (1.9, 12), (2.0, 20), (3.0, 23), (4.6, 24.6)], 'Oq', (0, 0, 0), 20)]; b.cyl(0, 0, 24.6, 25.2, 5.0, 'HumoK2', 12); b.cyl(0, 0, 25.2, 28.2, 4.2, 'winlit', 12, 5.0, False); b.cyl(0, 0, 28.2, 28.9, 5.4, 'Oq', 12); b.cyl(0, 0, 28.9, 30.0, 2.0, 'Terminal2', 10); b.cyl(0, 0, 30, 34, 0.08, 'QizilB', 5); b.cyl(0, 0, 34, 34.3, 0.2, 'lamp', 6)
    for i in range(12) if not city.LOD else []: a = 2 * pi * i / 12; ex.append(tube('r', [(4.25 * cos(a), 4.25 * sin(a), 25.2), (5.05 * cos(a), 5.05 * sin(a), 28.2)], 0.08, M('Oq'), 4))
    b.box(-5, 5, -4, 4, 0, 4, 'Terminal'); [fr.rect(0.6, fr.L - 0.6, 1.2, 3.0, 0.03 if not city.LOD else 0.15, 'win') for fr in frames(b, 5, 4).values()]
    return finish(b, 'aerominora', ex)


@model
def samolyot():
    """yo'lovchi samolyoti (A320 toifasi): uzunligi 30, qanoti 28; tumshug'i +f"""
    b = B(429); ex = []; n = 24
    prof = [(0.05, 15.0), (0.55, 14.6), (1.0, 14.0), (1.45, 12.8), (1.75, 11.2), (1.85, 9.5), (1.85, -5.0), (1.7, -8.0), (1.25, -11.5), (0.7, -14.0), (0.2, -15.0)]; k = 10 if city.LOD else n
    def zc(f): return 3.4 + (0.10 * max(0, -5 - f)) - 0.035 * max(0, f - 11) ** 1.3
    v = []; F = []
    for r, f in prof:
        for i in range(k): a = 2 * pi * i / k; v.append((r * cos(a), -f, zc(f) + r * 1.04 * sin(a)))
    for j in range(len(prof) - 1):
        for i in range(k): a, c = j * k + i, j * k + (i + 1) % k; F.append((a, c, c + k, a + k))
    me = bpy.data.meshes.new('f'); me.from_pydata(v, [], F); [me.materials.append(M(m)) for m in ('SamOq', 'SamK')]
    for p in me.polygons: p.material_index = 1 if p.center.z < zc(-p.center.y) - 1.05 else 0
    o = link(bpy.data.objects.new('f', me)); activate(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); bpy.ops.object.shade_smooth(); ex.append(o)
    def qanot(P0, P1, c0, c1, t0, t1, m, nn=(0, 0, 1)):        # P — old qirra nuqtasi, c — vatar, t — qalinlik
        A_ = [(P0[0], P0[1], P0[2]), (P1[0], P1[1], P1[2]), (P1[0], P1[1] - c1, P1[2]), (P0[0], P0[1] - c0, P0[2])]; T = (t0, t1, t1, t0); up = [tuple(p[i] + nn[i] * t / 2 for i in range(3)) for p, t in zip(A_, T)]; dn = [tuple(p[i] - nn[i] * t / 2 for i in range(3)) for p, t in zip(A_, T)]
        b.quad(up, m, nn); b.quad(dn, m, tuple(-x for x in nn)); b.quad([up[0], up[1], dn[1], dn[0]], m, (0, 1, 0)); b.quad([up[3], up[2], dn[2], dn[3]], m, (0, -1, 0)); b.quad([up[1], up[2], dn[2], dn[1]], m, tuple(P1[i] - P0[i] for i in range(3)))
    for s in (-1, 1):
        qanot((s * 1.4, 4.2, 2.6), (s * 5.5, 1.4, 3.0), 6.2, 3.8, 0.75, 0.42, 'Metal1'); qanot((s * 5.5, 1.4, 3.0), (s * 14, -4.2, 3.9), 3.8, 1.5, 0.42, 0.16, 'Metal1'); qanot((s * 14, -4.2, 3.9), (s * 14.35, -5.3, 5.5), 1.5, 0.6, 0.14, 0.08, 'SamK', (s * -1, 0, 0.2))
        qanot((s * 0.6, -11.0, 4.6), (s * 5.4, -13.6, 5.0), 2.8, 1.2, 0.28, 0.12, 'Metal1')
        e = [(0.82, 2.6), (1.0, 2.2), (1.02, 1.0), (0.85, -0.6), (0.5, -1.4)]; pr = [(r, f) for r, f in e]; kk = 8 if city.LOD else 18
        for (r0, f0), (r1, f1) in zip(pr, pr[1:]):
            for i in range(kk): a, c = 2 * pi * i / kk, 2 * pi * (i + 1) / kk; ex0, zz = s * 4.7, 1.75; b.quad([(ex0 + r0 * cos(a), f0 + 1.6, zz + r0 * sin(a)), (ex0 + r0 * cos(c), f0 + 1.6, zz + r0 * sin(c)), (ex0 + r1 * cos(c), f1 + 1.6, zz + r1 * sin(c)), (ex0 + r1 * cos(a), f1 + 1.6, zz + r1 * sin(a))], 'SamOq' if f0 < 2.5 else 'Metal2', (cos((a + c) / 2), sin((a + c) / 2) * 0, sin((a + c) / 2)))
        b.quad([(s * 4.7 + 0.8 * cos(2 * pi * i / kk), 4.1, 1.75 + 0.8 * sin(2 * pi * i / kk)) for i in range(kk)], 'Qora', (0, 1, 0)); b.box(s * 4.7 - 0.12, s * 4.7 + 0.12, 0.4, 3.0, 2.3, 3.0, 'Metal1')
        if not city.LOD:
            for i in range(26): f = 9.2 - i * 0.62; x = s * 1.858; b.quad([(x, f, 3.62), (x, f - 0.28, 3.62), (x * 0.985, f - 0.28, 4.02), (x * 0.985, f, 4.02)], 'Siferblat', (s, 0, 0))
            for f in (10.6, -7.6): x = s * (1.84 if f > 0 else 1.76); b.quad([(x, f, 2.75), (x, f - 0.8, 2.75), (x * 0.96, f - 0.8, 4.35), (x * 0.96, f, 4.35)], 'Metal2', (s, 0, 0))
        def sirt(f, g):                                       # fyuzelyaj sirtidagi nuqta (g — burchak, 90 = tepa)
            r = next(r0 + (r1 - r0) * (f0 - f) / (f0 - f1) for (r0, f0), (r1, f1) in zip(prof, prof[1:]) if f1 <= f <= f0) + 0.035; a = math.radians(g); return (s * r * cos(a), f, zc(f) + r * 1.04 * sin(a))
        for g0, g1 in ((87, 62), (59, 33)): b.quad([sirt(14.05, g0), sirt(13.95, g1), sirt(13.2, g1 - 3), sirt(13.25, g0)], 'Siferblat', (s * 0.4, 1, 0.8))
    qanot((0, -9.2, 4.9), (0, -13.4, 10.2), 5.2, 2.2, 0.36, 0.16, 'SamK', (1, 0, 0))
    if not city.LOD: [b.quad([(x, -10.8, 6.0), (x, -13.6, 6.0), (x, -14.4, 7.4), (x, -12.0, 7.4)], 'SamY', (x, 0, 0)) for x in (-0.2, 0.2)]; [ex.append(yozuv('UZBEKISTAN', 0.72, (s * 1.70, 5.6, 4.40), 'SamK', 0.03, 90 if s > 0 else -90)) for s in (-1, 1)]
    for x, f in ((0, 11.2), (-2.6, -1.6), (2.6, -1.6)): ex.append(tube('shassi', [(x, f, 0.5), (x, f, 2.6)], 0.12, M('Metal2'), 6)); [ex.append(tube('gl', [(x + d - 0.12, f, 0.48), (x + d + 0.12, f, 0.48)], 0.48, M('Rezina'), 14)) for d in (-0.28, 0.28)]
    return finish(b, 'samolyot', ex)


# ------------------------------------------------------------------ BOG' va SPORT
@model
def istiqlol():
    """Yangi O'zbekiston bog'i: Istiqlol monumenti — naqshli ustunlar bog'lami, tepada qanot yoygan tilla Humo (48 m)"""
    b = B(431); ex = []
    for i in range(5): b.cyl(0, 0, i * 0.24, (i + 1) * 0.24, 13 - i * 1.1, 'OqMar2' if i % 2 else 'GranitK', 16 if city.LOD else 40)
    b.cyl(0, 0, 1.2, 4.2, 5.2, 'GranitQ', 8, 4.8); b.cyl(0, 0, 4.2, 4.7, 5.3, 'OqMar', 8); c = ('Koshin', 'Koshin2', 'Koshin3')
    P8 = [(5.0 * cos(pi / 8 + pi / 4 * i), 5.0 * sin(pi / 8 + pi / 4 * i)) for i in range(8)]
    for p, r in zip(P8, P8[1:] + P8[:1]):
        g = Fr(b, p, r); mid = ((p[0] + r[0]) / 2, (p[1] + r[1]) / 2); g = g if g.n[0] * mid[0] + g.n[1] * mid[1] > 0 else Fr(b, r, p); koshin(g, 0.5, g.L - 0.5, 1.7, 3.7, 0.16, 1.3, c)
    for i in range(8):                                         # yuqoriga torayuvchi sakkiz pilon
        a = pi / 4 * i; ca, sa = cos(a), sin(a)
        for (r0, z0, w0), (r1, z1, w1) in zip(((3.6, 4.7, 1.05), (2.6, 14, 0.85), (2.1, 26, 0.72), (1.9, 34, 0.7)), ((2.6, 14, 0.85), (2.1, 26, 0.72), (1.9, 34, 0.7), (3.0, 37.5, 0.9))):
            for s, nn in ((1, 1), (-1, -1)): b.quad([(r0 * ca - sa * w0 * 0.5 * s, r0 * sa + ca * w0 * 0.5 * s, z0), (r1 * ca - sa * w1 * 0.5 * s, r1 * sa + ca * w1 * 0.5 * s, z1), (0.3 * ca - sa * w1 * 0.5 * s, 0.3 * sa + ca * w1 * 0.5 * s, z1), (0.3 * ca - sa * w0 * 0.5 * s, 0.3 * sa + ca * w0 * 0.5 * s, z0)], 'OqMar', (-sa * s, ca * s, 0))
            b.quad([(r0 * ca + sa * w0 * 0.5, r0 * sa - ca * w0 * 0.5, z0), (r0 * ca - sa * w0 * 0.5, r0 * sa + ca * w0 * 0.5, z0), (r1 * ca - sa * w1 * 0.5, r1 * sa + ca * w1 * 0.5, z1), (r1 * ca + sa * w1 * 0.5, r1 * sa - ca * w1 * 0.5, z1)], 'OqMar', (ca, sa, 0.05))
            if not city.LOD: q0 = 0.22; b.quad([((r0 + 0.03) * ca + sa * q0, (r0 + 0.03) * sa - ca * q0, z0 + 0.4), ((r0 + 0.03) * ca - sa * q0, (r0 + 0.03) * sa + ca * q0, z0 + 0.4), ((r1 + 0.03) * ca - sa * q0, (r1 + 0.03) * sa + ca * q0, z1 - 0.4), ((r1 + 0.03) * ca + sa * q0, (r1 + 0.03) * sa - ca * q0, z1 - 0.4)], 'Zarhal', (ca, sa, 0.05))
    for z in (14, 26): b.cyl(0, 0, z - 0.25, z + 0.25, 2.95 if z < 20 else 2.45, 'Zarhal', 8 if city.LOD else 24)
    b.cyl(0, 0, 37.5, 38.2, 3.4, 'Zarhal', 24); ex.append(aylana([(0.4, 0), (1.5, 0.6), (1.9, 1.6), (1.6, 2.7), (0.6, 3.4), (0.3, 3.8)], 'Zarhal', (0, 0, 38.2), 20))
    H = [ell((0, 0, 0), (0.75, 1.5, 0.75), (18, 0, 0)), q([(0, 1.1, 0.4), (0, 1.8, 1.1), (0, 2.1, 1.8)], 0.5, 0.3), ell((0, 2.25, 2.0), (0.34, 0.5, 0.34)), q([(0, 2.6, 2.0), (0, 3.05, 1.8)], 0.15, 0.04), q([(0, 2.05, 2.25), (0, 1.75, 2.8)], 0.08, 0.04)]
    for i in range(5): H.append(q([(0, -1.0, -0.2), ((i - 2) * 0.55, -2.6, -0.7), ((i - 2) * 0.95, -3.8, -0.9)], 0.24, 0.12))
    for s in (-1, 1):
        H += [q([(s * 0.4, 0.4, 0.4), (s * 2.4, 0.5, 2.0), (s * 4.6, 0.2, 2.9), (s * 6.6, -0.5, 3.1)], 0.46, 0.16)]
        for i in range(9): t = i / 8; x = 0.8 + 5.6 * t; H.append(q([(s * x, 0.3 - 0.6 * t, 0.7 + 2.3 * t ** 0.7), (s * (x + 0.5 + t), -1.2 - 0.5 * t, 0.1 + 2.0 * t), (s * (x + 0.8 + 1.7 * t), -2.6 + 0.5 * t, -0.5 + 1.9 * t)], 0.27, 0.12))
    ex.append(haykal(H, 'Zarhal', 0.09, 6500, 600, 1.15, (0, 0, 43.2)))
    return finish(b, 'istiqlol', ex)


@model
def sportmaydon():
    """basketbol maydoni 30 x 17, to'siq va ikki shchit"""
    b = B(433); b.box(-15, 15, -8.5, 8.5, 0, 0.08, 'Yugurish'); b.quad([(-14, -7.5, 0.1), (14, -7.5, 0.1), (14, 7.5, 0.1), (-14, 7.5, 0.1)], 'HumoK2', (0, 0, 1)); L = lambda x0, x1, f0, f1, z=0.115: b.quad([(x0, f0, z), (x1, f0, z), (x1, f1, z), (x0, f1, z)], 'Chiziq', (0, 0, 1)); ex = []
    for f in (-7.4, 7.3): L(-13.9, 13.9, f, f + 0.1)
    for x in (-13.9, 13.8, -0.05): L(x, x + 0.1, -7.4, 7.4)
    for s in (-1, 1):
        x0, x1 = sorted((s * 14, s * 8.2)); b.quad([(x0, -2.45, 0.108), (x1, -2.45, 0.108), (x1, 2.45, 0.108), (x0, 2.45, 0.108)], 'Orin4', (0, 0, 1)); b.box(s * 14.6 - 0.12, s * 14.6 + 0.12, -0.12, 0.12, 0, 3.4, 'Metall', 'TB'); a, c = sorted((s * 14.6, s * 13.0)); b.box(a, c, -0.08, 0.08, 3.2, 3.36, 'Metall', ''); b.box(s * 12.95 - 0.04, s * 12.95 + 0.04, -0.9, 0.9, 2.9, 4.0, 'Oq', '')
        ex.append(tube('h', [(s * 12.5 + 0.24 * cos(t), 0.24 * sin(t), 3.05) for t in [2 * pi * i / 12 for i in range(13)]], 0.025, M('MegaT'), 5)) if not city.LOD else None
    if not city.LOD:
        r = 1.8; [b.quad([(r * cos(a), r * sin(a), 0.12), (r * cos(c), r * sin(c), 0.12), ((r - 0.1) * cos(c), (r - 0.1) * sin(c), 0.12), ((r - 0.1) * cos(a), (r - 0.1) * sin(a), 0.12)], 'Chiziq', (0, 0, 1)) for a, c in [(2 * pi * i / 24, 2 * pi * (i + 1) / 24) for i in range(24)]]
    for x in range(-15, 16, 5): [b.box(x - 0.05, x + 0.05, f - 0.05, f + 0.05, 0, 3.0, 'YashilB', 'TB') for f in (-8.5, 8.5)]
    for f in (-8.5, 8.5): [b.box(-15, 15, f - 0.02, f + 0.02, z, z + 0.05, 'YashilB', '') for z in (0.5, 1.75, 2.95)]
    return finish(b, 'sportmaydon', ex)


@model
def hovuz():
    """ochiq suzish havzasi 32 x 16: yo'laklar, start tumbalari, shezlonglar"""
    b = B(435); b.box(-16, 16, -8, 8, 0, 0.35, 'Kafel2', 'T')
    for x0, x1, f0, f1 in ((-16, 16, -8, -5.5), (-16, 16, 5.5, 8), (-16, -13, -5.5, 5.5), (13, 16, -5.5, 5.5)): b.quad([(x0, f0, 0.35), (x1, f0, 0.35), (x1, f1, 0.35), (x0, f1, 0.35)], 'Kafel2', (0, 0, 1))
    b.quad([(-13, -5.5, 0.22), (13, -5.5, 0.22), (13, 5.5, 0.22), (-13, 5.5, 0.22)], 'Havza', (0, 0, 1))
    for i in range(1, 6): f = -5.5 + 11 * i / 6; [b.box(-13 + j * 1.3, -13 + j * 1.3 + 0.9, f - 0.06, f + 0.06, 0.22, 0.32, 'QizilB' if j % 2 else 'Oq', 'B') for j in range(20)] if not city.LOD else b.box(-13, 13, f - 0.06, f + 0.06, 0.22, 0.34, 'QizilB')
    for i in range(6): f = -5.5 + 11 * (i + 0.5) / 6; b.box(-14, -13.2, f - 0.3, f + 0.3, 0.35, 0.95, 'HumoK2')
    if not city.LOD:
        for i in range(7): x = -11 + i * 3.6; b.quad([(x, 6.0, 0.62), (x + 0.7, 6.0, 0.62), (x + 0.7, 7.2, 0.62), (x, 7.2, 0.62)], 'KokB', (0, 0, 1)); b.quad([(x, 7.2, 0.62), (x + 0.7, 7.2, 0.62), (x + 0.7, 7.7, 1.05), (x, 7.7, 1.05)], 'KokB', (0, -1, 1)); b.box(x, x + 0.7, 6.0, 7.2, 0.35, 0.6, 'Oq')
        for x in (-9, 1.8, 9): b.cyl(x, 7.0, 0.35, 2.7, 0.04, 'Metall', 5); b.cyl(x, 7.0, 2.5, 3.1, 1.4, 'SariqB', 8, 0.05); b.cyl(x, 7.0, 2.49, 2.5, 1.4, 'SariqB', 8)
    return finish(b, 'hovuz')


if __name__ == '__main__':
    city.run(MODELS)
