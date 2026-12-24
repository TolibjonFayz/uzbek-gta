# O'yin modellarini (art/<id>.glb va art/<id>_lod.glb) yonma-yon tez render qilish — LOD tekshiruvi uchun.
#   blender -b --factory-startup --python tools/blender/view_glb.py -- <chiqish.png> a.glb b.glb ...
# Har model qatorda, ikki ko'rinishda: old-yon (yuqori qator) va orqa-yon (pastki qator).
import bpy, sys, math
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:]
out, files = argv[0], argv[1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

objs = []
for i, f in enumerate(files):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new('m%d' % i, None); sc.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    objs.append((root, new))

# modellarni yonma-yon, orqa ko'rinish uchun nusxasini pastga
bpy.context.view_layer.update()
_L = max((max(o.dimensions.x, o.dimensions.y) for r, new in objs for o in new if o.type == 'MESH'), default=5.0)
gap = max(6.0, _L * 1.2)
for i, (root, new) in enumerate(objs):
    root.location = ((i - (len(objs) - 1) / 2) * gap, 0, 0)
    root.rotation_euler = (0, 0, math.radians(35))
    dup = bpy.data.objects.new('d%d' % i, None); sc.collection.objects.link(dup)
    for o in new:
        if o.parent == root and o.type == 'MESH':
            c = o.copy(); c.data = o.data; sc.collection.objects.link(c); c.parent = dup
        elif o.parent == root:
            for ch in o.children_recursive:
                if ch.type == 'MESH':
                    c = ch.copy(); sc.collection.objects.link(c); c.parent = dup; c.matrix_parent_inverse = o.matrix_world.inverted() @ ch.matrix_world @ ch.matrix_world.inverted() @ c.matrix_world
    dup.location = ((i - (len(objs) - 1) / 2) * gap, 0, -gap * 0.6)
    dup.rotation_euler = (0, 0, math.radians(180 + 35))

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam)
cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(7.0, len(objs) * gap * 1.08)
cam.location = (0, -14 - gap, gap * 0.4); cam.rotation_euler = (math.radians(72), 0, 0)
sc.camera = cam
for d, e in (((0.6, -0.4, -1.0), 3.0), ((-0.5, 0.6, -0.4), 1.2)):
    l = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); l.data.energy = e
    l.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.32, 0.35, 0.39, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
sc.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE'
sc.render.resolution_x = 1400; sc.render.resolution_y = 760
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('[view] ->', out)
