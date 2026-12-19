"""Measure the rifle's side profile from the National Archives photo of CE 139 (right side, muzzle to the right).
Usage: python -I Tools/photo_profile.py <photo.jpg> <out_dir>
Writes mask.png (dark pixels) and prints the bore axis and scale."""
import sys, json
import numpy as np
from PIL import Image

src, out = sys.argv[1], sys.argv[2]
im = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
lum = 0.299 * im[..., 0] + 0.587 * im[..., 1] + 0.114 * im[..., 2]
H, W = lum.shape
print("image", W, H)
# rifle region only (exclude the label card and the ruler)
y0, y1, x0, x1 = 1350, 2550, 350, 5500
sub = lum[y0:y1, x0:x1]
for thr in (70, 90, 110, 130):
    print("thr", thr, "dark fraction", round(float((sub < thr).mean()), 4))
mask = (sub < 110)
Image.fromarray((~mask * 255).astype(np.uint8)).resize(((x1 - x0) // 3, (y1 - y0) // 3)).save(out + "/mask.png")
# per-column dark runs (full-res coordinates)
def runs(col):
    r, on, s = [], False, 0
    for i, v in enumerate(col):
        if v and not on: on, s = True, i
        if not v and on:
            on = False
            if i - s >= 6: r.append((s + y0, i - 1 + y0))
    if on and len(col) - s >= 6: r.append((s + y0, len(col) - 1 + y0))
    return r
cols = {}
for x in range(x0, x1, 4):
    cols[x] = runs(mask[:, x - x0])
json.dump({str(k): v for k, v in cols.items()}, open(out + "/runs.json", "w"))
# bore axis from the bare barrel (one run per column between the nose cap and the muzzle)
xs, cs = [], []
for x, rr in cols.items():
    if 4900 <= x <= 5330 and len(rr) >= 1:
        big = max(rr, key=lambda t: t[1] - t[0])
        if big[1] - big[0] < 90:
            xs.append(x); cs.append((big[0] + big[1]) / 2)
k, b = np.polyfit(xs, cs, 1)
print("barrel centre line: y = %.5f x + %.1f  (%d cols, angle %.2f deg)" % (k, b, len(xs), np.degrees(np.arctan(k))))
muz = max(x for x, rr in cols.items() if rr and any(abs((r[0] + r[1]) / 2 - (k * x + b)) < 40 for r in rr))
butt = min(x for x, rr in cols.items() if rr and any(r[1] - r[0] > 200 for r in rr))
print("muzzle x", muz, "butt x", butt)
