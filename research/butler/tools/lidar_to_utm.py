# Convert the raw EPT box (EPSG:3857) to UTM 17N metres, drop noise, crop to a square box and save.
# usage: python -I lidar_to_utm.py <raw_box.npz> <out.npz> <center_lat> <center_lon> <half_m>
import sys, json, numpy as np
from pyproj import Transformer
src, dst = sys.argv[1], sys.argv[2]
clat, clon, half = float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
r = np.load(src)
t = Transformer.from_crs('EPSG:3857', 'EPSG:32617', always_xy=True)   # pure projection change (both WGS 84 labelled)
x, y = t.transform(r['x'], r['y'])
cx, cy = Transformer.from_crs('EPSG:4326', 'EPSG:32617', always_xy=True).transform(clon, clat)
keep = (r['cls'] != 7) & (r['cls'] != 18) & (np.abs(x - cx) <= half) & (np.abs(y - cy) <= half)
print('kept', keep.sum(), 'of', len(x), ' noise dropped', ((r['cls'] == 7) | (r['cls'] == 18)).sum())
meta = {
    'crs_horizontal': ('UTM zone 17N metres. Numerically identical (within 3 mm, checked against the original USGS tile '
                       'USGS_LPC_PA_WesternPA_2019_D20_17TNF586522.laz by GPS-time matching) to the source CRS '
                       'EPSG:6346 NAD83(2011) / UTM 17N: the EPT copy (EPSG:3857) was made with a null WGS84<->NAD83(2011) '
                       'transform, and was converted back here with pyproj EPSG:3857 -> EPSG:32617 (also null). '
                       'Treat as NAD83(2011) / UTM 17N; true WGS84 differs by about 1-1.5 m.'),
    'crs_vertical': 'NAVD88 orthometric height (GEOID12B), metres (EPSG:5703), unchanged from the USGS delivery',
    'source': 'USGS 3DEP Entwine Point Tiles, s3://usgs-lidar-public/PA_WesternPA_2_2019 (https://s3-us-west-2.amazonaws.com/usgs-lidar-public/PA_WesternPA_2_2019/ept.json)',
    'box_center_latlon': [clat, clon], 'box_center_utm': [round(cx, 3), round(cy, 3)], 'box_half_size_m': half,
    'classes': 'ASPRS: 1 unclassified (buildings, vegetation, everything not ground), 2 ground, 9 water, 20 ignored ground; noise 7/18 removed',
    'gps_time': 'adjusted standard GPS time (s) = GPS seconds - 1e9',
}
np.savez_compressed(dst, x=x[keep], y=y[keep], z=r['z'][keep], classification=r['cls'][keep],
                    return_number=r['ret'][keep], number_of_returns=r['nret'][keep], intensity=r['inten'][keep],
                    gps_time=r['gps'][keep], point_source_id=r['psid'][keep], meta=np.array(json.dumps(meta)))
print(json.dumps(meta, indent=1))
X, Y = x[keep], y[keep]
print('x', X.min().round(2), X.max().round(2), 'y', Y.min().round(2), Y.max().round(2))
print('density all returns /m2', round(keep.sum() / (2 * half) ** 2, 2),
      ' first/only returns /m2', round(((r['ret'][keep] == 1)).sum() / (2 * half) ** 2, 2),
      ' ground /m2', round((r['cls'][keep] == 2).sum() / (2 * half) ** 2, 2))
g = r['gps'][keep]
import datetime as dt
gps0 = dt.datetime(1980, 1, 6)
for v in np.percentile(g, [0, 25, 50, 75, 100]):
    print('gps time pct', round(v, 1), (gps0 + dt.timedelta(seconds=float(v) + 1e9 - 18)).isoformat(), 'UTC (approx, 18 leap s)')
ids, cnt = np.unique(r['psid'][keep], return_counts=True)
for i, c in zip(ids, cnt):
    m = r['psid'][keep] == i
    print('flightline', i, c, (gps0 + dt.timedelta(seconds=float(np.median(g[m])) + 1e9 - 18)).strftime('%Y-%m-%d %H:%M'))
