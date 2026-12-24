"""4-qadam: qayta ishlangan ma'lumotning tepadan ko'rinishi, OSM rasmi yonida + ustma-ust + o'lchov."""
import json, math, pathlib, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
sys.stdout.reconfigure(encoding='utf8'); ROOT = pathlib.Path(__file__).resolve().parents[2]; BD = ROOT / 'data/build'; S, H, AA = 2, 760, 2; K = S * AA; SZ = 2 * H * K
P = json.loads((BD / 'pilot.json').read_text(encoding='utf8')); ref = Image.open(BD / 'osm_ref.png')
px = lambda c: [((x + H) * K, (z + H) * K) for x, z in c]
COL = {'primary': '#fcd6a4', 'secondary': '#f7fabf', 'tertiary': '#ffffff', 'residential': '#ffffff', 'living_street': '#ededed', 'service': '#ffffff'}; EDGE = {'primary': '#a06b00', 'secondary': '#707d05'}
im = Image.new('RGB', (SZ, SZ), '#f2efe9'); d = ImageDraw.Draw(im)
def fill(g, c, bg=None):
    for p in g:
        if len(p) == 1: d.polygon(px(p[0]), fill=c); continue
        m = Image.new('1', im.size); q = ImageDraw.Draw(m); q.polygon(px(p[0]), fill=1); [q.polygon(px(r), fill=0) for r in p[1:]]; im.paste(c, mask=m)
def ln(c, w, col, cap=True):
    q = px(c); w = max(1, round(w * K)); d.line(q, fill=col, width=w, joint='curve')
    if cap:
        for x, y in (q[0], q[-1]): r = w / 2 - .5; d.ellipse((x - r, y - r, x + r, y + r), fill=col)
for a in P['green']: fill(a['p'], '#c8facc' if a['tags'].get('leisure') in ('park', 'garden') else '#cdebb0' if a['tags'].get('landuse') != 'forest' else '#add19e')
for a in P['plazas']: fill(a['p'], '#dddde8' if a['tags'].get('amenity') != 'parking' else '#eeeeee')
for a in P['water']: fill(a['p'], '#aad3df')
for a in P['waterways']: ln(a['c'], 2, '#aad3df')
for a in P['paths']:
    if a['tags'].get('tunnel') != 'yes': ln(a['c'], 1.2, '#fa8072' if a['cls'] != 'pedestrian' else '#dddde8')
for a in P['barriers']: ln(a['c'], .5, '#b0aca4')
order = ['service', 'living_street', 'residential', 'unclassified', 'tertiary', 'secondary', 'primary']; rk = lambda r: (r['layer'], order.index(r['cls'].replace('_link', '')))
R = sorted(P['roads'], key=rk)
for r in R: ln(r['c'], r['w'] + 1, EDGE.get(r['cls'].replace('_link', ''), '#b5b0a8'))
for r in R: ln(r['c'], r['w'], COL.get(r['cls'].replace('_link', ''), '#fff'))
for b in P['buildings']: fill(b['p'], '#d9d0c9' if b['src'] == 'osm' else '#c4b7dd'); [d.line(px(r), fill='#8f857c', width=2) for p in b['p'] for r in p]
for t in P['points']:
    x, y = px([(t['x'], t['z'])])[0]
    if t['k'] == 'tree': d.ellipse((x - 7, y - 7, x + 7, y + 7), fill='#7fbf7a')
    elif t['k'] == 'traffic_signals': d.ellipse((x - 8, y - 8, x + 8, y + 8), fill='#d22')
    elif t['k'] == 'subway_entrance': d.rectangle((x - 9, y - 9, x + 9, y + 9), fill='#1650c8')
    elif t['k'] == 'bus_stop': d.rectangle((x - 6, y - 6, x + 6, y + 6), fill='#0a7bd0')
# ko'cha nomlari: eng uzun bo'lak o'rtasida
F = lambda s: ImageFont.truetype('arial.ttf', s); names = {}
for r in P['roads']:
    n = r['tags'].get('name'); L = sum(math.dist(a, b) for a, b in zip(r['c'], r['c'][1:]))
    if n and L > names.get(n, (0,))[0] and all(abs(v) < H - 30 for v in r['c'][len(r['c']) // 2]): names[n] = (L, r['c'])
boxes = []
def text(s, at, ang, f, col):
    w = f.getbbox(s); t = Image.new('RGBA', (w[2] + 12, w[3] + 12)); ImageDraw.Draw(t).text((6, 4), s, font=f, fill=col, stroke_width=4, stroke_fill='white'); t = t.rotate(ang, expand=True, resample=Image.BICUBIC); x, y = int(at[0] - t.width / 2), int(at[1] - t.height / 2)
    bb = (x, y, x + t.width, y + t.height)
    if any(bb[0] < o[2] and bb[2] > o[0] and bb[1] < o[3] and bb[3] > o[1] for o in boxes): return
    boxes.append(bb); im.paste(t, (x, y), t)
for n, (L, c) in sorted(names.items(), key=lambda q: -q[1][0]):
    if L < 60: continue
    h, k = 0, 0
    for a, b in zip(c, c[1:]):
        s = math.dist(a, b)
        if h + s >= L / 2: k = (L / 2 - h) / s; break
        h += s
    ang = -math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])); ang = (ang + 90) % 180 - 90; text(n, px([(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)])[0], ang, F(34), '#222')
for b in P['buildings']:
    n = b['tags'].get('name'); r = b['p'][0][0]; xs, zs = [q[0] for q in r], [q[1] for q in r]
    if n and (max(xs) - min(xs)) * (max(zs) - min(zs)) > 1500: text(n[:26], px([((max(xs) + min(xs)) / 2, (max(zs) + min(zs)) / 2)])[0], 0, F(24), '#5a4a42')
d.line(px(P['area']), fill='#d00000', width=6)
ours = im.resize((SZ // AA, SZ // AA), Image.LANCZOS); ours.save(BD / 'pilot_2d.png')

# --- o'lchov: OSM rasmidagi bino rangi bilan bizning bino niqobi ---
A = np.asarray(ref).astype(int); n = A.shape[0]; near = lambda c, t: (np.abs(A - np.array(c)).max(-1) <= t)
def mask(items, f):
    m = Image.new('1', (n, n)); q = ImageDraw.Draw(m); f(q, items); return np.asarray(m)
p2 = lambda c: [((x + H) * S - .5, (z + H) * S - .5) for x, z in c]
def fp(q, it):
    for b in it:
        for p in b['p']: q.polygon(p2(p[0]), fill=1); [q.polygon(p2(r), fill=0) for r in p[1:]]
bo = mask([b for b in P['buildings'] if b['src'] == 'osm'], fp); fillm = near((217, 208, 201), 7) | near((196, 182, 171), 10) | near((199, 185, 174), 10)
bm = ndi.binary_closing(fillm, iterations=2); bm = ndi.binary_opening(bm, iterations=2); ar = mask([{'p': [[P['area']]]}], fp); inner = ndi.binary_erosion(ar, iterations=30)
best = max(((np.logical_and(np.roll(bo, (dy, dx), (0, 1)), bm) & inner).sum(), -abs(dx) - abs(dy), dx, dy) for dx in range(-6, 7) for dy in range(-6, 7)); iou = (bo & bm & inner).sum() / ((bo | bm) & inner).sum()
# yorliq va belgilar OSM rasmida binoni yopadi: har bino bo'yicha qoplanish
seen = miss = 0; ml = []
for b in P['buildings']:
    if b['src'] != 'osm': continue
    m = mask([b], fp) & inner
    if m.sum() < 60: continue
    r = (m & bm).sum() / m.sum(); seen += 1
    if r < .5: miss += 1; ml.append((b['id'], round(float(r), 2), b['tags'].get('building'), b['tags'].get('name', '')))
ex, ne = ndi.label(bm & ~ndi.binary_dilation(bo, iterations=5) & inner); es = ndi.sum(np.ones_like(ex), ex, range(1, ne + 1)); eo = [(int(s / S / S), [round(v / S - H) for v in ndi.center_of_mass(ex == i + 1)][::-1]) for i, s in enumerate(es) if s / S / S > 40]
rm = mask(P['roads'], lambda q, it: [q.line(p2(r['c']), fill=1, width=1) for r in it]); prim = [r for r in P['roads'] if r['cls'] == 'primary' and r['tags'].get('tunnel') != 'yes']; pc = mask(prim, lambda q, it: [q.line(p2(r['c']), fill=1, width=1) for r in it]) & inner; pm = ndi.binary_closing(near((252, 214, 164), 8), iterations=3)
M = {'bino_IoU_rasm_bilan': round(float(iou), 3), 'eng_yaxshi_siljish_m': [best[2] / S, best[3] / S], 'tekshirilgan_binolar': seen, 'OSM_rasmida_topilmagan': ml, 'OSMda_bor_bizda_yoq_joylar_m2': eo, 'primary_yol_oqi_OSM_yolida_pct': round(100 * float((pc & pm).sum() / pc.sum()), 1)}
print(json.dumps(M, ensure_ascii=False, indent=1)); (ROOT / 'docs/xarita-4-qadam.json').write_text(json.dumps(M, ensure_ascii=False, indent=1), encoding='utf8')
# ustma-ust: OSM ko'k, bizniki qizil, mos kelgani binafsha
g = np.asarray(ref.convert('L')).astype(float); ov = np.stack([235 + (g - 235) * .25] * 3, -1); roads_o = mask(P['roads'], lambda q, it: [q.line(p2(r['c']), fill=1, width=3) for r in it])
wh = ndi.binary_opening(near((255, 255, 255), 3) | near((247, 250, 191), 8) | pm, iterations=1); ov[wh] = [170, 200, 255]; ov[bm] = [110, 150, 255]; ov[bo & bm] = [150, 70, 190]; ov[bo & ~bm] = [235, 60, 60]; ov[roads_o] = [220, 0, 0]; Image.fromarray(ov.clip(0, 255).astype(np.uint8)).save(BD / 'overlay.png')
# yonma-yon
def cap(i, s): c = Image.new('RGB', (i.width, i.height + 70), 'white'); c.paste(i, (0, 70)); ImageDraw.Draw(c).text((20, 14), s, font=F(38), fill='black'); return c
a, b = cap(ours, "BIZNIKI — qayta ishlangan ma'lumotdan"), cap(ref, 'OPENSTREETMAP — © OpenStreetMap contributors'); sd = Image.new('RGB', (a.width * 2 + 20, a.height), 'black'); sd.paste(a, (0, 0)); sd.paste(b, (a.width + 20, 0)); sd.resize((sd.width // 2, sd.height // 2), Image.LANCZOS).save(BD / 'yonma_yon.png')
