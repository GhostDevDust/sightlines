import json, math, sys
import numpy as np
pts = np.load('../dl/lidar/wide/points.npy')
LAT0, LON0 = 32.77905, -96.80840
KX = math.cos(math.radians(LAT0))*111320.0; KY = 110574.0
X = (pts[:,1]-LON0)*KX; Y = (pts[:,0]-LAT0)*KY; Z = pts[:,2]/0.3048; C = pts[:,3].astype(int)
ok = (C != 7) & (C != 18) & (Z < 700) & (Z > 380); X, Y, Z, C = X[ok], Y[ok], Z[ok], C[ok]
g = C == 2
# ground grid 1 m
x0, y0, n = -175, -175, 350
ix = np.clip(((X[g]-x0)).astype(int), 0, n-1); iy = np.clip(((Y[g]-y0)).astype(int), 0, n-1)
S = np.zeros((n, n)); N = np.zeros((n, n))
np.add.at(S, (iy, ix), Z[g]); np.add.at(N, (iy, ix), 1)
G = np.where(N > 0, S/np.maximum(N, 1), np.nan)
print('ground cells filled', np.isfinite(G).mean().round(3))
def gz(x, y):
    i, j = int(y-y0), int(x-x0)
    w = G[max(0,i-2):i+3, max(0,j-2):j+3]; return np.nanmedian(w) if np.isfinite(w).any() else np.nan
np.save('../dl/lidar/wide/ground_grid.npy', G)
# heights above local ground for non-ground points
hag = np.array([Z[k] - gz(X[k], Y[k]) if True else 0 for k in range(0)])
# 1) Oak near TSBD: non-ground points between building and Elm, x -30..20, y 25..62
m = (~g) & (X > -35) & (X < 25) & (Y > 22) & (Y < 62)
if m.any():
    xs, ys, zs = X[m], Y[m], Z[m]
    hg = np.array([z - gz(x, y) for x, y, z in zip(xs, ys, zs)])
    t = hg > 3
    print('oak zone: pts', m.sum(), 'tall pts', t.sum())
    if t.any():
        print('  canopy centroid', xs[t].mean().round(2), ys[t].mean().round(2), ' height range above ground', np.percentile(hg[t],5).round(1), np.percentile(hg[t],95).round(1), 'ft  top elev', np.percentile(zs[t],98).round(1))
        # cluster by 2 m grid
        H, xe, ye = np.histogram2d(xs[t], ys[t], bins=[np.arange(-35,26,3), np.arange(22,63,3)])
        for j in range(H.shape[1]-1, -1, -1):
            print('  y%5.0f ' % ye[j] + ''.join('#' if H[i,j] > 8 else ('+' if H[i,j] > 2 else '.') for i in range(H.shape[0])))
        print('   x from -35 step 3')
# 2) Bridge: non-ground points near the rail line where it crosses Elm/Main/Commerce (x -110..-70, y -80..-20)
m = (~g) & (X > -115) & (X < -60) & (Y > -95) & (Y < -15)
hg = np.array([z - gz(x, y) for x, y, z in zip(X[m], Y[m], Z[m])])
print('bridge zone pts', m.sum(), ' elev p50/p90/p99', np.percentile(Z[m],50).round(1), np.percentile(Z[m],90).round(1), np.percentile(Z[m],99).round(1))
H, xe, ye = np.histogram2d(X[m], Y[m], bins=[np.arange(-115,-59,2.5), np.arange(-95,-14,2.5)], weights=Z[m])
Hn, _, _ = np.histogram2d(X[m], Y[m], bins=[xe, ye])
A = H/np.maximum(Hn,1)
for j in range(A.shape[1]-1, -1, -1):
    print('  y%5.0f ' % ye[j] + ' '.join(('%3d' % (A[i,j]-400)) if Hn[i,j] > 0 else '  .' for i in range(A.shape[0])))
print('   x from -115 step 2.5 (values = elev-400 ft)')
# 3) Pedestal search: north of Elm around x -50..-25, y -5..20: points 2-6 ft above ground
m = (~g) & (X > -55) & (X < -20) & (Y > -8) & (Y < 22)
hg = np.array([z - gz(x, y) for x, y, z in zip(X[m], Y[m], Z[m])])
H, xe, ye = np.histogram2d(X[m], Y[m], bins=[np.arange(-55,-19,1.5), np.arange(-8,23,1.5)], weights=hg)
Hn, _, _ = np.histogram2d(X[m], Y[m], bins=[xe, ye]); A = H/np.maximum(Hn,1)
print('knoll zone (height above ground, ft):')
for j in range(A.shape[1]-1, -1, -1):
    print('  y%5.1f ' % ye[j] + ' '.join(('%2d' % min(99, A[i,j])) if Hn[i,j] > 0 else ' .' for i in range(A.shape[0])))
print('   x from -55 step 1.5')
