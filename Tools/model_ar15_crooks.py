"""Model the rifle recovered on the AGR roof (Butler, PA, 13 July 2024): a DPMS Panther Arms A-15 (AR-15 type,
5.56x45 mm / .223 Rem) with an Aero Precision Atlas R-One M-LOK handguard, an enclosed red-dot sight marked "AEMS"
on the top rail, flip-up iron sights front and rear, an angled fore-grip, a Magpul collapsible stock and grip, and a
bird-cage flash hider (FBI evidence photo "extended-rifle-pic.jpg", FBI Laboratory 2024-01571 item 28; House Task
Force report pp. 132, 143).

Writes Content/Data/Models/ar15_crooks.bin (mesh) and ar15_crooks.json (key points, sources).
Rifle frame (cm): X forward along the bore, Y right, Z up; origin at the muzzle (front face of the flash hider).

The side profile is MEASURED from the FBI photo (right side, muzzle to the right, with the FBI's inch ruler in frame):
the ruler gives 88.34 px/in (67 half-inch ticks, 1.4 px rms); the bore axis runs through the centres of the flash
hider and the buffer tube (0.26 deg tilt in the photo). Every x position and every top/bottom edge below comes from
that photo (research/butler/work: profile.json). Overall length as photographed: 36.4 in (FBI ruler).
Not in the photo, so ESTIMATED: widths seen from above (standard AR-15 parts); the magazine (none was in the rifle in
the photo; the record mentions spare magazines but not their type: a 30-round polymer magazine is drawn); the AEMS
window size (Holosun AEMS-style, 28 x 22 mm) and that the red dot sits on the iron sights' line (co-witness); the
stock as it was before the shooting (the photo shows its cheek piece broken; HTF pp. 143, 147).
Run: python -I Tools/model_ar15_crooks.py
"""
import json, math, os, struct, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from model_carcano import Mesh, lathe, loft, prism, unit, cap, grid_mesh  # shared mesh helpers

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "Content", "Data", "Models")
IN = 2.54

# colours: sRGB + metallic (0-255). Black anodised aluminium / parkerised steel / black polymer
ANOD = (38, 38, 41, 70)
STEEL = (44, 44, 46, 120)
POLY = (30, 30, 32, 0)
GLASS = (40, 70, 60, 200)        # the optic's coated window (seen edge-on in the photo)
RED = (230, 20, 20, 0)

# measured (photo) key heights above the bore, cm
Z_RAIL = 3.10                    # top of the Picatinny rail (receiver and handguard)
Z_SIGHT = 5.20                   # flip-up front post tip / rear aperture centre (front sight top measured 5.20)


def box(m, x0, x1, y0, y1, z0, z1, col):
    prism(m, [(y0, z0), (y1, z0), (y1, z1), (y0, z1)], x0, x1, col)


def ring_yz(m, x0, x1, cy, cz, r_out, r_in, col, seg=20):
    """a flat ring (aperture) in the Y-Z plane, from x0 to x1"""
    for k in range(seg):
        a0 = 2 * math.pi * k / seg; a1 = 2 * math.pi * (k + 1) / seg
        q = [(cy + r_in * math.cos(a0), cz + r_in * math.sin(a0)), (cy + r_out * math.cos(a0), cz + r_out * math.sin(a0)),
             (cy + r_out * math.cos(a1), cz + r_out * math.sin(a1)), (cy + r_in * math.cos(a1), cz + r_in * math.sin(a1))]
        prism(m, q, x0, x1, col)


def build():
    m = Mesh()
    # --- muzzle: bird-cage flash hider (x -5.2..0, dia 2.07 measured) and barrel (dia 1.8 measured) out to the sight
    lathe(m, [(-5.2, 1.0), (-4.6, 1.04), (-0.4, 1.04), (0.0, 0.95)], STEEL, seg=20)
    for k in range(4):                                                     # the cage's slots, darker
        a = math.radians(45 + 90 * k) if k < 3 else math.radians(315)
        y, z = 1.02 * math.cos(a), 1.02 * math.sin(a)
        box(m, -3.6, -1.0, y - 0.12, y + 0.12, z - 0.12, z + 0.12, POLY)
    lathe(m, [(-46.0, 0.95), (-12.0, 0.93), (-5.2, 0.9)], STEEL, seg=18)
    # --- front flip-up sight on the rail at the end of the handguard (x -8.6..-6.8 measured)
    box(m, -8.6, -6.8, -1.05, 1.05, Z_RAIL - 0.2, 3.95, ANOD)               # base on the rail
    box(m, -7.9, -7.3, -0.95, -0.62, 3.9, Z_SIGHT + 0.05, ANOD)            # protective ears
    box(m, -7.9, -7.3, 0.62, 0.95, 3.9, Z_SIGHT + 0.05, ANOD)
    box(m, -7.75, -7.45, -0.11, 0.11, 3.9, Z_SIGHT, STEEL)                 # the post; its tip is the sight's front point
    # --- handguard (Atlas R-One M-LOK, x -46.2..-8.6 measured: bottom -2.26, rail top +3.10), a rounded tube + top rail
    loft(m, [(-46.2, 0.0, 0.42, 1.95, 2.66, 3.2), (-8.6, 0.0, 0.42, 1.95, 2.66, 3.2)], ANOD, seg=28)
    box(m, -46.2, -8.6, -1.05, 1.05, 2.9, Z_RAIL, ANOD)                      # top rail
    for x in np.arange(-44.0, -10.0, 3.2):                                  # M-LOK slots (dark), both sides
        for side in (-1, 1):
            box(m, x, x + 2.0, side * 1.96 - 0.02, side * 1.96 + 0.02, -0.3, 0.6, POLY)
    for x in np.arange(-45.5, -9.0, 1.0):                                   # rail teeth
        box(m, x, x + 0.5, -1.06, 1.06, Z_RAIL, Z_RAIL + 0.12, ANOD)
    # --- angled fore-grip (x -29.5..-26.2, bottom -5.48 measured) and a small rail item at -20 (bottom -3.69)
    prism(m, [(-1.25, -2.1), (1.25, -2.1), (1.25, -2.6), (-1.25, -2.6)], -30.0, -25.8, POLY)
    loft(m, [(-29.6, 0.0, -3.2, 1.1, 1.0, 2.5), (-27.6, 0.0, -4.3, 1.1, 1.3, 2.5), (-26.6, 0.0, -5.1, 1.1, 0.5, 2.5)], POLY, seg=16)
    box(m, -20.8, -19.2, -1.2, 1.2, -3.69, -2.1, POLY)
    # --- upper receiver (x -66.2..-46.2): flat-top rail at +3.10, bottom at the parting line ~-2.7
    loft(m, [(-66.2, 0.0, 0.2, 1.3, 2.9, 4.0), (-46.2, 0.0, 0.2, 1.3, 2.9, 4.0)], ANOD, seg=24)
    box(m, -66.0, -46.2, -1.05, 1.05, 2.8, Z_RAIL, ANOD)
    for x in np.arange(-65.5, -46.5, 1.0):
        box(m, x, x + 0.5, -1.06, 1.06, Z_RAIL, Z_RAIL + 0.12, ANOD)
    box(m, -58.0, -51.5, 1.28, 1.36, -1.6, 0.8, POLY)                      # ejection port (dark), right side
    box(m, -54.6, -53.7, 1.3, 2.4, -0.6, 0.1, STEEL)                        # forward assist
    box(m, -67.4, -65.6, -1.6, 1.6, 2.0, 2.9, ANOD)                         # charging handle latch (top 2.9 measured at -65)
    # --- rear flip-up sight (x -59.4..-58.4 measured; top 5.48): two posts and a top bar around the aperture
    box(m, -59.4, -58.4, -0.8, 0.8, Z_RAIL - 0.2, 4.6, ANOD)                 # base
    box(m, -59.2, -58.9, -0.75, -0.42, 4.6, 5.48, ANOD)
    box(m, -59.2, -58.9, 0.42, 0.75, 4.6, 5.48, ANOD)
    ring_yz(m, -59.2, -58.9, 0.0, Z_SIGHT, 0.42, 0.25, ANOD)                 # aperture: 5 mm hole on the sight line
    # --- red-dot sight "AEMS" on the rail (x -51.7..-46.3 measured, housing top +8.9): base, window frame, top shroud
    X0, X1 = -51.7, -46.3
    W_HALF = 1.40                                                            # window half-width (est., 28 mm window)
    WIN_Z0, WIN_Z1 = Z_SIGHT - 1.1, Z_SIGHT + 1.1                            # 22 mm tall, centred on the sight line (co-witness, est.)
    box(m, X0, X1, -1.75, 1.75, Z_RAIL, WIN_Z0, POLY)                         # mount / base
    box(m, X0, X1, -1.75, -W_HALF, WIN_Z0, WIN_Z1, POLY)                     # side walls
    box(m, X0, X1, W_HALF, 1.75, WIN_Z0, WIN_Z1, POLY)
    box(m, X0, X1, -1.75, 1.75, WIN_Z1, 8.2, POLY)                           # top shroud
    box(m, -49.8, -48.4, -0.6, 0.6, 8.2, 8.9, POLY)                          # top turret (measured top 8.9)
    box(m, -49.6, -48.6, 1.75, 2.35, 5.2, 6.6, POLY)                         # right-side turret / buttons
    # (the window is left open: the shooter's view goes through it)
    # --- lower receiver (x -66..-46.2 measured): trigger guard -59.5..-54.5 and magazine well -54.5..-46.2 (bottom -8.1
    # sloping to -7.0 at the front, measured), pistol grip to -15.3
    prism(m, [(-1.15, -2.7), (1.15, -2.7), (1.15, -5.0), (-1.15, -5.0)], -66.0, -46.2, ANOD)
    prism(m, [(-1.4, -5.0), (1.4, -5.0), (1.4, -8.1), (-1.4, -8.1)], -54.5, -50.0, ANOD)      # magazine well (rear)
    prism(m, [(-1.4, -5.0), (1.4, -5.0), (1.4, -7.2), (-1.4, -7.2)], -50.0, -46.2, ANOD)      # magazine well (front)
    box(m, -59.6, -54.5, -0.3, 0.3, -8.1, -7.7, ANOD)                        # trigger guard: bottom bar
    box(m, -55.0, -54.5, -0.3, 0.3, -7.7, -5.0, ANOD)                        #   front post
    box(m, -57.3, -56.95, -0.12, 0.12, -6.9, -5.0, STEEL)                    # trigger
    # pistol grip (Magpul MOE-type), raked back: measured top x -64.8..-59.3 under the receiver, bottom x -65.8..-61.6 at -15.3
    grip = [(-62.0, -5.2), (-62.6, -8.0), (-63.2, -11.0), (-63.7, -13.6), (-63.7, -15.0)]
    for (xa, za), (xb, zb) in zip(grip[:-1], grip[1:]):
        prism(m, [(-1.45, zb), (1.45, zb), (1.45, za), (-1.45, za)], min(xa, xb) - 2.1, max(xa, xb) + 2.1, POLY)
    # magazine (not in the lab photo; a 30-round polymer magazine, ESTIMATED), curving forward under the well
    for xa, xb_, za, zb in [(-54.2, -46.6, -7.2, -12.5), (-53.8, -46.0, -12.5, -16.5), (-53.2, -45.2, -16.5, -20.2), (-52.3, -44.2, -20.2, -23.2)]:
        prism(m, [(-1.22, zb), (1.22, zb), (1.22, za), (-1.22, za)], xa, xb_, POLY)
    box(m, -52.6, -43.9, -1.4, 1.4, -23.9, -23.2, POLY)                     # base plate
    # --- buffer tube (dia 1.15 in = 2.9 cm, top +1.43 measured) and Magpul-type stock (butt at -92.6, top +1.66)
    lathe(m, [(-86.0, 1.46), (-66.2, 1.46)], ANOD, seg=20)
    box(m, -69.0, -66.2, -1.6, 1.6, -1.7, 1.6, ANOD)                        # receiver extension / castle nut
    # stock (Magpul MOE/CTR type, measured: butt at -92.6, top +1.66 from -83 to -74, toe -11.6 at -89):
    # a body around the tube, the butt plate, and the open brace from the toe up to the body
    loft(m, [(-90.6, 0.0, -0.4, 1.9, 2.05, 3.0), (-74.0, 0.0, -0.25, 1.85, 1.9, 3.0)], POLY, seg=20)          # body
    loft(m, [(-93.0, 0.0, -5.0, 1.95, 6.6, 4.0), (-90.6, 0.0, -5.0, 1.95, 6.6, 4.0)], POLY, seg=16)            # butt plate
    # the brace: a 3.2 x 2 cm bar from the toe up to the body, built along X and turned into place
    p0, p1 = np.array([-90.8, 0.0, -10.2]), np.array([-77.0, 0.0, -1.9])
    L = float(np.linalg.norm(p1 - p0)); ang = math.atan2(p1[2] - p0[2], p1[0] - p0[0])
    ca, sa = math.cos(ang), math.sin(ang)
    tmp = Mesh(); prism(tmp, [(-1.6, -1.0), (1.6, -1.0), (1.6, 1.0), (-1.6, 1.0)], 0.0, L, POLY)
    m.add([(p0[0] + x * ca - z * sa, y, p0[2] + x * sa + z * ca) for x, y, z in tmp.v],
          [(x * ca - z * sa, y, x * sa + z * ca) for x, y, z in tmp.n], tmp.i, POLY)
    box(m, -91.0, -89.0, -1.6, 1.6, -11.6, -9.0, POLY)                      # toe

    # key points for the game (rifle frame, cm)
    front_tip = np.array([-7.6, 0.0, Z_SIGHT])
    rear_aperture = np.array([-59.05, 0.0, Z_SIGHT])
    sight_dir = unit(front_tip - rear_aperture)
    eye = rear_aperture - sight_dir * 12.5                    # eye ~12.5 cm behind the rear aperture (cheek on the stock; est.)
    keys = {
        "muzzle": [0, 0, 0],
        "rear_notch": rear_aperture.round(3).tolist(), "front_tip": front_tip.round(3).tolist(),
        "eye_iron": eye.round(3).tolist(),
        "eye_dot": eye.round(3).tolist(),                     # red dot: same head position (unlimited eye relief)
        "dot_center": [round((X0 + X1) / 2, 3), 0.0, Z_SIGHT],
        "eye_scope": eye.round(3).tolist(), "scope_camera": eye.round(3).tolist(),   # no scope on this rifle
        "sight_height_cm": Z_SIGHT,
    }
    return m, keys


def write(m, keys):
    os.makedirs(OUT_DIR, exist_ok=True)
    v = np.asarray(m.v, np.float32); n = np.asarray(m.n, np.float32)
    c = np.asarray(m.c, np.uint8); i = np.asarray(m.i, np.uint32).reshape(-1)
    path = os.path.join(OUT_DIR, "ar15_crooks.bin")
    with open(path, "wb") as f:
        f.write(b"SLM1")
        f.write(struct.pack("<II", len(v), len(i)))
        f.write(v.tobytes()); f.write(n.tobytes()); f.write(c.tobytes()); f.write(i.tobytes())
    meta = {"name": "DPMS Panther Arms A-15 (AR-15 type) with AEMS red-dot sight and flip-up iron sights",
            "frame": "cm; X forward along the bore, Y right, Z up; origin at the muzzle",
            "overall_length_in": 36.4,
            "keys": keys,
            "sources": ["FBI evidence photo extended-rifle-pic.jpg (FBI Laboratory 2024-01571, item 28; fbi.gov Butler photos, 28 Aug 2024): "
                        "side profile, part positions, sight heights (inch ruler in frame, 88.34 px/in)",
                        "House Task Force final report (H. Rept. 118-873) pp. 132, 143: DPMS AR-15 type, 5.56 mm, Magpul stock, AEMS optic",
                        "FBI 29 Jul 2024 update: DPMS AR-15 style, collapsible stock"],
            "estimated": "widths seen from above; the magazine (none in the photo); the AEMS window size and co-witness height; "
                         "the eye position; the stock before its cheek piece broke"}
    json.dump(meta, open(os.path.join(OUT_DIR, "ar15_crooks.json"), "w"), indent=1)
    print(f"wrote {path}: {len(v)} verts, {len(i) // 3} tris; bbox x {v[:,0].min():.1f}..{v[:,0].max():.1f} "
          f"y {v[:,1].min():.1f}..{v[:,1].max():.1f} z {v[:,2].min():.1f}..{v[:,2].max():.1f}")
    print("keys", json.dumps(keys))


if __name__ == "__main__":
    write(*build())
