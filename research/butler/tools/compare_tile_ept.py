# Compare the original USGS LAZ tile (NAD83(2011) UTM 17N + NAVD88) with the EPT copy (EPSG:3857)
# by matching points on GPS time + return number, to find what horizontal/vertical transform the
# EPT conversion applied.
# usage: python -I compare_tile_ept.py <tile.laz> <raw_box.npz>
import sys, numpy as np, laspy
from pyproj import Transformer
tile, raw = sys.argv[1], sys.argv[2]
with laspy.open(tile) as f:
    h = f.header
    print('LAS version', h.version, 'point format', h.point_format.id, 'count', h.point_count)
    for v in h.vlrs:
        s = str(getattr(v, 'string', '') or '')
        print('VLR', v.user_id, v.record_id, v.description, s[:600].replace('\n', ' '))
    las = f.read()
X, Y, Z = np.asarray(las.x), np.asarray(las.y), np.asarray(las.z)
G = np.asarray(las.gps_time); R = np.asarray(las.return_number)
r = np.load(raw)
# EPT points converted back to NAD83(2011) UTM17N two ways
ex, ey, ez, eg, er = r['x'], r['y'], r['z'], r['gps'], r['ret']
null = Transformer.from_crs('EPSG:3857', 'EPSG:32617', always_xy=True)        # WGS84 UTM, no datum shift
datum = Transformer.from_crs('EPSG:3857', 'EPSG:6346', always_xy=True)       # NAD83(2011) UTM 17N, PROJ's WGS84->NAD83(2011)
nx, ny = null.transform(ex, ey)
dx_, dy_ = datum.transform(ex, ey)
key_t = np.round(G * 1e6).astype(np.int64) * 8 + R
key_e = np.round(eg * 1e6).astype(np.int64) * 8 + er
common, it, ie = np.intersect1d(key_t, key_e, return_indices=True)
print('matched points', len(common))
for name, ux, uy in (('EPT->EPSG:32617 (no datum shift)', nx, ny), ('EPT->EPSG:6346 (PROJ datum shift)', dx_, dy_)):
    ddx = ux[ie] - X[it]; ddy = uy[ie] - Y[it]
    print(f"{name}: dE median {np.median(ddx):+.3f} m (p5 {np.percentile(ddx,5):+.3f}, p95 {np.percentile(ddx,95):+.3f}), dN median {np.median(ddy):+.3f} m")
dz = ez[ie] - Z[it]
print(f"dZ (EPT - tile): median {np.median(dz):+.4f} m, p5 {np.percentile(dz,5):+.4f}, p95 {np.percentile(dz,95):+.4f}")
