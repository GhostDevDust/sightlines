# Line-of-sight check through the lidar cloud: for a 3-D segment A->B, list non-ground lidar points
# within `rad` metres (horizontal) of the segment that rise above the sight line, plus ground elevations
# at given points.  Coordinates are UTM 17N (same frame as lidar_points.npz).
# usage: python -I los.py <lidar_points.npz> <spec.json>
import sys, json, math
import numpy as np
pts = np.load(sys.argv[1]); S = json.load(open(sys.argv[2]))
X, Y, Z, C = pts['x'], pts['y'], pts['z'], pts['classification']
from scipy.spatial import cKDTree
g = C == 2
tg = cKDTree(np.column_stack([X[g], Y[g]]))
def ground(e, n, r=2.0):
    idx = tg.query_ball_point([e, n], r)
    return float(np.median(Z[g][idx])) if idx else float('nan')
out = {'ground': {}, 'los': {}}
for name, (e, n) in S.get('ground_at', {}).items():
    out['ground'][name] = round(ground(e, n), 2)
    print(f"ground {name:34s} E {e:.1f} N {n:.1f}: {out['ground'][name]:.2f} m NAVD88")
ng = ~g & (C != 9)
tn = cKDTree(np.column_stack([X[ng], Y[ng]]))
for name, (a, b, rad) in S.get('lines', {}).items():
    A, B = np.array(a, float), np.array(b, float)
    d = B[:2] - A[:2]; L = np.linalg.norm(d); u = d / L
    # candidate points near the segment
    mids = [A[:2] + u * s for s in np.arange(0, L, rad)]
    cand = set()
    for m in mids: cand.update(tn.query_ball_point(m, rad * 1.5))
    cand = np.array(sorted(cand), int)
    P = np.column_stack([X[ng][cand], Y[ng][cand], Z[ng][cand]])
    s = (P[:, :2] - A[:2]) @ u
    off = (P[:, :2] - A[:2]) @ np.array([-u[1], u[0]])
    keep = (s > 2) & (s < L - 2) & (np.abs(off) <= rad)
    P, s, off = P[keep], s[keep], off[keep]
    zline = A[2] + (B[2] - A[2]) * s / L
    above = P[:, 2] - zline
    blk = above > 0
    print(f"\nLOS {name}: length {L:.1f} m horiz, {math.dist(A, B):.1f} m slant; bearing A->B {math.degrees(math.atan2(d[0], d[1])) % 360:.1f} grid;"
          f" pts within {rad} m: {len(P)}, above line: {blk.sum()}")
    res = {'length_h': round(L, 2), 'length_3d': round(math.dist(A, B), 2), 'pts_near': int(len(P)), 'pts_above': int(blk.sum())}
    if blk.any():
        # cluster blocking points by along-track distance (2 m bins)
        bins = np.floor(s[blk] / 2) * 2
        segs = []
        for bval in np.unique(bins):
            m = bins == bval
            segs.append((float(bval), int(m.sum()), float(above[blk][m].max()), float(np.median(P[blk][m][:, 0])), float(np.median(P[blk][m][:, 1])),
                         float(P[blk][m][:, 2].max())))
        for sb, n, mx, e, nn, zt in segs:
            print(f"   s={sb:5.0f}-{sb+2:<4.0f} m: {n:3d} pts above line, max {mx:5.2f} m above, at E {e:.1f} N {nn:.1f}, top z {zt:.2f}")
        res['blocking_bins'] = segs
    # also report the max clearance profile: highest non-ground point relative to line per 10 m
    for s0 in np.arange(0, L, 10):
        m = (s >= s0) & (s < s0 + 10)
        if m.any():
            k = np.argmax(above[m])
            print(f"   [{s0:5.0f},{s0+10:5.0f}) highest point {above[m][k]:+6.2f} m rel. line (z {P[m][k,2]:.2f}, line z {zline[m][k]:.2f}, off {off[m][k]:+.1f} m)")
    out['los'][name] = res
json.dump(out, open(sys.argv[2].replace('.json', '_out.json'), 'w'), indent=1)
