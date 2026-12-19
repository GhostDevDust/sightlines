import json, math, sys
import numpy as np
pts = np.load(sys.argv[1]); d = json.load(open('../data-osm-dealey.json'))
LAT0, LON0 = 32.77905, -96.80840
KX = math.cos(math.radians(LAT0))*111320.0; KY = 110574.0
X = (pts[:,1]-LON0)*KX; Y = (pts[:,0]-LAT0)*KY; Z = pts[:,2]/0.3048; C = pts[:,3].astype(int)
keep = (C != 7) & (C != 18)
X, Y, Z, C = X[keep], Y[keep], Z[keep], C[keep]
print('classes', np.unique(C, return_counts=True))
def poly(k): return np.array([((lo-LON0)*KX, (la-LAT0)*KY) for la, lo in d['ways'][k]['latlon']])
def inside(P, shrink=0.0):
    c = P.mean(axis=0); Q = c + (P-c)*(1-shrink)
    inside = np.zeros(len(X), bool); n = len(Q)
    for i in range(n):
        x1, y1 = Q[i]; x2, y2 = Q[(i+1) % n]
        cond = ((y1 > Y) != (y2 > Y)) & (X < (x2-x1)*(Y-y1)/((y2-y1) if y2 != y1 else 1e-12) + x1)
        inside ^= cond
    return inside
ground = Z[(C == 2)]
for k in ('tsbd', 'tsbd_annex2', 'daltex', 'records', 'records_c', 'records_b', 'old_red', 'pergola_n', 'peristyle_n'):
    P = poly(k); m = inside(P, 0.08)
    if m.sum() < 5: print(k, 'few pts', m.sum()); continue
    z = Z[m]
    print(f"{k:12s} n={m.sum():6d} roof p50={np.percentile(z,50):7.2f} p90={np.percentile(z,90):7.2f} p98={np.percentile(z,98):7.2f} max={z.max():7.2f} ft")
# ground around the TSBD (class 2 within 25 m of the SE corner)
SE = np.array([13.4, 67.9])
g = (C == 2) & (np.hypot(X-SE[0], Y-SE[1]) < 20)
print('ground near SE corner: n', g.sum(), 'median', np.median(Z[g]).round(2) if g.any() else None)
# roof profile of TSBD: histogram of heights
m = inside(poly('tsbd'), 0.02)
h, e = np.histogram(Z[m], bins=np.arange(420, 540, 2))
for a, b in zip(e[:-1], h):
    if b: print(f"  {a:5.0f}-{a+2:5.0f} ft: {b}")
