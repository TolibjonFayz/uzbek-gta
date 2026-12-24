# Markaz inshootlari: temur, hotel, kuranty, arka, monument, teatr, teleminora, favvora (haqiqiy suratlar asosida)
#   bash tools/blender/cb.sh city_markaz.py temur hotel,kuranty arka,monument teatr teleminora,favvora
import bpy, math, os, sys, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import city, city_shops as cs
from city import tube, join, link, activate
from city_buildings import B, Fr, C, frames, yulduz
from city_shops import finish, M, ravoq

C.update({'Bronza': '#4d4a3c', 'GranitQ': '#6e3f37', 'GranitT': '#3a2a2a', 'GranitK': '#a7a5a3', 'Oltin2': '#c9a24a', 'Marmar': '#e9e4d8', 'MarmarK': '#cfc8b8', 'Kumush': '#b9c0c6', 'GishtT': '#d0b486', 'GishtT2': '#b99a6b',
          'Suv': '#3f9fc9', 'Panjara': '#dcd8cc', 'Panjara2': '#c4bfb2', 'Siferblat': '#1d1f22', 'Minor': '#c9ced2', 'Minor2': '#8f999f', 'Minor3': '#3f6f96', 'QizilA': '#c23b2e', 'Zina': '#8a4b3c', 'EshikT': '#5a3a24'})
MODELS = {}


def model(fn):
    MODELS[fn.__name__] = fn
    return fn


# ------------------------------------------------------------------ haykaltaroshlik
def ell(c, r, rot=(0, 0, 0)):
    """ellipsoid: c = (x, f, z), r = (rx, rf, rz), rot gradus"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1, location=(c[0], -c[1], c[2]), rotation=[math.radians(a) for a in rot])
    o = bpy.context.active_object; o.scale = r; return o


def q(pts, r, r2=None, sides=10):
    lod = city.LOD; city.LOD = False                       # haykal har doim to'liq yasaladi, keyin soddalashtiriladi
    o = tube('q', pts, r, M('Bronza'), sides, r2); city.LOD = lod
    return o


def haykal(parts, m, vox, tris, lod_tris, s=1.0, at=(0, 0, 0), yaw=0.0):
    """bo'laklarni bitta silliq shaklga eritish (voxel remesh) va uchburchak soniga keltirish"""
    for p in parts:
        activate(p); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); p.data.materials.clear()
    activate(parts[0])
    for p in parts[1:]: p.select_set(True)
    bpy.ops.object.join(); o = bpy.context.active_object
    md = o.modifiers.new('r', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = vox; bpy.ops.object.modifier_apply(modifier='r')
    md = o.modifiers.new('s', 'SMOOTH'); md.factor = 0.5; md.iterations = 2; bpy.ops.object.modifier_apply(modifier='s')
    o.data.calc_loop_triangles(); n = len(o.data.loop_triangles); want = lod_tris if city.LOD else tris
    if n > want: md = o.modifiers.new('d', 'DECIMATE'); md.ratio = want / n; bpy.ops.object.modifier_apply(modifier='d')
    o.data.materials.append(M(m)); [setattr(p, 'material_index', 0) for p in o.data.polygons]
    o.data.transform(Matrix.Translation((at[0], -at[1], at[2])) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Scale(s, 4))
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50))
    return o


def yozuv(txt, size, at, m, d=0.03, yaw=0.0, res=2):
    """bo'rtma yozuv, old tomonga (+f) qaragan; at = markaz (x, f, z)"""
    if city.LOD: return None
    cu = bpy.data.curves.new('y', 'FONT'); cu.body = txt; cu.size = size; cu.extrude = d; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = res
    o = link(bpy.data.objects.new('y', cu)); activate(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.active_object
    o.data.transform(Matrix.Translation((at[0], -at[1], at[2])) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'X'))
    o.data.materials.clear(); o.data.materials.append(M(m)); return o


def oval(b, hx, hf, z0, z1, m, k=1.0, k1=None, n=28, cap=True, p=3.2):
    """superellips ko'ndalang kesimli jism (poydevor)"""
    k1 = k if k1 is None else k1; n = 12 if city.LOD else n
    P = [(hx * abs(math.cos(a)) ** (2 / p) * (1 if math.cos(a) >= 0 else -1), hf * abs(math.sin(a)) ** (2 / p) * (1 if math.sin(a) >= 0 else -1)) for a in [2 * math.pi * i / n for i in range(n)]]
    for a, c in zip(P, P[1:] + P[:1]): b.quad([(a[0] * k, a[1] * k, z0), (c[0] * k, c[1] * k, z0), (c[0] * k1, c[1] * k1, z1), (a[0] * k1, a[1] * k1, z1)], m, (a[0] + c[0], a[1] + c[1], 0))
    if cap: b.quad([(x * k1, f * k1, z1) for x, f in P], m, (0, 0, 1))


@model
def temur():
    """Amir Temur haykali: otliq bronza haykal, granit poydevor; oldi +f"""
    b = B(201)
    oval(b, 4.6, 5.4, 0, 0.18, 'GranitK'); oval(b, 4.0, 4.8, 0.18, 0.36, 'GranitK'); oval(b, 3.4, 4.2, 0.36, 0.54, 'GranitQ')
    oval(b, 2.15, 3.0, 0.54, 0.95, 'GranitT', 1.14, 1.06, cap=False); oval(b, 2.15, 3.0, 0.95, 4.1, 'GranitQ', 1.0, 0.95, cap=False); oval(b, 2.15, 3.0, 4.1, 4.35, 'GranitT', 1.0, 1.05); oval(b, 2.0, 2.75, 4.35, 4.75, 'Bronza', 1.0, 0.9)
    b.box(-1.45, 1.45, 2.6, 3.02, 1.35, 3.85, 'GranitT', 'BK')
    ex = [yozuv('AMIR TEMUR', 0.42, (0, 3.03, 3.35), 'Oltin2', 0.02), yozuv('KUCH ADOLATDADUR', 0.23, (0, 3.03, 2.75), 'Oltin2', 0.015), yozuv('СИЛА В СПРАВЕДЛИВОСТИ', 0.19, (0, 3.03, 2.35), 'Oltin2', 0.015), yozuv('STRENGTH IN JUSTICE', 0.21, (0, 3.03, 1.97), 'Oltin2', 0.015)]
    P = []
    # ot
    P += [ell((0, 0, 2.18), (0.56, 1.25, 0.66)), ell((0, 0.95, 2.25), (0.54, 0.62, 0.68)), ell((0, -0.95, 2.32), (0.60, 0.72, 0.64)),
          q([(0, 0.95, 2.55), (0, 1.38, 3.05), (0, 1.62, 3.55), (0, 1.72, 3.95)], 0.46, 0.24), ell((0, 1.30, 3.05), (0.22, 0.48, 0.70), (28, 0, 0)),
          q([(0, 1.62, 4.02), (0, 1.98, 3.82), (0, 2.28, 3.42), (0, 2.42, 3.12)], 0.25, 0.125), ell((0, 1.86, 3.80), (0.19, 0.30, 0.26)), ell((0, 2.44, 3.12), (0.135, 0.14, 0.14))]
    for s in (-1, 1): P += [q([(s * 0.11, 1.62, 4.15), (s * 0.14, 1.60, 4.32), (s * 0.12, 1.64, 4.46)], 0.075, 0.02)]
    for i in range(9): t = i / 8; P.append(ell((0.05 * (-1) ** i, 1.44 - 0.62 * t, 4.12 - 1.35 * t), (0.10, 0.20, 0.24)))       # yol
    leg = lambda p, r=(0.27, 0.115): P.extend([q(p[:3], r[0], 0.15), q(p[2:], 0.125, r[1]), ell(p[-1], (0.17, 0.21, 0.14)), ell(p[2], (0.155, 0.16, 0.17))])
    leg([(0.33, 0.98, 2.0), (0.36, 1.06, 1.50), (0.34, 1.10, 1.08), (0.34, 1.08, 0.62), (0.34, 1.02, 0.30), (0.34, 1.10, 0.10)])
    leg([(-0.33, 1.00, 2.0), (-0.36, 1.45, 1.78), (-0.35, 1.78, 1.52), (-0.34, 1.72, 1.10), (-0.34, 1.62, 0.86), (-0.34, 1.52, 0.74)])
    leg([(0.38, -1.05, 2.1), (0.42, -0.90, 1.62), (0.38, -1.05, 1.20), (0.37, -1.42, 0.85), (0.37, -1.36, 0.35), (0.37, -1.24, 0.10)], (0.38, 0.12))
    leg([(-0.38, -1.00, 2.1), (-0.42, -0.60, 1.60), (-0.38, -0.62, 1.18), (-0.37, -0.92, 0.82), (-0.37, -0.76, 0.34), (-0.37, -0.62, 0.10)], (0.38, 0.12))
    P += [q([(0, -1.50, 2.62), (0, -1.85, 2.55), (0.04, -2.02, 2.05), (0.05, -2.02, 1.35), (0.02, -1.92, 0.85)], 0.15, 0.10), ell((0.04, -2.02, 1.6), (0.16, 0.18, 0.55))]
    # egar va yopinchiq
    P += [ell((0, -0.15, 2.72), (0.52, 0.62, 0.20)), ell((0, -0.72, 2.90), (0.36, 0.12, 0.24)), ell((0, 0.42, 2.88), (0.22, 0.10, 0.22))]
    for s in (-1, 1): P.append(ell((s * 0.55, -0.15, 2.35), (0.09, 0.62, 0.50)))
    # chavandoz
    P += [q([(0, -0.18, 2.85), (0, -0.16, 3.30), (0, -0.08, 3.75), (0, -0.05, 4.0)], 0.40, 0.36), ell((0, -0.06, 3.82), (0.56, 0.34, 0.30)), ell((0, -0.14, 3.18), (0.45, 0.37, 0.12)),
          q([(0, -0.03, 4.0), (0, 0.0, 4.28)], 0.15, 0.14), ell((0, 0.04, 4.46), (0.20, 0.235, 0.27)), ell((0, 0.22, 4.28), (0.12, 0.13, 0.22)), ell((0, 0.265, 4.44), (0.04, 0.06, 0.07)),
          q([(0, 0.02, 4.55), (0, 0.02, 4.68), (0, 0.0, 4.84)], 0.265, 0.20), q([(0, 0.0, 4.80), (0, -0.02, 5.02)], 0.16, 0.03), q([(0.02, 0.10, 4.80), (0.05, 0.0, 5.10), (0.06, -0.14, 5.22)], 0.05, 0.035)]
    for i in range(8): a = i * math.pi / 4; P.append(q([(0.23 * math.cos(a), 0.02 + 0.23 * math.sin(a), 4.68), (0.25 * math.cos(a), 0.02 + 0.25 * math.sin(a), 4.90)], 0.055, 0.02))   # toj tishlari
    P += [q([(0.48, -0.04, 3.86), (0.70, 0.12, 3.50), (0.66, 0.42, 3.24), (0.30, 0.78, 3.20)], 0.185, 0.095), ell((0.26, 0.84, 3.20), (0.10, 0.12, 0.10))]                    # chap qo'l — jilov
    P += [q([(-0.48, -0.02, 3.88), (-0.88, 0.28, 4.10), (-1.08, 0.62, 4.56), (-1.16, 0.88, 5.02)], 0.185, 0.09), ell((-1.17, 0.94, 5.18), (0.08, 0.08, 0.17), (-18, 0, 0))]     # o'ng qo'l — oldinga
    for i in range(4): P.append(q([(-1.17 + (i - 1.5) * 0.055, 0.96, 5.26), (-1.18 + (i - 1.5) * 0.10, 1.02, 5.50)], 0.036, 0.026))
    for s in (-1, 1): P += [q([(s * 0.30, -0.10, 2.92), (s * 0.66, 0.32, 2.60), (s * 0.70, 0.40, 2.30)], 0.27, 0.20), q([(s * 0.70, 0.38, 2.34), (s * 0.70, 0.18, 1.80), (s * 0.69, 0.16, 1.45)], 0.19, 0.12), ell((s * 0.69, 0.32, 1.40), (0.10, 0.24, 0.10))]
    P += [ell((0, -0.42, 3.45), (0.52, 0.17, 0.62), (-10, 0, 0)), ell((0, -0.72, 2.98), (0.58, 0.40, 0.24), (-25, 0, 0)), ell((0, -1.10, 2.80), (0.54, 0.42, 0.13), (-12, 0, 0))]        # chopon etagi
    P += [q([(0.60, 0.30, 2.95), (0.74, -0.35, 2.55), (0.76, -1.05, 2.05), (0.72, -1.55, 1.78)], 0.062, 0.045), q([(0.60, 0.22, 2.98), (0.60, 0.44, 3.02)], 0.05, 0.05)]                 # qilich
    P += [q([(0.24, 0.84, 3.20), (0.20, 1.6, 3.25), (0.13, 2.22, 3.30)], 0.030, 0.030), q([(0.20, 0.84, 3.20), (-0.20, 1.5, 3.25), (-0.13, 2.22, 3.30)], 0.030, 0.030)]
    ex.append(haykal(P, 'Bronza', 0.042, 13000, 1400, 1.42, (0, -0.05, 4.72)))
    return finish(b, 'temur', ex)


@model
def hotel():
    """Hotel Uzbekistan: ochiq kitob shakli (o'rtasi ichkarida), quyoshdan panjara; 54 m keng, 17 qavat"""
    b = B(203); R = b.R; fh = 2.85; z0 = 6.2; nf = 16; H = z0 + nf * fh; W = 27.0; seg = 10; D = 8.6
    line = [(-W + 2 * W * i / seg, 5.2 * abs(-1 + 2 * i / seg) ** 1.7 - 0.2) for i in range(seg + 1)]      # old chiziq: chetlari oldinga chiqqan
    back = [(x * 0.985, f - D) for x, f in line]
    def panels(P, out):
        for p, q_ in zip(P, P[1:]):
            fr = Fr(b, p, q_)
            if fr.n[1] * out < 0: fr = Fr(b, q_, p)
            yield fr
    for P, out in ((line, 1), (back, -1)):
        for fr in panels(P, out):
            L = fr.L; n = 4; cw = L / n
            for fl in range(nf):                               # oynalar (panjara ortida)
                v = z0 + fl * fh; m = n if not city.LOD else 2
                fr.rect(0, L, v, v + 0.55, 0, 'Panjara2')
                for c in range(m): fr.rect(c * L / m, (c + 1) * L / m, v + 0.55, v + fh, 0, 'winlit' if R.random() < 0.33 else 'win', R.uniform(0.6, 1.0))
            if city.LOD:
                for fl in range(nf + 1): fr.box(0, L, z0 + fl * fh - 0.16, z0 + fl * fh + 0.16, 0, 0.7, 'Panjara', 'LR')
                for c in range(n): fr.box(c * cw - 0.14, c * cw + 0.14, z0, H, 0, 0.7, 'Panjara', 'TB')
                continue
            for fl in range(nf * 2 + 1):                       # yarim qavatli gorizontal tokchalar
                v = z0 + fl * fh / 2; fr.box(-0.04, L + 0.04, v - 0.09, v + 0.09, 0.05, 0.80, 'Panjara', 'LR')
            for c in range(n): fr.box(c * cw - 0.09, c * cw + 0.09, z0, H, 0.05, 0.95, 'Panjara', 'TB')
            for fl in range(nf * 2):                           # shaxmat tartibidagi o'rta qovurg'alar
                v = z0 + fl * fh / 2
                for c in range(n):
                    u = (c + (0.36 if fl % 2 else 0.68)) * cw; fr.box(u - 0.06, u + 0.06, v + 0.09, v + fh / 2 - 0.09, 0.05, 0.78, 'Panjara', 'TB')
    for s in (0, -1):                                          # yon devorlar
        p, q_ = line[s], back[s]; fr = Fr(b, p, q_)
        if fr.n[0] * p[0] < 0: fr = Fr(b, q_, p)
        fr.rect(0, fr.L, z0 - 0.2, H + 1.0, 0, 'Marmar')
        for i in range(3): u = fr.L * (i + 0.5) / 3; fr.box(u - 0.5, u + 0.5, z0, H, 0, 0.35, 'Panjara', 'TB'); fr.rect(u - 0.18, u + 0.18, z0, H, 0.36 if not city.LOD else 0.5, 'win', 0.8)
    for a, c, e, g in zip(line, line[1:], back, back[1:]):     # tom va pastki yuza
        b.quad([(*a, H), (*c, H), (*g, H), (*e, H)], 'Tom', (0, 0, 1)); b.quad([(*a, z0 - 0.2), (*c, z0 - 0.2), (*g, z0 - 0.2), (*e, z0 - 0.2)], 'Marmar', (0, 0, -1))
    for P, out in ((line, 1), (back, -1)):
        for fr in panels(P, out): fr.box(-0.05, fr.L + 0.05, H - 0.1, H + 1.1, -0.3, 0.98, 'Marmar', 'LR'); fr.box(-0.05, fr.L + 0.05, z0 - 0.45, z0 + 0.1, -0.3, 0.98, 'Marmar', 'LR')
    # pastki qavat: vestibyul
    lob = [(x * 0.95, f - 1.0) for x, f in line]; lobb = [(x * 0.95, f + 1.0) for x, f in back]
    for P, out in ((lob, 1), (lobb, -1)):
        for fr in panels(P, out):
            fr.rect(0, fr.L, 0, 0.4, 0, 'GranitT'); fr.rect(0, fr.L, 4.9, z0, 0, 'MarmarK')
            for c in range(3): fr.rect(c * fr.L / 3 + 0.05, (c + 1) * fr.L / 3 - 0.05, 0.4, 4.9, 0, 'winlit' if c % 2 else 'win', 1.0); fr.rect((c + 1) * fr.L / 3 - 0.05, (c + 1) * fr.L / 3 + 0.05, 0.4, 4.9, 0.0, 'RomQ')
            fr.box(-0.02, fr.L + 0.02, 2.9, 3.05, 0, 0.06, 'RomQ', 'LR')
    for s in (0, -1):
        fr = Fr(b, lob[s], lobb[s]); fr = fr if fr.n[0] * lob[s][0] > 0 else Fr(b, lobb[s], lob[s]); fr.rect(0, fr.L, 0, z0, 0, 'MarmarK')
    for x, f in line[::1]: b.box(x * 0.985 - 0.3, x * 0.985 + 0.3, f - 0.5, f + 0.1, 0, z0, 'Marmar', 'TB')
    # kirish soyaboni
    b.box(-6.5, 6.5, -1.4, 6.4, 3.9, 4.35, 'Marmar', ''); b.box(-6.1, 6.1, -1.0, 6.0, 3.84, 3.9, 'lamp', 'T' if False else ''); b.box(-6.6, 6.6, 6.35, 6.5, 3.85, 4.5, 'Oltin2', '')
    for x in (-5.8, 5.8): b.box(x - 0.35, x + 0.35, 5.2, 5.9, 0, 3.85, 'GranitQ', 'TB')
    b.box(-8, 8, -1.2, 6.8, 0, 0.15, 'GranitK')
    # tomda restoran va harflar
    b.box(-9, 9, -5.8, -1.9, H, H + 3.0, 'win', 'B', 1.1); b.box(-9.6, 9.6, -6.3, -1.4, H + 3.0, H + 3.35, 'Marmar', '')
    for x in (-18, 16): b.box(x - 2, x + 2, -4.0, -0.5, H, H + 2.4, 'MarmarK')
    y = yozuv('HOTEL UZBEKISTAN', 3.4, (0, 0.6, H + 2.75), 'lamp', 0.10, res=3); ex = [y]
    if not city.LOD: b.box(-16.5, 16.5, 0.42, 0.50, H + 1.35, H + 1.47, 'Qora', ''); [b.box(-16 + i * 4 - 0.05, -16 + i * 4 + 0.05, 0.40, 0.50, H, H + 1.4, 'Qora', 'TB') for i in range(9)]
    else: b.quad([(-15, 0.6, H + 1.7), (15, 0.6, H + 1.7), (15, 0.6, H + 3.8), (-15, 0.6, H + 3.8)], 'lamp', (0, 1, 0))
    return finish(b, 'hotel', ex)


@model
def kuranty():
    """Toshkent kuranti: g'isht minora 27 m, soat 4 tomonda (millari o'yinda), oq shiyponcha; o'ngda ravoqli qanot (x 3..14)"""
    b = B(205); hx = 2.45
    def sideframes(h, f0=0.0): return frames(b, h, h)
    # poydevor bloki 6.4 x 6.4 x 7.2
    for k, fr in sideframes(3.2).items():
        fr.rect(0, fr.L, 0, 7.0, 0, 'GishtT'); fr.box(-0.1, fr.L + 0.1, 0, 0.6, 0, 0.12, 'GranitK', 'B'); fr.box(-0.25, fr.L + 0.25, 6.9, 7.15, 0, 0.3, 'Oq', ''); fr.box(-0.12, fr.L + 0.12, 7.15, 7.5, -0.4, 0.14, 'Marmar', '')
        fr.box(-0.08, fr.L + 0.08, 5.6, 5.8, 0, 0.1, 'Oq', '')
        if not city.LOD:
            for i in range(1, 16): fr.rect(0, fr.L, 0.6 + i * 0.31, 0.62 + i * 0.31, 0.012, 'GishtT2')
        if k == 'F':                                           # eshik ravog'i
            ravoq(fr, 1.9, 4.5, 0.2, 2.6, 4.2, 'GishtT', 'EshikT', 0.0, 0.08, 7, 4.5, 'Oq'); fr.rect(1.9, 4.5, 4.2, 4.5, 0.08, 'GishtT')
            if not city.LOD: fr.box(3.17, 3.23, 0.2, 4.0, 0.08, 0.12, 'Qora', ''); fr.box(1.6, 1.9, 0, 4.9, 0, 0.14, 'Oq', ''); fr.box(4.5, 4.8, 0, 4.9, 0, 0.14, 'Oq', ''); fr.box(1.6, 4.8, 4.6, 4.9, 0, 0.16, 'Oq', '')
    # tana
    z0, z1 = 7.4, 20.6
    for k, fr in sideframes(hx).items():
        fr.rect(0, fr.L, z0, z1, 0, 'GishtT'); c = fr.L / 2
        for u in (0.0, fr.L - 0.5): fr.box(u, u + 0.5, z0, z1, 0, 0.12, 'GishtT', 'TB', 0.94)
        if not city.LOD:
            for i in range(1, 42): fr.rect(0.5, fr.L - 0.5, z0 + i * 0.31, z0 + i * 0.31 + 0.02, 0.012, 'GishtT2')
        # bezakli doira (pastda) va soat (tepada)
        def disk(v, r, w, m, n=24, m2=None):
            n = 10 if city.LOD else n; b.quad([fr.P(c + r * math.cos(2 * math.pi * i / n), v + r * math.sin(2 * math.pi * i / n), w) for i in range(n)], m, (*fr.n, 0))
        g = 0.12 if city.LOD else 0.05
        disk(9.2, 1.15, g, 'Oq'); disk(9.2, 0.92, g * 1.6, 'Marmar')
        if not city.LOD: yulduz(fr, c, 9.2, 0.78, 0.08, 'Oltin2', 'Oq', 'Feruza')
        fr.box(c - 1.75, c + 1.75, 16.0, 19.5, 0, 0.14, 'Oq', ''); disk(17.75, 1.55, 0.18 if not city.LOD else 0.3, 'Oltin2'); disk(17.75, 1.42, 0.20 if not city.LOD else 0.42, 'Siferblat')
        if not city.LOD:
            for i in range(12):
                a = math.radians(30 * i); r0 = 1.02 if i % 3 else 0.92; fr.bar(c + r0 * math.sin(a), 17.75 + r0 * math.cos(a), c + 1.30 * math.sin(a), 17.75 + 1.30 * math.cos(a), 0.11 if i % 3 == 0 else 0.06, 0.20, 0.225, 'Oq')
        fr.box(-0.12, fr.L + 0.12, z1 - 0.2, z1 + 0.15, 0, 0.18, 'Oq', '')
        if not city.LOD: [fr.box(u, u + 0.22, z1 - 0.65, z1 - 0.2, 0, 0.2, 'Oq', 'T') for u in [0.05 + i * (fr.L - 0.32) / 9 for i in range(10)]]
        fr.box(-0.35, fr.L + 0.35, z1 + 0.15, z1 + 0.45, 0, 0.42, 'Oq', '')
    # shiyponcha: har tomonda 3 ravoq
    h2, z2, z3 = 2.2, z1 + 0.45, z1 + 4.6
    b.quad([(-2.8, -2.8, z2), (2.8, -2.8, z2), (2.8, 2.8, z2), (-2.8, 2.8, z2)], 'Oq', (0, 0, 1))
    for k, fr in sideframes(h2).items():
        w = 0.98; gaps = [(0.42 + i * 1.29, 0.42 + i * 1.29 + w) for i in range(3)]; x = 0
        for a, c in gaps: fr.rect(x, a, z2, z3, 0, 'Oq'); ravoq(fr, a, c, z2 + 0.6, z2 + 2.4, z2 + 3.1, 'Oq', None, 0.35, 0, 6, z3); fr.rect(a, c, z2, z2 + 0.6, 0, 'Oq'); x = c
        fr.rect(x, fr.L, z2, z3, 0, 'Oq')
        if not city.LOD: [fr.b.quad([fr.P(u, z2 + 0.6, -0.35), fr.P(v, z2 + 0.6, -0.35), fr.P(v, z3, -0.35), fr.P(u, z3, -0.35)], 'Oq', (-fr.n[0], -fr.n[1], 0)) for u, v in ((0.3, 0.42), (1.40, 1.71), (2.69, 3.0), (3.98, 4.1))]
        # kengayib boruvchi karniz
        for (a0, v0), (a1, v1) in zip(((0, z3), (0.35, z3 + 0.5), (1.0, z3 + 1.1)), ((0.35, z3 + 0.5), (1.0, z3 + 1.1), (1.05, z3 + 1.35))):
            b.quad([fr.P(-a0, v0, a0), fr.P(fr.L + a0, v0, a0), fr.P(fr.L + a1, v1, a1), fr.P(-a1, v1, a1)], 'Oq', (*fr.n, -0.6 if a1 != 1.05 else 0))
    zt = z3 + 1.35; b.quad([(-3.25, -3.25, zt), (3.25, -3.25, zt), (3.25, 3.25, zt), (-3.25, 3.25, zt)], 'MarmarK', (0, 0, 1))
    b.cyl(0, 0, z2 + 1.4, z2 + 2.5, 0.75, 'Oltin2', 14, 0.45); b.cyl(0, 0, z2 + 2.5, z2 + 3.4, 0.05, 'Qora', 6)
    # qanot: uch ravoqli galereya
    x0, x1, f0, f1, zh = 3.2, 14.0, -2.6, 2.6, 6.2
    b.quad([(x0, f0, zh), (x1, f0, zh), (x1, f1, zh), (x0, f1, zh)], 'Tom', (0, 0, 1)); b.quad([(x0, f0, 0.05), (x1, f0, 0.05), (x1, f1, 0.05), (x0, f1, 0.05)], 'GranitK', (0, 0, 1))
    for f, n, p, q_ in ((f1, 1, (x0, f1), (x1, f1)), (f0, -1, (x1, f0), (x0, f0))):
        fr = Fr(b, p, q_); fr = fr if fr.n[1] * n > 0 else Fr(b, q_, p); L = fr.L; x = 0
        for i in range(3):
            a = 0.75 + i * 3.4; c = a + 2.5; fr.rect(x, a, 0, zh, 0, 'GishtT'); ravoq(fr, a, c, 0.0 if n > 0 else 0.9, 2.7, 4.3, 'GishtT', 'win' if n < 0 else None, 0.5, 0, 7, zh, 'Oq'); x = c
            if n > 0:
                fr.rect(a, c, 0, 3.0, -1.2, 'winlit', 1.0); fr.rect(a, c, 3.0, 4.6, -1.2, 'Marmar')
                if not city.LOD: [fr.box(a + j * 0.625 - 0.03, a + j * 0.625 + 0.03, 0, 3.0, -1.2, -1.14, 'EshikT', 'TB') for j in range(1, 4)]
            else: fr.rect(a, c, 0, 0.9, 0, 'GishtT')
        fr.rect(x, L, 0, zh, 0, 'GishtT'); fr.box(-0.0, L + 0.15, zh - 0.1, zh + 0.45, -0.2, 0.22, 'Oq', ''); fr.box(0, L, 5.0, 5.15, 0, 0.08, 'Oq', ''); fr.box(0, L, 0, 0.45, 0, 0.0, 'GranitK', 'LRTB') if False else None
    fr = Fr(b, (x1, f1), (x1, f0)); fr = fr if fr.n[0] > 0 else Fr(b, (x1, f0), (x1, f1)); fr.rect(0, fr.L, 0, zh, 0, 'GishtT'); fr.box(-0.1, fr.L + 0.1, zh - 0.1, zh + 0.45, -0.2, 0.22, 'Oq', '')
    return finish(b, 'kuranty')


def marmar_ustun(b, x, f, z0, z1, r=0.42, n=16):
    """naqshli kapitelli marmar ustun"""
    b.box(x - r * 1.7, x + r * 1.7, f - r * 1.7, f + r * 1.7, z0, z0 + 0.5, 'Marmar')
    if city.LOD: b.cyl(x, f, z0 + 0.5, z1, r, 'Marmar', 6, r * 0.85, False); return
    H = z1 - z0
    for (a, ra), (c, rc) in zip(((0.5, 1.45), (0.7, 1.45), (0.78, 1.15), (0.95, 1.2), (1.05, 1.0), (H - 1.0, 0.82), (H - 0.92, 1.0), (H - 0.8, 0.9), (H - 0.3, 1.5)), ((0.7, 1.45), (0.78, 1.15), (0.95, 1.2), (1.05, 1.0), (H - 1.0, 0.82), (H - 0.92, 1.0), (H - 0.8, 0.9), (H - 0.3, 1.5), (H, 1.55))): b.cyl(x, f, z0 + a, z0 + c, r * ra, 'Marmar', n, r * rc, False)


def laylak(at, yaw, s, pitch=0):
    """uchayotgan laylak (turna)"""
    P = [ell((0, 0, 0), (0.20, 0.52, 0.18)), q([(0, 0.40, 0.05), (0, 0.75, 0.28), (0, 1.05, 0.36), (0, 1.25, 0.34)], 0.12, 0.07), ell((0, 1.30, 0.35), (0.09, 0.13, 0.09)), q([(0, 1.38, 0.34), (0, 1.75, 0.27)], 0.05, 0.02),
         q([(0.06, -0.40, -0.02), (0.07, -1.35, -0.10)], 0.04, 0.03), q([(-0.06, -0.40, -0.02), (-0.07, -1.30, -0.14)], 0.04, 0.03), ell((0, -0.60, 0.0), (0.16, 0.22, 0.06))]
    for s_ in (-1, 1):
        P += [ell((s_ * 0.55, 0.05, 0.32), (0.52, 0.30, 0.07), (0, -s_ * 32, 0)), ell((s_ * 1.20, 0.02, 0.62), (0.52, 0.26, 0.06), (0, -s_ * 18, s_ * 8))]
        for i in range(5): P.append(q([(s_ * (1.15 + i * 0.12), -0.05, 0.62 + i * 0.03), (s_ * (1.45 + i * 0.13), -0.42 + i * 0.10, 0.70 + i * 0.05)], 0.055, 0.025))
    o = haykal(P, 'Kumush', 0.045, 1300, 160, s, (0, 0, 0))
    o.data.transform(Matrix.Translation((at[0], -at[1], at[2])) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(pitch), 4, 'X')); return o


ARKA_X = [5.2, 10.4, 15.6, 20.8, 26.0]


@model
def arka():
    """Ezgulik arkasi: 2 x 5 marmar ustun (x = ±5.2 ... ±26), o'rtasi baland, tepada kumush globus va laylaklar"""
    b = B(207)
    b.box(-27.5, 27.5, -1.6, 1.6, 0, 0.35, 'GranitK')
    for x in ARKA_X:
        for s in (-1, 1): marmar_ustun(b, s * x, 0, 0.35, 11.0 if x > 6 else 13.0)
    for s in (-1, 1):                                          # yon to'sinlar
        x0, x1 = sorted((s * 6.0, s * 27.2)); b.box(x0, x1, -0.85, 0.85, 11.0, 11.9, 'Marmar', ''); b.box(x0 - 0.15, x1 + 0.15, -1.1, 1.1, 11.9, 12.2, 'Oq', ''); b.box(x0, x1, -0.95, 0.95, 12.2, 12.45, 'Marmar', '')
        if not city.LOD:
            for i in range(38): u = x0 + 0.3 + i * 0.55; b.box(u, u + 0.3, 0.85, 0.93, 11.2, 11.7, 'MarmarK', 'K') if u < x1 - 0.4 else None; b.box(u, u + 0.3, -0.93, -0.85, 11.2, 11.7, 'MarmarK', 'F') if u < x1 - 0.4 else None
    b.box(-6.6, 6.6, -1.05, 1.05, 13.0, 14.3, 'Marmar', ''); b.box(-6.9, 6.9, -1.35, 1.35, 14.3, 14.65, 'Oq', ''); b.box(-6.2, 6.2, -1.0, 1.0, 14.65, 14.95, 'Marmar', '')
    for s in (-1, 1):                                          # burchak panjaralari
        for f in (-0.55, 0.55):
            P = [(s * 4.7, 13.0), (s * 4.7, 11.2), (s * 3.9, 12.0), (s * 2.6, 12.7), (s * 2.2, 13.0)]
            b.quad([(x, f, z) for x, z in P], 'Panjara2', (0, 1 if f > 0 else -1, 0)); b.quad([(x, f * 0.98, z) for x, z in P], 'Panjara2', (0, -1 if f > 0 else 1, 0))
        if not city.LOD:
            for f in (-1.08, 1.08):
                g = Fr(b, (-6.6, f), (6.6, f)); g = g if g.n[1] * f > 0 else Fr(b, (6.6, f), (-6.6, f))
                for i in range(11): yulduz(g, 0.9 + i * 1.14, 13.65, 0.42, -0.02, 'Oltin2', 'Marmar', 'Oltin2') if s > 0 else None
    b.cyl(0, 0, 14.95, 15.5, 0.8, 'Marmar', 12, 0.5)
    ex = []
    lod = city.LOD; bpy.ops.mesh.primitive_uv_sphere_add(segments=10 if lod else 28, ring_count=6 if lod else 16, radius=0.95, location=(0, 0, 16.3)); g = bpy.context.active_object; g.data.materials.append(M('Kumush')); bpy.ops.object.shade_smooth(); ex.append(g)
    ex += [q([(0, 0, 17.1), (0.3, 0.1, 18.4), (0.1, 0, 19.6)], 0.09, 0.05)]; ex[-1].data.materials.clear(); ex[-1].data.materials.append(M('Kumush'))
    ex += [laylak((-1.2, 0.5, 18.2), 60, 1.15, 12), laylak((1.35, -0.3, 19.0), -50, 1.2, 14), laylak((-0.1, 0.0, 20.4), 15, 1.25, 20)]
    if not lod: ex.append(laylak((0.5, 0.6, 17.6), -120, 1.0, 5))
    for o in ex: activate(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return finish(b, 'arka', ex)


UZ = [(56.0, 45.0), (58.5, 45.5), (61.0, 44.3), (62.0, 43.5), (64.9, 43.7), (66.1, 42.9), (66.5, 41.9), (68.0, 41.1), (69.2, 41.3), (70.6, 42.2), (71.2, 41.7), (72.8, 41.1), (71.8, 40.3), (70.5, 40.9), (69.3, 40.7), (68.6, 40.1), (68.4, 38.2), (67.8, 37.2), (66.6, 37.4), (66.5, 38.0), (64.2, 39.0), (62.4, 40.1), (61.9, 41.1), (60.1, 41.4), (58.6, 42.7), (57.0, 41.3), (56.0, 41.3)]


@model
def monument():
    """Mustaqillik va Ezgulik monumenti: granit stela, oltin globus, ona va bola; oldi +f"""
    b = B(209)
    for i in range(4): k = 5.6 - i * 0.65; b.box(-k, k, -k, k, i * 0.22, (i + 1) * 0.22, 'GranitK')
    b.box(-2.6, 2.6, -2.3, 2.9, 0.88, 1.9, 'GranitQ'); b.box(-2.75, 2.75, -2.45, 3.05, 1.9, 2.1, 'GranitT', '')
    h0, h1, z0, z1 = 1.75, 1.35, 2.1, 12.4
    for a, c, n in (((-1, 1), (1, 1), (0, 1, 0)), ((1, -1), (-1, -1), (0, -1, 0)), ((1, 1), (1, -1), (1, 0, 0)), ((-1, -1), (-1, 1), (-1, 0, 0))):
        b.quad([(a[0] * h0, a[1] * h0 * 0.8, z0), (c[0] * h0, c[1] * h0 * 0.8, z0), (c[0] * h1, c[1] * h1 * 0.8, z1), (a[0] * h1, a[1] * h1 * 0.8, z1)], 'GranitQ', n)
    b.box(-1.55, 1.55, -1.25, 1.25, z1, z1 + 0.35, 'GranitT', ''); b.cyl(0, 0, z1 + 0.35, z1 + 1.3, 1.0, 'Marmar', 16, 0.6)
    cz = z1 + 3.5; R0 = 2.55; ex = []; lod = city.LOD
    # gerb medalyoni
    n = 10 if lod else 28
    for r, m, w in ((0.72, 'Oltin2', 1.24), (0.55, 'Oq', 1.27), (0.36, 'Feruza', 1.30)) if not lod else ((0.72, 'Oltin2', 1.4),): b.quad([(r * math.cos(2 * math.pi * i / n), w, 10.4 + r * math.sin(2 * math.pi * i / n)) for i in range(n)], m, (0, 1, 0))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12 if lod else 36, ring_count=8 if lod else 20, radius=R0, location=(0, 0, cz)); g = bpy.context.active_object; bpy.ops.object.transform_apply(location=True); g.data.materials.append(M('Oltin2')); bpy.ops.object.shade_smooth(); ex.append(g)
    def S(lon, lat, r): lo, la = math.radians(lon), math.radians(lat); return (-r * math.cos(la) * math.sin(lo) * -1, r * math.cos(la) * math.cos(lo), cz + r * math.sin(la))
    if not lod:
        for la in (-60, -30, 0, 30, 60): ex.append(tube('p', [S(a, la, R0 + 0.02) for a in range(0, 361, 12)], 0.035, M('Bronza'), 4))
        for lo in range(0, 180, 30): ex.append(tube('m', [S(lo, a, R0 + 0.02) for a in range(-90, 271, 12)], 0.035, M('Bronza'), 4))
    # O'zbekiston xaritasi (old tomonda, bo'rtma)
    cx, cy = 64.3, 41.4; T = lambda x, y: S((x - cx) * 6.6, (y - cy) * 8.0 + 4, R0 + 0.09)
    def ichida(x, y):
        k = False
        for (xa, ya), (xb, yb) in zip(UZ, UZ[1:] + UZ[:1]):
            if (ya > y) != (yb > y) and x < (xb - xa) * (y - ya) / (yb - ya) + xa: k = not k
        return k
    dx, dy = (1.2, 0.9) if lod else (0.4, 0.3)
    for i in range(int(18 / dx)):
        for j in range(int(10 / dy)):
            x, y = 55.6 + i * dx, 36.8 + j * dy
            if ichida(x + dx / 2, y + dy / 2): b.quad([T(x, y), T(x + dx, y), T(x + dx, y + dy), T(x, y + dy)], 'Marmar', (0, 1, 0))
    if not lod: ex.append(tube('chegara', [T(x, y) for x, y in UZ + UZ[:1]], 0.04, M('GranitQ'), 4))
    # ona va bola (o'tirgan)
    P = [ell((0, -0.05, 0.42), (0.52, 0.42, 0.45)), ell((0, 0.32, 0.80), (0.46, 0.58, 0.24)), q([(-0.62, -0.30, 0.30), (0.62, -0.30, 0.30)], 0.30, 0.30), q([(-0.28, 0.75, 0.80), (-0.30, 0.90, 0.40), (-0.30, 0.92, 0.0)], 0.30, 0.26), q([(0.28, 0.75, 0.80), (0.30, 0.90, 0.40), (0.30, 0.92, 0.0)], 0.30, 0.26),
         q([(0, -0.05, 0.8), (0, -0.02, 1.35), (0, 0.02, 1.80)], 0.42, 0.30), ell((0, 0.02, 1.72), (0.46, 0.27, 0.22)), q([(0, 0.02, 1.85), (0, 0.06, 2.08)], 0.12, 0.11), ell((0, 0.09, 2.24), (0.17, 0.20, 0.23)), ell((0, 0.01, 2.27), (0.205, 0.215, 0.25)), ell((0, -0.14, 1.95), (0.27, 0.14, 0.40)), ell((0, 0.27, 2.22), (0.035, 0.05, 0.06)), q([(-0.22, 0.02, 2.05), (-0.34, 0.10, 1.70), (-0.30, 0.16, 1.35)], 0.09, 0.07),
         q([(0.42, 0.02, 1.72), (0.55, 0.32, 1.32), (0.18, 0.62, 1.15)], 0.15, 0.10), q([(-0.42, 0.02, 1.72), (-0.56, 0.30, 1.30), (-0.12, 0.58, 1.22)], 0.15, 0.10),
         ell((0.04, 0.52, 1.28), (0.34, 0.20, 0.18), (0, 12, 0)), ell((-0.30, 0.50, 1.46), (0.14, 0.15, 0.15))]
    ex.append(haykal(P, 'Bronza', 0.035, 4200, 420, 1.35, (0, 1.75, 2.1)))
    return finish(b, 'monument', ex)


def guldasta(b, x, f, z):
    """tom burchagidagi kichik minoracha"""
    if city.LOD: b.box(x - 0.4, x + 0.4, f - 0.4, f + 0.4, z, z + 2.3, 'Oq'); return
    b.cyl(x, f, z, z + 0.5, 0.62, 'Oq', 8); 
    for i in range(8): a = math.pi / 4 * i + 0.39; b.cyl(x + 0.42 * math.cos(a), f + 0.42 * math.sin(a), z + 0.5, z + 1.7, 0.07, 'Oq', 6, 0.07, False)
    b.cyl(x, f, z + 0.5, z + 1.7, 0.26, 'Marmar', 8); b.cyl(x, f, z + 1.7, z + 1.95, 0.62, 'Oq', 8, 0.66); b.cyl(x, f, z + 1.95, z + 2.4, 0.5, 'Oltin2', 8, 0.12); b.cyl(x, f, z + 2.4, z + 2.9, 0.04, 'Oltin2', 6)


@model
def teatr():
    """Navoiy teatri 34 x 29: uch ravoqli marmar peshtoq (+f), g'isht zal, yon ayvonlar"""
    b = B(211); R = b.R
    # supa va zinapoya
    for i in range(5): b.box(-17.5 - (4 - i) * 0.35, 17.5 + (4 - i) * 0.35, 4.0, 16.2 + (4 - i) * 0.40, i * 0.16, (i + 1) * 0.16, 'Zina')
    z0 = 0.8
    def wall(x0, x1, f0, f1, za, zb, m='GishtT', keys='FKRL', chok=True):
        cx, cf = (x0 + x1) / 2, (f0 + f1) / 2; out = {}
        for k, v in frames(b, (x1 - x0) / 2, (f1 - f0) / 2).items():
            fr = Fr(b, (v.o[0] + cx, v.o[1] + cf), (v.o[0] + cx + v.u[0] * v.L, v.o[1] + cf + v.u[1] * v.L)); out[k] = fr
            if k in keys:
                fr.rect(0, fr.L, za, zb, 0, m)
                if chok and not city.LOD:
                    for i in range(1, int((zb - za) / 0.5)): fr.rect(0, fr.L, za + i * 0.5, za + i * 0.5 + 0.025, 0.012, 'GishtT2')
        return out
    def karniz(F, L_, z, keys='FKRL'):
        for k in keys:
            fr = F[k]; fr.box(-0.1, fr.L + 0.1, z - 0.9, z - 0.6, 0, 0.14, 'Oq', ''); fr.box(-0.3, fr.L + 0.3, z - 0.3, z, 0, 0.38, 'Oq', ''); fr.box(-0.1, fr.L + 0.1, z, z + 0.55, -0.3, 0.10, 'Oq', '')
            if not city.LOD: n = int(fr.L / 0.55); [fr.box((i + 0.5) * fr.L / n - 0.12, (i + 0.5) * fr.L / n + 0.12, z - 0.6, z - 0.3, 0, 0.26, 'Oq', 'T') for i in range(n)]
    tomi = lambda x0, x1, f0, f1, z: b.quad([(x0, f0, z), (x1, f0, z), (x1, f1, z), (x0, f1, z)], 'Tom', (0, 0, 1))
    # asosiy zal va sahna qutisi
    F = wall(-13.5, 13.5, -13, 8.6, 0, 14.6, keys='KRLF'); karniz(F, 0, 14.6); tomi(-13.3, 13.3, -12.8, 8.4, 14.75)
    G = wall(-9, 9, -12.5, -3.5, 14.6, 19.2, chok=False); karniz(G, 0, 19.2); tomi(-8.8, 8.8, -12.3, -3.7, 19.35)
    for k in 'RL':                                             # uch qo'sh deraza va balkon
        fr = F[k]
        for u in (4.2, 8.4, 17.8):
            fr.box(u - 1.5, u + 1.5, 9.2, 12.9, 0, 0.12, 'Oq', '')
            for d in (-0.9, 0, 0.9): ravoq(fr, u + d - 0.36, u + d + 0.36, 9.7, 11.7, 12.3, 'Oq', 'winlit' if R.random() < 0.5 else 'win', 0.0, 0.13 if not city.LOD else 0.3, 5, 12.4)
            fr.box(u - 1.7, u + 1.7, 9.0, 9.25, 0, 0.75, 'Oq', '')
    # peshtoq: old devor 3 ravoq, yonlarda bittadan
    px, p0, p1, H = 15.4, 8.6, 15.0, 12.6
    fr = Fr(b, (-px, p1), (px, p1)); fr = fr if fr.n[1] > 0 else Fr(b, (px, p1), (-px, p1)); L = fr.L; aw = 5.4; ar = [(L / 2 + s * 9.2 - aw / 2, L / 2 + s * 9.2 + aw / 2) for s in (-1, 0, 1)]; x = 0
    for a, c in ar:
        fr.rect(x, a, z0, H, 0, 'Marmar'); ravoq(fr, a, c, z0, 7.0, 10.0, 'GishtT', None, 1.1, 0, 10, H, 'Oq'); x = c
        fr.box(a - 0.5, a, 6.6, 7.1, 0, 0.22, 'Oq', ''); fr.box(c, c + 0.5, 6.6, 7.1, 0, 0.22, 'Oq', '')
    fr.rect(x, L, z0, H, 0, 'Marmar')
    for i, u in enumerate((ar[0][1], ar[1][1])):               # ravoqlar orasidagi qo'shaloq ustunlar
        m = u + (9.2 - aw) / 2
        for d in (-0.62, 0.62):
            p = fr.P(m + d, 0, 0.45); marmar_ustun(b, p[0], p[1], z0, 11.0, 0.36, 12)
        fr.box(m - 1.2, m + 1.2, 11.0, 11.5, 0, 0.95, 'Oq', '')
    for u in (0.0, L):                                         # burchak ustunlari: naqshli panel
        m = u + (1.55 if u == 0 else -1.55); fr.box(m - 1.35, m + 1.35, z0, 1.9, 0, 0.35, 'Marmar', ''); fr.box(m - 1.1, m + 1.1, 2.3, 10.6, 0, 0.16, 'Oq', ''); fr.rect(m - 0.8, m + 0.8, 2.6, 10.3, 0.17 if not city.LOD else 0.3, 'MarmarK')
        if not city.LOD:
            for i in range(6): yulduz(fr, m, 3.4 + i * 1.22, 0.52, 0.17, 'Oq', 'Oltin2', 'Oq')
    for sx in (-1, 1):
        g = Fr(b, (sx * px, p0), (sx * px, p1)); g = g if g.n[0] * sx > 0 else Fr(b, (sx * px, p1), (sx * px, p0)); LL = g.L; m = LL / 2
        g.rect(0, m - 1.9, z0, H, 0, 'Marmar'); ravoq(g, m - 1.9, m + 1.9, z0, 7.0, 9.4, 'GishtT', None, 1.0, 0, 8, H, 'Oq'); g.rect(m + 1.9, LL, z0, H, 0, 'Marmar')
        g.box(-0.1, LL + 0.4, H - 0.9, H - 0.6, 0, 0.14, 'Oq', ''); g.box(0, LL + 0.3, H - 0.3, H, 0, 0.38, 'Oq', ''); g.box(0, LL + 0.1, H, H + 0.7, -0.3, 0.1, 'Oq', '')
    fr.box(-0.1, L + 0.1, H - 0.9, H - 0.6, 0, 0.14, 'Oq', ''); fr.box(-0.3, L + 0.3, H - 0.3, H, 0, 0.38, 'Oq', ''); fr.box(-0.1, L + 0.1, H, H + 0.7, -0.3, 0.1, 'Oq', '')
    if not city.LOD: [fr.box((i + 0.5) * L / 56 - 0.12, (i + 0.5) * L / 56 + 0.12, H - 0.6, H - 0.3, 0, 0.26, 'Oq', 'T') for i in range(56)]
    tomi(-px + 0.2, px - 0.2, p0, p1 - 0.2, H + 0.1); b.quad([(-px, p0, 10.9), (px, p0, 10.9), (px, p1, 10.9), (-px, p1, 10.9)], 'Oq', (0, 0, -1))
    for x in (-14.6, -4.6, 4.6, 14.6): guldasta(b, x, p1 - 0.7, H + 0.7)
    # peshtoq ichidagi devor: eshiklar va qandillar
    g = F['F']; c0 = g.L / 2
    for s in (-1, 0, 1):
        u = c0 + s * 9.2; g.box(u - 1.8, u + 1.8, z0, 5.4, 0, 0.12, 'Oq', 'B'); g.rect(u - 1.5, u + 1.5, z0, 4.9, 0.13 if not city.LOD else 0.3, 'EshikT')
        if not city.LOD: g.rect(u - 0.03, u + 0.03, z0, 4.9, 0.14, 'Qora'); [g.rect(u + d - 0.45, u + d + 0.45, 2.6, 4.5, 0.14, 'winlit') for d in (-0.75, 0.75)]; [g.rect(u + d - 0.45, u + d + 0.45, 1.1, 2.3, 0.14, 'Oymakor2') for d in (-0.75, 0.75)]
        x = s * 9.2; b.cyl(x, 12.0, 7.6, 7.9, 0.5, 'Oltin2', 10, 0.9); b.cyl(x, 12.0, 7.9, 8.1, 0.85, 'lamp', 10, 0.85); b.cyl(x, 12.0, 8.1, 10.9, 0.04, 'Qora', 4)
    # yon ayvonlar (ustunli ravoqlar)
    for sx in (-1, 1):
        X = sx * 17.0; g = Fr(b, (X, -12), (X, 6)); g = g if g.n[0] * sx > 0 else Fr(b, (X, 6), (X, -12)); n = 6; w = g.L / n
        for i in range(n): ravoq(g, i * w + 0.35, (i + 1) * w - 0.35, 0.0, 4.2, 5.7, 'GishtT', None, 0.5, 0, 7, 7.2, 'Oq'); g.box(i * w - 0.35, i * w + 0.35, 0, 7.2, -0.5, 0, 'Marmar', 'TB')
        g.box(g.L - 0.35, g.L, 0, 7.2, -0.5, 0, 'Marmar', 'TB'); g.box(-0.2, g.L + 0.2, 7.2, 7.7, -0.3, 0.3, 'Oq', '')
        xa, xb = sorted((sx * 13.5, X)); b.quad([(xa, -12, 7.3), (xb, -12, 7.3), (xb, 6, 7.3), (xa, 6, 7.3)], 'Cherepitsa', (0, 0, 1)); b.quad([(xa, -12, 7.1), (xb, -12, 7.1), (xb, 6, 7.1), (xa, 6, 7.1)], 'Oq', (0, 0, -1)); b.box(xa, xb, -12, 6, 0, 0.3, 'GranitK')
        for f in (-12, 6): b.quad([(xa, f, 0), (xb, f, 0), (xb, f, 7.2), (xa, f, 7.2)], 'GishtT', (0, 1 if f > 0 else -1, 0))
        h = F['R' if sx > 0 else 'L']
        for i in range(5): u = (4.5 + i * 3.0) if sx > 0 else (h.L - 4.5 - i * 3.0); h.rect(u - 0.8, u + 0.8, 0.9, 4.6, 0.03 if not city.LOD else 0.2, 'winlit' if i % 2 else 'win')
    return finish(b, 'teatr')


@model
def teleminora():
    """Toshkent teleminorasi (o'yinda 170 m): uch qiya tayanch, panjarali tana, ikki naqshli halqa, antenna"""
    b = B(213); n = 6 if city.LOD else 12; ex = []
    b.cyl(0, 0, 0, 0.10, 20, 'GranitK', 18 if city.LOD else 40); b.cyl(0, 0, 0.1, 5.2, 7.2, 'win', 9 if city.LOD else 18); b.cyl(0, 0, 5.2, 6.0, 8.2, 'Marmar', 9 if city.LOD else 18)
    for i in range(3):                                         # tayanchlar
        a = math.radians(90 + 120 * i); c, s = math.cos(a), math.sin(a)
        b.cyl(15.5 * c, 15.5 * s, 0.1, 1.6, 2.6, 'Marmar', 10)
        P = [(15.5, 1.4, 1.75), (11.6, 14, 1.65), (7.6, 28, 1.6), (4.4, 41, 1.7)]
        for (r0, z0, k0), (r1, z1, k1) in zip(P, P[1:]):
            for j in range(n if not city.LOD else 5):
                m = n if not city.LOD else 5; t0, t1 = 2 * math.pi * j / m, 2 * math.pi * (j + 1) / m
                f = lambda r, z, k, t: (r * c + k * math.cos(t), r * s + k * math.sin(t), z)
                b.quad([f(r0, z0, k0, t0), f(r0, z0, k0, t1), f(r1, z1, k1, t1), f(r1, z1, k1, t0)], 'Minor', (math.cos((t0 + t1) / 2), math.sin((t0 + t1) / 2), 0.2))
    b.cyl(0, 0, 0.6, 38, 2.4, 'Minor', n, 2.6, False)
    # tugun va birinchi halqa
    b.cyl(0, 0, 37, 43, 4.6, 'Minor', n, 5.4, False); b.quad([(4.6 * math.cos(2 * math.pi * i / n), 4.6 * math.sin(2 * math.pi * i / n), 37) for i in range(n)], 'Minor2', (0, 0, -1)); b.cyl(0, 0, 43, 46, 5.4, 'Minor', n, 7.4, False)
    def halqa(z0, z1, r, m=18):
        m = 9 if city.LOD else m
        b.cyl(0, 0, z0, z0 + 0.6, r + 0.25, 'Oq', m, None, False); b.cyl(0, 0, z0 + 0.6, z1 - 0.6, r, 'Minor3', m, None, False); b.cyl(0, 0, z1 - 0.6, z1, r + 0.25, 'Oq', m)
        if city.LOD: b.cyl(0, 0, (z0 + z1) / 2 - 0.5, (z0 + z1) / 2 + 0.5, r + 0.2, 'winlit', m, None, False); return
        for i in range(m):
            t0, t1 = 2 * math.pi * i / m, 2 * math.pi * (i + 1) / m; fr = Fr(b, (r * math.cos(t0), r * math.sin(t0)), (r * math.cos(t1), r * math.sin(t1))); mid = (math.cos((t0 + t1) / 2), math.sin((t0 + t1) / 2))
            if fr.n[0] * mid[0] + fr.n[1] * mid[1] < 0: fr = Fr(b, (r * math.cos(t1), r * math.sin(t1)), (r * math.cos(t0), r * math.sin(t0)))
            L, a, c = fr.L, z0 + 0.6, z1 - 0.6; h = (c - a) / 3
            for j in range(3):                                 # romb panjara
                v = a + j * h; fr.bar(0, v, L, v + h, 0.16, 0, 0.12, 'Oq'); fr.bar(0, v + h, L, v, 0.16, 0, 0.12, 'Oq')
            fr.rect(0.1, L - 0.1, a + h * 1.05, a + h * 1.95, 0.03, 'winlit' if i % 2 else 'win')
    halqa(46, 54, 7.2)
    b.cyl(0, 0, 54, 56, 5.6, 'Oq', n, 4.2)
    # panjarali tana
    z0, z1, r0, r1 = 56, 104, 3.9, 3.1; b.cyl(0, 0, z0, z1, r0 * 0.72, 'Minor2', n, r1 * 0.72, False); m = 6
    lev = 4 if city.LOD else 16
    for i in range(m):
        a = 2 * math.pi * i / m; a2 = 2 * math.pi * (i + 1) / m
        ex.append(tube('tik', [(r0 * math.cos(a), r0 * math.sin(a), z0), (r1 * math.cos(a), r1 * math.sin(a), z1)], 0.26, M('Oq'), 5, 0.22))
        for j in range(lev) if not city.LOD else []:
            t, u = j / lev, (j + 1) / lev; p = lambda ang, t_: (((r0 + (r1 - r0) * t_) * math.cos(ang)), ((r0 + (r1 - r0) * t_) * math.sin(ang)), z0 + (z1 - z0) * t_)
            ex.append(tube('q', [p(a, t), p(a2, u)], 0.10, M('Oq'), 4)); ex.append(tube('q', [p(a2, t), p(a, u)], 0.10, M('Oq'), 4)); ex.append(tube('h', [p(a, u), p(a2, u)], 0.12, M('Oq'), 4))
    if not city.LOD: [b.cyl(0, 0, z, z + 0.35, 4.6, 'Oq', 12) for z in (68, 80, 92)]
    b.cyl(0, 0, 103, 106, 3.4, 'Minor', n, 5.0, False); halqa(106, 113, 4.9, 14); b.cyl(0, 0, 113, 115, 3.6, 'Oq', n, 2.4)
    # antenna: oq-qizil bo'g'inlar
    zz = 115; r = 1.35
    for i, (h, m_) in enumerate(((12, 'Oq'), (10, 'QizilA'), (10, 'Oq'), (8, 'QizilA'), (8, 'Oq'), (7, 'QizilA'))):
        b.cyl(0, 0, zz, zz + h, r, m_, 8, r * 0.86, i == 5); b.cyl(0, 0, zz + h - 0.3, zz + h, r * 1.35, 'Minor2', 8) if not city.LOD else None; zz += h; r *= 0.72
    b.cyl(0, 0, zz, zz + 0.8, 0.35, 'lamp', 6)
    return finish(b, 'teleminora', ex)


@model
def favvora():
    """dumaloq favvora (r 6.5): granit hovuz, yulduz tagkursi, suv otilishlari"""
    b = B(215); n = 14 if city.LOD else 40
    def ring(r0, r1, z0, z1, m):
        for i in range(n):
            a, c = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n; mid = ((math.cos(a) + math.cos(c)), (math.sin(a) + math.sin(c)))
            P = lambda r, t, z: (r * math.cos(t), r * math.sin(t), z)
            b.quad([P(r1, a, z0), P(r1, c, z0), P(r1, c, z1), P(r1, a, z1)], m, (*mid, 0)); b.quad([P(r0, a, z0), P(r0, c, z0), P(r0, c, z1), P(r0, a, z1)], m, (-mid[0], -mid[1], 0)); b.quad([P(r0, a, z1), P(r0, c, z1), P(r1, c, z1), P(r1, a, z1)], m, (0, 0, 1))
    ring(5.7, 6.3, 0, 0.75, 'GranitQ'); ring(5.6, 6.5, 0.75, 0.92, 'GranitK'); b.cyl(0, 0, 0, 0.55, 5.75, 'Suv', n)
    for a0 in (0, 45): b.quad([(2.2 * math.cos(math.radians(a0 + 90 * i)), 2.2 * math.sin(math.radians(a0 + 90 * i)), 0.62 + a0 / 1500) for i in range(4)], 'GranitQ', (0, 0, 1))
    b.cyl(0, 0, 0.5, 1.5, 0.45, 'Marmar', 12, 0.35); b.cyl(0, 0, 1.5, 1.85, 0.4, 'Marmar', 20, 1.5); b.cyl(0, 0, 1.85, 1.9, 1.4, 'Suv', 20); b.cyl(0, 0, 1.9, 2.6, 0.25, 'Marmar', 10, 0.2)
    ex = []; k = 6 if city.LOD else 16
    def jet(p0, d, h, r): return tube('suv', [(p0[0] + d[0] * t, p0[1] + d[1] * t, p0[2] + h * 4 * t * (1 - t) - (p0[2] - 0.55) * t * t) for t in [i / 8 for i in range(9)]], r, city.mat('glass', C['glass']), 5, r * 2.2)
    for i in range(k): a = 2 * math.pi * i / k; ex.append(jet((5.2 * math.cos(a), 5.2 * math.sin(a), 0.6), (-3.2 * math.cos(a), -3.2 * math.sin(a)), 1.9, 0.035))
    for i in range(k // 2): a = 2 * math.pi * (i + 0.5) / (k // 2); ex.append(jet((0.1 * math.cos(a), 0.1 * math.sin(a), 2.6), (2.6 * math.cos(a), 2.6 * math.sin(a)), 1.5, 0.045))
    ex.append(tube('suv', [(0, 0, 2.6), (0, 0, 3.6), (0, 0, 4.4)], 0.10, city.mat('glass', C['glass']), 6, 0.03))
    return finish(b, 'favvora', ex)


if __name__ == '__main__':
    city.run(MODELS)
