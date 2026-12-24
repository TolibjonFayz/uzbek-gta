# Shahar buyumlari generatori: daraxtlar, ko'cha jihozlari (keyin binolar city_buildings.py da).
# Ishlatish:
#   blender -b --factory-startup --python tools/blender/city.py -- <nom|all> [chiqish papkasi = art/city]
# Keyin:  node tools/pack-blender.js art/city city.pack.gz s
#
# Qoidalar: metrda, yerda (z=0), oldi -Y (o'yinda +Z). Har model bitta mesh.
# Material nomlari: 'glass', 'lamp' (tunda yonadi), 'leaf' (ikki tomonlama), qolganlari o'z rangida.
# 'Col' vertex rangi = pishirilgan soya (AO) va tus ko'paytuvchisi (pack-blender.js rangga ko'paytiradi).
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
from common import reset, material, link, activate, apply_mods, smooth

# LOD rejimi: har model ikki marta quriladi — to'liq va '<nom>_lod' (uzoqdan ko'rinadigan yengil nusxa).
# Yengilida qirra silliqlash yo'q, mayda detallar tashlanadi, silindr/quvurlar kam qirrali.
LOD = False
LOD_MIN = 0.30


def rbox(name, center, size, m, radius=0.03, segs=2, rot=(0, 0, 0)):
    if LOD and max(size) < LOD_MIN: return None
    return common.rbox(name, center, size, m, 0 if LOD else radius, segs, rot)


def cyl(name, center, radius, depth, m, verts=12, axis='X', bevel=0.0):
    if LOD and max(2 * radius, depth) < LOD_MIN: return None
    return common.cyl(name, center, radius, depth, m, min(verts, 8) if LOD else verts, axis, 0 if LOD else bevel)


def join(objs, name):
    return common.join([o for o in objs if o is not None], name)


ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
MODELS = {}


def model(fn):
    MODELS[fn.__name__] = fn
    return fn


_mats = {}
def mat(name, col, rough=0.6, metal=0.0, emit=0.0):
    k = name
    if k not in _mats:
        _mats[k] = material(name, col, rough, metal, emit)
    return _mats[k]


def tube(name, pts, r, m, sides=8, r2=None):
    """silliq quvur: pts — (x, f, z); r -> r2 torayadi"""
    if LOD:
        sides = 4
        if len(pts) > 5: pts = pts[:-1:3] + [pts[-1]]
    P = [Vector((p[0], -p[1], p[2])) for p in pts]
    bm = bmesh.new(); rings = []; prev = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        if prev is None:
            u = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.9 else Vector((1, 0, 0))).normalized()
        else:
            u = (prev - d * prev.dot(d)).normalized()
        prev = u; v = d.cross(u)
        rr = r if r2 is None else r + (r2 - r) * i / max(1, len(P) - 1)
        rings.append([bm.verts.new(p + (u * math.cos(2 * math.pi * k / sides) + v * math.sin(2 * math.pi * k / sides)) * rr) for k in range(sides)])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new([a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); me.materials.append(m); smooth(o, 50)
    return o


def arc(cx, cz, r, a0, a1, n, f=0.0, axis='f'):
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((f, cx + r * math.cos(a), cz + r * math.sin(a)) if axis == 'f' else (cx + r * math.cos(a), f, cz + r * math.sin(a)))
    return out


# ------------------------------------------------------------------ soya pishirish
def bake_ao(o, dist=1.6, rays=40, strength=0.75, ground=True, inset=0.0, lift=0.012):
    """har burchak (corner) uchun ochiqlik: 1 — ochiq, pastroq — burchak/tagida. 'Col' ga yozadi."""
    me = o.data
    vs = [v.co.copy() for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    if ground:
        k = len(vs); s = 60
        vs += [Vector((-s, -s, 0)), Vector((s, -s, 0)), Vector((s, s, 0)), Vector((-s, s, 0))]; ps.append((k, k + 1, k + 2, k + 3))
    tree = BVHTree.FromPolygons(vs, ps)
    rnd = random.Random(7); dirs = []
    for i in range(rays):                       # kosinus taqsimotli yarim sfera
        u, a = (i + 0.5) / rays, i * 2.399963
        r = math.sqrt(u); dirs.append(Vector((r * math.cos(a), r * math.sin(a), math.sqrt(1 - u))))
    if 'Col' in me.color_attributes:
        tint = [tuple(c.color)[:3] for c in me.color_attributes['Col'].data]
        me.color_attributes.remove(me.color_attributes['Col'])
    else:
        tint = None
    ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    cache = {}
    for p in me.polygons:
        n = p.normal
        t = n.orthogonal().normalized(); b = n.cross(t)
        c = p.center
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            key = (vi, round(n.x, 1), round(n.y, 1), round(n.z, 1))
            if key not in cache:
                q = me.vertices[vi].co; k = max(0.06, min(0.42, inset / max(1e-6, (c - q).length))); q = q + (c - q) * k + n * lift
                occ = 0.0
                for d in dirs:
                    h = tree.ray_cast(q, t * d.x + b * d.y + n * d.z, dist)
                    if h[0] is not None: occ += 1 - (h[3] / dist) ** 0.7
                a = 1 - strength * occ / rays
                cache[key] = round(max(0.2, a) * 20) / 20
            a = cache[key]
            tc = tint[li] if tint else (1, 1, 1)
            ca.data[li].color = (a * tc[0], a * tc[1], a * tc[2], 1)
    me.color_attributes.active_color = ca


# ------------------------------------------------------------------ daraxtlar
def tree_build(name, trunk_pts, trunk_r, branches, blobs, leaf, leaf_n, leaf_s, bark, seed, flat=0.55, core=0.86):
    """blobs: [(x, f, z, r)] — barg to'plamlari. Ichida to'q yadro, sirtida minglab emas, yuzlab yirik barg."""
    R = random.Random(seed); leaf_n = int(leaf_n * 1.5); leaf_s *= 0.80
    if LOD:
        branches = []; leaf_n = 46; leaf_s = leaf_s * 2.1
        if name != 'terak': blobs = sorted(blobs, key=lambda b: -b[3])[:5]
    objs = [tube('tana', trunk_pts, trunk_r[0], mat('Postloq_' + name, bark, 0.9), 9, trunk_r[1])]
    for pts, r0, r1 in branches:
        objs.append(tube('shox', pts, r0, mat('Postloq_' + name, bark, 0.9), 6, r1))
    for o in objs:
        for v in o.data.vertices:            # po'stloq notekisligi
            v.co += Vector((noise.noise(v.co * 3.1), noise.noise(v.co * 3.1 + Vector((9, 0, 0))), 0)) * 0.035
    lm = mat('leaf', '#ffffff', 0.8)
    C = Vector((sum(b[0] for b in blobs), -sum(b[1] for b in blobs), sum(b[2] for b in blobs))) / len(blobs)
    z0 = min(b[2] - b[3] for b in blobs); z1 = max(b[2] + b[3] for b in blobs)
    cols = [Vector([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)]) for c in leaf]
    bm = bmesh.new(); lay = bm.loops.layers.float_color.new('Col'); nrm = {}

    def put(face, co_n, col):
        for lp in face.loops:
            lp[lay] = (*col, 1)
        for v in face.verts: nrm[v] = co_n
    for bx, bf, bz, br in blobs:   # yadro
        t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=1 if LOD else 2, radius=br * (0.98 if LOD else core))
        vm = {}
        for v in t.verts:
            p = v.co * (1 + 0.22 * noise.noise(v.co * 1.7 / br + Vector((bx * 3, bz, seed)))); p.z *= 0.9
            vm[v] = bm.verts.new(p + Vector((bx, -bf, bz)))
        for f in t.faces:
            nf = bm.faces.new([vm[v] for v in f.verts])
            c = sum((v.co for v in nf.verts), Vector()) / 3
            h = (c.z - z0) / (z1 - z0)
            put(nf, None, cols[0] * ((0.74 + 0.40 * h) if LOD else (0.58 + 0.30 * h)))
        for v in vm.values(): nrm[v] = (v.co - C).normalized()
        t.free()
    tot = sum(b[3] ** 2 for b in blobs)
    for bx, bf, bz, br in blobs:              # barglar
        c0 = Vector((bx, -bf, bz))
        for _ in range(int(leaf_n * br * br / tot)):
            d = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0.15, 1))).normalized()
            p = c0 + Vector((d.x, d.y, d.z * 0.92)) * br * R.uniform(core * 0.95, 1.12)
            if any((p - Vector((q[0], -q[1], q[2]))).length < q[3] * 0.72 for q in blobs): continue
            out = (d * flat + Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-0.6, 1))) * (1 - flat)).normalized()
            a = out.orthogonal().normalized(); a.rotate(Matrix.Rotation(R.uniform(0, 6.28), 3, out)); b = out.cross(a)
            s = leaf_s * R.uniform(0.7, 1.3)
            q = [p + a * s, p + b * s * 0.62 + out * s * 0.12, p - a * s, p - b * s * 0.62 + out * s * 0.12]
            f = bm.faces.new([bm.verts.new(x) for x in q])
            h = (p.z - z0) / (z1 - z0)
            col = cols[R.randrange(len(cols))] * (0.76 + 0.38 * h) * R.uniform(0.88, 1.12)
            put(f, ((p - C).normalized() * 0.8 + d * 0.5).normalized(), col)
    me = bpy.data.meshes.new('barg')
    bm.verts.index_update(); ns = [None] * len(bm.verts)
    for v in bm.verts: ns[v.index] = nrm.get(v) or Vector((0, 0, 1))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.normals_split_custom_set_from_vertices([tuple(n) for n in ns])
    crown = link(bpy.data.objects.new('barg', me)); me.materials.append(lm)
    # tana soyasi: pastdan yuqoriga oddiy gradient
    tr = join(objs, 'tana')
    ca = tr.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    for lp in tr.data.loops:
        z = tr.data.vertices[lp.vertex_index].co.z
        k = 0.72 + 0.28 * min(1, z / 1.0) - 0.35 * max(0, min(1, (z - z0) / (z1 - z0) * 1.6))
        # ko'cha daraxtlari tanasining pasti oqlangan (ohak) — bizning ko'chalardagidek
        ca.data[lp.index].color = (2.1, 2.2, 2.6, 1) if z < 1.0 and name in ('chinor', 'tut', 'terak') else (k, k, k, 1)
    return join([crown, tr], name)


@model
def chinor():
    R = random.Random(3)
    bl = [(0, 0, 6.0, 1.75), (1.35, 0.3, 5.2, 1.35), (-1.3, 0.5, 5.3, 1.4), (0.3, -1.35, 5.1, 1.35), (-0.3, 1.4, 5.0, 1.3), (0.35, 0.45, 7.0, 1.30), (-0.55, -0.35, 6.7, 1.25), (1.0, -0.8, 6.2, 1.1)]
    br = [([(0, 0, 2.7), (b[0] * 0.5, b[1] * 0.5, 3.8), (b[0] * 0.85, b[1] * 0.85, b[2] - 0.3)], 0.10, 0.035) for b in bl[1:6]]
    return tree_build('chinor', [(0, 0, 0), (0.02, 0, 0.25), (0.05, 0.02, 1.4), (0, 0.05, 2.8), (0, 0, 5.2)], (0.25, 0.09), br, bl,
                      ['#5f9a3e', '#6fae48', '#4f8a38', '#7db84f'], 900, 0.30, '#a89a80', 1)


@model
def terak():
    bl = [(0, 0, 2.6, 0.75), (0.1, 0, 3.7, 0.92), (-0.08, 0.06, 4.9, 1.0), (0.06, -0.05, 6.1, 0.95), (0, 0.04, 7.3, 0.82), (0, 0, 8.4, 0.64), (0, 0, 9.4, 0.42)]
    return tree_build('terak', [(0, 0, 0), (0, 0, 0.3), (0.03, 0, 2), (0, 0, 6), (0, 0, 9)], (0.17, 0.04), [], bl,
                      ['#5c8f3c', '#6b9f45', '#4e8036'], 800, 0.24, '#9a9482', 2, flat=0.7)


@model
def tut():
    bl = [(0, 0, 3.7, 1.55), (1.1, 0.2, 3.3, 1.1), (-1.0, 0.5, 3.35, 1.15), (0.2, -1.1, 3.25, 1.1), (-0.2, 1.1, 3.2, 1.05)]
    br = [([(0, 0, 1.6), (b[0] * 0.6, b[1] * 0.6, 2.3), (b[0] * 0.9, b[1] * 0.9, 3.0)], 0.10, 0.04) for b in bl[1:]]
    return tree_build('tut', [(0, 0, 0), (0.03, 0, 0.2), (0.08, 0.03, 0.9), (0, 0, 1.8), (0, 0, 3.2)], (0.24, 0.10), br, bl,
                      ['#477a30', '#55893a', '#3d6d2b', '#639544'], 750, 0.25, '#6d553c', 4)


@model
def orik():
    bl = [(0, 0, 3.6, 1.35), (1.0, 0.3, 3.2, 1.0), (-0.95, 0.4, 3.3, 1.05), (0.3, -1.0, 3.1, 1.0), (-0.1, 1.0, 3.9, 0.9), (0.5, 0.4, 4.4, 0.8)]
    br = [([(0, 0, 1.3), (b[0] * 0.55, b[1] * 0.55, 2.2), (b[0] * 0.9, b[1] * 0.9, b[2] - 0.2)], 0.09, 0.03) for b in bl[1:]]
    return tree_build('orik', [(0, 0, 0), (0.05, 0, 0.2), (0.1, 0.05, 0.8), (0, 0, 1.5), (0, 0, 3.0)], (0.18, 0.07), br, bl,
                      ['#f3bccb', '#f9d6df', '#eaa3b8', '#fbe9ee'], 850, 0.20, '#54402f', 5)


@model
def archa():
    """igna bargli: qavat-qavat pastga egilgan shoxlar"""
    R = random.Random(6); lm = mat('leaf', '#ffffff', 0.85)
    bm = bmesh.new(); lay = bm.loops.layers.float_color.new('Col'); nr = {}
    cols = [Vector((0.20, 0.38, 0.24)), Vector((0.25, 0.45, 0.28)), Vector((0.17, 0.33, 0.22))]
    H = 7.4; lev = 11 if LOD else 22
    for i in range(lev):
        t = i / (lev - 1); z = 0.9 + (H - 1.0) * t; rr = 1.75 * (1 - t) ** 0.85 + 0.10; n = max(4, int((6 if LOD else 26) * (1 - t) + (4 if LOD else 6)))
        for k in range(n):
            a = 2 * math.pi * (k + R.random() * 0.6) / n + i * 0.7; d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0))
            L = rr * R.uniform(0.85, 1.12); w = (0.40 + L * 0.40) if LOD else (0.09 + L * 0.13); drop = 0.25 + L * 0.28
            p0 = Vector((0, 0, z + 0.12)); p1 = p0 + d * L * 0.55 - Vector((0, 0, drop * 0.35)); p2 = p0 + d * L - Vector((0, 0, drop))
            c = cols[R.randrange(3)] * R.uniform(0.85, 1.15)
            for q, k0 in (([p0, p1 - s * w - Vector((0, 0, w * 0.5)), p1], 0.55), ([p0, p1, p1 + s * w - Vector((0, 0, w * 0.5))], 0.55),
                          ([p1 - s * w - Vector((0, 0, w * 0.5)), p2, p1], 1.05), ([p1, p2, p1 + s * w - Vector((0, 0, w * 0.5))], 1.05)):
                f = bm.faces.new([bm.verts.new(x) for x in q])
                for lp in f.loops:
                    e = 0.5 + 0.75 * min(1, Vector((lp.vert.co.x, lp.vert.co.y, 0)).length / max(rr, 0.3)); lp[lay] = (*(c * e), 1)
                    nr[lp.vert] = (d * 0.8 + Vector((0, 0, 0.7))).normalized()
    me = bpy.data.meshes.new('igna'); bm.verts.index_update(); ns = [None] * len(bm.verts)
    for v in bm.verts: ns[v.index] = tuple(nr[v])
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.normals_split_custom_set_from_vertices(ns)
    o = link(bpy.data.objects.new('igna', me)); me.materials.append(lm)
    tr = tube('tana', [(0, 0, 0), (0, 0, 1.5), (0, 0, H - 0.2)], 0.17, mat('Postloq_archa', '#5b4532', 0.9), 8, 0.02)
    ca = tr.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
    for d_ in ca.data: d_.color = (0.8, 0.8, 0.8, 1)
    return join([o, tr], 'archa')


@model
def buta():
    bl = [(0, 0, 0.45, 0.55), (0.5, 0.05, 0.38, 0.42), (-0.48, -0.05, 0.40, 0.45), (0.1, 0.35, 0.36, 0.38)]
    return tree_build('buta', [(0, 0, 0), (0, 0, 0.3)], (0.05, 0.03), [], bl, ['#4f8637', '#5f9742', '#437630'], 260, 0.13, '#5b4532', 8)


# ------------------------------------------------------------------ ko'cha jihozlari
@model
def chiroq():
    """ko'cha chirog'i: boshi oldinga (+f) 1.7 m chiqqan, LED panel balandligi 6.8 m"""
    P = mat('Ustun', '#4a5057', 0.45, 0.6); D = mat('Asos', '#33383d', 0.6)
    o = [cyl('asos', (0, 0, 0.10), 0.24, 0.20, D, 16, 'Z', 0.02), cyl('asos2', (0, 0, 0.55), 0.15, 0.9, D, 12, 'Z', 0.02),
         rbox('eshikcha', (0, 0.145, 0.62), (0.11, 0.02, 0.34), P, 0.006, 1),
         tube('ustun', [(0, 0, 0.9), (0, 0, 3), (0, 0, 5.6)] + [(0, 0.0 + 1.1 * (1 - math.cos(math.radians(a))), 5.6 + 1.25 * math.sin(math.radians(a))) for a in range(12, 85, 12)] + [(0, 1.25, 6.88)], 0.095, P, 10, 0.045),
         cyl('halqa', (0, 0, 0.98), 0.125, 0.07, D, 12, 'Z', 0.01)]
    o += [rbox('bosh', (0, 1.72, 6.90), (0.34, 0.95, 0.10), P, 0.04, 3), rbox('qovurga', (0, 1.55, 6.96), (0.20, 0.45, 0.07), D, 0.02, 1),
          rbox('led', (0, 1.76, 6.843), (0.26, 0.74, 0.03), mat('lamp', '#fff1cf', 0.3, 0, 1.0), 0.008, 1)]
    # bayroqcha kronshteyni va gul savati (Toshkent ko'chalaridagidek)
    o += [tube('kron', [(0, 0, 4.1), (0.55, 0, 4.1)], 0.018, D, 6), tube('kron', [(0, 0, 3.2), (0.55, 0, 3.2)], 0.018, D, 6),
          rbox('bayroq1', (0.31, 0, 3.92), (0.42, 0.012, 0.28), mat('Bayroq_kok', '#1ea3c9'), 0.002, 1), rbox('bayroq2', (0.31, 0, 3.65), (0.42, 0.012, 0.24), mat('Bayroq_oq', '#f2f4f3'), 0.002, 1),
          rbox('bayroq3', (0.31, 0, 3.38), (0.42, 0.012, 0.28), mat('Bayroq_yashil', '#2fae4e'), 0.002, 1)]
    return join(o, 'chiroq')


@model
def svetofor():
    """tana: lampalar o'yinda alohida (z = 5.65 / 5.2 / 4.75), old va orqa tomonga qaraydi"""
    P = mat('Ustun', '#4a5057', 0.45, 0.6); D = mat('Korpus', '#1b1d1f', 0.5); Y = mat('Hoshiya', '#e8e9e6', 0.5)
    o = [cyl('asos', (0, 0, 0.12), 0.26, 0.24, D, 16, 'Z', 0.02), tube('ustun', [(0, 0, 0.2), (0, 0, 2), (0, 0, 6.1)], 0.11, P, 12, 0.085),
         cyl('qalpoq', (0, 0, 6.12), 0.10, 0.06, D, 12, 'Z', 0.015)]
    for sf in (1, -1):
        o += [rbox('hoshiya', (0, sf * 0.17, 5.2), (0.66, 0.02, 1.70), Y, 0.05, 2), rbox('orqa', (0, sf * 0.185, 5.2), (0.60, 0.02, 1.64), D, 0.04, 2),
              rbox('korpus', (0, sf * 0.26, 5.2), (0.42, 0.16, 1.44), D, 0.05, 3)]
        for z in (5.65, 5.2, 4.75):          # soyabonlar
            bm = bmesh.new(); n = 12; rows = []
            for f, r in ((0.33, 0.185), (0.56, 0.185)):
                rows.append([bm.verts.new((r * math.cos(math.radians(-15 + 210 * k / n)), -sf * f, z + r * math.sin(math.radians(-15 + 210 * k / n)))) for k in range(n + 1)])
            for k in range(n): bm.faces.new([rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]])
            me = bpy.data.meshes.new('soyabon'); bm.to_mesh(me); bm.free(); s = link(bpy.data.objects.new('soyabon', me)); me.materials.append(D)
            m = s.modifiers.new('s', 'SOLIDIFY'); m.thickness = 0.014; apply_mods(s); o.append(s)
        o.append(rbox('kron', (0, sf * 0.12, 5.2), (0.10, 0.12, 0.9), P, 0.02, 1))
    # piyoda svetofori va tugma
    o += [rbox('piyoda', (0.24, 0, 3.0), (0.26, 0.30, 0.56), D, 0.04, 2), rbox('piyoda_q', (0.375, 0, 3.12), (0.012, 0.20, 0.20), mat('Piyoda_qizil', '#7a1c18'), 0.01, 1),
          rbox('piyoda_y', (0.375, 0, 2.87), (0.012, 0.20, 0.20), mat('Piyoda_yashil', '#1f7a3c'), 0.01, 1),
          rbox('tugma', (0, 0.13, 1.15), (0.12, 0.06, 0.20), mat('Tugma', '#f2c230'), 0.015, 2)]
    return join(o, 'svetofor')


@model
def skameyka():
    W = mat('Yogoch', '#9a6a3c', 0.7); W2 = mat('Yogoch2', '#8a5c32', 0.7); I = mat('Chuyan', '#26292c', 0.5, 0.5)
    o = []
    for i in range(4): o.append(rbox('orindiq', (0, 0.17 - i * 0.115, 0.455), (1.80, 0.095, 0.040), W if i % 2 else W2, 0.010, 2))
    for i in range(3): o.append(rbox('suyanchiq', (0, -0.275 - i * 0.030, 0.60 + i * 0.125), (1.80, 0.034, 0.100), W2 if i % 2 else W, 0.010, 2, (math.radians(-14), 0, 0)))
    for sx in (-0.74, 0.74):
        o += [tube('oyoq', [(sx, 0.24, 0.0), (sx, 0.19, 0.20), (sx, 0.20, 0.42), (sx, -0.20, 0.42), (sx, -0.27, 0.62), (sx, -0.36, 0.93)], 0.022, I, 7),
              tube('oyoq2', [(sx, -0.30, 0.0), (sx, -0.22, 0.20), (sx, -0.20, 0.42)], 0.022, I, 7),
              tube('tirsak', [(sx, 0.20, 0.42), (sx, 0.25, 0.60), (sx, 0.16, 0.67), (sx, -0.10, 0.66), (sx, -0.29, 0.68)], 0.018, I, 7),
              cyl('tovon', (sx, 0.24, 0.015), 0.045, 0.03, I, 10, 'Z'), cyl('tovon', (sx, -0.30, 0.015), 0.045, 0.03, I, 10, 'Z')]
    return join(o, 'skameyka')


@model
def urna():
    I = mat('Chuyan', '#26292c', 0.5, 0.5); G = mat('Urna', '#3c6b52', 0.55)
    o = [cyl('asos', (0, 0, 0.03), 0.20, 0.06, I, 16, 'Z', 0.01), cyl('ichi', (0, 0, 0.44), 0.185, 0.74, G, 18, 'Z', 0.015), cyl('halqa', (0, 0, 0.82), 0.225, 0.05, I, 18, 'Z', 0.012), cyl('halqa2', (0, 0, 0.14), 0.215, 0.04, I, 18, 'Z', 0.01),
         cyl('ogiz', (0, 0, 0.846), 0.165, 0.012, mat('Ichi_qora', '#0b0c0d'), 16, 'Z')]
    for k in range(18):
        a = 2 * math.pi * k / 18; o.append(rbox('reyka', (0.205 * math.cos(a), -0.205 * math.sin(a), 0.48), (0.018, 0.034, 0.64), I, 0.004, 1, (0, 0, a)))
    return join(o, 'urna')


@model
def bekat():
    """avtobus bekati: 5.6 x 1.9 m, ochiq tomoni oldinga (+f)"""
    P = mat('Bekat_ramka', '#3a4148', 0.4, 0.5); W = mat('Yogoch', '#9a6a3c', 0.7); T = mat('Bekat_tom', '#e9ebec', 0.5); B = mat('Bekat_kok', '#1479b8', 0.5)
    o = [rbox('asos', (0, 0, 0.06), (5.9, 2.1, 0.12), mat('Plita', '#b4b1a9', 0.9), 0.03, 2)]
    for sx in (-2.7, -0.9, 0.9, 2.7): o.append(rbox('ustun', (sx, -0.82, 1.35), (0.08, 0.10, 2.5), P, 0.012, 1))
    for sx in (-2.7, 2.7): o += [tube('tirgak', [(sx, -0.80, 2.05), (sx, -0.3, 2.42), (sx, 0.55, 2.60)], 0.03, P, 8)]
    o += [rbox('tom', (0, 0.05, 2.68), (6.0, 2.2, 0.11), T, 0.05, 3), rbox('tom_hoshiya', (0, 1.14, 2.68), (6.02, 0.05, 0.22), B, 0.02, 2), rbox('tom_yon', (3.0, 0.05, 2.68), (0.05, 2.2, 0.20), B, 0.02, 2), rbox('tom_yon', (-3.0, 0.05, 2.68), (0.05, 2.2, 0.20), B, 0.02, 2),
          rbox('chiroq', (0, 0.1, 2.61), (4.6, 0.14, 0.03), mat('lamp', '#fff1cf', 0.3, 0, 1.0), 0.008, 1)]
    for a, b in ((-2.62, -0.98), (-0.82, 0.82), (0.98, 2.62)):
        o += [rbox('oyna', ((a + b) / 2, -0.82, 1.38), (b - a, 0.016, 1.95), mat('glass', '#9fc4d8', 0.05), 0.004, 1), rbox('ramka_t', ((a + b) / 2, -0.82, 2.38), (b - a, 0.05, 0.05), P, 0.008, 1), rbox('ramka_p', ((a + b) / 2, -0.82, 0.38), (b - a, 0.05, 0.05), P, 0.008, 1)]
    # yon reklama qutisi
    o += [rbox('reklama', (2.72, 0.05, 1.42), (0.14, 1.24, 1.92), P, 0.03, 2), rbox('afisha', (2.795, 0.05, 1.42), (0.01, 1.08, 1.72), mat('Afisha', '#f1b83a', 0.4), 0.004, 1), rbox('afisha2', (2.645, 0.05, 1.42), (0.01, 1.08, 1.72), mat('Afisha2', '#2aa7a0', 0.4), 0.004, 1),
          rbox('afisha_tasma', (2.802, 0.05, 1.05), (0.008, 1.08, 0.38), mat('Afisha_oq', '#f7f5ee', 0.4), 0.002, 1)]
    for i in range(3): o.append(rbox('orindiq', (-0.8, -0.40 - i * 0.13, 0.56), (3.1, 0.11, 0.045), W, 0.012, 2))
    for sx in (-2.1, -0.8, 0.5): o.append(rbox('orindiq_oyoq', (sx, -0.53, 0.33), (0.06, 0.34, 0.42), P, 0.012, 1))
    # yo'nalish belgisi
    o += [cyl('belgi_ustun', (-3.35, 0.75, 1.45), 0.035, 2.9, P, 10, 'Z'), rbox('belgi', (-3.35, 0.75, 2.62), (0.56, 0.05, 0.56), B, 0.06, 3), rbox('belgi_a', (-3.35, 0.782, 2.66), (0.34, 0.01, 0.24), mat('Afisha_oq', '#f7f5ee'), 0.03, 2), rbox('jadval', (-3.35, 0.78, 1.62), (0.40, 0.03, 0.60), mat('Afisha_oq', '#f7f5ee'), 0.02, 2)]
    return join(o, 'bekat')


def archacha(x, f, z, h=1.05, r=0.27, n=(10, 7)):
    """tuvakdagi kesilgan archa (konus, qirralari notekis)"""
    R = random.Random(int(x * 10) + 3); bm = bmesh.new(); a, b = (6, 3) if LOD else n; rings = []
    for j in range(b):
        t = j / b; rr = r * (0.75 + 0.6 * t if t < 0.25 else 1.0 - (t - 0.25) * 1.12)
        rings.append([bm.verts.new((x + rr * R.uniform(0.9, 1.1) * math.cos(6.283 * k / a), -f + rr * R.uniform(0.9, 1.1) * math.sin(6.283 * k / a), z + h * t + R.uniform(-0.02, 0.02))) for k in range(a)])
    top = bm.verts.new((x, -f, z + h))
    for p, q in zip(rings, rings[1:]):
        for k in range(a): bm.faces.new([p[k], p[(k + 1) % a], q[(k + 1) % a], q[k]])
    for k in range(a): bm.faces.new([rings[-1][k], rings[-1][(k + 1) % a], top])
    me = bpy.data.meshes.new('archacha'); bm.to_mesh(me); bm.free(); o = link(bpy.data.objects.new('archacha', me)); me.materials.append(mat('Archacha', '#4b7a3a', 0.9))
    return o


@model
def kiosk():
    """7 x 5 x 4 m do'kon-kiosk; rangli qism 'paint' (brend rangi), viveska matni o'yinda qo'yiladi (y = 5)"""
    W = mat('Devor', '#e4ddcf', 0.8); D = mat('Ramka', '#2e3338', 0.45, 0.3); C = mat('paint', '#d81f26', 0.5); S = mat('Sokol', '#8d877c', 0.9); K = mat('Kafel', '#cfc7b6', 0.7)
    o = [rbox('sokol', (0, 0, 0.18), (7.1, 5.1, 0.36), S, 0.03, 2), rbox('pol', (0, 0, 0.37), (6.8, 4.8, 0.02), K, 0)]
    o += [rbox('orqa', (0, -2.40, 2.2), (7.0, 0.2, 3.7), W, 0.02, 1), rbox('yon', (-3.40, 0, 2.2), (0.2, 5.0, 3.7), W, 0.02, 1), rbox('yon', (3.40, 0, 2.2), (0.2, 5.0, 3.7), W, 0.02, 1),
          rbox('peshtoq', (0, 2.40, 3.55), (7.0, 0.2, 1.0), W, 0.02, 1), rbox('tom', (0, 0, 4.12), (7.5, 5.5, 0.22), D, 0.05, 2), rbox('parapet', (0, 2.62, 4.34), (7.4, 0.12, 0.30), C, 0.03, 2)]
    # vitrina: 3 bo'lim + eshik
    for a, b, door in ((-3.25, -1.35, 0), (-1.35, 0.55, 0), (0.55, 1.85, 1), (1.85, 3.25, 0)):
        w = b - a; cx = (a + b) / 2; z0 = 0.38 if door else 0.75
        o += [rbox('oyna', (cx, 2.40, (z0 + 3.05) / 2), (w - 0.08, 0.02, 3.05 - z0), mat('glass', '#9fc4d8', 0.05), 0, 1), rbox('rom', (a, 2.41, 1.72), (0.08, 0.12, 2.70), D, 0.012, 1), rbox('rom', (cx, 2.41, 3.05), (w, 0.12, 0.08), D, 0.012, 1)]
        if door: o += [rbox('tutqich', (b - 0.22, 2.50, 1.45), (0.04, 0.05, 0.75), mat('Xrom', '#c9ced3', 0.2, 0.9), 0.015, 2), rbox('ostona', (cx, 2.75, 0.20), (w + 0.3, 0.6, 0.16), S, 0.03, 2)]
        else: o.append(rbox('tag_devor', (cx, 2.40, 0.56), (w, 0.16, 0.40), C, 0.015, 1))
    o.append(rbox('rom', (3.25, 2.41, 1.72), (0.08, 0.12, 2.70), D, 0.012, 1))
    # yo'l-yo'l ayvon (soyabon)
    n = 14
    for i in range(n):
        x = -3.4 + 6.8 * (i + 0.5) / n
        o.append(rbox('ayvon', (x, 3.05, 3.02), (6.8 / n + 0.002, 1.30, 0.035), C if i % 2 else mat('Ayvon_oq', '#f6f3ea', 0.7), 0, 1, (math.radians(16), 0, 0)))
        o.append(rbox('ayvon_cheti', (x, 3.68, 2.74), (6.8 / n + 0.002, 0.03, 0.22), C if i % 2 else mat('Ayvon_oq', '#f6f3ea', 0.7), 0.008, 1))
    # ichida: javonlar, peshtaxta, mahsulotlar
    R = random.Random(2); pal = ['#d9482b', '#e8a52c', '#3f8f4f', '#2f6fb0', '#f0e4c4', '#8c3f7a']
    for z in (0.9, 1.5, 2.1, 2.7):
        o.append(rbox('javon', (0, -2.05, z), (6.2, 0.42, 0.04), mat('Javon', '#f2efe8'), 0, 1)); x = -3.0
        while x < 2.95:
            w = R.uniform(0.14, 0.34); h = R.uniform(0.22, 0.44); i = R.randrange(6); o.append(rbox('mahsulot', (x + w / 2, -2.02, z + 0.02 + h / 2), (w * 0.92, 0.26, h), mat('Mahsulot%d' % i, pal[i]), 0, 1)); x += w + 0.03
    o += [rbox('peshtaxta', (-1.4, 0.8, 0.87), (3.2, 0.7, 1.0), mat('Peshtaxta', '#a87444', 0.6), 0.03, 2), rbox('peshtaxta_ust', (-1.4, 0.8, 1.39), (3.3, 0.8, 0.05), D, 0.015, 2), rbox('kassa', (-0.4, 0.8, 1.56), (0.36, 0.34, 0.28), D, 0.03, 2),
          rbox('shift_chiroq', (0, 0, 3.98), (4.5, 0.35, 0.05), mat('lamp', '#fff1cf', 0.3, 0, 1.0), 0.01, 1)]
    # tashqarida: konditsioner, gul tuvaklari
    o += [rbox('kond', (3.62, -1.2, 3.0), (0.34, 0.85, 0.60), mat('Kond', '#dfe2e3', 0.5), 0.03, 2), cyl('kond_v', (3.80, -1.3, 3.0), 0.20, 0.02, D, 16, 'X')]
    for sx in (-3.1, 3.1): o += [cyl('tuvak', (sx, 3.15, 0.28), 0.30, 0.56, mat('Tuvak', '#b86b44', 0.8), 14, 'Z', 0.03), cyl('tuproq', (sx, 3.15, 0.555), 0.25, 0.02, mat('Tuproq', '#3b2c20'), 12, 'Z'), archacha(sx, 3.15, 0.56)]
    return join(o, 'kiosk')


@model
def metro():
    """metro kirishi: shisha tomli pavilyon va pastga tushadigan zina; 6 x 4 m, ochiq tomoni +f"""
    G = mat('Granit', '#8e8f93', 0.5); G2 = mat('Granit2', '#c8c5bd', 0.6); P = mat('Metro_ramka', '#cfd4d8', 0.3, 0.8); D = mat('Ichi_qora', '#0b0c0d'); B = mat('Metro_kok', '#1450a0', 0.4); W = mat('Afisha_oq', '#f7f5ee')
    o = [rbox('taglik', (0, 0, 0.05), (6.4, 4.4, 0.10), G2, 0.02, 1)]
    for sx in (-2.75, 2.75): o += [rbox('devor', (sx, 0, 0.60), (0.42, 4.2, 1.1), G, 0.05, 2), rbox('devor_ust', (sx, 0, 1.18), (0.52, 4.3, 0.08), G2, 0.02, 2)]
    o += [rbox('orqa', (0, -1.95, 0.60), (5.6, 0.42, 1.1), G, 0.05, 2), rbox('orqa_ust', (0, -1.95, 1.18), (5.7, 0.52, 0.08), G2, 0.02, 2)]
    o.append(rbox('chuqur', (0, -0.1, 0.112), (4.9, 3.4, 0.02), D, 0))
    for i in range(7): o.append(rbox('zina', (0, 1.85 - i * 0.30, 0.42 - i * 0.045), (4.9, 0.29, 0.05), G2 if i % 2 else G, 0.01, 1))
    o.append(tube('tutqich', [(0, 1.8, 1.35), (0, 0.6, 1.20), (0, -0.9, 0.75)], 0.03, P, 8))
    for f in (1.7, 0.6): o.append(cyl('tutqich_u', (0, f, 0.85), 0.022, 0.9, P, 8, 'Z'))
    rib = []
    for f in (-2.0, -1.0, 0.0, 1.0, 2.0):       # kamar shaklidagi tom qovurg'alari
        rib.append([(3.0 * math.cos(math.radians(a)), f, 1.75 + 1.75 * math.sin(math.radians(a))) for a in range(0, 181, 15)])
        o.append(tube('qovurga', [(3.0, f, 1.2)] + rib[-1] + [(-3.0, f, 1.2)], 0.05, P, 8))
    bm = bmesh.new(); vs = [[bm.verts.new((p[0], -p[1], p[2])) for p in r] for r in rib]
    for a, b in zip(vs, vs[1:]):
        for k in range(len(a) - 1): bm.faces.new([a[k], a[k + 1], b[k + 1], b[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('shisha'); bm.to_mesh(me); bm.free(); s = link(bpy.data.objects.new('shisha', me)); me.materials.append(mat('glass', '#9fc4d8', 0.05)); smooth(s, 40); o.append(s)
    for k in (3, 6, 9): o.append(tube('bogich', [r[k] for r in rib], 0.028, P, 6))
    for sx in (-2.95, 2.95): o.append(rbox('yon_shisha', (sx, 0, 1.50), (0.02, 3.9, 0.55), mat('glass', '#9fc4d8', 0.05), 0, 1))
    o += [rbox('lavha', (0, 2.12, 3.05), (4.6, 0.10, 0.80), B, 0.05, 3), cyl('stela', (3.7, 1.8, 2.0), 0.06, 4.0, P, 10, 'Z'), rbox('stela_b', (3.7, 1.8, 4.2), (1.0, 0.16, 1.0), B, 0.10, 4)]
    for sf in (1, -1):                          # M harfi
        q = [(-0.30, -0.28), (-0.30, 0.30), (0.0, -0.12), (0.30, 0.30), (0.30, -0.28)]
        o.append(tube('M', [(3.7 + a, 1.8 + sf * 0.09, 4.2 + b) for a, b in q], 0.05, W, 6))
    return join(o, 'metro')


@model
def gulzor():
    """dumaloq granit gulzor: lola va rayhonlar"""
    R = random.Random(9); G = mat('Granit2', '#c8c5bd', 0.6)
    o = [cyl('devor', (0, 0, 0.24), 1.60, 0.48, G, 28, 'Z', 0.04), cyl('ust', (0, 0, 0.49), 1.68, 0.07, mat('Granit', '#8e8f93', 0.5), 28, 'Z', 0.02), cyl('tuproq', (0, 0, 0.53), 1.42, 0.02, mat('Tuproq', '#3b2c20'), 24, 'Z')]
    bm = bmesh.new(); lay = bm.loops.layers.float_color.new('Col')
    rings = [(1.25, 30, (0.95, 0.78, 0.22)), (0.95, 24, (0.86, 0.16, 0.18)), (0.62, 16, (0.98, 0.96, 0.92)), (0.28, 8, (0.86, 0.16, 0.18))]
    for rr, n, c in rings:
        for k in range(n):
            a = 2 * math.pi * k / n + R.uniform(-0.05, 0.05); p = Vector((rr * math.cos(a), rr * math.sin(a), 0.53)); h = R.uniform(0.24, 0.34)
            for j in range(3):                   # barglar
                b = R.uniform(0, 6.28); d = Vector((math.cos(b), math.sin(b), 0)); s = Vector((-d.y, d.x, 0)) * 0.035
                f = bm.faces.new([bm.verts.new(x) for x in (p - s, p + s, p + d * 0.10 + Vector((0, 0, h * 0.8)))])
                for lp in f.loops: lp[lay] = (0.30, 0.52, 0.22, 1)
            t = p + Vector((0, 0, h))
            for j in range(5):                   # gulbarglar
                b = 2 * math.pi * j / 5; d = Vector((math.cos(b), math.sin(b), 0)); s = Vector((-d.y, d.x, 0)) * 0.045
                f = bm.faces.new([bm.verts.new(x) for x in (t, t + d * 0.055 - s + Vector((0, 0, 0.05)), t + d * 0.05 + Vector((0, 0, 0.13)), t + d * 0.055 + s + Vector((0, 0, 0.05)))])
                for lp in f.loops: q = R.uniform(0.85, 1.1); lp[lay] = (c[0] * q, c[1] * q, c[2] * q, 1)
    me = bpy.data.meshes.new('gul'); bm.to_mesh(me); bm.free(); g = link(bpy.data.objects.new('gul', me)); me.materials.append(mat('leaf', '#ffffff'))
    return join(o + [g], 'gulzor')


NO_AO = {'chinor', 'terak', 'tut', 'orik', 'archa', 'buta'}


def export(o, path):
    activate(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                              export_texcoords=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False)


NO_LOD = {'skameyka', 'urna', 'gulzor', 'buta'}      # uzoqdan ko'rinmaydi


def run(models, no_ao=(), no_lod=()):
    global LOD
    a = sys.argv[sys.argv.index('--') + 1:]
    out = a[1] if len(a) > 1 else os.path.join(ROOT, 'art', 'city')
    os.makedirs(out, exist_ok=True)
    for n in (list(models) if a[0] == 'all' else a[0].split(',')):
        rep = []
        for lod in ((False,) if n in no_lod else (False, True)):
            LOD = lod; reset(); _mats.clear()
            o = models[n]()
            if n not in no_ao: fill_missing_tint(o); bake_ao(o, rays=24 if lod else 40, inset=0.45 if o.get('tint') else 0.0, strength=0.5 if o.get('tint') else 0.75, lift=0.08 if o.get('tint') else 0.012)
            ca = o.data.color_attributes; i = ca.find('Col'); ca.active_color_index = i; ca.render_color_index = i
            o.data.calc_loop_triangles(); rep.append(len(o.data.loop_triangles))
            dim = [round(x, 2) for x in o.dimensions]
            export(o, os.path.abspath(os.path.join(out, n + ('_lod' if lod else '') + '.glb')))
        print('[city]', n, ' / LOD '.join(map(str, rep)), 'uchburchak', dim)


def fill_missing_tint(o):
    """join() rangsiz qismlarga 0 (qora) yoki 1 qo'yadi — 'leaf' bo'lmagan yuzlarda oq bo'lsin"""
    if 'Col' not in o.data.color_attributes or o.get('tint'): return
    ca = o.data.color_attributes['Col']; ms = o.data.materials
    for p in o.data.polygons:
        if ms[p.material_index].name != 'leaf':
            for li in p.loop_indices: ca.data[li].color = (1, 1, 1, 1)


if __name__ == '__main__':
    run(MODELS, NO_AO, NO_LOD)
