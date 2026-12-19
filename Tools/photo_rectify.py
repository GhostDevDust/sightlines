"""Rectify the CE 139 photo into rifle coordinates: x = cm from the muzzle (forward +), z = cm above the bore.
Usage: python -I Tools/photo_rectify.py <photo.jpg> <out_dir>
Writes rect.png (20 px/cm, x -104..+2, z -18..+9), rect_grid parts for viewing, and profile.json (dark-run edges)."""
import sys, json, math
import numpy as np
from PIL import Image, ImageDraw

photo, out = sys.argv[1], sys.argv[2]
im = Image.open(photo).convert("RGB")
A = np.asarray(im).astype(np.float32)
# axis through the muzzle centre and the cocking piece; scale from the documented 40.2 in length
k = (1999.5 - 1775.0) / (5380.0 - 2030.0)
X_MUZ = 5386.0
S = (X_MUZ - 411.0) / (40.2 * 2.54)                # photo px per cm along the rifle (measured along x; tilt is small)
ang = math.atan(k)
ca, sa = math.cos(ang), math.sin(ang)
y_muz = 1999.5 + k * (X_MUZ - 5380.0)
R = 20.0                                            # output px per cm
X0, X1, Z0, Z1 = -104.0, 2.0, -18.0, 9.0
Wo, Ho = int((X1 - X0) * R), int((Z1 - Z0) * R)
# output pixel (i, j) -> rifle (x, z) -> photo (u, v): along-axis distance x*S*cos.., perpendicular z
ii, jj = np.meshgrid(np.arange(Wo), np.arange(Ho))
xr = X0 + (ii + 0.5) / R
zr = Z1 - (jj + 0.5) / R
d_along = xr * S / ca * ca                          # along the axis in photo px (S is per cm of x-extent)
u = X_MUZ + xr * S * ca / ca - (-zr * S) * sa      # rotate (along, perp) back into the photo frame
v = y_muz + xr * S * sa / ca + (-zr * S) * ca
# simpler, exact: along-axis unit (ca, sa), perpendicular (down) (-sa, ca); the length scale is S per cm along the axis / ca
L = S / ca
u = X_MUZ + xr * L * ca + (-zr) * L * (-sa)
v = y_muz + xr * L * sa + (-zr) * L * ca
u0 = np.clip(np.floor(u).astype(int), 0, A.shape[1] - 2); v0 = np.clip(np.floor(v).astype(int), 0, A.shape[0] - 2)
fu, fv = (u - u0)[..., None], (v - v0)[..., None]
img = (A[v0, u0] * (1 - fu) * (1 - fv) + A[v0, u0 + 1] * fu * (1 - fv) + A[v0 + 1, u0] * (1 - fu) * fv + A[v0 + 1, u0 + 1] * fu * fv)
rect = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
rect.save(out + "/rect.png")
lum = 0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]
dark = lum < 110
# per column: all dark runs (z top, z bottom) in cm
prof = {}
for i in range(0, Wo, 2):
    col = dark[:, i]; runs = []; s = None
    for j in range(Ho):
        if col[j] and s is None: s = j
        if (not col[j] or j == Ho - 1) and s is not None:
            if j - s >= 3: runs.append((round(Z1 - s / R, 2), round(Z1 - j / R, 2)))
            s = None
    prof[round(X0 + (i + 0.5) / R, 2)] = runs
json.dump(prof, open(out + "/profile.json", "w"))
# grid copies for viewing, in three parts at 2x
g = rect.resize((Wo * 2, Ho * 2), Image.LANCZOS)
d = ImageDraw.Draw(g)
for c in range(int(X0), int(X1) + 1):
    x = (c - X0) * R * 2
    d.line([(x, 0), (x, Ho * 2)], fill=(0, 120, 255) if c % 5 == 0 else (170, 205, 255), width=2 if c % 5 == 0 else 1)
    if c % 5 == 0: d.text((x + 3, 3), str(c), fill=(0, 60, 200))
for z in range(int(Z0), int(Z1) + 1):
    y = (Z1 - z) * R * 2
    d.line([(0, y), (Wo * 2, y)], fill=(0, 160, 0) if z % 5 == 0 else (175, 225, 175), width=2 if z % 5 == 0 else 1)
    d.text((3, y + 2), str(z), fill=(0, 110, 0))
for name, (c0, c1) in {"g_butt": (-104, -78), "g_wrist": (-86, -60), "g_action": (-76, -50), "g_mid": (-56, -30), "g_fore": (-34, -8), "g_muzzle": (-16, 2)}.items():
    a, b = int((c0 - X0) * R * 2), int((c1 - X0) * R * 2)
    g.crop((a, 0, b, Ho * 2)).save(out + "/" + name + ".png")
print("rect", Wo, Ho, "scale", round(S, 2), "px/cm; tilt", round(math.degrees(ang), 2), "deg")
