# Butler Farm Show, 13 July 2024: data sheet

Every number used by the Butler case, where it comes from, and how sure it is.
**Documented**: stated in an official record. **Measured**: read from survey data (USGS lidar, OpenStreetMap).
**Derived**: computed from documented material (for example a marker in a report's figure, placed on the map).
**Estimated**: a reasoned guess, kept consistent with everything documented, and marked `est` in the case file so
the replay can say so. The builder is `Tools/build_case_butler.py`; it writes `Content/Data/Butler/case.json`.
The full timed record (88 events, each with its source and page) is `research/butler/TIMELINE.md`.

Only official records are used: the House Task Force's final report, the Senate committee's two reports, the DHS
Independent Review Panel, the DHS Inspector General, the GAO, Secret Service testimony, and FBI statements and
evidence photos. News reporting is not used for any value.

## How the scene was put together

1. **Ground and roofs** come from USGS 3DEP lidar (project PA_WesternPA_2019, flown 8 March 2020; NAD83(2011) / UTM
   17N, NAVD88 heights). The ground is the lidar's bare-earth points on a 1 m grid. Roofs are fitted to the returns
   inside each OpenStreetMap footprint: a two-plane gable where the fit is good, otherwise a flat roof at the
   median height.
2. **Footprints, fences and roads** are OpenStreetMap (ODbL). OpenStreetMap and the lidar agree to about 0.5 m here.
3. **The AGR complex** is mapped in OpenStreetMap as one outline with some of its buildings detailed. The detailed
   ones (Buildings 2, 3, 6, 9 and the two-storey section) get fitted gables. The rest, the north end where Crooks
   climbed up, is built straight from the lidar as 114 flat blocks, each within about half a metre of the returns.
4. **Positions of people** are not in any table. They are markers drawn on aerial photos in the reports. Three of
   those figures were georeferenced (fitted to the map with ground control points: `research/butler/geo/georef`), and
   each marker's pixel was converted to a map position (`research/butler/geo/positions.json`). That gives positions
   good to about 3 to 5 m, which is what the uncertainty column below says.
5. **Times** come from the radio logs quoted in the reports (to the second), and for the ten shots from Rep. Clay
   Higgins' audio study printed in the Task Force report, which is the only per-shot record.
6. **Trees** are the lidar returns more than 3 m above the ground outside buildings, drawn as leaf spheres on a 3 m
   grid (447 trees, about 10,200 spheres). They block sight lines in the replay.

Coordinates in the case file are Unreal centimetres: X grid east, Y grid south, Z up, zero at UTM 586700 E,
4523400 N, 400 m NAVD88. Grid north is 0.67 degrees east of true north.

## Checks against the record

The game logs these at load, from its own scene.

| Distance | Record | Replay |
|---|---|---|
| Crooks' muzzle to Trump's head | 155 yd (DHS OIG 3-D model, OIG-26-13 p. 33); about 150 yd (Task Force p. 76; Higgins) | 153.1 yd (140.0 m), 0.55 degrees downward |
| Hercules 1 counter-sniper to Crooks | 195 yd (Higgins p. 218); "approximately 200 yards" (Senate 2025 p. 21) | 185 yd (169.5 m) |
| Local officer to Crooks | about 115 yd, from marks he drew on a map (Higgins p. 214) | 123 yd (112.7 m) |
| Podium to the nearest part of AGR | "within approximately 130 yards" (Independent Review Panel p. 10) | 131 yd (119.6 m) |

Sight lines the record describes, tested against the modelled roofs and trees:

| Line | Record | Replay |
|---|---|---|
| Crooks to Trump at the podium | he fired over a five-inch rise in the roof (Secret Service reenactment, Senate hearing p. 15) | clear |
| Hercules 1 (south barn) to Crooks | saw the top of his head and shoulders low on the peak (Task Force pp. 48-49) | clear |
| Hercules 2 (north barn) to Crooks | a tree south of the AGR lot hid almost all of the east end of the roof (Task Force pp. 67-69; Senate 2024 p. 51) | blocked by that tree |

The two that differ most (Hercules 1 by 10 yd, the local officer by 8 yd) are inside the uncertainty of the
markers they rest on. The record's own figures for them are approximate ("approximately 200 yards", "about 115").

## Values

### Time

| Value | Status | Source |
|---|---|---|
| First shot 18:11:32 EDT | documented | Task Force App. V p. 201. The radio logs support 18:11:30 to 18:11:33; the Senate's "approximately 6:11:25" is the start of a radio window, not the shot |
| Shots 1-8 at 0, 0.85, 1.55, 4.34, 4.60, 4.78, 4.96, 5.12 s | documented (one member's study) | Higgins, Task Force pp. 212-219. Not adopted by the Task Force; the agency accounts agree on three, then five |
| Shot 9 (local officer) at 5.89 s | documented (same study) | same |
| Shot 10 (counter-sniper) at 15.5 s | documented | Secret Service (Rowe p. 6), Task Force App. V. Higgins: 15.94 s |
| Clock of anything else | documented to the second where it is a radio call, otherwise to the minute or "about" | `research/butler/TIMELINE.md` |
| Sun 27.7 degrees up at azimuth 275.5 at the first shot | derived | NOAA solar position for the place and time |

No source cross-calibrates the clocks (radio logs, cameras, phones). Shot spacing is good to about 0.01 s; the
clock itself to about 2 s.

### Crooks

| Value | Status | Source |
|---|---|---|
| Firing position: prone at the peak of AGR Building 6, head and shoulders at the ridge, body on the north slope | documented | Task Force pp. 44, 48, 143; Senate 2024 p. 57 |
| Its east-west place on the ridge | derived, +/-3 m | mean of four markers: Senate 2024 p. 23 "C", Task Force fig. 7 (two), Beaver County map "suspect down" |
| Ridge of Building 6: 411.63 m NAVD88, 4.88 m above the ground, slopes 5.5 and 4.5 degrees | measured | lidar gable fit, rms 4 cm |
| Eye 27 cm above the roof | estimated | a prone shooter behind a rifle |
| Rifle: DPMS A-15, enclosed red-dot sight marked AEMS, flip-up iron sights, 36.4 in overall | documented / measured | FBI lab photo (inch ruler in frame); Task Force pp. 132, 143 |
| Which sight he used | not documented | the replay offers both |
| Muzzle velocity 3,000 ft/s | estimated | 55 gr FMJ; the barrel length is not published |
| 17:10 seen walking past the AGR buildings | documented; position +/-3 m | Senate 2024 (first confirmed sighting); Beaver County map "first spotted" |
| 17:14 photographed sitting on a low concrete wall | documented; position +/-3 m | Task Force pp. 28-29, fig. 8 pin; Senate 2024 p. 75 |
| 17:25-17:32 with a rangefinder beside the building | documented; exact spot not | Task Force pp. 30-31; Senate 2024 p. 75 |
| 17:38 to about 17:56 whereabouts unknown | not documented | he is not shown |
| 18:00 going in between the AGR buildings | documented; position +/-3 m | GAO p. 12; Beaver County map "last known position" |
| About 18:05 up onto the roof by air-conditioning units and a pipe; no ladder | documented; place +/-5 m | FBI 28 Aug and 29 July 2024; Task Force p. 40 and fig. 5 |
| Route south across the roofs | derived, +/-5 m | the committee's drawn arrow, georeferenced |
| When he was where on that route | estimated | fixed points: "someone's on the roof" 18:08:20; dash-cam shows him crossing 18:08:34-46; standing with a backpack at 18:09 |
| Prone when the detective was boosted up, about 18:10:30 | time estimated | between the 18:10 events and the detective's 18:11:03 radio call. Where on the roof edge the detective was is not documented, so he is not shown |
| After shot 9 he drops below the ridge; seen again low on the peak before shot 10 | documented; distances estimated | Task Force pp. 47-49 |
| Body a few feet down the north slope from his casings | documented; 1.5 m estimated | Higgins p. 230 (body-cam frame) |

### The stage and the people around it

| Value | Status | Source |
|---|---|---|
| Trump's speaking position | derived, +/-3 m | Task Force fig. 7 pin |
| Facing about 291 degrees true | derived, +/-10 degrees | normal to the bleacher rows in the Task Force's drone photo. Crooks was at his 3 o'clock (Independent Review Panel p. 11) |
| Stage 14 x 8 m, deck 1.4 m high | estimated | the stage was not there when the lidar was flown |
| His height 1.90 m | estimated | not in the official record |
| How his head was turned at the first shot | not documented | not modelled |
| Hand to his ear at 1.5 s, down behind the podium by about 2.4 s | estimated | "within a second or two"; agents cover him "within about 2-3 seconds" (Independent Review Panel, from the CNN video) |
| Starts to rise at 60 s, on his feet about 20 s, walked off from 84 s, in the SUV at 127 s | documented | Independent Review Panel App. A pp. xii-xiii; Task Force pp. 50-51 |
| The way off the stage and where the SUV stood | estimated | |
| Detail agents: four shown | estimated | the record gives no number or posts, only that they reached him within about 2-3 s |
| Bleachers north and centre | estimated, +/-3 m | outlines traced from the drone photo |
| South bleacher | estimated, +/-5 m | only its centre is visible |
| Corey Comperatore "when struck" | derived, +/-4 m | Task Force fig. 8 pin (partly hidden). FBI: he was standing in a bleacher area |
| Two surviving victims | derived, +/-4 m | Task Force fig. 8 pins, which do not say which is David Dutch and which is James Copenhaver |
| The crowd | illustrative | about 15,000 attended and the crowd extended north-west of the stage; nobody's place is documented |

### Counter-snipers and police

| Value | Status | Source |
|---|---|---|
| Hercules 1: two men on the south barn (Barn 14), west end of the ridge | derived, +/-5 m along the ridge | two report markers projected onto the lidar ridge |
| Hercules 2: two men on the north barn (Barn 16), west end of the ridge | derived, +/-5 m | same |
| They stood behind the peak with rifles on tripods on it | documented; 1.5 m behind is estimated | Senate 2024 pp. 54, 57-58; Task Force p. 49 |
| Hercules 1 turns to face AGR 18:10:08-17 | documented | body-cam, Senate 2024 pp. 54, 82 |
| Barn ridges 413.19 m (south) and 413.95 m (north) | measured | lidar gable fits |
| Counter-sniper's rifle: .300 Win Mag, 2,900 ft/s | estimated | calibre from Higgins; the Secret Service has not published its rifle |
| Local officer where he fired | derived, +/-4 m | Task Force fig. 8 pin; "about 50 ft in front of the northernmost barn" |
| Local officer where he first saw Crooks on the roof | derived, +/-4 m | Task Force fig. 8 pin. When he moved between the two is not documented |
| Local snipers' windows A and B, AGR second floor | derived, +/-3 m; 5 m up is estimated | report markers. They are inside the building, so they appear as viewpoints, not figures |
| Sheriff's deputy and state trooper between the fences | derived, +/-4 m | Task Force fig. 8 pins |
| State police car whose camera filmed Crooks | derived, +/-4 m | Task Force fig. 8 pin |

## What is drawn of the ten shots, and what is not

The red lines are only what the record supports.

| Path | Record | In the replay |
|---|---|---|
| One of shots 1-3 grazes Trump's right ear | Task Force p. 50; FBI: "a bullet, whether whole or fragmented". Which of the three is not established | muzzle to his right ear; time shown as the 0 to 1.55 s band, not a moment |
| FBI trajectory T5: over the stage into the vinyl cover of a jumbo screen trailer behind the right bleacher | FBI lab report 2024-01571-35, via Task Force pp. 144-145 | muzzle to the trailer. Which shot: not documented. Trailer +/-4 m; height of the hit assumed 3 m |
| FBI trajectory T6: over the stage into the barn door of a green warehouse south of the stage | same | muzzle to the warehouse. Which shot: not documented. Building +/-10 m; which door and how high are not published |
| Shot 9: the local officer at Crooks | one round, standing, unsupported. FBI: no forensic evidence it struck Crooks or his rifle; never recovered. The officer says he hit him; Higgins argues it broke the stock | drawn dashed (aimed at, not established as a hit) |
| Shot 10: the counter-sniper kills Crooks | single round; entry upper left lip, exit right side of the neck (Task Force pp. 137-138) | solid |

Not drawn, because the record does not have it:

- **Which round hit Corey Comperatore, David Dutch or James Copenhaver.** The FBI made no trajectories for rounds
  that stopped in people. Their figures stand where the Task Force marks them, with no line to them.
- **The FBI's other four trajectories.** Six of the ten were rebuilt; only T5 and T6 are described in what has been
  published.
- **Where the ear round went afterwards**, and the one bullet of Crooks' that was never recovered.
- **A shot hitting a hydraulic line** on rented equipment: stated by Rep. Higgins only, not in the FBI findings.

## Limits worth knowing

- The lidar is from March 2020, four years earlier and with the leaves off. Buildings that changed since would be
  wrong, and the trees are the 2020 branches: in July 2024 the crowns were fuller and a little taller. The tree that
  hid Crooks from Hercules 2 already blocks the line in the 2020 data.
- Everything temporary on the day (stage, bleachers, screens, tents, vehicles) is missing from the lidar and is
  placed from the reports' photos, so it is estimated.
- Positions from figure markers carry 3 to 5 m. Whether a particular head could be seen over a particular edge from
  a marker position is finer than that, so the replay can show that a line was open or blocked in general, not
  settle a question of inches.
- Tents and risers between the stage and the barns are mentioned in the record but not located, and are not built.

## Sources

| Short name | Document |
|---|---|
| Task Force | House Task Force on the Attempted Assassination of Donald J. Trump, Final Report (H. Rept. 118-873), 5 Dec 2024. Appendix V is its timeline |
| Higgins | Additional Views of Rep. Clay Higgins in the same report, pp. 211-240: one member's own analysis, not a Task Force finding |
| Senate 2024 | Senate HSGAC interim report, Sept 2024 |
| Senate 2025 | Senate HSGAC final report, "One Year Later", July 2025 |
| Independent Review Panel | DHS Independent Review Panel report with Appendices A and B, Oct 2024 |
| DHS OIG | OIG-26-13, June 2026 (3-D site model) |
| GAO | GAO report on the rally's security planning, July 2025 |
| Rowe | Acting Director Rowe's written testimony and the joint Senate hearing record, 30 July 2024 |
| FBI | FBI media remarks of 14 and 29 July and 28 Aug 2024, Deputy Director Abbate's statement, and the Butler evidence photos |
| Lidar | USGS 3DEP, PA_WesternPA_2019 (Entwine point tiles) |
| Map | OpenStreetMap contributors (ODbL) |

Links and page-level citations for every event are in `research/butler/timeline.json`.
