# Sightlines

Forensic replays of documented shootings, built from the official record. Each case recreates the place, the
people and the timeline to the frame (stock Unreal mannequins: everyone white, the target red). You watch it from
any position, at any speed, forward or backward, including the shooter's own view through the sight that was
actually used. Nothing to play: it is a reconstruction you can inspect. A standalone project: it shares nothing
with the other games.

Cases: **Dealey Plaza, 22 Nov 1963 (JFK): built.** Data, sources and accuracy notes: `docs/JFK-DATA.md`.

## Use it

Double-click `Play.cmd` (runs from the editor build; Unreal 5.8). It starts playing with the motorcade on Houston St,
seen from the shooter's position over the rifle's iron sights, following the President by itself. The shooter's
head is just behind the open window with the barrel poking out, so the window frame stays out of the view; the glass
above the opening is see-through, as it was.

The rifle had both kinds of sight: a 4x scope on a left-side mount, and the fixed military iron sights, which stayed
usable under the scope (House Committee firearms panel, 1978). Which one the shooter used is not documented, so the
shooter's view offers both (Z).

The rifle in the window is a 3-D replica of the one found on the 6th floor (Mannlicher-Carcano M91/38 short rifle
C2766): 40.2 in overall, 34.8 in stock, ~21 in barrel, straight bolt handle, en-bloc magazine, V-notch rear sight and
blade front sight, the 3/4-in 4x scope in split rings on its left-side mount, and the sling. In the shooter's view you
look down its real sights, with an eye's depth of field (the parts right at your eye blur, as they do when you aim).
Press I to look at the rifle from its side and from above.

| Key / mouse | Does |
|---|---|
| Space | play / pause |
| `[` `]` | slower / faster (0.1x, 0.25x, 0.5x, 1x, 2x) |
| R (or Backspace) | play backward / forward |
| Left / Right | one Zapruder frame (1/18.3 s); with Shift 1 s, with Ctrl 5 s. Up/Down +/-1 s, PgUp/PgDn +/-5 s |
| J / Shift+J | next / previous key moment (documented frames and shots) |
| Home / End | start (Main St) / end |
| Click or drag the timeline | jump anywhere, or grab the playhead and drag it (left button); mouse wheel over the timeline zooms it |
| Right-drag | look around / orbit |
| Mouse wheel | zoom (orbit distance, lens, or free-fly speed) |
| 1 | the shooter's view from the 6th-floor window. Z: iron sights (life-size; wheel zooms only to inspect) / 4x scope (only the sights the rifle had) |
| 2 | Abraham Zapruder's position on the pedestal (follows the car like his film) |
| 3 | god's eye, framed on the President and riding along with the car. Works like the Unreal editor viewport: hold the right mouse button and move to look, W A S D to fly (Q/E down/up, Shift faster, wheel with the right button held sets the speed), wheel to move in/out, middle-drag to pan, Alt + left-drag to orbit the spot in the middle of the view, left-drag on the scene to move and turn. F frames the President again; O jumps to other spots (the window, the head-shot spot, Zapruder, the knoll fence) |
| 4 | the same god's-eye camera, starting from wherever you are looking and staying put |
| 5 | witnesses; press again for the next: Brennan, Moorman and Hill, Altgens, the Newmans, Nix, the knoll fence, Bowers' tower, the President's seat |
| P | the shooter's view (iron sights or scope, whichever is selected) as an inset while you watch from anywhere else |
| V | which official reconstruction's shots to show: Warren Commission (1964, 3 shots), House Select Committee (1979, 4 shots), or none |
| Boxes above the timeline, or Shift+1..4 | show/hide each bullet's path on its own |
| Lock on target (box above the bullet boxes), or K | on: the shooter's, Zapruder's and the witnesses' views follow the President (T: upper back or head), and the god's-eye camera rides along with the car. Off: the view stays where you put it; hold the right mouse button and move the mouse to look around |
| L | the words at each point of a path (what happened there) on/off |
| Tab | notes, page 1: the selected reconstruction's bullets: when each was fired, whether the window had a clear view, its full path and fragments. Page 2: the documented timeline and the rifle |
| Y | the FBI's 1964 survey points and the live sightline from the window (green clear, red blocked) |
| I | look at the rifle in the window (again: right side, left side, from above) |
| G | all shot paths on/off;  H hide help;  Esc quit |

The HUD shows the clock, the Zapruder frame, the car's speed, the President's distance and angle from the window,
and whether the window had a clear line to him (the oak tree, the window frame).

The shots shown are the investigations' own: the Warren Commission's three (one miss, frame undetermined; the single
bullet, CE 399, between Z210 and Z225; the head shot at Z313) and the House Committee's four from its acoustic study
(Z157-161 miss, Z188-191 single bullet, Z295-296 from the knoll fence that missed, Z312 head). Each bullet is one red
line from the muzzle through every documented wound and mark, in order, and it splits where the bullet broke up:
CE 399 through the President's back and throat, Gov. Connally's back, chest, right wrist and into his left thigh; the
head shot into the fragments that hit the windshield and chrome and the ones found in the front seat and under the jump
seat. Dashed pink = possible, not established (the curb mark near James Tague and the chip that cut his cheek, the
direction of the misses). A line is drawn as the bullet flies and then stays fixed where it happened while the car
drives on; a blue outline marks where the car was when that bullet reached it. Points inside the car and on the
bodies are placed on the stand-ins, so they are approximate (`docs/JFK-DATA.md`).

## How it's built

- `Tools/build_case_jfk.py` turns the research data into `Content/Data/JFK/case.json`: fits the FBI survey (CE 884)
  to OpenStreetMap and USGS lidar, the motorcade timing, the oak canopy sized to the documented blocking, the
  sun position, people and vehicles. Re-run it after changing any data (then just relaunch the game).
- `research/` holds the downloaded sources (Warren Commission, HSCA, NPS, lidar) and the scripts that read them.
- `Tools/model_carcano.py` builds the rifle (`Content/Data/Models/carcano_c2766.bin` + `.json` with its sight key points,
  sources, and which dimensions are estimates). Re-run it after changing the model; no rebuild needed.
- C++ (`Source/Sightlines`): `SLCase` (data), `SLScene` (geometry, motorcade, the documented shots precomputed with the
  rifle's ballistics: 2,165 ft/s, drag fitted to the FBI/Army velocities, gravity, body-part hits), `SLActors` (posed
  mannequins, cars), `SLGame` (cameras, timeline, scope inset, HUD, console commands). Geometry is procedural;
  materials come from `Tools/assets.ps1`.
- `Tools/build.ps1` compiles; `Tools/shot.ps1 -Cmds "..."` runs scripted screenshots.
- Console (for testing): `sl.Frame z`, `sl.T s`, `sl.Rate x` (negative = backward), `sl.Cam n`, `sl.Orbit f d yaw pitch`,
  `sl.Witness i`, `sl.Sight 0|1|2`, `sl.Pip 0|1`, `sl.Scenario i`, `sl.Bullet n [0|1]`, `sl.Paths 0|1`, `sl.Labels 0|1`, `sl.Notes 0|1|2`, `sl.Inspect 0|1|2`, `sl.Check`, `sl.Log`, `sl.Shot name`
  (screenshot with the HUD), `sl.Capture name` (offscreen render of the current camera, works even when the window
  isn't being drawn), `sl.After s cmd`.
- The game checks itself on startup against the FBI's survey (see `Saved/Logs/Sightlines.log`, lines starting `check`).

Terrain and footprints: OpenStreetMap contributors (ODbL) and USGS 3DEP. Mannequins: Epic's template content.
