# Fit the FBI's 1964 survey (CE 884) onto OpenStreetMap geometry.
# Unknowns: rifle plan position (x, y), the arc-length of survey station 0+00 along the Elm
# centreline, and the sideways offset of the stand-in's back-wound point K from the centreline.
import json, math, sys
import numpy as np
from scipy.optimize import least_squares
FT = 0.3048
d = json.load(open(sys.argv[1]))
LAT0, LON0 = 32.77905, -96.80840
def xy(lat, lon):
    return np.array([(lon-LON0)*math.cos(math.radians(LAT0))*111320.0, (lat-LAT0)*110574.0])
# CE 884: frame, station(ft), elev(ft), angle R-K-H (deg), LOS K-R (ft), bridge angle (deg), LOS K-B (ft)
def dm(d, m): return d + m/60.0
CE884 = [
 ('A',   None,  431.97, dm(40,10),  91.6, -dm(0,27), 447.0),
 (161,  329.2,  429.25, dm(26,58), 137.4, -dm(0, 7), 392.4),
 (166,  330.1,  429.20, dm(26,52), 138.2, -dm(0, 7), 391.5),
 (185,  349.3,  428.13, dm(24,14), 154.9,  dm(0, 3), 372.5),
 (186,  350.8,  428.05, dm(24, 3), 156.3,  dm(0, 3), 371.7),
 (207,  371.1,  427.02, dm(21,50), 174.3,  dm(0,12), 350.9),
 (210,  373.4,  426.80, dm(21,34), 176.9,  dm(0,22), 348.8),
 (222,  385.9,  426.11, dm(20,23), 188.6,  dm(0,24), 336.4),
 (225,  388.3,  425.98, dm(20,11), 190.8,  dm(0,26), 334.0),
 (231,  393.5,  425.69, dm(19,47), 196.0,  dm(0,28), 329.0),
 (235,  396.8,  425.52, dm(19,26), 199.0,  dm(0,30), 326.8),
 (240,  402.3,  425.21, dm(19, 1), 204.3,  dm(0,34), 320.4),
 (249,  410.0,  424.79, dm(18,32), 211.9,  dm(0,40), 313.1),
 (255,  416.4,  424.46, dm(18, 3), 218.0,  dm(0,44), 307.1),
 (313,  465.3,  421.75, dm(15,21), 265.3,  dm(1,28), 260.6),
]
# Elm centreline polyline, east -> west
pts = [xy(*p) for p in d['ways']['elm_plaza']['latlon']]
if pts[0][0] < pts[-1][0]: pts = pts[::-1]
for k in ('elm_under', 'elm_west'):
    q = [xy(*p) for p in d['ways'][k]['latlon']]
    if np.linalg.norm(q[0]-pts[-1]) > np.linalg.norm(q[-1]-pts[-1]): q = q[::-1]
    pts += q[1:] if np.linalg.norm(q[0]-pts[-1]) < 0.5 else q
P = np.array(pts)
seg = np.linalg.norm(np.diff(P, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
def at(s):  # point + unit right-normal at arc length s (m)
    s = np.clip(s, 0, cum[-1]-1e-6); i = np.searchsorted(cum, s) - 1; i = max(0, min(i, len(seg)-1))
    t = (s - cum[i]) / seg[i]; p = P[i] + t*(P[i+1]-P[i]); u = (P[i+1]-P[i]) / seg[i]
    right = np.array([u[1], -u[0]])  # heading west, right = north
    return p, right
rows = [r for r in CE884 if r[1] is not None]
H = np.array([r[4]*math.cos(math.radians(r[3]))*FT for r in rows])   # horizontal K-R (m)
S = np.array([r[1]*FT for r in rows])
Zr = np.array([r[2] + r[4]*math.sin(math.radians(r[3])) for r in rows])  # rifle elev (ft)
def resid(v):
    rx, ry, s0, lat = v
    out = []
    for s, h in zip(S, H):
        p, n = at(s0 + s); k = p + lat*n
        out.append(math.hypot(k[0]-rx, k[1]-ry) - h)
    return out
web = xy(*d['nodes']['webcam_6th_se'])
best = None
for s0g in np.linspace(-80, 40, 25):
    r = least_squares(resid, [web[0], web[1], s0g, 0.6])
    if best is None or r.cost < best.cost: best = r
rx, ry, s0, lat = best.x
res = np.array(resid(best.x))
print('rifle plan (local m):', round(rx,2), round(ry,2), ' webcam node:', web.round(2), ' diff m:', round(float(np.linalg.norm(web-[rx,ry])),2))
print('station 0+00 at OSM arc s =', round(s0,2), 'm; K lateral offset (right of centreline) =', round(lat,2), 'm')
print('fit residuals (ft):', (res/FT).round(2), ' rms ft =', round(float(np.sqrt(np.mean(res**2)))/FT, 2))
print('rifle elevation per row (ft):', Zr.round(2), ' mean', round(float(Zr.mean()),2), 'sd', round(float(Zr.std()),2))
pC, _ = at(s0 + 234.5*FT); print('station C (Houston W curb) at', pC.round(2))
x313, n313 = at(s0 + 465.3*FT); print('Z313 K point', (x313 + lat*n313).round(2), ' X mark', xy(*d['nodes']['x_mark']).round(2))
# Station A: point with horizontal 91.6cos(40d10') from rifle and near the start of Elm
json.dump({'rifle_xy': [rx, ry], 'rifle_elev_ft': float(Zr.mean()), 's0_m': s0, 'k_lateral_m': lat,
           'elm_polyline': P.tolist(), 'ce884': CE884, 'local_ref': [LAT0, LON0]}, open(sys.argv[2], 'w'), indent=1)
