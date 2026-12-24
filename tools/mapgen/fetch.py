"""1-qadam: xom ma'lumotni data/raw/ ga o'zgartirmasdan yuklash.
Fayl bor va manifestdagi SHA-256 mos bo'lsa qayta yuklanmaydi. Yuklanmasa — aniq xabar bilan to'xtaydi."""
import datetime, hashlib, json, pathlib, sys, urllib.request
sys.stdout.reconfigure(encoding='utf8')
ROOT = pathlib.Path(__file__).resolve().parents[2]; RAW = ROOT / 'data' / 'raw'; MAN = ROOT / 'data' / 'manifest.json'
CFG = json.loads((pathlib.Path(__file__).parent / 'config.json').read_text(encoding='utf8'))
MARGIN = 0.004   # gradus: chegaradan chiqib turgan binolar butun qolishi uchun

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def http(src, dst):
    req = urllib.request.Request(src['url'], headers={'User-Agent': 'mapgen/1.0'})
    with urllib.request.urlopen(req, timeout=60) as r, open(dst, 'wb') as f:
        want = int(r.headers.get('Content-Length') or 0); n = 0
        while b := r.read(1 << 20): f.write(b); n += len(b)
    if want and n != want: raise IOError(f"to'liq emas: {n}/{want} bayt")

def overture(src, dst):
    import duckdb
    b = CFG['pilot']; c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; SET s3_region='us-west-2'")
    c.execute(f"""COPY (SELECT id, height, num_floors, class, subtype, roof_shape, facade_material, has_parts, sources, bbox, geometry
      FROM read_parquet('s3://overturemaps-us-west-2/release/{src['release']}/theme=buildings/type=building/*', hive_partitioning=1)
      WHERE bbox.xmin < {b['east']+MARGIN} AND bbox.xmax > {b['west']-MARGIN} AND bbox.ymin < {b['north']+MARGIN} AND bbox.ymax > {b['south']-MARGIN})
      TO '{dst.as_posix()}' (FORMAT PARQUET)""")

def main(only):
    RAW.mkdir(parents=True, exist_ok=True); man = json.loads(MAN.read_text(encoding='utf8')) if MAN.exists() else {}
    for k, s in CFG['sources'].items():
        if only and k not in only: continue
        p = RAW / s['file']; m = man.get(k)
        if p.exists() and m and m['file'] == s['file'] and sha(p) == m['sha256']: print(k, 'bor, mos'); continue
        tmp = p.with_suffix(p.suffix + '.part')
        try: (overture if k == 'overture' else http)(s, tmp)
        except Exception as e:
            tmp.unlink(missing_ok=True); sys.exit(f"TO'XTADI: {k} yuklanmadi ({e}).\nQo'lda yuklab, shu yerga qo'ying: {p}\nManba: {s.get('url') or 'Overture ' + s['release'] + ' buildings'}")
        tmp.replace(p); rec = {'file': s['file'], 'sha256': sha(p), 'bytes': p.stat().st_size, 'downloaded': datetime.date.today().isoformat(), 'licence': s['licence']}
        man = json.loads(MAN.read_text(encoding='utf8')) if MAN.exists() else {}; man[k] = rec; MAN.write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding='utf8'); print(k, 'yuklandi', rec['bytes'])
if __name__ == '__main__': main(sys.argv[1:])
