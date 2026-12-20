"""Build Content/Data/Butler/case.json for Sightlines (Butler Farm Show, Butler, PA - 13 July 2024).

Every number comes from a source listed in docs/BUTLER-DATA.md. Each value is one of:
  documented  stated in an official record            measured   read from the lidar / map data
  derived     computed from documented material       estimated  my inference (marked "est" so the game can say so)
Run:  python -I Tools/build_case_butler.py

Inputs (research/butler, made by the scripts in research/butler/tools):
  geo/lidar_points.npz     USGS 3DEP lidar (PA_WesternPA_2019), NAD83(2011) / UTM 17N, NAVD88 metres
  geo/osm.json             OpenStreetMap (ODbL): footprints, roads, fences
  geo/positions.json       positions georeferenced from the reports' figures + lidar (build_positions.py)
  work/roofs.json          gable fits of the roofs that matter (roofs.py)
  timeline.json            the timed record with sources (build_timeline.py)
Coordinates out: Unreal centimetres, X = grid east, Y = grid south, Z = up, Z = 0 at 400 m NAVD88. Origin UTM
586700 E, 4523400 N. Grid north is 0.67 deg east of true north here.
"""
import datetime, json, math, os, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "research", "butler")
OUT = os.path.join(ROOT, "Content", "Data", "Butler", "case.json")
sys.path.insert(0, os.path.join(RES, "tools"))
from site_grid import load_osm, way_utm, in_poly          # noqa: E402
from pyproj import Transformer                            # noqa: E402
from scipy import ndimage                                 # noqa: E402

E0, N0, Z0 = 586700.0, 4523400.0, 400.0
GRID_CONV = 0.67                    # true azimuth = grid azimuth + 0.67 deg
YD = 0.9144
T_LL2UTM = Transformer.from_crs("EPSG:6318", "EPSG:6346", always_xy=True)
T0_CLOCK = 18 * 3600 + 11 * 60 + 32  # 18:11:32 EDT, the first shot (House Task Force App. V)


def ue(x, y, z):
    """local metres (east, north) + NAVD88 metres -> Unreal cm."""
    return [round(float(x) * 100, 1), round(float(-y) * 100, 1), round((float(z) - Z0) * 100, 1)]


def yaw_of(dx, dy):
    """Unreal yaw (deg) of a direction given in local (east, north)."""
    return round(math.degrees(math.atan2(-dy, dx)), 2)


def az_dir(az):
    """unit (east, north) of a grid azimuth in degrees."""
    return np.array([math.sin(math.radians(az)), math.cos(math.radians(az))])


def az_of(d):
    return math.degrees(math.atan2(d[0], d[1])) % 360


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def ll_local(latlon):
    lat = np.array([p[0] for p in latlon]); lon = np.array([p[1] for p in latlon])
    e, n = T_LL2UTM.transform(lon, lat)
    return np.column_stack([e - E0, n - N0])


def tclock(s):
    """'18:05:00' (EDT) -> seconds from the first shot."""
    p = [float(x) for x in s.split(":")]
    return p[0] * 3600 + p[1] * 60 + (p[2] if len(p) > 2 else 0.0) - T0_CLOCK


# ---------------------------------------------------------------------------------------------------------------
# Inputs
POS = json.load(open(os.path.join(RES, "geo", "positions.json"), encoding="utf-8"))
IT = {i["id"]: i for i in POS["items"]}
ROOFS = {r["id"]: r for r in json.load(open(os.path.join(RES, "work", "roofs.json"), encoding="utf-8"))}
TL = json.load(open(os.path.join(RES, "timeline.json"), encoding="utf-8"))
nodes, ways, rels = load_osm(os.path.join(RES, "geo", "osm.json"))
lid = np.load(os.path.join(RES, "geo", "lidar_points.npz"))
LX, LY, LZ, LC = lid["x"] - E0, lid["y"] - N0, lid["z"], lid["classification"]
gps = float(np.median(lid["gps_time"])) + 1e9
LIDAR_DATE = (datetime.datetime(1980, 1, 6) + datetime.timedelta(seconds=gps)).date().isoformat()


def P(id_):
    return np.array(IT[id_]["local_xy"], float)


# ---------------------------------------------------------------------------------------------------------------
# Ground: 1 m grid of the lidar's bare-earth points, holes (under buildings) filled from their edges
GX0, GY0, GN, CELL = -220.0, -220.0, 501, 1.0
g = LC == 2
ix = np.round((LX[g] - GX0) / CELL).astype(int); iy = np.round((LY[g] - GY0) / CELL).astype(int)
ok = (ix >= 0) & (ix < GN) & (iy >= 0) & (iy < GN)
S = np.zeros((GN, GN)); N = np.zeros((GN, GN))
np.add.at(S, (iy[ok], ix[ok]), LZ[g][ok]); np.add.at(N, (iy[ok], ix[ok]), 1)
G = np.where(N > 0, S / np.maximum(N, 1), np.nan)
known = np.isfinite(G)
F = np.where(known, G, np.nanmean(G))
for _ in range(500):
    Pd = np.pad(F, 1, mode="edge")
    F = np.where(known, G, (Pd[:-2, 1:-1] + Pd[2:, 1:-1] + Pd[1:-1, :-2] + Pd[1:-1, 2:]) / 4.0)
Pd = np.pad(F, 1, mode="edge")
G = np.median(np.stack([Pd[a:a + GN, b:b + GN] for a in range(3) for b in range(3)]), axis=0)


def ground(x, y):
    fx = min(max((x - GX0) / CELL, 0), GN - 1.001); fy = min(max((y - GY0) / CELL, 0), GN - 1.001)
    i, j = int(fx), int(fy); tx, ty = fx - i, fy - j
    return float((G[j, i] * (1 - tx) + G[j, i + 1] * tx) * (1 - ty) + (G[j + 1, i] * (1 - tx) + G[j + 1, i + 1] * tx) * ty)


def in_region(p, m=0.0):
    return GX0 + m <= p[0] <= GX0 + (GN - 1) * CELL - m and GY0 + m <= p[1] <= GY0 + (GN - 1) * CELL - m


def inside(Pl, x, y):
    return bool(in_poly(np.vstack([Pl, Pl[:1]]), np.array([x]), np.array([y]))[0])


def clip_half(poly, R, n):
    """the part of polygon poly where (p - R) . n >= 0 (Sutherland-Hodgman)."""
    out = []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        sa, sb = float(np.dot(a - R, n)), float(np.dot(b - R, n))
        if sa >= 0: out.append(a)
        if (sa > 0 > sb) or (sa < 0 < sb): out.append(a + (b - a) * (sa / (sa - sb)))
    return out


# ---------------------------------------------------------------------------------------------------------------
# Buildings: OSM footprints; roofs from the lidar (a gable fit where one was made, else a flat roof at the median)
NAMES = {1197259287: "AGR Building 6 (the roof Crooks fired from)", 1301247421: "AGR Building 2", 1304247890: "AGR Building 3",
         1301891124: "AGR two-storey section (local snipers, 2nd floor)", 1306269015: "AGR Building 9", 1197259278: "American Glass Research",
         1197259284: "AGR Building 4", 1301199951: "Barn 16 (north barn: Hercules 2)", 1301199950: "Barn 15 (middle barn)",
         1301199949: "Barn 14 (south barn: Hercules 1)", 608473755: "Building 19", 642237336: "Farm Show office"}
AGR_IDS = {1197259287, 1301247421, 1304247890, 1301891124, 1306269015, 1197259278, 1197259284}
BARN_IDS = {1301199951, 1301199950, 1301199949}
warehouse = ll_local(IT["green_warehouse_T6"]["polygon_latlon"])[:-1]
blds, BLD = [], []          # BLD: (footprint, roof function) for people standing on roofs
bmask = np.zeros((GN, GN), bool)
gx, gy = np.meshgrid(GX0 + np.arange(GN) * CELL, GY0 + np.arange(GN) * CELL)
def footprint(w):
    U = way_utm(w, nodes)
    return np.column_stack([U[:, 0] - E0, U[:, 1] - N0])[:-1]


# the AGR complex is mapped as building parts; an outline that only wraps parts is skipped
part_c = [footprint(w).mean(0) for w in ways.values() if "building:part" in w.get("tags", {}) and len(w["nodes"]) >= 4]
for wid, w in ways.items():
    tags = w.get("tags", {})
    if ("building" not in tags and "building:part" not in tags) or len(w["nodes"]) < 4 or w["nodes"][0] != w["nodes"][-1]: continue
    Pl = footprint(w)
    c = Pl.mean(0)
    if not in_region(c, 6): continue
    if "building" in tags and any(inside(Pl, *q) for q in part_c): continue
    base = min(ground(*p) for p in Pl)
    cen = Pl.mean(0); shr = cen + (Pl - cen) * np.maximum(0, 1 - 0.7 / np.maximum(np.linalg.norm(Pl - cen, axis=1, keepdims=True), 1e-6))
    box = (LX > Pl[:, 0].min()) & (LX < Pl[:, 0].max()) & (LY > Pl[:, 1].min()) & (LY < Pl[:, 1].max()) & (LC != 2)
    ins = in_poly(np.vstack([shr, shr[:1]]), LX[box], LY[box])
    zr = LZ[box][ins]; zr = zr[zr > base + 1.8]
    r = ROOFS.get(wid)
    gable = r is not None and r.get("fit_rms", 9) < 0.3 and max(r.get("pitch_neg_deg", 90), r.get("pitch_pos_deg", 90)) < 30
    if len(zr) < 15 and not gable: continue          # not there when the lidar was flown (caravans, sheds)
    b = {"key": "w%d" % wid, "name": NAMES.get(wid, tags.get("name", "building")), "mat": "metal", "windows": False,
         "footprint": [ue(p[0], p[1], 0)[:2] for p in Pl], "base_cm": ue(0, 0, base)[2]}
    if wid in AGR_IDS: b["wall_color"] = [205, 200, 186]; b["roof_color"] = [176, 178, 176]
    elif wid in BARN_IDS: b["wall_color"] = [226, 226, 218]; b["roof_color"] = [142, 148, 146]
    if gable:
        R = np.array(r["ridge_point_utm"]) - [E0, N0]; nn = unit(r["neg_side_dir"])
        rz, sn, sp = r["ridge_z"], r["slope_neg_side"], r["slope_pos_side"]

        def rf(x, y, R=R, nn=nn, rz=rz, sn=sn, sp=sp):
            s = float(np.dot(np.array([x, y]) - R, nn))
            return rz - (sn * s if s > 0 else sp * -s)
        b["tops_cm"] = [ue(0, 0, rf(*p))[2] for p in Pl]
        b["roof_faces"] = [[ue(q[0], q[1], rf(*q)) for q in face] for face in (clip_half(list(Pl), R, nn), clip_half(list(Pl), R, -nn)) if len(face) >= 3]
        b["roof_cm"] = ue(0, 0, rz)[2]
        b["note"] = "measured: gable fitted to the lidar (rms %.2f m), ridge %.2f m, eaves %.2f / %.2f m NAVD88" % (r["fit_rms"], rz, r["eave_neg_z"], r["eave_pos_z"])
    else:
        top = float(np.percentile(zr, 50))

        def rf(x, y, top=top):
            return top
        b["roof_cm"] = ue(0, 0, top)[2]; b["parapet_cm"] = b["roof_cm"]
        b["note"] = "measured: lidar median roof height %.2f m NAVD88 (%d points)" % (top, len(zr))
    if abs(c - warehouse.mean(0)).max() < 12:
        b["name"] = "Green warehouse (FBI trajectory T6 hit its barn door)"; b["wall_color"] = [70, 112, 82]
    blds.append(b); BLD.append((Pl, rf, wid))
    bmask |= in_poly(np.vstack([Pl, Pl[:1]]), gx.ravel(), gy.ravel()).reshape(GN, GN)

# The rest of the AGR complex. OpenStreetMap maps the complex as one outline (relation 16191705: outer way with two
# courtyards) and details only some of it as parts. What is left - the north end, where Crooks climbed up - is
# built here from the lidar: 1 m cells grouped into flat roofs wherever the height stays within about half a metre.
outer = footprint(ways[1197259285]); courts = [footprint(ways[i]) for i in (1301350634, 1303114830)]
pts_g = (gx.ravel(), gy.ravel())
rest = in_poly(np.vstack([outer, outer[:1]]), *pts_g).reshape(GN, GN) & ~bmask
for cp in courts: rest &= ~in_poly(np.vstack([cp, cp[:1]]), *pts_g).reshape(GN, GN)
ng = (LC != 2)
ci_ = np.floor((LX[ng] - GX0) / CELL + 0.5).astype(int); cj_ = np.floor((LY[ng] - GY0) / CELL + 0.5).astype(int)
okc = (ci_ >= 0) & (ci_ < GN) & (cj_ >= 0) & (cj_ < GN)
ci_, cj_, zz = ci_[okc], cj_[okc], LZ[ng][okc]
hi = zz > G[cj_, ci_] + 1.5
Sm = np.zeros((GN, GN)); Nm = np.zeros((GN, GN))
np.add.at(Sm, (cj_[hi], ci_[hi]), zz[hi]); np.add.at(Nm, (cj_[hi], ci_[hi]), 1)
rest &= ndimage.binary_opening(rest, iterations=1)                     # drop one-cell slivers along the mapped parts
RH = np.where(Nm > 0, Sm / np.maximum(Nm, 1), np.nan)
idx = ndimage.distance_transform_edt(~(np.isfinite(RH) & rest), return_distances=False, return_indices=True)
RH = RH[idx[0], idx[1]]                                                # cells without a return take their neighbour's
RH = ndimage.median_filter(RH, size=3)
bins = np.round(RH / 0.6).astype(int)
n_rest = 0
for bv in np.unique(bins[rest]):
    lab_, nl = ndimage.label(rest & (bins == bv))
    for k in range(1, nl + 1):
        reg = lab_ == k
        if reg.sum() < 4: continue
        top = float(np.median(RH[reg])); base = float(np.min(G[reg]))
        # rows of cells -> rectangles, joined upward while the run stays the same
        runs = {}
        for j in np.nonzero(reg.any(1))[0]:
            row = np.flatnonzero(reg[j]); cuts = np.flatnonzero(np.diff(row) > 1)
            for a_, b_ in zip(np.r_[row[0], row[cuts + 1]], np.r_[row[cuts], row[-1]]):
                prev = runs.pop((j - 1, a_, b_), None)
                runs[(j, a_, b_)] = prev if prev is not None else j
        for (j1, a_, b_), j0 in runs.items():
            xa, xb = GX0 + (a_ - 0.5) * CELL, GX0 + (b_ + 0.5) * CELL
            ya, yb = GY0 + (j0 - 0.5) * CELL, GY0 + (j1 + 0.5) * CELL
            Pl = np.array([[xa, ya], [xb, ya], [xb, yb], [xa, yb]])
            blds.append({"key": "agr_rest%d" % n_rest, "name": "AGR complex, north end", "mat": "metal", "windows": False, "wall_color": [205, 200, 186], "roof_color": [176, 178, 176],
                         "footprint": [ue(q[0], q[1], 0)[:2] for q in Pl], "base_cm": ue(0, 0, base)[2], "roof_cm": ue(0, 0, top)[2], "parapet_cm": ue(0, 0, top)[2],
                         "note": "measured: roof height from the lidar (%.2f m NAVD88); outline from OpenStreetMap's AGR International relation" % top})
            BLD.append((Pl, (lambda x, y, top=top: top), -1)); n_rest += 1
bmask |= rest
print("buildings: %d (%d with fitted gables, %d blocks for the unmapped north end of AGR); lidar flown %s" % (len(blds), sum("roof_faces" in b for b in blds), n_rest, LIDAR_DATE))


def roof_z(x, y):
    """height of the modelled roof (or the ground) under a point."""
    for Pl, rf, _ in BLD:
        if inside(Pl, x, y): return rf(x, y)
    return ground(x, y)


def bld(wid):
    return next(b for b in BLD if b[2] == wid)


# ---------------------------------------------------------------------------------------------------------------
# Trees: lidar returns above 3 m outside the buildings, as leaf spheres on a 3 m grid
TC = 3.0
tn = int((GN - 1) * CELL / TC)
veg = (LC != 2) & (LX > GX0) & (LX < GX0 + tn * TC) & (LY > GY0) & (LY < GY0 + tn * TC)
vx, vy, vz = LX[veg], LY[veg], LZ[veg]
ci = np.clip(((vx - GX0) / CELL).astype(int), 0, GN - 1); cj = np.clip(((vy - GY0) / CELL).astype(int), 0, GN - 1)
near_b = ndimage.binary_dilation(bmask, iterations=2)
wt = P("water_tower")
keep = (~near_b[cj, ci]) & (vz - G[cj, ci] > 3.0) & (vz - G[cj, ci] < 45.0) & (np.hypot(vx - wt[0], vy - wt[1]) > 14.0)
vx, vy, vz = vx[keep], vy[keep], vz[keep]
ti = ((vx - GX0) / TC).astype(int); tj = ((vy - GY0) / TC).astype(int)
order = np.lexsort((vz, ti, tj)); ti, tj, vz, vx, vy = ti[order], tj[order], vz[order], vx[order], vy[order]
cellid = tj * tn + ti
starts = np.r_[0, np.flatnonzero(np.diff(cellid)) + 1, len(cellid)]
top = np.full((tn, tn), np.nan); bot = np.full((tn, tn), np.nan)
for a, bnd in zip(starts[:-1], starts[1:]):
    z = vz[a:bnd]
    if len(z) < 6 or z[-1] - z[0] < 1.5: continue          # wires and poles: few returns, no depth
    j, i = divmod(int(cellid[a]), tn)
    top[j, i] = float(np.percentile(z, 96)); bot[j, i] = float(np.percentile(z, 15))
lab, nlab = ndimage.label(np.isfinite(top), structure=np.ones((3, 3)))
trees = []
h2tree = P("tree_blocking_H2")
RLEAF = 2.15
for k in range(1, nlab + 1):
    jj, ii = np.nonzero(lab == k)
    if len(jj) < 2: continue
    # big clumps (tree rows, woods) are cut into 12 m tiles so each piece has its own trunk
    for key in sorted(set(zip(jj // 4, ii // 4))):
        sel = (jj // 4 == key[0]) & (ii // 4 == key[1])
        cj_, ci_ = jj[sel], ii[sel]
        leaves = []
        for j, i in zip(cj_, ci_):
            x, y = GX0 + (i + 0.5) * TC, GY0 + (j + 0.5) * TC
            z = top[j, i] - RLEAF * 0.75
            low = max(bot[j, i], ground(x, y) + 2.5)
            while True:
                leaves.append(ue(x, y, z) + [round(RLEAF * 100)])
                z -= 2.7
                if z < low: break
        b_ = int(np.argmax(top[cj_, ci_]))
        x, y = GX0 + (ci_[b_] + 0.5) * TC, GY0 + (cj_[b_] + 0.5) * TC
        t = {"name": "tree", "pos": ue(x, y, ground(x, y)), "top_cm": ue(0, 0, top[cj_[b_], ci_[b_]])[2], "trunk_cm": 22 if top[cj_[b_], ci_[b_]] - ground(x, y) < 12 else 32,
             "leaves": leaves}
        # the game rejects a tree early if a sight line passes more than 2.5 radii from a point 1.2 radii under its top:
        # pick the radius so that test always contains every leaf
        Lf = np.array(leaves, float); px_, py_ = t["pos"][0], t["pos"][1]
        rad = 150.0
        for _ in range(60):
            if (np.linalg.norm(Lf[:, :3] - [px_, py_, t["top_cm"] - 1.2 * rad], axis=1) + Lf[:, 3]).max() <= 2.5 * rad: break
            rad += 50.0
        t["radius_cm"] = rad
        if min(math.hypot(GX0 + (i + 0.5) * TC - h2tree[0], GY0 + (j + 0.5) * TC - h2tree[1]) for j, i in zip(cj_, ci_)) < 4.0:
            t["name"] = "tree south of the AGR lot"
            t["note"] = "documented: hid the east end of the AGR roof from the north-barn counter-snipers (HSGAC, Task Force). measured: top %.1f m above the ground in the %s lidar (leaf-off, four years earlier)" % (top[cj_[b_], ci_[b_]] - ground(x, y), LIDAR_DATE[:4])
        trees.append(t)
print("trees: %d with %d leaf spheres" % (len(trees), sum(len(t["leaves"]) for t in trees)))

# ---------------------------------------------------------------------------------------------------------------
# The stage (documented: where; estimated: its size and height - the stage was not there when the lidar was flown)
POD = P("podium_trump")                                    # Trump's speaking position (Task Force fig. 7 pin)
FACE_AZ = IT["podium_trump"]["facing_true_deg"] - GRID_CONV   # ~290 deg grid: normal to the bleacher rows
FW, RT = az_dir(FACE_AZ), az_dir(FACE_AZ + 90)
DECK_H = 1.40                                              # est
DECK_Z = ground(*POD) + DECK_H
stage_c = POD - FW * 2.3
stage_fp = [stage_c + FW * 3.8 + RT * s for s in (-7.0, 7.0)] + [stage_c - FW * 4.2 + RT * s for s in (7.0, -7.0)]
props = [
    {"name": "stage", "kind": "platform", "footprint": [ue(p[0], p[1], 0)[:2] for p in stage_fp], "base_cm": ue(0, 0, ground(*POD) - 0.3)[2],
     "top_cm": ue(0, 0, DECK_Z)[2], "color": [70, 72, 84],
     "note": "position documented (Task Force fig. 7, Senate fig. p. 23); size 14 x 8 m and deck height 1.4 m estimated"},
    {"name": "podium", "kind": "box", "pos": ue(*(POD + FW * 0.5), DECK_Z), "size_cm": [45, 62, 115], "yaw": yaw_of(*FW), "color": [40, 46, 96], "collide": False,
     "note": "estimated size; it does not block sight lines in the replay, because what it hid is not documented"},
]


def bleacher(name, poly, note):
    """a bleacher prop + seated rows from its four corners; it faces the podium."""
    c = poly.mean(0); want = unit(POD - c)
    best = max(range(4), key=lambda i: float(np.dot(unit(np.array([(poly[(i + 1) % 4] - poly[i])[1], -(poly[(i + 1) % 4] - poly[i])[0]])) * (1 if np.dot(np.array([(poly[(i + 1) % 4] - poly[i])[1], -(poly[(i + 1) % 4] - poly[i])[0]]), (poly[i] + poly[(i + 1) % 4]) / 2 - c) > 0 else -1), want)))
    a, b_ = poly[best], poly[(best + 1) % 4]
    mid = (a + b_) / 2; nrm = unit(mid - c); along = unit(b_ - a)
    width = float(np.linalg.norm(b_ - a)); depth = float(max(np.dot(mid - q, nrm) for q in poly))
    rows = max(3, int(round(depth / 0.62))); tread = depth / rows; rise = 0.36
    gz = ground(*mid)
    props.append({"name": name, "kind": "bleachers", "pos": ue(mid[0], mid[1], gz), "yaw": yaw_of(*nrm), "width_cm": round(width * 100),
                  "rows": rows, "rise_cm": rise * 100, "tread_cm": round(tread * 100, 1), "note": note})
    for r in range(rows):
        q0 = mid - nrm * (r * tread + 0.05); q1 = mid - nrm * ((r + 1) * tread - 0.05)
        strip = [q0 - along * width / 2, q0 + along * width / 2, q1 + along * width / 2, q1 - along * width / 2]
        crowds.append({"name": "%s, row %d" % (name, r + 1), "area": [ue(p[0], p[1], 0)[:2] for p in strip], "per_m2": 2.6, "seated": True,
                       "z_cm": ue(0, 0, gz + (r + 1) * rise)[2], "face_yaw": yaw_of(*nrm), "yaw_jitter": 18, "seed": 11 + r + len(crowds),
                       "note": "illustrative: the bleacher is documented, the people on it are not"})
    return dict(mid=mid, nrm=nrm, along=along, width=width, depth=depth, rows=rows, tread=tread, rise=rise, gz=gz, poly=poly)


crowds = []
BN = bleacher("north bleacher", ll_local(IT["bleacher_north"]["polygon_latlon"]), "estimated: outline traced from the Task Force's drone photo (+/-3 m)")
BC = bleacher("centre bleacher", ll_local(IT["bleacher_center"]["polygon_latlon"]), "estimated: outline traced from the Task Force's drone photo (+/-3 m)")
sc = P("bleacher_south"); sn_ = unit(POD - sc); sa = np.array([-sn_[1], sn_[0]])
BS = bleacher("south bleacher", np.array([sc + sn_ * 3 - sa * 6, sc + sn_ * 3 + sa * 6, sc - sn_ * 3 + sa * 6, sc - sn_ * 3 - sa * 6]),
              "estimated: only its centre shows in the Task Force's drone photo (+/-5 m); size assumed like the others")


def on_bleacher(Bk, p):
    """height of the seat row under a point on a bleacher (or the ground beside it)."""
    back = float(np.dot(Bk["mid"] - p, Bk["nrm"])); side = abs(float(np.dot(p - Bk["mid"], Bk["along"])))
    if 0 <= back <= Bk["depth"] and side <= Bk["width"] / 2:
        return Bk["gz"] + (min(int(back / Bk["tread"]), Bk["rows"] - 1) + 1) * Bk["rise"], True
    return ground(*p), False


# the crowd in front of the stage (documented only as "extended north-west" of the stage)
cf = POD + FW * 9.0
crowd_fp = [cf + RT * -22, cf + RT * 22, cf + FW * 52 + RT * 34, cf + FW * 52 + RT * -34]
crowds.append({"name": "crowd in front of the stage", "area": [ue(p[0], p[1], 0)[:2] for p in crowd_fp], "per_m2": 0.55, "seated": False,
               "face_yaw": yaw_of(*-FW), "yaw_jitter": 22, "seed": 7,
               "note": "illustrative: about 15,000 attended and the crowd extended north-west of the stage (Independent Review Panel); nobody's place in it is documented"})

# other things on the ground
jt = P("jumbotron_trailer_T5")
props.append({"name": "jumbo screen trailer", "kind": "box", "pos": ue(jt[0], jt[1], ground(*jt)), "size_cm": [760, 250, 420], "yaw": yaw_of(*RT), "color": [38, 38, 42],
              "note": "estimated: the dark trailer behind the north bleacher in the Task Force's drone photo (+/-4 m); size assumed"})
pc = P("psp_car_camera")
props.append({"name": "state police car (its camera filmed Crooks)", "kind": "box", "pos": ue(pc[0], pc[1], ground(*pc)), "size_cm": [480, 190, 150], "yaw": 0, "color": [232, 232, 232],
              "note": "derived: Task Force fig. 8 pin (+/-4 m); parked once Crooks was known to be on the roof"})
props.append({"name": "water tower", "kind": "cylinder", "pos": ue(wt[0], wt[1], ground(*wt)), "h_cm": round(IT["water_tower"]["height_m"] * 100), "radius_cm": 420, "color": [196, 204, 210],
              "note": "measured: top %.1f m above the ground (lidar); shape simplified" % IT["water_tower"]["height_m"]})
sw = P("crooks_photographed")
props.append({"name": "low concrete wall (where Crooks sat, 17:14)", "kind": "box", "pos": ue(sw[0], sw[1] + 0.25, ground(*sw)), "size_cm": [320, 40, 78], "yaw": 0, "mat": "concrete", "color": [176, 171, 158],
              "note": "documented: a 2.5-3 ft concrete wall (House Task Force). Its position is the Task Force's pin for where he was photographed (+/-3 m); its length and direction are assumed"})
ac = P("crooks_ac_climb")
props.append({"name": "air-conditioning units (where Crooks climbed up)", "kind": "box", "pos": ue(ac[0], ac[1], ground(*ac)), "size_cm": [160, 110, 125], "yaw": 0, "color": [150, 154, 150],
              "note": "derived: committee marker georeferenced (+/-5 m); the units' size is assumed"})
for fid, nm in (("fence_outer", "outer chain-link fence (AGR side)"), ("fence_inner", "inner chain-link fence (rally side)")):
    pl = [p for p in ll_local(IT[fid]["polyline_latlon"]) if in_region(p, 2)]
    props.append({"name": nm, "kind": "rail", "pts": [ue(p[0], p[1], ground(*p)) for p in pl], "h_cm": 183, "color": [150, 152, 156],
                  "note": "measured: OpenStreetMap line; height 6 ft assumed"})

# roads and lots (OpenStreetMap), for the look of the ground only
WIDTH = {"primary": 1100, "secondary": 900, "tertiary": 800, "residential": 700, "unclassified": 650, "service": 480, "track": 320}
streets = []
for wid, w in ways.items():
    hw = w.get("tags", {}).get("highway")
    if hw not in WIDTH: continue
    U = way_utm(w, nodes)
    run = []
    for p in np.column_stack([U[:, 0] - E0, U[:, 1] - N0]):
        if in_region(p, 3): run.append(p)
        else:
            if len(run) > 1: streets.append({"name": w["tags"].get("name", hw), "pts": [ue(q[0], q[1], 0)[:2] for q in run], "width_cm": WIDTH[hw]})
            run = []
    if len(run) > 1: streets.append({"name": w["tags"].get("name", hw), "pts": [ue(q[0], q[1], 0)[:2] for q in run], "width_cm": WIDTH[hw]})

# ---------------------------------------------------------------------------------------------------------------
# The shooter: prone at the ridge of AGR Building 6
B6 = ROOFS[1197259287]
EYE_XY = P("crooks_firing")                                 # derived: mean of four report markers (E) on the lidar ridge (N)
EYE_Z = roof_z(*EYE_XY) + 0.27                              # est: a prone shooter's eye above the roof
TRUMP_H = 1.90                                              # est (commonly given height; not in the official record)
HEAD0 = np.array([POD[0], POD[1], DECK_Z + TRUMP_H * 0.93])
aim = unit(np.array([POD[0] - EYE_XY[0], POD[1] - EYE_XY[1], HEAD0[2] - EYE_Z]))
MUZ = np.array([EYE_XY[0], EYE_XY[1], EYE_Z]) + aim * 0.7155 - np.array([0, 0, 0.052])     # rifle model: eye 71.55 cm behind the muzzle, 5.2 cm above the bore
RANGE_M = float(np.linalg.norm(HEAD0 - MUZ))
print("Crooks eye %.2f m NAVD88 (ridge %.2f), muzzle -> Trump's head %.1f m = %.1f yd, grid azimuth %.1f" % (EYE_Z, B6["ridge_z"], RANGE_M, RANGE_M / YD, az_of(aim[:2])))
SIGHTS_NOTE = ("The rifle carried an enclosed red-dot sight marked AEMS and flip-up iron sights, both visible in the FBI's laboratory photo; it had no "
               "magnifying scope. Which sight Crooks used, and whether the flip-ups were raised on the roof, is not documented (Z switches).")
shooter = {
    "rig": "prone", "muzzle": ue(*MUZ), "eye": ue(EYE_XY[0], EYE_XY[1], EYE_Z), "aim_yaw": yaw_of(*aim[:2]),
    "aim_yaw_limit": 70, "pitch_min": -25, "pitch_max": 12, "rifle_show": [tclock("18:10:30"), 45.0],
    "hud_note": SIGHTS_NOTE,
    "note": "derived: east-west from the mean of four markers in the reports' figures (+/-3 m); north-south on the lidar ridge of Building 6, head and shoulders at the peak, body on the north slope (House Task Force pp. 44, 48; Senate report p. 57). estimated: eye 27 cm above the roof",
    "rifle": {"name": "DPMS Panther Arms A-15 (AR-15 type), 5.56x45 mm", "model": "ar15_crooks", "sights": ["dot", "iron"], "sights_note": SIGHTS_NOTE,
              "muzzle_velocity_fps": 3000, "drag_per_cm": 1.39e-5, "min_shot_interval_s": 0.16, "rounds": 8,
              "note": "documented: rifle, optic, 8 rounds fired, Hornady .223 FMJ bought that day. estimated: muzzle velocity 3,000 ft/s and drag (55 gr FMJ; the barrel length is not published)"},
}

# ---------------------------------------------------------------------------------------------------------------
# People. Tracks are keyed in seconds from the first shot (18:11:32 EDT). est = position or time estimated.
people = []


def key(t, p=None, z=None, yaw=None, pose=None, est=False, note="", hidden=False, head_yaw=None):
    k = {"t": round(float(t), 2)}
    if p is not None: k["pos"] = ue(p[0], p[1], z)[:3] if z is not None else ue(p[0], p[1], 0)[:2]
    if yaw is not None: k["yaw"] = yaw
    if pose: k["pose"] = pose
    if est: k["est"] = True
    if note: k["note"] = note
    if hidden: k["hidden"] = True
    if head_yaw is not None: k["head_yaw"] = head_yaw
    return k


T_START = tclock("17:10:00")
T_END = 150.0
toward = lambda a, b: yaw_of(*(np.asarray(b, float)[:2] - np.asarray(a, float)[:2]))

# --- Thomas Crooks
seen = P("crooks_photographed"); first = P("crooks_first_spotted"); last = P("crooks_last_known")
route = ll_local(IT["crooks_roof_route"]["polyline_latlon"])
route = np.array([p for p in route if np.linalg.norm(p - EYE_XY) > 4.0])
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([route, EYE_XY + [0, 1.2]]), axis=0), axis=1))]
t_roof0, t_roof1 = tclock("18:05:20"), tclock("18:08:46")
ck = [
    key(T_START, first, yaw=toward(first, seen), est=True, note="walking past the AGR buildings, looking up at the local snipers' windows (about 17:10; the first confirmed police sighting). Position: where the Beaver County map marks him first spotted (+/-3 m)"),
    key(tclock("17:13:00"), seen, yaw=toward(seen, POD), est=True),
    key(tclock("17:14:00"), seen, z=ground(*seen) + 0.8, yaw=toward(seen, POD), pose="sit", note="photographed twice by a local sniper, sitting on a low concrete wall scrolling his phone (17:14). Position: Task Force fig. 8 pin (+/-3 m)"),
    key(tclock("17:25:00"), seen, yaw=toward(seen, POD), pose="stand", est=True, note="watched through binoculars beside the AGR building: on his phone, then looking through a rangefinder toward the stage (17:25-17:32). Exactly where he stood is not documented"),
    key(tclock("17:38:00"), seen, hidden=True, note="the local sniper loses sight of him (17:38); about 17:40 he is seen heading toward the Sheetz. Whereabouts not documented until about 17:56"),
    key(tclock("17:56:00"), first, yaw=toward(first, last), est=True, note="seen walking near the AGR buildings with a backpack (about 17:56). Position estimated"),
    key(tclock("18:00:00"), last, yaw=toward(last, ac), note="seen going in between the AGR buildings (about 18:00). Position: his last known position on the Beaver County map (+/-3 m)"),
    key(tclock("18:02:00"), last, hidden=True, note="officers lose sight of him from about 18:02 to 18:08"),
    key(tclock("18:05:00"), ac + [0, -1.2], yaw=90, est=True, note="pulls himself onto the roof using air-conditioning units and a pipe (FBI, from a business's camera; about 18:05). No ladder was used"),
]
for p, d in zip(route, seg[:-1]):
    ck.append(key(t_roof0 + (t_roof1 - t_roof0) * d / seg[-1], p, z=roof_z(*p), est=True,
                  note="crossing the connected AGR roofs southward with his backpack. The route is the committee's drawing; when he was where on it is not documented, except that a police dash-cam shows him crossing a roof at 18:08:34-46 and an officer radioed 'someone's on the roof' at 18:08:20"))
stand_p = EYE_XY + [0, 1.2]
ck += [
    key(t_roof1, stand_p, z=roof_z(*stand_p), yaw=shooter["aim_yaw"], est=True, note="18:09: an officer radios that he is standing up on the roof with a backpack, then loses sight of him"),
    key(tclock("18:10:30"), EYE_XY, z=roof_z(*EYE_XY), yaw=shooter["aim_yaw"], pose="prone", est=True,
        note="lying prone facing the stage when a detective is boosted up to the roof edge and sees him 5-6 ft away; Crooks turns the rifle on him and the detective drops off (time placed between 18:10 and his 18:11:03 radio call). Where on the roof edge that was is not documented"),
    key(0.0, EYE_XY, z=roof_z(*EYE_XY), yaw=shooter["aim_yaw"], pose="prone", note="fires 8 rounds in 5.12 s from the peak of the roof (documented). Position derived (+/-3 m east-west)"),
    key(5.89, EYE_XY, z=roof_z(*EYE_XY), yaw=shooter["aim_yaw"], pose="prone"),
    key(6.4, EYE_XY + [0, 0.7], z=roof_z(*(EYE_XY + [0, 0.7])), yaw=shooter["aim_yaw"], pose="prone", est=True, note="after the local officer's shot he stops firing and drops below the ridge (documented); how far he moved is estimated"),
    key(13.5, EYE_XY + [0, 0.2], z=roof_z(*(EYE_XY + [0, 0.2])), yaw=shooter["aim_yaw"], pose="prone", est=True, note="the counter-sniper sees the top of his head and shoulders low on the peak, the rifle still aimed out, for 'mere seconds' (documented); the position is estimated"),
    key(15.5, EYE_XY + [0, 0.2], z=roof_z(*(EYE_XY + [0, 0.2])), yaw=shooter["aim_yaw"], pose="prone"),
    key(16.2, P("crooks_death"), z=roof_z(*P("crooks_death")), yaw=shooter["aim_yaw"], pose="prone", est=True, note="killed by the counter-sniper's single shot; his body came to rest a few feet down the north slope, below his casings (documented). The distance is estimated (about 1.5 m)"),
]
people.append({"who": "Crooks", "label": "Thomas Crooks", "track": ck,
               "note": "Thomas Matthew Crooks, 20. Long hair, grey T-shirt, light shorts (documented)."})

# --- Donald Trump
back = POD - FW * 5.5
suv = POD - FW * 26.0 - RT * 6.0
tk = [
    key(T_START, back, z=DECK_Z, hidden=True, note="backstage: the motorcade arrived at 17:33. Where he was before he came out is not modelled"),
    key(tclock("18:02:00"), back, z=DECK_Z, yaw=yaw_of(*FW), pose="stand", est=True, note="walks out to the podium (18:02, documented); the way he came on is estimated"),
    key(tclock("18:02:12"), POD, z=DECK_Z, yaw=yaw_of(*FW), pose="podium", note="at the podium, facing the crowd; begins speaking about 18:05. Position: Task Force fig. 7 pin (+/-3 m); facing derived from the bleacher rows (+/-10 deg)"),
    key(0.0, POD, z=DECK_Z, yaw=yaw_of(*FW), pose="podium", note="first shot. One of the first three rounds grazes his right ear. How his head was turned at that instant is not in the official reports, so it is not modelled"),
    key(1.5, POD, z=DECK_Z, yaw=yaw_of(*FW), pose="hand_ear", est=True, note="puts his hand to his right ear 'within a second or two' of the first shots (Independent Review Panel, from the CNN video); 1.5 s is the midpoint"),
    key(2.4, POD, z=DECK_Z, yaw=yaw_of(*FW), pose="crouch", est=True, note="goes down behind the podium; agents cover him within about 2-3 s (documented)"),
    key(60.0, POD, z=DECK_Z, yaw=yaw_of(*FW), pose="crouch", note="about a minute after the first shot he starts to rise inside the agents' cover"),
    key(63.0, POD, z=DECK_Z, yaw=yaw_of(*FW), pose="stand"),
    key(68.0, POD, z=DECK_Z, yaw=yaw_of(*FW), pose="fist_up", est=True, note="raises his fist and shouts 'Fight! Fight!'; on his feet about 20 s (documented). The moment within those 20 s is estimated"),
    key(84.0, POD, z=DECK_Z, yaw=yaw_of(*-FW), pose="stand", note="agents start walking him off the stage, about 1 min 24 s after the first shot (documented); the route and where the SUV stood are estimated"),
    key(92.0, back - FW * 1.5, z=DECK_Z, est=True),
    key(96.0, back - FW * 4.5, est=True),
    key(116.0, suv, yaw=yaw_of(*FW), pose="fist_up", est=True, note="at the SUV he turns to the crowd and raises his fist again (documented); position estimated"),
    key(127.0, suv, hidden=True, note="inside the armoured SUV about 2 min 7 s after the first shot; the motorcade leaves at 18:14"),
]
people.append({"who": "Trump", "label": "Donald Trump", "target": True, "height_cm": TRUMP_H * 100, "track": tk,
               "note": "Position at the podium derived from Task Force fig. 7; stage height and his height estimated."})

# --- Secret Service detail agents (how many and where they stood is not documented: four shown)
for n, (sf, sr) in enumerate(((3.2, -6.2), (3.2, 6.2), (-3.6, -6.4), (-3.6, 6.4))):
    home = stage_c + FW * sf + RT * sr + unit(FW * sf + RT * sr) * 1.6
    ang = math.radians(60 + 80 * n)
    near = POD + (FW * math.cos(ang) + RT * math.sin(ang)) * 0.75
    walk = np.array([FW * 0.9, -FW * 0.9, RT * 0.9, -RT * 0.9])[n]
    people.append({"who": "Detail agent %d" % (n + 1), "label": "Secret Service detail (illustrative)", "track": [
        key(T_START, home, hidden=True),
        key(tclock("18:02:00"), home, yaw=toward(home, POD + FW * 30), pose="stand", est=True, note="post around the stage: estimated. The record says only that detail agents rushed the stage within about 2-3 s and covered him"),
        key(1.0, home, est=True),
        key(3.0, near, z=DECK_Z, yaw=toward(near, POD), pose="crouch", est=True),
        key(60.0, near, z=DECK_Z, yaw=toward(near, POD), pose="crouch", est=True),
        key(63.0, near, z=DECK_Z, yaw=toward(near, POD), pose="stand", est=True),
        key(84.0, near, z=DECK_Z, pose="stand", est=True),
        key(92.0, back - FW * 1.5 + walk, z=DECK_Z, est=True),
        key(96.0, back - FW * 4.5 + walk, est=True),
        key(116.0, suv + walk * 1.4, yaw=toward(suv, POD), pose="stand", est=True),
        key(127.0, suv + walk * 1.4, hidden=True)]})

# --- Secret Service counter-snipers on the barn roofs (two men each)
for pid, wid, nm, lbl, primary_az, turn in (
        ("cs_H1", 1301199949, "H1", "Hercules 1 (south barn)", 200.0, True),
        ("cs_H2", 1301199951, "H2", "Hercules 2 (north barn)", None, False)):
    r = ROOFS[wid]; c0 = P(pid); rd = az_dir(r["ridge_bearing_grid"])
    to_agr = unit(EYE_XY - c0)
    far = -to_agr - rd * float(np.dot(-to_agr, rd)); far = unit(far)       # down the slope away from AGR
    for m, (off, who, role) in enumerate(((-0.9, nm + " sniper", "the counter-sniper who fired" if turn else "counter-sniper"), (0.9, nm + " team leader" if turn else nm + " second sniper", "team leader" if turn else "counter-sniper"))):
        p = c0 + rd * off + far * 1.5
        z = roof_z(*p)
        y_agr = toward(p, EYE_XY)
        if turn:
            trk = [key(T_START, p, z=z, yaw=yaw_of(*az_dir(primary_az)), pose="stand", est=True, note="on the south barn roof from about 16:30; primary sector 6 to 12 o'clock, away from AGR (documented). Standing 1.5 m behind the peak: estimated"),
                   key(tclock("18:10:08"), p, z=z, yaw=yaw_of(*az_dir(primary_az)), pose="stand"),
                   key(tclock("18:10:17"), p, z=z, yaw=y_agr, pose="stand", note="body-cam shows them turning to face the AGR building (18:10:08-17); rifles on tripods on the roof peak, the men standing behind it (documented)"),
                   key(T_END, p, z=z, yaw=y_agr, pose="stand")]
        else:
            trk = [key(T_START, p, z=z, yaw=y_agr, pose="stand", est=True, note="on the north barn roof from about 16:30, covering the AGR side (documented). A tree hid almost all of the east end of the AGR roof from here. Standing 1.5 m behind the peak: estimated"),
                   key(T_END, p, z=z, yaw=y_agr, pose="stand")]
        people.append({"who": who, "label": "USSS %s, %s" % (lbl, role), "track": trk,
                       "note": "derived: mean of two report markers projected onto the lidar ridge (+/-5 m along the ridge)"})

# --- The local officer who fired the ninth shot
ob, of = P("esu_operator_observing"), P("esu_operator_shot9")
people.append({"who": "Local officer", "label": "Butler ESU team leader (fired shot 9)", "track": [
    key(T_START, ob, hidden=True, note="position before he saw Crooks on the roof is not documented"),
    key(tclock("18:10:00"), ob, yaw=toward(ob, EYE_XY), pose="stand", est=True, note="where the Task Force marks him when he first observed Crooks on the AGR roof (fig. 8 pin, +/-4 m); when he got there is not documented"),
    key(-6.0, ob, yaw=toward(ob, EYE_XY), est=True),
    key(1.0, of, yaw=toward(of, EYE_XY), pose="stand", est=True, note="when he moved between the two marked positions is not documented"),
    key(5.89, of, yaw=toward(of, EYE_XY), pose="stand", note="fires one round at Crooks, standing, unsupported, through a red-dot sight, about 0.77 s after Crooks' eighth shot (documented). Position: Task Force fig. 8 pin (+/-4 m)"),
    key(T_END, of, yaw=toward(of, EYE_XY), pose="stand")]})

# --- People the Task Force's figure marks, who do not move in the replay
vc = P("victim_comperatore"); zc, on = on_bleacher(BN, vc)
people.append({"who": "Corey Comperatore", "label": "Corey Comperatore (killed)", "pos": ue(vc[0], vc[1], zc), "yaw": toward(vc, POD), "pose": "stand",
               "note": "derived: Task Force fig. 8 pin 'when struck' (+/-4 m; the pin is partly hidden). He was standing in a bleacher area (FBI). Which round hit him is not documented"})
for n, vid in enumerate(("victim_surviving_1", "victim_surviving_2")):
    v = P(vid); zv, on = on_bleacher(BS, v)
    people.append({"who": "Surviving victim %d" % (n + 1), "label": "Surviving victim (David Dutch or James Copenhaver)", "pos": ue(v[0], v[1], zv), "yaw": toward(v, POD), "pose": "stand",
                   "note": "derived: Task Force fig. 8 pin (+/-4 m). The figure does not say which of the two wounded men this is, and which rounds hit them is not documented"})
for pid, who in (("le_sheriff_deputy", "Sheriff's deputy"), ("le_state_trooper", "State trooper")):
    v = P(pid)
    people.append({"who": who, "label": who + " (post between the fences)", "pos": ue(v[0], v[1], ground(*v)), "yaw": toward(v, POD), "pose": "stand",
                   "note": "derived: Task Force fig. 8 pin (+/-4 m)"})

# ---------------------------------------------------------------------------------------------------------------
# The shots. Times: Rep. Higgins' audio study (the only per-shot record). Where each round went is documented only
# as far as shown here.
SEQ = TL["shots"]["sequence"]
t_last = SEQ[7]["t_rel_s"]
wh = warehouse.mean(0)
wdoor = wh + unit(EYE_XY - wh) * 9.0
scenario = {
    "name": "What is documented of the ten shots",
    "src": "FBI findings as reported by the House Task Force (pp. 143-148); shot times from Rep. Higgins' audio study (pp. 212-219)",
    "summary": "Crooks fired 8 rounds in 5.12 s (0, 0.85, 1.55, then 4.34, 4.60, 4.78, 4.96, 5.12 s). A local officer fired once at 5.89 s and a Secret Service counter-sniper once at about 15.5 s. "
               "One of Crooks' first three rounds grazed Trump's right ear; which one is not established. The FBI rebuilt six trajectories, all from the AGR side, and none for rounds that stopped in people: "
               "which round hit Corey Comperatore, David Dutch or James Copenhaver is not documented, so no path is drawn to them.",
    "bullets": [
        {"id": "ear", "tag": "shots 1-3", "label": "One of the first three shots: grazes Trump's right ear", "appear_t": 0.0, "band_t": [0.0, SEQ[2]["t_rel_s"]],
         "path": [{"at": "muzzle"}, {"at": "person", "who": "Trump", "mark": "ear_right", "note": "grazes the right ear (a bullet or a fragment of one: FBI)"}],
         "notes": ["Documented: one of the opening three rounds struck his right ear (House Task Force, Senate committee, Independent Review Panel).",
                   "Which of the three is not established by the FBI (Rep. Higgins attributes it to the first). Where that round went afterwards is not documented.",
                   "No impact was found at the podium (FBI)."]},
        {"id": "t5", "tag": "FBI T5", "label": "FBI trajectory T5: over the stage into the jumbo screen trailer", "appear_t": 0.0, "band_t": [0.0, t_last],
         "path": [{"at": "muzzle"}, {"at": "world", "p": ue(jt[0], jt[1], ground(*jt) + 3.0), "note": "hits the vinyl cover of a jumbo TV screen trailer behind the right bleacher"}],
         "notes": ["Documented: FBI shooting reconstruction, lab report 2024-01571-35 (House Task Force pp. 144-145).",
                   "Which of the eight shots this was is not documented. The trailer's position is estimated from the Task Force's drone photo (+/-4 m) and the height of the hit is not published (3 m shown)."]},
        {"id": "t6", "tag": "FBI T6", "label": "FBI trajectory T6: over the stage into the green warehouse door", "appear_t": 0.0, "band_t": [0.0, t_last],
         "path": [{"at": "muzzle"}, {"at": "world", "p": ue(wdoor[0], wdoor[1], ground(*wdoor) + 2.0), "note": "hits the barn door of a green warehouse south of the stage and bleachers"}],
         "notes": ["Documented: FBI shooting reconstruction (House Task Force pp. 144-145).",
                   "Which shot this was is not documented. The warehouse is identified as the only green building south of the stage (+/-10 m); which door, and the height of the hit, are not published."]},
        {"id": "s9", "tag": "shot 9", "from": "local officer", "label": "Shot 9: the local officer fires at Crooks", "fire_t": SEQ[8]["t_rel_s"], "mv_fps": 2750, "drag_per_cm": 1.4e-5,
         "path": [{"at": "person", "who": "Local officer", "mark": "eyes", "p": [0, 0, -8]},
                  {"at": "person", "who": "Crooks", "mark": "head", "dashed": True, "note": "aimed at Crooks; whether it struck him or his rifle is disputed"}],
         "notes": ["Documented: one round from an M4-type rifle, standing, unsupported, about 115 yd (his own map marks); Crooks stopped firing after it.",
                   "FBI: no forensic evidence that it struck Crooks or his rifle, and the bullet was never recovered. The officer says he hit him; Rep. Higgins argues it broke the rifle's stock.",
                   "Estimated: muzzle velocity 2,750 ft/s."]},
        {"id": "s10", "tag": "shot 10", "from": "counter-sniper", "label": "Shot 10: the Secret Service counter-sniper kills Crooks", "fire_t": 15.5, "mv_fps": 2900, "drag_per_cm": 7.0e-6,
         "path": [{"at": "person", "who": "H1 sniper", "mark": "eyes", "p": [0, 0, -8]},
                  {"at": "person", "who": "Crooks", "mark": "face", "note": "enters at the upper left lip, exits the right side of the neck; kills him"}],
         "notes": ["Documented: a single round from the south barn about 15.5 s after the first shot (Secret Service, House Task Force); Rep. Higgins' audio study puts it at 15.94 s.",
                   "He saw only the top of Crooks' head and shoulders low on the peak. Fragments re-entered Crooks' upper right back (autopsy, via the Task Force).",
                   "Estimated: .300 Winchester Magnum at 2,900 ft/s (the calibre is from Rep. Higgins; the Secret Service has not published its rifle)."]},
    ],
}

# ---------------------------------------------------------------------------------------------------------------
# Events: the whole timed record
KEY_IDS = {"pm-trump-stage", "pm-climb", "pm-0808-roof", "pm-0810-cs", "pm-boost", "pm-110303", "shot-1", "shots-4-8", "shot-9", "shot-10", "trump-rises", "walk-off", "pm-1742-radio", "pm-1714-photos"}
events = []
for e in TL["timeline"]:
    src = "; ".join((s["id"] + " " + s.get("loc", "")).strip() for s in e.get("src", []))
    text = e["text"] + ("" if e.get("status") == "documented" else "  [%s]" % e.get("status"))
    if e.get("date", "2024-07-13") != "2024-07-13" or not e.get("time"):
        d = datetime.date.fromisoformat(e["date"])
        events.append({"t": -200000.0 + (d - datetime.date(2024, 7, 1)).days * 1000 + (tclock(e["time"]) / 1000 if e.get("time") else 0), "clock": d.strftime("%b ") + str(d.day), "text": text, "src": src, "kind": "day"})
        continue
    t = e["t_rel_s"] if e.get("t_rel_s") not in (None, "") else tclock(e["time"])
    ev = {"t": round(float(t), 2), "text": text, "src": src}
    if e["id"] in KEY_IDS: ev["kind"] = "key"
    if e.get("precision") in ("approx", "range", "minute") and abs(t) > 20:
        hh, mm = e["time"].split(":")[:2]
        ev["clock"] = ("~" if e["precision"] == "approx" else "") + "%d:%s pm" % (int(hh) - 12 if int(hh) > 12 else int(hh), mm) if int(hh) >= 12 else "%d:%s am" % (int(hh), mm)
    events.append(ev)
for s in SEQ[4:8]:
    events.append({"t": s["t_rel_s"], "text": "Shot %d (%.2f s after the one before)%s" % (s["n"], s["gap_s"], ": Crooks' last" if s["n"] == 8 else ""), "src": "HTF-HIGGINS pp. 212-219"})
for n, le in enumerate(TL["later_events"]):
    src = "; ".join((s["id"] + " " + s.get("loc", "")).strip() for s in le.get("src", []))
    tm = le["time"]
    if ":" in tm:
        hh, mm = tm[:5].split(":")
        t = tclock(tm[:5]) + (86400 if "Jul" in tm else 0)
        clock = "%d:%s %s" % ((int(hh) - 12) if int(hh) > 12 else (12 if int(hh) == 0 else int(hh)), mm, "pm" if int(hh) >= 12 else "am") + (" Jul 14" if "Jul" in tm else "")
        events.append({"t": t, "clock": clock, "text": le["text"], "src": src})
    else:
        events.append({"t": 200000.0 + n, "clock": tm, "text": le["text"], "src": src, "kind": "day"})
events.sort(key=lambda e: e["t"])

# ---------------------------------------------------------------------------------------------------------------
# Sun (NOAA solar position), every 10 minutes
def sun(lat, lon, when_utc):
    jd = 367 * when_utc.year - int(7 * (when_utc.year + int((when_utc.month + 9) / 12)) / 4) + int(275 * when_utc.month / 9) + when_utc.day + 1721013.5 + (when_utc.hour + when_utc.minute / 60 + when_utc.second / 3600) / 24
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
    tst = (when_utc.hour * 60 + when_utc.minute + when_utc.second / 60 + eot + 4 * lon) % 1440
    ha = tst / 4 - 180
    zen = math.degrees(math.acos(math.sin(math.radians(lat)) * math.sin(math.radians(decl)) + math.cos(math.radians(lat)) * math.cos(math.radians(decl)) * math.cos(math.radians(ha))))
    az = (math.degrees(math.atan2(math.sin(math.radians(ha)), math.cos(math.radians(ha)) * math.sin(math.radians(lat)) - math.tan(math.radians(decl)) * math.cos(math.radians(lat)))) + 180) % 360
    return 90 - zen, az


LAT, LON = IT["podium_trump"]["lat"], IT["podium_trump"]["lon"]
shot_utc = datetime.datetime(2024, 7, 13, 22, 11, 32)
sun_track = []
t = math.floor(T_START / 600) * 600
while t <= T_END + 600:
    el, az = sun(LAT, LON, shot_utc + datetime.timedelta(seconds=t))
    sun_track.append([t, round(el, 2), round(az - GRID_CONV, 2)]); t += 600
SUN0 = sun(LAT, LON, shot_utc)
print("sun at the first shot: %.1f deg up, azimuth %.1f true" % SUN0)

# ---------------------------------------------------------------------------------------------------------------
# Views
b6 = np.array([IT["agr_building6"]["local_xy"][0], IT["agr_building6"]["local_xy"][1]])


def outside_wall(p, toward_p, wid, push=0.45):
    """the point on a building's wall nearest p, pushed just outside (for a window view)."""
    Pl = bld(wid)[0]; best = None
    for i in range(len(Pl)):
        a, b_ = Pl[i], Pl[(i + 1) % len(Pl)]
        tt = min(max(float(np.dot(p - a, b_ - a) / max(np.dot(b_ - a, b_ - a), 1e-9)), 0), 1)
        q = a + (b_ - a) * tt
        nrm = unit(np.array([(b_ - a)[1], -(b_ - a)[0]]))
        if np.dot(nrm, toward_p - q) < 0: nrm = -nrm
        if inside(Pl, *(q + nrm * 0.3)): continue
        d = float(np.linalg.norm(q - p))
        if best is None or d < best[0]: best = (d, q + nrm * push)
    return best[1] if best else p


viewpoints = [
    {"name": "Trump's view from the podium, toward the AGR roof", "eye": "person:Trump", "look": "muzzle", "fov": 40,
     "note": "Crooks was at about his 3 o'clock, to his right (Independent Review Panel)"},
    {"name": "Hercules 1 counter-sniper, south barn roof: toward Crooks", "eye": "person:H1 sniper", "look": "person:Crooks", "fov": 12,
     "note": "he saw only the top of Crooks' head and shoulders low on the peak (Task Force pp. 48-49); the scope's magnification is not published"},
    {"name": "Hercules 2 counter-sniper, north barn roof: toward Crooks", "eye": "person:H2 sniper", "look": "person:Crooks", "fov": 12,
     "note": "a tree just south of the AGR lot hid almost all of the east end of the roof from here (documented)"},
    {"name": "The local officer in the field, toward Crooks", "eye": "person:Local officer", "look": "person:Crooks", "fov": 30,
     "note": "he fired from here, about 115 yd, with a non-magnified red-dot sight"},
]
for pid, nm in (("local_sniper_post_A", "A (west)"), ("local_sniper_post_B", "B (east)")):
    p = P(pid); q = outside_wall(p, POD, 1301891124)
    viewpoints.append({"name": "Local sniper window %s, AGR 2nd floor: toward the stage" % nm, "eye": ue(q[0], q[1], IT[pid]["elev_m"]), "look": "target", "fov": 40,
                       "note": "derived: report markers (+/-3 m), 5 m above the ground (2nd floor: estimated). They sat back from the windows looking at the stage and crowd, so most of the roofs and the ground below were out of view (documented)"})
    q2 = outside_wall(p, EYE_XY, 1301891124)
    viewpoints.append({"name": "Local sniper window %s: toward Crooks' roof" % nm, "eye": ue(q[0], q[1], IT[pid]["elev_m"]), "look": "person:Crooks", "fov": 40,
                       "note": "what could be seen of Building 6's roof from the window line"})
viewpoints += [
    {"name": "From the north bleacher (Comperatore's marker), toward the AGR roof", "eye": ue(vc[0], vc[1], zc + 1.6), "look": "muzzle", "fov": 40, "note": "position: Task Force fig. 8 pin (+/-4 m)"},
    {"name": "From the south bleacher (surviving victims' markers), toward the AGR roof", "eye": ue(*P("victim_surviving_1"), on_bleacher(BS, P("victim_surviving_1"))[0] + 1.6), "look": "muzzle", "fov": 40, "note": "position: Task Force fig. 8 pin (+/-4 m)"},
    {"name": "State police car in the AGR lot (its camera filmed Crooks)", "eye": ue(pc[0], pc[1], ground(*pc) + 1.3), "look": "person:Crooks", "fov": 50, "note": "position: Task Force fig. 8 pin (+/-4 m)"},
    {"name": "Where Crooks sat when he was photographed (17:14), toward the stage", "eye": ue(seen[0], seen[1], ground(*seen) + 1.4), "look": "target", "fov": 50, "note": "position: Task Force fig. 8 pin (+/-3 m)"},
]

film_p = POD + FW * 24.0
agr_c = (P("agr_building6") + P("agr_building2")) / 2
stage = {
    "clock0_s": T0_CLOCK, "zone": "EDT", "ref": "the first shot", "t_start": T_START, "t_end": T_END, "t_start_at": -20.0, "step_s": 0.1,
    "rates": [0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 30, 60, 300],
    "target": "Trump", "target_label": "Trump", "shooter": "Crooks", "shooter_place": "the roof of AGR Building 6",
    "spans": [{"t0": tclock("18:02:00"), "t1": 127.0, "label": "Trump on stage", "color": [90, 84, 60, 0.85]},
              {"t0": tclock("18:05:00"), "t1": 15.5, "label": "Crooks on the AGR roofs", "color": [120, 58, 50, 0.85]}],
    "spots": [{"name": "Crooks", "who": "Crooks", "dist_cm": 1400},
              {"name": "the stage", "pos": ue(POD[0], POD[1], DECK_Z + 1.0), "dist_cm": 2600},
              {"name": "the AGR complex", "pos": ue(agr_c[0], agr_c[1], roof_z(*agr_c)), "dist_cm": 9000},
              {"name": "where Crooks climbed up", "pos": ue(ac[0], ac[1], ground(*ac) + 2.0), "dist_cm": 2200},
              {"name": "Hercules 1 (south barn)", "who": "H1 sniper", "dist_cm": 1600},
              {"name": "Hercules 2 (north barn)", "who": "H2 sniper", "dist_cm": 1600},
              {"name": "the local officer", "who": "Local officer", "dist_cm": 1600},
              {"name": "the whole site", "pos": ue(55, 60, ground(55, 60)), "dist_cm": 26000}],
    "sun_track": sun_track,
    "film": {"name": "Facing the stage from the crowd (illustrative: no camera position is in the record)", "pos": ue(film_p[0], film_p[1], ground(*film_p) + 3.0), "look_who": "Trump", "fov": 16,
             "note": "The Independent Review Panel timed Trump's movements from the CNN video; where that camera stood is not documented."},
    "checks": [
        {"what": "Crooks' muzzle to Trump's head", "doc_ft": 155 * 3, "t": 0.0, "src": "DHS OIG 3-D model: 155 yd (OIG-26-13 p. 33). Task Force and Rep. Higgins: about 150 yd"},
        {"what": "Hercules 1 counter-sniper to Crooks", "doc_ft": 195 * 3, "t": 15.4, "from_who": "H1 sniper", "from_mark": "eyes", "to_who": "Crooks", "to_mark": "head",
         "src": "Rep. Higgins: 195 yd; Senate report and the team leader: about 200 yd"},
        {"what": "Local officer to Crooks", "doc_ft": 115 * 3, "t": 5.89, "from_who": "Local officer", "from_mark": "eyes", "to_who": "Crooks", "to_mark": "head",
         "src": "about 115 yd, from the marks the officer drew on a map (Task Force, Higgins p. 214)"},
        {"what": "Podium to the nearest corner of the AGR complex", "doc_ft": 130 * 3, "t": 0.0, "from_p": ue(POD[0], POD[1], DECK_Z), "to_p": ue(*min(bld(1197259287)[0], key=lambda q: np.linalg.norm(q - POD)), ground(*POD)),
         "src": "Independent Review Panel p. 10: parts of the AGR complex within about 130 yd"},
    ],
}

# ---------------------------------------------------------------------------------------------------------------
# Output
STEP = 2
Gs = G[::STEP, ::STEP]
x1, y1 = GX0 + (GN - 1) * CELL, GY0 + (GN - 1) * CELL
case = {
    "id": "butler", "title": "Butler Farm Show", "subtitle": "Butler, Pennsylvania - Saturday 13 July 2024",
    "notes": "Site: USGS lidar (%s) + OpenStreetMap; positions georeferenced from the House Task Force's and the Senate committee's figures. Times: radio logs and Rep. Higgins' audio study. See docs/BUTLER-DATA.md." % LIDAR_DATE[:4],
    "clock_note": "First shot 18:11:32 EDT (House Task Force App. V); the radio logs support 18:11:30-33. Shot spacing is exact to about 0.01 s; the clock itself to about 2 s.",
    "stage": stage,
    "terrain": {"origin": ue(GX0, GY0, Z0)[:2], "cell_cm": CELL * STEP * 100, "nx": int(Gs.shape[1]), "ny": int(Gs.shape[0]),
                "z_cm": [round((float(z) - Z0) * 100, 1) for z in Gs.flatten()],
                "note": "rows go north (local +y = Unreal -Y); z = USGS 3DEP bare earth, flown %s" % LIDAR_DATE},
    "grass": [[ue(GX0, GY0, 0)[:2], ue(x1, GY0, 0)[:2], ue(x1, y1, 0)[:2], ue(GX0, y1, 0)[:2]]],
    "streets": streets, "buildings": blds, "props": props, "trees": trees, "crowds": crowds, "people": people,
    "shooter": shooter, "sun": {"elevation": round(SUN0[0], 2), "azimuth": round(SUN0[1] - GRID_CONV, 2)},
    "viewpoints": viewpoints, "scenarios": [scenario], "events": events,
    "frame": {"origin_utm": [E0, N0], "z0_m": Z0, "crs": "NAD83(2011) / UTM 17N (EPSG:6346), NAVD88", "grid_convergence_deg": GRID_CONV, "lidar_flown": LIDAR_DATE},
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(case, open(OUT, "w", encoding="utf-8"), separators=(",", ":"))
print("wrote %s (%.1f MB): %d people, %d events, %d props, %d streets, %d crowd areas" % (OUT, os.path.getsize(OUT) / 1e6, len(people), len(events), len(props), len(streets), len(crowds)))

# ---------------------------------------------------------------------------------------------------------------
# Checks against the documented distances (the game logs the same from its own scene at load)
def los_clear(a, b, skip=1.0):
    """is the straight line a -> b clear of the modelled roofs and leaf spheres? returns (clear, what)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    n = int(np.linalg.norm(b - a) / 0.25)
    for k in range(n + 1):
        q = a + (b - a) * k / n
        if np.linalg.norm(q - a) < skip or np.linalg.norm(q - b) < skip: continue
        if q[2] < roof_z(q[0], q[1]) - 0.02:
            return False, "roof/ground at %.0f m" % np.linalg.norm(q - a)
    A, Bv = np.array(ue(*a)), np.array(ue(*b)); d = Bv - A; L2 = float(d @ d)
    for t_ in trees:
        Lf = np.array(t_["leaves"], float)
        tt = np.clip(((Lf[:, :3] - A) @ d) / L2, 0, 1)
        dist = np.linalg.norm(Lf[:, :3] - (A + tt[:, None] * d), axis=1)
        if (dist < Lf[:, 3]).any(): return False, t_["name"]
    return True, ""


h1 = next(p for p in people if p["who"] == "H1 sniper")["track"][0]["pos"]
h2 = next(p for p in people if p["who"] == "H2 sniper")["track"][0]["pos"]
h2b = next(p for p in people if p["who"] == "H2 second sniper")["track"][0]["pos"]
un = lambda q, up=0.0: np.array([q[0] / 100, -q[1] / 100, q[2] / 100 + Z0 + up])
chead = np.array([EYE_XY[0], EYE_XY[1], EYE_Z])
print("\ncheck                                   documented      ours")
print("Crooks' muzzle -> Trump's head            155 yd      %6.1f yd   line clear: %s" % (RANGE_M / YD, los_clear(MUZ, HEAD0)))
print("Hercules 1 -> Crooks                      195 yd      %6.1f yd   line clear: %s" % (np.linalg.norm(un(h1, 1.62) - chead) / YD, los_clear(un(h1, 1.62), chead)))
print("Local officer -> Crooks                  ~115 yd      %6.1f yd   line clear: %s" % (np.linalg.norm(np.array([of[0], of[1], ground(*of) + 1.62]) - chead) / YD, los_clear([of[0], of[1], ground(*of) + 1.62], chead)))
for nm, q in (("Hercules 2 sniper", h2), ("Hercules 2 second sniper", h2b)):
    print("%-26s -> Crooks     (hidden by a tree)  %6.1f yd   line clear: %s" % (nm, np.linalg.norm(un(q, 1.62) - chead) / YD, los_clear(un(q, 1.62), chead)))
print("Podium -> nearest AGR Building 6 corner  ~130 yd      %6.1f yd" % (min(np.linalg.norm(q - POD) for q in bld(1197259287)[0]) / YD))
