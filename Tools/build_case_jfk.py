"""Build Content/Data/JFK/case.json for Sightlines (Dealey Plaza, 22 Nov 1963).

Every number here comes from a source listed in docs/JFK-DATA.md; values that had to be estimated are marked
"est" in the output so the game can say so. Run:  python -I Tools/build_case_jfk.py

Inputs (research/, downloaded by the scripts in research/tools):
  data-osm-dealey.json         OpenStreetMap geometry (ODbL) for streets, footprints, plaza features
  dl/lidar/wide/points.npy     USGS 3DEP lidar (TX_Pecos_Dallas_B3_2018): ground + roofs, NAVD88 metres
Coordinates out: Unreal centimetres, X = east, Y = south, Z = up, Z = 0 at 400 ft above sea level.
"""
import json, math, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "research")
OUT = os.path.join(ROOT, "Content", "Data", "JFK", "case.json")
FT = 0.3048
Z0_FT = 400.0
LAT0, LON0 = 32.77905, -96.80840
KX = math.cos(math.radians(LAT0)) * 111320.0
KY = 110574.0


def lxy(lat, lon):
    return np.array([(lon - LON0) * KX, (lat - LAT0) * KY])


def ue(xm, ym, zft):
    """local metres (east, north) + elevation in feet -> Unreal cm."""
    return [round(float(xm) * 100, 1), round(float(-ym) * 100, 1), round((float(zft) - Z0_FT) * 30.48, 1)]


def yaw_of(dx, dy):
    """Unreal yaw (deg) for a direction given in local (east, north)."""
    return math.degrees(math.atan2(-dy, dx))


osm = json.load(open(os.path.join(RES, "data-osm-dealey.json")))
W = osm["ways"]


def poly(key):
    return np.array([lxy(*p) for p in W[key]["latlon"]])


# ---------------------------------------------------------------------------------------------------------------
# Lidar: ground grid and roof heights
pts = np.load(os.path.join(RES, "dl", "lidar", "wide", "points.npy"))
LX = (pts[:, 1] - LON0) * KX
LY = (pts[:, 0] - LAT0) * KY
LZ = pts[:, 2] / FT
LC = pts[:, 3].astype(int)
ok = (LC != 7) & (LC != 18) & (LZ > 380) & (LZ < 700)
LX, LY, LZ, LC = LX[ok], LY[ok], LZ[ok], LC[ok]
GX0, GY0, GN, CELL = -170.0, -170.0, 341, 1.0      # terrain grid: local x,y from -170 to +170 m
gsel = LC == 2
ix = np.clip(((LX[gsel] - GX0) / CELL).round().astype(int), 0, GN - 1)
iy = np.clip(((LY[gsel] - GY0) / CELL).round().astype(int), 0, GN - 1)
S = np.zeros((GN, GN)); N = np.zeros((GN, GN))
np.add.at(S, (iy, ix), LZ[gsel]); np.add.at(N, (iy, ix), 1)
G = np.where(N > 0, S / np.maximum(N, 1), np.nan)
# fill holes (under buildings, the bridge) by repeated neighbour averaging
known = np.isfinite(G)
F = np.where(known, G, np.nanmean(G))
for it in range(400):
    P = np.pad(F, 1, mode="edge")
    avg = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4.0
    F = np.where(known, G, avg)
# light smoothing of lidar noise (3x3 median-ish)
P = np.pad(F, 1, mode="edge")
stack = np.stack([P[a:a + GN, b:b + GN] for a in range(3) for b in range(3)])
G = np.median(stack, axis=0)


def ground(x, y):
    fx = (x - GX0) / CELL; fy = (y - GY0) / CELL
    i0 = int(np.clip(math.floor(fx), 0, GN - 2)); j0 = int(np.clip(math.floor(fy), 0, GN - 2))
    tx = min(max(fx - i0, 0), 1); ty = min(max(fy - j0, 0), 1)
    a = G[j0, i0] * (1 - tx) + G[j0, i0 + 1] * tx
    b = G[j0 + 1, i0] * (1 - tx) + G[j0 + 1, i0 + 1] * tx
    return float(a * (1 - ty) + b * ty)


def inside(P, X, Y):
    res = np.zeros(len(X), bool); n = len(P)
    for i in range(n):
        x1, y1 = P[i]; x2, y2 = P[(i + 1) % n]
        if y1 == y2: continue
        res ^= ((y1 > Y) != (y2 > Y)) & (X < (x2 - x1) * (Y - y1) / (y2 - y1) + x1)
    return res


def roof_of(P, shrink=0.1):
    c = P.mean(axis=0); Q = c + (P - c) * (1 - shrink)
    m = inside(Q, LX, LY) & (LC != 2)
    if m.sum() < 20: return None
    z = LZ[m]
    return float(np.percentile(z, 60)), float(np.percentile(z, 97)), int(m.sum())


# ---------------------------------------------------------------------------------------------------------------
# The Elm Street path and the FBI survey (CE 884)
pts_elm = [lxy(*p) for p in W["elm_plaza"]["latlon"]]
if pts_elm[0][0] < pts_elm[-1][0]: pts_elm = pts_elm[::-1]
for k in ("elm_under", "elm_west"):
    q = [lxy(*p) for p in W[k]["latlon"]]
    if np.linalg.norm(q[0] - pts_elm[-1]) > np.linalg.norm(q[-1] - pts_elm[-1]): q = q[::-1]
    pts_elm += q[1:] if np.linalg.norm(q[0] - pts_elm[-1]) < 0.5 else q
ELM = np.array(pts_elm)


def polyline_at(Pl, s):
    seg = np.linalg.norm(np.diff(Pl, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
    if s <= 0:
        u = (Pl[1] - Pl[0]) / seg[0]; return Pl[0] + s * u, u
    if s >= cum[-1]:
        u = (Pl[-1] - Pl[-2]) / seg[-1]; return Pl[-1] + (s - cum[-1]) * u, u
    i = int(np.searchsorted(cum, s) - 1); t = (s - cum[i]) / seg[i]
    return Pl[i] + t * (Pl[i + 1] - Pl[i]), (Pl[i + 1] - Pl[i]) / seg[i]


def right_of(u):  # unit vector to the right of travel direction u (local east/north)
    return np.array([u[1], -u[0]])


def dm(d, m): return d + m / 60.0


CE884 = [  # frame, station ft, elev of K ft, angle R-K-H deg, line of sight K-R ft, handrail angle deg, K-B ft
    (161, 329.2, 429.25, dm(26, 58), 137.4, -dm(0, 7), 392.4),
    (166, 330.1, 429.20, dm(26, 52), 138.2, -dm(0, 7), 391.5),
    (185, 349.3, 428.13, dm(24, 14), 154.9, dm(0, 3), 372.5),
    (186, 350.8, 428.05, dm(24, 3), 156.3, dm(0, 3), 371.7),
    (207, 371.1, 427.02, dm(21, 50), 174.3, dm(0, 12), 350.9),
    (210, 373.4, 426.80, dm(21, 34), 176.9, dm(0, 22), 348.8),
    (222, 385.9, 426.11, dm(20, 23), 188.6, dm(0, 24), 336.4),
    (225, 388.3, 425.98, dm(20, 11), 190.8, dm(0, 26), 334.0),
    (231, 393.5, 425.69, dm(19, 47), 196.0, dm(0, 28), 329.0),
    (235, 396.8, 425.52, dm(19, 26), 199.0, dm(0, 30), 326.8),
    (240, 402.3, 425.21, dm(19, 1), 204.3, dm(0, 34), 320.4),
    (249, 410.0, 424.79, dm(18, 32), 211.9, dm(0, 40), 313.1),
    (255, 416.4, 424.46, dm(18, 3), 218.0, dm(0, 44), 307.1),
    (313, 465.3, 421.75, dm(15, 21), 265.3, dm(1, 28), 260.6),
]
STATION_C_FT = 465.3 - 230.8   # head shot was 230.8 ft from station C (Warren Report ch. 3) -> C = 2+34.5

# --- the Depository and the sniper's window ---
TS = poly("tsbd")[:-1]
# the true south-east corner (OSM also has a small jog vertex 1.3 m west of it on the south face)
SE = min(TS, key=lambda p: np.linalg.norm(p - np.array([13.4, 67.9])))
U_FACE = np.array([math.sin(math.radians(256.05)), math.cos(math.radians(256.05))])   # along south face, westward
N_OUT = np.array([U_FACE[1], -U_FACE[0]])
if N_OUT[1] > 0: N_OUT = -N_OUT
BAY = 29.6 / 7.0                     # 7 bays per facade (NPS nomination), ~14 ft (beams at 14-ft intervals)
WIN_W = 37.0 * 0.0254                # one sash, 37 in wide (museum's surviving TSBD window: 37 x 40.75 in)
MULLION = 0.40
WIN_ALONG = BAY / 2 - (WIN_W / 2 + MULLION / 2)   # east window of the corner bay, from the SE corner
MUZZLE_IN = 0.0                      # muzzle at the outer wall face (est; the FBI measured to "the end of the muzzle")
R_XY = SE + WIN_ALONG * U_FACE - MUZZLE_IN * N_OUT
K_RIGHT = None

# Refit the survey with the muzzle pinned at the window: unknowns = station 0+00 arc offset, K lateral offset
from scipy.optimize import least_squares
H = np.array([r[4] * math.cos(math.radians(r[3])) * FT for r in CE884])
Sst = np.array([r[1] * FT for r in CE884])


def resid(v):
    s0, lat = v; out = []
    for s, h in zip(Sst, H):
        p, u = polyline_at(ELM, s0 + s); k = p + lat * right_of(u)
        out.append(np.linalg.norm(k - R_XY) - h)
    return out


best = None
for g0 in np.linspace(-90, 30, 41):
    r = least_squares(resid, [g0, 0.5], bounds=([-150, -4], [150, 4]))
    if best is None or r.cost < best.cost: best = r
S0, K_RIGHT = [float(v) for v in best.x]
fit_rms_ft = float(np.sqrt(np.mean(np.square(resid(best.x))))) / FT
R_ELEV = float(np.mean([r[2] + r[4] * math.sin(math.radians(r[3])) for r in CE884]))
print(f"survey fit: station 0+00 at Elm arc {S0:.2f} m, K {K_RIGHT:.2f} m right of lane centre, rms {fit_rms_ft:.2f} ft")
print(f"muzzle elevation {R_ELEV:.2f} ft (CE 884 datum), window {WIN_ALONG:.2f} m from SE corner")


def station_xy(st_ft, lateral=0.0):
    p, u = polyline_at(ELM, S0 + st_ft * FT)
    return p + lateral * right_of(u), u


# K (the stand-in's back wound) vs today's road surface: CE 884 elevation minus lidar ground
k_above = [r[2] - ground(*station_xy(r[1])[0]) for r in CE884]
K_ABOVE_ROAD_FT = float(np.mean(k_above))
print("K above road (ft):", np.round(k_above, 2), "mean", round(K_ABOVE_ROAD_FT, 2))

# ---------------------------------------------------------------------------------------------------------------
# Motorcade path: Main St (westbound) -> right onto Houston (north) -> left onto Elm -> underpass -> beyond.
def chain(*keys):
    out = []
    for k in keys:
        q = [lxy(*p) for p in W[k]["latlon"]]
        out.append(np.array(q))
    return out


houston = np.vstack([poly("houston_n")[::-1], poly("houston_n2")[:1]])   # south -> north, ends at Elm
# Main east of Houston, from the east toward Houston
main_e = poly("main_east2"); main_e = main_e if main_e[0][0] > main_e[-1][0] else main_e[::-1]


def seg_intersect(A, B):
    """closest approach between two polylines -> point"""
    best = (1e9, None)
    for a in A:
        for b in B:
            d = np.linalg.norm(a - b)
            if d < best[0]: best = (d, (a + b) / 2)
    return best[1]


def fillet(p_in, u_in, p_out, u_out, radius):
    """circular arc from the line (p_in,u_in) to the line (p_out,u_out); returns points"""
    # corner = intersection of the two lines
    A = np.array([u_in, -u_out]).T
    t = np.linalg.solve(A, p_out - p_in)
    corner = p_in + t[0] * u_in
    ang = math.atan2(u_in[0] * u_out[1] - u_in[1] * u_out[0], np.dot(u_in, u_out))
    half = abs(ang) / 2
    d = radius / math.tan((math.pi - abs(ang)) / 2) if abs(ang) > 1e-3 else 0
    a0 = corner - u_in * d; a1 = corner + u_out * d
    sign = 1 if ang > 0 else -1
    n_in = np.array([-u_in[1], u_in[0]]) * sign
    centre = a0 + n_in * radius
    v0 = a0 - centre; v1 = a1 - centre
    th0 = math.atan2(v0[1], v0[0]); th1 = math.atan2(v1[1], v1[0])
    dth = (th1 - th0 + math.pi) % (2 * math.pi) - math.pi
    n = max(6, int(abs(dth) * radius / 0.5))
    arc = [centre + radius * np.array([math.cos(th0 + dth * i / n), math.sin(th0 + dth * i / n)]) for i in range(n + 1)]
    return corner, a0, a1, arc


# Houston approach direction and Elm departure direction
u_h = houston[-1] - houston[-2]; u_h = u_h / np.linalg.norm(u_h)
p_elm0, u_elm0 = polyline_at(ELM, 18.0)            # Elm direction just past the corner
corner_e, a0_e, a1_e, arc_e = fillet(houston[-2], u_h, p_elm0, u_elm0, 9.0)
s_a1 = float(np.dot(a1_e - ELM[0], u_elm0)) if True else 0
# Main -> Houston corner
u_m = main_e[-1] - main_e[-2]; u_m = u_m / np.linalg.norm(u_m)
u_h0 = houston[1] - houston[0]; u_h0 = u_h0 / np.linalg.norm(u_h0)
corner_m, a0_m, a1_m, arc_m = fillet(main_e[-2], u_m, houston[0], u_h0, 11.0)
# assemble: Main (from ~150 m east) -> arc -> Houston -> arc -> Elm (from the arc end) -> past the underpass
path = []
start = a0_m - u_m * 140.0
path += [start + u_m * d for d in np.arange(0, 140.0, 1.0)]
path += arc_m
hs = np.linalg.norm(a0_e - a1_m)
path += [a1_m + u_h * d for d in np.arange(0.5, hs, 1.0)]
path += arc_e
# Elm from the arc end along the OSM centreline
seg = np.linalg.norm(np.diff(ELM, axis=0), axis=1); cum = np.concatenate([[0], np.cumsum(seg)])
s_join = None
for s in np.arange(0, 40, 0.05):
    p, _ = polyline_at(ELM, s)
    if np.linalg.norm(p - a1_e) < 0.4: s_join = s; break
if s_join is None:
    s_join = float(np.argmin([np.linalg.norm(polyline_at(ELM, s)[0] - a1_e) for s in np.arange(0, 40, 0.05)]) * 0.05)
ELM_EXTRA = 350.0
for s in np.arange(s_join + 0.5, cum[-1] + ELM_EXTRA, 1.0):
    path.append(polyline_at(ELM, s)[0])
PATH = np.array(path)
pseg = np.linalg.norm(np.diff(PATH, axis=0), axis=1); pcum = np.concatenate([[0], np.cumsum(pseg)])
# path distance of the first Elm sample, so CE 884 stations (measured along Elm) map exactly onto path distance
i_first_elm = len(path) - len(np.arange(s_join + 0.5, cum[-1] + ELM_EXTRA, 1.0))
s_first_elm = s_join + 0.5
d_join = float(pcum[i_first_elm]) - 0.5


def path_d_of_station(st_ft):
    """distance along PATH (m) for a CE 884 station (ft) -- stations are measured along Elm."""
    s_elm = S0 + st_ft * FT
    return float(pcum[i_first_elm]) + (s_elm - s_first_elm)


print(f"path length {pcum[-1]:.1f} m; Elm join at path {d_join:.1f} m (Elm arc {s_join:.2f} m); "
      f"station C at path {path_d_of_station(STATION_C_FT):.1f} m")

# ---------------------------------------------------------------------------------------------------------------
# Timing: Zapruder camera 18.3 frames/s (FBI). Fit station(frame) through CE 884, then the documented approach.
FPS = 18.3
fr = np.array([r[0] for r in CE884], float); st = np.array([r[1] for r in CE884], float)
w = np.ones_like(fr); w[fr == 166] = 0.2      # 161/166 are only 0.9 ft apart in the table: down-weight one
A = np.vstack([np.ones_like(fr), fr - 237, (fr - 237) ** 2]).T
coef, *_ = np.linalg.lstsq(A * w[:, None], st * w, rcond=None)
st_fit = A @ coef
print("station fit residuals ft:", np.round(st - st_fit, 2))


def st_of_frame(f):
    return coef[0] + coef[1] * (f - 237) + coef[2] * (f - 237) ** 2


def v_of_frame(f):  # ft per frame -> mph
    return (coef[1] + 2 * coef[2] * (f - 237)) * FPS * 3600 / 5280


print(f"limo speed: Z161 {v_of_frame(161):.1f} mph, Z237 {v_of_frame(237):.1f}, Z313 {v_of_frame(313):.1f} "
      f"(avg Z161-313 {(st_of_frame(313) - st_of_frame(161)) / ((313 - 161) / FPS) * 3600 / 5280:.1f})")
# time base: t = 0 at Zapruder frame 133 (limousine first seen on Elm)
T_PRE = 42.0          # start the run this many seconds before Z133 (limo on Main St)
dt = 0.05
times = np.arange(-T_PRE, 40.0 + 1e-6, dt)
F161 = (161 - 133) / FPS; F313 = (313 - 133) / FPS
d161 = path_d_of_station(st_of_frame(161)); d313 = path_d_of_station(st_of_frame(313))
v161 = v_of_frame(161) * 0.44704; v313 = v_of_frame(313) * 0.44704
# before Z161: the fitted curve back to Z133, then the turn at ~6 mph, Houston and Main at ~11 mph (est).
dist = np.zeros_like(times)
d133 = path_d_of_station(st_of_frame(133))
V_TURN = 6.5 * 0.44704; V_STREET = 11.2 * 0.44704
d_turn_end = path_d_of_station(STATION_C_FT) + 4.0       # out of the corner just past station C
d_turn_start = d_join - (len(arc_e)) * 0.95 - 6.0          # braking for the corner on Houston
for i, t in enumerate(times):
    if t >= 0 and t <= F313 + 0.4:
        f = 133 + t * FPS
        dist[i] = path_d_of_station(st_of_frame(f))
    elif t > F313 + 0.4:
        pass
    else:
        dist[i] = np.nan
# after Z313: ~8.5 mph to ~Z330, then Greer accelerates (~3 mph per s) toward the underpass (est)
i0 = np.searchsorted(times, F313 + 0.4)
v = v_of_frame(133 + times[i0 - 1] * FPS) * 0.44704
for i in range(i0, len(times)):
    t = times[i]; f = 133 + t * FPS
    if f > 335: v = min(v + 1.35 * dt, 22.0)        # ~3 mph/s, capped near 50 mph
    dist[i] = dist[i - 1] + v * dt
# before Z133: integrate backwards with the documented-ish profile (est)
j = int(np.searchsorted(times, 0.0))
v = v_of_frame(133) * 0.44704
for i in range(j - 1, -1, -1):
    d_next = dist[i + 1]
    target = V_TURN if d_turn_start - 4 <= d_next <= d_turn_end + 2 else V_STREET
    v += np.clip(target - v, -1.2 * dt, 1.2 * dt)
    dist[i] = d_next - v * dt
print(f"limo path distance at start {dist[0]:.1f} m (Main St), at Z133 {dist[j]:.1f} m, end {dist[-1]:.1f} m")

# ---------------------------------------------------------------------------------------------------------------
# Zapruder's pedestal (HSCA vol. 6: pedestal top 12 ft above the Z312 street point; camera ~5 ft higher;
# ~70 ft from the President at the head shot; line of sight ~10 deg down).
k313, u313 = station_xy(st_of_frame(313), K_RIGHT)
road313 = ground(*station_xy(st_of_frame(313))[0])
nrm = right_of(u313)
best_p = None
for ang in np.linspace(-35, 35, 141):
    c, s_ = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    dirv = np.array([nrm[0] * c - nrm[1] * s_, nrm[0] * s_ + nrm[1] * c])
    p = k313 + dirv * (70 * FT)
    gz = ground(*p)
    score = abs(gz - (road313 + 12 - 3.5))       # pedestal ~3.5 ft tall, top 12 ft above the street
    if best_p is None or score < best_p[0]: best_p = (score, p, ang, gz)
ZAP = best_p[1]; ZAP_GROUND = best_p[3]; ZAP_TOP = road313 + 12.0
print(f"Zapruder pedestal at {ZAP.round(2)} (rotated {best_p[2]:.1f} deg from the perpendicular), ground {ZAP_GROUND:.1f}, top {ZAP_TOP:.1f} ft")

# ---------------------------------------------------------------------------------------------------------------
# The 1963 oak in front of the Depository: sized so the sightline to K is blocked from Z166 to Z209
# with an opening at Z186, clear at Z161 and from Z210 (Warren Report ch. 3; CE 884-893).
def k_world(frame_station):
    p, u = station_xy(frame_station, K_RIGHT)
    return np.array([p[0], p[1], ground(*station_xy(frame_station)[0]) + K_ABOVE_ROAD_FT])


R3 = np.array([R_XY[0], R_XY[1], R_ELEV])


def blocked(spheres, kp):
    d = kp - R3; L = np.linalg.norm(d); d = d / L
    for c, rad in spheres:
        t = np.dot(c - R3, d)
        if 0 < t < L and np.linalg.norm(R3 + d * t - c) < rad: return True
    return False


def oak_spheres(cx, cy, top, rad):
    # canopy = cluster of spheres; centre (cx, cy) on the grass north of Elm. top = elevation (ft) of canopy top.
    c = []
    base = top - 2 * rad / FT
    for dx, dy, dz, rr in ((0, 0, 0.55, 1.0), (0.45, 0.25, 0.35, 0.8), (-0.45, -0.2, 0.4, 0.8),
                           (0.2, -0.5, 0.3, 0.75), (-0.25, 0.5, 0.3, 0.75)):
        z = (base + (top - base) * dz) * FT
        c.append((np.array([cx + dx * rad, cy + dy * rad, z / FT]), rr * rad / FT))
    return [(np.array([p[0], p[1], p[2]]), r_ft) for p, r_ft in c]


def occl_pattern(spheres):
    out = {}
    for f in (161, 166, 175, 185, 186, 195, 207, 210, 222):
        st_ = st_of_frame(f)          # where the game puts the President at that frame
        kp = k_world(st_); kp_ft = np.array([kp[0] / FT, kp[1] / FT, kp[2]])
        R_ft = np.array([R3[0] / FT, R3[1] / FT, R3[2]])
        d = kp_ft - R_ft; L = np.linalg.norm(d); d = d / L; hit = False
        for c, r_ft in spheres:
            cf = np.array([c[0] / FT, c[1] / FT, c[2]])
            t = np.dot(cf - R_ft, d)
            if 0 < t < L and np.linalg.norm(R_ft + d * t - cf) < r_ft: hit = True
        out[f] = hit
    return out


want = {161: False, 166: True, 175: True, 185: True, 195: True, 207: True, 210: False, 222: False}
best_oak = None
for cx in np.arange(-12, 6, 0.75):
    for cy in np.arange(38, 58, 0.75):
        if np.linalg.norm(np.array([cx, cy]) - R_XY) < 12: continue
        for top in np.arange(445, 476, 1.5):
            for rad in (3.0, 3.6, 4.2, 4.8):
                sp = oak_spheres(cx, cy, top, rad)
                pat = occl_pattern(sp)
                score = sum(pat[f] != v for f, v in want.items())
                if best_oak is None or score < best_oak[0] or (score == best_oak[0] and rad < best_oak[4]):
                    best_oak = (score, cx, cy, top, rad, pat)
print("oak fit:", best_oak[:5], best_oak[5])
OAK = dict(x=best_oak[1], y=best_oak[2], top=best_oak[3], rad=best_oak[4])
# fill the fitted canopy with small clusters (r 0.55 m), then open a narrow hole along the Z186 sightline
big = oak_spheres(OAK["x"], OAK["y"], OAK["top"], OAK["rad"])
BIG = [(np.array([c[0], c[1], c[2] * FT]), r_ft * FT) for c, r_ft in big]
LEAF_R, SP = 0.5, 0.42
lo = np.min([c - r for c, r in BIG], axis=0); hi = np.max([c + r for c, r in BIG], axis=0)
small = []
for gx in np.arange(lo[0], hi[0] + SP, SP):
    for gy in np.arange(lo[1], hi[1] + SP, SP):
        for gz_ in np.arange(lo[2], hi[2] + SP, SP):
            q = np.array([gx, gy, gz_])
            depth = max(r - np.linalg.norm(q - c) for c, r in BIG)      # >0 inside the canopy
            if LEAF_R - 0.02 <= depth + LEAF_R and depth >= LEAF_R - 0.02 and depth < LEAF_R + 1.1:
                small.append([gx, gy, gz_, LEAF_R])
def seg_dist(p, a, b):
    ab = b - a; t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1); return np.linalg.norm(a + ab * t - p)
Rm = np.array([R_XY[0], R_XY[1], R_ELEV * FT])
def kpm(st_):
    k = k_world(st_); return np.array([k[0], k[1], k[2] * FT])
k186 = kpm(st_of_frame(186))
small = [q for q in small if seg_dist(np.array(q[:3]), Rm, k186) > q[3] + 0.02]
# keep Z185 hidden: a twig on the Z185 line where it crosses the canopy, clear of the Z186 line
k185 = kpm(st_of_frame(185))
cen = np.array([OAK["x"], OAK["y"], (OAK["top"] - OAK["rad"] / FT) * FT])
d185 = k185 - Rm; t185 = np.dot(cen - Rm, d185) / np.dot(d185, d185)
for dt_ in (0.0, -0.04, 0.04, -0.08, 0.08):
    tw = Rm + d185 * (t185 + dt_)
    r_tw = min(0.16, seg_dist(tw, Rm, k186) - 0.03)
    if r_tw > 0.05: small.append([tw[0], tw[1], tw[2], r_tw]); break
def blocked_m(k):
    return any(seg_dist(np.array(q[:3]), Rm, k) < q[3] for q in small)
# documented pattern (CE 884-893): blocked from Z166 to Z207 except the opening at Z186; clear at Z161 and Z210+
ST = {f: st_of_frame(f) for f in (161, 166, 185, 186, 207, 210)}
must_clear = [kpm(ST[f]) for f in (161, 186, 210)] + [kpm(st_of_frame(f)) for f in (215, 222)]
for f in (166, 175, 185, 195, 200, 207):
    kf = kpm(ST.get(f, st_of_frame(f)))
    if blocked_m(kf): continue
    d = kf - Rm
    tc = np.dot(np.array([OAK["x"], OAK["y"], (OAK["top"] - OAK["rad"] / FT) * FT]) - Rm, d) / np.dot(d, d)
    for dt_ in (0.0, -0.03, 0.03, -0.06, 0.06, -0.1, 0.1):
        tw = Rm + d * (tc + dt_)
        r_tw = min(0.3, min(seg_dist(tw, Rm, kc) for kc in must_clear) - 0.02)
        if r_tw > 0.03: small.append([tw[0], tw[1], tw[2], r_tw]); break
chk = {f: blocked_m(kpm(st_of_frame(f))) for f in (161, 166, 185, 186, 207, 210)}
print("oak leaf clusters", len(small), "blocked:", chk)
OAK_SPHERES = small

# ---------------------------------------------------------------------------------------------------------------
# Sun: NOAA solar position for 22 Nov 1963 12:30 CST at Dealey Plaza
def sun(lat, lon, y, mo, d, hh, mm, tz):
    import datetime
    dtu = datetime.datetime(y, mo, d, hh, mm) - datetime.timedelta(hours=tz)
    jd = 367 * dtu.year - int(7 * (dtu.year + int((dtu.month + 9) / 12)) / 4) + int(275 * dtu.month / 9) + dtu.day + 1721013.5 + (dtu.hour + dtu.minute / 60) / 24
    T = (jd - 2451545.0) / 36525
    L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360
    M = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    C = math.sin(math.radians(M)) * (1.914602 - T * (0.004817 + 0.000014 * T)) + math.sin(math.radians(2 * M)) * (0.019993 - 0.000101 * T) + math.sin(math.radians(3 * M)) * 0.000289
    lam = L0 + C - 0.00569 - 0.00478 * math.sin(math.radians(125.04 - 1934.136 * T))
    eps = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60 + 0.00256 * math.cos(math.radians(125.04 - 1934.136 * T))
    decl = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam))))
    yv = math.tan(math.radians(eps / 2)) ** 2
    eot = 4 * math.degrees(yv * math.sin(2 * math.radians(L0)) - 2 * e * math.sin(math.radians(M)) + 4 * e * yv * math.sin(math.radians(M)) * math.cos(2 * math.radians(L0)) - 0.5 * yv * yv * math.sin(4 * math.radians(L0)) - 1.25 * e * e * math.sin(2 * math.radians(M)))
    tst = (dtu.hour * 60 + dtu.minute + eot + 4 * lon) % 1440
    ha = tst / 4 - 180
    zen = math.degrees(math.acos(math.sin(math.radians(lat)) * math.sin(math.radians(decl)) + math.cos(math.radians(lat)) * math.cos(math.radians(decl)) * math.cos(math.radians(ha))))
    az = (math.degrees(math.atan2(math.sin(math.radians(ha)), math.cos(math.radians(ha)) * math.sin(math.radians(lat)) - math.tan(math.radians(decl)) * math.cos(math.radians(lat)))) + 180) % 360
    return 90 - zen, az


SUN_EL, SUN_AZ = sun(32.7790, -96.8085, 1963, 11, 22, 12, 30, -6)
print(f"sun at 12:30 CST: elevation {SUN_EL:.1f} deg, azimuth {SUN_AZ:.1f} deg")

# ---------------------------------------------------------------------------------------------------------------
# Output assembly
case = {"id": "jfk", "title": "Dealey Plaza", "subtitle": "Dallas, Texas - Friday 22 November 1963",
        "notes": "Geometry: FBI survey CE 884 fitted to OSM + USGS lidar (rms %.2f ft). See docs/JFK-DATA.md." % fit_rms_ft}

# terrain (every 2nd cell -> 2 m, keeps the mesh light; heights in cm)
STEP = 2
Gs = G[::STEP, ::STEP]
case["terrain"] = {"origin": ue(GX0, GY0, Z0_FT)[:2], "cell_cm": CELL * STEP * 100, "nx": int(Gs.shape[1]), "ny": int(Gs.shape[0]),
                   "z_cm": [round((float(z) - Z0_FT) * 30.48, 1) for z in Gs.flatten()],
                   "note": "rows go north (local +y = Unreal -Y); z = USGS 3DEP 2018 bare earth"}

# streets (centreline polylines + width) for surface colouring; sidewalks per NPS nomination
def ue_line(P): return [ue(p[0], p[1], ground(*p))[:2] for p in P]


streets = []
for key, width_ft, walk_l, walk_r, name in (
        ("elm_plaza", 40, 10, 0, "Elm St"), ("elm_under", 40, 10, 0, "Elm St"), ("elm_west", 40, 10, 0, "Elm St"),
        ("elm_east", 44, 10, 10, "Elm St"), ("main_plaza", 40, 0, 0, "Main St"), ("main_under", 40, 0, 0, "Main St"),
        ("main_east", 40, 0, 0, "Main St"), ("main_east2", 44, 10, 10, "Main St"),
        ("commerce_plaza", 40, 0, 10, "Commerce St"), ("commerce_under", 40, 0, 10, "Commerce St"),
        ("commerce_w", 40, 0, 10, "Commerce St"), ("houston_n", 52, 10, 10, "Houston St"), ("houston_n2", 52, 10, 10, "Houston St"),
        ("houston_s", 52, 10, 10, "Houston St"), ("elm_ext", 30, 6, 6, "Elm St extension"),
        ("commerce_ext", 26, 0, 0, "Commerce St extension")):
    if key not in W: continue
    streets.append({"name": name, "pts": ue_line(poly(key)), "width_cm": width_ft * 30.48,
                    "walk_left_cm": walk_l * 30.48, "walk_right_cm": walk_r * 30.48})
case["streets"] = streets
case["grass"] = [ue_line(poly("plaza_park"))]

# buildings standing in 1963 (OSM footprints, lidar roof heights)
B63 = [("tsbd", "Texas School Book Depository", "brick"), ("tsbd_annex2", "Depository rear dock", "brick"),
       ("daltex", "Dal-Tex Building", "brick"), ("daltex_b", "Elm St (500 block)", "brick"),
       ("daltex_c", "Elm St (500 block)", "brick"), ("daltex_d", "Elm St (500 block)", "brick"),
       ("records_c", "Dallas County Records Building", "stone"), ("records", "Records Building annex", "stone"),
       ("records_b", "Dallas County Criminal Courts Building", "stone"), ("old_red", "Old Red Courthouse", "redstone"),
       ("bldg_207_s_houston", "Post Office Terminal Annex", "stone")]
blds = []
for key, name, mat in B63:
    if key not in W: continue
    P = poly(key)[:-1]
    rf = roof_of(P)
    base = min(ground(*p) for p in P)
    if rf is None:
        rf = (base + 50, base + 52, 0)
    blds.append({"key": key, "name": name, "mat": mat, "footprint": [ue(p[0], p[1], base)[:2] for p in P],
                 "base_cm": ue(0, 0, base - 1.0)[2], "roof_cm": ue(0, 0, rf[0])[2], "parapet_cm": ue(0, 0, rf[0] + min(max(rf[1] - rf[0], 1.5), 4.0))[2],
                 "roof_ft_asl": round(rf[0], 1), "parapet_ft_asl": round(rf[1], 1), "lidar_pts": rf[2]})
    print(f"  {name:40s} base {base:6.1f}  roof {rf[0]:6.1f} ({rf[0] - base:5.1f} ft)  parapet {rf[1]:6.1f}  n={rf[2]}")
case["buildings"] = blds

# The Depository's own facade data (floors, bays, windows) for the detailed model
ts_base = ground(*SE)
FLOOR1 = 431.0
SILL_BELOW_MUZZLE_M = 0.14              # rifle resting low in the opening (est) so the scope line clears the raised sash
FLOOR6 = R_ELEV - (SILL_BELOW_MUZZLE_M + 25 * 0.0254) / FT
step = (FLOOR6 - FLOOR1) / 5
floors = [FLOOR1 + step * i for i in range(6)] + [FLOOR6 + step]
tsbd_roof = [b for b in blds if b["key"] == "tsbd"][0]
case["tsbd"] = {
    "se_corner": ue(SE[0], SE[1], ts_base)[:2], "u_face_south": [round(U_FACE[0], 5), round(-U_FACE[1], 5)],
    "n_out_south": [round(N_OUT[0], 5), round(-N_OUT[1], 5)],
    "floors_cm": [ue(0, 0, f)[2] for f in floors], "floors_ft_asl": [round(f, 2) for f in floors],
    "sidewalk_ft_asl": round(ts_base, 2), "bay_cm": BAY * 100, "bays": 7, "win_w_cm": WIN_W * 100, "mullion_cm": MULLION * 100,
    "sill_above_floor_cm": 25 * 2.54, "win_h_cm": 81.5 * 2.54, "sash_open_cm": 16 * 2.54, "wall_cm": 33,
    "sniper_window_along_cm": WIN_ALONG * 100, "len_s_cm": BAY * 7 * 100,
    "len_e_cm": max(float(np.dot(p - SE, -N_OUT)) for p in TS) * 100,
    "notes": "roof/parapet from lidar; 7 bays/facade and arched windows from the NPS nomination; window 37 in wide "
             "(surviving sash); sill 25 in (18 in above today's 7-in topping); floor 6 from the CE 884 muzzle; "
             "other floors interpolated (est); lower sash raised ~16 in (est from photos); wall 13 in at this floor (est); "
             "sill 14 cm under the muzzle (est) -> 6th floor at %.2f ft." % FLOOR6}

# rifle / shooter
eye_back = 0.78
case["shooter"] = {
    "muzzle": ue(R_XY[0], R_XY[1], R_ELEV), "muzzle_ft_asl": round(R_ELEV, 2),
    "muzzle_above_sidewalk_ft": round(R_ELEV - ts_base, 1),
    "aim_yaw": round(yaw_of(*(station_xy(st_of_frame(210))[0] - R_XY)), 2),
    "eye_back_cm": eye_back * 100, "eye_up_cm": 4.5,
    "rifle": {"name": "Mannlicher-Carcano M91/38 short rifle, 6.5x52mm, serial C2766", "model": "carcano_c2766",
              "muzzle_velocity_fps": 2165, "bullet_grains": 160, "bc_g1": 0.27,
              "min_shot_interval_s": 2.3, "rounds": 4,
              # the sights this weapon actually had (the viewer offers only these, plus the naked eye):
              # 4x scope - Klein's shipped it mounted (Warren Report ch. 4), Deputy Boone saw it when he found the rifle
              # (WC testimony), FBI and HSCA examined it; iron sights - fixed V-notch rear and blade front (HSCA vol. 1)
              "sights": ["iron", "scope"],
              "sights_note": ("The rifle had both sights. A 4x Ordnance Optics scope was mounted by Klein's on split rings on a "
                              "left-side mount (sold with it: $19.95 with the scope; found on the rifle; FBI and HSCA test-fired it). "
                              "The fixed military iron sights (V-notch rear, blade front) stayed usable under it: the HSCA firearms "
                              "panel said the scope sat high enough to see under, and that the iron sights could be as accurate under "
                              "100 yards and easier for rapid fire. Which sight the shooter used is not documented."),
              "scope": {"name": "Ordnance Optics 4x18 (Japan), crosshair reticle", "magnification": 4.0,
                        "fov_ft_at_100yd": 18.0, "true_fov_deg": round(2 * math.degrees(math.atan(9.0 / 300.0)), 3)}},
}

# CE 884 checkpoints (so the game can print the FBI numbers next to its own)
case["survey"] = [{"frame": r[0], "station_ft": r[1], "k": ue(*k_world(r[1])[:2], k_world(r[1])[2]),
                   "angle_deg": round(r[3], 3), "los_ft": r[4]} for r in CE884]
case["survey_fit_rms_ft"] = round(fit_rms_ft, 3)
case["k_above_road_cm"] = round(K_ABOVE_ROAD_FT * 30.48, 1)
case["k_right_cm"] = round(K_RIGHT * 100, 1)

# path: dense polyline with ground height
case["path"] = {"pts": [ue(p[0], p[1], ground(*p)) for p in PATH[::1]],
                "station_c_d_cm": round(path_d_of_station(STATION_C_FT) * 100, 1)}
case["timeline_motion"] = {"dt": dt, "t0": float(times[0]), "limo_d_cm": [round(float(d) * 100, 1) for d in dist],
                           "fps": FPS, "frame0": 133,
                           "note": "Z133..Z313 from CE 884 (quadratic fit); before Z133 and after Z313 estimated"}
case["sun"] = {"elevation": round(SUN_EL, 2), "azimuth": round(SUN_AZ, 2), "yaw": round(SUN_AZ - 90, 2)}

# vehicles (gaps behind/ahead of the limousine, est from photos/films)
case["vehicles"] = [
    {"id": "lead", "name": "Lead car (Dallas police, unmarked Ford)", "model": "sedan", "gap_cm": 3000, "len_cm": 530, "wid_cm": 200, "color": [0.92, 0.92, 0.9],
     "seats": [{"who": "Chief Jesse Curry (driving)", "x": 37, "y": -42}, {"who": "SA Winston Lawson", "x": 37, "y": 42},
               {"who": "Sheriff Bill Decker", "x": -73, "y": -42}, {"who": "SAIC Forrest Sorrels", "x": -73, "y": 42}]},
    {"id": "limo", "name": "SS-100-X, 1961 Lincoln Continental (Hess & Eisenhardt)", "model": "limo", "gap_cm": 0,
     "len_cm": 255 * 2.54, "wid_cm": 78.6 * 2.54, "wheelbase_cm": 156 * 2.54, "color": [0.02, 0.04, 0.12],
     "seats": [{"who": "SA William Greer (driving)", "x": 50, "y": -42}, {"who": "SA Roy Kellerman", "x": 50, "y": 42},
               {"who": "Nellie Connally", "x": -36, "y": -45, "jump": True}, {"who": "Gov. John Connally", "x": -36, "y": 45, "jump": True},
               {"who": "Jacqueline Kennedy", "x": -116, "y": -45}, {"who": "President John F. Kennedy", "x": -116, "y": 60, "target": True}]},
    {"id": "halfback", "name": "Secret Service follow-up car 'Halfback' (1955 Cadillac)", "model": "cadillac", "gap_cm": -760, "len_cm": 600, "wid_cm": 205, "color": [0.05, 0.05, 0.06],
     "seats": [{"who": "SA Sam Kinney (driving)", "x": 72, "y": -42}, {"who": "ATSAIC Emory Roberts", "x": 72, "y": 42},
               {"who": "Kenneth O'Donnell", "x": 4, "y": -45}, {"who": "Dave Powers", "x": 4, "y": 45},
               {"who": "SA George Hickey", "x": -38, "y": -42}, {"who": "SA Glen Bennett", "x": -38, "y": 42},
               {"who": "SA Clint Hill (running board)", "x": 60, "y": -116, "stand": True}, {"who": "SA Jack Ready (running board)", "x": 60, "y": 116, "stand": True},
               {"who": "SA William McIntyre (running board)", "x": -70, "y": -116, "stand": True}, {"who": "SA Paul Landis (running board)", "x": -70, "y": 116, "stand": True}]},
    {"id": "vp", "name": "Vice-presidential car (1964 Lincoln convertible)", "model": "sedan_open", "gap_cm": -3600, "len_cm": 545, "wid_cm": 200, "color": [0.12, 0.12, 0.14],
     "seats": [{"who": "Hurchel Jacks (driving)", "x": 37, "y": -42}, {"who": "SA Rufus Youngblood", "x": 37, "y": 42},
               {"who": "Sen. Ralph Yarborough", "x": -73, "y": -48}, {"who": "Lady Bird Johnson", "x": -73, "y": 0},
               {"who": "Vice President Lyndon Johnson", "x": -73, "y": 48}]},
    {"id": "m1", "name": "Motorcycle: Officer B.J. Martin", "model": "moto", "gap_cm": -420, "lat_cm": -175, "len_cm": 230, "wid_cm": 90, "color": [0.1, 0.1, 0.1], "seats": [{"who": "Officer B.J. Martin", "x": -10, "y": 0, "rider": True}]},
    {"id": "m2", "name": "Motorcycle: Officer Bobby Hargis", "model": "moto", "gap_cm": -330, "lat_cm": -110, "len_cm": 230, "wid_cm": 90, "color": [0.1, 0.1, 0.1], "seats": [{"who": "Officer Bobby Hargis", "x": -10, "y": 0, "rider": True}]},
    {"id": "m3", "name": "Motorcycle: Officer James Chaney", "model": "moto", "gap_cm": -330, "lat_cm": 120, "len_cm": 230, "wid_cm": 90, "color": [0.1, 0.1, 0.1], "seats": [{"who": "Officer James Chaney", "x": -10, "y": 0, "rider": True}]},
    {"id": "m4", "name": "Motorcycle: Officer Douglas Jackson", "model": "moto", "gap_cm": -420, "lat_cm": 185, "len_cm": 230, "wid_cm": 90, "color": [0.1, 0.1, 0.1], "seats": [{"who": "Officer Douglas Jackson", "x": -10, "y": 0, "rider": True}]},
]
JFK_SEAT_Y = 0.60      # JFK's back-wound point ~0.6 m right of the car's centreline (est from photos)
LANE_OFFSET_CM = round((K_RIGHT - JFK_SEAT_Y) * 100, 1)
for v in case["vehicles"]:
    v["lat_cm"] = round(v.get("lat_cm", 0) + LANE_OFFSET_CM, 1)
    for st in v["seats"]:
        if st.get("target"): st["y"] = JFK_SEAT_Y * 100
        if st["who"].startswith("Gov."): st["y"] = (JFK_SEAT_Y - 0.15) * 100
case["lane_offset_cm"] = LANE_OFFSET_CM

# bystanders (positions from published maps and the films; approximate, marked est)
def at_station(st_ft, lateral_m, ground_offset_ft=0.0):
    p, u = station_xy(st_ft, lateral_m)
    return p, u


people = []


def person(name, p, face_xy, pose="stand", note="est", z_extra_ft=0.0):
    z = ground(*p) + z_extra_ft
    people.append({"who": name, "pos": ue(p[0], p[1], z), "yaw": round(yaw_of(*(np.array(face_xy) - p)), 1), "pose": pose, "note": note})


# Zapruder + Sitzman on the pedestal (HSCA)
lane313, _ = station_xy(st_of_frame(300))
person("Abraham Zapruder (filming)", ZAP, lane313, z_extra_ft=ZAP_TOP - ZAP_GROUND, note="HSCA vol. 6: pedestal top 12 ft above the street at Z312, ~70 ft from JFK")
person("Marilyn Sitzman", ZAP + (ZAP - k313) / np.linalg.norm(ZAP - k313) * 0.55 + right_of(u313) * 0.0 + np.array([0.4, 0.3]), lane313, z_extra_ft=ZAP_TOP - ZAP_GROUND)
for nm, st_, lat in (("Bill Newman", 478, 7.0), ("Gayle Newman", 480, 7.2), ("Newman child", 477, 7.0), ("Newman child", 481, 7.5)):
    p, u = at_station(st_, lat); person(nm, p, p - right_of(u) * 5)
for nm, st_, lat in (("Mary Moorman (camera)", 476, -8.0), ("Jean Hill", 473, -8.2), ("Charles Brehm", 444, -7.4), ("Joe Brehm (son)", 445, -7.1),
                     ("James Altgens (AP photographer)", 452, -7.0), ("Phil Willis", 365, -7.3), ("Linda Willis", 362, -7.2), ("Hugh Betzner", 335, -7.3),
                     ("Robert Croft", 392, -7.5), ("Beatrice Hester", 470, -9.0), ("Charles Hester", 468, -9.0)):
    p, u = at_station(st_, lat); person(nm, p, p + right_of(u) * 5)
for nm, st_, lat in (("Emmett Hudson (steps)", 430, 11.5), ("Man on steps", 428, 12.5), ("Man on steps", 433, 13.0),
                     ("'Umbrella Man' (Louie Witt)", 398, 6.9), ("'Dark complected man'", 401, 6.9), ("Bystander", 360, 7.0),
                     ("Bystander", 352, 7.2), ("Bystander", 343, 7.0), ("Bystander", 320, 7.0)):
    p, u = at_station(st_, lat); person(nm, p, p - right_of(u) * 5)
# Brennan: 120 ft from the window, 107 ft from the entrance (Warren Report ch. 3)
ent = SE + 3.5 * BAY * U_FACE
best_b = None
for x in np.arange(-10, 40, 0.25):
    for y in np.arange(20, 66, 0.25):
        p = np.array([x, y]); zb = ground(*p) + 3.5
        d_win = math.sqrt(np.sum((p - R_XY) ** 2) + ((R_ELEV - zb) * FT) ** 2) / FT
        d_ent = np.linalg.norm(p - ent) / FT
        sc = abs(d_win - 120) + abs(d_ent - 107)
        if best_b is None or sc < best_b[0]: best_b = (sc, p)
BRENNAN = best_b[1]; WALL_H_FT = 2.6
person("Howard Brennan (retaining wall)", BRENNAN, R_XY, pose="sit", note="Warren Report: 107 ft from the entrance, 120 ft from the window", z_extra_ft=WALL_H_FT)
# Depository employees on the front steps and at the 5th floor windows under the nest
for i, nm in enumerate(("Billy Lovelady", "William Shelley", "Buell Wesley Frazier", "Sarah Stanton", "Carolyn Arnold", "Depository employee", "Depository employee")):
    p = ent + N_OUT * (1.2 + 0.6 * (i % 2)) + U_FACE * (-1.5 + 0.55 * i); person(nm, p, p + N_OUT * 5)
for i, nm in enumerate(("Harold Norman (5th floor)", "Bonnie Ray Williams (5th floor)", "James Jarman (5th floor)")):
    p = SE + U_FACE * (WIN_ALONG + i * 1.35) - N_OUT * 0.9
    people.append({"who": nm, "pos": ue(p[0], p[1], floors[4] + 0.0), "yaw": round(yaw_of(*N_OUT), 1), "pose": "kneel", "note": "Warren Report ch. 3/4"})
# Tague by the triple underpass (Main St south curb), railroad men on the bridge, Bowers' tower
mp = poly("main_plaza"); mp = mp if mp[0][0] > mp[-1][0] else mp[::-1]
p_t, u_t = polyline_at(mp, np.sum(np.linalg.norm(np.diff(mp, axis=0), axis=1)) - 6.0)
person("James Tague (hit by debris)", p_t - right_of(u_t) * 6.6, p_t)
# railroad men along the bridge's east rail above Elm
for i in range(12):
    s_ = cum[-1] - 1.0 if False else None
p_ub, u_ub = station_xy(STATION_C_FT + 495 - 2, 0)
bridge_dir = np.array([u_ub[1], -u_ub[0]])
for i in range(12):
    p = p_ub + bridge_dir * (-4 + 1.1 * i) - u_ub * 0.5
    people.append({"who": "Railroad worker (S.M. Holland group)" if i else "S.M. Holland", "pos": ue(p[0], p[1], 424.0),
                   "yaw": round(yaw_of(*(-u_ub)), 1), "pose": "stand", "note": "on the triple underpass; est"})
# crowds on Houston (west side, both curbs near the Depository) and on Main east of Houston
hn = houston
for i in range(36):
    t = 0.08 + 0.9 * (i / 36.0)
    p = hn[0] + (hn[-1] - hn[0]) * t
    u = (hn[-1] - hn[0]) / np.linalg.norm(hn[-1] - hn[0])
    side = -1 if i % 2 == 0 else 1
    q = p + right_of(u) * side * (8.6 + 0.6 * (i % 3)) + u * (0.4 * (i % 4))
    person("Bystander (Houston St)", q, p)
for i in range(30):
    p = main_e[0] + (main_e[-1] - main_e[0]) * (0.25 + 0.7 * i / 30.0)
    u = (main_e[-1] - main_e[0]) / np.linalg.norm(main_e[-1] - main_e[0])
    side = -1 if i % 2 == 0 else 1
    q = p + right_of(u) * side * (7.8 + 0.5 * (i % 3))
    person("Bystander (Main St)", q, p)
# Main/Houston intersection: nearest points of the two centrelines
hpts = [lxy(*p) for p in W["houston_n"]["latlon"]]
mpts = [lxy(*p) for p in W["main_east"]["latlon"]] + [lxy(*p) for p in W["main_plaza"]["latlon"]]
best_i = min(((np.linalg.norm(a - b), (a + b) / 2) for a in hpts for b in mpts), key=lambda q: q[0])[1]
NIX = best_i + np.array([-10.5, -9.5])          # west of Houston's west curb, south of Main's south curb (est)
person("Orville Nix (filming)", NIX, k313)
case["people"] = people
case["zapruder"] = {"pos": ue(ZAP[0], ZAP[1], ZAP_TOP + 5.0), "note": "camera ~5 ft above the pedestal top (HSCA)"}
# behind the stockade fence on the knoll, a few metres west of its corner (where the acoustic shot was placed)
fc = poly("fence_knoll")
f_corner, f_next = fc[1], fc[2]
f_dir = (f_next - f_corner) / np.linalg.norm(f_next - f_corner)
f_n = np.array([-f_dir[1], f_dir[0]])
if f_n[1] < 0: f_n = -f_n                               # parking-lot side (north)
KNOLL = f_corner + f_dir * 3.0 + f_n * 0.6
def vp(name, p, h_ft, look, note, fov=55):
    return {"name": name, "eye": ue(p[0], p[1], ground(*p) + h_ft), "look": look, "fov": fov, "note": note}
def station_pt(st_, lat):
    return station_xy(st_, lat)[0]
case["viewpoints"] = [
    vp("Howard Brennan, on the retaining wall at Houston and Elm", BRENNAN, WALL_H_FT + 3.3, "window", "watched the 6th-floor window (Warren Report)"),
    vp("Mary Moorman and Jean Hill, south side of Elm", station_pt(476, -8.0), 5.0, "target", "Moorman's Polaroid was taken about Z315"),
    vp("James Altgens (AP), south curb of Elm", station_pt(452, -7.0), 5.3, "target", "his photo matches about Z255 (Warren Report)"),
    vp("Bill and Gayle Newman, north curb of Elm", station_pt(478, 7.0), 5.3, "target", "closest bystanders at the head shot"),
    vp("Orville Nix, Main and Houston", NIX, 5.3, "target", "his film shows the head shot from the south-east"),
    vp("Stockade fence on the knoll", KNOLL, 5.4, "target", "where the 1979 acoustic study placed a fourth shot"),
    vp("Lee Bowers, railroad tower", tw if False else SE + np.array([-60.0, 45.0]), 14 + 5.0, "knoll", "14 ft above the tracks, watching the area behind the fence"),
    {"name": "From the President's seat", "eye": "target_head", "look": "window", "fov": 70, "note": "what he could see behind him"},
]
case["knoll_point"] = ue(KNOLL[0], KNOLL[1], ground(*KNOLL) + 4.6)
# ---- the Tague curb mark (south curb of Main St near the underpass; position along the curb estimated)
mu = poly("main_under"); mu = mu if mu[0][0] > mu[-1][0] else mu[::-1]   # east end first = bridge east face
me = poly("main_east")
u_main = (me[-2] - mu[0]) / np.linalg.norm(me[-2] - mu[0])             # pointing east along Main
s_main = np.array([u_main[1], -u_main[0]]);  s_main = s_main if s_main[1] < 0 else -s_main   # toward the south curb
TAGUE_CURB = mu[0] + u_main * 7.0 + s_main * 6.1
TAGUE_STAND = TAGUE_CURB + s_main * 2.2 + u_main * 1.0
for pp in people:
    if pp["who"].startswith("James Tague"):
        pp["pos"] = ue(TAGUE_STAND[0], TAGUE_STAND[1], ground(*TAGUE_STAND)); pp["note"] = "Warren Report ch. 3; spot estimated"
def wp_world(p2, z_off_ft, note, dashed=False):
    return {"at": "world", "p": ue(p2[0], p2[1], ground(*p2) + z_off_ft), "note": note, "dashed": dashed}
JFK, JBC = "President John F. Kennedy", "Gov. John Connally"
def single_bullet(note_first):
    return [
        {"at": "muzzle"},
        {"at": "person", "who": JFK, "mark": "back", "note": note_first},
        {"at": "person", "who": JFK, "mark": "throat", "note": "exits the President's throat"},
        {"at": "person", "who": JBC, "mark": "back_right", "note": "enters the Governor's back by the right armpit"},
        {"at": "person", "who": JBC, "mark": "chest_right", "note": "shatters his 5th rib, exits below the right nipple"},
        {"at": "lerp", "a": 4, "b": 7, "t": 0.36, "note": "right wrist: in on the back, 2 in above the joint"},
        {"at": "lerp", "a": 4, "b": 7, "t": 0.50, "note": "out the palm side"},
        {"at": "person", "who": JBC, "mark": "thigh_left", "note": "stops in the left thigh, 5-6 in above the knee (found on his stretcher)"},
    ]
def head_shot(with_tague):
    # Warren Report p. 76-77: lead on the inside of the windshield with cracks in the outer layer, made from inside by
    # "either fragment found in the front seat"; a dent in the chrome strip over the windshield "to the left of the rear
    # view mirror support", with "some uncertainty whether [it] was present prior"; the 44.6 gr nose fragment "on the
    # seat beside the driver"; the 21.0 gr base fragment "along the right side of the front seat"; three lead particles
    # "on the rug underneath the left jump seat". Which fragment made which mark was not determined: those legs are dashed.
    br = [
        {"from": 2, "path": [{"at": "car", "car": "limo", "p": [118, 4, 117], "note": "fragment: lead on the inside of the windshield, cracks in the outer layer"},
                             {"at": "car", "car": "limo", "p": [63, -12, 53], "note": "44.6-gr nose fragment found on the seat beside the driver", "dashed": True}]},
        {"from": 2, "path": [{"at": "car", "car": "limo", "p": [111, -12, 132], "note": "dent in the chrome strip left of the mirror support (may predate the shooting)", "dashed": True},
                             {"at": "car", "car": "limo", "p": [63, 70, 53], "note": "21-gr base fragment found along the right side of the front seat", "dashed": True}]},
        {"from": 2, "path": [{"at": "car", "car": "limo", "p": [-30, -45, 39], "note": "3 lead particles on the rug under Mrs. Connally's (left) jump seat"}]},
    ]
    if with_tague:
        br.append({"from": 2, "path": [wp_world(TAGUE_CURB, 0.4, "possibly a fragment: lead smear on the Main St curb", True),
                                       wp_world(TAGUE_STAND, 5.2, "concrete chip grazes James Tague's cheek", True)]})
    return {"path": [{"at": "muzzle"},
                     {"at": "person", "who": JFK, "mark": "head_entry", "note": "enters the back of the President's head"},
                     {"at": "person", "who": JFK, "mark": "head_exit", "note": "exits the upper right of the skull, breaks up"}],
            "branches": br}
hs_wc = head_shot(True); hs_h = head_shot(False)
case["scenarios"] = [
    {"name": "Warren Commission (1964)",
     "summary": "Three shots from the 6th-floor window within 4.8 to 7.9+ s. One missed (which one was not determined); one went through the President's neck and probably all of Gov. Connally's wounds; the last hit his head at Z313.",
     "src": "Warren Report ch. 3",
     "bullets": [
        {"id": "wc_miss", "tag": "miss", "label": "Missed shot (which of the three: not determined)", "impact_frame": None, "appear_frame": 313,
         "path": [{"at": "muzzle"}, wp_world(TAGUE_CURB, 0.4, "possible: lead smear on the Main St curb (no copper, so not an intact bullet)", True),
                  wp_world(TAGUE_STAND, 5.2, "concrete chip grazes James Tague's cheek", True)],
         "notes": ["The Commission could not say which shot missed or where it went.",
                   "If it was the first, it may have hit the oak and been deflected; two men on the underpass said a shot hit near them (no trace found).",
                   "The curb mark could also be from a head-shot fragment. Dashed = possible, not established."]},
        dict(id="wc_399", tag="CE 399", label="The single bullet (Commission Exhibit 399)", impact_frame=217.5, band=[210, 225],
             path=single_bullet("enters the President's upper back"),
             notes=["Between Z210 and Z225 (drawn at Z217.5). Weighed 158.6 of its original 160-161 grains.",
                    "Connally said his right palm was on his left thigh, so one bullet could pass chest, wrist and thigh."]),
        dict(id="wc_head", tag="head shot", label="The head shot", impact_frame=313, path=hs_wc["path"], branches=hs_wc["branches"],
             notes=["265.3 ft from the window, 15 deg 21 min down.",
                    "Either large fragment could have made either mark, so which one went where is dashed. Positions in the car are approximate."]),
     ]},
    {"name": "House Select Committee on Assassinations (1979)",
     "summary": "Four shots from the police radio recording: three from the window, one from behind the fence on the knoll that missed. The acoustic evidence was rejected by a National Academy of Sciences panel in 1982.",
     "src": "HSCA vol. 6, table II",
     "bullets": [
        {"id": "h_1", "tag": "shot 1", "label": "Shot 1 (Z157-161): missed", "impact_frame": 159, "band": [157, 161],
         "path": [{"at": "muzzle"}, {"at": "person", "who": JFK, "mark": "back", "note": "direction only: it missed; where it went was not determined", "dashed": True}],
         "notes": ["The Committee concluded the first shot missed; no impact point was identified."]},
        dict(id="h_2", tag="shot 2", label="Shot 2 (Z188-191): the single bullet", impact_frame=189.5, band=[188, 191],
             path=single_bullet("enters the President's upper back (through the oak's leaves)"),
             notes=["Same wounds as the Commission's single bullet, 1.6 s after shot 1."]),
        {"id": "h_3", "tag": "shot 3 (knoll)", "label": "Shot 3 (Z295-296): from the knoll, missed", "impact_frame": 295.5, "band": [295, 296], "from": "knoll",
         "path": [{"at": "knoll"}, {"at": "person", "who": JFK, "mark": "head_entry", "note": "direction only: missed; no bullet or mark was ever found", "dashed": True}],
         "notes": ["From the acoustic analysis only; the National Academy of Sciences rejected that evidence in 1982."]},
        dict(id="h_4", tag="shot 4", label="Shot 4 (Z312): the head shot", impact_frame=312, path=hs_h["path"], branches=hs_h["branches"],
             notes=["Either large fragment could have made either mark, so which one went where is dashed. Positions in the car are approximate."]),
     ]},
]
case["oak"] = {"pos": ue(OAK["x"], OAK["y"], ground(OAK["x"], OAK["y"])), "top_cm": ue(0, 0, OAK["top"])[2], "radius_cm": OAK["rad"] * 100,
               "leaves": [ue(q[0], q[1], q[2] / FT) + [round(q[3] * 100, 1)] for q in OAK_SPHERES],
               "note": "1963 live oak sized to the FBI occlusion test (CE 884-893): blocked Z166-Z209, gap at Z186"}
# Stemmons Freeway sign: on Zapruder's line to the President between Z207 and Z225, by the north curb
kz207 = station_xy(st_of_frame(207), K_RIGHT)[0]; kz225 = station_xy(st_of_frame(225), K_RIGHT)[0]
mid = (kz207 + kz225) / 2
dline = mid - ZAP; Lmid = np.linalg.norm(dline); dline = dline / Lmid
def lateral_of(p):  # signed distance right (north) of the Elm centreline
    best = (1e9, 0)
    for s_ in np.arange(0, 200, 0.25):
        q, u = polyline_at(ELM, s_); d = np.linalg.norm(p - q)
        if d < best[0]: best = (d, float(np.dot(p - q, right_of(u))))
    return best[1]
t_ = None
for tt in np.arange(0.5, Lmid, 0.05):
    if lateral_of(ZAP + dline * tt) < 7.1: t_ = tt; break
sign_p = ZAP + dline * t_
ang_span = abs(math.atan2(*(kz225 - ZAP)[::-1]) - math.atan2(*(kz207 - ZAP)[::-1]))
sign_w = 2 * t_ * math.tan(ang_span / 2) * 0.92
case["signs"] = [{"name": "Stemmons Freeway sign", "pos": ue(sign_p[0], sign_p[1], ground(*sign_p)), "yaw": round(yaw_of(*dline) + 90, 1),
                  "w_cm": round(sign_w * 100, 1), "h_cm": 120, "bottom_cm": 185,
                  "note": "placed/sized so it hides the President from Zapruder between Z207 and Z225 (Warren Report ch. 3)"}]
print(f"Stemmons sign width {sign_w:.2f} m at {t_:.1f} m from Zapruder")
# plaza structures
def ue_poly(key, base_off_ft=0.0):
    P = poly(key)[:-1]; base = min(ground(*p) for p in P)
    return [ue(p[0], p[1], base)[:2] for p in P], base


props = []
for key, name, h_ft, mat in (("pergola_n", "Bryan Pergola (north)", 14.0, "concrete"), ("pergola_s", "South pergola", 14.0, "concrete"),
                             ("peristyle_n", "North peristyle", 13.0, "concrete"), ("peristyle_s", "South peristyle", 13.0, "concrete")):
    if key in W:
        fp, base = ue_poly(key)
        props.append({"name": name, "kind": "extrude", "footprint": fp, "base_cm": ue(0, 0, base - 0.5)[2], "top_cm": ue(0, 0, base + h_ft)[2], "mat": mat})
for key, name in (("pool_n", "North reflecting pool"), ("pool_s", "South reflecting pool")):
    if key in W:
        fp, base = ue_poly(key)
        props.append({"name": name, "kind": "pool", "footprint": fp, "base_cm": ue(0, 0, base - 0.3)[2], "top_cm": ue(0, 0, base + 1.2)[2], "mat": "water"})
fence = poly("fence_knoll")
props.append({"name": "Picket fence on the knoll", "kind": "fence", "pts": [ue(p[0], p[1], ground(*p)) for p in fence], "h_cm": 152, "mat": "wood"})
# Dealey statue
if "dealey_statue" in W:
    fp, base = ue_poly("dealey_statue")
    props.append({"name": "George Dealey statue", "kind": "extrude", "footprint": fp, "base_cm": ue(0, 0, base)[2], "top_cm": ue(0, 0, base + 22)[2], "mat": "granite"})
# Triple underpass: bridge deck along the rail line, top handrail at 428.45 ft (CE 884), deck ~424 ft (lidar)
rail = poly("rail_triple")
xs = [lxy(*p) for p in W["rail_triple"]["latlon"]]
props.append({"name": "Triple Underpass (railroad bridge)", "kind": "bridge",
              "pts": [ue(p[0], p[1], 424.0) for p in rail], "deck_top_cm": ue(0, 0, 424.0)[2], "deck_bottom_cm": ue(0, 0, 419.0)[2],
              "rail_top_cm": ue(0, 0, 428.45)[2], "width_cm": 2600,
              "note": "deck elevation from lidar, top handrail 428.45 ft from CE 884 (K-B columns)"})
# the concrete retaining wall Brennan sat on (est. 2.6 ft)
props.append({"name": "Retaining wall (Houston and Elm)", "kind": "box", "pos": ue(BRENNAN[0], BRENNAN[1], ground(*BRENNAN) - 0.5),
              "size_cm": [320, 45, (WALL_H_FT + 0.5) * 30.48], "yaw": round(yaw_of(*U_FACE), 1), "mat": "concrete"})
# Bowers' tower: 14 ft above the tracks, ~50 yards NW of the Depository's back (Warren Report ch. 3)
tw = SE + np.array([-60.0, 45.0])
props.append({"name": "Union Terminal tower (Lee Bowers)", "kind": "box", "pos": ue(tw[0], tw[1], ground(*tw)), "size_cm": [420, 420, 14 * 30.48 + 300], "yaw": 14, "mat": "brick"})
case["props"] = props

# the documented timeline (Zapruder frames at 18.3 fps; clock times from the Warren Report / police logs)
case["events"] = [
    {"frame": None, "t": -40.0, "clock": "12:29", "text": "Motorcade turns from Main St onto Houston St (approx.)", "src": "WR ch. 2"},
    {"frame": 133, "text": "Zapruder resumes filming: limousine on Elm St", "src": "Zapruder film"},
    {"frame": 160, "text": "Possible first shot (HSCA ~Z160; many analysts Z150-160)", "src": "HSCA vol. 6", "kind": "shot?"},
    {"frame": 166, "text": "Oak tree hides the President from the 6th-floor window", "src": "CE 884, WR ch. 3"},
    {"frame": 186, "text": "Brief gap in the leaves (President visible)", "src": "CE 891"},
    {"frame": 202, "text": "Phil Willis photo (Willis 5)", "src": "WR ch. 3"},
    {"frame": 207, "text": "Stemmons sign hides the President from Zapruder", "src": "WR ch. 3"},
    {"frame": 210, "text": "Clear view again from the window (WR: neck shot between Z210 and Z225)", "src": "CE 893, WR ch. 3", "kind": "shot?"},
    {"frame": 225, "text": "President reacting, hands toward throat", "src": "WR ch. 3"},
    {"frame": 231, "text": "Gov. Connally's own estimate of when he was hit: Z231-234", "src": "WR ch. 3"},
    {"frame": 255, "text": "James Altgens photo (AP)", "src": "WR ch. 3"},
    {"frame": 313, "text": "Fatal head shot: 265.3 ft from the window, 15 deg 21 min below horizontal", "src": "WR ch. 3, CE 884", "kind": "shot"},
    {"frame": 368, "text": "Agent Clint Hill reaches the back of the limousine (approx.)", "src": "Zapruder film"},
    {"frame": 486, "text": "Zapruder film ends", "src": "Zapruder film"},
    {"frame": None, "t": 330.0, "clock": "12:36", "text": "Limousine reaches Parkland Hospital (approx.)", "src": "WR ch. 2"},
    {"frame": None, "t": 1800.0, "clock": "1:00 pm", "text": "President Kennedy pronounced dead", "src": "WR ch. 2"},
]
case["clock_at_z133"] = "12:30"
case["clock_note"] = "Shots at about 12:30 pm CST; the exact second was not recorded. Frame timing is exact to 1/18.3 s."

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(case, open(OUT, "w"), separators=(",", ":"))
print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB;", len(people), "people,", len(blds), "buildings")
