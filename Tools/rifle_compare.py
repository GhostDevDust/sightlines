"""Overlay the 3-D rifle model's right-side outline on the National Archives photo of CE 139, on a cm grid along the bore.
Usage: python -I Tools/rifle_compare.py <photo.jpg> <model.bin> <out_dir>
Scale: the rifle's documented 40.2 in overall length; bore axis fitted to the bare barrel."""
import sys, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

photo, binp, out = sys.argv[1:4]
im = Image.open(photo).convert("RGB")
W, H = im.size
lum = np.asarray(im.convert("L")).astype(np.float32)
# bore axis through the muzzle centre and the cocking piece (both on the bore line): the rifle lies ~3.8 deg tilted
k = (1999.5 - 1775.0) / (5380.0 - 2030.0)
b = 1999.5 - k * 5380.0
xs = []
X_MUZ, X_HEEL = 5386.0, 411.0
S = (X_MUZ - X_HEEL) / (40.2 * 2.54)                     # px per cm along the rifle
def to_px(xc, zc):
    x = X_MUZ + xc * S
    return x, k * x + b - zc * S
print("scale %.2f px/cm, axis slope %.5f" % (S, k))
# model silhouette (right side: project onto X-Z)
raw = open(binp, "rb").read()
nv, ni = struct.unpack("<II", raw[4:12])
off = 12
V = np.frombuffer(raw, np.float32, nv * 3, off).reshape(-1, 3); off += nv * 12 + nv * 12 + nv * 4
I = np.frombuffer(raw, np.uint32, ni, off).reshape(-1, 3)
mask = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(mask)
for t in I:
    pts = [to_px(V[j, 0], V[j, 2]) for j in t]
    d.polygon(pts, fill=255)
edge = np.asarray(mask.filter(ImageFilter.FIND_EDGES)) > 0
ov = np.asarray(im).copy()
ov[edge] = (255, 0, 0)
ov = Image.fromarray(ov)
g = ImageDraw.Draw(ov)
for c in range(-104, 2):
    x0, y0 = to_px(c, -16); x1, y1 = to_px(c, 9)
    g.line([(x0, y0), (x1, y1)], fill=(0, 140, 255) if c % 5 == 0 else (150, 200, 255), width=3 if c % 5 == 0 else 1)
    if c % 5 == 0:
        g.text((x1 + 4, y1 + 4), str(c), fill=(0, 90, 200))
for z in range(-16, 10):
    x0, y0 = to_px(-104, z); x1, y1 = to_px(2, z)
    g.line([(x0, y0), (x1, y1)], fill=(0, 170, 0) if z % 5 == 0 else (170, 220, 170), width=3 if z % 5 == 0 else 1)
for name, (c0, c1) in {"cmp_butt": (-104, -64), "cmp_action": (-82, -40), "cmp_fore": (-48, 2)}.items():
    xa, _ = to_px(c0, 0); xb, _ = to_px(c1, 0)
    _, ya = to_px(c0, 10); _, yb = to_px(c0, -17)
    crop = ov.crop((int(xa), int(ya), int(xb), int(yb)))
    crop.thumbnail((1600, 1600)); crop.save(out + "/" + name + ".png"); print(name, crop.size)
