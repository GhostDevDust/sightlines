# Summarise the Butler OSM download: every tagged way/relation with centroid (lat/lon and local
# metres from a site origin), size, key tags and last-edit timestamp.
# usage: python -I osm_summary.py <osm.json> [radius_m]
import sys, json, math
src = sys.argv[1]; R = float(sys.argv[2]) if len(sys.argv) > 2 else 700
d = json.load(open(src, encoding='utf-8'))
LAT0, LON0 = 40.8575, -79.9710          # arbitrary site origin (between grounds and AGR)
KX = math.cos(math.radians(LAT0)) * 111320.0; KY = 111040.0
def xy(lat, lon): return ((lon - LON0) * KX, (lat - LAT0) * KY)
nodes = {e['id']: e for e in d['elements'] if e['type'] == 'node'}
ways = {e['id']: e for e in d['elements'] if e['type'] == 'way'}
rels = [e for e in d['elements'] if e['type'] == 'relation']
def ring_xy(w): return [xy(nodes[n]['lat'], nodes[n]['lon']) for n in w['nodes'] if n in nodes]
def area_len(P):
    if len(P) < 2: return 0, 0
    a = 0; L = 0
    for i in range(len(P) - 1):
        a += P[i][0] * P[i + 1][1] - P[i + 1][0] * P[i][1]
        L += math.dist(P[i], P[i + 1])
    return abs(a) / 2, L
KEYS = ('building', 'highway', 'landuse', 'leisure', 'amenity', 'barrier', 'man_made', 'natural', 'parking',
        'aeroway', 'waterway', 'railway', 'power', 'area:highway', 'shop', 'office', 'industrial', 'surface')
SHOW = ('name', 'building', 'building:levels', 'height', 'roof:shape', 'roof:levels', 'roof:height', 'roof:colour',
        'highway', 'landuse', 'leisure', 'amenity', 'barrier', 'man_made', 'natural', 'parking', 'aeroway', 'operator',
        'addr:housenumber', 'addr:street', 'surface', 'access', 'description', 'note', 'ref', 'service', 'power', 'memorial', 'historic')
rows = []
for w in ways.values():
    t = w.get('tags', {})
    if not any(k in t for k in KEYS): continue
    P = ring_xy(w)
    if not P: continue
    cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P)
    if math.hypot(cx, cy) > R: continue
    a, L = area_len(P)
    closed = w['nodes'][0] == w['nodes'][-1]
    rows.append((cy, f"way {w['id']:>11} c=({cx:7.1f},{cy:7.1f}) {'A=%7.0fm2' % a if closed else 'L=%6.0fm  ' % L} ts={w.get('timestamp','')[:10]} v{w.get('version')} " + str({k: t[k] for k in t if k in SHOW})))
for r in rels:
    t = r.get('tags', {})
    mem = [m for m in r['members'] if m['type'] == 'way' and m['ref'] in ways]
    P = [p for m in mem for p in ring_xy(ways[m['ref']])]
    if not P: continue
    cx = sum(p[0] for p in P) / len(P); cy = sum(p[1] for p in P) / len(P)
    if math.hypot(cx, cy) > R: continue
    rows.append((cy, f"rel {r['id']:>11} c=({cx:7.1f},{cy:7.1f}) members={[(m['ref'], m['role']) for m in mem]} ts={r.get('timestamp','')[:10]} " + str({k: t[k] for k in t if k in SHOW})))
for _, s in sorted(rows, key=lambda r: -r[0]):
    print(s)
print('--- tagged nodes')
for n in nodes.values():
    t = n.get('tags')
    if not t: continue
    x, y = xy(n['lat'], n['lon'])
    if math.hypot(x, y) > R: continue
    print(f"node {n['id']} ({x:7.1f},{y:7.1f}) {n['lat']:.7f},{n['lon']:.7f} ts={n.get('timestamp','')[:10]} {t}")
