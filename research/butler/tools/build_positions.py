# Build geo/positions.json for the Butler replay from:
#   - georeferenced report figures (affine fits in geo/georef/*_fit.json; marker pixels below),
#   - OSM (geo/osm.json) footprints, lidar (geo/lidar_points.npz) heights.
# Prints the distance table used in GEOMETRY.md.
# usage (from research/butler): python -I tools/build_positions.py
import json, math, os, sys
import numpy as np
from pyproj import Transformer, Geod
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from site_grid import load_osm, way_utm

GEO = 'geo'
T_UTM2LL = Transformer.from_crs('EPSG:6346', 'EPSG:6318', always_xy=True)   # NAD83(2011) UTM17N -> NAD83(2011) lat/lon
T_LL2UTM = Transformer.from_crs('EPSG:6318', 'EPSG:6346', always_xy=True)
GEOD = Geod(ellps='GRS80')
ORIGIN = (586700.0, 4523400.0, 400.0)            # suggested local origin (UTM E, N, NAVD88 z)

def fit(name):
    f = json.load(open(f'{GEO}/georef/{name}_fit.json'))
    ax, ay, (e0, n0) = f['affine_E'], f['affine_N'], f['origin']
    return lambda px, py: (ax[0] * px + ax[1] * py + ax[2] + e0, ay[0] * px + ay[1] * py + ay[2] + n0)
F7 = fit('fig7_TF-final-p49'); HS = fit('hsgac2024-p23'); F6 = fit('fig6_TF-final-p44')

pts = np.load(f'{GEO}/lidar_points.npz')
X, Y, Z, C = pts['x'], pts['y'], pts['z'], pts['classification']
from scipy.spatial import cKDTree
G = C == 2
TG = cKDTree(np.column_stack([X[G], Y[G]]))
def ground(e, n, r=2.0):
    idx = TG.query_ball_point([e, n], r)
    if len(idx) < 3: idx = TG.query([e, n], 8)[1]
    return round(float(np.median(Z[G][idx])), 2)
def roof(e, n, r=0.8):
    m = (np.hypot(X - e, Y - n) < r) & ~G
    return round(float(np.percentile(Z[m], 90)), 2) if m.any() else None
nodes, ways, rels = load_osm(f'{GEO}/osm.json')
def osm_ll(wid): return [[round(nodes[n]['lat'], 7), round(nodes[n]['lon'], 7)] for n in ways[wid]['nodes'] if n in nodes]
def ll(e, n):
    lon, lat = T_UTM2LL.transform(e, n); return round(lat, 7), round(lon, 7)
def mean(*p): return tuple(float(np.mean([q[i] for q in p])) for i in range(2))

S_TF = 'House Task Force final report (5 Dec 2024)'
S_HS = 'Senate HSGAC bipartisan report (Sept 2024)'
items = []
def add(id, name, cat, e, n, status, source, method, unc, note='', elev=None, agl=None, **kw):
    lat, lon = ll(e, n)
    g = ground(e, n)
    d = dict(id=id, name=name, category=cat, lat=lat, lon=lon, utm_e=round(e, 2), utm_n=round(n, 2),
             local_xy=[round(e - ORIGIN[0], 2), round(n - ORIGIN[1], 2)], ground_elev_m=g)
    if elev is not None: d['elev_m'] = round(elev, 2); d['height_m'] = round(elev - g, 2)
    elif agl is not None: d['height_m'] = round(agl, 2); d['elev_m'] = round(g + agl, 2)
    d.update(status=status, source=source, method=method, uncertainty_m=unc, note=note)
    d.update(kw)
    items.append(d); return d

# ---------------- Crooks ----------------
ridge_pt = np.array([586762.01, 4523527.06]); ridge_dir = np.array([0.9973, 0.0738])   # lidar gable fit, Building 6
def ridge_n(e): return float(ridge_pt[1] + (e - ridge_pt[0]) / ridge_dir[0] * ridge_dir[1])
RIDGE_Z = 411.63
mk = {'HSGAC p.23 "C" (position from which Crooks fired)': HS(648.5, 422),
      'TF Fig. 7 "Crooks at time of death" pin tip': F7(751, 255),
      'TF Fig. 7 line-of-fire origin': F7(770, 262),
      'TF Fig. 6 (Beaver ESU map) "Suspect down"': F6(990.4, 572.9)}
for k, (e, n) in mk.items():
    add('marker_crooks_' + str(len(items)), 'Crooks marker: ' + k, 'marker', e, n, 'derived',
        S_HS + ' p.23 map' if 'HSGAC' in k else S_TF + (' Fig. 7 p.49' if 'Fig. 7' in k else ' Fig. 6 p.44'),
        'marker pixel -> affine georeference of the figure (see geo/georef)', 3.0,
        f'{ridge_n(e) - n:+.1f} m from the lidar ridge line (negative = north of ridge)')
ce = float(np.mean([v[0] for v in mk.values()]))
add('crooks_firing', 'Crooks firing position, shots 1-8 (eye/muzzle at the ridge)', 'shooter', ce, ridge_n(ce) + 0.3,
    'derived', f'{S_HS} p.23 & p.29 ("eastern side of that roof"), p.57 ("roof peak closest to the stage"); {S_TF} p.45 ("low profile on the peak"), Fig. 6, Fig. 7; IRP App. B ("southernmost component ... right of center"); lidar ridge',
    'E = mean of the four map markers; N = lidar ridge line of Building 6 at that E, +0.3 m north (head and shoulders at the peak, body on the north slope)',
    {'E': 3.0, 'N': 1.0, 'z': 0.2}, 'Prone on the north (back) slope with head and shoulders at the ridge; H1 saw only "his head and the tops of his shoulders" above the peak line (HSGAC H1 interview exhibit). Roof surface at ridge 411.63 m.',
    elev=RIDGE_Z + 0.25)
add('crooks_death', 'Crooks at death (after backing off the ridge)', 'shooter', ce, ridge_n(ce) + 1.8, 'estimated',
    f'{S_TF} H. Rept. 118-873 Higgins views p.213, p.230, p.236 ("several feet back from the actual peak"; casings "several feet higher on the roof" than the body); TF Fig. 7 death pin',
    'firing position moved ~1.5 m down the 4.5 deg north slope', {'E': 3.0, 'N': 1.5, 'z': 0.2},
    'Body prone on the north slope; roof surface ~411.5 m here.', elev=RIDGE_Z - 0.08 * 1.5 + 0.2)
add('crooks_photographed', 'Crooks when photographed by a local sniper (before climbing)', 'shooter', *F7(531, 398), 'derived',
    S_TF + ' Fig. 7 p.49 ("Crooks (at time photos taken of him)")', 'figure pin tip georeferenced', 3.0, 'On the ground just south of the SW corner of Building 6.', agl=0.0)
add('crooks_first_spotted', 'Crooks first spotted (Beaver ESU map)', 'shooter', *F6(783.3, 546.7), 'derived', S_TF + ' Fig. 1 p.26 / Fig. 6 p.44 (created by Beaver ESU)',
    'figure dot georeferenced', 3.0, 'Outside the west end of the two-storey section, by the snipers\' windows.', agl=0.0)
add('crooks_last_known', 'Last known position of Crooks before the climb (Beaver ESU map)', 'shooter', *F6(800, 444.6), 'derived', S_TF + ' Fig. 6 p.44',
    'figure dot georeferenced', 3.0, 'Beaver ESU map; arrow shows him heading north into the courtyard.', agl=0.0)
add('crooks_bike_backpack', 'Bicycle and backpack (Beaver ESU map)', 'evidence', *F6(650.3, 324), 'derived', S_TF + ' Fig. 6 p.44', 'figure dot georeferenced', 4.0, '', agl=0.0)
add('crooks_ac_climb', 'A/C unit where Crooks climbed onto the roof (north end of complex)', 'shooter', *HS(594, 268), 'derived',
    f'{S_HS} p.23 map "AC", p.80 ("climbed up an air conditioning unit onto a roof on the north end"); {S_TF} p.37 ("via A/C units in an alcove", ~18:05); IRP p.ix ("air conditioner enclosure in an interior courtyard")',
    'committee marker georeferenced', 5.0, 'Climb ~18:05-18:06 (sources differ by a minute).', agl=0.0)
route = [HS(605, 255), HS(630, 253), HS(645, 270), HS(650, 300), HS(652, 350), HS(652, 405)]
add('crooks_roof_route', 'Crooks route across the roofs (committee drawing)', 'shooter', *route[0], 'derived', S_HS + ' p.23 red arrow ("likely route"), fn. 87',
    'red arrow traced and georeferenced', 5.0, 'Polyline from the A/C unit east, then south across Building 2/3 roofs onto Building 6; crossed 18:05-18:08.',
    polyline_latlon=[list(ll(*p)) for p in route])
# ---------------- local snipers in AGR ----------------
wA = mean(HS(550, 398), F7(395, 162), F6(807.5, 532.1)); wB = mean(F7(470, 162), F6(838.75, 525.8))
for id_, nm, p, src in (('local_sniper_post_A', 'Local sniper post A (west), 2nd-floor south windows', wA, 'HSGAC p.23 "LS"; TF Fig. 7 west "Butler Sniper" pin; TF Fig. 6 BCESU square'),
                        ('local_sniper_post_B', 'Local sniper post B (east), 2nd-floor south windows', wB, 'TF Fig. 7 east "Butler Sniper" pin; TF Fig. 6 "Butler Co. Sniper" triangle')):
    add(id_, nm, 'local_sniper', *p, 'derived', f'{src}; IRP p.iii ("behind second floor windows"); {S_TF} p.56; HSGAC p.26 (rifles 6-7 ft back from the windows)',
        'mean of georeferenced markers', 3.0,
        'Inside the two-storey section (OSM way 1301891124) by its south wall. Floor height not in the record: second floor estimated ~4 m above ground (roof 7.5-7.8 m), so eye ~5 m +/- 1 m. Rifles 1.8-2.1 m back from the glass. Fig. 6 labels west=Beaver, east=Butler; the IRP planning map has them the other way round.',
        agl=5.0)
# ---------------- ladders ----------------
add('ladder_main_post_incident', 'Main ladder to roof (placed by police AFTER the shooting)', 'ladder', *F6(1007, 536.25), 'derived',
    f'{S_TF} Fig. 6 p.44 ("Main Ladder to Roof after incident"); Interim report p.46 (ladder "placed by local law enforcement ... after shots were fired")',
    'figure square georeferenced', 3.0, 'At the north-east corner of Building 6 where it meets Building 3. Crooks did NOT use a ladder; his 5.5-ft ladder was left in Bethel Park (~50 mi away).', agl=0.0)
add('ladder_black_tactical', 'Black tactical ladder, medic entrance (post-incident)', 'ladder', *F6(1030, 443.3), 'derived', S_TF + ' Fig. 6 p.44',
    'figure square georeferenced', 3.0, 'East facade of Building 3/2.', agl=0.0)
# ---------------- counter-snipers ----------------
b14_rp = np.array([586770.35, 4523358.23]); b14_d = np.array([0.9384, -0.3455])
def on_ridge(rp, d, p):
    p = np.array(p); t = (p - rp) @ d; q = rp + t * d; return float(q[0]), float(q[1]), float(t)
h1m = [HS(643, 763.75), F7(745, 1510)]
h1 = on_ridge(b14_rp, b14_d, mean(*h1m))
add('cs_H1', 'USSS counter-sniper team Hercules 1 (fired the fatal shot) - south barn ridge, west end', 'counter_sniper', h1[0], h1[1], 'derived',
    f'{S_HS} p.23 "H1", p.51, p.54; HSGAC CS team-leader interview pp.109-110 ("end of the barn, closest to the stage", "crown of the roof", "tripod was on the center of the [roof], the peak"); {S_TF} Fig. 7, p.62, p.142; IRP App. B',
    'mean of two georeferenced markers projected onto the lidar ridge of barn 14', {'along_ridge': 5.0, 'across': 1.0, 'z': 0.3},
    'Barn 14 (OSM way 1301199949, tagged stable, ref 14). Ridge 413.1-413.2 m (6.2-6.3 m above ground), pitch ~13 deg. Team stood on the south slope facing north with the tripod on the peak; the shooter fired kneeling at the tripod. Bore height ~0.6 m above the ridge (estimate).',
    elev=413.15 + 0.6)
b16_rp = np.array([586792.42, 4523401.44]); b16_d = np.array([0.9377, -0.3473])
h2m = [HS(675, 677.5), F7(867.5, 1198)]
h2 = on_ridge(b16_rp, b16_d, mean(*h2m))
add('cs_H2', 'USSS counter-sniper team Hercules 2 - north barn ridge, west end', 'counter_sniper', h2[0], h2[1], 'derived',
    f'{S_HS} p.23 "H2", p.51, p.54; {S_TF} Fig. 7, p.60 (Team 2 view of the eastern roof blocked by a tree), Fig. 11 p.61; HSGAC CS team-leader interview p.109 ("inside slope of the north-most barn"); H. Rept. 118-873 p.212, 214 ("Building 16, the northernmost barn")',
    'mean of two georeferenced markers projected onto the lidar ridge of barn 16', {'along_ridge': 5.0, 'across': 1.0, 'z': 0.3},
    'Barn 16 (OSM way 1301199951, ref 16). Ridge ~413.9 m (6.9-7.1 m above ground). Worked on the south ("inside") slope; bore height ~0.6 m above the ridge (estimate).',
    elev=413.9 + 0.6)
# ---------------- local tactical / LE posts ----------------
add('esu_operator_shot9', 'Butler ESU SWAT/CAT operator when he fired shot 9', 'local_officer', *F7(716.8, 1119), 'derived',
    f'{S_TF} Fig. 7 ("Butler ESU [redacted] at time of shooting towards Crooks"), p.144 ("near the North Barn"); H. Rept. 118-873 p.214 ("roughly fifty feet in front of Building 16", "approximately 115 yards"); HSGAC p.84',
    'figure pin tip georeferenced', 4.0, 'Standing on the ground; ~17 m (56 ft) west of barn 16\'s west gable.', agl=1.5)
add('esu_operator_observing', 'Butler ESU operator when he first observed Crooks on the AGR roof', 'local_officer', *F7(870, 1082.7), 'derived',
    S_TF + ' Fig. 7 ("Butler ESU [redacted] at time of observing Crooks at AGR building")', 'figure pin tip georeferenced', 4.0, 'At the north-west corner of barn 16.', agl=1.5)
add('le_sheriff_deputy', 'Butler County sheriff deputy post (between the fences)', 'law_enforcement', *F7(230, 590), 'derived', S_TF + ' Fig. 7 p.49', 'figure pin tip georeferenced', 4.0, '', agl=0.0)
add('le_state_trooper', 'PA State Police trooper post (between the fences)', 'law_enforcement', *F7(462, 683), 'derived', S_TF + ' Fig. 7 p.49', 'figure pin tip georeferenced', 4.0, '', agl=0.0)
add('psp_car_camera', 'State trooper car whose camera captured Crooks (parked once he was known to be on the roof)', 'law_enforcement', *F7(937, 160), 'derived', S_TF + ' Fig. 7 p.49', 'figure pin tip georeferenced', 4.0, 'AGR east parking lot.', agl=1.0)
add('gate_le_agr', 'Gate used by law enforcement to access the AGR building (outer fence)', 'perimeter', *F7(778, 572), 'derived', S_TF + ' Fig. 7 p.49',
    'figure pin tip georeferenced; OSM outer fence way 1302551620 has a vertex 3.5 m away', 4.0, '', agl=0.0)
add('fence_rammed_psp', 'Inner-fence corner rammed by PSP vehicle after the shooting', 'perimeter', *F7(503, 920), 'derived', S_TF + ' Fig. 7 p.49 ("Fence that PSP rammed after shooting")',
    'figure pin tip georeferenced; coincides with the jog of OSM inner fence way 642237335', 4.0, '', agl=0.0)
# ---------------- stage, bleachers, victims ----------------
pod = F7(433, 1270)
add('podium_trump', 'Podium - Trump speaking position', 'stage', *pod, 'derived',
    f'{S_TF} Fig. 7 p.49 ("TRUMP" pin on the post-event drone photo); checked against DHS OIG-26-13 Fig. 17 p.33 (3-D model, 155 yd roof-to-Trump), IRP p.11 fn.35 (Crooks at ~3 o\'clock) and HSGAC CS interviews (H2 at 5, H1 at 7 o\'clock)',
    'figure pin tip georeferenced (drone inset registered to within ~0.5 m of the base image along the stage-side path)', 3.0,
    'Stage deck height is not in any opened source: elev_m here is the ground under the stage. Trump\'s head ~ ground + deck + ~1.8 m.',
    agl=0.0, facing_true_deg=291, facing_note='Faced WNW (~290 deg grid, ~291 deg true, +/-10): normal to the centre bleacher rows (rows run 020-200 deg grid in the TF drone photo) and to the long side of the HSGAC stage marking (bearing 019 deg); IRP: crowd "extending outward to the northwest"; USSS site diagram 12 o\'clock toward the NW. Estimated.')
s_c = [HS(587.5, 625), HS(628.75, 640), HS(605.5, 706.25), HS(562.5, 691.25)]
add('stage_area_hsgac', 'Stage area as marked by the Senate committee ("S")', 'stage', *HS(596.06, 665.6), 'derived', S_HS + ' p.23 map ("S: stage")',
    'yellow rectangle corners georeferenced', 5.0, 'Schematic marking about 22 x 35 m with its long side at 019 deg grid; covers stage plus the risers/bleachers behind it. Not a survey of the stage deck.',
    agl=0.0, polygon_latlon=[list(ll(*p)) for p in s_c])
nb = [F7(541.4, 1083.4), F7(581.4, 1174.3), F7(541.4, 1208.6), F7(508.6, 1120.6)]
add('bleacher_north', 'North ("right") bleacher - Comperatore', 'bleacher', *mean(*nb), 'estimated', S_TF + ' Fig. 7 p.49 drone-photo inset',
    'white bleacher outline in the drone inset, georeferenced (perspective photo)', 3.0,
    'About 13 x 6.5 m, long axis ~155 deg true, faces WSW toward the stage; a jumbotron trailer stood behind (east of) it.', agl=0.0,
    polygon_latlon=[list(ll(*p)) for p in nb])
cb = [F7(522.9, 1260), F7(598.6, 1282.9), F7(560, 1380), F7(487.1, 1352.9)]
add('bleacher_center', 'Centre bleacher behind the stage', 'bleacher', *mean(*cb), 'estimated', S_TF + ' Fig. 7 p.49 drone-photo inset; OIG-26-13 Fig. 17 (3-D model)',
    'white bleacher outline in the drone inset, georeferenced', 3.0, 'About 13 x 10 m; rows run ~020-200 deg grid, i.e. it faces WNW like the podium.', agl=0.0,
    polygon_latlon=[list(ll(*p)) for p in cb])
add('bleacher_south', 'South bleacher - Dutch and Copenhaver (approx. centre)', 'bleacher', *F7(425, 1425), 'estimated', S_TF + ' Fig. 7 p.49 drone-photo inset',
    'centre of the partly hidden white bleacher in the drone inset', 5.0, 'Outline mostly covered by labels in the figure; only its centre is usable.', agl=0.0)
add('victim_comperatore', 'Corey Comperatore when struck (killed)', 'victim', *F7(513, 1085), 'derived', S_TF + ' Fig. 7 p.49 ("Corey Comperatore when struck by Crooks"); p.129 (no impact in his bleacher area)',
    'figure pin tip georeferenced (pin partly hidden by lines)', 4.0, 'North end of the north bleacher; he was standing (TF p.129).', agl=None)
add('victim_surviving_1', 'Surviving victim 1 when struck', 'victim', *F7(418, 1450), 'derived', S_TF + ' Fig. 7 p.49 ("Surviving victim 1")',
    'figure pin tip georeferenced', 4.0, 'Dutch and Copenhaver were in the top row of the south bleacher (NYT via news report); the TF figure does not say which pin is which man.', agl=None)
add('victim_surviving_2', 'Surviving victim 2 when struck', 'victim', *F7(398, 1455), 'derived', S_TF + ' Fig. 7 p.49 ("Surviving victim 2")', 'figure pin tip georeferenced', 4.0, '', agl=None)
add('jumbotron_trailer_T5', 'Jumbotron screen trailer behind the north bleacher (FBI trajectory T5 hit its vinyl cover)', 'impact', *F7(610, 1128), 'estimated',
    S_TF + ' p.126 (T5/T6); Fig. 7 drone inset', 'dark trailer in the drone inset, georeferenced', 4.0, '', agl=None)
gw = way_utm(ways[771770829], nodes)[:-1].mean(0)
add('green_warehouse_T6', 'Green warehouse south of the stage (FBI trajectory T6 hit its barn door)', 'impact', float(gw[0]), float(gw[1]), 'estimated',
    S_TF + ' p.126 ("barn door of a green warehouse south of the stage and bleachers"); OSM way 771770829 (ref 12, colour=palegreen)',
    'identified as the only green building south of the stage; the Crooks-to-south-bleacher line extended passes ~8 m from it', 10.0, 'Which door was hit is not documented.', agl=0.0,
    polygon_latlon=osm_ll(771770829))
# ---------------- other site features ----------------
add('grandstand_west', 'Grandstand (west) - candidate announcer\'s-booth sniper post', 'local_sniper', *way_utm(ways[608473757], nodes)[:-1].mean(0), 'estimated',
    f'{S_TF} p.56 ("announcer\'s booth at the grandstand ... 380-yard distance"); IRP App. B map labels "Washington SWAT" here; OSM way 608473757',
    'OSM footprint centroid', 30.0, 'Centroid is 341 m (373 yd) from Crooks, closest of the two grandstands to the 380-yd figure.', agl=None,
    polygon_latlon=osm_ll(608473757))
add('grandstand_east', 'Grandstand (east, by the lake) - candidate local sniper post', 'local_sniper', *way_utm(ways[608473758], nodes)[:-1].mean(0), 'estimated',
    'IRP App. B map labels "Butler ESU" here; OSM way 608473758', 'OSM footprint centroid', 20.0, 'Centroid is 312 m (342 yd) from Crooks.', agl=None,
    polygon_latlon=osm_ll(608473758))
add('tree_blocking_H2', 'Tree just south of the AGR property that hid the eastern AGR roof from Hercules 2', 'vegetation', 586777.5, 4523487.5, 'measured',
    f'lidar (March 2020, leaf-off) crown cluster E 586770-586783 N 4523477-4523495; OSM node 12052149570; {S_TF} p.60, Fig. 11 p.61',
    'highest lidar return of the crown cluster', 1.0, 'Top 423.1 m (~16 m above ground) in 2020; in July 2024 in full leaf and 4 seasons taller/wider. The H2->Crooks line passes through this crown (lidar test); the H1->Crooks line clears it by ~2.9 m (leaf-off).',
    elev=423.11)
wt = way_utm(ways[1301352412], nodes)[:-1].mean(0)
add('water_tower', 'Water tower east of AGR', 'landmark', float(wt[0]), float(wt[1]), 'measured', 'OSM way 1301352412; lidar', 'OSM footprint centroid; top from lidar', 2.0,
    'H. Rept. 118-873 p.239 (Higgins): "25 feet of no ladder ... remaining 75 feet to the catwalk".', elev=roof(float(wt[0]), float(wt[1]), 4.0))

# ---------------- structures (OSM footprints + lidar) ----------------
R = {r['label']: r for r in json.load(open('work/roofs.json'))}
def structure(id_, name, wid, label, note, ridge=True):
    r = R[label]; P = way_utm(ways[wid], nodes)[:-1]; c = P.mean(0)
    d = add(id_, name, 'structure', float(c[0]), float(c[1]), 'measured', f'OSM way {wid}; USGS 3DEP lidar PA_WesternPA_2_2019 (flown 2020-03-08)',
            'footprint from OSM; heights from lidar points inside the footprint (gable fit)', 0.5, note, elev=r['ridge_z'], polygon_latlon=osm_ll(wid))
    d['ground_elev_m'] = round(r['ground'], 2); d['height_m'] = round(r['ridge_z'] - r['ground'], 2)
    if ridge:
        rp = np.array(r['ridge_point_utm']); b = math.radians(r['ridge_bearing_grid']); u = np.array([math.sin(b), math.cos(b)])
        t = (P - rp) @ u; a, bb = rp + t.min() * u, rp + t.max() * u
        d['ridge_latlon'] = [list(ll(*a)), list(ll(*bb))]
        d['ridge_elev_m'] = round(r['ridge_z'], 2)
        d['eave_elev_m'] = [round(r['eave_neg_z'], 2), round(r['eave_pos_z'], 2)]
        d['pitch_deg'] = [round(r['pitch_neg_deg'], 1), round(r['pitch_pos_deg'], 1)]
        d['ridge_bearing_grid_deg'] = round(r['ridge_bearing_grid'], 1)
    return d
structure('agr_building6', 'AGR "Building 6" - Crooks\' roof', 1197259287, 'AGR_Building6',
          'OSM note "Location of Trump shooter on 7/13/2024"; TF p.125 "roof of AGR Building six"; Beaver ESU numbering calls it building 1. One storey, metal, low gable: ridge runs E-W along the middle; eaves ~3.7-3.9 m, ridge ~4.85-4.9 m above ground; ~1.0 m rise over 12 m (about 4.5 deg, a 1-in-12 pitch). WaPo: roof "rising 3.5 feet toward an angled peak". [eave/pitch lists: north face, south face]')
structure('agr_two_storey', 'AGR two-storey section (local snipers inside, 2nd floor)', 1301891124, 'AGR_2storey_part',
          'Beaver ESU numbering: building 2. Roof 7.5-7.8 m above ground (lidar). [eave/pitch lists: south face, north face]')
structure('agr_building3', 'AGR "Building 3"', 1304247890, 'AGR_Building3', 'Ridge ~4.6 m above ground.')
structure('agr_building2', 'AGR "Building 2"', 1301247421, 'AGR_Building2', 'Beaver ESU numbering: building 4. Ridge ~4.6 m above ground.')
structure('barn16_north', 'Barn 16 (north barn) - Hercules 2', 1301199951, 'Barn16', 'Ridge ~7.0 m above ground (WaPo: "23-foot barn"). Ridge runs WNW-ESE. [eave/pitch lists: north face, south face]')
structure('barn15_middle', 'Barn 15 (middle barn) - no team', 1301199950, 'Barn15', 'Ridge ~5.2 m above ground; darker roof. CS team leader\'s planning photo was taken from here (HSGAC p.24).')
structure('barn14_south', 'Barn 14 (south barn) - Hercules 1', 1301199949, 'Barn14_stable', 'Ridge ~6.2-6.3 m above ground. [eave/pitch lists: north face, south face]')
for wid, id_, nm in ((1302551620, 'fence_outer', 'Outer chain-link fence (AGR side)'), (642237335, 'fence_inner', 'Inner chain-link fence (rally side)')):
    P = way_utm(ways[wid], nodes); c = P.mean(0)
    add(id_, nm, 'perimeter', float(c[0]), float(c[1]), 'measured', f'OSM way {wid} (mapped July 2024); {S_TF} p.9 ("four-feet to six-feet tall chain link"), p.48 ("double fence line"); IRP p.10',
        'OSM polyline', 1.0, 'Position is the polyline vertex mean; use polyline_latlon.', agl=0.0, polyline_latlon=osm_ll(wid))

# ---------------- distances ----------------
I = {d['id']: d for d in items}
def P3(id_, z=None):
    d = I[id_]; return np.array([d['utm_e'], d['utm_n'], z if z is not None else d.get('elev_m', d['ground_elev_m'])])
TRUMP_HEAD = I['podium_trump']['ground_elev_m'] + 1.2 + 1.8      # deck 1.2 m is an assumption, see GEOMETRY.md
pairs = [('crooks_firing', 'podium_trump', TRUMP_HEAD, 'OIG 155 yd (3-D model); TF/Higgins ~150 yd; NBC ~148 yd; IRP <150 yd; HSGAC <200 yd'),
         ('cs_H1', 'crooks_death', None, 'H1 rangefinder "approximately 200 yards"; Higgins 195 yd ("200 yds" graphic); WaPo ~550 ft'),
         ('cs_H2', 'crooks_firing', None, 'WaPo ~400 ft ("23-foot barn")'),
         ('esu_operator_shot9', 'crooks_firing', None, 'Higgins ~115 yd ("114 yds" graphic); TF Aug 12 addendum ~100 yd to the building'),
         ('local_sniper_post_A', 'crooks_firing', None, '-'),
         ('local_sniper_post_B', 'crooks_firing', None, '-'),
         ('local_sniper_post_A', 'podium_trump', TRUMP_HEAD, '-'),
         ('grandstand_west', 'crooks_firing', None, 'TF p.56: 380 yd from the announcer\'s booth'),
         ('grandstand_east', 'crooks_firing', None, 'TF p.56: 380 yd'),
         ('cs_H1', 'podium_trump', TRUMP_HEAD, 'H1 at the "seven o\'clock"'),
         ('cs_H2', 'podium_trump', TRUMP_HEAD, 'H2 at the "five o\'clock"'),
         ('crooks_firing', 'victim_comperatore', None, '-'),
         ('crooks_firing', 'victim_surviving_1', None, '-'),
         ('crooks_firing', 'esu_operator_shot9', None, '-')]
dist = []
print('| From | To | Horizontal (m) | yd | 3-D (m) | True azimuth from->to | Record says |')
print('|---|---|---|---|---|---|---|')
for a, b, zb, rec in pairs:
    A = P3(a); B = P3(b, zb)
    lat1, lon1 = I[a]['lat'], I[a]['lon']; lat2, lon2 = I[b]['lat'], I[b]['lon']
    az, _, s = GEOD.inv(lon1, lat1, lon2, lat2)
    h = float(np.hypot(*(B[:2] - A[:2]))); s3 = float(np.linalg.norm(B - A))
    dist.append(dict(from_id=a, to_id=b, horizontal_m=round(s, 1), grid_m=round(h, 1), slant_m=round(s3, 1), yards=round(s / 0.9144, 1), azimuth_true_deg=round(az % 360, 1), record=rec))
    print(f"| {a} | {b} | {s:.1f} | {s/0.9144:.0f} | {s3:.1f} | {az % 360:.1f} | {rec} |")
# nearest building-6 corner to the podium
P6 = way_utm(ways[1197259287], nodes)[:-1]
dd = np.hypot(P6[:, 0] - I['podium_trump']['utm_e'], P6[:, 1] - I['podium_trump']['utm_n'])
k = int(np.argmin(dd)); print(f"\nnearest Building 6 corner to podium: {dd[k]:.1f} m ({dd[k]/0.9144:.0f} yd) at {ll(*P6[k])}")
dist.append(dict(from_id='agr_building6 (nearest corner, SW)', to_id='podium_trump', horizontal_m=round(float(dd[k]), 1), yards=round(float(dd[k]) / 0.9144, 1),
                 record='IRP p.10: portions of the AGR complex "within approximately 130 yards of the protectee"; Maher (JAES 2025) ~130 m'))
# clock bearings relative to Trump's facing
face_grid = 290.0
print('\nclock positions from the podium (facing 290 grid):')
for id_ in ('crooks_firing', 'cs_H2', 'cs_H1', 'local_sniper_post_A', 'victim_comperatore', 'victim_surviving_1'):
    d = I[id_]; v = np.array([d['utm_e'] - I['podium_trump']['utm_e'], d['utm_n'] - I['podium_trump']['utm_n']])
    brg = math.degrees(math.atan2(v[0], v[1])) % 360; rel = (brg - face_grid) % 360
    print(f"  {id_:22s} grid bearing {brg:6.1f}  relative {rel:6.1f} deg  = {rel/30:4.1f} o'clock")

out = dict(case='butler-2024-07-13', built='2026-12-17',
           frame=dict(horizontal='lat/lon: NAD83(2011) geographic (EPSG:6318). utm_e/utm_n: NAD83(2011) / UTM zone 17N (EPSG:6346), metres - the frame of the USGS lidar. OSM and the lidar agree to ~0.5 m here. True WGS84 (G2139) differs from NAD83(2011) by about 1-1.5 m; ignore unless mixing with GNSS/ITRF data.',
                      vertical='elev_m / ground_elev_m: NAVD88 orthometric height, metres (GEOID12B), as in the lidar. height_m = elev_m - ground_elev_m.',
                      local_xy=f'local_xy = (utm_e - {ORIGIN[0]:.0f}, utm_n - {ORIGIN[1]:.0f}) metres, x = grid east, y = grid north; grid north is 0.67 deg east of true north here (true azimuth = grid azimuth + 0.67 deg).',
                      scale='UTM point scale here 0.99969 (+ elevation factor 1.00006): grid distances are ~0.025% shorter than ground distances (4 cm per 150 m) - negligible.'),
           status_legend={'documented': 'stated in an official record', 'reported': 'news reporting only', 'measured': 'measured from lidar/OSM data',
                          'derived': 'computed from documented material (e.g. a marker in an official figure, georeferenced)', 'estimated': 'my inference; reasoning in the note'},
           items=items, distances=dist)
json.dump(out, open(f'{GEO}/positions.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('\nwrote', len(items), 'items')
