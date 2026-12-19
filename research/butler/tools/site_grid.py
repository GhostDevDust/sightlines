# Build DSM/DTM/nDSM grids from the UTM lidar, check OSM-vs-lidar alignment, and render a map PNG
# with OSM building outlines + refs.  Shared helpers are imported by other scripts.
# usage: python -I site_grid.py <utm.npz> <osm.json> <out_dir>
import sys, json, math, os
import numpy as np
from pyproj import Transformer

T_LL2UTM = Transformer.from_crs('EPSG:4326', 'EPSG:32617', always_xy=True)
T_UTM2LL = Transformer.from_crs('EPSG:32617', 'EPSG:4326', always_xy=True)

def load_osm(path):
    d = json.load(open(path, encoding='utf-8'))
    nodes = {e['id']: e for e in d['elements'] if e['type'] == 'node'}
    ways = {e['id']: e for e in d['elements'] if e['type'] == 'way'}
    rels = {e['id']: e for e in d['elements'] if e['type'] == 'relation'}
    return nodes, ways, rels

def way_utm(w, nodes):
    lon = np.array([nodes[n]['lon'] for n in w['nodes'] if n in nodes])
    lat = np.array([nodes[n]['lat'] for n in w['nodes'] if n in nodes])
    x, y = T_LL2UTM.transform(lon, lat)
    return np.column_stack([x, y])

def in_poly(P, X, Y):
    ins = np.zeros(len(X), bool); n = len(P)
    for i in range(n - 1):
        x1, y1 = P[i]; x2, y2 = P[i + 1]
        if y1 == y2: continue
        c = ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
        ins ^= c
    return ins

def grids(pts, cell=0.5):
    x, y, z, c = pts['x'], pts['y'], pts['z'], pts['classification']
    x0, y0 = math.floor(x.min()), math.floor(y.min())
    nx = int((x.max() - x0) / cell) + 1; ny = int((y.max() - y0) / cell) + 1
    ix = ((x - x0) / cell).astype(int); iy = ((y - y0) / cell).astype(int)
    dsm = np.full((ny, nx), -np.inf); np.maximum.at(dsm, (iy, ix), z)
    dsm[~np.isfinite(dsm)] = np.nan
    g = c == 2
    S = np.zeros((ny, nx)); N = np.zeros((ny, nx))
    np.add.at(S, (iy[g], ix[g]), z[g]); np.add.at(N, (iy[g], ix[g]), 1)
    dtm = np.where(N > 0, S / np.maximum(N, 1), np.nan)
    # fill DTM holes (under buildings) by iterative neighbourhood averaging
    from scipy import ndimage
    filled = dtm.copy()
    for _ in range(200):
        m = np.isnan(filled)
        if not m.any(): break
        v = np.where(m, 0, filled); w = (~m).astype(float)
        sv = ndimage.uniform_filter(v, 5); sw = ndimage.uniform_filter(w, 5)
        upd = m & (sw > 0)
        filled[upd] = sv[upd] / sw[upd]
    return dict(x0=x0, y0=y0, cell=cell, dsm=dsm, dtm=filled, dtm_raw=dtm)

if __name__ == '__main__':
    src, osm, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    pts = dict(np.load(src))
    G = grids(pts, 0.5)
    np.savez_compressed(os.path.join(out, 'grids_0p5m.npz'), dsm=G['dsm'], dtm=G['dtm'], x0=G['x0'], y0=G['y0'], cell=G['cell'])
    nodes, ways, rels = load_osm(osm)
    # building mask from OSM (all ways tagged building / building:part)
    dsm, dtm = G['dsm'], G['dtm']; ny, nx = dsm.shape; cell = G['cell']
    ndsm = dsm - dtm
    from PIL import Image, ImageDraw
    blds = [w for w in ways.values() if 'building' in w.get('tags', {})]
    # --- alignment: shift OSM building mask vs lidar elevated mask (nDSM > 2.5 m) near buildings
    xx = G['x0'] + (np.arange(nx) + 0.5) * cell; yy = G['y0'] + (np.arange(ny) + 0.5) * cell
    def raster(shift=(0, 0)):
        img = Image.new('L', (nx, ny), 0); dr = ImageDraw.Draw(img)
        for w in blds:
            P = way_utm(w, nodes)
            if len(P) < 4: continue
            q = [((p[0] + shift[0] - G['x0']) / cell, (p[1] + shift[1] - G['y0']) / cell) for p in P]
            dr.polygon(q, fill=1)
        return np.array(img, bool)
    base = raster()
    from scipy import ndimage
    near = ndimage.binary_dilation(base, iterations=int(8 / cell))
    lid = (ndsm > 2.5) & near
    best = None
    for sx in np.arange(-4, 4.01, 0.25):
        for sy in np.arange(-4, 4.01, 0.25):
            m = np.roll(np.roll(base, int(round(sy / cell)), 0), int(round(sx / cell)), 1)
            iou = (m & lid).sum() / max(1, (m | lid).sum())
            if best is None or iou > best[0]: best = (iou, sx, sy)
    print('OSM->lidar best shift (m) dx=%.2f dy=%.2f IoU=%.3f (zero shift IoU=%.3f)' % (best[1], best[2], best[0], (base & lid).sum() / max(1, (base | lid).sum())))
    # --- render: hillshade-ish DSM + nDSM tint + OSM outlines
    gy, gx = np.gradient(np.nan_to_num(dsm, nan=np.nanmedian(dsm)), cell)
    shade = np.clip(0.5 + 0.35 * (-gx * 0.7 + gy * 0.7) / np.sqrt(1 + gx ** 2 + gy ** 2), 0, 1)
    h = np.clip(np.nan_to_num(ndsm) / 15, 0, 1)
    rgb = np.stack([shade * 255 * (1 - 0.3 * h) + 70 * h, shade * 255 * (1 - 0.5 * h), shade * 255 * (1 - 0.5 * h) + 60 * h], -1)
    img = Image.fromarray(np.flipud(rgb).astype(np.uint8))
    dr = ImageDraw.Draw(img)
    def px(p): return ((p[0] - G['x0']) / cell, ny - (p[1] - G['y0']) / cell)
    for w in ways.values():
        t = w.get('tags', {})
        if not any(k in t for k in ('building', 'building:part', 'barrier', 'highway', 'leisure')): continue
        P = way_utm(w, nodes)
        col = (255, 40, 40) if 'building' in t else (40, 200, 255) if 'building:part' in t else (255, 230, 0) if 'barrier' in t else (120, 255, 120) if 'leisure' in t else (200, 200, 200)
        dr.line([px(p) for p in P], fill=col, width=2)
        if 'ref' in t or 'note' in t:
            c = P.mean(0); dr.text(px(c), (t.get('ref') or '') + ('*' if 'note' in t else ''), fill=(255, 255, 0))
    # grid ticks every 100 m
    for gxv in range(int(G['x0'] // 100 * 100), int(G['x0'] + nx * cell), 100):
        dr.line([px((gxv, G['y0'])), px((gxv, G['y0'] + ny * cell))], fill=(0, 0, 0), width=1)
        dr.text(px((gxv + 2, G['y0'] + ny * cell - 10)), str(gxv), fill=(0, 0, 0))
    for gyv in range(int(G['y0'] // 100 * 100), int(G['y0'] + ny * cell), 100):
        dr.line([px((G['x0'], gyv)), px((G['x0'] + nx * cell, gyv))], fill=(0, 0, 0), width=1)
        dr.text(px((G['x0'] + 2, gyv + 2)), str(gyv), fill=(0, 0, 0))
    img.save(os.path.join(out, 'site_map_0p5m.png'))
    print('saved', img.size)
