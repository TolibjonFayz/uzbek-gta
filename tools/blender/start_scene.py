# Kirish ekrani sahnasi: shom, ho'l asfaltli Toshkent ko'chasi, Damas -> Cobalt -> BMW M5.
#   blender -b --factory-startup --python tools/blender/start_scene.py -- <chiqish.png> <off|on> [eni=1920] [spp=96]
# off — faralar o'chiq (yuklanish payti), on — yonadi (yuklanib bo'lgach o'yin shu rasmga silliq o'tadi).
# Kerak: art/*.glb (mashinalar) va art/city/*.glb. Keyin: python tools/start-post.py (nur gardi + webp).
import bpy, sys, math, json, struct, random, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
out, mode = argv[0], argv[1]; W = int(argv[2]) if len(argv) > 2 else 1920; SPP = int(argv[3]) if len(argv) > 3 else 96
ON = mode == 'on'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; R = random.Random(5)
lin = lambda h: tuple((c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
COL = {}; cache = {}


def bsdf(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)


def emit(m, col, s):
    b = bsdf(m); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = s


def load(path, city):
    if path in cache: return cache[path]
    raw = open(path, 'rb').read(); js = json.loads(raw[20:20 + struct.unpack('<I', raw[12:16])[0]])
    base = {q['name']: tuple(q.get('pbrMetallicRoughness', {}).get('baseColorFactor', (1, 1, 1, 1))[:3]) for q in js['materials']}
    bo, bm = set(bpy.data.objects), set(bpy.data.materials)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in bo and o.type == 'MESH']
    for m in [m for m in bpy.data.materials if m not in bm]:
        n = m.name.split('.')[0]; b = bsdf(m)
        if not b: continue
        if city:
            for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
            vc = m.node_tree.nodes.new('ShaderNodeVertexColor'); g = m.node_tree.nodes.new('ShaderNodeGamma'); g.inputs[1].default_value = 2.2
            mx = m.node_tree.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = base.get(n, (1, 1, 1))
            m.node_tree.links.new(vc.outputs['Color'], g.inputs[0]); m.node_tree.links.new(g.outputs[0], mx.inputs[0]); m.node_tree.links.new(mx.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.75
            if n == 'winlit': emit(m, lin('#ffb45a'), 2.6)
            if n == 'win': b.inputs['Roughness'].default_value = 0.08
            if n == 'lamp': emit(m, lin('#ffd9a0'), 26)
        else:
            if n == 'paint': b.inputs['Roughness'].default_value = 0.22; b.inputs['Metallic'].default_value = 0.35; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.03
            if n == 'glass': b.inputs['Base Color'].default_value = (0.008, 0.012, 0.018, 1); b.inputs['Roughness'].default_value = 0.03; b.inputs['Alpha'].default_value = 1
            if n == 'hl': b.inputs['Base Color'].default_value = (0.75, 0.78, 0.8, 1); b.inputs['Roughness'].default_value = 0.1; emit(m, lin('#f2f6ff'), 85 if ON else 0.0)
            if n == 'tl': emit(m, lin('#ff2a1a'), 1.0)
    roots = []
    for o in obs: roots.append((o.data, o.matrix_world.copy()))
    for o in [o for o in bpy.data.objects if o not in bo]: bpy.data.objects.remove(o)
    cache[path] = roots; return roots


def put(path, x, y, rot=0, s=1.0, city=True, paint=None, z=0.0):
    e = bpy.data.objects.new('e', None); sc.collection.objects.link(e)
    for me, mw in load(path, city):
        o = bpy.data.objects.new('o', me); sc.collection.objects.link(o); o.parent = e; o.matrix_local = mw
        if paint:
            for i, sl in enumerate(o.material_slots):
                if sl.material and sl.material.name.split('.')[0] == 'paint':
                    k = sl.material.copy(); bsdf(k).inputs['Base Color'].default_value = (*lin(paint), 1); sl.link = 'OBJECT'; sl.material = k
    e.location = (x, y, z); e.rotation_euler = (0, 0, math.radians(rot)); e.scale = (s,) * 3; return e


C = lambda n: 'art/city/%s.glb' % n
# ---- shahar (old tomoni kameraga, -Y)
put(C('hotel'), -72, 165, 22); put(C('teleminora'), 58, 345, 0); put(C('kuranty'), -13.6, 74, 12, 1.0)
put(C('minora'), 92, 190, 8); put(C('minora'), 120, 235, -10, 1.15); put(C('minora2'), 72, 150, 12); put(C('ofis'), 41, 92, -14, paint='#b98a62')
put(C('yangiuy'), 34, 54, -68, paint='#e3d3ae'); put(C('panel9'), -62, 86, 60, paint='#cfc0a6'); put(C('yangiuy'), -36, 30, 78, paint='#d9cdb8'); put(C('panel9'), 78, 130, -30, paint='#d9d2c4')
RX = 1.0; RW = 9.0                                      # yo'l o'qi va yarim eni
for i in range(9):
    y = 9 + i * 22
    put(C('chiroq'), RX - RW - 1.6, y + 22, 90)   # birinchisi mehmonxona yozuvini to'smasin
    put(C('chiroq'), RX + RW + 1.6, y + 9, -90)
for i in range(14):
    y = 16 + i * 11
    put(C(R.choice(['terak', 'chinor', 'terak'])), RX - RW - 5.4 + R.uniform(-.4, .4), y, R.uniform(0, 360), R.uniform(.85, 1.1))
    put(C(R.choice(['chinor', 'terak', 'orik'])), RX + RW + 5.4 + R.uniform(-.4, .4), y + 5, R.uniform(0, 360), R.uniform(.8, 1.05))
put(C('bekat'), RX + RW + 3.4, 21, -90); put(C('kiosk'), RX - RW - 5.5, 12.5, 62, paint='#1c7a45')
# uzoqdagi mashinalar oqimi (faralari)
for x, y in ((RX - 6.4, 46), (RX - 2.6, 70), (RX - 6.2, 96)): put('art/malibu2_lod.glb', x, y, 0, city=False, paint='#d8dde0')

# ---- qahramonlar
put('art/damas.glb', -3.05, 8.6, 6, city=False, paint='#eef1ef')
put('art/cobalt.glb', -4.05, 0.7, 24, city=False, paint='#b9bfc4')
put('art/bmw_m5.glb', 3.0, -0.55, -26, city=False, paint='#12306e')


def spot(x, y, rot, wx, z, power):
    """fara nuri: mashina oldidan kameraga tomon, yo'lga"""
    a = math.radians(rot)
    for s in (-1, 1):
        fx, fy = s * wx, -2.35; px, py = x + fx * math.cos(a) - fy * math.sin(a), y + fx * math.sin(a) + fy * math.cos(a)
        l = bpy.data.lights.new('s', 'SPOT'); l.energy = power; l.spot_size = math.radians(62); l.spot_blend = 0.8; l.color = lin('#fff1d6'); l.shadow_soft_size = 0.06
        o = bpy.data.objects.new('s', l); o.location = (px, py, z); d = Vector((math.sin(a), -math.cos(a), -0.13)); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)


if ON: spot(3.0, -0.55, -26, 0.72, 0.68, 640); spot(-4.05, 0.7, 24, 0.64, 0.68, 430); spot(-3.05, 8.6, 6, 0.52, 0.70, 300)


def plane(x0, x1, y0, y1, z, m):
    me = bpy.data.meshes.new('p'); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = bpy.data.objects.new('p', me); sc.collection.objects.link(o); return o


def newmat(name, col, rough):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = bsdf(m); b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; return m


# ho'l asfalt: ko'lmaklar silliq, quruq joylar g'adir
asf = newmat('asf', '#17191d', 0.4); nt = asf.node_tree; b = bsdf(asf); L = nt.links.new
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.42, 0.16, 1); L(tc.outputs['Object'], mp.inputs[0])
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 5; L(mp.outputs[0], nz.inputs['Vector'])
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = 0.40; cr.color_ramp.elements[0].color = (0.035,) * 3 + (1,); cr.color_ramp.elements[1].position = 0.60; cr.color_ramp.elements[1].color = (0.36,) * 3 + (1,); L(nz.outputs[0], cr.inputs[0]); L(cr.outputs[0], b.inputs['Roughness'])
n2 = nt.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 90; L(tc.outputs['Object'], n2.inputs['Vector']); bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.10; bp.inputs['Distance'].default_value = 0.01; L(n2.outputs[0], bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
plane(RX - RW, RX + RW, -40, 420, 0, asf)
kerb = newmat('kerb', '#8d8a82', 0.5); yol = newmat('yol', '#6d6a63', 0.35); oq = newmat('oq', '#d9d6cc', 0.4); er = newmat('er', '#1d2a18', 0.95)
plane(-400, 400, -60, 700, -0.03, er)
for s in (-1, 1):
    x0, x1 = sorted((RX + s * RW, RX + s * (RW + 0.35))); plane(x0, x1, -40, 420, 0.14, kerb); x0, x1 = sorted((RX + s * (RW + 0.35), RX + s * (RW + 4.6))); plane(x0, x1, -40, 420, 0.13, yol)
    me = bpy.data.meshes.new('k'); X = RX + s * RW; me.from_pydata([(X, -40, 0), (X, 420, 0), (X, 420, .14), (X, -40, .14)], [], [(0, 1, 2, 3)]); me.materials.append(kerb); o = bpy.data.objects.new('k', me); sc.collection.objects.link(o)
for i in range(60): plane(RX - 0.09, RX + 0.09, -14 + i * 7, -14 + i * 7 + 3.4, 0.004, oq)
for s in (-1, 1): plane(RX + s * (RW - 0.55) - 0.07, RX + s * (RW - 0.55) + 0.07, -40, 420, 0.004, oq)

# ---- shom tumani: ufqqa yaqin yarim shaffof iliq pardalar
for y, al, top in ((75, 0.10, 26), (140, 0.22, 46), (230, 0.42, 80)):
    m = bpy.data.materials.new('haze'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = (*lin('#e9875a'), 1); em.inputs[1].default_value = 0.55
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; mr.inputs[1].default_value = 0; mr.inputs[2].default_value = top; mr.inputs[3].default_value = al; mr.inputs[4].default_value = 0
    L(tc.outputs['Object'], sp.inputs[0]); L(sp.outputs[2], mr.inputs[0]); L(mr.outputs[0], mix.inputs[0]); L(tr.outputs[0], mix.inputs[1]); L(em.outputs[0], mix.inputs[2]); L(mix.outputs[0], o_.inputs[0])
    me = bpy.data.meshes.new('h'); me.from_pydata([(-300, y, 0), (300, y, 0), (300, y, top), (-300, y, top)], [], [(0, 1, 2, 3)]); me.materials.append(m); h = bpy.data.objects.new('h', me); sc.collection.objects.link(h); h.visible_shadow = False; h.visible_diffuse = False

# ---- osmon: ufqda olov, tepada to'q binafsha-ko'k
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; L = nt.links.new; bg = nt.nodes['Background']
tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'], sp.inputs[0])
cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements; e[0].position = 0.0; e[0].color = (*lin('#ffb060'), 1); e[1].position = 0.75; e[1].color = (*lin('#0a1238'), 1)
for p, c in ((0.05, '#ff8a4c'), (0.13, '#e0567a'), (0.25, '#7a3f94'), (0.42, '#2b2a70')): k = cr.color_ramp.elements.new(p); k.color = (*lin(c), 1)
nz = nt.nodes.new('ShaderNodeTexNoise'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.2, 2.2, 13); L(tc.outputs['Generated'], mp.inputs[0]); L(mp.outputs[0], nz.inputs['Vector']); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 6
ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.16; L(nz.outputs[0], ad.inputs[0]); s2 = nt.nodes.new('ShaderNodeMath'); s2.operation = 'SUBTRACT'; L(sp.outputs[2], s2.inputs[0]); s2.inputs[1].default_value = 0.08; L(s2.outputs[0], ad.inputs[2]); L(ad.outputs[0], cr.inputs[0])
L(cr.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.85
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 2.4; sun.color = lin('#ff9a58'); sun.angle = 0.03; so = bpy.data.objects.new('sun', sun); so.rotation_euler = Vector((-0.75, -0.55, -0.22)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(so)
# mashinalar oldidagi yumshoq studiya nuri: kuzov chiziqlari ko'rinsin
for loc, tgt, en, sz, col in (((-7, -9, 5.5), (2, 0, .8), 330, 5, '#9cc0ff'), ((9, -7, 4), (4, -1, .7), 260, 3, '#ffc9a0')):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = en; l.size = sz; l.color = lin(col); o = bpy.data.objects.new('a', l); o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o); o.visible_glossy = True

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0.2, -9.8, 1.05); cam.rotation_euler = (Vector((-0.55, 6, 2.35)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 27; cam.data.clip_end = 2000
cam.data.dof.use_dof = True; cam.data.dof.focus_distance = 9.2; cam.data.dof.aperture_fstop = 3.2

sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.use_denoising = True; cy.max_bounces = 6; cy.glossy_bounces = 3; cy.transparent_max_bounces = 10; cy.sample_clamp_indirect = 4; cy.caustics_reflective = False; cy.caustics_refractive = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [l.name for l in bpy.types.ColorManagedViewSettings.bl_rna.properties['look'].enum_items] else 'None'; sc.view_settings.exposure = 0.35
sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16; sc.render.filepath = os.path.abspath(out); sc.render.image_settings.file_format = 'PNG'
# faralarning ekrandagi o'rni (start.js nur gardi uchun)
from bpy_extras.object_utils import world_to_camera_view as wcv
bpy.context.view_layer.update()
for n, x, y, r, wx, z in (('m5', 3.0, -.55, -26, .72, .68), ('cobalt', -4.05, .7, 24, .64, .68), ('damas', -3.05, 8.6, 6, .52, .7)):
    a = math.radians(r)
    for s in (-1, 1): fx, fy = s * wx, -2.3; v = wcv(sc, cam, Vector((x + fx * math.cos(a) - fy * math.sin(a), y + fx * math.sin(a) + fy * math.cos(a), z))); print('[fara]', n, round(v.x * 100, 1), round((1 - v.y) * 100, 1))
bpy.ops.render.render(write_still=True); print('[start] ->', out)
