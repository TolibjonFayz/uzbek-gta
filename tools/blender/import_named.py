# O'zbekcha nomlangan tayyor modellarni (Kuzov, Gildirak_old_chap, Tormoz_..., materiallar Boyoq/Oyna/Fara_chirogi...)
# o'yinning o'z mashina tizimiga (blender.pack) moslashtirish.
# Ishlatish:
#   blender --background --factory-startup --python tools/blender/import_named.py -- <manba.glb> <art/id.glb> [kuzov_uchburchak]
# Natija: art/<id>.glb (body + wheel-front-left ...) va art/<id>_lod.glb; keyin: node tools/pack-blender.js
# Model allaqachon metrda, yerda, oldi -Y, chap +X bo'lishi kerak (shu modellar shunday).
# Materiallar o'yin kalitlariga: Boyoq -> paint (o'yin rangi), Oyna -> glass, faralar -> hl, orqa chiroq -> tl;
# qolganlari o'z rangida (pack'da bitta vertex-color guruh).
import os, sys, re, math
import bpy, bmesh
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
V3 = '--v3' in argv            # cars3.py --game chiqishi: faqat silliq kuzov soddalashadi, detallar aniq qoladi
argv = [a for a in argv if a != '--v3']
SRC, OUT = argv[0], argv[1]
BODY_T = int(argv[2]) if len(argv) > 2 else 16000
WHEEL_T, LOD_T = 2400, 1600

KEY_MAP = [(r'^Boyoq$', 'paint'), (r'^Oyna$', 'glass'), (r'^(Fara_chirogi|Kunduzgi_chiroq)$', 'hl'), (r'^Orqa_chiroq$', 'tl')]
WHEEL_RE = re.compile(r'^(Gildirak|Tormoz)_(old|orqa)_(chap|ong)')

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene


def meshes():
    return [o for o in sc.objects if o.type == 'MESH']


bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
for o in list(sc.objects):
    if o.type != 'MESH':
        bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active = meshes()[0]
bpy.ops.object.make_single_user(object=True, obdata=True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# materiallar -> o'yin kalitlari
for m in bpy.data.materials:
    for rx, key in KEY_MAP:
        if re.match(rx, m.name):
            if key in bpy.data.materials and bpy.data.materials[key] is not m:
                # bir xil kalitga ikkinchi material — birinchisiga birlashtiramiz
                for o in meshes():
                    for s in o.material_slots:
                        if s.material is m:
                            s.material = bpy.data.materials[key]
            else:
                m.name = key
            break


def tris(o):
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def decimate(o, target):
    t = tris(o)
    if t <= target * 1.1:
        return
    d = o.modifiers.new('dec', 'DECIMATE')
    d.ratio = target / t
    d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier='dec')


def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def bbox_center(objs):
    pts = []
    for o in objs:
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get('co', co)
        pts.append(co.reshape(-1, 3))
    a = np.concatenate(pts)
    lo, hi = a.min(0), a.max(0)
    return (lo + hi) / 2, (hi[2] - lo[2]) / 2


# g'ildiraklar (g'ildirak + tormoz) -> wheel-front-left ...
groups = {}
for o in meshes():
    mm = WHEEL_RE.match(o.name)
    if mm:
        key = 'wheel-%s-%s' % ('front' if mm.group(2) == 'old' else 'back', 'left' if mm.group(3) == 'chap' else 'right')
        groups.setdefault(key, []).append(o)
body_objs = [o for o in meshes() if not WHEEL_RE.match(o.name)]
print('[named] asl:', sum(tris(o) for o in meshes()), 'uchburchak; g\'ildiraklar:', sorted(groups))

if V3:
    ob = body_objs[0]
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.mesh.separate(type='MATERIAL')
    body_objs = [o for o in meshes() if not WHEEL_RE.match(o.name)]
    big = [o for o in body_objs if o.data.materials[0].name == 'paint']
    rest = sum(tris(o) for o in body_objs if o not in big)
    print('[named] detallar', rest)
    for o in big: decimate(o, max(5000, BODY_T - rest))
for o in ([] if V3 else body_objs):
    decimate(o, BODY_T * tris(o) / max(1, sum(tris(b) for b in body_objs)))
body = join(body_objs, 'body')
wheels = []
for key, objs in groups.items():
    tot = sum(tris(o) for o in objs)
    for o in objs:
        decimate(o, WHEEL_T * tris(o) / max(1, tot))
    w = join(objs, key)
    c, r = bbox_center([w])
    bpy.context.view_layer.objects.active = w
    sc.cursor.location = (c[0], c[1], c[2])
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    wheels.append(w)
def smooth_by_angle(o, deg=32):
    # soddalashtirilgandan keyin hammasini silliq qilish dog' beradi — faqat yumshoq burchaklar silliq
    bpy.context.view_layer.objects.active = o
    for x in bpy.context.selected_objects:
        x.select_set(False)
    o.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))


for o in meshes():
    smooth_by_angle(o)


def export(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes():
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_yup=True, export_texcoords=False)
    print('[named] eksport:', path, sum(tris(o) for o in meshes()), 'uchburchak')


export(OUT)
lod = join([body] + wheels, 'lod')
# glTF choklarda uchlarni ajratib yuboradi — payvandlasak soddalashtirish ancha chuqur ketadi
bm = bmesh.new()
bm.from_mesh(lod.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
bm.to_mesh(lod.data)
bm.free()
for _ in range(4):
    decimate(lod, LOD_T)
smooth_by_angle(lod, 40)
export(OUT.replace('.glb', '_lod.glb'))
