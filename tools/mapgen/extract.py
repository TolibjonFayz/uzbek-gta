"""PBF -> data/build/osm.json: hudud (chegara + zaxira) ichidagi barcha obyektlar, asl ID va teglari bilan.
Chegarani kesib o'tgan yo'l va binolar BUTUN saqlanadi. Hech qanday soddalashtirish yo'q."""
import json, pathlib, sys, time
import osmium
sys.stdout.reconfigure(encoding='utf8')
ROOT = pathlib.Path(__file__).resolve().parents[2]; CFG = json.loads((pathlib.Path(__file__).parent / 'config.json').read_text(encoding='utf8'))
OUT = ROOT / 'data' / 'build'; M = 0.004

def main():
    t0 = time.time(); out = OUT / 'osm.json'; here = pathlib.Path(__file__)
    pbf = ROOT / 'data' / 'raw' / CFG['sources']['osm']['file']
    if out.exists() and '--force' not in sys.argv and out.stat().st_mtime > max(pbf.stat().st_mtime, here.stat().st_mtime, (here.parent / 'config.json').stat().st_mtime): print('osm.json yangi, qayta ajratilmaydi'); return
    b = CFG['pilot']; W, S, E, N = b['west'] - M, b['south'] - M, b['east'] + M, b['north'] + M
    src = str(ROOT / 'data' / 'raw' / CFG['sources']['osm']['file'])
    nodes, ways, rels = {}, {}, {}
    inside = lambda lo, la: W <= lo <= E and S <= la <= N
    def way(o):
        c = []; hit = False; lost = 0
        for n in o.nodes:
            if not n.location.valid(): lost += 1; continue
            lo, la = n.location.lon, n.location.lat; c.append([n.ref, lo, la]); hit = hit or inside(lo, la)
        return c, hit, lost
    want = set(); lostw = []
    for o in osmium.FileProcessor(src).with_locations().with_filter(osmium.filter.EmptyTagFilter().enable_for(osmium.osm.NODE)):
        if o.is_node():
            if o.tags and inside(o.location.lon, o.location.lat): nodes[o.id] = {'lon': o.location.lon, 'lat': o.location.lat, 'tags': dict(o.tags)}
        elif o.is_way():
            c, hit, lost = way(o)
            if hit:
                ways[o.id] = {'tags': dict(o.tags), 'nodes': c}
                if lost: lostw.append(o.id)
        elif o.is_relation():
            if o.tags.get('type') not in ('multipolygon', 'building', 'restriction'): continue
            mem = [[m.type, m.ref, m.role] for m in o.members]
            if any(m[0] == 'w' and m[1] in ways for m in mem): rels[o.id] = {'tags': dict(o.tags), 'members': mem}; want |= {m[1] for m in mem if m[0] == 'w' and m[1] not in ways and o.tags.get('type') != 'restriction'}
    # relation a'zolari hududdan tashqarida bo'lsa ham kerak (poligon butun bo'lsin)
    if want:
        for o in osmium.FileProcessor(src).with_locations().with_filter(osmium.filter.EntityFilter(osmium.osm.WAY)).with_filter(osmium.filter.IdFilter(want)):
            c, _, _ = way(o); ways[o.id] = {'tags': dict(o.tags), 'nodes': c, 'member_only': True}
    OUT.mkdir(parents=True, exist_ok=True)
    hdr = osmium.io.Reader(src).header().get('osmosis_replication_timestamp') or ''
    (OUT / 'osm.json').write_text(json.dumps({'snapshot': hdr, 'nodes': nodes, 'ways': ways, 'relations': rels, 'missing_node_ways': lostw}, ensure_ascii=False), encoding='utf8')
    print(f"nusxa {hdr}: {len(nodes)} tegli nuqta, {len(ways)} chiziq, {len(rels)} relation, nuqtasi yo'q chiziq {len(lostw)} ({time.time()-t0:.0f} s)")
if __name__ == '__main__': main()
