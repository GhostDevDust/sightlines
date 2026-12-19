# Fetch USGS 3DEP lidar points (Entwine Point Tiles, s3://usgs-lidar-public) inside a square box
# of true half-size half_m metres around (lat0, lon0). Keeps every node at every depth that
# intersects the box (EPT spreads the full-resolution cloud across depths), clips to the box and
# saves the raw attributes in the EPT's native CRS (EPSG:3857) to <outdir>/raw_box.npz.
# usage: python -I ept_fetch.py <ept base url> <outdir> <lat0> <lon0> <half_m>
import sys, json, math, os, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, laspy

base, outdir = sys.argv[1].rstrip('/'), sys.argv[2]
lat0, lon0, half_m = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
os.makedirs(outdir, exist_ok=True)

def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1: raise
            print('retry', url, e)

ept = json.loads(get(base + '/ept.json'))
open(os.path.join(outdir, 'ept.json'), 'w').write(json.dumps(ept, indent=1))
B = ept['bounds']
R = 6378137.0
mx = math.radians(lon0) * R
my = math.log(math.tan(math.pi / 4 + math.radians(lat0) / 2)) * R
k = 1 / math.cos(math.radians(lat0))       # Web-Mercator scale factor at this latitude
h = half_m * k
box = (mx - h, my - h, mx + h, my + h)
print('box 3857', [round(v, 2) for v in box], 'scale k', round(k, 6))

hier = {}
def load_h(key):
    hier.update(json.loads(get(f"{base}/ept-hierarchy/{key}.json")))
load_h('0-0-0-0')

def bounds(key):
    d, x, y, z = map(int, key.split('-')); n = 2 ** d
    sx = (B[3] - B[0]) / n; sy = (B[4] - B[1]) / n
    return (B[0] + x * sx, B[1] + y * sy, B[0] + (x + 1) * sx, B[1] + (y + 1) * sy)
def hits(b): return not (b[2] < box[0] or b[0] > box[2] or b[3] < box[1] or b[1] > box[3])

todo, keys = ['0-0-0-0'], []
while todo:
    key = todo.pop()
    if key not in hier: continue
    if hier[key] == -1:
        load_h(key)                       # this node's subtree lives in its own hierarchy file
    if hier.get(key, 0) > 0:
        keys.append(key)
    d, x, y, z = map(int, key.split('-'))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                c = f"{d + 1}-{2 * x + dx}-{2 * y + dy}-{2 * z + dz}"
                if c in hier and hits(bounds(c)): todo.append(c)
print('nodes', len(keys), 'max depth', max(int(k.split('-')[0]) for k in keys))

def fetch(key):
    p = os.path.join(outdir, key + '.laz')
    if not os.path.exists(p):
        data = get(f"{base}/ept-data/{key}.laz")
        open(p + '.part', 'wb').write(data); os.replace(p + '.part', p)
    return p
with ThreadPoolExecutor(8) as ex:
    paths = list(ex.map(fetch, keys))
print('downloaded', len(paths), 'files', round(sum(os.path.getsize(p) for p in paths) / 1e6, 1), 'MB')

cols = {c: [] for c in ('x', 'y', 'z', 'cls', 'ret', 'nret', 'inten', 'gps', 'psid')}
for p in paths:
    las = laspy.read(p)
    X, Y = np.asarray(las.x), np.asarray(las.y)
    m = (X >= box[0]) & (X <= box[2]) & (Y >= box[1]) & (Y <= box[3])
    if not m.any(): continue
    cols['x'].append(X[m]); cols['y'].append(Y[m]); cols['z'].append(np.asarray(las.z)[m])
    cols['cls'].append(np.asarray(las.classification)[m].astype(np.uint8))
    cols['ret'].append(np.asarray(las.return_number)[m].astype(np.uint8))
    cols['nret'].append(np.asarray(las.number_of_returns)[m].astype(np.uint8))
    cols['inten'].append(np.asarray(las.intensity)[m].astype(np.uint16))
    cols['gps'].append(np.asarray(las.gps_time)[m])
    cols['psid'].append(np.asarray(las.point_source_id)[m].astype(np.uint16))
out = {k: np.concatenate(v) for k, v in cols.items()}
np.savez_compressed(os.path.join(outdir, 'raw_box.npz'), **out,
                    box3857=np.array(box), center=np.array([lat0, lon0, half_m]))
n = len(out['x'])
print('points', n, 'per m2 (true area)', round(n / (2 * half_m) ** 2, 2))
print('z range', out['z'].min(), out['z'].max())
print('classes', dict(zip(*np.unique(out['cls'], return_counts=True))))
print('srs', ept['srs'].get('authority'), ept['srs'].get('horizontal'), ept['srs'].get('vertical'))
