# Render a zoomed nDSM/hillshade map (from grids_0p5m.npz) with OSM outlines labelled by way id/ref,
# plus optional extra points "label,lat,lon".
# usage: python -I render_zoom.py <grids.npz> <osm.json> <out.png> <xmin> <xmax> <ymin> <ymax> <px_per_m> [label,lat,lon ...]
import sys, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from site_grid import load_osm, way_utm, T_LL2UTM
g = np.load(sys.argv[1]); nodes, ways, rels = load_osm(sys.argv[2]); out = sys.argv[3]
xa, xb, ya, yb, s = map(float, sys.argv[4:9])
dsm, dtm, x0, y0, cell = g['dsm'], g['dtm'], float(g['x0']), float(g['y0']), float(g['cell'])
i0, i1 = int((ya - y0) / cell), int((yb - y0) / cell); j0, j1 = int((xa - x0) / cell), int((xb - x0) / cell)
D = dsm[i0:i1, j0:j1]; H = D - dtm[i0:i1, j0:j1]
gy, gx = np.gradient(np.nan_to_num(D, nan=np.nanmedian(D)), cell)
shade = np.clip(0.55 + 0.45 * (-gx * 0.7 + gy * 0.7) / np.sqrt(1 + gx ** 2 + gy ** 2), 0, 1)
h = np.clip(np.nan_to_num(H) / 10, 0, 1)
rgb = np.stack([shade * (200 - 40 * h) + 55 * h, shade * (200 - 120 * h), shade * (200 - 60 * h) + 40 * h], -1)
img = Image.fromarray(np.flipud(rgb).astype(np.uint8)).resize((int((xb - xa) * s), int((yb - ya) * s)), Image.NEAREST)
dr = ImageDraw.Draw(img)
def px(p): return ((p[0] - xa) * s, (yb - p[1]) * s)
for w in ways.values():
    t = w.get('tags', {})
    if not any(k in t for k in ('building', 'building:part', 'barrier', 'highway', 'leisure', 'man_made', 'amenity')): continue
    P = way_utm(w, nodes)
    if P[:, 0].max() < xa or P[:, 0].min() > xb or P[:, 1].max() < ya or P[:, 1].min() > yb: continue
    col = (255, 40, 40) if 'building' in t else (0, 160, 255) if 'building:part' in t else (255, 220, 0) if 'barrier' in t else (90, 255, 90) if 'leisure' in t else (230, 230, 230)
    dr.line([px(p) for p in P], fill=col, width=2)
    if any(k in t for k in ('building', 'building:part', 'barrier', 'leisure')):
        c = P[:-1].mean(0) if len(P) > 2 else P.mean(0)
        dr.text(px(c), f"{w['id']}" + (f" [{t['ref']}]" if 'ref' in t else '') + (f" h{t['height']}" if 'height' in t else ''), fill=(255, 255, 255))
for n in nodes.values():
    t = n.get('tags')
    if not t: continue
    x, y = T_LL2UTM.transform(n['lon'], n['lat'])
    if xa < x < xb and ya < y < yb:
        p = px((x, y)); dr.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], outline=(255, 120, 0))
        dr.text((p[0] + 4, p[1] - 4), ','.join(f"{k}={v}" for k, v in t.items() if k in ('ref', 'man_made', 'natural', 'entrance', 'barrier', 'power', 'highway'))[:30], fill=(255, 160, 0))
for a in sys.argv[9:]:
    lab, la, lo = a.split(','); x, y = T_LL2UTM.transform(float(lo), float(la)); p = px((x, y))
    dr.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], outline=(255, 0, 255), width=2); dr.text((p[0] + 6, p[1] + 2), lab, fill=(255, 0, 255))
step = 10 if (xb - xa) <= 200 else 50
for gxv in range(int(math.ceil(xa / step) * step), int(xb), step):
    dr.line([px((gxv, ya)), px((gxv, yb))], fill=(0, 0, 0), width=1); dr.text(px((gxv + 1, yb - 2)), str(gxv)[-3:], fill=(0, 0, 0))
for gyv in range(int(math.ceil(ya / step) * step), int(yb), step):
    dr.line([px((xa, gyv)), px((xb, gyv))], fill=(0, 0, 0), width=1); dr.text(px((xa + 1, gyv + 2)), str(gyv)[-3:], fill=(0, 0, 0))
img.save(out); print(out, img.size)
