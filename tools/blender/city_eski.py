# Eski shahar: chorsu, rasta, rasta2, minor, hazrat, kokaldosh (haqiqiy suratlar asosida)
#   bash tools/blender/cb.sh city_eski.py chorsu,rasta,rasta2 minor hazrat kokaldosh
import bpy, math, os, sys, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city, city_markaz
from city import tube, link, activate
from city_buildings import B, Fr, C, frames, yulduz, daraxtcha
from city_shops import finish, M, ravoq as _ravoq, tuvak

C.update({'Feruza2': '#37897f', 'Feruza3': '#2f8f94', 'KokM': '#2a4684', 'OqM': '#e4e8df', 'Koshin': '#27568f', 'Koshin2': '#2f9fae', 'Koshin3': '#dfe6e2', 'OqMar': '#f1efe9', 'OqMar2': '#dcd9d0', 'KulNaqsh': '#8fa3ad', 'GishtS': '#cfae78', 'GishtS2': '#b89660', 'YashilT': '#2f4a40',
          'GumbazF': '#2b8496', 'GumbazY': '#4f9d8f', 'Zarhal': '#d3a83c', 'Eshik2': '#7a4a22', 'Yulgun': '#4f7a3a', 'GishtYol': '#a8664c', 'Olma': '#c83a30', 'Uzum': '#6b3f7a', 'Apelsin': '#e88a2a', 'Bodring': '#4e8b35', 'Zira': '#8a6a2c', 'Zarchava': '#dca020', 'Qalampir': '#a82a1c', 'Qop': '#cdb88c'})
MODELS = {}
UCH = 0.26


def model(fn):
    MODELS[fn.__name__] = fn
    return fn


def ravoq(fr, u0, u1, v0, vs, vt, wall, fill, d=0.25, w=0.0, seg=7, top=None, rim=None): _ravoq(fr, u0, u1, v0, vs, vt, wall, fill, d, w, seg, top, rim, UCH)


def egri(u0, u1, vs, vt, u):
    """ravoq egri chizig'ining u nuqtadagi balandligi"""
    m, h = (u0 + u1) / 2, (u1 - u0) / 2; c = min(1, abs(u - m) / h); s = math.sqrt(1 - c * c); return vs + (vt - vs) * ((1 - UCH) * s + UCH * (1 - c))


def aylana(prof, m, at=(0, 0, 0), n=28, smooth=True):
    """aylanma jism: prof = [(r, z)...] — silliq gumbaz, minora tanasi"""
    if city.LOD: n = max(8, n // 3); prof = prof if len(prof) < 7 else prof[:-1:2] + [prof[-1]]
    v = []; f = []
    for r, z in prof:
        for k in range(n): a = 2 * math.pi * k / n; v.append((at[0] + r * math.cos(a), -(at[1] + r * math.sin(a)), at[2] + z))
    for i in range(len(prof) - 1):
        for k in range(n): a, b = i * n + k, i * n + (k + 1) % n; f.append((a, a + n, b + n, b))
    me = bpy.data.meshes.new('a'); me.from_pydata(v, [], f); me.materials.append(M(m)); o = link(bpy.data.objects.new('a', me)); activate(o)
    if smooth: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    return o


def gumbaz(ex, b, x, f, z, r, m, k=1.0, n=32, uchi=True):
    """nayzali gumbaz + tilla qubba"""
    P = [(r * 0.985, 0), (r * 1.03, r * 0.16)] + [(r * 1.03 * math.cos(math.radians(a)) ** 0.92, r * 0.16 + r * k * (0.90 * math.sin(math.radians(a)) + 0.10 * (a / 90) ** 3)) for a in range(10, 90, 10)] + [(0.02, r * (0.16 + k))]
    ex.append(aylana(P, m, (x, f, z), n)); t = z + r * (0.16 + k)
    if uchi and not city.LOD: ex += [aylana([(0.02, -0.1), (r * 0.05, 0.0), (0.03, r * 0.08), (r * 0.045, r * 0.14), (0.03, r * 0.2), (0.012, r * 0.34)], 'Zarhal', (x, f, t), 8)]


def koshin(fr, u0, u1, v0, v1, w=0.05, step=0.9, c=('Koshin', 'Koshin2', 'Koshin3'), test=None, asos=True):
    """koshinkori panel: ko'k zamin, girih yulduzlari; test(u, v, r) — qaysi joyga naqsh tushadi"""
    if asos: fr.rect(u0, u1, v0, v1, w if not city.LOD else w + 0.12, c[0])
    if city.LOD: return
    nu, nv = max(1, round((u1 - u0) / step)), max(1, round((v1 - v0) / step)); du, dv = (u1 - u0) / nu, (v1 - v0) / nv; r = min(du, dv) * 0.46
    for i in range(nu):
        for j in range(nv):
            u, v = u0 + (i + 0.5) * du, v0 + (j + 0.5) * dv
            if test and not test(u, v, r): continue
            q = lambda a0, rr, ww, m: fr.b.quad([fr.P(u + rr * math.cos(math.radians(a0 + 90 * k)), v + rr * math.sin(math.radians(a0 + 90 * k)), ww) for k in range(4)], m, (*fr.n, 0))
            q(45, r, w + 0.012, c[1]); q(0, r, w + 0.018, c[1]); q(45 if (i + j) % 2 else 0, r * 0.55, w + 0.03, c[2])


def ramka(fr, u0, u1, v0, v1, t, w, c, step=0.6):
    """to'g'ri to'rtburchak ravoq atrofidagi naqshli hoshiya (pasti ochiq)"""
    koshin(fr, u0, u0 + t, v0, v1, w, step, c); koshin(fr, u1 - t, u1, v0, v1, w, step, c); koshin(fr, u0 + t, u1 - t, v1 - t, v1, w, step, c)


def peshtoq(fr, L0, L1, H, a0, a1, vs, vt, wall, chuq, c, v0=0.0, band=1.6, zina=None, eshik=None, taxmon=True, w=0.0):
    """ulkan peshtoq: chuqur ravoq, koshin spandrel, tepada yozuv tasmasi o'rnida girih, yonlarda taxmonlar"""
    b = fr.b; pad = 0.7
    fr.rect(L0, a0, v0, H, w, wall); fr.rect(a1, L1, v0, H, w, wall); ravoq(fr, a0, a1, v0, vs, vt, wall, None, chuq, w, 12, H, c[2])
    g = 0.05; top = min(H - band - 0.5, vt + pad)
    koshin(fr, a0 - 0.05, a1 + 0.05, vs, top, w + g, 0.85, c, lambda u, v, r: v - r * 0.9 > max(egri(a0, a1, vs, vt, min(max(u - r, a0), a1)), egri(a0, a1, vs, vt, max(min(u + r, a1), a0))) + 0.06, asos=False)
    # spandrel zamini (ravoq bo'ylab)
    n = 4 if city.LOD else 20; gg = w + (g if not city.LOD else 0.15)
    for i in range(n):
        x0, x1 = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n; b.quad([fr.P(x0, egri(a0, a1, vs, vt, x0) + 0.05, gg), fr.P(x1, egri(a0, a1, vs, vt, x1) + 0.05, gg), fr.P(x1, top, gg), fr.P(x0, top, gg)], c[0], (*fr.n, 0))
    koshin(fr, a0 - 0.05, a1 + 0.05, H - band - 0.1, H - 0.4, w + g, 1.0, c)
    fr.box(L0 - 0.1, L1 + 0.1, H - 0.3, H + 0.15, w - 0.4, w + 0.15, wall, '')
    # chuqurlik ichi
    ww = w - chuq; fr.rect(a0, a1, v0, vt + 0.2, ww, wall, 0.96) if chuq else None; m = (a0 + a1) / 2; k = (a1 - a0) / 2
    if eshik:
        e = min(k * 0.42, 1.7); ravoq(fr, m - e, m + e, v0, v0 + e * 1.9, v0 + e * 2.9, c[0] if not city.LOD else 'Eshik2', eshik, 0.0, ww + 0.08, 7, v0 + e * 3.15, c[2])
        if not city.LOD: fr.rect(m - 0.03, m + 0.03, v0, v0 + e * 2.85, ww + 0.10, 'Qora'); ravoq(fr, m - e * 0.7, m + e * 0.7, v0 + e * 3.7, v0 + e * 4.4, v0 + e * 5.2, wall, 'win', 0.0, ww + 0.05, 6, v0 + e * 5.2, c[2]) if v0 + e * 5.3 < egri(a0, a1, vs, vt, m - e * 0.7) else None
    if taxmon:
        for x0, x1 in ((L0, a0), (a1, L1)):
            if x1 - x0 < 1.5: continue
            n = max(1, int((H - v0 - 1.5) / 3.4)); s = (H - v0 - 1.2) / n
            for i in range(n):
                y = v0 + 0.5 + i * s; q0, q1 = x0 + 0.45, x1 - 0.45; ravoq(fr, q0, q1, y, y + s * 0.5, y + s * 0.78, wall, c[0] if i % 2 else wall, 0.0 if city.LOD else -0.02, w + 0.10, 6, y + s * 0.84, c[2])


def minora(ex, b, x, f, z, H, r0, r1, m, c, bands=6, n=20):
    """minora: torayuvchi tana, koshin belbog'lar, ravoqli shiyponcha, kichik gumbaz"""
    b.cyl(x, f, z, z + 0.7, r0 * 1.35, 'YashilT' if m == 'GishtS' else 'OqMar2', 8 if city.LOD else 12, r0 * 1.3); hs = H * 0.86; ex.append(aylana([(r0, 0.6), (r0 * 0.99, hs * 0.02), (r1 * 1.02, hs * 0.97), (r1 * 1.35, hs)], m, (x, f, z), n))
    if not city.LOD:
        for i in range(bands):
            t = 0.12 + i * 0.80 / bands; r = r0 + (r1 - r0) * t + 0.03; h = 0.55 if i % 2 else 0.95; k = n
            for j in range(k):
                a0, a1 = 2 * math.pi * j / k, 2 * math.pi * (j + 1) / k; P = lambda a, zz, q=0: (x + (r + q) * math.cos(a), f + (r + q) * math.sin(a), zz); z0 = z + hs * t; mid = (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0)
                b.quad([P(a0, z0), P(a1, z0), P(a1, z0 + h), P(a0, z0 + h)], c[0], mid); am = (a0 + a1) / 2; b.quad([P(am, z0 + 0.05, 0.02), P(a1, z0 + h / 2, 0.02), P(am, z0 + h - 0.05, 0.02), P(a0, z0 + h / 2, 0.02)], c[1] if j % 2 else c[2], mid)
    zs = z + hs; b.cyl(x, f, zs, zs + 0.4, r1 * 1.5, m, 10 if city.LOD else 16); k = 8; h2 = H * 0.085
    for j in range(k):
        a = 2 * math.pi * (j + 0.5) / k; cx, cf = x + r1 * 1.1 * math.cos(a), f + r1 * 1.1 * math.sin(a); b.cyl(cx, cf, zs + 0.4, zs + h2, r1 * 0.17, m, 6, None, False) if not city.LOD or j % 2 == 0 else None
    b.cyl(x, f, zs + 0.4, zs + h2, r1 * 0.55, 'Kul', 8, None, False); b.cyl(x, f, zs + h2, zs + h2 + 0.45, r1 * 1.42, m, 10 if city.LOD else 16)
    gumbaz(ex, b, x, f, zs + h2 + 0.45, r1 * 1.12, c[3], 0.95, 20)


def baraban(ex, b, x, f, z, h, r, m, c, n=24, win=True):
    """gumbaz ostidagi silindr: koshin tasma va ravoqli darchalar"""
    k = 10 if city.LOD else n; b.cyl(x, f, z, z + h, r, m, k); b.cyl(x, f, z + h - 0.3, z + h, r + 0.22, m, k)
    for j in range(k):
        a0, a1 = 2 * math.pi * j / k, 2 * math.pi * (j + 1) / k; fr = Fr(b, (x + r * math.cos(a0), f + r * math.sin(a0)), (x + r * math.cos(a1), f + r * math.sin(a1))); mid = (math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2))
        if fr.n[0] * mid[0] + fr.n[1] * mid[1] < 0: fr = Fr(b, (x + r * math.cos(a1), f + r * math.sin(a1)), (x + r * math.cos(a0), f + r * math.sin(a0)))
        koshin(fr, 0, fr.L, z + h - 1.2, z + h - 0.35, 0.03, 0.8, c)
        if win and j % 2 == 0 and h > 2.6: ravoq(fr, fr.L * 0.22, fr.L * 0.78, z + 0.4, z + h * 0.38, z + h * 0.55, m, 'winlit', 0.0, 0.05, 5, z + h * 0.56, c[2])


# ------------------------------------------------------------------ CHORSU
@model
def chorsu():
    """Chorsu bozori gumbazi: 20 oq ravoq, feruza mozaikali gumbaz (R 25, balandligi 22), sakkizburchak fonar"""
    b = B(301); ex = []; N = 20; R = 26.0; rd, z0, hz = 25.4, 4.4, 15.8; fm = 78.0
    def S(a, t, off=0.0):
        p = math.radians(fm * t); r, z = rd * math.cos(p), hz * math.sin(p); n = Vector((math.cos(p) / rd, 0, math.sin(p) / hz)).normalized(); rr = r + n.x * off
        return (rr * math.cos(a), rr * math.sin(a), z0 + z + n.z * off)
    # gumbaz zamini
    nt, na = (6, N) if city.LOD else (14, N * 4); v = []; F = []
    for i in range(nt + 1):
        for k in range(na): p = S(2 * math.pi * k / na, i / nt); v.append((p[0], -p[1], p[2]))
    for i in range(nt):
        for k in range(na): a, c = i * na + k, i * na + (k + 1) % na; F.append((a, a + na, c + na, c))
    me = bpy.data.meshes.new('g'); me.from_pydata(v, [], F); me.materials.append(M('Feruza2')); o = link(bpy.data.objects.new('g', me)); activate(o); bpy.ops.object.shade_smooth(); ex.append(o)
    W = 2 * math.pi / N
    def shakl(ac, pts, m, off):                    # (da/W, t) ko'pburchak
        P = [S(ac + d * W, t, off) for d, t in pts]; b.quad(P, m, (math.cos(ac), math.sin(ac), 1))
    def sirt(ac, t0, t1, chap, ong, m, off, nt=8, nd=1):   # sirtga yopishgan yuza: chap(t)..ong(t), mayda bo'laklarga bo'lingan (gumbazga botmasin)
        nt = 2 if city.LOD else nt
        for i in range(nt):
            a, c = t0 + (t1 - t0) * i / nt, t0 + (t1 - t0) * (i + 1) / nt
            for j in range(nd):
                e = lambda t, u: (chap(t) + (ong(t) - chap(t)) * u, t); shakl(ac, [e(a, j / nd), e(a, (j + 1) / nd), e(c, (j + 1) / nd), e(c, j / nd)], m, off)
    def tasma(ac, pts, wd, m, off):                # egri chiziq bo'ylab tasma
        Q = [Vector(S(ac + d * W, t, off)) for d, t in pts]; U = [Vector(S(ac + d * W, t, off + 1)) - q for (d, t), q in zip(pts, Q)]; L = []
        for i, q in enumerate(Q): d = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized(); s = U[i].cross(d).normalized() * wd / 2; L.append((q + s, q - s))
        for (a0, a1), (c0, c1) in zip(L, L[1:]): b.quad([tuple(a0), tuple(a1), tuple(c1), tuple(c0)], m, (math.cos(ac), math.sin(ac), 1))
    for i in range(N):
        a = W * i; am = a + W / 2; g = 0.30 if city.LOD else 0.05
        # pastki ko'k zigzag kamar va oq hoshiyasi (ravoqlar orasida ko'tariladi)
        E = [(-0.5, 0.29), (-0.40, 0.25), (-0.30, 0.215), (-0.18, 0.235), (-0.08, 0.205), (0, 0.24), (0.08, 0.205), (0.18, 0.235), (0.30, 0.215), (0.40, 0.25), (0.5, 0.29)]
        for (d0, t0), (d1, t1) in zip(E, E[1:]):
            k = 1 if city.LOD else 6
            for j in range(k): shakl(am, [(d0, t0 * j / k), (d1, t1 * j / k), (d1, t1 * (j + 1) / k), (d0, t0 * (j + 1) / k)], 'KokM', g + 0.02)
        if city.LOD: shakl(am, [(-0.10, 0.62), (0.10, 0.62), (0.13, 0.97), (-0.13, 0.97)], 'KokM', g); continue
        tasma(am, E, 0.34, 'OqM', 0.12)
        # to'lqinli oq gul (petal) hoshiyalari
        for s in (-1, 1): tasma(am, [(s * 0.47, 0.33), (s * 0.40, 0.375), (s * 0.30, 0.355), (s * 0.24, 0.31), (s * 0.15, 0.33), (s * 0.13, 0.385), (s * 0.20, 0.44), (s * 0.24, 0.52), (s * 0.25, 0.60), (s * 0.25, 0.68), (s * 0.25, 0.76), (s * 0.24, 0.84), (s * 0.23, 0.95)], 0.24, 'OqM', 0.10)
        for s in (-1, 1): tasma(am, [(s * 0.36, 0.30), (s * 0.30, 0.275), (s * 0.20, 0.285), (s * 0.10, 0.27), (0, 0.30)], 0.42, 'Feruza3', 0.11)
        # ko'k romb va oq hoshiyasi
        for k, m, off in ((1.55, 'OqM', 0.12), (1.0, 'KokM', 0.16)): shakl(am, [(0.10 * k * math.cos(q), 0.415 + 0.026 * k * math.sin(q)) for q in [math.pi * j / 4 for j in range(8)]], m, off)
        # tepaga cho'zilgan ko'k barg
        for k, m, off, t0 in ((0.115, 'OqM', 0.09, 0.56), (0.075, 'KokM', 0.13, 0.60)):
            y = lambda t: k * min(1.0, (t - t0) / 0.12); sirt(am, t0, 0.985, lambda t: -y(t), y, m, off, 12)
        # ustunlar chizig'i (qovurg'a)
        tasma(a, [(0, 0.30 + 0.05 * i) for i in range(15)], 0.22, 'Zira', 0.10); tasma(a, [(0, 0.31 + 0.03 * i) for i in range(5)], 0.55, 'KokM', 0.12)
    # tepadagi fonar
    p1 = math.radians(fm); rt, zt = rd * math.cos(p1), z0 + hz * math.sin(p1); b.cyl(0, 0, zt - 0.3, zt + 0.35, rt + 0.25, 'Oq', 12 if city.LOD else 32); b.cyl(0, 0, zt + 0.35, zt + 1.7, rt * 0.62, 'win', 8); b.cyl(0, 0, zt + 1.7, zt + 2.1, rt * 1.0, 'Oq', 8, rt * 1.05); b.cyl(0, 0, zt + 2.1, zt + 2.6, rt * 1.05, 'Oq', 8, rt * 0.55)
    # ravoqlar
    for i in range(N):
        a0, a1 = W * i + math.pi / 2 - W / 2, W * (i + 1) + math.pi / 2 - W / 2; Rf = R + 0.9; fr = Fr(b, (Rf * math.cos(a0), Rf * math.sin(a0)), (Rf * math.cos(a1), Rf * math.sin(a1))); am = (a0 + a1) / 2
        if fr.n[0] * math.cos(am) + fr.n[1] * math.sin(am) < 0: fr = Fr(b, (Rf * math.cos(a1), Rf * math.sin(a1)), (Rf * math.cos(a0), Rf * math.sin(a0)))
        L = fr.L; m = L / 2; n = 6 if city.LOD else 16; hi, ho, vi, vo = L / 2 - 0.75, L / 2 + 0.02, 6.9, 7.75
        cur = lambda h, vt, t: (m - h * math.cos(math.pi * t), vt * (0.92 * math.sin(math.pi * t) ** 0.62 + 0.08 * (1 - abs(2 * t - 1))))
        for j in range(n):
            t0, t1 = j / n, (j + 1) / n; I0, I1, O0, O1 = cur(hi, vi, t0), cur(hi, vi, t1), cur(ho, vo, t0), cur(ho, vo, t1)
            b.quad([fr.P(*I0, 0), fr.P(*I1, 0), fr.P(*O1, 0), fr.P(*O0, 0)], 'OqMar', (*fr.n, 0.1)); mid = ((O0[0] + O1[0]) / 2 - m) / ho
            b.quad([fr.P(*O0, 0), fr.P(*O1, 0), fr.P(*O1, -3.4), fr.P(*O0, -3.4)], 'OqMar', (fr.u[0] * mid, fr.u[1] * mid, 1 - abs(mid) * 0.6)); b.quad([fr.P(*I0, 0), fr.P(*I1, 0), fr.P(*I1, -1.3), fr.P(*I0, -1.3)], 'OqMar2', (-fr.u[0] * mid, -fr.u[1] * mid, -1 + abs(mid) * 0.6))
            x0, x1 = I0[0], I1[0]; lo = 2.0
            if I0[1] > lo or I1[1] > lo: b.quad([fr.P(x0, min(lo, I0[1]), -1.25), fr.P(x1, min(lo, I1[1]), -1.25), fr.P(x1, I1[1], -1.25), fr.P(x0, I0[1], -1.25)], 'winlit' if (i + j // 4) % 3 == 0 else 'win', (*fr.n, 0), 0.95)
        kir = i % 5 == 0                                       # to'rt tomonda kirish
        fr.rect(m - hi, m + hi, 0, 2.0, -1.2, 'OqMar2' if not kir else 'win', 1.0 if not kir else 1.2)
        if city.LOD: continue
        fr.box(m - hi, m + hi, 1.95, 2.12, -1.25, -1.12, 'Oq', 'LR'); fr.box(m - hi, m + hi, 3.9, 4.02, -1.25, -1.15, 'Oq', 'LR')
        for j in range(1, 6): x = m - hi + 2 * hi * j / 6; vv = cur(hi, vi, math.acos(max(-1, min(1, (m - x) / hi))) / math.pi)[1]; fr.box(x - 0.05, x + 0.05, 2.0 if not kir else 0, vv, -1.25, -1.15, 'Oq', 'TB')
        if kir: fr.box(m - 3.2, m + 3.2, 3.55, 3.85, -1.2, 3.0, 'KokB', ''); [fr.box(m + s * 2.9 - 0.12, m + s * 2.9 + 0.12, 0, 3.55, 2.6, 2.84, 'Oq', 'TB') for s in (-1, 1)]
        else: fr.box(m - hi + 0.4, m + hi - 0.4, 0.5, 1.8, -1.2, -1.14, 'win', '', 0.9)
    b.cyl(0, 0, 0, 0.22, 29.5, 'Kafel', 24 if city.LOD else 60)
    return finish(b, 'chorsu', ex)


def soyabon_rasta(b, w, d, h, m1, m2='Oq'):
    n = 4 if city.LOD else 8
    for i in range(n):
        x0, x1 = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n; m = m1 if i % 2 == 0 or city.LOD else m2
        for s, nn in ((1, 1), (-1, -1)): b.quad([(x0, 0, h + 0.55), (x1, 0, h + 0.55), (x1, s * d / 2, h), (x0, s * d / 2, h)], m, (0, nn * 0.5, 1)); b.quad([(x0, 0, h + 0.53), (x1, 0, h + 0.53), (x1, s * d / 2, h - 0.02), (x0, s * d / 2, h - 0.02)], m, (0, -nn * 0.5, -1)); b.quad([(x0, s * d / 2, h), (x1, s * d / 2, h), (x1, s * d / 2, h - 0.25), (x0, s * d / 2, h - 0.25)], m, (0, nn, 0))
    for x in (-w / 2 + 0.08, w / 2 - 0.08):
        for f in (-d / 2 + 0.08, d / 2 - 0.08): b.box(x - 0.035, x + 0.035, f - 0.035, f + 0.035, 0, h, 'Metall', 'TB')


@model
def rasta():
    """meva-sabzavot rastasi 3.6 x 2.4; xaridor tomoni +f"""
    b = B(303); R = b.R; soyabon_rasta(b, 3.8, 3.0, 2.45, 'paint'); b.box(-1.7, 1.7, -0.45, 0.75, 0, 0.55, 'Yogoch', 'B'); kinds = ['Olma', 'Apelsin', 'Uzum', 'Bodring', 'Pomidor', 'M2', 'Salat', 'Qalampir']
    for r in range(2):
        for i in range(4):
            x, f, z = -1.28 + i * 0.85, 0.42 - r * 0.62, 0.62 + r * 0.24; m = kinds[(i + r * 4) % 8]
            b.quad([(x - 0.39, f - 0.28, z + 0.12), (x + 0.39, f - 0.28, z + 0.12), (x + 0.39, f + 0.28, z - 0.02), (x - 0.39, f + 0.28, z - 0.02)], 'Yogoch', (0, 0.3, 1)); b.box(x - 0.41, x + 0.41, f + 0.27, f + 0.31, z - 0.12, z + 0.10, 'Oymakor2', '')
            for s in (-1, 1): b.box(x + s * 0.40 - 0.02, x + s * 0.40 + 0.02, f - 0.29, f + 0.29, z - 0.1, z + 0.16, 'Oymakor2', 'B')
            if city.LOD: b.quad([(x - 0.36, f - 0.26, z + 0.26), (x + 0.36, f - 0.26, z + 0.26), (x + 0.36, f + 0.26, z + 0.12), (x - 0.36, f + 0.26, z + 0.12)], m, (0, 0.3, 1)); continue
            for p in range(4):
                for q in range(3):
                    cx, cf, cz = x - 0.28 + p * 0.185 + R.uniform(-0.02, 0.02), f - 0.18 + q * 0.18, z + 0.20 - (q - 1) * 0.045 + R.uniform(0, 0.03); b.cyl(cx, cf, cz - 0.05, cz + 0.03, 0.095, m, 6, 0.09, False); b.cyl(cx, cf, cz + 0.03, cz + 0.085, 0.09, m, 6, 0.045)
    if not city.LOD:
        b.cyl(1.35, -0.95, 0, 0.35, 0.28, 'Metall', 10); b.box(-0.18, 0.18, -0.36, -0.10, 0.92, 1.06, 'Metall'); b.box(-0.22, 0.22, -0.38, -0.08, 1.06, 1.09, 'Xrom', '')     # tarozi
        for i in range(3): x = -1.5 + i * 0.55; b.cyl(x, 1.15, 0, 0.42, 0.24, 'Qop', 9, 0.26, False); b.cyl(x, 1.15, 0.36, 0.48, 0.24, ('Bodring', 'M2', 'Pomidor')[i], 9, 0.08)
    return finish(b, 'rasta')


@model
def rasta2():
    """non va ziravorlar rastasi"""
    b = B(305); R = b.R; soyabon_rasta(b, 3.8, 3.0, 2.45, 'paint'); b.box(-1.7, 1.7, -0.45, 0.75, 0, 0.82, 'Oymakor2', 'B'); b.box(-1.75, 1.75, -0.5, 0.8, 0.82, 0.88, 'Oq', '')
    for i in range(5):                                       # non taxlamlari
        for j in range(2):
            x, f = -1.45 + i * 0.36, 0.45 - j * 0.42
            for k in range(1 if city.LOD else R.randint(2, 4)): b.cyl(x + R.uniform(-0.02, 0.02), f, 0.88 + k * 0.055, 0.93 + k * 0.055, 0.15, 'Non', 10, 0.165); b.cyl(x, f, 0.93 + k * 0.055, 0.935 + k * 0.055, 0.075, 'Oymakor2', 8) if not city.LOD else None
    for i in range(4):                                       # ziravor tog'alari
        for j in range(2):
            x, f = 0.52 + i * 0.33, 0.45 - j * 0.42; b.cyl(x, f, 0.88, 0.98, 0.13, 'Chinni', 9, 0.155, False); b.cyl(x, f, 0.96, 1.16, 0.15, ('Zira', 'Zarchava', 'Qalampir', 'Uzum', 'Salat', 'Pomidor', 'Qop', 'Apelsin')[i + j * 4], 9, 0.01)
    if not city.LOD:
        for i in range(3): x = -1.3 + i * 0.62; b.cyl(x, 1.15, 0, 0.45, 0.25, 'Qop', 9, 0.27, False); b.cyl(x, 1.15, 0.38, 0.62, 0.25, ('M6', 'Zira', 'Olma')[i], 9, 0.03)
        for i in range(7): x = -1.5 + i * 0.5; b.box(x - 0.01, x + 0.01, -0.02, 0.0, 2.05, 2.5, 'Qop', 'TB'); [b.box(x - 0.05, x + 0.05, -0.05, 0.03, 1.75 + k * 0.11, 1.84 + k * 0.11, 'Qalampir' if i % 2 else 'Oq', '') for k in range(3)]
    return finish(b, 'rasta2')


# ------------------------------------------------------------------ MINOR
@model
def minor():
    """Minor masjidi: oq marmar, feruza gumbaz, ikki minora; oldi +f. Gabarit x ±24, f -19..+16"""
    b = B(307); ex = []; W = 'OqMar'; c = ('KulNaqsh', 'Koshin2', 'OqMar', 'GumbazF'); c2 = ('Koshin', 'Koshin2', 'Koshin3', 'GumbazF'); H = 8.2
    for i in range(4): b.box(-24.5 - (3 - i) * 0.4, 24.5 + (3 - i) * 0.4, -19.5 - (3 - i) * 0.4, 14.5 + (3 - i) * 0.8, i * 0.2, (i + 1) * 0.2, 'GranitQ' if i < 3 else 'OqMar2')
    z = 0.8; F = {k: Fr(b, (v.o[0], v.o[1] - 3.5), (v.o[0] + v.u[0] * v.L, v.o[1] - 3.5 + v.u[1] * v.L)) for k, v in frames(b, 22.0, 14.5).items()}
    for k, fr in F.items():
        L = fr.L; fr.rect(0, L, z, z + H, 0, W); fr.box(-0.05, L + 0.05, z, z + 0.8, 0, 0.1, 'OqMar2', 'B'); fr.box(-0.15, L + 0.15, z + H - 0.15, z + H + 0.35, -0.3, 0.2, W, ''); koshin(fr, 0.4, L - 0.4, z + H - 1.15, z + H - 0.45, 0.03, 0.75, c)
        n = int(L // 4.6); s = L / n
        for i in range(n):
            m = (i + 0.5) * s
            if k == 'F' and abs(m - L / 2) < 9.2: continue
            fr.box(m - 1.75, m + 1.75, z + 0.8, z + 6.6, 0, 0.07, 'OqMar2', 'B'); ravoq(fr, m - 1.35, m + 1.35, z + 1.0, z + 4.0, z + 5.6, c[0], W, 0.0, 0.10, 8, z + 6.3, c[1])
            ravoq(fr, m - 0.75, m + 0.75, z + 1.4, z + 3.4, z + 4.4, W, 'winlit' if i % 2 else 'win', 0.0, 0.14, 6, z + 4.4, c[2])
    b.quad([(-22, -18, z + H + 0.1), (22, -18, z + H + 0.1), (22, 11, z + H + 0.1), (-22, 11, z + H + 0.1)], 'OqMar2', (0, 0, 1))
    # ikkinchi pog'ona va gumbaz
    b.box(-11.5, 11.5, -16.5, 3.5, z + H, z + H + 4.2, W); b.box(-11.8, 11.8, -16.8, 3.8, z + H + 4.0, z + H + 4.4, W, ''); G = {k: Fr(b, (v.o[0], v.o[1] - 6.5), (v.o[0] + v.u[0] * v.L, v.o[1] - 6.5 + v.u[1] * v.L)) for k, v in frames(b, 11.5, 10.0).items()}
    for k, fr in G.items(): koshin(fr, 0.4, fr.L - 0.4, z + H + 2.8, z + H + 3.8, 0.03, 0.95, c); [ravoq(fr, fr.L * (i + 0.5) / 5 - 0.8, fr.L * (i + 0.5) / 5 + 0.8, z + H + 0.6, z + H + 1.7, z + H + 2.5, W, 'win', 0.0, 0.06, 5, z + H + 2.5, c[1]) for i in range(5)]
    baraban(ex, b, 0, -6.5, z + H + 4.3, 3.6, 8.2, W, c, 24); gumbaz(ex, b, 0, -6.5, z + H + 7.9, 8.2, 'GumbazF', 0.92, 40)
    # peshtoq
    px, p1, HP = 8.6, 14.0, 20.5; b.box(-px, px, 10.0, p1 - 2.6, z, HP, W, 'BF'); b.quad([(-px, 9.9, HP), (px, 9.9, HP), (px, p1, HP), (-px, p1, HP)], W, (0, 0, 1)); fr = Fr(b, (px, p1), (-px, p1)); fr = fr if fr.n[1] > 0 else Fr(b, (-px, p1), (px, p1))
    for s in (-1, 1): b.quad([(s * px, p1 - 2.6, z), (s * px, p1, z), (s * px, p1, HP), (s * px, p1 - 2.6, HP)], W, (s, 0, 0)); g = Fr(b, (s * px, 10.0), (s * px, p1)); g = g if g.n[0] * s > 0 else Fr(b, (s * px, p1), (s * px, 10.0)); koshin(g, 0.5, g.L - 0.5, 2.2, HP - 1.6, 0.03, 1.4, c)
    peshtoq(fr, 0, fr.L, HP, 3.6, fr.L - 3.6, 9.8, 16.2, W, 2.6, c, z, 2.0, eshik='Eshik2')
    ramka(fr, 2.9, fr.L - 2.9, z, HP - 2.3, 0.6, 0.06, c2, 0.6)
    b.quad([(-px, p1 - 2.6, HP - 1), (px, p1 - 2.6, HP - 1), (px, p1 - 2.6, HP), (-px, p1 - 2.6, HP)], W, (0, -1, 0))
    for s in (-1, 1):
        b.box(s * 23.2 - 2.6, s * 23.2 + 2.6, 9.2, 14.4, 0, z + 9.4, W); b.box(s * 23.2 - 2.8, s * 23.2 + 2.8, 9.0, 14.6, z + 9.2, z + 9.7, W, ''); g = Fr(b, (s * 23.2 - 2.6, 14.4), (s * 23.2 + 2.6, 14.4)); g = g if g.n[1] > 0 else Fr(b, (s * 23.2 + 2.6, 14.4), (s * 23.2 - 2.6, 14.4)); ravoq(g, 0.9, 4.3, z + 1.0, z + 5.2, z + 7.4, c[0], W, 0.0, 0.08, 8, z + 8.2, c[1])
        minora(ex, b, s * 23.2, 11.8, z + 9.5, 34.0, 1.75, 1.35, W, c, 6)
    return finish(b, 'minor', ex)


# ------------------------------------------------------------------ HAZRATI IMOM
@model
def hazrat():
    """Hazrati Imom jome masjidi: sariq g'isht, ikki feruza gumbaz, ikki baland minora (x ±37); oldi +f. x ±31, f -13..+14"""
    b = B(309); ex = []; W = 'GishtS'; c = ('Koshin', 'Koshin2', 'Koshin3', 'GumbazY'); H = 11.0
    for i in range(6): b.box(-33 - (5 - i) * 0.45, 33 + (5 - i) * 0.45, -13.5, 14.0 + (5 - i) * 0.5, i * 0.17, (i + 1) * 0.17, 'GranitK')
    z = 1.02; F = {k: Fr(b, (v.o[0], v.o[1] - 1.5), (v.o[0] + v.u[0] * v.L, v.o[1] - 1.5 + v.u[1] * v.L)) for k, v in frames(b, 30.5, 11.5).items()}
    def chok(fr, u0, u1, v0, v1, w=0.012):
        if not city.LOD:
            for i in range(1, int((v1 - v0) / 0.55)): fr.rect(u0, u1, v0 + i * 0.55, v0 + i * 0.55 + 0.03, w, 'GishtS2')
    for k, fr in F.items():
        L = fr.L; fr.rect(0, L, z, z + H, 0, W); chok(fr, 0, L, z + 1, z + H - 1); fr.box(-0.08, L + 0.08, z, z + 1.1, 0, 0.15, 'YashilT', 'B'); fr.box(-0.15, L + 0.15, z + H - 0.1, z + H + 0.4, -0.3, 0.2, W, ''); koshin(fr, 0.4, L - 0.4, z + H - 0.95, z + H - 0.35, 0.04, 0.65, c)
        us = {'F': [2.6, 24.9 - 4.7, L - 24.9 + 4.7, L - 2.6], 'K': [L * (i + 0.5) / 9 for i in range(9)], 'R': [L * (i + 0.5) / 4 for i in range(4)], 'L': [L * (i + 0.5) / 4 for i in range(4)]}[k]
        for u in us:
            fr.box(u - 1.75, u + 1.75, z + 1.4, z + 8.9, 0, 0.10, W, ''); ravoq(fr, u - 1.3, u + 1.3, z + 1.7, z + 5.6, z + 7.4, c[0], W, 0.0, 0.13, 8, z + 8.5, c[2]); ravoq(fr, u - 0.85, u + 0.85, z + 2.2, z + 5.0, z + 6.4, W, 'winlit', 0.0, 0.17, 6, z + 6.4, c[1])
    b.quad([(-30.5, -13, z + H + 0.1), (30.5, -13, z + H + 0.1), (30.5, 10, z + H + 0.1), (-30.5, 10, z + H + 0.1)], 'Tom', (0, 0, 1))
    # markaziy blok: berk peshtoq, koshin ramka
    def blok(x0, x1, f1, HB, chuq=0.0):
        b.box(x0, x1, 8.0, f1 - chuq, z, HB, W, 'BF' if chuq else 'B'); fr = Fr(b, (x1, f1), (x0, f1)); fr = fr if fr.n[1] > 0 else Fr(b, (x0, f1), (x1, f1))
        if chuq:
            for x, s in ((x0, -1), (x1, 1)): b.quad([(x, f1 - chuq, z), (x, f1, z), (x, f1, HB), (x, f1 - chuq, HB)], W, (s, 0, 0))
            b.quad([(x0, f1 - chuq, HB), (x1, f1 - chuq, HB), (x1, f1, HB), (x0, f1, HB)], W, (0, 0, 1))
        b.box(x0 - 0.1, x1 + 0.1, 8.0, f1 + 0.13, z, z + 1.1, 'YashilT', 'B') if not chuq else None
        return fr
    fr = blok(-10.2, 10.2, 13.0, 16.6); L = fr.L; chok(fr, 0, L, z + 1.2, 16.2); fr.box(-0.15, L + 0.15, 16.4, 16.9, -0.3, 0.2, W, ''); koshin(fr, 2.6, L - 2.6, 14.6, 16.0, 0.05, 1.4, c); ramka(fr, 1.0, L - 1.0, z + 1.2, 14.1, 0.75, 0.05, c, 0.75); m = L / 2
    fr.box(m - 5.8, m + 5.8, z + 1.3, 12.6, 0, 0.14, W, 'B'); ravoq(fr, m - 1.6, m + 1.6, z + 1.8, z + 6.4, z + 8.8, c[0], 'winlit', 0.0, 0.18, 9, z + 9.8, c[2]); [fr.box(m + d - 0.05, m + d + 0.05, z + 1.8, z + 7.6, 0.18, 0.22, c[1], 'TB') for d in (-0.8, 0, 0.8)] if not city.LOD else None
    # ikki yon peshtoq — kirish ravoqlari va gumbazlar
    for s in (-1, 1):
        cx = s * 17.6 + s * 0.6; fr = blok(cx - 5.6, cx + 5.6, 12.6, 14.4, 2.4); peshtoq(fr, 0, fr.L, 14.4, 2.5, fr.L - 2.5, 7.4, 11.2, W, 2.4, c, z, 1.5, eshik='Eshik2', taxmon=False); koshin(fr, 0.7, 1.7, z + 1.4, 13.6, 0.05, 1.0, c); koshin(fr, fr.L - 1.7, fr.L - 0.7, z + 1.4, 13.6, 0.05, 1.0, c)
        baraban(ex, b, cx, -1.5, z + H, 3.4, 6.4, W, c, 22); gumbaz(ex, b, cx, -1.5, z + H + 3.4, 6.4, 'GumbazY', 0.95, 36)
        b.cyl(s * 37, -4.0, 0, 1.2, 4.2, 'GranitK', 8); minora(ex, b, s * 37, -4.0, 1.0, 50.0, 2.6, 1.7, W, c, 9, 24)
    return finish(b, 'hazrat', ex)


# ------------------------------------------------------------------ KO'KALDOSH
@model
def kokaldosh():
    """Ko'kaldosh madrasasi: baland peshtoq, ikki qavatli ravoqlar, burchak guldastalari, hovlisiga kirsa bo'ladi.
    Gabarit x ±22.5, f -19..+19; darvoza kengligi 3.4 m (x = 0)"""
    b = B(311); ex = []; W = 'GishtS'; c = ('Koshin', 'Koshin2', 'Koshin3', 'GumbazF'); X, Y, T, H = 21.5, 17.0, 5.4, 9.6; z = 0.0
    b.quad([(-X, -Y, 0.06), (X, -Y, 0.06), (X, Y, 0.06), (-X, Y, 0.06)], 'GishtYol', (0, 0, 1))
    def qavatlar(fr, u0, u1, n, chuq=1.3, lit=0.4, koshinli=True):
        """ikki qavatli ravoqli galereya bo'lagi"""
        s = (u1 - u0) / n; R = b.R
        for fl, (v0, vs, vt, top) in enumerate(((0.0, 2.5, 3.7, 4.6), (4.6, 7.3, 8.5, H))):
            for i in range(n):
                a, e = u0 + i * s, u0 + (i + 1) * s; k = 0.55; fr.rect(a, a + k, v0, top, 0, W); fr.rect(e - k, e, v0, top, 0, W); ravoq(fr, a + k, e - k, v0, vs, vt, W, None, chuq, 0, 7, top, None)
                if koshinli:
                    g = 0.05 if not city.LOD else 0.14; q0, q1 = a + k, e - k; m = 4 if city.LOD else 10
                    for j in range(m): x0, x1 = q0 + (q1 - q0) * j / m, q0 + (q1 - q0) * (j + 1) / m; b.quad([fr.P(x0, egri(q0, q1, vs, vt, x0) + 0.05, g), fr.P(x1, egri(q0, q1, vs, vt, x1) + 0.05, g), fr.P(x1, vt + 0.4, g), fr.P(x0, vt + 0.4, g)], c[0], (*fr.n, 0))
                    if not city.LOD: [yulduz(fr, x, vt - 0.05, 0.26, g, c[1], c[2], c[0]) for x in (q0 + 0.36, q1 - 0.36)]
                m0, m1 = (a + e) / 2 - 0.65, (a + e) / 2 + 0.65; fr.rect(a + k, e - k, v0, vt, -chuq, W, 0.95); ravoq(fr, m0, m1, v0 + 0.05, v0 + 1.6, v0 + 2.3, W, 'winlit' if fl and R.random() < lit else 'Eshik2', 0.0, -chuq + 0.05, 5, v0 + 2.3, None)
                if fl and not city.LOD:                       # yog'och panjara
                    fr.box(a + k, e - k, v0 + 0.85, v0 + 0.93, -0.25, -0.15, 'Oymakor', 'LR'); [fr.box(a + k + j * (s - 2 * k) / 8 - 0.02, a + k + j * (s - 2 * k) / 8 + 0.02, v0, v0 + 0.85, -0.22, -0.18, 'Oymakor', 'TB') for j in range(1, 8)]
            fr.box(u0, u1, top - 0.12, top + 0.05, 0, 0.09, W, 'LR')
        fr.box(u0, u1, H, H + 0.55, -0.35, 0.12, W, 'LR'); koshin(fr, u0, u1, H - 0.62, H - 0.14, 0.03, 0.5, c)
    def devor(p, q, out, *a, **k):
        fr = Fr(b, p, q); fr = fr if fr.n[0] * out[0] + fr.n[1] * out[1] > 0 else Fr(b, q, p); qavatlar(fr, *([0, fr.L] if not a else a[:2]), k.get('n', 4), k.get('chuq', 1.3), k.get('lit', 0.4)); return fr
    px = 7.2
    for s in (-1, 1): devor((s * px, Y), (s * X, Y), (0, 1), n=3)                      # old
    for s in (-1, 1):                                                               # yon va orqa tashqi devorlar (sodda taxmonli)
        fr = Fr(b, (s * X, -Y), (s * X, Y)); fr = fr if fr.n[0] * s > 0 else Fr(b, (s * X, Y), (s * X, -Y)); L = fr.L; fr.rect(0, L, 0, H + 0.55, 0, W)
        for i in range(8): m = L * (i + 0.5) / 8; ravoq(fr, m - 1.4, m + 1.4, 1.0, 5.4, 7.4, W, W, -0.02 if not city.LOD else 0, 0.10, 7, 8.2, c[1])
    fr = Fr(b, (-X, -Y), (X, -Y)); fr = fr if fr.n[1] < 0 else Fr(b, (X, -Y), (-X, -Y)); fr.rect(0, fr.L, 0, H + 0.55, 0, W); [ravoq(fr, fr.L * (i + 0.5) / 9 - 1.5, fr.L * (i + 0.5) / 9 + 1.5, 1.0, 5.4, 7.4, W, W, -0.02 if not city.LOD else 0, 0.10, 7, 8.2, c[1]) for i in range(9)]
    # hovli tomoni
    ix, iy = X - T, Y - T
    for s in (-1, 1): devor((s * ix, -iy), (s * ix, iy), (-s, 0), n=6)
    for s in (-1, 1): devor((s * px * 0.62, iy), (s * ix, iy), (0, -1), n=3); devor((s * px * 0.72, -iy), (s * ix, -iy), (0, 1), n=3)
    # tomlar
    for x0, x1, f0, f1 in ((-X, X, iy, Y), (-X, X, -Y, -iy), (-X, -ix, -iy, iy), (ix, X, -iy, iy)): b.quad([(x0, f0, H + 0.3), (x1, f0, H + 0.3), (x1, f1, H + 0.3), (x0, f1, H + 0.3)], 'GishtS2', (0, 0, 1))
    # asosiy peshtoq (old), o'rtasidan yo'lak
    p1, HP = 19.0, 20.0; fr = Fr(b, (px, p1), (-px, p1)); fr = fr if fr.n[1] > 0 else Fr(b, (-px, p1), (px, p1)); L = fr.L; m = L / 2; a0, a1, vs, vt, ch = 2.7, L - 2.7, 8.6, 14.6, 4.2
    peshtoq(fr, 0, L, HP, a0, a1, vs, vt, W, 0.0, c, 0, 2.2, eshik=None); ramka(fr, 2.0, L - 2.0, 0.2, HP - 2.6, 0.55, 0.06, c, 0.55)
    for s in (-1, 1): b.quad([(s * px, iy, 0), (s * px, p1, 0), (s * px, p1, HP), (s * px, iy, HP)], W, (s, 0, 0))
    b.quad([(-px, iy, HP), (px, iy, HP), (px, p1, HP), (-px, p1, HP)], 'GishtS2', (0, 0, 1)); b.quad([(-px, iy, H), (px, iy, H), (px, iy, HP), (-px, iy, HP)], W, (0, -1, 0))
    ravoq(fr, a0, a1, 0, vs, vt, W, None, ch, 0, 12, vt, None); gw = 1.7
    # peshtoq ichidagi devor (yo'lak bilan) — oldi va hovli tomoni
    fi = Fr(b, fr.P(a0, 0, -ch)[:2], fr.P(a1, 0, -ch)[:2]); fi = fi if fi.n[1] > 0 else Fr(b, fr.P(a1, 0, -ch)[:2], fr.P(a0, 0, -ch)[:2]); Li = fi.L; mi = Li / 2
    n = 4 if city.LOD else 14
    for i in range(n):                                       # ravoq shaklidagi ichki devor
        x0, x1 = Li * i / n, Li * (i + 1) / n; lo = 0 if (x1 <= mi - gw + 1e-6 or x0 >= mi + gw - 1e-6) else 5.2; e0, e1 = egri(0, Li, vs, vt, x0) + 0.4, egri(0, Li, vs, vt, x1) + 0.4; b.quad([fi.P(x0, lo, 0), fi.P(x1, lo, 0), fi.P(x1, e1, 0), fi.P(x0, e0, 0)], W, (0, 1, 0), 0.95)
    if not city.LOD:
        ravoq(fi, mi - gw, mi + gw, 0, 3.4, 5.0, W, None, 0.0, 0.05, 8, 5.4, c[1]); ravoq(fi, mi - 1.1, mi + 1.1, 7.2, 9.4, 10.8, c[0], 'win', 0.0, 0.05, 6, 11.4, c[2]); [ravoq(fi, mi + d - 0.8, mi + d + 0.8, 0.4, 2.8, 3.9, W, c[0], 0.0, 0.05, 6, 3.9, c[1]) for d in (-3.2, 3.2)]
    fk = p1 - ch
    for s in (-1, 1): b.quad([(s * gw, fk, 0), (s * gw, iy, 0), (s * gw, iy, 5.0), (s * gw, fk, 5.0)], W, (-s, 0, 0), 0.9)      # yo'lak yonlari
    b.quad([(-gw, fk, 5.0), (gw, fk, 5.0), (gw, iy, 5.0), (-gw, iy, 5.0)], W, (0, 0, -1), 0.85)
    g = Fr(b, (-px * 0.62, iy - 0.01), (px * 0.62, iy - 0.01)); g = g if g.n[1] < 0 else Fr(b, (px * 0.62, iy - 0.01), (-px * 0.62, iy - 0.01)); lm = g.L / 2; g.rect(0, lm - gw, 0, H, 0, W); g.rect(lm + gw, g.L, 0, H, 0, W); ravoq(g, lm - gw, lm + gw, 0, 3.4, 5.0, W, None, 0.0, 0, 8, H, c[1])
    # hovli to'ridagi (orqa) peshtoq
    q = px * 0.72; g = Fr(b, (-q, -iy + 1.2), (q, -iy + 1.2)); g = g if g.n[1] > 0 else Fr(b, (q, -iy + 1.2), (-q, -iy + 1.2)); peshtoq(g, 0, g.L, 13.5, 1.7, g.L - 1.7, 6.4, 9.9, W, 2.6, c, 0, 1.4, eshik='Eshik2', taxmon=False); b.box(-q, q, -Y + 0.2, -iy + 1.2 - 2.6, H, 13.5, W, 'B'); [b.quad([(s * q, -iy - 1.4, 0), (s * q, -iy + 1.2, 0), (s * q, -iy + 1.2, 13.5), (s * q, -iy - 1.4, 13.5)], W, (s, 0, 0)) for s in (-1, 1)]; b.quad([(-q, -iy - 1.4, 13.5), (q, -iy - 1.4, 13.5), (q, -iy + 1.2, 13.5), (-q, -iy + 1.2, 13.5)], 'GishtS2', (0, 0, 1))
    # burchak guldastalari
    for s in (-1, 1): minora(ex, b, s * (X - 0.2), Y - 0.4, 0, 16.5, 1.75, 1.45, W, c, 7, 18)
    # peshtoq ortidagi ikki gumbaz
    for s in (-1, 1): baraban(ex, b, s * 14.4, Y - 2.9, H + 0.3, 1.9, 2.3, W, c, 14, False); gumbaz(ex, b, s * 14.4, Y - 2.9, H + 2.2, 2.3, 'GumbazF', 0.95, 24)
    # hovli bog'i
    for sx in (-1, 1):
        for sf in (-1, 1): b.box(sx * 6.4 - 4.2, sx * 6.4 + 4.2, sf * 5.6 - 3.9, sf * 5.6 + 3.9, 0.06, 0.22, 'Yulgun', 'B'); [tuvak(b, sx * 2.6, sf * 2.4, 0.06, 7 + sx + sf)] if not city.LOD else None
    b.cyl(0, 0, 0.06, 0.45, 1.5, 'OqMar', 16); b.cyl(0, 0, 0.45, 0.47, 1.25, 'Suv', 16)
    return finish(b, 'kokaldosh', ex)


if __name__ == '__main__':

    city.run(MODELS)
