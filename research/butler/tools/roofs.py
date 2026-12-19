# Roof geometry of selected OSM buildings from the lidar: roof elevation stats, surrounding ground,
# height above ground, and a gable fit (ridge line position/direction, eave heights, pitch per face).
# usage: python -I roofs.py <utm.npz> <osm.json> <way_id[:label]> ...
import sys, json, math
import numpy as np
sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
from site_grid import load_osm, way_utm, in_poly, T_UTM2LL

src, osm = sys.argv[1], sys.argv[2]
pts = dict(np.load(src))
X, Y, Z, C = pts['x'], pts['y'], pts['z'], pts['classification']
nodes, ways, rels = load_osm(osm)

def shrink(P, d):
    c = P[:-1].mean(0)
    return c + (P - c) * np.maximum(0, 1 - d / np.linalg.norm(P - c, axis=1, keepdims=True))

def analyse(wid, label):
    w = ways[wid]; P = way_utm(w, nodes)
    sel0 = (X > P[:, 0].min() - 15) & (X < P[:, 0].max() + 15) & (Y > P[:, 1].min() - 15) & (Y < P[:, 1].max() + 15)
    x, y, z, c = X[sel0], Y[sel0], Z[sel0], C[sel0]
    inside = in_poly(shrink(P, 0.7), x, y)
    near_out = ~in_poly(P, x, y)
    # ground: class-2 points within 2-10 m outside the footprint
    from scipy.spatial import cKDTree
    if inside.sum() < 20:
        print(f"{label}: too few points ({inside.sum()})"); return None
    tr = cKDTree(np.column_stack([x[inside], y[inside]]))
    dd, _ = tr.query(np.column_stack([x, y]))
    gmask = (c == 2) & near_out & (dd > 2) & (dd < 10)
    ground = np.median(z[gmask]) if gmask.any() else np.nan
    zi, xi, yi = z[inside], x[inside], y[inside]
    # PCA of footprint -> long axis
    Q = P[:-1] - P[:-1].mean(0)
    ev, evec = np.linalg.eigh(np.cov(Q.T))
    along = evec[:, 1]; across = evec[:, 0]
    L = np.ptp(Q @ along); Wd = np.ptp(Q @ across)
    res = dict(id=wid, label=label, n=int(inside.sum()), area=float(0.5 * abs(np.sum(P[:-1, 0] * P[1:, 1] - P[1:, 0] * P[:-1, 1]))),
               length=float(L), width=float(Wd), ground=float(ground),
               roof_p05=float(np.percentile(zi, 5)), roof_p50=float(np.percentile(zi, 50)),
               roof_p95=float(np.percentile(zi, 95)), roof_max=float(zi.max()))
    # gable fit for both candidate ridge orientations: z = top - s*|u - u0|
    best = None
    c0 = P[:-1].mean(0)
    for name, ax_u, ax_v in (('ridge_along_long_axis', across, along), ('ridge_along_short_axis', along, across)):
        u = (np.column_stack([xi, yi]) - c0) @ ax_u
        for u0 in np.linspace(u.min(), u.max(), 121):
            # separate slopes each side
            A = np.column_stack([np.ones_like(u), np.where(u < u0, u0 - u, 0), np.where(u >= u0, u - u0, 0)])
            coef, *_ = np.linalg.lstsq(A, zi, rcond=None)
            r = zi - A @ coef; rms = math.sqrt(np.mean(r ** 2))
            if best is None or rms < best[0]:
                best = (rms, name, u0, coef, ax_u, ax_v, u)
    rms, name, u0, coef, ax_u, ax_v, u = best
    # robust refit without outliers (AC units, trees)
    A = np.column_stack([np.ones_like(u), np.where(u < u0, u0 - u, 0), np.where(u >= u0, u - u0, 0)])
    r = zi - A @ coef; ok = np.abs(r) < 3 * np.median(np.abs(r)) + 0.05
    coef, *_ = np.linalg.lstsq(A[ok], zi[ok], rcond=None); rms = math.sqrt(np.mean((zi[ok] - A[ok] @ coef) ** 2))
    ridge_pt = c0 + ax_u * u0
    bearing = (math.degrees(math.atan2(ax_v[0], ax_v[1])) + 360) % 180   # ridge direction (0-180, from grid north)
    umin, umax = u.min(), u.max()
    res.update(fit=name, ridge_z=float(coef[0]), slope_neg_side=float(-coef[1]), slope_pos_side=float(-coef[2]),
               pitch_neg_deg=float(math.degrees(math.atan(abs(coef[1])))), pitch_pos_deg=float(math.degrees(math.atan(abs(coef[2])))),
               eave_neg_z=float(coef[0] + coef[1] * (u0 - umin)), eave_pos_z=float(coef[0] + coef[2] * (umax - u0)),
               ridge_bearing_grid=float(bearing), ridge_point_utm=[float(ridge_pt[0]), float(ridge_pt[1])],
               neg_side_dir=[float(-ax_u[0]), float(-ax_u[1])], fit_rms=float(rms), fit_inliers=int(ok.sum()),
               u_range=[float(umin - u0), float(umax - u0)])
    lon, lat = T_UTM2LL.transform(ridge_pt[0], ridge_pt[1])
    res['ridge_point_latlon'] = [round(lat, 7), round(lon, 7)]
    cx, cy = P[:-1].mean(0); lon, lat = T_UTM2LL.transform(cx, cy)
    res['centroid_utm'] = [float(cx), float(cy)]; res['centroid_latlon'] = [round(lat, 7), round(lon, 7)]
    return res

out = []
for arg in sys.argv[3:]:
    wid, _, label = arg.partition(':')
    r = analyse(int(wid), label or wid)
    if r:
        out.append(r)
        g = r['ground']
        print(f"{r['label']:28s} way {r['id']} n={r['n']:5d} A={r['area']:6.0f} m2 {r['length']:5.1f} x {r['width']:4.1f} m  ground {g:7.2f}"
              f"  roof p50 {r['roof_p50']-g:5.2f} p95 {r['roof_p95']-g:5.2f} max {r['roof_max']-g:5.2f} m AGL")
        print(f"    {r['fit']}: ridge {r['ridge_z']-g:5.2f} m AGL (elev {r['ridge_z']:.2f}), eaves {r['eave_neg_z']-g:5.2f} / {r['eave_pos_z']-g:5.2f} m AGL,"
              f" pitch {r['pitch_neg_deg']:4.1f} / {r['pitch_pos_deg']:4.1f} deg, ridge bearing {r['ridge_bearing_grid']:5.1f} (grid), rms {r['fit_rms']:.2f},"
              f" ridge offset range {r['u_range'][0]:.1f}..{r['u_range'][1]:.1f} m, neg side dir {np.round(r['neg_side_dir'],2)}")
        print(f"    ridge point {r['ridge_point_latlon']}  centroid {r['centroid_latlon']}")
json.dump(out, open(sys.argv[0].replace('roofs.py', '..\\work\\roofs.json'), 'w'), indent=1)
