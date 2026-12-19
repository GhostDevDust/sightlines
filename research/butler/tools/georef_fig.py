# Georeference a report figure (aerial image) to UTM 17N with an affine fit on control points,
# draw OSM outlines back onto the figure for checking, and transform marker pixels to UTM/lat-lon.
# usage: python -I georef_fig.py <fig.png> <osm.json> <spec.json> <out_overlay.png>
# spec.json: {"gcp": [[px, py, utm_e, utm_n, "label"], ...], "markers": [[px, py, "label"], ...],
#             "draw_ways": [way ids]}
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from site_grid import load_osm, way_utm, T_UTM2LL
fig, osm, spec, out = sys.argv[1:5]
S = json.load(open(spec))
nodes, ways, rels = load_osm(osm)
G = np.array([g[:4] for g in S['gcp']], float)
E0, N0 = 586000.0, 4523000.0
A = np.column_stack([G[:, 0], G[:, 1], np.ones(len(G))])
cx, *_ = np.linalg.lstsq(A, G[:, 2] - E0, rcond=None)
cy, *_ = np.linalg.lstsq(A, G[:, 3] - N0, rcond=None)
res = np.column_stack([A @ cx - (G[:, 2] - E0), A @ cy - (G[:, 3] - N0)])
print('affine E = %.5f*px + %.5f*py + %.2f ; N = %.5f*px + %.5f*py + %.2f' % (*cx, *cy))
M = np.array([[cx[0], cx[1]], [cy[0], cy[1]]])
sx = math.hypot(M[0, 0], M[1, 0]); sy = math.hypot(M[0, 1], M[1, 1])
rot = math.degrees(math.atan2(M[1, 0], M[0, 0]))
shear = math.degrees(math.acos(abs(M[:, 0] @ M[:, 1]) / (sx * sy)))
print('scale m/px x %.4f y %.4f ; rotation of image x-axis from grid east %.2f deg ; axes angle %.1f deg' % (sx, sy, rot, shear))
for g, r in zip(S['gcp'], res):
    print('  gcp %-28s residual dE %+.2f dN %+.2f m' % (g[4], r[0], r[1]))
print('  rms %.2f m' % math.sqrt((res ** 2).sum(1).mean()))
Minv = np.linalg.inv(M)
def to_px(e, n):
    v = Minv @ np.array([e - E0 - cx[2], n - N0 - cy[2]]); return float(v[0]), float(v[1])
im = Image.open(fig).convert('RGB'); d = ImageDraw.Draw(im)
for wid in S.get('draw_ways', []):
    P = way_utm(ways[wid], nodes)
    d.line([to_px(*p) for p in P], fill=(255, 0, 255), width=2)
for g in S['gcp']:
    d.ellipse([g[0] - 4, g[1] - 4, g[0] + 4, g[1] + 4], outline=(0, 0, 0), width=2)
out_m = []
for m in S.get('markers', []):
    e = cx[0] * m[0] + cx[1] * m[1] + cx[2] + E0; n = cy[0] * m[0] + cy[1] * m[1] + cy[2] + N0
    lon, lat = T_UTM2LL.transform(e, n)
    out_m.append(dict(label=m[2], px=m[0], py=m[1], utm_e=round(e, 2), utm_n=round(n, 2), lat=round(lat, 7), lon=round(lon, 7)))
    print('  marker %-34s E %.1f N %.1f  lat %.7f lon %.7f' % (m[2], e, n, lat, lon))
    d.line([m[0] - 8, m[1], m[0] + 8, m[1]], fill=(0, 255, 0), width=2); d.line([m[0], m[1] - 8, m[0], m[1] + 8], fill=(0, 255, 0), width=2)
im.save(out)
json.dump(dict(affine_E=list(cx), affine_N=list(cy), origin=[E0, N0], rms=float(math.sqrt((res ** 2).sum(1).mean())), markers=out_m),
          open(out.replace('.png', '.json'), 'w'), indent=1)
