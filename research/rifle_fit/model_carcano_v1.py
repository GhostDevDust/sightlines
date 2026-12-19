"""Model the rifle found on the 6th floor (Warren Commission Exhibit 139): Mannlicher-Carcano M91/38 short rifle,
6.5 mm, serial C2766, with its aftermarket 4x18 Ordnance Optics scope on a left-side mount.

Writes Content/Data/Models/carcano_c2766.bin (mesh) and carcano_c2766.json (key points, sources).
Rifle frame (cm): X forward along the bore, Y right, Z up; origin at the muzzle on the bore axis.

Documented: overall length 40.2 in; wooden stock 34.8 in (longest part when taken down, Warren Report ch. 4);
barrel ~21 in (530-540 mm, M91/38 short rifle); fixed rear sight block with a V notch just ahead of the chamber and
a fixed front blade (HSCA firearms panel); 3/4-in scope tube held by split rings on a mount drilled into the left
side of the receiver, "slightly to the left and considerably higher" than the bore, iron sights visible under it
(HSCA vol. 1); C2766 made at Terni in 1940, scope turned 90 deg from its usual orientation (collector references).
Everything else (profiles, widths, small parts) follows standard M91/38 proportions and is an estimate.
Run: python -I Tools/model_carcano.py
"""
import json, math, os, struct
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "Content", "Data", "Models")
IN = 2.54

L_OVERALL = 40.2 * IN            # 102.1 cm
L_STOCK = 34.8 * IN              # 88.4 cm
L_BARREL = 53.3                  # ~21 in
X_BUTT = -L_OVERALL
X_STOCK_FRONT = X_BUTT + L_STOCK # ~ -13.7
X_BREECH = -L_BARREL

# colours: sRGB + metallic (0-255)
WOOD = (134, 84, 48, 0)
WOOD_DARK = (108, 66, 36, 0)
BLUED = (60, 62, 70, 105)        # worn bluing: dark grey-blue with some sheen
BRIGHT = (168, 168, 170, 185)    # bolt "in the white"
SCOPE_BLACK = (32, 32, 35, 70)
LEATHER = (96, 62, 38, 0)
BRASS = (170, 140, 70, 230)


class Mesh:
    def __init__(self):
        self.v, self.n, self.c, self.i = [], [], [], []

    def add(self, verts, normals, tris, col):
        base = len(self.v)
        self.v += [tuple(map(float, p)) for p in verts]
        self.n += [tuple(map(float, q)) for q in normals]
        self.c += [col] * len(verts)
        self.i += [(a + base, b + base, c + base) for a, b, c in tris]


def unit(v):
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1e-9)


def grid_mesh(P, closed_u=True):
    """P: [rings][points] 3-D grid -> verts, smooth normals, triangles (rings along the length)."""
    P = np.asarray(P, float)
    R, N = P.shape[0], P.shape[1]
    verts = P.reshape(-1, 3)
    tris = []
    for r in range(R - 1):
        for k in range(N if closed_u else N - 1):
            a = r * N + k; b = r * N + (k + 1) % N
            c = (r + 1) * N + (k + 1) % N; d = (r + 1) * N + k
            tris += [(a, b, c), (a, c, d)]
    # smooth normals from face normals
    nrm = np.zeros_like(verts)
    for a, b, c in tris:
        fn = np.cross(verts[b] - verts[a], verts[c] - verts[a])
        nrm[a] += fn; nrm[b] += fn; nrm[c] += fn
    return verts, unit(nrm), tris


def cap(mesh, ring_pts, centre, col, outward):
    ring_pts = np.asarray(ring_pts, float)
    verts = [centre] + list(ring_pts)
    tris = [(0, 1 + k, 1 + (k + 1) % len(ring_pts)) for k in range(len(ring_pts))]
    mesh.add(verts, [outward] * len(verts), tris, col)


def lathe(mesh, profile, col, y=0.0, z=0.0, seg=28, caps=True, axis=(1, 0, 0)):
    """profile: [(x, radius)] along the axis through (?, y, z)."""
    ax = np.array(axis, float); ax /= np.linalg.norm(ax)
    u = np.cross(ax, [0, 0, 1] if abs(ax[2]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u)
    w = np.cross(ax, u)
    origin = np.array([0.0, y, z])
    rings = []
    for x, r in profile:
        c = origin + ax * x
        rings.append([c + r * (math.cos(t) * u + math.sin(t) * w) for t in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    v, n, t = grid_mesh(rings)
    mesh.add(v, n, t, col)
    if caps:
        cap(mesh, rings[0], origin + ax * profile[0][0], col, -ax)
        cap(mesh, rings[-1], origin + ax * profile[-1][0], col, ax)


def superellipse(cy, cz, hw, hh, e=3.0, seg=32, z_top_flat=None):
    pts = []
    for t in np.linspace(0, 2 * math.pi, seg, endpoint=False):
        c, s = math.cos(t), math.sin(t)
        y = cy + hw * math.copysign(abs(c) ** (2 / e), c)
        z = cz + hh * math.copysign(abs(s) ** (2 / e), s)
        pts.append((y, z))
    return pts


def loft(mesh, sections, col, seg=32, caps=True, e=3.0):
    """sections: [(x, cy, cz, half_width, half_height[, exponent])] -> rounded-rectangle loft along X."""
    rings = []
    for s in sections:
        x, cy, cz, hw, hh = s[:5]
        ee = s[5] if len(s) > 5 else e
        rings.append([(x, y, z) for y, z in superellipse(cy, cz, hw, hh, ee, seg)])
    v, n, t = grid_mesh(rings)
    mesh.add(v, n, t, col)
    if caps:
        r0 = np.array(rings[0]); r1 = np.array(rings[-1])
        cap(mesh, r0, r0.mean(axis=0), col, np.array([-1.0, 0, 0]))
        cap(mesh, r1, r1.mean(axis=0), col, np.array([1.0, 0, 0]))


def tube_path(mesh, path, radius, col, seg=12):
    """a round rod along a 3-D polyline"""
    path = np.asarray(path, float)
    rings = []
    for k in range(len(path)):
        d = path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]
        d /= np.linalg.norm(d)
        u = np.cross(d, [0, 0, 1]) if abs(d[2]) < 0.9 else np.cross(d, [0, 1, 0])
        u /= np.linalg.norm(u); w = np.cross(d, u)
        rings.append([path[k] + radius * (math.cos(t) * u + math.sin(t) * w) for t in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    v, n, t = grid_mesh(rings)
    mesh.add(v, n, t, col)


def sphere(mesh, c, r, col, seg=18):
    c = np.asarray(c, float)
    rings = []
    for a in np.linspace(-math.pi / 2 + 0.15, math.pi / 2 - 0.15, seg // 2):
        rings.append([c + r * np.array([math.sin(a), math.cos(a) * math.cos(t), math.cos(a) * math.sin(t)]) for t in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    v, n, t = grid_mesh(rings)
    mesh.add(v, n, t, col)
    cap(mesh, rings[0], c + np.array([-r, 0, 0]), col, np.array([-1.0, 0, 0]))
    cap(mesh, rings[-1], c + np.array([r, 0, 0]), col, np.array([1.0, 0, 0]))


def prism(mesh, outline_yz, x0, x1, col):
    """polygon in the Y-Z plane (counter-clockwise looking down +X) extruded from x0 to x1"""
    P = np.asarray(outline_yz, float)
    n = len(P)
    # sides
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        e = b - a
        nn = np.array([0.0, e[1], -e[0]]); nn /= max(np.linalg.norm(nn), 1e-9)
        q = [(x0, a[0], a[1]), (x0, b[0], b[1]), (x1, b[0], b[1]), (x1, a[0], a[1])]
        mesh.add(q, [nn] * 4, [(0, 1, 2), (0, 2, 3)], col)
    # end faces (fan from the centroid; outlines used here are star-shaped about it)
    c = P.mean(axis=0)
    for x, nx in ((x0, -1.0), (x1, 1.0)):
        verts = [(x, c[0], c[1])] + [(x, p[0], p[1]) for p in P]
        tris = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
        mesh.add(verts, [(nx, 0, 0)] * len(verts), tris, col)


def lerp(a, b, t): return a + (b - a) * t


def build():
    m = Mesh()

    # ---------------- wooden stock: butt, wrist, receiver section, forend (34.8 in long)
    secs = []
    def stock_at(x):
        # (centre y, centre z, half width, half height) of the stock cross-section at x (estimates, M91/38 shape)
        if x <= -84.0:      # butt: heel at the top, toe at the bottom
            t = (x - X_BUTT) / (-84.0 - X_BUTT)
            top = lerp(-3.0, -1.6, t); bot = lerp(-14.2, -7.6, t ** 0.8); hw = lerp(2.0, 1.75, t)
        elif x <= -75.0:    # straight wrist
            t = (x + 84.0) / 9.0
            top = lerp(-1.6, -1.0, t); bot = lerp(-7.6, -6.2, t); hw = lerp(1.75, 1.85, t)
        elif x <= X_BREECH: # under the receiver, magazine well
            t = (x + 75.0) / (X_BREECH + 75.0)
            top = -0.4; bot = lerp(-6.2, -5.0, t); hw = 2.15
        else:               # forend, tapering to the nose cap
            t = (x - X_BREECH) / (X_STOCK_FRONT - X_BREECH)
            top = lerp(0.3, 0.1, t); bot = lerp(-5.0, -2.7, t ** 0.7); hw = lerp(2.15, 1.65, t)
        return 0.0, (top + bot) / 2, hw, (top - bot) / 2
    xs = list(np.linspace(X_BUTT + 0.6, -84.0, 9)) + list(np.linspace(-82.0, X_STOCK_FRONT, 26))
    for x in xs:
        cy, cz, hw, hh = stock_at(x)
        secs.append((x, cy, cz, hw, hh, 3.2 if x < -84 else 2.6))
    loft(m, secs, WOOD, seg=36)
    # butt plate (steel), following the butt outline
    cy, cz, hw, hh = stock_at(X_BUTT + 0.6)
    loft(m, [(X_BUTT, cy, cz, hw * 1.01, hh * 1.01, 3.2), (X_BUTT + 0.6, cy, cz, hw * 1.01, hh * 1.01, 3.2)], BLUED, seg=36)
    # upper handguard over the barrel, rear sight to the nose cap
    hg = [(x, 0.0, lerp(1.05, 0.85, (x + 45.0) / 30.0), lerp(1.45, 1.25, (x + 45.0) / 30.0), lerp(1.0, 0.85, (x + 45.0) / 30.0), 2.2)
          for x in np.linspace(-45.0, X_STOCK_FRONT - 0.5, 12)]
    loft(m, hg, WOOD_DARK, seg=24)

    # ---------------- barrel and bands
    lathe(m, [(X_BREECH, 1.45), (X_BREECH + 6, 1.35), (-30, 1.1), (-12, 0.9), (-0.0, 0.82)], BLUED, seg=28)
    # rear band with the left-side sling swivel; nose cap (front band) with the bayonet lug under it
    loft(m, [(-33.0, 0.0, -0.9, 1.95, 2.85, 3.0), (-31.2, 0.0, -0.9, 1.95, 2.85, 3.0)], BLUED, seg=28)
    loft(m, [(X_STOCK_FRONT, 0.0, -0.8, 1.8, 2.05, 3.0), (X_STOCK_FRONT + 3.2, 0.0, -0.5, 1.45, 1.6, 3.0)], BLUED, seg=28)
    loft(m, [(X_STOCK_FRONT + 1.0, 0.0, -2.75, 0.45, 0.45, 2.2), (X_STOCK_FRONT + 6.0, 0.0, -2.6, 0.42, 0.42, 2.2)], BLUED, seg=12)
    tube_path(m, [(-32.1 + 0.9 * math.cos(a), -2.05 - 0.9 * math.sin(a) * 0.15, -2.6 - 0.9 * math.sin(a)) for a in np.linspace(0, math.pi, 10)], 0.18, BLUED)

    # ---------------- sights (the iron sights the HSCA panel described)
    # rear sight: block in front of the chamber with a V notch, notch bottom 2.25 cm over the bore
    REAR_X0, REAR_X1 = -47.6, -46.4
    notch = [(-1.25, 1.1), (1.25, 1.1), (1.25, 3.2), (0.3, 3.2), (0.0, 2.9), (-0.3, 3.2), (-1.25, 3.2)]
    prism(m, notch, REAR_X0, REAR_X1, BLUED)
    lathe(m, [(-49.5, 1.5), (-44.0, 1.5)], BLUED, seg=24)                       # sight base collar
    # front sight: collar, stud and blade, tip 2.15 cm over the bore just behind the muzzle
    lathe(m, [(-3.6, 1.02), (-1.2, 1.02)], BLUED, seg=24)
    prism(m, [(-0.45, 0.6), (0.45, 0.6), (0.3, 1.6), (-0.3, 1.6)], -3.2, -1.4, BLUED)
    prism(m, [(-0.1, 1.55), (0.1, 1.55), (0.1, 2.8), (-0.1, 2.8)], -2.6, -1.6, BLUED)

    # ---------------- receiver, bolt, safety, magazine, trigger guard
    lathe(m, [(-75.5, 1.45), (-70.5, 1.55), (-70.5, 1.25), (-58.5, 1.25), (-58.5, 1.6), (X_BREECH, 1.7)], BLUED, seg=28)
    lathe(m, [(-79.5, 0.95), (-62.0, 0.95)], BRIGHT, z=0.35, seg=20)              # bolt body (in the white)
    lathe(m, [(-82.2, 0.8), (-79.4, 0.95)], BLUED, z=0.35, seg=20)                # cocking piece
    loft(m, [(-81.6, 0.6, 1.4, 0.15, 0.9, 2.0), (-80.9, 0.6, 1.4, 0.15, 0.9, 2.0)], BLUED, seg=16)   # safety flag
    # straight bolt handle out to the right with a round knob
    tube_path(m, [(-69.5, 0.9, 0.2), (-70.3, 4.5, -0.3), (-70.9, 7.8, -0.9)], 0.42, BRIGHT)
    sphere(m, (-71.0, 8.4, -1.0), 0.95, BRIGHT)
    # en-bloc clip magazine box under the receiver
    loft(m, [(x, 0.0, -6.4, 1.15, 1.35, 4.0) for x in np.linspace(-64.5, -57.5, 4)], BLUED, seg=20)
    # trigger guard loop and trigger
    guard = [(-75.5, 0, -5.8)] + [(-71.0 + 4.2 * math.cos(a), 0.0, -6.0 - 2.4 * math.sin(a)) for a in np.linspace(math.pi, 2 * math.pi, 14)] + [(-66.8, 0, -5.8)]
    tube_path(m, guard, 0.28, BLUED)
    tube_path(m, [(-70.6, 0, -5.4), (-70.9, 0, -6.6), (-71.6, 0, -7.4)], 0.22, BLUED)

    # ---------------- the scope on its left-side mount (3/4-in tube, Ordnance Optics 4x18)
    SY, SZ = -2.3, 5.2                     # scope axis: left of and well above the bore (est.)
    X_EYE, X_OBJ = -76.5, -49.5            # ~27 cm long (est.)
    lathe(m, [(X_EYE, 1.45), (X_EYE + 3.6, 1.45), (X_EYE + 5.6, 0.96), (X_OBJ - 6.0, 0.96), (X_OBJ - 4.0, 1.2), (X_OBJ, 1.2)], SCOPE_BLACK, y=SY, z=SZ, seg=28)
    lathe(m, [(-65.8, 1.28), (-61.8, 1.28)], SCOPE_BLACK, y=SY, z=SZ, seg=28)      # turret saddle
    # turrets turned 90 deg on C2766: one up, one to the left
    for d in ((0, 0, 1), (0, -1, 0)):
        d = np.array(d, float)
        c0 = np.array([-63.8, SY, SZ]) + d * 1.1
        lathe_axis = d
        # small cylinder along d
        u = np.cross(lathe_axis, [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(lathe_axis, u)
        rings = [[c0 + lathe_axis * h + 0.62 * (math.cos(t) * u + math.sin(t) * w) for t in np.linspace(0, 2 * math.pi, 18, endpoint=False)] for h in (0.0, 1.25)]
        v, n, t = grid_mesh(rings); m.add(v, n, t, SCOPE_BLACK)
        cap(m, rings[1], c0 + lathe_axis * 1.25, SCOPE_BLACK, lathe_axis)
    # split rings and the side mount drilled into the left of the receiver
    for rx in (-69.0, -57.5):
        lathe(m, [(rx - 0.6, 1.22), (rx + 0.6, 1.22)], BLUED, y=SY, z=SZ, seg=28)
        prism(m, [(-2.65, 1.0), (-1.65, 1.0), (-1.65, 4.2), (-2.65, 4.2)], rx - 0.45, rx + 0.45, BLUED)  # ring base
    prism(m, [(-2.05, -0.6), (-1.5, -0.6), (-1.5, 1.8), (-2.05, 1.8)], -70.5, -56.0, BLUED)               # mount plate
    for sx in (-67.0, -59.5):
        sphere(m, (sx, -2.12, 0.6), 0.32, BRIGHT, seg=10)                                                 # screw heads

    # ---------------- sling (leather), left side, front swivel to the butt
    p0 = np.array([-32.1, -2.3, -3.3]); p1 = np.array([-91.0, -2.3, -9.5])
    pts = []
    for k in range(25):
        t = k / 24.0
        p = p0 + (p1 - p0) * t
        p[2] -= 7.0 * 4 * t * (1 - t)          # sag
        pts.append(p)
    rings = []
    for k, p in enumerate(pts):
        d = pts[min(k + 1, 24)] - pts[max(k - 1, 0)]; d /= np.linalg.norm(d)
        side = np.cross(d, [0, 1, 0]); side /= np.linalg.norm(side)
        out = np.array([0, -1.0, 0])
        rings.append([p + side * 1.3 + out * 0.15, p - side * 1.3 + out * 0.15, p - side * 1.3 - out * 0.15, p + side * 1.3 - out * 0.15])
    v, n, t = grid_mesh(rings)
    m.add(v, n, t, LEATHER)
    sphere(m, (-91.0, -2.05, -9.3), 0.35, BLUED, seg=10)    # butt swivel

    # key points for the game (rifle frame, cm)
    rear_notch = np.array([(REAR_X0 + REAR_X1) / 2, 0.0, 2.9])
    front_tip = np.array([-2.1, 0.0, 2.8])
    sight_dir = unit(front_tip - rear_notch)
    eye_iron = rear_notch - sight_dir * 35.0                 # cheek on the comb, ~35 cm behind the rear sight
    keys = {
        "muzzle": [0, 0, 0],
        "rear_notch": rear_notch.round(3).tolist(), "front_tip": front_tip.round(3).tolist(),
        "eye_iron": eye_iron.round(3).tolist(),
        "scope_axis_y": SY, "scope_axis_z": SZ, "scope_objective_x": X_OBJ, "scope_eyepiece_x": X_EYE,
        "eye_scope": [X_EYE - 7.0, SY, SZ],                  # ~7 cm eye relief (est.)
        "scope_camera": [X_OBJ + 2.0, SY, SZ],               # just in front of the objective lens
    }
    return m, keys


def write(m, keys):
    os.makedirs(OUT_DIR, exist_ok=True)
    v = np.asarray(m.v, np.float32); n = np.asarray(m.n, np.float32)
    c = np.asarray(m.c, np.uint8); i = np.asarray(m.i, np.uint32).reshape(-1)
    path = os.path.join(OUT_DIR, "carcano_c2766.bin")
    with open(path, "wb") as f:
        f.write(b"SLM1")
        f.write(struct.pack("<II", len(v), len(i)))
        f.write(v.tobytes()); f.write(n.tobytes()); f.write(c.tobytes()); f.write(i.tobytes())
    meta = {"name": "Mannlicher-Carcano M91/38 short rifle C2766 with 4x18 Ordnance Optics scope",
            "frame": "cm; X forward along the bore, Y right, Z up; origin at the muzzle",
            "overall_length_in": 40.2, "stock_length_in": 34.8, "barrel_length_cm": L_BARREL,
            "keys": keys,
            "sources": ["Warren Report ch. 4 (40.2 in overall, 34.8 in stock)", "HSCA vol. 1 firearms panel (sights, mount)",
                        "M91/38 short rifle references (barrel ~530-540 mm)"],
            "estimated": "stock profile, part sizes, scope length and offset, sling path"}
    json.dump(meta, open(os.path.join(OUT_DIR, "carcano_c2766.json"), "w"), indent=1)
    print(f"wrote {path}: {len(v)} verts, {len(i) // 3} tris; bbox x {v[:,0].min():.1f}..{v[:,0].max():.1f} "
          f"y {v[:,1].min():.1f}..{v[:,1].max():.1f} z {v[:,2].min():.1f}..{v[:,2].max():.1f}")
    print("keys", json.dumps(keys))


if __name__ == "__main__":
    write(*build())
