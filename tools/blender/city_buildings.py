# Shahar binolari: panel5, panel9, yangiuy, ofis, minora, hovli1, hovli2
#   bash tools/blender/cb.sh city_buildings.py panel5,panel9 yangiuy,ofis ...
# city.py bilan bir xil qoidalar (metr, z=0, oldi +f). Yuzlar qo'lda yig'iladi (bpy.ops'siz) — tez va tejamkor:
# ko'rinmaydigan orqa/ich yuzlar umuman yaratilmaydi, derazalar devorga haqiqiy chuqurlik bilan o'yilgan.
# Kalit materiallar: 'paint' (devor, o'yinda rang beriladi), 'win' (deraza), 'winlit' (tunda yonadigan deraza).
import bpy, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city
from city import mat, link

MODELS = {}


def model(fn):
    MODELS[fn.__name__] = fn
    return fn


C = {'paint': '#d6c8b0', 'win': '#54697b', 'winlit': '#54697b', 'Chok': '#6f675b', 'Oq': '#ece9e1', 'Rom': '#e9e7e0', 'RomQ': '#2f343a',
     'Beton': '#b9b2a5', 'Sokol': '#7d776c', 'Tom': '#5a5752', 'Kok': '#4a9cc4', 'Och': '#a9d3e3', 'Sariq': '#d9b03e', 'Qora': '#24272b', 'Temir': '#8b9197',
     'Eshik': '#5b4330', 'Vishnya': '#7c2f33', 'Kul': '#4d545c', 'Feruza': '#1f9e9b', 'Oltin': '#d3a23c', 'Shifer': '#85847e', 'Cherepitsa': '#a4553b',
     'Gisht': '#b98a62', 'Yogoch': '#8a5a33', 'Loy': '#d9c7a2', 'Kir1': '#d2574b', 'Kir2': '#f3f1ea', 'Kir3': '#4f7fb5', 'Barg': '#5b8a3c', 'Barg2': '#6f9d48', 'Yol': '#a8a294'}


class B:
    def __init__(s, seed=1):
        s.v = []; s.f = []; s.m = []; s.t = []; s.slots = []; s.R = random.Random(seed)

    def quad(s, pts, m, n=None, tint=1.0):
        """pts: (x, f, z); n — tashqi yo'nalish (x, f, z): tartib noto'g'ri bo'lsa ag'dariladi"""
        P = [Vector((p[0], -p[1], p[2])) for p in pts]
        if n is not None:
            N = Vector((n[0], -n[1], n[2])); k = (P[1] - P[0]).cross(P[2] - P[0])
            if k.length < 1e-9 and len(P) > 3: k = (P[2] - P[0]).cross(P[3] - P[0])
            if k.dot(N) < 0: P.reverse()
        i = len(s.v); s.v += P; s.f.append(tuple(range(i, i + len(P))))
        if m not in s.slots: s.slots.append(m)
        s.m.append(s.slots.index(m)); s.t.append(tint)

    def box(s, x0, x1, f0, f1, z0, z1, m, skip='B', tint=1.0):
        a, b, c, d = (x0, f0), (x1, f0), (x1, f1), (x0, f1)
        for key, p, q, n in (('K', a, b, (0, -1, 0)), ('R', b, c, (1, 0, 0)), ('F', d, c, (0, 1, 0)), ('L', a, d, (-1, 0, 0))):
            if key not in skip: s.quad([(*p, z0), (*q, z0), (*q, z1), (*p, z1)], m, n, tint)
        if 'T' not in skip: s.quad([(*a, z1), (*b, z1), (*c, z1), (*d, z1)], m, (0, 0, 1), tint)
        if 'B' not in skip: s.quad([(*a, z0), (*b, z0), (*c, z0), (*d, z0)], m, (0, 0, -1), tint)

    def cyl(s, x, f, z0, z1, r, m, n=10, r1=None, cap=True):
        if city.LOD: n = min(n, 5)
        r1 = r if r1 is None else r1
        P = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
        for k in range(n):
            a, b = P[k], P[(k + 1) % n]
            s.quad([(x + a[0] * r, f + a[1] * r, z0), (x + b[0] * r, f + b[1] * r, z0), (x + b[0] * r1, f + b[1] * r1, z1), (x + a[0] * r1, f + a[1] * r1, z1)], m, (a[0] + b[0], a[1] + b[1], 0))
        if cap: s.quad([(x + a[0] * r1, f + a[1] * r1, z1) for a in P], m, (0, 0, 1))
        if cap and z0 > 2.0: s.quad([(x + a[0] * r, f + a[1] * r, z0) for a in P], m, (0, 0, -1))   # balanddagi halqalarning tagi ko'rinadi

    def obj(s, name):
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f)
        for m in s.slots: me.materials.append(mat(m, C[m]))
        ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
        for i, p in enumerate(me.polygons):
            p.material_index = s.m[i]; t = s.t[i]
            for li in p.loop_indices: ca.data[li].color = (t, t, t, 1)
        o = link(bpy.data.objects.new(name, me)); o['tint'] = 1
        return o


class Fr:
    """fasad tekisligi: boshlanish nuqtasi (x, f), yo'nalish (dx, df) uzunlik bo'ylab; n — tashqariga"""
    def __init__(s, b, p, q):
        s.b = b; s.o = p; L = math.hypot(q[0] - p[0], q[1] - p[1]); s.L = L
        s.u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L); s.n = (s.u[1], -s.u[0])   # soat miliga teskari kontur uchun tashqari

    def P(s, u, v, w): return (s.o[0] + s.u[0] * u + s.n[0] * w, s.o[1] + s.u[1] * u + s.n[1] * w, v)

    def rect(s, u0, u1, v0, v1, w, m, t=1.0):
        s.b.quad([s.P(u0, v0, w), s.P(u1, v0, w), s.P(u1, v1, w), s.P(u0, v1, w)], m, (*s.n, 0), t)

    def box(s, u0, u1, v0, v1, w0, w1, m, skip='', t=1.0):
        """F old, L/R yon, T ust, B tag (orqasi yo'q)"""
        U, N = s.u, s.n
        if 'F' not in skip: s.rect(u0, u1, v0, v1, w1, m, t)
        if 'L' not in skip: s.b.quad([s.P(u0, v0, w0), s.P(u0, v0, w1), s.P(u0, v1, w1), s.P(u0, v1, w0)], m, (-U[0], -U[1], 0), t)
        if 'R' not in skip: s.b.quad([s.P(u1, v0, w0), s.P(u1, v0, w1), s.P(u1, v1, w1), s.P(u1, v1, w0)], m, (U[0], U[1], 0), t)
        if 'T' not in skip: s.b.quad([s.P(u0, v1, w0), s.P(u1, v1, w0), s.P(u1, v1, w1), s.P(u0, v1, w1)], m, (0, 0, 1), t)
        if 'B' not in skip: s.b.quad([s.P(u0, v0, w0), s.P(u1, v0, w0), s.P(u1, v0, w1), s.P(u0, v0, w1)], m, (0, 0, -1), t)

    def bar(s, u0, v0, u1, v1, wd, w0, w1, m):
        L = math.hypot(u1 - u0, v1 - v0); a, b = -(v1 - v0) / L * wd / 2, (u1 - u0) / L * wd / 2
        s.b.quad([s.P(u0 + a, v0 + b, w1), s.P(u1 + a, v1 + b, w1), s.P(u1 - a, v1 - b, w1), s.P(u0 - a, v0 - b, w1)], m, (*s.n, 0))
        if city.LOD: return
        for k in (1, -1):
            s.b.quad([s.P(u0 + a * k, v0 + b * k, w0), s.P(u1 + a * k, v1 + b * k, w0), s.P(u1 + a * k, v1 + b * k, w1), s.P(u0 + a * k, v0 + b * k, w1)], m, (s.u[0] * a * k, s.u[1] * a * k, b * k))

    # ---- deraza: devorga o'yilgan, reveal + rom + tokcha
    def window(s, u0, u1, v0, v1, wall, rom='Rom', d=0.18, lit=0.3, mull=1, transom=True, sill=True, w=0.0):
        R = s.b.R; g = 'winlit' if R.random() < lit else 'win'; t = R.uniform(0.72, 1.25)
        if city.LOD:
            s.rect(u0, u1, v0, v1, w, g, t); return
        n = (*s.n, 0); U = s.u
        q = s.b.quad; P = s.P; e = w - d
        q([P(u0, v0, w), P(u0, v1, w), P(u0, v1, e), P(u0, v0, e)], wall, (U[0], U[1], 0), 0.92)
        q([P(u1, v0, w), P(u1, v1, w), P(u1, v1, e), P(u1, v0, e)], wall, (-U[0], -U[1], 0), 0.92)
        q([P(u0, v1, w), P(u1, v1, w), P(u1, v1, e), P(u0, v1, e)], wall, (0, 0, -1), 0.8)
        q([P(u0, v0, w), P(u1, v0, w), P(u1, v0, e), P(u0, v0, e)], wall, (0, 0, 1), 1)
        s.rect(u0, u1, v0, v1, e, g, t)
        k = 0.07; z = e + 0.03
        s.rect(u0, u1, v0, v0 + k, z, rom); s.rect(u0, u1, v1 - k, v1, z, rom); s.rect(u0, u0 + k, v0 + k, v1 - k, z, rom); s.rect(u1 - k, u1, v0 + k, v1 - k, z, rom)
        for i in range(1, mull + 1):
            c = u0 + (u1 - u0) * i / (mull + 1); s.rect(c - k / 2, c + k / 2, v0 + k, v1 - k, z, rom)
        if transom: c = v1 - (v1 - v0) * 0.28; s.rect(u0 + k, u1 - k, c - k / 2, c + k / 2, z + 0.002, rom)
        if sill: s.box(u0 - 0.06, u1 + 0.06, v0 - 0.06, v0, w, w + 0.09, 'Oq', 'B' if False else '')

    def holes(s, u0, u1, v0, v1, hs, wall, w=0.0, t=1.0):
        """[u0..u1]x[v0..v1] devori, ichida bir qatorda turgan teshiklar hs = [(a, b, c, d)] (bir xil c, d emas bo'lsa ham bo'ladi)"""
        if city.LOD and hs and len({(c, d) for _, _, c, d in hs}) == 1:   # bir xil balandlik: yaxlit tasmalar
            c, d = hs[0][2:]; x = u0
            if c > v0 + 1e-4: s.rect(u0, u1, v0, c, w, wall, t)
            if d < v1 - 1e-4: s.rect(u0, u1, d, v1, w, wall, t)
            for a, b, _, _ in sorted(hs) + [(u1, u1, 0, 0)]:
                if a > x + 1e-4: s.rect(x, a, c, d, w, wall, t)
                x = b
            return
        x = u0
        for a, b, c, d in sorted(hs):
            if a > x + 1e-4: s.rect(x, a, v0, v1, w, wall, t)
            if c > v0 + 1e-4: s.rect(a, b, v0, c, w, wall, t)
            if d < v1 - 1e-4: s.rect(a, b, d, v1, w, wall, t)
            x = b
        if x < u1 - 1e-4: s.rect(x, u1, v0, v1, w, wall, t)


def outline(hx, hf):   # soat miliga teskari (ustdan, x o'ngga, f yuqoriga): n tashqariga qaraydi
    return [(-hx, hf), (hx, hf), (hx, -hf), (-hx, -hf)][::-1]


def frames(b, hx, hf):
    """old (+f), o'ng (+x), orqa (-f), chap (-x)"""
    p = {'F': ((hx, hf), (-hx, hf)), 'R': ((hx, -hf), (hx, hf)), 'K': ((-hx, -hf), (hx, -hf)), 'L': ((-hx, hf), (-hx, -hf))}
    out = {}
    for k, (a, c) in p.items():
        fr = Fr(b, a, c); want = {'F': (0, 1), 'R': (1, 0), 'K': (0, -1), 'L': (-1, 0)}[k]
        if fr.n[0] * want[0] + fr.n[1] * want[1] < 0: fr = Fr(b, c, a)
        out[k] = fr
    return out


# ------------------------------------------------------------------ umumiy detallar
def kond(fr, u, v, w=0.0):
    if city.LOD: return
    fr.box(u - 0.40, u + 0.40, v, v + 0.55, w, w + 0.30, 'Rom'); fr.rect(u - 0.30, u + 0.12, v + 0.07, v + 0.48, w + 0.303, 'Temir', 0.6)


def panjara(fr, u0, u1, v0, v1, w):
    """zinapoya panjarasi: X va romb naqshi — Toshkent panelkalarining belgisi"""
    k = 0.10; a, b = w, w + 0.16
    fr.bar(u0, v0, u1, v1, k, a, b, 'Oq'); fr.bar(u0, v1, u1, v0, k, a, b, 'Oq')
    if city.LOD: return
    cu, cv = (u0 + u1) / 2, (v0 + v1) / 2; du, dv = (u1 - u0) * 0.27, (v1 - v0) * 0.27
    for p, q in (((cu, cv + dv), (cu + du, cv)), ((cu + du, cv), (cu, cv - dv)), ((cu, cv - dv), (cu - du, cv)), ((cu - du, cv), (cu, cv + dv))): fr.bar(*p, *q, k * 0.8, a, b + 0.01, 'Oq')
    fr.box(u0, u1, v1 - 0.09, v1 + 0.05, a, b + 0.03, 'Oq'); fr.box(u0 - 0.06, u0 + 0.06, v0, v1, a, b + 0.03, 'Oq', 'TB'); fr.box(u1 - 0.06, u1 + 0.06, v0, v1, a, b + 0.03, 'Oq', 'TB')


def balkon(fr, u0, u1, v0, fh, kind, col, w=0.0, D=1.0):
    """v0 — pol sathi. kind: 'oyna' (yopilgan lojiya) | 'ochiq'"""
    R = fr.b.R
    fr.box(u0, u1, v0 - 0.14, v0, w, w + D, 'Beton')
    fr.box(u0, u1, v0, v0 + 1.0, w, w + D, col, 'B' if kind == 'ochiq' else 'TB')
    if city.LOD:
        if kind == 'oyna': fr.box(u0, u1, v0 + 1.0, v0 + fh - 0.3, w, w + D, 'winlit' if R.random() < 0.3 else 'win', 'B')
        return
    fr.box(u0 - 0.03, u1 + 0.03, v0 + 1.0, v0 + 1.06, w, w + D + 0.04, 'Oq', '')
    if kind == 'oyna':
        g = 'winlit' if R.random() < 0.35 else 'win'; t = R.uniform(0.8, 1.2); top = v0 + fh - 0.36
        fr.box(u0 + 0.03, u1 - 0.03, v0 + 1.06, top, w, w + D - 0.05, g, 'TB', t)
        fr.box(u0, u1, top, top + 0.12, w, w + D, 'Rom', '')
        n = max(3, int((u1 - u0) / 0.75))
        for i in range(n + 1):
            c = u0 + (u1 - u0) * i / n; c = min(max(c, u0 + 0.035), u1 - 0.035); fr.rect(c - 0.035, c + 0.035, v0 + 1.06, top, w + D - 0.02, 'Rom')
        fr.rect(u0, u1, v0 + 1.95, v0 + 2.01, w + D - 0.018, 'Rom')
    elif R.random() < 0.6:                       # kir ilingan arqon
        u = u0 + 0.25; y = v0 + 1.62
        fr.rect(u0 + 0.1, u1 - 0.1, y, y + 0.02, w + D + 0.22, 'Qora')
        while u < u1 - 0.6:
            k = R.uniform(0.3, 0.6); fr.box(u, u + k, y - R.uniform(0.45, 0.85), y, w + D + 0.20, w + D + 0.22, R.choice(['Kir1', 'Kir2', 'Kir3', 'Kir2']), 'TB'); u += k + R.uniform(0.05, 0.4)


def yulduz(fr, u, v, r, w, c1, c2, c3):
    """8 qirrali yulduz (girih) — ikki kvadrat"""
    k = 0.16 if city.LOD else 0.02
    q = lambda a0, rr, ww, m: fr.b.quad([fr.P(u + rr * math.cos(math.radians(a0 + 90 * i)), v + rr * math.sin(math.radians(a0 + 90 * i)), ww) for i in range(4)], m, (*fr.n, 0))
    q(45, r, w + k, c1); q(0, r, w + k * 1.5, c1)
    if city.LOD: return
    q(45, r * 0.62, w + k * 2.2, c2); q(0, r * 0.62, w + k * 2.8, c2); q(45, r * 0.30, w + k * 3.6, c3)


def tom(b, hx, hf, z, par='Beton', ph=0.6, lift=0, seed=3):
    """tekis tom: parapet, shaxtalar, antennalar"""
    R = random.Random(seed); k = 0.28
    b.quad([(-hx + k, -hf + k, z + 0.02), (hx - k, -hf + k, z + 0.02), (hx - k, hf - k, z + 0.02), (-hx + k, hf - k, z + 0.02)], 'Tom', (0, 0, 1))
    for x0, x1, f0, f1 in ((-hx, hx, hf - k, hf), (-hx, hx, -hf, -hf + k), (-hx, -hx + k, -hf + k, hf - k), (hx - k, hx, -hf + k, hf - k)): b.box(x0, x1, f0, f1, z, z + ph, par, 'B')
    for i in range(lift):
        x = (i - (lift - 1) / 2) * hx * 1.0; b.box(x - 1.7, x + 1.7, -1.6, 1.6, z, z + 2.5, 'Beton'); b.box(x - 1.9, x + 1.9, -1.8, 1.8, z + 2.5, z + 2.65, 'Tom', '')
        if not city.LOD: b.box(x - 0.45, x + 0.45, 1.6, 1.63, z, z + 2.0, 'Eshik', 'BK')
    if city.LOD: return
    for i in range(5):
        x, f = R.uniform(-hx * 0.8, hx * 0.8), R.choice([-1, 1]) * R.uniform(0.45, 0.65) * hf; b.box(x - 0.35, x + 0.35, f - 0.3, f + 0.3, z, z + 1.0, 'Beton'); b.box(x - 0.45, x + 0.45, f - 0.4, f + 0.4, z + 1.05, z + 1.12, 'Temir', '')
    for i in range(3):
        x, f = R.uniform(-hx * 0.85, hx * 0.85), R.uniform(-hf * 0.6, hf * 0.6); b.box(x - 0.02, x + 0.02, f - 0.02, f + 0.02, z, z + 2.4, 'Qora')
        for j in range(4): b.box(x - 0.45 + j * 0.05, x + 0.45 - j * 0.05, f - 0.012, f + 0.012, z + 1.7 + j * 0.17, z + 1.725 + j * 0.17, 'Qora', '')


def podyezd(fr, u, v=0.0):
    fr.box(u - 1.5, u + 1.5, 2.55, 2.72, 0, 1.6, 'Beton'); fr.rect(u - 0.75, u + 0.75, 0.1, 2.2, 0.05, 'Eshik')
    if city.LOD: return
    for k in (-1.35, 1.35): fr.box(u + k - 0.09, u + k + 0.09, 0, 2.55, 1.35, 1.53, 'Beton', 'TB')
    fr.box(u - 1.3, u + 1.3, 0, 0.12, 0, 1.5, 'Sokol', 'B'); fr.rect(u - 0.03, u + 0.03, 0.1, 2.2, 0.06, 'Qora'); fr.rect(u - 0.62, u - 0.12, 1.2, 1.9, 0.06, 'win'); fr.rect(u + 0.12, u + 0.62, 1.2, 1.9, 0.06, 'win')
    fr.box(u + 1.7, u + 2.9, 0.38, 0.46, 0.5, 0.95, 'Yogoch', ''); fr.box(u + 1.8, u + 1.9, 0, 0.38, 0.55, 0.9, 'Beton', 'TB'); fr.box(u + 2.7, u + 2.8, 0, 0.38, 0.55, 0.9, 'Beton', 'TB')


def panelka(floors, seed, mozaika):
    b = B(seed); R = b.R; hx, hf = 14.0, 5.5; fh = 3.0; H = floors * fh; F = frames(b, hx, hf); cw = 4.0; cols = 7
    stair = (2, 4)
    for key in 'FK':
        fr = F[key]
        for fl in range(floors):
            v = fl * fh; hs = []; jobs = []
            for c in range(cols):
                u = c * cw
                if c in stair and key == 'K':       # panjarali zinapoya
                    a, z = u + 0.85, u + cw - 0.85; hs.append((a, z, v + (0 if fl else 2.75), v + fh)) if fl else None
                    if fl: jobs.append(('p', a, z))
                elif key == 'F' and c % 2 == 1:      # balkon ustuni
                    hs.append((u + 1.3, u + 2.7, v + 0.1 if fl else v + 1.0, v + 2.35)); jobs.append(('b', u, 0))
                else:
                    hs += [(u + 0.5, u + 1.75, v + 0.95, v + 2.4), (u + 2.25, u + 3.5, v + 0.95, v + 2.4)] if (c + (key == 'K')) % 2 else [(u + 1.05, u + 2.95, v + 0.95, v + 2.4)]
            fr.holes(0, 2 * hx, v, v + fh, hs, 'paint')
            for a, z, lo, hi in hs:
                if (a, z) in [(j[1], j[2]) for j in jobs if j[0] == 'p']:
                    fr.rect(a, z, lo, hi, -0.35 if not city.LOD else 0, 'Kul', 0.55)
                    if not city.LOD:
                        for s0, s1, d in ((a, a, 1), (z, z, -1)): b.quad([fr.P(s0, lo, 0), fr.P(s0, hi, 0), fr.P(s0, hi, -0.35), fr.P(s0, lo, -0.35)], 'Beton', (fr.u[0] * d, fr.u[1] * d, 0))
                    panjara(fr, a, z, lo, hi, 0.0 if not city.LOD else 0.1)
                else:
                    fr.window(a, z, lo, hi, 'paint', R.choice(['Rom', 'Rom', 'Rom', 'Yogoch']), mull=2 if z - a > 1.6 else 1)
                    if R.random() < 0.16 and not (key == 'F' and lo < v + 0.5): kond(fr, (a + z) / 2, lo - 0.72)
            for j in jobs:
                if j[0] == 'b' and fl: balkon(fr, j[1] + 0.35, j[1] + cw - 0.35, v, fh, 'oyna' if R.random() < 0.6 else 'ochiq', R.choice(['Beton', 'Beton', 'Sariq', 'Och']) if floors > 5 else R.choice(['Beton', 'Beton', 'Oq']))
        if key == 'K':
            for c in stair: podyezd(fr, c * cw + cw / 2)
    for key in 'RL':                                 # yon devor
        fr = F[key]; W = 2 * hf
        for fl in range(floors):
            v = fl * fh
            if mozaika:
                hs = [(0.9, 2.1, v + 0.95, v + 2.4), (W - 2.1, W - 0.9, v + 0.95, v + 2.4)]
                fr.holes(0, W, v, v + fh, hs, 'paint'); [fr.window(*h, 'paint') for h in hs]
            else:                                    # 9 qavatli: sariq-ko'k lojiya tasmasi
                fr.rect(0, W, v, v + fh, 0, 'paint')
                for a, z in ((0.5, W / 2 - 0.2), (W / 2 + 0.2, W - 0.5)):
                    if fl: balkon(fr, a, z, v, fh, 'oyna', R.choice(['Sariq', 'Sariq', 'Och', 'Beton']), D=0.8)
        if mozaika:                                  # girih mozaikasi
            z0 = 0 if city.LOD else 0.015
            fr.box(2.9, W - 2.9, 1.2, H - 0.9, 0, 0.05 if not city.LOD else 0.1, 'Och', 'B' if not city.LOD else 'TBLR')
            n = floors - 1; s = (H - 2.1) / n
            for i in range(n):
                yulduz(fr, W / 2, 1.2 + s * (i + 0.5), s * 0.47, 0.05 if not city.LOD else 0.1, 'Kok' if i % 2 else 'Feruza', 'Oq', 'Oltin')
                if not city.LOD:
                    for k in (-1, 1): yulduz(fr, W / 2 + k * 2.05, 1.2 + s * (i + 0.5) + s * 0.5 * (1 if i < n - 1 else -1), s * 0.16, 0.05, 'Oltin', 'Oq', 'Kok')
    if not city.LOD:                                 # panel choklari
        for key in 'FKRL':
            fr = F[key]
            for fl in range(1, floors): fr.rect(0, fr.L, fl * fh - 0.035, fl * fh + 0.035, 0.018, 'Chok')
            for c in range(1, int(round(fr.L / cw))): fr.rect(c * fr.L / round(fr.L / cw) - 0.03, c * fr.L / round(fr.L / cw) + 0.03, 0, H, 0.018, 'Chok')
    for key in 'FKRL':                               # sokol va tepadagi ko'k friz (shamollatish teshiklari bilan)
        fr = F[key]; fr.box(-0.05, fr.L + 0.05, 0, 0.55, 0, 0.06, 'Sokol', 'B'); fr.box(-0.08, fr.L + 0.08, H - 0.12, H + 0.85, 0, 0.08, 'Kok' if floors > 5 else 'Oq', '')
        if not city.LOD:
            n = int(fr.L / 1.0); [fr.rect((i + 0.5) * fr.L / n - 0.13, (i + 0.5) * fr.L / n + 0.13, H + 0.2, H + 0.46, 0.10, 'Qora') for i in range(n)]
            fr.box(-0.1, fr.L + 0.1, H + 0.85, H + 0.95, -0.2, 0.14, 'Oq', '')
    tom(b, hx, hf, H + 0.25, 'Beton', 0.6, 2 if floors > 5 else 0, seed)
    return b


@model
def panel5(): return panelka(5, 11, True).obj('panel5')


@model
def panel9(): return panelka(9, 23, False).obj('panel9')


@model
def yangiuy():
    """yangi turar joy (24 x 12 x 18): vitrinali 1-qavat, och va vishnya panellar, shisha ustunlar"""
    b = B(31); R = b.R; hx, hf = 12.0, 6.0; fh = 3.0; fl0 = 3.3; n = 5; H = fl0 + (n) * 2.94; F = frames(b, hx, hf); fh = 2.94
    pat = {'F': 'PAGPPGAP', 'K': 'PBAPPABP', 'R': 'PGGP', 'L': 'PGGP'}
    for key, fr in F.items():
        cw = fr.L / len(pat[key])
        # 1-qavat: do'kon vitrinalari
        shop = key in 'FRL'
        if shop:
            fr.rect(0, fr.L, 0, 0.35, 0, 'Kul'); fr.rect(0, fr.L, 2.75, fl0, 0, 'Kul')
            m = len(pat[key])
            for c in range(m):
                a, z = c * cw + 0.22, (c + 1) * cw - 0.22; fr.rect(c * cw, a, 0.35, 2.75, 0, 'Kul'); fr.rect(z, (c + 1) * cw, 0.35, 2.75, 0, 'Kul'); fr.window(a, z, 0.35, 2.75, 'Kul', 'RomQ', 0.25, 0.75, 1, True, False)
            fr.box(-0.6, fr.L + 0.6, 2.98, 3.16, 0, 1.15, 'Kul', '')
            if key == 'F' and not city.LOD:
                for c, col in ((0, 'Vishnya'), (2, 'Feruza'), (4, 'Oltin'), (6, 'Kok')): fr.box(c * cw + 0.5, c * cw + cw * 2 - 0.5, 3.2, 3.85, 0.9, 1.05, col, ''); fr.rect(c * cw + 1.1, c * cw + cw * 2 - 1.1, 3.43, 3.62, 1.056, 'Oq')
        else:
            hs = [(c * cw + 0.8, c * cw + cw - 0.8, 1.0, 2.5) for c in range(8) if c not in (2, 5)]; fr.holes(0, fr.L, 0, fl0, hs, 'Kul'); [fr.window(*h, 'Kul', 'RomQ') for h in hs]
            for c in (2, 5): podyezd(fr, c * cw + cw / 2)
        for fl in range(n):
            v = fl0 + fl * fh; hs = {'P': [], 'A': [], 'B': []}
            for c, k in enumerate(pat[key]):
                a, z = c * cw, (c + 1) * cw; wall = {'P': 'paint', 'A': 'Vishnya', 'B': 'paint', 'G': 'Kul'}[k]
                if k == 'G':                         # uzluksiz shisha ustun
                    w = 0.35
                    fr.rect(a, z, v, v + 0.5, w, 'Kul', 1.1); g = 'winlit' if R.random() < 0.3 else 'win'
                    fr.rect(a, z, v + 0.5, v + fh, w, g, R.uniform(0.75, 1.0))
                    if not city.LOD:
                        for i in range(4): x = a + (z - a) * i / 3; x = min(max(x, a + 0.05), z - 0.05); fr.box(x - 0.05, x + 0.05, v, v + fh, w, w + 0.09, 'RomQ', 'TB')
                        fr.rect(a, z, v + 1.35, v + 1.42, w + 0.02, 'RomQ')
                    continue
                h = (a + 0.62, z - 0.62, v + (0.15 if k == 'B' else 0.85), v + 2.4); fr.holes(a, z, v, v + fh, [h], wall); fr.window(*h, wall, 'RomQ', 0.2, 0.3, 1, False)
                if k == 'A' and not city.LOD:        # panel choki
                    for i in range(1, 4): fr.rect(a, z, v + i * fh / 4 - 0.012, v + i * fh / 4 + 0.012, 0.012, 'Qora') if False else None
                if k == 'B': balkon(fr, a + 0.2, z - 0.2, v, fh, 'ochiq', 'Kul', D=1.2)
                elif R.random() < 0.18: kond(fr, (a + z) / 2, v + 0.08)
                if k == 'P' and fl == n - 1 and key == 'F' and not city.LOD: fr.box(a + 0.5, z - 0.5, v + 2.5, v + 2.6, 0, 0.2, 'Oq', '')
        for c, k in enumerate(pat[key]):             # shisha ustunning yonlari
            if k == 'G':
                a, z = c * cw, (c + 1) * cw
                for x, d in ((a, -1), (z, 1)): b.quad([fr.P(x, fl0, 0), fr.P(x, fl0, 0.35), fr.P(x, H, 0.35), fr.P(x, H, 0)], 'Kul', (fr.u[0] * d, fr.u[1] * d, 0))
                b.quad([fr.P(a, fl0, 0), fr.P(z, fl0, 0), fr.P(z, fl0, 0.35), fr.P(a, fl0, 0.35)], 'Kul', (0, 0, -1))
        fr.box(-0.55, fr.L + 0.55, H - 0.05, H + 0.35, 0, 0.75, 'Kul', ''); fr.box(-0.1, fr.L + 0.1, H + 0.35, H + 1.0, -0.2, 0.1, 'Kul', '', 1.15)
    tom(b, hx, hf, H + 0.4, 'Kul', 0.5, 1, 5)
    return b.obj('yangiuy')


def shisha_fasad(b, pts, z0, floors, fh, step=1.6, lit=0.35, fin=0.22, span='Kul', litrow=True):
    """uzluksiz shisha devor (kontur bo'ylab); fin — tik qovurg'a chuqurligi"""
    R = b.R; H = z0 + floors * fh
    rowlit = [R.uniform(0.05, 0.8) if litrow else lit for _ in range(floors)]
    for p, q in zip(pts, pts[1:] + pts[:1]):
        fr = Fr(b, p, q)
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if fr.n[0] * mid[0] + fr.n[1] * mid[1] < 0: fr = Fr(b, q, p)
        n = max(1, int(round(fr.L / step))); m = n if not city.LOD else max(1, n // 3)
        for fl in range(floors):
            v = z0 + fl * fh; fr.rect(0, fr.L, v, v + fh * 0.24, 0.03 if not city.LOD else 0, span)
            for c in range(m): fr.rect(c * fr.L / m, (c + 1) * fr.L / m, v + fh * 0.24, v + fh, 0, 'winlit' if R.random() < rowlit[fl] else 'win', R.uniform(0.82, 1.12))
        if not city.LOD:
            for c in range(n + (fr.L > 3)): x = min(max(c * fr.L / n, 0.04), fr.L - 0.04); fr.box(x - 0.04, x + 0.04, z0, H, 0, fin, 'Temir', 'TB')
    return H


@model
def ofis():
    """biznes markaz (16 x 13 x 22)"""
    b = B(41); hx, hf = 8.0, 6.5; F = frames(b, hx, hf)
    # lobbi: ichkariga olingan, ustunlar
    hx1, hf1 = hx - 0.9, hf - 0.9
    for key, fr in frames(b, hx1, hf1).items():
        n = 5; cw = fr.L / n; fr.rect(0, fr.L, 0, 0.2, 0, 'Sokol'); fr.rect(0, fr.L, 3.6, 4.2, 0, 'Kul')
        for c in range(n): fr.window(c * cw + 0.04, (c + 1) * cw - 0.04, 0.2, 3.6, 'Kul', 'RomQ', 0.02, 0.9, 1, True, False)
    b.quad([(-hx, -hf, 4.2), (hx, -hf, 4.2), (hx, hf, 4.2), (-hx, hf, 4.2)], 'Oq', (0, 0, -1))
    for x in (-hx + 0.35, -hx / 3, hx / 3, hx - 0.35):
        for f in (-hf + 0.35, hf - 0.35): b.box(x - 0.28, x + 0.28, f - 0.28, f + 0.28, 0, 4.2, 'Oq', 'TB')
    b.box(-3.0, 3.0, hf1, hf + 1.6, 3.3, 3.5, 'Kul', ''); b.box(-2.2, 2.2, hf1, hf + 1.2, 0, 0.14, 'Sokol')
    H = shisha_fasad(b, [(-hx, -hf), (hx, -hf), (hx, hf), (-hx, hf)], 4.2, 5, 3.4, 1.6)
    # toshli burchak hajmi (o'yinda rang beriladi)
    for key, a, z in (('F', 0, 3.2), ('R', 9.8, 13.0)) if False else (('F', 0, 3.2),):
        fr = F[key]; fr.box(a - 0.0, z, 4.2, H + 1.2, 0, 0.55, 'paint', 'B')
        if not city.LOD:
            for fl in range(5): fr.window(a + 0.7, z - 0.7, 4.2 + fl * 3.4 + 1.0, 4.2 + fl * 3.4 + 2.7, 'paint', 'RomQ', 0.02, 0.4, 0, False, False, 0.58)
    for key, fr in F.items(): fr.box(-0.12, fr.L + 0.12, H, H + 0.8, -0.2, 0.12, 'Kul', '')
    tom(b, hx, hf, H + 0.1, 'Kul', 0.6, 0, 9)
    b.box(-4.0, 3.0, -3.0, 2.0, H, H + 2.2, 'Temir')
    if not city.LOD:
        for i in range(3): b.cyl(-2.6 + i * 2.1, -0.5, H + 2.2, H + 2.6, 0.75, 'Kul', 14)
        for i in range(12): b.box(-4.05, 3.05, -3.05, 2.05, H + 0.25 + i * 0.16, H + 0.30 + i * 0.16, 'Kul', 'TB')
    return b.obj('ofis')


@model
def minora():
    """osmono'par (16 x 16 x 88 m birlik model; o'yinda o'lchamga cho'ziladi): yumaloq burchaklar, pog'onali tepa"""
    b = B(53)
    def kontur(h, r, n):
        out = []
        for cx, cy, a0 in ((h - r, h - r, 0), (-h + r, h - r, 90), (-h + r, -h + r, 180), (h - r, -h + r, 270)):
            for i in range(n + 1): a = math.radians(a0 + 90 * i / n); out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        return out
    n = 2 if city.LOD else 5
    b_h = 5.0; pts = kontur(7.2, 2.2, n)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        fr = Fr(b, p, q); m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        if fr.n[0] * m[0] + fr.n[1] * m[1] < 0: fr = Fr(b, q, p)
        k = max(1, int(fr.L / 2.4))
        for c in range(k): fr.rect(c * fr.L / k + 0.05, (c + 1) * fr.L / k - 0.05, 0, b_h, 0, 'winlit', 0.95)
    for i in range(4):
        a = math.radians(45 + 90 * i); b.box(8.6 * math.cos(a) - 0.4, 8.6 * math.cos(a) + 0.4, 8.6 * math.sin(a) - 0.4, 8.6 * math.sin(a) + 0.4, 0, b_h, 'Oq', 'TB')
    top = lambda P, z, m, up=1: b.quad([(x, f, z) for x, f in P], m, (0, 0, up))
    P0 = kontur(8.0, 2.4, n); top(P0, b_h, 'Oq', -1)
    b.box(-3.2, 3.2, 7.0, 10.2, 3.6, 3.85, 'Kul', '')
    H1 = shisha_fasad(b, P0, b_h, 17, 3.6, 1.6, fin=0.18); top(P0, H1, 'Tom')
    P1 = kontur(6.8, 2.2, n); H2 = shisha_fasad(b, P1, H1, 5, 3.4, 1.6, fin=0.18); top(P1, H2, 'Tom')
    for P, z in ((P0, H1), (P1, H2)):
        for p, q in zip(P, P[1:] + P[:1]):
            fr = Fr(b, p, q); m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if fr.n[0] * m[0] + fr.n[1] * m[1] < 0: fr = Fr(b, q, p)
            fr.box(0, fr.L, z - 0.25, z + 0.9, -0.15, 0.25, 'Oq', 'LR'); b.quad([fr.P(0, z, -0.15), fr.P(fr.L, z, -0.15), fr.P(fr.L, z + 0.9, -0.15), fr.P(0, z + 0.9, -0.15)], 'Oq', (-fr.n[0], -fr.n[1], 0))
    b.box(-3.4, 3.4, -3.0, 3.0, H2, H2 + 3.0, 'Kul'); b.cyl(0, 0, H2 + 3.0, 88.0, 0.22, 'Temir', 8, 0.05)
    return b.obj('minora')


@model
def minora2():
    """o'rta balandlikdagi bino (14 x 13 x 50): qavatma-qavat oq kamarlar, pastda do'konlar"""
    b = B(57); R = b.R; hx, hf, c = 7.0, 6.5, 1.6
    P = [(-hx + c, -hf), (hx - c, -hf), (hx, -hf + c), (hx, hf - c), (hx - c, hf), (-hx + c, hf), (-hx, hf - c), (-hx, -hf + c)]
    k = 0.86; P0 = [(x * k, f * k) for x, f in P]
    def each(Q):
        for p, q in zip(Q, Q[1:] + Q[:1]):
            fr = Fr(b, p, q); m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            yield fr if fr.n[0] * m[0] + fr.n[1] * m[1] > 0 else Fr(b, q, p)
    cap = lambda Q, z, m, up=1: b.quad([(x, f, z) for x, f in Q], m, (0, 0, up))
    for fr in each(P0):
        n = max(1, int(fr.L / 2)); fr.rect(0, fr.L, 0, 0.3, 0.02, 'Sokol')
        for i in range(n): fr.rect(i * fr.L / n + 0.06, (i + 1) * fr.L / n - 0.06, 0.3, 4.4, 0, 'winlit'); fr.rect((i + 1) * fr.L / n - 0.06, (i + 1) * fr.L / n + 0.06, 0.3, 4.4, 0.0, 'RomQ')
    b.box(-2.4, 2.4, hf * k, hf + 1.4, 3.3, 3.5, 'Kul', '')
    z = 4.4; fh = 3.45
    for fl in range(13):
        for fr in each(P):
            fr.box(-0.05, fr.L + 0.05, z, z + 0.85, 0, 0.22, 'paint', 'LR'); n = max(1, int(round(fr.L / 1.7))); m = n if not city.LOD else max(1, n // 2); lit = R.uniform(0.05, 0.6)
            for i in range(m): fr.rect(i * fr.L / m, (i + 1) * fr.L / m, z + 0.85, z + fh, 0, 'winlit' if R.random() < lit else 'win', R.uniform(0.8, 1.15))
            if not city.LOD:
                for i in range(n): x = max(0.04, i * fr.L / n); fr.box(x - 0.04, x + 0.04, z + 0.85, z + fh, 0, 0.08, 'RomQ', 'TB')
        z += fh
    cap(P, 4.4, 'Oq', -1); cap(P, z, 'Tom')
    for fr in each(P): fr.box(-0.06, fr.L + 0.06, z - 0.05, z + 1.1, -0.2, 0.26, 'paint', 'LR'); b.quad([fr.P(0, z, -0.2), fr.P(fr.L, z, -0.2), fr.P(fr.L, z + 1.1, -0.2), fr.P(0, z + 1.1, -0.2)], 'paint', (-fr.n[0], -fr.n[1], 0))
    b.box(-3, 3, -2.4, 2.4, z, z + 2.4, 'Kul'); b.cyl(1.5, 0, z + 2.4, z + 5.2, 0.09, 'Temir', 6, 0.03)
    return b.obj('minora2')


# ------------------------------------------------------------------ hovlilar
def devor_darvoza(b, hx, hf, col, gx, h=2.3):
    """hovli devori va naqshli temir darvoza; gx — darvoza markazi (x)"""
    t = 0.14; gw = 1.75
    for x0, x1, f0, f1 in ((-hx, gx - gw, hf - 2 * t, hf), (gx + gw, hx, hf - 2 * t, hf), (-hx, -hx + 2 * t, -hf, hf - 2 * t), (hx - 2 * t, hx, -hf, hf - 2 * t)):
        b.box(x0, x1, f0, f1, 0, h, 'paint'); b.box(x0 - 0.05, x1 + 0.05, f0 - 0.05, f1 + 0.05, h, h + 0.10, 'Beton', '')
    for s in (-1, 1): b.box(gx + s * gw - 0.24, gx + s * gw + 0.24, hf - 0.42, hf + 0.06, 0, h + 0.55, 'Gisht'); b.box(gx + s * gw - 0.31, gx + s * gw + 0.31, hf - 0.49, hf + 0.13, h + 0.55, h + 0.68, 'Oq', '')
    fr = Fr(b, (gx + gw, hf - 0.1), (gx - gw, hf - 0.1))
    if fr.n[1] < 0: fr = Fr(b, (gx - gw, hf - 0.1), (gx + gw, hf - 0.1))
    L = fr.L; fr.box(0.24, L - 0.24, 0.08, h + 0.15, -0.06, 0, col, 'B')
    b.box(gx - gw - 0.35, gx + gw + 0.35, hf - 0.6, hf + 0.45, h + 0.72, h + 0.80, col, '')
    if city.LOD: return
    for i in range(2):
        a = 0.30 + i * (L / 2 - 0.27); z = a + L / 2 - 0.33
        for y0, y1 in ((0.2, 0.95), (1.05, h)):
            fr.bar(a, y0, z, y0, 0.05, 0, 0.03, 'Oltin'); fr.bar(a, y1, z, y1, 0.05, 0, 0.03, 'Oltin'); fr.bar(a, y0, a, y1, 0.05, 0, 0.03, 'Oltin'); fr.bar(z, y0, z, y1, 0.05, 0, 0.03, 'Oltin')
        yulduz(fr, (a + z) / 2, (1.05 + h) / 2, 0.36, 0, 'Oltin', col, 'Oltin'); yulduz(fr, (a + z) / 2, 0.58, 0.26, 0, 'Oltin', col, 'Oltin')
    fr.rect(L / 2 - 0.02, L / 2 + 0.02, 0.08, h + 0.15, 0.012, 'Qora')


def valma_tom(b, x0, x1, f0, f1, z, h, m, ov=0.55, strip=0.5):
    """to'rt nishabli tom; tasma-tasma tusi shifer/cherepitsa to'lqinini beradi"""
    x0 -= ov; x1 += ov; f0 -= ov; f1 += ov; cf = (f0 + f1) / 2; r = (f1 - f0) / 2; a, c = x0 + r, x1 - r
    T = z + h
    def slope(p, q, pt, qt, n):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if city.LOD: b.quad([p, q, qt, pt] if pt != qt else [p, q, pt], m, n); return
        cuts = sorted({0.0, L, r, L - r} | {L * i / max(2, int(L / strip)) for i in range(max(2, int(L / strip)) + 1)})
        def at(d):                                   # karnizdan d masofada: (pastki, tepa) nuqta — tasmalar nishab bo'ylab tik
            g = min(1.0, d / r, (L - d) / r); e = tuple(p[j] + (q[j] - p[j]) * d / L for j in range(3))
            return e, (e[0] - n[0] * r * g, e[1] - n[1] * r * g, z + h * g)
        for i, (d0, d1) in enumerate(zip(cuts, cuts[1:])):
            if d1 - d0 < 1e-3: continue
            (e0, t0), (e1, t1) = at(d0), at(d1); pts = [e0, e1, t1, t0]
            if t0[2] - e0[2] < 1e-4: pts = [e0, e1, t1]
            elif t1[2] - e1[2] < 1e-4: pts = [e0, e1, t0]
            b.quad(pts, m, n, 0.92 if i % 2 else 1.03)
    slope((x0, f1, z), (x1, f1, z), (a, cf, T), (c, cf, T), (0, 1, 1)); slope((x0, f0, z), (x1, f0, z), (a, cf, T), (c, cf, T), (0, -1, 1))
    slope((x0, f0, z), (x0, f1, z), (a, cf, T), (a, cf, T), (-1, 0, 1)); slope((x1, f0, z), (x1, f1, z), (c, cf, T), (c, cf, T), (1, 0, 1))
    b.quad([(x0, f0, z), (x1, f0, z), (x1, f1, z), (x0, f1, z)], 'Yogoch', (0, 0, -1), 0.7)
    b.box(x0, x1, f0, f1, z - 0.12, z, 'Yogoch', 'TB')
    if not city.LOD: b.box(a, c, cf - 0.10, cf + 0.10, T - 0.03, T + 0.08, m, 'B', 0.8)


def daraxtcha(b, x, f, h, r, m1='Barg', m2='Barg2', seed=1):
    R = random.Random(seed); b.box(x - 0.08, x + 0.08, f - 0.08, f + 0.08, 0, h, 'Yogoch', 'TB')
    n, k = (5, 2) if city.LOD else (9, 5); rows = []
    for j in range(k + 1):
        t = math.pi * j / k; rows.append([(x + r * math.sin(t) * math.cos(6.283 * i / n) * R.uniform(0.85, 1.12), f + r * math.sin(t) * math.sin(6.283 * i / n) * R.uniform(0.85, 1.12), h + r * 0.75 - r * 0.85 * math.cos(math.pi - t) * -1 * -1) for i in range(n)])
    for a, c in zip(rows, rows[1:]):
        for i in range(n):
            q = [a[i], a[(i + 1) % n], c[(i + 1) % n], c[i]]; mx = [sum(p[j] for p in q) / 4 for j in range(3)]
            b.quad(q, m1 if (i * 7 + len(rows)) % 3 else m2, (mx[0] - x, mx[1] - f, mx[2] - h - r * 0.75), R.uniform(0.85, 1.12))


@model
def hovli1():
    """an'anaviy hovli (14 x 13): baland devor, darvoza, ayvonli uy, uzum ishkomi"""
    b = B(61); hx, hf = 7.0, 6.5; R = b.R
    b.quad([(-hx, -hf, 0.05), (hx, -hf, 0.05), (hx, hf, 0.05), (-hx, hf, 0.05)], 'Yol', (0, 0, 1))
    devor_darvoza(b, hx, hf, 'Feruza', 3.2)
    x0, x1, f0, f1, H = -6.6, 6.6, -6.4, -1.6, 3.3
    fr = frames(b, 6.6, 2.4)
    F = {k: Fr(b, (v.o[0], v.o[1] - 4.0), (v.o[0] + v.u[0] * v.L, v.o[1] - 4.0 + v.u[1] * v.L)) for k, v in fr.items()}
    for k, f in F.items():
        hs = {'F': [(1.0, 2.3, 0.95, 2.5), (3.2, 4.5, 0.95, 2.5), (6.1, 7.1, 0.35, 2.55), (8.7, 10.0, 0.95, 2.5), (10.9, 12.2, 0.95, 2.5)], 'K': [], 'L': [(1.8, 3.0, 1.1, 2.4)], 'R': [(1.8, 3.0, 1.1, 2.4)]}[k]
        f.holes(0, f.L, 0, H, hs, 'paint')
        for h in hs:
            if h[2] < 0.5:
                f.rect(*h, -0.1 if not city.LOD else 0, 'Yogoch')
            else: f.window(*h, 'paint', 'Feruza', 0.16, 0.45)
        f.box(-0.04, f.L + 0.04, 0, 0.35, 0, 0.06, 'Sokol', 'B')
    # ayvon: o'ymakor ustunlar
    b.box(-5.6, 5.6, -1.6, 0.6, 0, 0.32, 'Gisht'); b.box(-5.6, 5.6, 0.40, 0.58, 2.95, 3.2, 'Yogoch', '')
    for x in (-5.4, -2.7, 0.0, 2.7, 5.4) if not city.LOD else (-5.4, 0, 5.4):
        b.cyl(x, 0.48, 0.32, 0.62, 0.15, 'Yogoch', 8, 0.10, False); b.cyl(x, 0.48, 0.62, 2.5, 0.10, 'Yogoch', 8, 0.075, False); b.cyl(x, 0.48, 2.5, 2.95, 0.075, 'Yogoch', 8, 0.20, False)
    valma_tom(b, x0, x1, f0, 0.35, 3.25, 1.75, 'Shifer')
    if not city.LOD:
        # tapchan
        b.box(-5.6, -3.4, 2.2, 4.4, 0.42, 0.52, 'Yogoch', ''); [b.box(x - 0.06, x + 0.06, f - 0.06, f + 0.06, 0, 0.42, 'Yogoch', 'TB') for x in (-5.5, -3.5) for f in (2.3, 4.3)]
        b.box(-5.5, -3.5, 2.3, 4.3, 0.52, 0.60, 'Kir1'); b.box(-4.9, -4.1, 2.9, 3.7, 0.60, 0.86, 'Yogoch', ''); b.box(-5.6, -3.4, 2.15, 2.22, 0.52, 0.95, 'Yogoch', '')
        b.box(3.4, 3.9, -3.9, -3.4, 4.2, 5.7, 'Gisht'); b.box(3.32, 3.98, -3.98, -3.32, 5.7, 5.8, 'Beton', '')
    # ishkom (uzum)
    for x in (-1.6, 1.2):
        for f in (1.4, 5.6): b.box(x - 0.04, x + 0.04, f - 0.04, f + 0.04, 0, 2.7, 'Temir', 'TB')
    n = 3 if city.LOD else 7
    for i in range(n):
        for j in range(n if not city.LOD else 2):
            w, l = 3.2 / n, 4.8 / (n if not city.LOD else 2); x, f = -1.8 + i * w, 1.1 + j * l; z = 2.7 + R.uniform(0, 0.18)
            b.box(x - 0.05, x + w + 0.05, f - 0.05, f + l + 0.05, z, z + R.uniform(0.10, 0.28), R.choice(['Barg', 'Barg2']), '', R.uniform(0.85, 1.12))
    daraxtcha(b, 5.0, 2.6, 1.7, 1.35, seed=4)
    return b.obj('hovli1')


@model
def hovli2():
    """zamonaviy ikki qavatli hovli (14 x 13): g'isht, cherepitsa tom, balkon, garaj"""
    b = B(71); hx, hf = 7.0, 6.5
    b.quad([(-hx, -hf, 0.05), (hx, -hf, 0.05), (hx, hf, 0.05), (-hx, hf, 0.05)], 'Yol', (0, 0, 1))
    devor_darvoza(b, hx, hf, 'Vishnya', -3.4, 2.4)
    base = frames(b, 5.4, 3.7); H1, H = 3.1, 6.1; dx, df = 1.2, -2.4
    F = {k: Fr(b, (v.o[0] + dx, v.o[1] + df), (v.o[0] + dx + v.u[0] * v.L, v.o[1] + df + v.u[1] * v.L)) for k, v in base.items()}
    for k, f in F.items():
        L = f.L
        g = {'F': [(0.9, 2.7, 0.8, 2.5), (4.5, 5.7, 0.2, 2.5), (7.9, 9.9, 0.8, 2.5)], 'K': [(1.5, 2.7, 1.1, 2.4), (8.0, 9.2, 1.1, 2.4)], 'R': [(1.4, 2.8, 0.9, 2.4), (4.8, 6.2, 0.9, 2.4)], 'L': [(1.4, 2.8, 0.9, 2.4), (4.8, 6.2, 0.9, 2.4)]}[k]
        u = {'F': [(0.9, 2.7, 3.9, 5.5), (4.0, 6.4, 3.3, 5.5), (7.9, 9.9, 3.9, 5.5)], 'K': [(1.5, 2.7, 4.0, 5.4), (4.8, 6.0, 4.0, 5.4), (8.0, 9.2, 4.0, 5.4)], 'R': [(1.4, 2.8, 4.0, 5.4), (4.8, 6.2, 4.0, 5.4)], 'L': [(1.4, 2.8, 4.0, 5.4), (4.8, 6.2, 4.0, 5.4)]}[k]
        if k == 'L': g = [(L - z, L - a, lo, hi) for a, z, lo, hi in g]
        f.holes(0, L, 0, H1, g, 'Gisht'); f.holes(0, L, H1, H, u, 'paint')
        for h in g + u:
            if h[2] < 0.5 and h[3] < 3: f.rect(*h, -0.1 if not city.LOD else 0, 'Eshik')
            else: f.window(*h, 'paint' if h[2] > 3 else 'Gisht', 'RomQ', 0.16, 0.45)
            if not city.LOD and h[2] > 0.5: f.box(h[0] - 0.12, h[1] + 0.12, h[3], h[3] + 0.16, 0, 0.07, 'Oq', 'B')
        f.box(-0.05, L + 0.05, H1 - 0.10, H1 + 0.10, 0, 0.09, 'Oq', ''); f.box(-0.05, L + 0.05, 0, 0.3, 0, 0.07, 'Sokol', 'B')
        if not city.LOD:                             # burchak toshlari
            for i in range(10): w = 0.45 if i % 2 else 0.28; f.box(0, w, 0.35 + i * 0.27, 0.58 + i * 0.27, 0, 0.05, 'Oq', 'L'); f.box(L - w, L, 0.35 + i * 0.27, 0.58 + i * 0.27, 0, 0.05, 'Oq', 'R')
    fr = F['F']                                      # balkon: ustunlarda
    fr.box(3.2, 7.2, H1 - 0.1, H1 + 0.12, 0, 1.9, 'Oq', '')
    for u in (3.4, 7.0): fr.box(u - 0.14, u + 0.14, 0, H1 - 0.1, 1.55, 1.83, 'Oq', 'TB'); b.box(*sorted((fr.P(u - 0.14, 0, 0)[0], fr.P(u + 0.14, 0, 0)[0])), fr.o[1] + 1.55, fr.o[1] + 1.83, 0, H1 - 0.1, 'Oq', 'TBF')
    if city.LOD: fr.rect(3.2, 7.2, H1 + 0.12, H1 + 1.0, 1.85, 'Temir', 0.8)
    else:
        fr.box(3.2, 7.2, H1 + 0.98, H1 + 1.05, 1.78, 1.87, 'Qora', '')
        for i in range(21): fr.box(3.22 + i * 0.196, 3.25 + i * 0.196, H1 + 0.12, H1 + 0.98, 1.81, 1.84, 'Qora', 'TB')
        for u in (3.22, 7.18): fr.b.quad([fr.P(u, H1 + 0.95, 0), fr.P(u, H1 + 0.95, 1.85), fr.P(u, H1 + 1.05, 1.85), fr.P(u, H1 + 1.05, 0)], 'Qora', (fr.u[0] * (-1 if u < 5 else 1), 0, 0))
    valma_tom(b, dx - 5.4, dx + 5.4, df - 3.7, df + 3.7, H + 0.05, 2.3, 'Cherepitsa', 0.7, 0.4)
    if not city.LOD: b.box(3.6, 4.2, -3.6, -3.0, 6.6, 8.3, 'Gisht'); b.box(3.5, 4.3, -3.7, -2.9, 8.3, 8.42, 'Beton', '')
    daraxtcha(b, 5.2, 4.2, 1.6, 1.15, seed=8)
    if not city.LOD:
        daraxtcha(b, -6.0, 0.6, 0.5, 0.7, 'Barg2', 'Barg', 9); daraxtcha(b, 1.2, 5.4, 0.3, 0.5, 'Barg', 'Barg2', 10); daraxtcha(b, 2.6, 5.4, 0.3, 0.5, 'Barg2', 'Barg', 11)
    return b.obj('hovli2')


if __name__ == '__main__':
    city.run(MODELS)
