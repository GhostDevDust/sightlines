# Fetch USGS 3DEP lidar points (Entwine Point Tiles on AWS) inside a small lat/lon box.
import sys, json, math, os, urllib.request
import numpy as np, laspy
base, outdir, lat0, lon0, half_m = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
os.makedirs(outdir, exist_ok=True)
def get(url):
    with urllib.request.urlopen(url, timeout=120) as r: return r.read()
ept = json.loads(get(base + '/ept.json'))
B = ept['bounds']
mx = lon0*20037508.34/180; my = math.log(math.tan((90+lat0)*math.pi/360))*6378137
k = 1/math.cos(math.radians(lat0)); h = half_m*k
box = (mx-h, my-h, mx+h, my+h)
hier = {}
def load_h(key):
    hier.update(json.loads(get(f"{base}/ept-hierarchy/{key}.json")))
load_h('0-0-0-0')
def bounds(key):
    d, x, y, z = map(int, key.split('-')); n = 2**d
    sx = (B[3]-B[0])/n; sy = (B[4]-B[1])/n
    return (B[0]+x*sx, B[1]+y*sy, B[0]+(x+1)*sx, B[1]+(y+1)*sy)
def hits(b): return not (b[2] < box[0] or b[0] > box[2] or b[3] < box[1] or b[1] > box[3])
todo, keys = ['0-0-0-0'], []
while todo:
    key = todo.pop()
    if key not in hier: continue
    if hier[key] == -1: load_h(key)
    if hier.get(key, 0) <= 0 and hier.get(key) != -1: continue
    keys.append(key)
    d, x, y, z = map(int, key.split('-'))
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                c = f"{d+1}-{2*x+dx}-{2*y+dy}-{2*z+dz}"
                if c in hier and hits(bounds(c)): todo.append(c)
print('nodes', len(keys))
allp = []
for key in keys:
    p = os.path.join(outdir, key + '.laz')
    if not os.path.exists(p):
        open(p, 'wb').write(get(f"{base}/ept-data/{key}.laz"))
    las = laspy.read(p)
    X, Y, Z = np.asarray(las.x), np.asarray(las.y), np.asarray(las.z)
    m = (X >= box[0]) & (X <= box[2]) & (Y >= box[1]) & (Y <= box[3])
    if m.any():
        cls = np.asarray(las.classification)[m]
        allp.append(np.column_stack([X[m], Y[m], Z[m], cls]))
pts = np.vstack(allp) if allp else np.zeros((0, 4))
# back to lat/lon
lon = pts[:,0]*180/20037508.34; lat = np.degrees(2*np.arctan(np.exp(pts[:,1]/6378137)) - math.pi/2)
np.save(os.path.join(outdir, 'points.npy'), np.column_stack([lat, lon, pts[:,2], pts[:,3]]))
print('points', len(pts), 'z range', pts[:,2].min() if len(pts) else None, pts[:,2].max() if len(pts) else None)
print('srs', ept['srs'])
