# Research

Everything in a case file traces back to a source. This folder holds the scripts that fetch and read those sources,
and the small files we derived from them. The downloads themselves (reports, exhibit photos, lidar tiles, map
extracts: about 1 GB) are not in the repository; the scripts below fetch them again.

| Here | What it is |
|---|---|
| `tools/` | JFK: fetch USGS 3DEP lidar (`ept_fetch.py`) and OpenStreetMap (`osm_extract.py`), fit the FBI survey CE 884 (`fit_ce884.py`), read roofs from lidar (`lidar_roofs.py`) |
| `fit-ce884.json`, `epqs-points.txt` | the survey fit and the ground heights it was checked against |
| `rifle_fit/` | measurements of the Carcano from the National Archives photos (profile and fit runs) |
| `butler/TIMELINE.md`, `butler/timeline.json` | Butler, PA, 13 July 2024: the timed record, each event with its source and page |
| `butler/tools/` | fetch and read the Butler sources: lidar, OpenStreetMap (`overpass.py`), report pages, figure georeferencing, roofs, sight lines, sun |
| `butler/geo/positions.json`, `butler/geo/georef/` | positions fitted from the reports' figures and the lidar |
| `butler/work/` | roof fits, sight-line checks, rifle measurements from the FBI lab photo |

Sources: Warren Commission report and hearings, HSCA volumes, National Park Service (Dealey Plaza NHL), USGS 3DEP
lidar, OpenStreetMap contributors (ODbL), and for Butler the House Task Force final report, the Senate HSGAC
reports, the DHS Independent Review Panel, the DHS OIG and FBI statements and evidence photos.
