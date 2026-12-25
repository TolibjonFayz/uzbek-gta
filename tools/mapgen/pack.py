"""assets/map ni yozish. Har bo'lak o'zining mesh, devor, raster va BUYUMLARINI saqlaydi: o'yin faqat atrofdagini xotirada tutadi.
map.json.gz — butun shahar uchun kerakli yengil qism (yo'l grafi, tunnel, belgilar); ter.bin.gz — relyef; mini*.png — xarita rasmi;
debug.json.gz — faqat F9 va testlar uchun (bino ro'yxati, ziddiyatlar, buyumlar ID bilan). Kodlash yo'qotishsiz (delta + bayt tekisliklari)."""
import concurrent.futures as cf, gzip, json, math, struct, collections
import numpy as np
from PIL import Image, ImageDraw
def planes(a, k): return a.view(np.uint8).reshape(-1, k).T.copy().tobytes()
def enc_idx(i): d = np.diff(i.astype(np.int64), prepend=0); return planes((((d << 1) ^ (d >> 63)) & 0xffffffff).astype('<u4'), 4)
def dec_idx(b, c): z = np.frombuffer(b, np.uint8, c * 4).reshape(4, c).T.copy().view('<u4').ravel().astype(np.int64); return np.cumsum((z >> 1) ^ -(z & 1)).astype('<u4')
def enc_pos(p): d = np.diff(p.astype(np.int32), axis=0, prepend=np.zeros((1, 3), np.int32)).astype('<i2').T.copy().view(np.uint8).reshape(3, -1, 2); return d[:, :, 0].tobytes() + d[:, :, 1].tobytes()
def dec_pos(b, n): u = np.frombuffer(b, np.uint8, n * 6).reshape(2, 3, n); d = (u[0].astype(np.uint16) | u[1].astype(np.uint16) << 8).astype(np.uint16); return np.cumsum(d.astype(np.int64), axis=1).astype(np.uint16).view(np.int16).T
def tile_bytes(t):
    """t: walls, ids, props, oy?, ras (uint8 N*N), G/M/D: dict(pos int16 n*3, col u8 n*4, idx, nrm?, uv?)"""
    H = {'e': 1, 'walls': t['walls'], 'ids': t['ids'], 'props': t.get('props', {})}; blob = bytearray()
    if t.get('oy'): H['oy'] = t['oy']
    def add(b): o = len(blob); blob.extend(b); blob.extend(b'\0' * (-len(blob) % 4)); return o
    for k in 'GMD':
        if k not in t: continue
        m = t[k]; h = {'n': len(m['pos']), 'c': len(m['idx']), 'pos': add(enc_pos(m['pos']) if k != 'G' else m['pos'].astype('<i2').tobytes()), 'col': add(m['col'].tobytes())}
        if 'nrm' in m: h['nrm'] = add(m['nrm'].tobytes()); h['uv'] = add(m['uv'].astype('<i2').tobytes())
        h['idx'] = add(enc_idx(m['idx'])); H[k] = h
    H['ras'] = add(t['ras'].tobytes()); hd = json.dumps(H, separators=(',', ':')).encode(); hd += b' ' * (-(len(hd) + 4) % 4); return gzip.compress(struct.pack('<I', len(hd)) + hd + bytes(blob), 7, mtime=0)
def read_tile(b):
    """test va o'girish uchun: tile_bytes ning teskarisi (eski formatni ham o'qiydi)"""
    r = gzip.decompress(b); n = struct.unpack('<I', r[:4])[0]; H = json.loads(r[4:4 + n]); o = 4 + n; e = H.get('e'); t = {'walls': H['walls'], 'ids': H['ids'], 'props': H.get('props', {}), 'oy': H.get('oy', 0), 'ras': np.frombuffer(r, np.uint8, 250000, o + H['ras'])}
    for k in 'GMD':
        if k not in H: continue
        h = H[k]; g = lambda f, w, c: np.frombuffer(r, f, c, o + h[w]); m = {'pos': dec_pos(r[o + h['pos']:], h['n']) if e and k != 'G' else g('<i2', 'pos', h['n'] * 3).reshape(-1, 3), 'col': g(np.uint8, 'col', h['n'] * 4).reshape(-1, 4), 'idx': dec_idx(r[o + h['idx']:], h['c']) if e else g('<u4', 'idx', h['c'])}
        if 'nrm' in h: m['nrm'] = g(np.int8, 'nrm', h['n'] * 4).reshape(-1, 4); m['uv'] = g('<i2', 'uv', h['n'] * 2).reshape(-1, 2)
        t[k] = m
    return t
def mini(MJ, out, name, cap, smax):
    xs, zs = [p[0] for p in MJ['region']], [p[1] for p in MJ['region']]; x0, z0, x1, z1 = min(xs) - 40, min(zs) - 40, max(xs) + 40, max(zs) + 40; s = min(smax, cap / max(x1 - x0, z1 - z0)); w, h = int((x1 - x0) * s), int((z1 - z0) * s); im = Image.new('RGB', (w * 2, h * 2), '#2d3a2a'); d = ImageDraw.Draw(im); f = lambda x, z: ((x - x0) * s * 2, (z - z0) * s * 2)
    for key, col in (('green', '#3f5c37'), ('water', '#3d86b0')):
        for a in MJ[key]:
            if len(a) >= 6: d.polygon([f(a[i], a[i + 1]) for i in range(0, len(a), 2)], fill=col)
    for b in MJ['bld']:
        if len(b['r']) > 2: d.polygon([f(*p) for p in b['r']], fill='#59616a')
    for e in MJ['edges']:
        lw = max(1, round(max(e['w'], 4) * s * 2)); col = '#c9ced3' if 'primary' in e['k'] else '#b2b8be' if 'second' in e['k'] or 'tert' in e['k'] else '#8e949a'; c = [f(*p) for p in e['c']]; d.line(c, fill=col, width=lw, joint='curve')
        for q in (c[0], c[-1]): d.ellipse((q[0] - lw / 2, q[1] - lw / 2, q[0] + lw / 2, q[1] + lw / 2), fill=col)
    im = im.resize((w, h), Image.LANCZOS).quantize(48, dither=Image.Dither.NONE); im.save(out / name, optimize=True); return {'f': name, 'x': round(x0, 2), 'z': round(z0, 2), 's': s, 'w': w, 'h': h}
def save(OUT, tiles, MJ, TS, work=6):
    """tiles: {(tx, tz): t}. Hammasi tayyor bo'lgach eski fayllar almashtiriladi. -> jami bayt"""
    for t in tiles.values(): t['props'] = {}
    for n, l in MJ['props'].items():
        for p in l:
            k = (math.floor(p[0] / TS), math.floor(p[1] / TS)); k = k if k in tiles else min(tiles, key=lambda q: abs(q[0] - k[0]) + abs(q[1] - k[1])); tiles[k]['props'].setdefault(n, []).append(p[:5])
    ks = sorted(tiles)
    with cf.ThreadPoolExecutor(work) as ex: zs = list(ex.map(lambda k: tile_bytes(tiles[k]), ks))
    tr = MJ['ter']; hh = np.array(tr['h'], np.int64).reshape(tr['nx'], tr['nz']); dz = np.diff(hh, axis=1, prepend=0); dz[:, 0] = np.diff(hh[:, 0], prepend=0); assert np.abs(dz).max() < 32768; dz = dz.astype('<i2'); terb = gzip.compress(planes(dz.ravel(), 2), 9, mtime=0)
    old = list(OUT.glob('*')); OUT.mkdir(parents=True, exist_ok=True); [f.unlink() for f in old]; [(OUT / f't_{k[0]}_{k[1]}.bin').write_bytes(z) for k, z in zip(ks, zs)]; (OUT / 'ter.bin.gz').write_bytes(terb)
    bc = {b['id']: b for b in MJ['bld']}; lmp = []
    for i, q in MJ['lm'].items():
        if i in bc: r = bc[i]['r']; lmp.append([q['label'], round(sum(p[0] for p in r) / len(r), 1), round(sum(p[1] for p in r) / len(r), 1), i])
    dbg = {k: MJ[k] for k in ('bld', 'conf', 'src_conf', 'props', 'junc', 'zebra')}; lite = {k: v for k, v in MJ.items() if k not in dbg and k not in ('green', 'water', 'lm')}; lite['ter'] = {k: v for k, v in tr.items() if k != 'h'}; lite['tiles'] = [[k[0], k[1], len(z)] for k, z in zip(ks, zs)]; lite['lmp'] = lmp; lite['metro'] = [[p[0], p[1], p[7] if len(p) > 7 else ''] for p in MJ['props'].get('metro', [])]; lite['mini'] = [mini(MJ, OUT, 'mini.png', 4096, 1.0), mini(MJ, OUT, 'mini_s.png', 2048, .7)]
    j = lambda o, n: (OUT / n).write_bytes(gzip.compress(json.dumps(o, ensure_ascii=False, separators=(',', ':')).encode(), 7, mtime=0)); j(dbg, 'debug.json.gz'); j(lite, 'map.json.gz'); return sum(f.stat().st_size for f in OUT.glob('*'))
def load(OUT):
    """testlar uchun: to'liq indeks (lite + debug + relyef)"""
    M = json.loads(gzip.decompress((OUT / 'map.json.gz').read_bytes())); M.update(json.loads(gzip.decompress((OUT / 'debug.json.gz').read_bytes()))); t = M['ter']; u = np.frombuffer(gzip.decompress((OUT / 'ter.bin.gz').read_bytes()), np.uint8).reshape(2, -1); d = (u[0].astype(np.uint16) | u[1].astype(np.uint16) << 8).view(np.int16).astype(np.int64).reshape(t['nx'], t['nz']); d[:, 0] = np.cumsum(d[:, 0]); t['h'] = np.cumsum(d, axis=1).ravel().tolist(); return M
