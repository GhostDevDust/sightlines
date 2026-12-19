# Final JFK geometry: rifle at the 6th-floor SE window, CE 884 stations mapped onto the Elm centreline.
import json, math, sys
import numpy as np
FT = 0.3048
d = json.load(open('../data-osm-dealey.json'))
LAT0, LON0 = 32.77905, -96.80840
KX = math.cos(math.radians(LAT0))*111320.0; KY = 110574.0
def xy(lat, lon): return np.array([(lon-LON0)*KX, (lat-LAT0)*KY])
def ll(p): return (LAT0 + p[1]/KY, LON0 + p[0]/KX)
pts = [xy(*p) for p in d['ways']['elm_plaza']['latlon']]
if pts[0][0] < pts[-1][0]: pts = pts[::-1]
for k in ('elm_under', 'elm_west'):
    q = [xy(*p) for p in d['ways'][k]['latlon']]
    if np.linalg.norm(q[0]-pts[-1]) > np.linalg.norm(q[-1]-pts[-1]): q = q[::-1]
    pts += q[1:] if np.linalg.norm(q[0]-pts[-1]) < 0.5 else q
P = np.array(pts); seg = np.linalg.norm(np.diff(P, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
def at(s):
    s = float(np.clip(s, 0, cum[-1]-1e-6)); i = int(np.searchsorted(cum, s) - 1); i = max(0, min(i, len(seg)-1))
    t = (s - cum[i]) / seg[i]; p = P[i] + t*(P[i+1]-P[i]); u = (P[i+1]-P[i]) / seg[i]
    return p, np.array([u[1], -u[0]]), u
SE = np.array([13.4, 67.9]); u_face = np.array([math.sin(math.radians(256.0)), math.cos(math.radians(256.0))])
out_n = np.array([u_face[1], -u_face[0]]);  out_n = -out_n if out_n[1] > 0 else out_n
WIN_ALONG = 2.0
R = SE + WIN_ALONG*u_face + 0.2*out_n
S0, LAT = -59.12, 0.64
