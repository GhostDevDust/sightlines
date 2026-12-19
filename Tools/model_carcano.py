"""Model the rifle found on the 6th floor (Warren Commission Exhibit 139): Mannlicher-Carcano M91/38 short rifle,
6.5 mm, serial C2766, with its aftermarket 4x18 Ordnance Optics scope on a left-side mount.

Writes Content/Data/Models/carcano_c2766.bin (mesh) and carcano_c2766.json (key points, sources).
Rifle frame (cm): X forward along the bore, Y right, Z up; origin at the muzzle on the bore axis.

The side profile is MEASURED from the National Archives photograph of CE 139 (FBI exhibit C14, NAID 305134, right
side, muzzle to the right): Tools/photo_rectify.py straightens it onto the bore axis (through the muzzle and the
cocking piece) in centimetres, scaled to the documented 40.2 in overall length (Warren Report ch. 4). Every x
position and every top/bottom edge below comes from that photo: butt, comb, wrist, trigger guard, magazine,
cocking piece, bolt handle and knob, receiver, scope (eyepiece, rings, turret, objective), rear sight, handguard,
rear band, nose cap, bayonet bar, front sight, barrel. Widths (seen from above) are not in the photo: they follow
M91/38 proportions (estimated), as do the scope's left offset and the sling path (the sling lies loose in the photo).
Colours follow the photo (very dark stained stock, blued metal, bare bolt, black scope, brown leather sling).
Run: python -I Tools/model_carcano.py
"""
import json, math, os, struct
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "Content", "Data", "Models")
IN = 2.54

L_OVERALL = 40.2 * IN            # 102.1 cm, documented
PHOTO_HEEL = -101.6              # heel position measured in the rectified photo (before scaling to 40.2 in)
FX = L_OVERALL / -PHOTO_HEEL     # photo cm -> documented cm along the rifle (0.5 %)

# colours: sRGB + metallic (0-255), from the photo (its tone curve crushes the darks: lifted a little)
WOOD = (44, 29, 21, 0)           # dark-stained stock
WOOD_WORN = (80, 50, 31, 0)      # worn edges (forend tip, handguard tip)
BLUED = (40, 42, 48, 110)
BLUED_LIGHT = (62, 66, 74, 125)  # bands and nose cap (more worn)
BRIGHT = (128, 126, 122, 175)    # bolt "in the white" (dull)
KNOB = (160, 157, 150, 200)
SCOPE_BLACK = (20, 20, 23, 60)
LEATHER = (82, 52, 33, 0)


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

    # ---------------- wooden stock, measured side profile: (x, z top, z bottom, half width)
    # butt (rear face slanted: heel 1.4 cm behind the toe), comb, wrist (its bottom line hidden by the sling in the
    # photo: continued from the butt's bottom line), action seat, forend to the nose cap
    prof = [(-101.6, -5.0, -5.5, 1.9), (-101.25, -4.9, -7.9, 2.0), (-100.9, -4.8, -10.4, 2.05), (-100.55, -4.7, -13.0, 2.08),
            (-100.2, -4.65, -15.5, 2.1), (-98.0, -4.35, -15.2, 2.1), (-96.0, -4.15, -14.5, 2.08), (-92.0, -3.8, -13.05, 2.02),
            (-88.0, -3.45, -11.8, 1.95), (-84.0, -3.1, -10.35, 1.87), (-82.0, -2.95, -9.7, 1.8), (-81.0, -3.15, -9.4, 1.72),
            (-80.0, -3.0, -9.0, 1.66), (-78.0, -2.85, -8.35, 1.6), (-76.0, -2.6, -7.7, 1.58), (-74.0, -1.9, -7.05, 1.62),
            (-72.0, -1.3, -6.4, 1.72), (-70.5, -0.9, -6.0, 1.85), (-69.0, -0.45, -6.0, 1.95), (-64.0, -0.3, -6.1, 2.0),
            (-58.0, -0.2, -6.25, 2.0), (-55.0, -0.1, -6.4, 1.95), (-52.0, 0.0, -6.5, 1.9), (-50.0, 0.1, -5.9, 1.85),
            (-48.0, 0.15, -5.55, 1.8), (-46.0, 0.2, -5.2, 1.78), (-44.0, 0.2, -4.9, 1.75), (-40.0, 0.2, -4.55, 1.72),
            (-36.0, 0.2, -4.35, 1.7), (-32.0, 0.2, -4.2, 1.68), (-28.0, 0.2, -4.05, 1.66), (-25.0, 0.2, -3.8, 1.62),
            (-22.0, 0.15, -3.65, 1.58), (-19.0, 0.1, -3.55, 1.55), (-17.0, 0.05, -3.4, 1.52), (-16.0, 0.0, -3.2, 1.47),
            (-15.2, -0.25, -2.85, 1.38)]
    secs = []
    for x, top, bot, hw in prof:
        secs.append((x, 0.0, (top + bot) / 2, hw, (top - bot) / 2, 3.2 if x < -84 else 2.6))
    loft(m, secs, WOOD, seg=36)
    # butt plate: steel, on the slanted rear face (heel -101.6/-5.0 to toe -100.2/-15.5)
    heel, toe = np.array([-101.6, -5.0]), np.array([-100.2, -15.5])
    fdir = (toe - heel) / np.linalg.norm(toe - heel); fn = np.array([-fdir[1], fdir[0]])       # face normal (pointing back)
    if fn[0] > 0: fn = -fn
    plate = []
    for t in np.linspace(0.0, 1.0, 8):
        q = heel + (toe - heel) * t
        plate.append([(q[0] + fn[0] * d, y, q[1] + fn[1] * d) for d in (-0.32, 0.03) for y in (-2.05, 2.05)])
    for k in range(len(plate) - 1):
        a0, a1 = plate[k], plate[k + 1]
        quads = [(a0[0], a0[1], a1[1], a1[0]), (a0[2], a1[2], a1[3], a0[3]), (a0[0], a1[0], a1[2], a0[2]), (a0[1], a0[3], a1[3], a1[1])]
        for qd in quads:
            e1 = np.subtract(qd[1], qd[0]); e2 = np.subtract(qd[2], qd[0]); nn = np.cross(e1, e2); nn = nn / max(np.linalg.norm(nn), 1e-9)
            m.add(qd, [nn] * 4, [(0, 1, 2), (0, 2, 3)], BLUED)
    # upper handguard over the barrel: from the rear sight base to just past the rear band, rounded tip
    hg = [(-44.0, 1.5), (-40.0, 1.45), (-34.0, 1.4), (-30.0, 1.35), (-27.3, 1.3), (-26.6, 1.2), (-26.0, 1.05), (-25.5, 0.88), (-25.25, 0.78)]
    loft(m, [(x, 0.0, (t - 0.45) / 2, 1.32, (t + 0.45) / 2, 2.2) for x, t in hg], WOOD, seg=24)
    loft(m, [(-26.6, 0.0, 0.5, 1.33, 0.66, 2.2), (-25.25, 0.0, 0.2, 1.0, 0.55, 2.2)], WOOD_WORN, seg=24)        # worn tip

    # ---------------- barrel, rear band, nose cap, bayonet bar
    lathe(m, [(-51.0, 1.1), (-46.7, 1.1), (-46.7, 0.95), (-30.0, 0.8), (-20.0, 0.72), (-10.8, 0.7), (-10.75, 0.64), (-4.0, 0.62), (0.0, 0.6)], BLUED, seg=28)
    loft(m, [(-28.9, 0.0, -1.42, 1.78, 2.9, 3.2), (-27.25, 0.0, -1.35, 1.74, 2.85, 3.2)], BLUED_LIGHT, seg=28)       # rear band
    sphere(m, (-28.05, 1.8, -1.4), 0.32, KNOB, seg=10)                                                              # its screw
    loft(m, [(-18.0, 0.0, -1.04, 1.56, 1.77, 3.0), (-14.6, 0.0, -1.0, 1.5, 1.73, 3.0), (-14.5, 0.0, -0.88, 1.45, 1.83, 3.0),
             (-13.0, 0.0, -0.68, 1.32, 1.63, 3.0)], BLUED_LIGHT, seg=28)                                            # nose cap
    for sx, sz in ((-17.1, -1.25), (-14.1, -1.1)):
        sphere(m, (sx, 1.55, sz), 0.28, KNOB, seg=10)
    loft(m, [(-13.0, 0.0, -1.25, 0.5, 0.36, 2.4), (-9.3, 0.0, -1.25, 0.48, 0.34, 2.4)], BLUED_LIGHT, seg=12)          # bayonet bar
    loft(m, [(-9.35, 0.0, -1.0, 0.42, 0.5, 2.4), (-9.0, 0.0, -1.0, 0.42, 0.5, 2.4)], BLUED_LIGHT, seg=12)             # its catch

    # ---------------- sights: fixed rear leaf with a V notch, front blade
    REAR_X0, REAR_X1 = -45.9, -45.4
    prism(m, [(-1.25, -0.9), (1.25, -0.9), (1.25, 1.35), (-1.25, 1.35)], -46.8, -44.2, BLUED)                       # base block
    notch = [(-0.9, 1.3), (0.9, 1.3), (0.9, 1.9), (0.25, 1.9), (0.0, 1.7), (-0.25, 1.9), (-0.9, 1.9)]
    prism(m, notch, REAR_X0, REAR_X1, BLUED)
    lathe(m, [(-3.6, 0.82), (-2.1, 0.82)], BLUED, seg=24)                                                        # front sight collar
    blade = [(-0.13, 0.75), (0.13, 0.75)] + [(0.13 * math.cos(a), 1.5 + 0.15 * math.sin(a)) for a in np.linspace(0, math.pi, 7)]
    prism(m, blade, -3.4, -2.3, BLUED)

    # ---------------- receiver, bolt, bolt handle, trigger guard, magazine (positions from the photo)
    lathe(m, [(-70.55, 0.3), (-70.42, 0.58), (-70.1, 0.62), (-69.92, 0.52), (-69.8, 0.6), (-67.65, 0.62), (-67.65, 0.84),
              (-67.1, 0.84)], BLUED, seg=24)                                                                      # cocking piece, collar
    lathe(m, [(-67.1, 1.22), (-63.5, 1.22)], BLUED, seg=28)                                                      # receiver bridge
    loft(m, [(x, 0.0, -0.52, 1.3, 0.83, 3.0) for x in (-63.5, -55.0)], BLUED, seg=28)                             # receiver walls (open top)
    lathe(m, [(-67.1, 0.9), (-55.0, 0.9)], BRIGHT, seg=24)                                                       # bolt body, in the white
    lathe(m, [(-55.0, 1.42), (-51.0, 1.42)], BLUED, seg=28)                                                      # receiver ring
    tube_path(m, [(-62.45, 0.75, 0.05), (-62.4, 1.6, -0.9), (-62.33, 2.4, -2.0), (-62.3, 2.95, -2.8)], 0.31, BRIGHT)   # handle, angled down
    sphere(m, (-62.3, 3.05, -3.35), 0.85, KNOB)
    lathe(m, [(-70.55, 0.32), (-70.0, 0.34)], BLUED, z=-0.75, seg=12)                                            # tang screw boss
    guard = [(-70.75, 0, -6.0), (-70.6, 0, -7.8), (-70.2, 0, -8.8), (-69.4, 0, -9.35), (-68.0, 0, -9.45), (-66.0, 0, -9.45),
             (-64.9, 0, -9.3), (-64.3, 0, -8.8), (-64.0, 0, -7.8), (-63.9, 0, -6.3)]
    tube_path(m, guard, 0.27, BLUED)
    tube_path(m, [(-67.45, 0, -5.8), (-67.2, 0, -6.9), (-66.95, 0, -7.8), (-66.65, 0, -8.45)], 0.2, BLUED)          # trigger
    mag = [(-63.8, -8.5), (-59.0, -8.5), (-58.0, -8.3), (-56.0, -7.8), (-54.0, -7.2), (-53.2, -6.75)]
    loft(m, [(x, 0.0, (-5.8 + b) / 2, 1.28, (-5.8 - b) / 2, 4.0) for x, b in mag], BLUED, seg=20)               # magazine box

    # ---------------- the scope on its left-side mount (3/4-in tube, Ordnance Optics 4x18): measured profile
    SY, SZ = -2.0, 3.87                    # axis 3.87 cm over the bore (photo); 2 cm to the left (est.)
    X_EYE, X_OBJ = -74.05, -46.75          # 27.3 cm long (photo)
    lathe(m, [(X_EYE, 1.12), (-73.9, 1.22), (-72.3, 1.22), (-72.0, 1.08), (-69.0, 1.08), (-68.95, 1.12), (-68.0, 1.12),
              (-67.95, 0.95), (-50.6, 0.95), (-49.6, 1.2), (X_OBJ, 1.2)], SCOPE_BLACK, y=SY, z=SZ, seg=28)
    # turrets turned 90 deg on C2766: elevation up (photo: top at 5.6), windage to the left
    for d in ((0, 0, 1), (0, -1, 0)):
        d = np.array(d, float)
        c0 = np.array([-58.1, SY, SZ]) + d * 0.9
        u = np.cross(d, [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(d, u)
        rings = [[c0 + d * h + 0.82 * (math.cos(t) * u + math.sin(t) * w) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)] for h in (0.0, 0.83)]
        v, n, t = grid_mesh(rings); m.add(v, n, t, SCOPE_BLACK)
        cap(m, rings[1], c0 + d * 0.83, SCOPE_BLACK, d)
    # two clamp rings (photo: -63.5..-61.6 and -56.0..-54.2, tops 5.65) on a rail along the left-side mount
    for r0, r1 in ((-63.5, -61.6), (-56.0, -54.2)):
        lathe(m, [(r0, 1.2), (r1, 1.2)], BLUED, y=SY, z=SZ, seg=28)
        prism(m, [(SY - 0.8, SZ + 0.9), (SY + 0.8, SZ + 0.9), (SY + 0.8, 5.65), (SY - 0.8, 5.65)], r0, r1, BLUED)     # clamp caps
    prism(m, [(SY - 0.9, 1.5), (SY + 0.9, 1.5), (SY + 0.9, 2.85), (SY - 0.9, 2.85)], -63.5, -54.2, BLUED)          # rail
    prism(m, [(-1.75, -1.0), (-1.3, -1.0), (-1.3, 1.6), (-1.75, 1.6)], -64.0, -54.0, BLUED)                     # side plate
    for sx in (-61.0, -57.0):
        sphere(m, (sx, -1.82, 0.3), 0.3, KNOB, seg=10)                                                           # its screws

    # ---------------- sling (leather) on the left: rear-band swivel to the butt swivel, hanging loose
    p0 = np.array([-28.1, -2.0, -2.6]); p1 = np.array([-82.0, -2.0, -9.4])
    pts = []
    for k in range(25):
        t = k / 24.0
        q = p0 + (p1 - p0) * t
        q[2] -= 2.2 * 4 * t * (1 - t)          # sag
        pts.append(q)
    rings = []
    for k, q in enumerate(pts):
        d = pts[min(k + 1, 24)] - pts[max(k - 1, 0)]; d /= np.linalg.norm(d)
        side = np.cross(d, [0, 1, 0]); side /= np.linalg.norm(side)
        out = np.array([0, -1.0, 0])
        rings.append([q + side * 1.1 + out * 0.15, q - side * 1.1 + out * 0.15, q - side * 1.1 - out * 0.15, q + side * 1.1 - out * 0.15])
    v, n, t = grid_mesh(rings)
    m.add(v, n, t, LEATHER)
    tube_path(m, [(-28.6, -1.8, -2.3), (-28.1, -2.35, -2.9), (-27.6, -1.8, -2.3)], 0.12, BLUED)                     # band swivel
    tube_path(m, [(-82.6, -1.8, -9.0), (-82.0, -2.35, -9.6), (-81.4, -1.8, -9.0)], 0.12, BLUED)                     # butt swivel

    # key points for the game (rifle frame, cm)
    rear_notch = np.array([(REAR_X0 + REAR_X1) / 2, 0.0, 1.7])
    front_tip = np.array([-2.85, 0.0, 1.65])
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
    # measured in photo centimetres: stretch along the bore to the documented 40.2 in
    m.v = [(x * FX, y, z) for x, y, z in m.v]
    for k_ in ("rear_notch", "front_tip", "eye_iron", "eye_scope", "scope_camera"):
        keys[k_][0] = round(keys[k_][0] * FX, 3)
    keys["scope_objective_x"] = round(X_OBJ * FX, 3); keys["scope_eyepiece_x"] = round(X_EYE * FX, 3)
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
            "overall_length_in": 40.2, "stock_length_in": 34.8,
            "keys": keys,
            "sources": ["National Archives photograph of CE 139 / FBI C14 (NAID 305134): side profile, part positions, colours",
                        "Warren Report ch. 4 (40.2 in overall, 34.8 in stock)", "HSCA vol. 1 firearms panel (sights, mount)"],
            "estimated": "widths seen from above, the scope's left offset, the bolt handle's outward angle, the sling path"}
    json.dump(meta, open(os.path.join(OUT_DIR, "carcano_c2766.json"), "w"), indent=1)
    print(f"wrote {path}: {len(v)} verts, {len(i) // 3} tris; bbox x {v[:,0].min():.1f}..{v[:,0].max():.1f} "
          f"y {v[:,1].min():.1f}..{v[:,1].max():.1f} z {v[:,2].min():.1f}..{v[:,2].max():.1f}")
    print("keys", json.dumps(keys))


if __name__ == "__main__":
    write(*build())
