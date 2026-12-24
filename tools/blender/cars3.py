# Mashina generatori v3 — Audi fayllari darajasidagi detallashtirish, bosqichma-bosqich.
# Ishlatish:
#   blender -b --factory-startup --python tools/blender/cars3.py -- <id> <chiqish_papka> [--res 1.0] [--paint #hex]
#   <id> — car_profiles.PROFILES kaliti (nexia3, cobalt, ...)
# Natija (chiqish_papka/<id>/):
#   st1_qutilar.png, st2_shakl.png, st3_materiallar.png, st4_detallar.png, st5_old.png, st5_orqa.png
#   <id>_master.glb — o'zbekcha nomlar (Kuzov, Gildirak_old_chap, Tormoz_..., Boyoq/Oyna/Fara_chirogi...),
#   o'yinga: tools/blender/import_named.py -- <id>_master.glb art/<id>.glb
#
# Bosqichlar: 1 qutilar (proportsiya) · 2 shakl (subdivision kuzov, loy) · 3 materiallar · 4 detallar · 5 yakuniy
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from car_profiles import PROFILES
import bpy, bmesh
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
CID = argv[0]
OUTD = os.path.join(os.path.abspath(argv[1]), CID)   # Blender nisbiy yo'lni boshqa joydan hisoblaydi
RES = float(argv[argv.index('--res') + 1]) if '--res' in argv else 1.0
C = dict(PROFILES[CID])
GAME = '--game' in argv               # o'yin uchun yengil variant: rendersiz, mayda to'rlar soddalashgan
if '--paint' in argv:
    C['paint'] = argv[argv.index('--paint') + 1]
os.makedirs(OUTD, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


# ======================= YORDAMCHILAR =======================
def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def mat(name, color, rough=0.5, metal=0.0, emit=0.0, coat=0.0, trans=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(color), 1)
        b.inputs['Emission Strength'].default_value = emit
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.03
    if trans:
        b.inputs['Transmission Weight'].default_value = trans
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    return m


M = {
    'Boyoq': mat('Boyoq', C['paint'], 0.25, 0.35, coat=1.0),
    'Oyna': mat('Oyna', '#1b222b', 0.04, 0.2),
    'Tirqish': mat('Tirqish', '#08090a', 0.8),
    'Qora_plastik': mat('Qora_plastik', '#1e2023', 0.65),
    'Qora_yaltiroq': mat('Qora_yaltiroq', '#0d0e10', 0.12),
    'Xrom': mat('Xrom', '#d9dde2', 0.08, 1.0),
    'Alyuminiy': mat('Alyuminiy', '#b9bec4', 0.3, 0.9),
    'Toq_xrom': mat('Toq_xrom', '#6a7076', 0.22, 0.9),
    'Oltin': mat('Oltin', '#f0b429', 0.3, 0.6),
    'Fara_oynasi': mat('Fara_oynasi', '#e8eef5', 0.02, 0.0, alpha=0.12),
    'Fara_ichi': mat('Fara_ichi', '#c9ced6', 0.15, 1.0),
    'Fara_chirogi': mat('Fara_chirogi', '#f4f2ea', 0.1, emit=0.9),
    'Kunduzgi_chiroq': mat('Kunduzgi_chiroq', '#f2f7ff', 0.2, emit=6.0),
    'Burilish_chirogi': mat('Burilish_chirogi', '#ff9a1f', 0.3, emit=1.5),
    'Orqa_chiroq': mat('Orqa_chiroq', '#c01414', 0.25, emit=0.6),
    'Orqa_chiroq_oynasi': mat('Orqa_chiroq_oynasi', '#5a0b0b', 0.06),
    'Orqa_linza': mat('Orqa_linza', '#a80f12', 0.03, alpha=0.45),
    'Orqa_oq': mat('Orqa_oq', '#f4f4f4', 0.2, emit=0.6),
    'Raqam_foni': mat('Raqam_foni', '#f6f6f2', 0.5),
    'Raqam_harf': mat('Raqam_harf', '#111111', 0.5),
    'Bayroq_kok': mat('Bayroq_kok', '#1eb5e6', 0.5), 'Bayroq_yashil': mat('Bayroq_yashil', '#1eb53a', 0.5),
    'Disk': mat('Disk', '#c9ced4', 0.22, 1.0),
    'Disk_qora': mat('Disk_qora', '#2a2d31', 0.4, 0.7),
    'Rezina': mat('Rezina', '#191a1c', 0.85),
    'Tormoz_disk': mat('Tormoz_disk', '#7e8389', 0.35, 0.9),
    'Kaliper': mat('Kaliper', C.get('caliper', '#4a4e54'), 0.35, 0.3),
    'Kok_chiroq': mat('Kok_chiroq', '#1d4ed8', 0.2, emit=1.0),
    'Kumush': mat('Kumush', '#8f9296', 0.35, 0.6), 'Olov': mat('Olov', '#e0642a', 0.4), 'Kok': mat('Kok', '#1f8fc4', 0.4), 'Qizil': mat('Qizil', '#c8102e', 0.4),
    'Clay': mat('Clay', '#d7d4cf', 0.7),
}


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def sstep(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def link(o):
    sc.collection.objects.link(o)
    return o


def activate(o):
    for x in list(bpy.context.selected_objects):
        x.select_set(False)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)


def apply_mods(o):
    activate(o)
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)


def setm(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    return o


def mesh_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def join(objs, name):
    objs = [o for o in objs if o]
    bpy.context.view_layer.update()
    activate(objs[0])
    for o in objs[1:]:
        o.select_set(True)
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    o.data.name = name
    return o


def smooth(o, deg=35):
    activate(o)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))


def chaikin(pts, it=2, closed=True):
    for _ in range(it):
        out = []
        n = len(pts)
        rng = range(n) if closed else range(n - 1)
        for i in rng:
            a, b = pts[i], pts[(i + 1) % n]
            out.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            out.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        pts = out
    return pts


def inset(pts, k):
    cx = sum(p[0] for p in pts) / len(pts)
    cz = sum(p[1] for p in pts) / len(pts)
    return [(cx + (p[0] - cx) * k, cz + (p[1] - cz) * k) for p in pts]


def mirror(pts):
    return [(-x, z) for x, z in reversed(pts)]


def inside(pt, poly):
    x, y = pt
    c = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            c = not c
        j = i
    return c

# ======================= EGRI CHIZIQLAR VA KONTURLAR =======================
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt


def curve(pts):
    """monoton kubik interpolyatsiya (Fritsch-Carlson)"""
    p = sorted(pts)
    X = [a for a, b in p]; Y = [b for a, b in p]; n = len(p)
    if n == 1:
        return lambda x: Y[0]
    d = [(Y[i + 1] - Y[i]) / (X[i + 1] - X[i]) for i in range(n - 1)]
    m = [d[0]] + [0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, n - 1)] + [d[-1]]

    def fn(x):
        if x <= X[0]: return Y[0]
        if x >= X[-1]: return Y[-1]
        i = max(k for k in range(n - 1) if X[k] <= x)
        h = X[i + 1] - X[i]; t = (x - X[i]) / h
        return ((2 * t ** 3 - 3 * t * t + 1) * Y[i] + (t ** 3 - 2 * t * t + t) * h * m[i]
                + (-2 * t ** 3 + 3 * t * t) * Y[i + 1] + (t ** 3 - t * t) * h * m[i + 1])
    return fn


def rnd(pts, r=0.03, n=5):
    n = 2 if GAME else n
    """burchaklarni r radius bilan yumaloqlash"""
    out = []; N = len(pts)
    for i in range(N):
        p = Vector(pts[i]); a = Vector(pts[i - 1]) - p; b = Vector(pts[(i + 1) % N]) - p
        c = min(r, a.length * 0.45, b.length * 0.45)
        A = p + a.normalized() * c; B = p + b.normalized() * c
        for k in range(n + 1):
            t = k / n
            q = A * (1 - t) ** 2 + p * 2 * t * (1 - t) + B * t * t
            out.append((q.x, q.y))
    return out


def grow(pts, d):
    """konturni d metrga kengaytirish (manfiy — toraytirish)"""
    N = len(pts)
    ar = sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(N))
    s = 1 if ar > 0 else -1
    out = []
    for i in range(N):
        a = Vector(pts[i - 1]); p = Vector(pts[i]); b = Vector(pts[(i + 1) % N])
        e1 = (p - a); e2 = (b - p)
        if e1.length < 1e-6: e1 = e2
        if e2.length < 1e-6: e2 = e1
        e1.normalize(); e2.normalize()
        n1 = Vector((e1.y, -e1.x)) * s; n2 = Vector((e2.y, -e2.x)) * s
        m = n1 + n2
        m = m.normalized() if m.length > 1e-6 else n1
        out.append(tuple(p + m * d / max(0.45, m.dot(n1))))
    return out


def dens(pts, step):
    step = step * (2.6 if GAME else 1); out = []
    for i in range(len(pts)):
        a = Vector(pts[i]); b = Vector(pts[(i + 1) % len(pts)])
        k = max(1, int((b - a).length / step))
        out += [tuple(a.lerp(b, j / k)) for j in range(k)]
    return out


# ======================= KUZOV (kub-to'r: hamma yuz toza to'rtburchak) =======================
HALF = C['W'] / 2
F0, FN = C['F0'], C['FN']


def lattice(name, NI, NJ, M, pos, levels=2):
    bm = bmesh.new(); V = {}

    def v(i, j, k):
        if (i, j, k) not in V:
            V[(i, j, k)] = bm.verts.new(pos(i, j, k))
        return V[(i, j, k)]
    q = []
    for i in range(NI):
        for j in range(NJ):
            q += [[(i, j, s * M), (i + 1, j, s * M), (i + 1, j + 1, s * M), (i, j + 1, s * M)] for s in (1, -1)]
        for k in range(-M, M):
            q += [[(i, j, k), (i + 1, j, k), (i + 1, j, k + 1), (i, j, k + 1)] for j in (0, NJ)]
    for j in range(NJ):
        for k in range(-M, M):
            q += [[(i, j, k), (i, j + 1, k), (i, j + 1, k + 1), (i, j, k + 1)] for i in (0, NI)]
    for f in q:
        bm.faces.new([v(*c) for c in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm); setm(o, M_['Boyoq'])
    ss = o.modifiers.new('ss', 'SUBSURF'); ss.levels = levels; apply_mods(o)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


M_ = M
c_w, c_zs, c_zt, c_zb = (curve(C[k]) for k in ('w', 'shoulder', 'crown', 'bottom'))
c_pr = curve(C['section'])
c_fs, c_rs = curve(C['nose']), curve(C['tail'])
c_bf = curve(C['bowf']) if isinstance(C['bowf'], list) else (lambda z: C['bowf'])
c_br = curve(C['bowr']) if isinstance(C['bowr'], list) else (lambda z: C['bowr'])
Tz = [t for t, x in C['section']]
S1, S2 = C['AF'] + C['R'] * 0.75, C['AR'] - C['R'] * 0.75
ST = [F0, F0 - 0.05, F0 - 0.13]
while ST[-1] - 0.115 > FN + 0.16:
    ST.append(ST[-1] - 0.115)
ST += [FN + 0.13, FN + 0.05, FN]
KM = 6


def low(i, j, k):
    f = ST[i]; T = Tz[j]; fr = k / KM
    fr = math.copysign(1 - (1 - abs(fr)) ** 1.25, fr)
    zb, zs, zt = c_zb(f), c_zs(f), c_zt(f)
    w = c_w(f) * c_pr(T)
    for fa in (C['AF'], C['AR']):
        w += C.get('flare', 0.02) * math.exp(-((f - fa) / 0.33) ** 2) * sstep(0.0, 0.2, T) * (1 - sstep(0.35, 0.8, T))
    z = lerp(zb, zs, T) + (zt - zs) * (1 - abs(fr) ** 2.4) * T ** 4
    x = fr * w
    sf = clamp((f - S1) / (F0 - S1)); sr = clamp((S2 - f) / (S2 - FN))
    g = f - sf * (c_bf(z) * abs(fr) ** C.get('bowp', 2.6) + c_fs(z)) + sr * (c_br(z) * abs(fr) ** C.get('bowp', 2.6) + c_rs(z))
    return (x, -g, z)


body = lattice('Kuzov', len(ST) - 1, len(Tz) - 1, KM, low)
# --- salon (oynalar qismi) alohida hajm ---
c_ff, c_fr, c_gw = curve(C['cab_front']), curve(C['cab_rear']), curve(C['cab_w'])
Z0, Z1 = C['cab_front'][0][0], C['cab_front'][-1][0]
GT = [0, 0.18, 0.36, 0.54, 0.72, 0.86, 0.95, 1.0]
NU = 16


def cab(i, j, k):
    u = i / NU; u = 0.5 - 0.5 * math.cos(math.pi * u) if False else u
    z = lerp(Z0, Z1, GT[j]); fr = k / KM
    wf = (1 - u) ** 3; wr = u ** 3
    f = lerp(c_ff(z), c_fr(z), u) - C.get('ws_bow', 0.16) * abs(fr) ** 2.2 * wf + C.get('rw_bow', 0.12) * abs(fr) ** 2.2 * wr
    x = fr * c_gw(z) * (1 - C.get('tapf', 0.05) * wf - C.get('tapr', 0.06) * wr)
    z += C.get('roof_crown', 0.05) * (1 - abs(fr) ** 2.3) * (1 - abs(2 * u - C.get('roof_peak', 1.0)) ** 2.5 * 0.75) * GT[j] ** 6
    return (x, -f, z)


cabin = lattice('salon', NU, len(GT) - 1, KM, cab)


def bvh_of(o):
    o.data.calc_loop_triangles()
    return BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])


SRC = []                                   # silliq manba: normallarni kesilgan kuzovga qaytarish uchun
for o in (body, cabin):
    SRC.append((bvh_of(o), [v.normal.copy() for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons], [v.co.copy() for v in o.data.vertices]))
b = body.modifiers.new('u', 'BOOLEAN'); b.operation = 'UNION'; b.object = cabin; b.solver = 'EXACT'
apply_mods(body)
bpy.data.objects.remove(cabin, do_unlink=True)
FULL = bvh_of(body)                        # kesilmagan sirt: hamma proyeksiya shunga


def hit(o, d):
    r = FULL.ray_cast(Vector(o), Vector(d).normalized())
    return (r[0], r[1]) if r[0] else None


def hside(sx, f, z): return hit((sx * 3, -f, z), (-sx, 0, 0))
def hfront(x, z): return hit((x, -(F0 + 2), z), (0, 1, 0))
def hrear(x, z): return hit((x, -(FN - 2), z), (0, -1, 0))
def htop(x, f): return hit((x, -f, 4), (0, 0, -1))


def cut(tool):
    b = body.modifiers.new('c', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = tool; b.solver = 'EXACT'; b.material_mode = 'TRANSFER'
    apply_mods(body)
    bpy.data.objects.remove(tool, do_unlink=True)


R_F = C['R']; ARCH = C.get('arch', 0.045)
for fa in (C['AF'], C['AR']):
    for sx in (1, -1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=R_F + ARCH, depth=0.42, location=(sx * (HALF - 0.12), -fa, R_F + 0.01), rotation=(0, math.pi / 2, 0))
        cut(setm(bpy.context.active_object, M['Qora_plastik']))

# ======================= PROYEKSIYA =======================
DET = []


class Proj:
    """d yo'nalishda qaraladigan tekislik: (u, z) -> kuzov sirti"""
    def __init__(s, d):
        s.d = Vector(d).normalized()                    # tashqariga
        s.u = Vector((0, 0, 1)).cross(s.d).normalized()
        s.v = s.d.cross(s.u)

    def to2(s, p): return (Vector(p).dot(s.u), Vector(p).dot(s.v))

    def ray(s, q):
        o = s.u * q[0] + s.v * q[1] + s.d * 4
        r = FULL.ray_cast(o, -s.d)
        if not r[0]:
            return None
        return r[0]

    def patch(s, poly, off, step=0.03, name='p'):
        """kontur ichini to'r bilan to'ldirib sirtga yotqizish -> (nuqtalar, normallar, yuzlar, kontur soni)"""
        step = step * (3.2 if GAME else 1); pl = dens(poly, step / (2.6 if GAME else 1)); N = len(pl)
        xs = [p[0] for p in pl]; ys = [p[1] for p in pl]
        inner = grow(pl, -step * 0.45)
        pts = [Vector(p) for p in pl]
        y = min(ys) + step / 2
        while y < max(ys):
            x = min(xs) + step / 2
            while x < max(xs):
                if inside((x, y), inner):
                    pts.append(Vector((x, y)))
                x += step
            y += step
        r = delaunay_2d_cdt(pts, [], [list(range(N))], 1, 1e-6)
        P3 = []; bad = 0
        for q in r[0]:
            h = s.ray(q)
            P3.append(h)
            if h is None: bad += 1
        if bad:                                        # sirtdan chiqqan nuqtalar: eng yaqin nuqta
            ok = [(i, p) for i, p in enumerate(P3) if p]
            if not ok:
                print('[v3] proyeksiya tushmadi', name); return None
            for i, p in enumerate(P3):
                if p is None:
                    j = min(ok, key=lambda e: (r[0][e[0]] - r[0][i]).length)[1]
                    q = s.u * r[0][i][0] + s.v * r[0][i][1] + s.d * j.dot(s.d)
                    P3[i] = FULL.find_nearest(q)[0]
            print('[v3] chetga chiqdi', name, bad)
        F = [list(f) for f in r[2]]
        nn = [Vector() for _ in P3]
        for f in F:
            a, b_, c = (P3[i] for i in f[:3])
            n = (b_ - a).cross(c - a)
            if n.dot(s.d) < 0:
                f.reverse(); n = -n
            for i in f: nn[i] += n
        nn = [n.normalized() if n.length > 0 else s.d for n in nn]
        return [p + n * off for p, n in zip(P3, nn)], nn, F


FRONT, REAR, TOPP = Proj((0, -1, 0)), Proj((0, 1, 0)), None
SIDE = {1: Proj((1, 0, 0)), -1: Proj((-1, 0, 0))}


def solid(name, P, N_, F, thick, m, wall=None, det=True):
    """yuza + qalinlik (thick > 0 ichkariga)"""
    bm = bmesh.new()
    a = [bm.verts.new(p) for p in P]; b_ = [bm.verts.new(p - n * thick) for p, n in zip(P, N_)]
    cnt = {}
    for f in F:
        bm.faces.new([a[i] for i in f]).smooth = True
        for x, y in zip(f, f[1:] + f[:1]):
            cnt[(x, y)] = 1
    for (x, y) in cnt:
        if (y, x) not in cnt:
            bm.faces.new([a[y], a[x], b_[x], b_[y]]).material_index = 1 if wall else 0
    for v in list(bm.verts):
        if not v.link_faces: bm.verts.remove(v)
    o = mesh_obj(name, bm); setm(o, m)
    if wall: o.data.materials.append(wall)
    if det: DET.append(o)
    return o


COVER = []                                 # GAME: qoplamalar ostidagi ko'rinmas bo'yoqni o'chirish uchun


def lay(name, pr, poly, m, off=0.003, thick=0.008, step=0.03):
    if GAME and off > 0:
        off += 0.004; thick += 0.012
        COVER.append((pr, grow(dens(poly, 0.02), -0.022)))
    r = pr.patch(poly, off, step, name)
    return solid(name, *r, thick, m) if r else None


def recess(name, pr, poly, depth, floor, wall, lens=None, step=0.025, taper=0.0):
    """konturni aniq kesib botirish; lens — sirt bilan bir tekis linza"""
    r = pr.patch(poly, 0.0, step, name)
    if not r: return None
    P, N_, F = r
    bm = bmesh.new()
    out = [bm.verts.new(p + pr.d * 0.05) for p in P]
    inn = [bm.verts.new(p - pr.d * depth) for p in P]
    cnt = set()
    for f in F:
        bm.faces.new([out[i] for i in f]).material_index = 1
        bm.faces.new([inn[i] for i in reversed(f)]).material_index = 0
        cnt.update(zip(f, f[1:] + f[:1]))
    for x, y in cnt:
        if (y, x) not in cnt:
            bm.faces.new([out[y], out[x], inn[x], inn[y]]).material_index = 1
    for v in list(bm.verts):
        if not v.link_faces: bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    t = mesh_obj('cut', bm); t.data.materials.append(floor); t.data.materials.append(wall)
    cut(t)
    if lens and not GAME:
        solid(name + '_linza', [p + n * 0.0005 for p, n in zip(P, N_)], N_, F, 0.003, lens)
    return P


def frame(name, pr, poly, w, m, off=0.006, thick=0.012, inner=0.0):
    """kontur bo'ylab hoshiya (xrom ramka, rezina)"""
    a = dens(poly, 0.03); o_, i_ = grow(a, inner + w), grow(a, inner)
    P = []; F = []; N = len(a)
    for q in o_ + i_:
        h = pr.ray(q) or FULL.find_nearest(pr.u * q[0] + pr.v * q[1] + pr.d * 2)[0]
        P.append(h + pr.d * off)
    for i in range(N):
        j = (i + 1) % N
        F.append([i, j, N + j, N + i])
    if (P[1] - P[0]).cross(P[N + 1] - P[0]).dot(pr.d) < 0:
        F = [f[::-1] for f in F]
    return solid(name, P, [pr.d] * len(P), F, thick, m)


def tube(name, pts, r, m, cyclic=False):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 0 if GAME else 1; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyclic
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = link(bpy.data.objects.new(name, cu)); cu.materials.append(m)
    activate(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.active_object
    DET.append(o); return o


def path(pts, step=0.03, closed=False):
    step = step * (3.5 if GAME else 1)
    out = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a = Vector(pts[i]); b_ = Vector(pts[(i + 1) % n]); k = max(1, int((b_ - a).length / step))
        out += [tuple(a.lerp(b_, j / k)) for j in range(k)]
    if not closed: out.append(tuple(pts[-1]))
    return out


GAPR = 0.0028


def gap(kind, pts, closed=False, sx=1, r=GAPR, m='Tirqish'):
    r = r * (1.3 if GAME else 1)
    """panel choki; kind: s (yon f,z), t (tepa x,f), f/r (old/orqa x,z)"""
    P = []
    for a, b_ in path(pts, 0.025, closed):
        h = hside(sx, a, b_) if kind == 's' else htop(sx * a, b_) if kind == 't' else hfront(sx * a, b_) if kind == 'f' else hrear(sx * a, b_)
        if h: P.append(h[0] - h[1] * r * 0.45)
    if len(P) > 1: tube('tirqish', P, r, M[m], closed)


def box(name, size, loc, m, bev=0.004, rot=None, seg=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); o = bpy.context.active_object; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bev:
        b_ = o.modifiers.new('b', 'BEVEL'); b_.width = bev; b_.segments = 1 if GAME else seg; apply_mods(o)
    if rot is not None: o.matrix_world = rot.to_4x4()
    o.location = loc; setm(o, m); o.name = name
    for p in o.data.polygons: p.use_smooth = True
    smooth(o, 40); DET.append(o); return o


def basis(n, up=(0, 0, 1)):
    """z = normal, y = tepaga, x = o'ngga"""
    z = Vector(n).normalized(); x = Vector(up).cross(z).normalized(); y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def disc(name, r, depth, loc, n, m, seg=36, bev=0.0):
    if GAME: seg = min(seg, 14); bev = 0
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=depth, location=(0, 0, 0)); o = bpy.context.active_object
    if bev:
        b_ = o.modifiers.new('b', 'BEVEL'); b_.width = bev; b_.segments = 2; apply_mods(o)
    o.matrix_world = Matrix.Translation(loc) @ basis(n).to_4x4()
    setm(o, m); o.name = name; smooth(o, 40); DET.append(o); return o


def lathe(name, prof, x, fa, r, m, sx, steps=64):
    if GAME: steps = 26 if steps > 40 else 14
    """prof: (radius, tashqariga siljish)"""
    bm = bmesh.new()
    vs = [bm.verts.new((x + sx * w, -fa, r + rr)) for rr, w in prof]
    es = [bm.edges.new((a, b_)) for a, b_ in zip(vs, vs[1:])]
    bmesh.ops.spin(bm, geom=vs + es, cent=(x, -fa, r), axis=(1, 0, 0), angle=2 * math.pi, steps=steps, use_duplicate=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm); setm(o, m)
    smooth(o, 38); return o


# ======================= STUDIYA =======================
def studio():
    bm = bmesh.new()                                    # silliq fon (siklorama)
    prof = [(-14, 0), (9, 0)] + [(9 + 4 * math.sin(a), 4 - 4 * math.cos(a)) for a in [i * math.pi / 24 for i in range(1, 13)]] + [(13, 14)]
    pr = [(bm.verts.new((-30, y, z)), bm.verts.new((30, y, z))) for y, z in prof]
    for a, b_ in zip(pr, pr[1:]): bm.faces.new([a[0], a[1], b_[1], b_[0]]).smooth = True
    fl = mesh_obj('_floor', bm); setm(fl, mat('_floor', C.get('bg', '#6f757d'), 0.5))
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*lin('#c9d3df'), 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35

    def area(nm, loc, tgt, en, sx, sy):
        ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.shape = 'RECTANGLE'; ld.size = sx; ld.size_y = sy
        lo = link(bpy.data.objects.new(nm, ld)); lo.location = loc
        lo.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area('_top', (0, 0, 4.2), (0, 0, 0), 260, 2.4, 6)
    area('_key', (5, -4, 3), (0, 0, 0.6), 330, 3, 2)
    area('_fill', (-5, -5, 2.4), (0, 0, 0.6), 130, 4, 2)
    area('_back', (-4, 6, 3), (0, 0, 0.6), 260, 4, 2)
    cam = link(bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam'))); sc.camera = cam; cam.data.lens = 70
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 64
    sc.eevee.use_raytracing = True
    sc.render.resolution_x = int(1200 * RES); sc.render.resolution_y = int(720 * RES)
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    return cam, fl


CAM, FLOOR = studio()
LEN = F0 - FN


def shot(name, view='front'):
    if GAME: return
    HT = Z1 + C.get('roof_crown', 0.05); d = max(LEN, HT * 2.75) * 1.75; tz = HT * 0.43
    pos, tgt = {'front': ((d * 0.62, -d * 0.86, 1.55), (0.05, -0.1, tz)), 'rear': ((-d * 0.66, d * 0.84, 1.7), (0, 0.05, tz)),
                'side': ((d * 1.12, 0, 0.95), (0, 0, tz)), 'face': ((0.35, -d * 0.9, 1.0), (0, 0, tz)), 'back': ((-0.35, d * 0.9, 1.1), (0, 0, tz))}[view]
    FLOOR.rotation_euler = (0, 0, {'front': 0, 'face': 0, 'side': math.pi / 2, 'rear': math.pi, 'back': math.pi}[view])
    CAM.location = pos
    CAM.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUTD, name + '.png')
    bpy.ops.render.render(write_still=True)
    print('[v3] render', name)


# ======================= 1. QUTILAR =======================
body.hide_render = True
n0 = len(DET); zr = Z1 + C.get('roof_crown', 0.05)
belt = c_zs(0)
box('q', (C['W'], LEN, belt - c_zb(0)), (0, -(F0 + FN) / 2, (belt + c_zb(0)) / 2), M['Clay'], 0)
cf, cr = c_ff(Z1 * 0.5 + Z0 * 0.5), c_fr(Z1 * 0.5 + Z0 * 0.5)
box('q', (c_gw(1.2) * 2, cf - cr, zr - belt), (0, -(cf + cr) / 2, (zr + belt) / 2), M['Clay'], 0)
for fa in (C['AF'], C['AR']):
    for sx in (1, -1):
        disc('q', R_F, C['TW'], Vector((sx * (HALF - C['TW'] / 2 + 0.01), -fa, R_F)), (1, 0, 0), M['Qora_plastik'])
if '--fast' not in argv and not GAME: shot('st1_qutilar')
for o in DET[n0:]: bpy.data.objects.remove(o, do_unlink=True)
del DET[n0:]
body.hide_render = False

# ======================= 2. SHAKL =======================
WX = HALF - C['TW'] / 2 - C.get('inset', 0.025)
WH = []
RIMR = C.get('rimr', 0.66) * R_F
for fa, tag in ((C['AF'], 'old'), (C['AR'], 'orqa')):
    for sx, side in ((1, 'chap'), (-1, 'ong')):
        h = C['TW'] / 2; r = R_F
        prof = [(RIMR, h * 0.80), (RIMR + 0.008, h * 0.93), (lerp(RIMR, r, 0.45), h * 1.03), (lerp(RIMR, r, 0.8), h * 1.0), (r * 0.975, h * 0.88), (r, h * 0.66),
                (r, h * 0.42), (r * 0.975, h * 0.40), (r * 0.975, h * 0.34), (r, h * 0.32), (r, h * 0.03), (r * 0.975, 0.0), (r, -h * 0.03),
                (r, -h * 0.32), (r * 0.975, -h * 0.34), (r * 0.975, -h * 0.40), (r, -h * 0.42), (r, -h * 0.66), (r * 0.975, -h * 0.88), (lerp(RIMR, r, 0.5), -h), (RIMR, -h * 0.8)]
        if GAME: prof = prof[:6] + prof[-4:]
        WH.append(dict(x=sx * WX, fa=fa, sx=sx, n='%s_%s' % (tag, side), parts=[lathe('t', prof, sx * WX, fa, r, M['Rezina'], sx)]))


def restore_normals():
    """kesishdan keyin bo'yoq yuzalariga silliq manba normallarini qaytarish"""
    me = body.data
    nor = [None] * len(me.loops)
    pi = [i for i, m in enumerate(me.materials) if m.name == 'Boyoq'][0]

    def at(src, p):
        tr, vn, fs, co = src
        q, n, idx, d = tr.find_nearest(p)
        f = fs[idx]
        ws = [1 / max((co[i] - q).length, 1e-6) ** 2 for i in f]
        s = Vector()
        for i, w in zip(f, ws): s += vn[i] * w
        return s.normalized()
    for p in me.polygons:
        p.use_smooth = True
        if p.material_index == pi:
            c = p.center
            src = min(SRC, key=lambda s: s[0].find_nearest(c)[3])
            for li in p.loop_indices: nor[li] = at(src, me.vertices[me.loops[li].vertex_index].co)
        else:
            for li in p.loop_indices: nor[li] = p.normal.copy()
    me.normals_split_custom_set(nor)


restore_normals()
if '--fast' not in argv and not GAME:
    sv = [s.material for s in body.material_slots]
    for s in body.material_slots: s.material = M['Clay']
    for w in WH: w['parts'][0].material_slots[0].material = M['Clay']
    shot('st2_shakl')
    for s, m in zip(body.material_slots, sv): s.material = m
    for w in WH: w['parts'][0].material_slots[0].material = M['Rezina']

# ======================= 3. MATERIALLAR (oynalar) =======================
BLK = M['Qora_yaltiroq']


def yz(sx, poly):                                      # yon (f, z) -> SIDE koordinatasi
    return [SIDE[sx].to2((0, -f, z)) for f, z in poly]


for sx in (1, -1):
    for poly in C['windows']:
        q = rnd(yz(sx, poly), C.get('win_r', 0.03))
        lay('oyna_rezina', SIDE[sx], grow(q, 0.014), BLK, 0.003, 0.010, 0.02)
        lay('oyna', SIDE[sx], q, M['Oyna'], 0.005, 0.004, 0.02)
    for poly in C.get('black', []):
        lay('qora_ustun', SIDE[sx], rnd(yz(sx, poly), 0.008), BLK, 0.0015, 0.006)


def sym(half): return half + [(-x, z) for x, z in reversed(half) if abs(x) > 1e-6]


for pr, key in ((FRONT, 'ws'), (REAR, 'rw')):
    q = rnd([pr.to2((x, 0, z)) for x, z in sym(C[key])], 0.06)
    lay('oyna_rezina', pr, grow(q, 0.016), BLK, 0.0015, 0.006, 0.035)
    lay('oyna_' + key, pr, q, M['Oyna'], 0.0035, 0.004, 0.035)
if '--fast' not in argv and not GAME: shot('st3_materiallar')

# ======================= 4. DETALLAR =======================
def anchor(p):
    """('f',x,z) old | ('r',x,z) orqa | ('s',f,z) yon -> sirtdagi 3D nuqta (chap tomon)"""
    k, a, z = p
    h = hfront(a, z) if k == 'f' else hrear(a, z) if k == 'r' else hside(1, a, z)
    return h[0]


def corner(poly, sx, ang, front=True, r=0.025):
    """burchakka o'ralgan chiroq: qiya yo'nalishdan proyeksiya"""
    A = [anchor(p) for p in poly]
    A = [Vector((p.x * sx, p.y, p.z)) for p in A]
    s = math.sin(math.radians(ang)); c = math.cos(math.radians(ang))
    pr = Proj((sx * s, -c if front else c, 0))
    return pr, rnd([pr.to2(p) for p in A], r)


def centre(q):
    return (min(p[0] for p in q) + max(p[0] for p in q)) / 2, (min(p[1] for p in q) + max(p[1] for p in q)) / 2


def at2(q, a, b_):
    """kontur chegara qutisidagi nisbiy nuqta"""
    x0, x1 = min(p[0] for p in q), max(p[0] for p in q); z0, z1 = min(p[1] for p in q), max(p[1] for p in q)
    return lerp(x0, x1, a), lerp(z0, z1, b_)


for sx in (1, -1):
    pr, q = corner(C['hl'], sx, C.get('hl_ang', 35), True, C.get('hl_r', 0.025))
    recess('fara', pr, q, 0.055, M[C.get('hl_m', 'Fara_ichi')], BLK, M['Fara_oynasi'])
    frame('fara_hoshiya', pr, q, 0.004, M['Tirqish'], 0.0008, 0.006, -0.002)
    inn = grow(q, -0.012)
    lay('fara_tub', pr, inn, M[C.get('hl_m', 'Fara_ichi')], -0.045, 0.004)
    fl = lambda a: a if sx > 0 else 1 - a             # tashqi tomon har doim 1
    for a, b_, r, mm in C['hl_lamps']:
        x, z = at2(q, fl(a), b_); h = pr.ray((x, z))
        if not h: continue
        p = h - pr.d * 0.03
        disc('fara_kosa', r * 1.28, 0.03, p, pr.d, M['Xrom'], 40, 0.004)
        disc('fara_ich', r * 1.08, 0.032, p, pr.d, BLK, 40, 0.003)
        disc('fara_lampa', r * C.get('lampk', 0.62), 0.038, p, pr.d, M[mm], 40, 0.006)
    if C.get('drl'):
        P = []
        for a, b_ in path(C['drl'], 0.04):
            h = pr.ray(at2(q, fl(a), b_))
            if h: P.append(h - pr.d * C.get('drl_d', 0.012))
        tube('kunduzgi', P, 0.006, M['Kunduzgi_chiroq'])
    # orqa chiroq
    pr, q = corner(C['tl'], sx, C.get('tl_ang', 35), False, C.get('tl_r', 0.02))
    recess('orqa', pr, q, 0.03, M['Orqa_chiroq_oynasi'], M['Orqa_chiroq_oynasi'], M['Orqa_linza'])
    frame('orqa_hoshiya', pr, q, 0.004, M['Tirqish'], 0.0008, 0.006, -0.002)
    fr_ = lambda a: 1 - a if sx > 0 else a
    for ti, (a0, a1, b0, b1, mm) in enumerate(C['tl_parts']):
        x0, z0 = at2(q, fr_(a0), b0); x1, z1 = at2(q, fr_(a1), b1)
        sub = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        ins = grow(q, -0.01)
        # to'rtburchakni kontur ichiga qisish
        sub = [p for p in dens(sub, 0.012)]
        sub = [p if inside(p, ins) else min(dens(ins, 0.006), key=lambda e: (e[0] - p[0]) ** 2 + (e[1] - p[1]) ** 2) for p in sub]
        cl_ = [p for i, p in enumerate(sub) if (Vector(p) - Vector(sub[i - 1])).length > 0.002]
        if len(cl_) > 3: lay('orqa_seksiya', pr, cl_, M[mm], -0.013 + 0.003 * ti, 0.010 + 0.003 * ti, 0.03)


def gems(poly, pr, depth, cell, m, wire=0.005, asp=0.5):
    """olmos (romb) naqshli panjara"""
    x0, x1 = min(p[0] for p in poly), max(p[0] for p in poly); z0, z1 = min(p[1] for p in poly), max(p[1] for p in poly)
    xc = (x0 + x1) / 2; a, b_ = cell / 2, cell * asp / 2; N = int((x1 - x0) / cell) + 2; seg = set()
    for r in range(int((z1 - z0) / b_) + 2):
        for i in range(-N, N + 1):
            cx, cz = xc + (i + (r % 2) / 2) * cell, z0 + r * b_
            for e in ((cx + a, cz), (cx, cz + b_)), ((cx, cz + b_), (cx - a, cz)): seg.add(tuple((round(u, 4), round(v, 4)) for u, v in e))
    for p, q in seg:
        run = [q_ for q_ in (((lerp(p[0], q[0], t / 6), lerp(p[1], q[1], t / 6))) for t in range(7)) if inside(q_, poly)]
        run = [run[0], run[-1]] if len(run) > 1 else []
        P = [pr.ray(e) for e in run]
        if len(P) == 2 and all(P): tube('uya', [e - pr.d * depth for e in P], wire, m)


def honey(poly, pr, depth, cell, m, wire=0.0035):
    """asal uyasi to'ri"""
    if GAME: cell *= 2.2
    x0, x1 = min(p[0] for p in poly), max(p[0] for p in poly); z0, z1 = min(p[1] for p in poly), max(p[1] for p in poly)
    bm = bmesh.new(); row = 0; z = z0; V = {}
    while z < z1 + cell:
        x = x0 + (cell / 2 if row % 2 else 0)
        while x < x1 + cell:
            if inside((x, z), poly):
                vs = []
                for a in range(6):
                    t = math.pi / 6 + a * math.pi / 3
                    q = (round(x + cell / math.sqrt(3) * math.cos(t), 4), round(z + cell / math.sqrt(3) * math.sin(t), 4))
                    if q not in V:
                        h = pr.ray(q)
                        V[q] = bm.verts.new((h if h else pr.u * q[0] + pr.v * q[1]) - pr.d * depth) if h else None
                    vs.append(V[q])
                if all(vs):
                    try: bm.faces.new(vs)
                    except ValueError: pass
            x += cell
        z += cell * 0.866; row += 1
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
    o = mesh_obj('uya', bm); setm(o, m)
    w = o.modifiers.new('w', 'WIREFRAME'); w.thickness = wire * 2; w.use_even_offset = False
    apply_mods(o); DET.append(o)


for g in C['grilles']:
    pr = FRONT if g.get('side', 'f') == 'f' else REAR
    for sx in ((1, -1) if g.get('pair') else (1,)):
        pts = [(x * sx, z) for x, z in g['poly']] if g.get('pair') else sym(g['poly'])
        q = rnd([pr.to2((x, 0, z)) for x, z in pts], g.get('r', 0.025))
        recess('panjara', pr, q, g.get('depth', 0.05), M['Tirqish'], M['Qora_plastik'])
        k = g.get('kind', 'mesh')
        if k == 'mesh': honey(grow(q, -0.004), pr, 0.018, g.get('cell', 0.03), M['Qora_yaltiroq'])
        elif k == 'gem': gems(grow(q, -0.002), pr, 0.014, g.get('cell', 0.09), M[g.get('gm', 'Kumush')], g.get('wire', 0.005), g.get('asp', 0.5))
        elif k == 'bars':
            zs = [p[1] for p in q]; n = g.get('n', 4)
            for i in range(1, n + 1):
                z = lerp(min(zs), max(zs), i / (n + 1)); xs = [min(p[0] for p in q) + j * 0.02 for j in range(int((max(p[0] for p in q) - min(p[0] for p in q)) / 0.02) + 1)]
                P = [pr.ray((x, z)) - pr.d * 0.014 for x in xs if inside((x, z), q) and pr.ray((x, z))]
                if len(P) > 1: tube('uya', P, g.get('barw', 0.006), M[g.get('barm', 'Qora_yaltiroq')])
        elif k == 'vbars':                               # tik panjaralar (BMW "buyragi")
            xs_ = [p[0] for p in q]; n = g.get('n', 8)
            for i in range(1, n + 1):
                x = lerp(min(xs_), max(xs_), i / (n + 1)); zs_ = [min(p[1] for p in q) + j * 0.02 for j in range(int((max(p[1] for p in q) - min(p[1] for p in q)) / 0.02) + 1)]
                P = [pr.ray((x, z)) - pr.d * 0.014 for z in zs_ if inside((x, z), q) and pr.ray((x, z))]
                if len(P) > 1: tube('uya', P, g.get('barw', 0.006), M[g.get('barm', 'Qora_yaltiroq')])
        elif k == 'fog':
            x, z = centre(q); h = pr.ray((x, z))
            if g.get('slim'):
                lay('tuman', pr, grow(q, -0.012), M['Fara_ichi'], -0.018, 0.006, 0.02)
                lay('tuman_linza', pr, grow(q, -0.004), M['Fara_oynasi'], -0.003, 0.003, 0.02)
                disc('tuman_lampa', g['slim'], 0.012, h - pr.d * 0.014, pr.d, M['Fara_chirogi'], 28, 0.003)
            else:
                disc('tuman_halqa', g['lamp'] * 1.2, 0.02, h - pr.d * 0.014, pr.d, M['Xrom'], 36, 0.003)
                disc('tuman_lampa', g['lamp'], 0.022, h - pr.d * 0.012, pr.d, M[g.get('lm', 'Fara_chirogi')], 36, 0.005)
        if g.get('frame'): frame('ramka', pr, q, g['frame'], M[g.get('fm', 'Xrom')], 0.007, 0.016, -0.002)

for pr, pts, w_, m in [(FRONT if s == 'f' else REAR, p, w, m) for s, p, w, m in C.get('trims', [])]:
    q = [pr.to2((x, 0, z)) for x, z in pts]
    lay('tasma', pr, rnd(q, w_), M[m], 0.007, 0.012, 0.02)

BOW = [(-1, .42), (-.36, .42), (-.36, 1), (.36, 1), (.36, .42), (1, .42), (.86, -.42), (.36, -.42), (.36, -1), (-.36, -1), (-.36, -.42), (-.86, -.42)]


def prism(name, pts, h, B, d0, d1, m):
    """tekis kontur -> sirtdagi bo'rtma"""
    bm = bmesh.new(); N = len(pts)
    c1 = [bm.verts.new(h + B @ Vector((a, b_, d1))) for a, b_ in pts]
    c0 = [bm.verts.new(h + B @ Vector((a, b_, d0))) for a, b_ in pts]
    bm.faces.new(c1)
    for i in range(N): bm.faces.new([c0[i - 1], c0[i], c1[i], c1[i - 1]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj(name, bm); setm(o, m); DET.append(o)


H_EMB = [(-.62, -.62), (-.30, -.62), (-.30, -.14), (.30, -.14), (.30, -.62), (.62, -.62), (.62, .62), (.30, .62), (.30, .14), (-.30, .14), (-.30, .62), (-.62, .62)]


def badge(kind, x, z, s, m='Oltin'):
    h = (hfront if kind == 'f' else hrear)(x, z)
    if not h: return
    n = h[1].normalized(); B = basis(n)
    if C.get('emblem') == 'hyundai':                     # oval ichida qiya H
        N = 20 if GAME else 48; el = [(math.cos(2 * math.pi * i / N), 0.56 * math.sin(2 * math.pi * i / N)) for i in range(N)]
        tube('nishon', [h[0] + B @ Vector((a * s, b_ * s, 0.007)) for a, b_ in el], s * 0.075, M['Xrom'], True)
        prism('nishon', [((a * 0.92 + b_ * 0.34) * s * 0.86, b_ * 0.50 * s * 1.25) for a, b_ in H_EMB], h[0], B, -0.012, 0.011, M['Xrom'])
        return
    N = 20 if GAME else 48
    ring = [(math.cos(2 * math.pi * i / N), math.sin(2 * math.pi * i / N)) for i in range(N)]
    if C.get('emblem') == 'mercedes':                    # halqa ichida uch qirrali yulduz
        tube('nishon', [h[0] + B @ Vector((a * s, b_ * s, 0.008)) for a, b_ in ring], s * 0.07, M['Xrom'], True)
        star = []
        for k in range(3):
            t = math.pi / 2 + k * 2 * math.pi / 3
            star += [(math.cos(t) * 0.97, math.sin(t) * 0.97), (math.cos(t + math.pi / 3) * 0.17, math.sin(t + math.pi / 3) * 0.17)]
        prism('nishon', [(a * s, b_ * s) for a, b_ in star], h[0], B, -0.012, 0.012, M['Xrom'])
        return
    if C.get('emblem') == 'bmw':                         # qora halqa, ko'k-oq choraklar
        prism('nishon', [(a * s, b_ * s) for a, b_ in ring], h[0], B, -0.012, 0.004, M['Qora_yaltiroq'])
        for q in range(4):
            arc = [(0, 0)] + [(math.cos(t) * 0.62, math.sin(t) * 0.62) for t in [math.pi / 2 * q + math.pi / 2 * j / 6 for j in range(7)]]
            prism('nishon', [(a * s, b_ * s) for a, b_ in arc], h[0], B, -0.012, 0.006, M['Kok' if q % 2 == 0 else 'Raqam_foni'])
        for r_ in (1.0, 0.64):
            tube('nishon', [h[0] + B @ Vector((a * s * r_, b_ * s * r_, 0.006)) for a, b_ in ring], s * 0.05, M['Xrom'], True)
        return
    if C.get('emblem') == 'lambo':                       # qora qalqon, oltin hoshiya
        sh = [(-0.80, 0.95), (0.80, 0.95), (0.80, -0.05), (0.42, -0.62), (0.0, -1.0), (-0.42, -0.62), (-0.80, -0.05)]
        prism('nishon', [(a * s * 0.8, b_ * s) for a, b_ in sh], h[0], B, -0.012, 0.006, M['Qora_yaltiroq'])
        tube('nishon', [h[0] + B @ Vector((a * s * 0.8, b_ * s, 0.007)) for a, b_ in sh], s * 0.06, M['Oltin'], True)
        return
    if C.get('emblem') == 'audi':                        # to'rtta halqa (s — bitta halqa radiusi)
        for k in range(4):
            cx = (k - 1.5) * 1.42
            tube('nishon', [h[0] + B @ Vector(((a + cx) * s, b_ * s, 0.008)) for a, b_ in ring], s * 0.13, M['Xrom'], True)
        return
    if C.get('emblem') == 'vw':                          # halqa ichida V va W
        prism('nishon', [(a * s, b_ * s) for a, b_ in ring], h[0], B, -0.012, 0.004, M['Qora_yaltiroq'])
        tube('nishon', [h[0] + B @ Vector((a * s, b_ * s, 0.007)) for a, b_ in ring], s * 0.08, M['Xrom'], True)
        for pl in ([(-0.50, 0.72), (0.0, -0.20), (0.50, 0.72)], [(-0.86, 0.36), (-0.44, -0.74), (0.0, 0.10), (0.44, -0.74), (0.86, 0.36)]):
            tube('nishon', [h[0] + B @ Vector((a * s, b_ * s, 0.007)) for a, b_ in pl], s * 0.07, M['Xrom'])
        return
    if C.get('emblem') == 'kia':                         # qora oval ichida KIA
        N = 20 if GAME else 48; el = [(math.cos(2 * math.pi * i / N), 0.52 * math.sin(2 * math.pi * i / N)) for i in range(N)]
        prism('nishon', [(a * s, b_ * s) for a, b_ in el], h[0], B, -0.012, 0.005, M['Qora_yaltiroq'])
        tube('nishon', [h[0] + B @ Vector((a * s, b_ * s, 0.006)) for a, b_ in el], s * 0.07, M['Xrom'], True)
        text('KIA', s * 0.72, h[0] + n * 0.007, B, M['Xrom'], 0.002)
        return
    for k, off, mm in ((1.13, 0.004, 'Xrom'), (1.0, 0.008, m)):
        bm = bmesh.new()
        sh = [(a, b_ * 0.38) for a, b_ in BOW]
        c1 = [bm.verts.new(h[0] + B @ Vector((a * s * k, b_ * s * k + (0.0 if k == 1 else 0), off + 0.006))) for a, b_ in sh]
        c0 = [bm.verts.new(h[0] + B @ Vector((a * s * k, b_ * s * k, -0.01))) for a, b_ in sh]
        bm.faces.new(c1)
        for i in range(12): bm.faces.new([c0[i - 1], c0[i], c1[i], c1[i - 1]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = mesh_obj('kapalak', bm); setm(o, M[mm]); DET.append(o)




def text(s, size, P, B, m, depth=0.0015, ax='CENTER'):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = ax; cu.align_y = 'CENTER'; cu.extrude = 0 if GAME else depth; cu.resolution_u = 1 if GAME else 3
    f = 'C:/Windows/Fonts/arialbd.ttf'
    if os.path.exists(f): cu.font = bpy.data.fonts.load(f, check_existing=True)
    t = link(bpy.data.objects.new('raqam', cu)); cu.materials.append(m)
    t.matrix_world = Matrix.Translation(P) @ B.to_4x4()
    activate(t); bpy.ops.object.convert(target='MESH'); DET.append(bpy.context.active_object)


for b_ in C['badges']: badge(*b_)


def plate(kind, z):
    h = (hfront if kind == 'f' else hrear)(0, z)
    n = Vector((0, h[1].y, h[1].z * 0.6)).normalized(); B = basis(n)
    c = h[0] + n * 0.012
    at = lambda x, y, d=0: c + B @ Vector((x, y, d))
    box('raqam_ramka', (0.535, 0.127, 0.014), at(0, 0, -0.002), M['Qora_plastik'], 0.004, B)
    box('raqam_foni', (0.52, 0.112, 0.006), at(0, 0, 0.005), M['Raqam_foni'], 0.002, B)
    reg, rest = C['plate'].split(' ', 1)
    text(reg, 0.075, at(-0.205, -0.002, 0.009), B, M['Raqam_harf'])
    box('raqam_chiziq', (0.004, 0.108, 0.002), at(-0.145, 0, 0.0085), M['Raqam_harf'], 0, B)
    text(rest, 0.092, at(0.03, -0.002, 0.009), B, M['Raqam_harf'])
    for i, mm in enumerate(('Bayroq_kok', 'Raqam_foni', 'Bayroq_yashil')):
        box('bayroq', (0.036, 0.009, 0.002), at(0.232, 0.030 - i * 0.0095, 0.0085), M[mm], 0, B)
    text('UZ', 0.026, at(0.232, -0.022, 0.009), B, M['Bayroq_kok'])


plate('f', C['plate_f']); plate('r', C['plate_r'])
for s, x, z, h_ in C.get('names', []):
    q = hrear(x, z)
    if q: text(s, h_, q[0] + q[1] * 0.003, basis(q[1]), M['Xrom'], 0.003)
for s, f, z, h_ in C.get('side_names', []):            # yon yozuvlar (tez yordam va h.k.)
    for sx in (1, -1):
        q = hside(sx, f, z)
        if q:                                            # har ikki tomonda tashqaridan o'qiladigan bazis
            n = Vector((q[1].x, q[1].y, 0)).normalized(); t = Vector((0, 0, 1)).cross(n).normalized(); u = n.cross(t)
            text(s, h_, q[0] + q[1] * 0.004, Matrix((t, u, n)).transposed(), M[C.get('side_name_m', 'Qizil')], 0.002)

# choklar
for g in C['gaps']:
    kind, pts = g[0], g[1]
    for sx in (1, -1): gap(kind, pts, len(g) > 2 and g[2], sx)
for poly, m, off in C.get('side_trims', []):
    for sx in (1, -1): lay('yon_tasma', SIDE[sx], rnd(yz(sx, poly), 0.006), M[m], off, 0.012)
if C.get('arch_trim'):                                  # g'ildirak arkasi qoplamasi
    w_, m = C['arch_trim']
    for fa in (C['AF'], C['AR']):
        zb = c_zb(fa) + 0.03; r0 = R_F + ARCH + 0.004
        a0 = math.asin(clamp((zb - R_F - 0.01) / r0, -1, 1))
        arc = [a0 + (math.pi - 2 * a0) * i / 30 for i in range(31)]
        ring = [(fa + r0 * math.cos(a), R_F + 0.01 + r0 * math.sin(a)) for a in arc] + [(fa + (r0 + w_) * math.cos(a), R_F + 0.01 + (r0 + w_) * math.sin(a)) for a in reversed(arc)]
        for sx in (1, -1): lay('arka', SIDE[sx], yz(sx, ring), M[m], 0.009, 0.014, 0.025)
for kind, pts, r, m in C.get('lines', []):              # xrom/qora ingichka chiziqlar
    for sx in (1, -1):
        P = []
        for a, b_ in path(pts, 0.03):
            h = hside(sx, a, b_) if kind == 's' else hfront(sx * a, b_) if kind == 'f' else htop(sx * a, b_) if kind == 't' else hrear(sx * a, b_)
            if h: P.append(h[0] + h[1] * 0.003)
        if len(P) > 1: tube('chiziq', P, r, M[m])
for poly, m, kind in C.get('lower', []):
    pr = FRONT if kind == 'f' else REAR
    lay('past_qism', pr, rnd([pr.to2((x, 0, z)) for x, z in sym(poly)], 0.02), M[m], 0.002, 0.008)
for poly, ang, front, m in C.get('wraps', []):           # burchakni o'rab turuvchi qoplama
    for sx in (1, -1):
        pr, q = corner(poly, sx, ang, front, 0.002)
        lay('burchak', pr, q, M[m], 0.0035, 0.010, 0.015)
fd, zd = C['fuel']
gap('s', [(fd + 0.075 * math.cos(a) * (1 if True else 0), zd + 0.075 * math.sin(a)) for a in [i * math.pi / 12 for i in range(24)]], True, -1, 0.002)

for sx in (1, -1):
    for f, z in C['handles']:
        h = hside(sx, f, z)
        if not h: continue
        n = h[1]; B = basis(n)
        disc_ = disc('tutqich_uya', 0.034, 0.003, h[0] + n * 0.0005, n, M['Tirqish'], 28)
        disc_.scale = (1.35, 0.72, 1)
        o = box('tutqich', (0.19, 0.027, 0.018), h[0] + n * 0.026, M[C.get('handle_m', 'Boyoq')], 0.0085, B, 3)
        for e in (-0.075, 0.075): box('tutqich_oyoq', (0.022, 0.02, 0.03), h[0] + n * 0.012 + B @ Vector((e, 0, 0)), M[C.get('handle_m', 'Boyoq')], 0.004, B)
    # ko'zgu
    f, z = C['mirror']; h = hside(sx, f, z)
    if h:
        p = h[0]; ms = C.get('mirror_s', 1.0)
        box('kozgu_oyoq', (0.09, 0.06, 0.03), p + Vector((sx * 0.03, 0, 0.0)), BLK, 0.012)
        c = p + Vector((sx * 0.125 * ms, -0.02, 0.055 * ms))
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14 if GAME else 28, v_segments=8 if GAME else 16, radius=1)
        for v in bm.verts:
            x, y, zz = v.co
            e = 0.62
            x, y, zz = (math.copysign(abs(t) ** e, t) for t in (x, y, zz))
            y = min(y, 0.32)
            v.co = (x * 0.105 * ms * (1 - 0.12 * zz), y * 0.075 * ms, zz * 0.066 * ms)
        o = mesh_obj('kozgu', bm); o.location = c; o.rotation_euler = (0, 0, -sx * 0.12); setm(o, M[C.get('mirror_m', 'Boyoq')]); smooth(o, 50); DET.append(o)
        bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=32, radius=1, cap_ends=True)
        for v in bm.verts:
            x, zz = (math.copysign(abs(t) ** 0.55, t) for t in (v.co.x, v.co.y))
            v.co = (x * 0.09 * ms, 0.0265 * ms, zz * 0.055 * ms)
        o = mesh_obj('kozgu_shisha', bm); o.location = c; o.rotation_euler = (0, 0, -sx * 0.12); setm(o, M['Xrom']); DET.append(o)
    # yon burilish chirog'i
    if C.get('repeater'):
        f, z = C['repeater']; h = hside(sx, f, z)
        if h:
            o = disc('burilish', 0.016, 0.008, h[0], h[1], M['Burilish_chirogi'], 20, 0.002); o.scale = (1.5, 1, 1)

# spoyler, tom reyllari
if C.get('spoiler'):
    f, z, hw, ln = C['spoiler']
    bm = bmesh.new(); rows = []
    for k in range(-8, 9):
        t = k / 8; y = -f - 0.05 * t * t; x = t * hw; zz = z - 0.045 * abs(t) ** 2.5
        rows.append([bm.verts.new(v) for v in ((x, y, zz), (x, y + ln, zz - 0.012), (x, y + ln, zz - 0.034), (x, y, zz - 0.07))])
    for a, b_ in zip(rows, rows[1:]):
        for i in range(4): bm.faces.new([a[i], a[(i + 1) % 4], b_[(i + 1) % 4], b_[i]])
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj('spoyler', bm); setm(o, M[C.get('spoiler_m', 'Boyoq')])
    b_ = o.modifiers.new('b', 'BEVEL'); b_.width = 0.01; b_.segments = 3; apply_mods(o); smooth(o, 40); DET.append(o)
    if C.get('wing_posts'):                             # qanot tirgaklari (superkar)
        for sx in (1, -1):
            hb = htop(sx * C['wing_posts'], f + ln * 0.5)
            if hb:
                z0 = hb[0].z; box('qanot_tirgak', (0.03, ln * 0.6, z - z0), (sx * C['wing_posts'], -f - ln * 0.5, (z0 + z) / 2 - 0.03), M['Qora_plastik'], 0.006)
if C.get('rails'):
    x, f0, f1, m = C['rails']
    for sx in (1, -1):
        P = []
        for i in range(21):
            t = i / 20; h = htop(sx * x, lerp(f0, f1, t))
            if h: P.append(h[0] + Vector((0, 0, 0.045 * min(1, min(t, 1 - t) * 9))))
        tube('reyl', P, 0.014, M[m])
# artgichlar
wz = C['ws'][0][1] + 0.02
for a, b_ in C.get('wipers', [((0.42, 0.0), (-0.20, 0.05)), ((-0.12, 0.0), (-0.62, 0.06))]):
    P = []
    for t in range(13):
        x = lerp(a[0], b_[0], t / 12); z = wz + lerp(a[1], b_[1], t / 12); h = hfront(x, z)
        if h: P.append(h[0] + h[1] * 0.016)
    if len(P) > 2:
        tube('artgich', P, 0.006, M['Qora_plastik'])
        tube('artgich', [P[0] + Vector((0, -0.05, -0.03)), P[0], P[len(P) // 2] + Vector((0, 0, 0.012))], 0.005, M['Qora_plastik'])
# antenna, egzoz, old yuvgichlar
h = htop(0, C['antenna']) if C.get('antenna') is not None else None
if h: tube('antenna', [h[0], h[0] + Vector((0, 0.10, 0.13)), h[0] + Vector((0, 0.19, 0.25))], 0.0035, BLK); disc('antenna', 0.018, 0.02, h[0], h[1], BLK, 20, 0.006)
if C.get('exhaust'):
    x, z = C['exhaust']; h = hrear(x, z)
    p = Vector((x, -FN - 0.17, c_zb(FN) - 0.005))
    o = lathe('egzoz', [(0.024, 0.09), (0.03, 0.09), (0.03, -0.12)], 0, 0, 0, M['Alyuminiy'], 1, 24)
    o.rotation_euler = (0, 0, math.pi / 2); o.location = p; DET.append(o)
if C.get('spare'):                                      # orqa eshikdagi zapaska (G-klass)
    z, rr = C['spare']; h = hrear(0, z)
    if h:
        n = Vector((0, h[1].y, 0)).normalized()
        disc('zapaska', rr, 0.24, h[0] + n * 0.13, n, M['Rezina'], 40, 0.035)
        disc('zapaska_qopqoq', rr * 0.84, 0.03, h[0] + n * 0.255, n, M[C.get('spare_m', 'Qora_yaltiroq')], 40, 0.01)
        disc('zapaska_halqa', rr * 0.88, 0.02, h[0] + n * 0.25, n, M['Xrom'], 40, 0.004)
for f in C.get('washers', []):
    for sx in (1, -1):
        h = htop(sx * 0.3, f)
        if h: box('yuvgich', (0.03, 0.02, 0.01), h[0] + h[1] * 0.004, BLK, 0.003)


# --- g'ildiraklar ---
def spoke(x, fa, sx, a, r0, r1, w0, w1, d0, d1, th, m):
    """r0->r1 radius, w kenglik, d tashqi siljish"""
    bm = bmesh.new(); rows = []
    for t in ((0, 0.5, 1) if GAME else (0, 0.25, 0.5, 0.75, 1)):
        r = lerp(r0, r1, t); w = lerp(w0, w1, t); d = lerp(d0, d1, t) + 0.012 * math.sin(math.pi * t)
        row = []
        for e, dd in ((-1, -th), (-1, -0.005), (-0.7, 0), (0.7, 0), (1, -0.005), (1, -th)):
            y, z = r * math.cos(a) - e * w / 2 * math.sin(a), r * math.sin(a) + e * w / 2 * math.cos(a)
            row.append(bm.verts.new((x + sx * (d + dd), -fa + y, R_F + z)))
        rows.append(row)
    for p, q in zip(rows, rows[1:]):
        for k in range(6): bm.faces.new([p[k], p[(k + 1) % 6], q[(k + 1) % 6], q[k]])
    bm.faces.new(rows[0]); bm.faces.new(rows[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_obj('sp', bm); setm(o, m); smooth(o, 40); return o


wheels = []
for w in WH:
    x, fa, sx = w['x'], w['fa'], w['sx']; h = C['TW'] / 2; R = RIMR; P = w['parts']
    rim = C['rim']; mm = M[rim.get('m', 'Disk')]
    P.append(lathe('lab', [(R * 1.0, h * 0.80), (R * 1.015, h * 0.90), (R * 0.985, h * 0.93), (R * 0.955, h * 0.86), (R * 0.93, h * 0.55), (R * 0.90, h * 0.3), (R * 0.88, -h * 0.8)], x, fa, R_F, mm, sx))
    P.append(lathe('tub', [(R * 0.9, -h * 0.3), (0.03, -h * 0.35)], x, fa, R_F, M['Disk_qora'], sx, 40))
    n = rim['n']; d1 = h * 0.80; d0 = h * rim.get('hub', 0.72); hr = R * rim.get('hr', 0.24)
    for k in range(n):
        a = math.pi / 2 + 2 * math.pi * k / n
        for s_ in ((0,) if not rim.get('twin') else (-1, 1)):
            P.append(spoke(x, fa, sx, a + s_ * rim.get('twin', 0), hr * 0.7, R * 0.95, rim['w0'], rim['w1'], d0, d1, 0.03, mm))
    P.append(lathe('hub', [(0.0, d0 + 0.008), (hr * 0.5, d0 + 0.008), (hr * 0.95, d0 + 0.004), (hr, d0 - 0.004), (hr, d0 - 0.05)], x, fa, R_F, mm, sx, 40))
    P.append(lathe('cap', [(0.0, d0 + 0.012), (hr * 0.48, d0 + 0.011), (hr * 0.52, d0 + 0.006)], x, fa, R_F, M[rim.get('cap', 'Qora_yaltiroq')], sx, 28))
    for k in range(rim.get('bolts', 5)):
        a = math.pi / 2 + 2 * math.pi * (k + 0.5) / rim.get('bolts', 5)
        o = disc('bolt', 0.008, 0.012, Vector((x + sx * (d0 + 0.004), -fa + hr * 0.74 * math.cos(a), R_F + hr * 0.74 * math.sin(a))), (sx, 0, 0), M['Disk_qora'], 6); DET.remove(o); P.append(o)
    bd = lathe('td', [(0.05, 0.012), (R * 0.78, 0.012), (R * 0.78, -0.012), (0.05, -0.012)], x, fa, R_F, M['Tormoz_disk'], sx, 48)
    cp = box('kal', (0.07, 0.075, 0.15), Vector((x, -fa + R * 0.62, R_F + R * 0.25)), M['Kaliper'], 0.014); DET.remove(cp)
    cp.rotation_euler = (0.38, 0, 0)
    for nm, ob in (('Gildirak_' + w['n'], join(P, 'x')), ('Tormoz_' + w['n'], join([bd, cp], 'y'))):
        ob.name = nm; ob.data.name = nm; activate(ob)
        sc.cursor.location = (x, -fa, R_F); bpy.ops.object.origin_set(type='ORIGIN_CURSOR'); wheels.append(ob)
# politsiya: chiroqli panel, ko'k chiziq
if C.get('police'):
    h = htop(0, -0.30); z = h[0].z; hw = c_gw(Z1) * 0.95
    box('panel', (hw * 2, 0.24, 0.05), (0, 0.30, z + 0.035), BLK, 0.015)
    for sx, mm in ((1, 'Orqa_chiroq'), (-1, 'Kok_chiroq')):
        box('mayoq', (hw * 0.8, 0.20, 0.075), (sx * hw * 0.55, 0.30, z + 0.095), M[mm], 0.02)
    box('mayoq_orta', (hw * 0.26, 0.18, 0.06), (0, 0.30, z + 0.085), M['Xrom'], 0.01)
if GAME:
    bm = bmesh.new(); bm.from_mesh(body.data)
    pi = [i for i, m in enumerate(body.data.materials) if m.name == 'Boyoq'][0]
    dead = set()
    for pr, q in COVER:
        if len(q) < 3: continue
        x0, x1 = min(p[0] for p in q), max(p[0] for p in q); z0, z1 = min(p[1] for p in q), max(p[1] for p in q)
        for f in bm.faces:
            if f.material_index == pi and f.normal.dot(pr.d) > 0.15:
                c = pr.to2(f.calc_center_median())
                if x0 < c[0] < x1 and z0 < c[1] < z1 and inside(c, q): dead.add(f)
    bmesh.ops.delete(bm, geom=list(dead), context='FACES')
    bm.to_mesh(body.data); bm.free()
restore_normals()
for v in ('front', 'rear', 'side', 'face', 'back'): shot({'front': 'st4_detallar', 'rear': 'st5_orqa', 'side': 'st5_yon', 'face': 'st5_yuz', 'back': 'st5_ort'}[v], v)
if GAME:                                                # material bo'yicha uchburchaklar hisobi
    from collections import Counter
    cn = Counter()
    for o in [body] + DET + wheels:
        o.data.calc_loop_triangles()
        for t in o.data.loop_triangles: cn[o.name.split('.')[0]] += 1
    print('[v3] hisob', cn.most_common(12))
if '--fast' in argv: print('[v3] tez rejim, eksportsiz'); sys.exit()

# ======================= 5. YAKUNIY =======================
for o in DET:
    o.data.materials.update() if False else None
body = join([body] + DET, 'Kuzov')
dg = bpy.context.evaluated_depsgraph_get()
tris = 0
for o in sc.objects:
    if o.type == 'MESH' and o.name[0] != '_':
        o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
bpy.ops.object.select_all(action='DESELECT')
for o in sc.objects: o.select_set(o.type == 'MESH' and o.name[0] != '_')
out = os.path.join(OUTD, CID + ('_game.glb' if GAME else '_master.glb'))
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_apply=True, export_yup=True, export_texcoords=False)
sc.render.resolution_x = int(1920 * RES); sc.render.resolution_y = int(1080 * RES)
shot('st5_yakuniy')
print('[v3] uchburchaklar:', tris, out)
