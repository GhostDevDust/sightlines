# Dealey Plaza, 22 November 1963: data sheet

Every number used by the JFK case, where it comes from, and how sure it is.
**Documented**: taken from the official record. **Measured**: taken from survey data (USGS lidar, the FBI
survey). **Derived**: computed from documented or measured values. **Estimated**: a reasoned guess, kept
consistent with everything documented. The builder is `Tools/build_case_jfk.py`; it writes
`Content/Data/JFK/case.json`.

## How the scene was put together

1. The FBI's 1964 survey table (Commission Exhibit 884) gives, for 15 Zapruder frames, the station along Elm Street,
   the elevation of the stand-in's back-wound point "K", and the line-of-sight distance and angle from K to the
   rifle muzzle in the window.
2. Today's street layout (OpenStreetMap) and terrain (USGS 3DEP lidar, 2018) were fitted to that table with the
   muzzle pinned at the 6th-floor southeast corner window. Fit error: **0.15 ft RMS** across 14 frames.
3. Independent checks the fit was not tuned to:
   - the K point at Z313 lands **0.2 m from the "X"** painted on Elm Street;
   - K sits a steady **3.5-3.7 ft above today's road surface** (mean 3.55) at every frame (the height of a seated
     stand-in's upper back);
   - the road falls **3.19 deg** from Z161 to Z313 (Warren Report: 3 deg 9 min);
   - Elm at the underpass is **25.4 ft below Houston St** (NPS: about 24 ft).
4. In the game, the President's back point rides the surveyed K points. At startup the game logs its own
   muzzle-to-President distances against the FBI's: **0.94 ft RMS** over the 14 frames. Example: Z313, FBI 265.3 ft
   at 15 deg 21 min; game 265.9 ft at 15.28 deg.

## Values

| What | Value | Status | Source |
|---|---|---|---|
| Zapruder camera speed | 18.3 frames/s (HSCA: 18.0-18.5) | Documented | Warren Report ch. 3; HSCA vol. 6 |
| Minimum time between shots (bolt + aim) | 2.3 s | Documented | Warren Report ch. 3 |
| Muzzle elevation | 491.83 ft (spread 0.15 ft across the 14 rows) | Derived | CE 884 |
| Muzzle above the Elm-side sidewalk at the SE corner | 61.9 ft | Derived | CE 884 + lidar |
| Sniper's window position | east window of the easternmost bay, south face, 6th floor; centre 4.7 ft (1.44 m) west of the SE corner | Derived | NPS nomination (7 bays per face) + window width |
| Depository footprint | about 97-99 ft square | Measured | OSM footprint; NPS: "about 100 feet square" |
| Depository roof deck / parapet | 518.4 ft / 521.4 ft ASL: about 89 ft / 92 ft above the SE sidewalk (429.8 ft) | Measured | USGS 3DEP lidar (5,100 roof points) |
| Floors | 7 stories; 6th floor 489.3 ft, 7th 500.9 ft; others interpolated | Estimated (from the muzzle) | NPS nomination; CE 884 |
| Window bottom above floor | 25 in (18 in above today's floor, which has a 7-in cement topping added in 1985-88) | Derived | NPS nomination |
| Window size | 37 in wide sash (surviving TSBD window: 37 x 40.75 in), double-hung | Documented | Sixth Floor Museum collection |
| Lower sash opening / wall thickness | 16 in / 13 in | Estimated | photographs; typical masonry |
| Window above the opening | glass in both sashes: see-through from inside, only the sash frames are solid | Documented (double-hung sash window) | Sixth Floor Museum collection |
| Shooter's eye and rifle in the replay | eye 3 cm behind the inner face of the wall, on the line of sight that crosses the window at the CE 884 point, about 24 cm (60% of the opening) above the sill; the barrel pokes out of the window by roughly 1 to 1.5 ft depending on the angle. Distances, angles and shot paths still use the CE 884 muzzle point | Estimated (a press photographer, Malcolm Couch, saw about a foot of the rifle drawn back into the window) | Warren Report ch. 3 |
| Station C (Houston St west curb line) | station 2+34.5 | Derived | WR: head shot 230.8 ft from C at station 4+65.3 |
| Head shot | Z313, 230.8 ft from C, 265.3 ft from the muzzle, 15 deg 21 min down | Documented | Warren Report ch. 3; CE 884 |
| Neck shot window (Warren Commission) | Z210-Z225, 138.9-153.8 ft from C, 176.9-190.8 ft from the muzzle | Documented | Warren Report ch. 3 |
| Elm Street grade | 3 deg 9 min | Documented; lidar agrees (3.19 deg) | Warren Report ch. 3 |
| Street widths / sidewalks | Elm, Main, Commerce 40 ft; 10-ft sidewalks on N Elm, W Houston, S Commerce | Documented | NPS nomination |
| Limousine speed | 12.1 mph at Z161, 11.3 at Z237, 10.6 at Z313 (average 11.3) | Derived (quadratic fit to CE 884 stations, residuals within 2.3 ft) | WR: average 11.2 mph |
| Motion before Z133 / after Z313 | ~11 mph on Houston, ~6.5 mph through the Elm turn; ~8-9 mph after Z313, then accelerating | Estimated | films; WR ch. 2 |
| Oak tree | blocks the window's view of the President from Z166 to Z209, one-frame opening at Z186, clear at Z161 and from Z210 | Documented pattern; canopy shape estimated to reproduce it exactly | WR ch. 3; CE 884-893 |
| Stemmons Freeway sign | hides the President from Zapruder about Z207-Z225 | Documented pattern; size/position estimated to reproduce it | WR ch. 3 |
| Zapruder | pedestal top 12 ft above the Z312 street point, camera ~5 ft higher, ~70 ft from the President | Documented; position derived with lidar ground | HSCA vol. 6 |
| Howard Brennan | retaining wall, ~107 ft from the entrance, ~120 ft from the window | Documented; spot derived | Warren Report ch. 3 |
| Lee Bowers' tower | 14 ft above the tracks, ~50 yd NW of the Depository | Documented; spot estimated | Warren Report ch. 3 |
| Triple underpass | deck ~424 ft (lidar), top handrail 428.45 ft | Measured / derived | lidar; CE 884 handrail columns |
| Limousine SS-100-X | 1961 Lincoln Continental, 255 in long, 78.6 in wide, 156 in wheelbase (stretched 3.5 ft) | Documented | The Henry Ford; published specifications |
| Seating | President 0.6 m right of the car's centreline; Gov. Connally 0.8 m ahead, 15 cm inboard, 8 cm lower | Estimated (positions match the HSCA/WR single-bullet alignment) | photographs; HSCA |
| Rifle | Mannlicher-Carcano 6.5 mm, serial C2766 | Documented | Warren Report ch. 4 |
| Scope | 4x Ordnance Optics (Hollywood, CA; made in Japan), crosshair reticle, on split rings on a mount drilled into the left side of the receiver; sold with the rifle by Klein's ($19.95 with scope, $12.78 without) and on it when found | Documented | Frazier testimony, WC vol. 3; Warren Report ch. 4; HSCA vol. 1 |
| Iron sights | fixed V-notch rear sight in front of the chamber, fixed front blade, not adjustable; usable under the scope, which sits high enough to see beneath | Documented | HSCA vol. 1, firearms panel |
| Which sight was used | not documented. The Commission's experts assumed the scope; the HSCA panel's Monty Lutz said the iron sights could be as accurate under 100 yards and easier for rapid fire | Documented (opinions) | Warren Report ch. 4; HSCA vol. 1 |
| Rifle model | Side profile and every part position measured from the National Archives photograph of the rifle (CE 139 / FBI C14, NAID 305134), straightened onto the bore and scaled to the documented 40.2 in: butt 10.5 cm deep at the plate, comb, wrist, trigger guard, magazine, cocking piece (rear end 70.5 cm from the muzzle), bolt handle angled down with its knob 3.4 cm under the bore, scope 27.3 cm long with its axis 3.9 cm over the bore, rings at 62.5 and 55 cm, rear sight 45.7 cm, rear band 28 cm, nose cap 18-13 cm, bayonet bar, front sight 2.9 cm (blade 1.65 cm over the bore). Widths (not visible from the side), the scope's left offset (2 cm) and the sling path are estimated | Measured (photo) / estimated | `Tools/photo_rectify.py`, `Tools/model_carcano.py`; comparison image `research/rifle_fit/compare_side.png` |
| Iron sight geometry in the view | eye on the comb ~35 cm behind the rear notch; notch 2.9 cm and blade tip 2.8 cm over the bore; front blade 2 mm wide ~80 cm from the eye (0.14 deg); shown life-size (48 deg across a typical monitor) with a 3-mm-pupil depth of field | Estimated | |
| Scope field of view | 18 ft at 100 yd (3.44 deg true field) | Documented | HSCA vol. 1, firearms panel |
| Muzzle velocity | 2,165 ft/s average (FBI, 6 shots) | Documented | Frazier testimony |
| Velocity downrange | 1,904 ft/s at 180 ft; 1,858 ft/s at 70 yd | Documented | Warren Report ch. 3 |
| Velocity through soft tissue | 1,904 -> 1,772-1,798 ft/s through neck-like tissue | Documented | Warren Report ch. 3 |
| Test firings | FBI (Frazier): 3 shots in 4.6-6.2 s; Army master riflemen: 4.6-8.25 s at 175/240/265 ft | Documented | Frazier testimony; WR ch. 4 |
| Sun | elevation 37.0 deg, azimuth 184.9 deg at 12:30 CST | Derived (NOAA solar algorithm) | |
| Clock | about 12:30 pm CST; the exact second of the shots was not recorded | Documented (to the minute) | Warren Report; police logs |
| Bystanders, vehicle gaps, motorcycle positions | approximate | Estimated | photos, films, published maps |

## What the geometry says about difficulty

From the muzzle (computed from the surveyed positions):

| Frame | Range | Angle below horizontal | How fast the President moves across the view |
|---|---|---|---|
| Z161 | 137.5 ft | 27.1 deg | last clear view before the oak |
| Z185 | 154.9 ft | 24.3 deg | hidden by the oak (fastest apparent motion, 3-4 deg/s) |
| Z210 | 176.9 ft | 21.6 deg | clear again |
| Z225 | 190.9 ft | 20.2 deg | about 1.7 deg/s |
| Z255 | 217.8 ft | 18.0 deg | about 1.4 deg/s |
| Z313 | 265.4 ft | 15.3 deg | about 0.9 deg/s |

- From Z210 to Z313 the President moves only **6.9 deg across the view in 5.6 s**: about two widths of the scope's
  3.44 deg field. The car is moving almost straight away from the window and downhill, which is what the Marine
  instructor meant by "an almost stationary target".
- Through the 4x scope, the upper back at Z210 looks as big as it would to the naked eye from 13.5 m away. The
  head at Z313 looks as big as it would from 20 m. It fills 3% of the scope's field.
- Over the iron sights there is no magnification: the head at Z313 subtends about 0.11 deg, narrower than the front
  blade (about 0.15 deg), so the blade covers it.
- The clear windows from the 6th floor were Z133 to Z166 (1.8 s), the single frame Z186, and Z210 onward.
- Time constraint (Warren Commission): 4.8-5.6 s for all three shots if the second shot missed, or at least 7.1-7.9 s
  if the first or third missed. The minimum is 2.3 s per shot.

## The two official shot reconstructions shown in the replay

| | Shots (frames are when the bullet arrives) | Source |
|---|---|---|
| Warren Commission (1964) | three shots from the window in 4.8 to 7.9+ s: one missed (which one not determined); one through the President's neck, probably also hitting Gov. Connally, between Z210 and Z225 (drawn at Z217.5); head at Z313 | Warren Report ch. 3 |
| House Select Committee (1979) | four shots from the police radio recording: Z157-161 (missed), Z188-191 (back/neck, then Connally), Z295-296 from behind the knoll fence (missed), Z312 (head) | HSCA vol. 6, table II |

The acoustic basis of the House Committee's fourth shot was rejected by a National Academy of Sciences panel in 1982.
The Warren Commission's neck shot and both head shots have a clear line from the window. The House Committee's
Z188-191 shot is fired while the oak blocks the window's view; its path goes through the leaves.

### Each bullet's path (the red lines)

Each bullet is drawn through its documented wounds and marks in order, resolved at the moment it reached the car and
then left fixed in the world while the motorcade moves on. Solid = the investigation's finding; dashed = possible.

| Bullet | Path | Status | Source |
|---|---|---|---|
| Single bullet (WC: Z210-225, drawn at Z217.5; HSCA: Z188-191) | upper back (entry) > throat (exit) > Gov. Connally's back by the right armpit > shatters the 5th rib, exits below the right nipple > right wrist, in on the back about 2 in above the joint, out the palm side > left thigh, about 5-6 in above the knee. Found on a stretcher at Parkland; 158.6 grains | Documented sequence. Points are placed on the stand-ins (estimated). The wrist sits on the line from his chest wound to his thigh, as the Commission described (his right hand was on his left thigh) | Warren Report ch. 3; HSCA vol. 1 / vol. 6 |
| Head shot (WC Z313, HSCA Z312) | back of the head (entry) > upper right of the skull (exit), then: a fragment to the inside of the windshield (lead residue, cracks in the outer layer); a dent in the chrome strip over the windshield, left of the rear-view mirror support; the 44.6-grain nose fragment on the seat beside the driver; the 21.0-grain base fragment along the right side of the front seat; three small lead particles on the rug under Mrs. Connally's (left) jump seat | Finds documented. The Report says either large fragment could have made either mark and that the chrome dent may have been there before, so the dent and which fragment went where are dashed. Positions in the car estimated from the descriptions (crack position relative to the mirror not given) | Warren Report ch. 3, pp. 76-77 |
| Missed shot (WC; which of the three not determined) | to the south curb of Main St near the triple underpass, 23 ft 4 in east of it: a smear of lead with no copper, so not an intact jacketed bullet; a chip from the curb cut James Tague's cheek | Mark documented; which shot made it, or whether a head-shot fragment did, not determined, so dashed. Drawn from Z313, when all three shots had been fired. The spot along the curb is from the 23 ft 4 in; across the street and Tague's standing spot are estimated. Window to curb in the game: 520.9 ft | Warren Report ch. 3, "The shot that missed" |
| HSCA shot 1 (Z157-161) and shot 3 (Z295-296, knoll) | dashed toward the President: direction only. Both missed; no impact point was identified | Documented as misses; direction only | HSCA vol. 6, table II |

The wrist wound in the path is Gov. Connally's right wrist. The driver, SA William Greer, was not hit.

## Sources

- Warren Commission Report, ch. 3 and ch. 4: https://www.archives.gov/research/jfk/warren-commission-report/chapter-3.html,
  https://www.archives.gov/research/jfk/warren-commission-report/chapter-4.html
- Commission Exhibit 884 (FBI survey table): https://www.aarclibrary.org/publib/jfk/wc/wcvols/wh17/pdf/WH17_CE_884.pdf
- Robert Frazier testimony (WC vol. 3): https://www.aarclibrary.org/publib/jfk/wc/wcvols/wh3/pdf/WH3_Frazier.pdf
- HSCA vol. 6, photographic evidence (shots, trajectories, Zapruder's pedestal):
  https://www.aarclibrary.org/publib/jfk/hsca/reportvols/vol6/pdf/HSCA_Vol6_2_Shots.pdf
- HSCA vol. 1, firearms panel (scope field of view):
  https://history-matters.com/archive/jfk/hsca/reportvols/vol1/pdf/HSCA_Vol1_0908_6_Firearms.pdf
- National Park Service, Dealey Plaza Historic District NHL nomination (1993):
  https://npgallery.nps.gov/NRHP/GetAsset/NHLS/93001607_text
- USGS 3DEP lidar TX_Pecos_Dallas_B3_2018: https://s3-us-west-2.amazonaws.com/usgs-lidar-public/TX_Pecos_Dallas_B3_2018/ept.json
  and the USGS Elevation Point Query Service: https://epqs.nationalmap.gov/
- Street and footprint geometry: OpenStreetMap contributors (ODbL), https://www.openstreetmap.org/copyright
- SS-100-X: The Henry Ford, https://www.thehenryford.org/collections/explore/popular-research-topics/kennedy-presidential-limousine
- Surviving Depository window (37 x 40.75 in): The Sixth Floor Museum, https://jfk.org/?p=40936

The raw downloads and the scripts that read them are in `research/`.
