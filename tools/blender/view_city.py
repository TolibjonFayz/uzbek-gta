# Shahar modellarini yonma-yon render (vertex soyasi 'Col' bilan) — o'yindagi ko'rinishga yaqin.
#   blender -b --factory-startup --python tools/blender/view_city.py -- <chiqish.png> <gradus> a.glb b.glb ...
import bpy, sys, math, json, struct
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
out, ang, files = argv[0], float(argv[1]), argv[2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
x = 0; top = 0; COL = {}
for f in files:
    raw = open(f, 'rb').read(); js = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]])
    for q in js['materials']: COL[q['name']] = tuple(q.get('pbrMetallicRoughness', {}).get('baseColorFactor', (1, 1, 1, 1))[:3])
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('r', None); sc.collection.objects.link(root)
    ms = [o for o in new if o.type == 'MESH']
    for o in new:
        if o.parent is None: o.parent = root
    root.rotation_euler = (0, 0, math.radians(ang)); bpy.context.view_layer.update()
    big = max((max((o.matrix_world @ Vector(c)).length for c in o.bound_box) for o in ms), default=1)
    if big > 28: root.scale = (28 / big,) * 3; bpy.context.view_layer.update()   # juda katta sahnada EEVEE soyasi osilib qoladi
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    lo, hi = min(p.x for p in pts), max(p.x for p in pts); g = 0.08 * (hi - lo) + 0.25
    root.location.x = x - lo + g; x += hi - lo + 2 * g; top = max(top, max(p.z for p in pts))
for m in bpy.data.materials:
    if not m.use_nodes: continue
    b = next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: continue
    for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
    c = COL.get(m.name.split('.')[0], (1, 1, 1))
    vc = m.node_tree.nodes.new('ShaderNodeVertexColor'); a = m.node_tree.nodes.new('ShaderNodeGamma'); a.inputs[1].default_value = 2.2  # 'Col' ekran (sRGB) fazosida
    m.node_tree.links.new(vc.outputs['Color'], a.inputs[0])
    mx = m.node_tree.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = c[:3]
    m.node_tree.links.new(a.outputs['Color'], mx.inputs[0]); m.node_tree.links.new(mx.outputs[0], b.inputs['Base Color'])
    if m.name.split('.')[0] in ('win', 'winlit'): b.inputs['Roughness'].default_value = 0.15
    if m.name.split('.')[0] == 'glass': b.inputs['Alpha'].default_value = 0.35
    m.use_backface_culling = False
gr = bpy.data.meshes.new('yer'); s = 400
gr.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); go = bpy.data.objects.new('yer', gr); sc.collection.objects.link(go)
gm = bpy.data.materials.new('yer'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.30, 0.31, 0.31, 1); gr.materials.append(gm)
W, H = 1600, 900
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(x * 1.03, (top * 1.12 + 1.0) * W / H); cam.data.clip_end = 2000
el = math.radians(12); D = 300; t = Vector((x / 2, 0, top * 0.47))
cam.location = t + Vector((0, -D * math.cos(el), D * math.sin(el))); cam.rotation_euler = (math.pi / 2 - el, 0, 0); sc.camera = cam
l = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); l.data.energy = 3.2; l.data.angle = 0.03
l.rotation_euler = Vector((0.6, 0.8, -1.0)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.68, 0.82, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
sc.render.engine = 'BLENDER_EEVEE'; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('[view] ->', out)
