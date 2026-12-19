import sys, math, xml.etree.ElementTree as ET
src = sys.argv[1]
root = ET.parse(src).getroot()
nodes = {n.get('id'): (float(n.get('lat')), float(n.get('lon'))) for n in root.iter('node')}
ntags = {}
for n in root.iter('node'):
    t = {x.get('k'): x.get('v') for x in n.findall('tag')}
    if t: ntags[n.get('id')] = t
LAT0, LON0 = 32.77905, -96.80840
def xy(lat, lon):
    return ((lon-LON0)*math.cos(math.radians(LAT0))*111320.0, (lat-LAT0)*110574.0)
for w in root.iter('way'):
    t = {x.get('k'): x.get('v') for x in w.findall('tag')}
    if not t: continue
    key = [k for k in ('building','highway','railway','leisure','man_made','barrier','landuse','amenity','natural','historic','area:highway','bridge','tourism','water') if k in t]
    if not key: continue
    pts = [xy(*nodes[nd.get('ref')]) for nd in w.findall('nd') if nd.get('ref') in nodes]
    if not pts: continue
    cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
    if abs(cx) > 300 or abs(cy) > 300: continue
    extra = {k: t[k] for k in t if k in ('name','height','building:levels','levels','min_height','roof:levels','layer','bridge','lanes','oneway','highway','railway','building','leisure','man_made','barrier','tunnel','width','area:highway','historic','amenity','natural','tourism','surface','addr:housenumber','addr:street','start_date')}
    print(f"way {w.get('id')} n={len(pts)} c=({cx:7.1f},{cy:7.1f}) {extra}")
for nid, t in ntags.items():
    if any(k in t for k in ('natural','historic','tourism','memorial','name','man_made','highway')):
        x, y = xy(*nodes[nid])
        if abs(x) < 300 and abs(y) < 300 and ('name' in t or t.get('natural')=='tree' or 'historic' in t or 'memorial' in t):
            print(f"node {nid} ({x:7.1f},{y:7.1f}) {t}")
