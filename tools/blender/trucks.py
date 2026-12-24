# Yuk mashinalari generatori (v3 darajasida): fura (shatakchi 6x4) va betonovoz (6x4, aylanuvchi baraban).
# Ishlatish:
#   blender -b --factory-startup --python tools/blender/trucks.py -- <fura|betonovoz> <chiqish.glb>
# Keyin o'yinga:  import_named.py -- <chiqish.glb> art/<id>.glb 16000 --v3   (v3game.sh bilan bir xil)
# O'lchamlar metrda, oldi -Y, chap +X, yerda (z=0). Kuzov bitta obyekt, g'ildiraklar Gildirak_old_chap ... nomlarida,
# materiallar import_named kalitlariga mos (Boyoq -> o'yin rangi, Oyna, Fara_chirogi, Orqa_chiroq).
import bpy, bmesh, sys, math
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
KIND, OUT = argv[0], argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def mat(name, color, rough=0.5, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    c = tuple(int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    c = tuple(v ** 2.2 for v in c) + (1,)
    b.inputs['Base Color'].default_value = c; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = emit
    return m


PAINT = {'fura': '#2e7fc0', 'betonovoz': '#f2b705'}[KIND]
M = {k: mat(k, *v) for k, v in {
    'Boyoq': (PAINT, 0.3, 0.3), 'Oyna': ('#1b222b', 0.05, 0.2), 'Qora_plastik': ('#1e2023', 0.65),
    'Qora_yaltiroq': ('#0d0e10', 0.15), 'Xrom': ('#d9dde2', 0.1, 1.0), 'Alyuminiy': ('#b9bec4', 0.3, 0.9),
    'Toq_xrom': ('#6a7076', 0.25, 0.9), 'Kumush': ('#8f9296', 0.35, 0.6), 'Rama': ('#24272b', 0.55, 0.3),
    'Fara_chirogi': ('#f4f2ea', 0.1, 0.0, 0.9), 'Orqa_chiroq': ('#c01414', 0.25, 0.0, 0.6),
    'Burilish_chirogi': ('#ff9a1f', 0.3, 0.0, 1.5), 'Rezina': ('#191a1c', 0.85), 'Disk': ('#c9ced4', 0.25, 1.0),
    'Raqam_foni': ('#f6f6f2', 0.5), 'Raqam_harf': ('#111111', 0.5), 'Tirqish': ('#08090a', 0.8),
    'Baraban_chiziq': ('#2a2d31', 0.5), 'Oq': ('#eceeef', 0.4)}.items()}

BODY = []     # kuzov qismlari (oxirida bitta obyektga qo'shiladi)


def link(o):
    sc.collection.objects.link(o); return o


def obj_from_bm(name, bm, m):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new(name, me)); o.data.materials.append(m); return o


def apply_mods(o):
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)


def box(name, size, loc, m, bev=0.02, seg=2, keep=True, rot=None):
    """size=(x, f, z) — eni, bo'yi, balandligi; loc=(x, f, z) markaz (f — oldinga)"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    o = obj_from_bm(name, bm, m)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = seg; b.limit_method = 'ANGLE'; apply_mods(o)
    if rot: o.rotation_euler = rot
    o.location = (loc[0], -loc[1], loc[2])
    if keep: BODY.append(o)
    return o


def cyl(name, r, depth, loc, axis, m, seg=32, bev=0.0, keep=True, r2=None):
    """axis: 'x' (ko'ndalang), 'f' (bo'ylama), 'z' (tik); r2 — konus uchun ikkinchi radius"""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=depth)
    o = obj_from_bm(name, bm, m)
    if bev:
        b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2; b.limit_method = 'ANGLE'; apply_mods(o)
    o.rotation_euler = {'x': (0, math.pi / 2, 0), 'f': (math.pi / 2, 0, 0), 'z': (0, 0, 0)}[axis]
    o.location = (loc[0], -loc[1], loc[2])
    for p in o.data.polygons: p.use_smooth = True
    if keep: BODY.append(o)
    return o


def lathe(name, prof, a, b, m, seg=40, keep=True):
    """prof: [(radius, t)] t∈[0,1] a->b o'qi bo'ylab; a, b — (x, f, z) nuqtalar"""
    A = Vector((a[0], -a[1], a[2])); Bv = Vector((b[0], -b[1], b[2])); d = Bv - A; L = d.length; d.normalize()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    u = d.cross(up).normalized(); v = d.cross(u)
    bm = bmesh.new(); rings = []
    for r, t in prof:
        rings.append([bm.verts.new(A + d * (t * L) + (u * math.cos(2 * math.pi * k / seg) + v * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
    for p, q in zip(rings, rings[1:]):
        for k in range(seg): bm.faces.new([p[k], p[(k + 1) % seg], q[(k + 1) % seg], q[k]])
    if prof[0][0] > 1e-4: bm.faces.new(list(reversed(rings[0])))
    if prof[-1][0] > 1e-4: bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm(name, bm, m)
    for p in o.data.polygons: p.use_smooth = True
    if keep: BODY.append(o)
    return o


def tube(name, pts, r, m, seg=10, keep=True):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p[0], -p[1], p[2], 1)
    o = link(bpy.data.objects.new(name, cu)); cu.materials.append(m)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o.select_set(False)
    if keep: BODY.append(o)
    return o


def text(s, size, loc, rot, m, keep=True):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = 0.002
    f = 'C:/Windows/Fonts/arialbd.ttf'
    try: cu.font = bpy.data.fonts.load(f, check_existing=True)
    except Exception: pass
    o = link(bpy.data.objects.new('yozuv', cu)); cu.materials.append(m); o.rotation_euler = rot; o.location = (loc[0], -loc[1], loc[2])
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o.select_set(False)
    if keep: BODY.append(o)
    return o


def wheel(nm, x, f, R, w, dual=False):
    """g'ildirak (yoki qo'sh g'ildirak) — nm: Gildirak_old_chap ..."""
    sx = 1 if x > 0 else -1
    parts = []
    offs = [0.0] if not dual else [-w * 0.55, w * 0.55]
    for k, o_ in enumerate(offs):
        xc = x + sx * o_
        prof = [(R * 0.62, 0.0), (R * 0.93, 0.0), (R, 0.12), (R, 0.88), (R * 0.93, 1.0), (R * 0.62, 1.0)]
        parts.append(lathe(nm, prof, (xc - w / 2, f, R), (xc + w / 2, f, R), M['Rezina'], 36, keep=False))
        parts.append(cyl(nm, R * 0.63, w * 0.92, (xc, f, R), 'x', M['Disk'], 28, 0.01, keep=False))
    xo = x + sx * (offs[-1] if sx > 0 else -offs[0]) + sx * w * 0.47
    parts.append(cyl(nm, R * 0.30, 0.06, (xo, f, R), 'x', M['Kumush'], 20, 0.008, keep=False))
    for k in range(10):
        t = 2 * math.pi * k / 10
        parts.append(cyl(nm, 0.022, 0.07, (xo + sx * 0.02, f + math.cos(t) * R * 0.22, R + math.sin(t) * R * 0.22), 'x', M['Xrom'], 8, keep=False))
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    o = bpy.context.active_object; o.name = nm; o.data.name = nm
    return o


def mudguard(x, f, R, w, m):
    """yarim aylana loyqaytargich g'ildirak ustida"""
    bm = bmesh.new(); seg = 14; rr = R + 0.10; t = 0.025
    rows = []
    for k in range(seg + 1):
        a = math.pi * k / seg
        rows.append([bm.verts.new((x + s * w / 2, -(f + math.cos(a) * rr), R + math.sin(a) * rr * (1 if s else 1))) for s in (-1, 1)])
    for p, q in zip(rows, rows[1:]): bm.faces.new([p[0], p[1], q[1], q[0]])
    o = obj_from_bm('qanot', bm, m)
    s_ = o.modifiers.new('s', 'SOLIDIFY'); s_.thickness = t; apply_mods(o); BODY.append(o)


def cab(F0, f_back, z0, z1, W, rake=0.18, color='Boyoq'):
    """kabina: yumaloqlangan quti, old yuzi qiya, tomi biroz ingichka"""
    L = F0 - f_back
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        x, y, z = v.co.x * W, v.co.y * L, v.co.z * (z1 - z0)
        if v.co.z > 0:
            x *= 0.95
            if v.co.y < 0: y += rake          # old yuz tepasi orqaga
        v.co = Vector((x, y, z))
    o = obj_from_bm('kabina', bm, M[color])
    b = o.modifiers.new('b', 'BEVEL'); b.width = 0.10; b.segments = 5; b.limit_method = 'ANGLE'; apply_mods(o)
    for p in o.data.polygons: p.use_smooth = True
    o.location = (0, -(F0 + f_back) / 2, (z0 + z1) / 2); BODY.append(o)
    return o


def plate(f_face, z, front=True):
    y = f_face
    box('raqam', (0.52, 0.012, 0.115), (0, y, z), M['Raqam_foni'], 0.006)
    text('01 Y 777 UZ', 0.075, (0.02, y + (0.008 if front else -0.008), z), (math.pi / 2, 0, 0 if front else math.pi), M['Raqam_harf'])


def truck_front(F0, W, z_bump, z_grille0, z_grille1, z_ws0, z_ws1, rake, z_top):
    """kabina old yuzidagi detallar: oyna, panjara, faralar, bamper, ko'zgular, zinalar"""
    # old oyna (qiya tekislik)
    h = z_ws1 - z_ws0; ang = math.atan2(rake * (h / (z_top - 1.0)), h)
    fw = F0 + 0.012 - rake * ((z_ws0 + z_ws1) / 2 - 1.0) / (z_top - 1.0)
    box('old_oyna', (W * 0.86, 0.02, h), (0, fw, (z_ws0 + z_ws1) / 2), M['Oyna'], 0.03, rot=(-ang, 0, 0))
    box('oyna_rezina', (W * 0.88, 0.018, h + 0.04), (0, fw - 0.006, (z_ws0 + z_ws1) / 2), M['Qora_yaltiroq'], 0.03, rot=(-ang, 0, 0))
    # panjara: chuqurcha + xrom tasmalar
    gh = z_grille1 - z_grille0
    box('panjara', (W * 0.70, 0.04, gh), (0, F0 + 0.0, (z_grille0 + z_grille1) / 2), M['Tirqish'], 0.02)
    for i in range(5):
        z = z_grille0 + gh * (i + 0.5) / 5
        box('panjara_tasma', (W * 0.68, 0.03, 0.035), (0, F0 + 0.03, z), M['Xrom'], 0.01)
    box('panjara_ramka', (W * 0.72, 0.02, 0.05), (0, F0 + 0.03, z_grille1 + 0.03), M['Xrom'], 0.012)
    # bamper va faralar
    box('bamper', (W * 1.01, 0.22, 0.42), (0, F0 + 0.02, z_bump), M['Qora_plastik'], 0.05, 3)
    for sx in (1, -1):
        box('fara_kosa', (0.36, 0.05, 0.17), (sx * W * 0.37, F0 + 0.135, z_bump + 0.06), M['Qora_yaltiroq'], 0.02)
        box('fara', (0.30, 0.04, 0.12), (sx * W * 0.37, F0 + 0.155, z_bump + 0.06), M['Fara_chirogi'], 0.015)
        box('burilish', (0.10, 0.04, 0.12), (sx * W * 0.47, F0 + 0.15, z_bump + 0.06), M['Burilish_chirogi'], 0.012)
        box('tuman', (0.14, 0.04, 0.07), (sx * W * 0.36, F0 + 0.15, z_bump - 0.11), M['Fara_chirogi'], 0.012)
        # ko'zgular: kronshteyn + ikki oyna
        xm = sx * (W / 2 + 0.20)
        tube('kozgu_kron', [(sx * W * 0.47, F0 - 0.05, z_ws1 - 0.05), (xm, F0 - 0.10, z_ws1 - 0.02), (xm, F0 - 0.12, z_ws0 - 0.55)], 0.018, M['Qora_plastik'])
        box('kozgu', (0.07, 0.22, 0.40), (xm + sx * 0.03, F0 - 0.14, z_ws1 - 0.32), M['Qora_plastik'], 0.03)
        box('kozgu_oyna', (0.012, 0.18, 0.34), (xm + sx * 0.07, F0 - 0.14, z_ws1 - 0.32), M['Oyna'], 0.005)
        box('kozgu2', (0.07, 0.20, 0.20), (xm + sx * 0.03, F0 - 0.14, z_ws0 - 0.42), M['Qora_plastik'], 0.03)
        # tomdagi chiroqlar (signal)
        for k in range(3):
            box('tom_chiroq', (0.10, 0.06, 0.05), ((k - 1) * 0.16, F0 - 0.25, z_top + 0.03), M['Burilish_chirogi'], 0.01)
    plate(F0 + 0.135, z_bump - 0.02)


def cab_sides(F0, f_back, W, z_floor, z_belt, z_top, rake):
    """eshik oynalari, eshik choklari, tutqich, zinalar"""
    for sx in (1, -1):
        x = sx * (W / 2 * 0.985 + 0.004)
        fa, fb = F0 - 0.25, F0 - 1.25
        box('yon_oyna', (0.012, fa - fb, z_top - 0.35 - z_belt), (x, (fa + fb) / 2, (z_belt + z_top - 0.35) / 2), M['Oyna'], 0.02)
        box('eshik_chok', (0.008, 0.012, z_top - 0.35 - z_floor), (x, fb - 0.04, (z_floor + z_top - 0.35) / 2), M['Tirqish'], 0)
        box('eshik_chok', (0.008, 0.012, z_belt - z_floor), (x, fa + 0.10, (z_floor + z_belt) / 2), M['Tirqish'], 0)
        box('tutqich', (0.03, 0.18, 0.04), (x + sx * 0.012, fb + 0.22, z_belt - 0.10), M['Xrom'], 0.01)
        for k, z in enumerate((0.55, 0.85)):
            box('zina', (0.10, 0.42, 0.04), (sx * (W / 2 - 0.02), F0 - 0.78, z), M['Alyuminiy'], 0.01)
        box('zina_qopqoq', (0.04, 0.50, 0.55), (sx * (W / 2 - 0.06), F0 - 0.78, 0.72), M['Qora_plastik'], 0.02)


def chassis(F0, FN, z, half=0.43):
    for sx in (1, -1):
        box('rama', (0.10, F0 - FN - 0.3, 0.26), (sx * half, (F0 + FN) / 2 - 0.15, z), M['Rama'], 0.01)
    for f in [F0 - 0.6 - k * 1.1 for k in range(int((F0 - FN) / 1.1))]:
        box('rama_tirgak', (half * 2, 0.08, 0.16), (0, f, z), M['Rama'], 0.01)


def rear_lights(FN, W, z):
    box('orqa_bamper', (W * 0.98, 0.10, 0.14), (0, FN + 0.05, z - 0.18), M['Rama'], 0.01)
    for sx in (1, -1):
        box('orqa_chiroq', (0.42, 0.06, 0.14), (sx * W * 0.36, FN + 0.02, z), M['Orqa_chiroq'], 0.012)
        box('orqa_burilish', (0.12, 0.06, 0.14), (sx * W * 0.47, FN + 0.02, z), M['Burilish_chirogi'], 0.012)
    plate(FN - 0.0, z - 0.06, front=False)


W = 2.48
if KIND == 'fura':
    F0, FN = 3.25, -3.25; R = 0.53; AF, AR1, AR2 = 2.05, -1.25, -2.60
    ZC0, ZTOP = 1.05, 3.20
    cab(F0, F0 - 2.35, ZC0, ZTOP, W, rake=0.20)
    # tom spoyleri (havo yo'naltirgich)
    bm = bmesh.new()
    pts = [(-1, 0.0, 0), (1, 0.0, 0), (1, 1.6, 0), (-1, 1.6, 0), (-0.92, 1.2, 0.52), (0.92, 1.2, 0.52), (0.92, 1.6, 0.52), (-0.92, 1.6, 0.52)]
    vs = [bm.verts.new((x * W * 0.47, -(F0 - 0.15 - y), ZTOP - 0.02 + z)) for x, y, z in pts]
    for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = obj_from_bm('spoyler', bm, M['Boyoq']); b = o.modifiers.new('b', 'BEVEL'); b.width = 0.06; b.segments = 3; apply_mods(o); BODY.append(o)
    truck_front(F0, W, 0.72, 1.20, 1.88, 2.02, 2.86, 0.20, ZTOP)
    cab_sides(F0, F0 - 2.35, W, ZC0, 2.0, ZTOP, 0.20)
    chassis(F0 - 0.2, FN, 0.92)
    # egar qurilmasi (5-g'ildirak)
    cyl('egar', 0.46, 0.08, (0, -1.85, 1.22), 'z', M['Rama'], 32, 0.01)
    box('egar_tishi', (0.20, 0.50, 0.06), (0, -2.15, 1.25), M['Rama'], 0.01)
    # yoqilg'i baki, akkumulyator qutisi
    for sx in (1, -1):
        cyl('yoqilgi', 0.30, 1.05, (sx * 0.86, 0.35, 0.78), 'f', M['Alyuminiy'], 28, 0.02)
        box('yon_qopqoq', (0.06, 1.25, 0.50), (sx * (W / 2 - 0.05), 0.35, 0.78), M['Boyoq'], 0.03)
    # tik egzoz trubalari kabina ortida
    for sx in (1, -1):
        cyl('egzoz', 0.075, 1.6, (sx * 1.02, F0 - 2.48, 2.35), 'z', M['Xrom'], 20)
        cyl('egzoz_qalpoq', 0.09, 0.10, (sx * 1.02, F0 - 2.48, 3.18), 'z', M['Toq_xrom'], 20)
    # loyqaytargichlar
    for f in (AR1, AR2):
        for sx in (1, -1): mudguard(sx * 0.93, f, R, 0.70, M['Qora_plastik'])
    box('orqa_qanot_tutgich', (W * 0.95, 0.06, 0.06), (0, AR2 - R - 0.12, 1.12), M['Rama'], 0.01)
    rear_lights(FN, W, 0.95)
    text('F U R A', 0.16, (0, F0 + 0.045, 1.98), (math.pi / 2, 0, 0), M['Xrom'])
    WHEELS = [('Gildirak_old_chap', W / 2 - 0.20, AF, False), ('Gildirak_old_ong', -(W / 2 - 0.20), AF, False)]
    for f in (AR1, AR2):
        WHEELS += [('Gildirak_orqa_chap', W / 2 - 0.36, f, True), ('Gildirak_orqa_ong', -(W / 2 - 0.36), f, True)]
else:  # betonovoz
    F0, FN = 4.0, -4.0; R = 0.52; AF, AR1, AR2 = 2.85, -1.40, -2.75
    ZC0, ZTOP = 1.05, 3.05
    cab(F0, F0 - 1.95, ZC0, ZTOP, W, rake=0.16)
    truck_front(F0, W, 0.72, 1.18, 1.80, 1.95, 2.75, 0.16, ZTOP)
    cab_sides(F0, F0 - 1.95, W, ZC0, 1.95, ZTOP, 0.16)
    chassis(F0 - 0.2, FN + 0.2, 0.92)
    # suv baki (ko'ndalang silindr) kabina ortida
    cyl('suv_baki', 0.32, 1.7, (0, F0 - 2.30, 1.55), 'x', M['Oq'], 28, 0.02)
    # baraban: qiya o'q, old qismi past, orqa og'zi baland
    A = (0, F0 - 2.75, 1.70); Bp = (0, FN + 0.55, 2.62)
    prof = [(0.25, 0.0), (0.75, 0.04), (1.05, 0.14), (1.18, 0.30), (1.18, 0.52), (1.02, 0.72), (0.70, 0.90), (0.42, 0.98), (0.40, 1.0)]
    lathe('baraban', prof, A, Bp, M['Boyoq'], 48)
    # spiral chiziqlar baraban sirtida
    Av = Vector((A[0], -A[1], A[2])); Bv = Vector((Bp[0], -Bp[1], Bp[2])); d = (Bv - Av); L = d.length; dn = d.normalized()
    u = dn.cross(Vector((0, 0, 1))).normalized(); v = dn.cross(u)
    def rad(t):
        for (r0, t0), (r1, t1) in zip(prof, prof[1:]):
            if t0 <= t <= t1: return r0 + (r1 - r0) * (t - t0) / max(1e-6, t1 - t0)
        return prof[-1][0]
    for ph in (0.0, math.pi):
        P = []
        for k in range(61):
            t = 0.06 + 0.86 * k / 60; a = ph + t * 4.2 * math.pi; rr = rad(t) + 0.01
            p = Av + dn * (t * L) + (u * math.cos(a) + v * math.sin(a)) * rr
            P.append((p.x, -p.y, p.z))
        tube('baraban_chiziq', P, 0.035, M['Baraban_chiziq'])
    # baraban tayanchlari
    for f, z in ((F0 - 2.65, 1.30), (FN + 1.05, 1.75)):
        for sx in (1, -1):
            tube('tayanch', [(sx * 0.45, f, 1.05), (sx * 0.62, f, z), (0, f, z + 0.25)], 0.05, M['Rama'])
    cyl('ruliklar', 0.10, 0.9, (0, FN + 0.85, 2.05), 'x', M['Rama'], 16)
    # yuklash voronkasi va tarnov
    lathe('voronka', [(0.30, 0.0), (0.44, 0.6), (0.47, 1.0)], (0, FN + 0.50, 2.70), (0, FN + 0.30, 3.02), M['Qora_plastik'], 24)
    box('tarnov', (0.36, 1.10, 0.06), (0, FN - 0.35, 1.55), M['Rama'], 0.02, rot=(0.35, 0, 0))
    for sx in (1, -1):
        box('tarnov_yon', (0.03, 1.10, 0.16), (sx * 0.18, FN - 0.35, 1.62), M['Rama'], 0.01, rot=(0.35, 0, 0))
    # narvon (orqada, chapda)
    for sx in (0.62, 0.92):
        tube('narvon', [(sx, FN + 0.15, 0.55), (sx, FN + 0.15, 2.85)], 0.02, M['Alyuminiy'])
    for k in range(8):
        tube('narvon_pog', [(0.62, FN + 0.15, 0.75 + k * 0.28), (0.92, FN + 0.15, 0.75 + k * 0.28)], 0.015, M['Alyuminiy'])
    for sx in (1, -1):
        cyl('yoqilgi', 0.28, 0.9, (sx * 0.88, F0 - 2.55, 0.78), 'f', M['Alyuminiy'], 24, 0.02)
    for f in (AR1, AR2):
        for sx in (1, -1): mudguard(sx * 0.93, f, R, 0.70, M['Qora_plastik'])
    box('qanot_tokcha', (0.08, AR1 - AR2 + 1.4, 0.05), (W / 2 - 0.25, (AR1 + AR2) / 2, 1.18), M['Rama'], 0.01)
    box('qanot_tokcha', (0.08, AR1 - AR2 + 1.4, 0.05), (-(W / 2 - 0.25), (AR1 + AR2) / 2, 1.18), M['Rama'], 0.01)
    rear_lights(FN + 0.25, W, 0.95)
    text('BETON', 0.18, (0, F0 + 0.045, 1.90), (math.pi / 2, 0, 0), M['Xrom'])
    WHEELS = [('Gildirak_old_chap', W / 2 - 0.20, AF, False), ('Gildirak_old_ong', -(W / 2 - 0.20), AF, False)]
    for f in (AR1, AR2):
        WHEELS += [('Gildirak_orqa_chap', W / 2 - 0.36, f, True), ('Gildirak_orqa_ong', -(W / 2 - 0.36), f, True)]

for nm, x, f, dual in WHEELS:
    wheel(nm, x, f, R, 0.30, dual)

# kuzov bitta obyekt
bpy.ops.object.select_all(action='DESELECT')
for o in BODY: o.select_set(True)
bpy.context.view_layer.objects.active = BODY[0]; bpy.ops.object.join()
body = bpy.context.active_object; body.name = 'Kuzov'; body.data.name = 'Kuzov'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
n = 0
for o in sc.objects:
    if o.type == 'MESH':
        o.data.calc_loop_triangles(); n += len(o.data.loop_triangles)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True, export_yup=True)
print('[truck]', KIND, n, 'uchburchak ->', OUT)
