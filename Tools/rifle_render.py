"""Render the rifle model's right side (orthographic, same frame as Tools/photo_rectify.py: x -104..+2, z -18..+9 cm at
20 px/cm) and stack it under the rectified photo for comparison.
Usage: python -I Tools/rifle_render.py <model.bin> <rect.png> <out.png>"""
import sys, struct
import numpy as np
from PIL import Image, ImageDraw

binp, rectp, outp = sys.argv[1:4]
raw = open(binp, "rb").read()
nv, ni = struct.unpack("<II", raw[4:12]); off = 12
V = np.frombuffer(raw, np.float32, nv * 3, off).reshape(-1, 3); off += nv * 12
N = np.frombuffer(raw, np.float32, nv * 3, off).reshape(-1, 3); off += nv * 12
C = np.frombuffer(raw, np.uint8, nv * 4, off).reshape(-1, 4); off += nv * 4
I = np.frombuffer(raw, np.uint32, ni, off).reshape(-1, 3)
X0, X1, Z0, Z1, R = -104.0, 2.0, -18.0, 9.0, 20.0
W, H = int((X1 - X0) * R), int((Z1 - Z0) * R)
img = Image.new("RGB", (W, H), (214, 211, 210))
d = ImageDraw.Draw(img)
light = np.array([0.35, 0.75, 0.55]); light /= np.linalg.norm(light)        # from the camera side, above, a bit forward
order = np.argsort(V[I].mean(axis=1)[:, 1])                                 # far (-Y) first, near (+Y) last
for t in I[order]:
    p = V[t]
    fn = np.cross(p[1] - p[0], p[2] - p[0]); n = np.linalg.norm(fn)
    if n < 1e-9: continue
    fn /= n
    if fn[1] < 0: fn = -fn                                                   # face the camera (two-sided)
    col = C[t[0], :3].astype(float); metal = C[t[0], 3] / 255.0
    lit = 0.38 + 0.62 * max(0.0, float(np.dot(fn, light)))
    spec = metal * 0.55 * max(0.0, float(np.dot(fn, light))) ** 12 * 255
    c = tuple(int(min(255, col[k] * lit * 1.25 + spec)) for k in range(3))
    d.polygon([((q[0] - X0) * R, (Z1 - q[2]) * R) for q in p], fill=c)
photo = Image.open(rectp).convert("RGB")
out = Image.new("RGB", (W, H * 2 + 40), (255, 255, 255))
out.paste(photo, (0, 0)); out.paste(img, (0, H + 40))
dd = ImageDraw.Draw(out)
dd.text((10, H + 8), "above: National Archives photo of CE 139 (straightened to the bore, 1 cm = 20 px)     below: the game's model, same scale", fill=(0, 0, 0))
out.save(outp)
small = out.resize((W * 3 // 4, (H * 2 + 40) * 3 // 4), Image.LANCZOS)
small.save(outp.replace(".png", "_small.png"))
print("wrote", outp, out.size)
