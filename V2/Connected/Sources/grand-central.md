# Grand Central Terminal public interiors

The model covers the Main Concourse, east and west grand stairs, north and end balconies, ticket banks, the information booth and its clock, the route through Vanderbilt Hall to 42nd Street, and the Dining Concourse with the Whispering Gallery and Oyster Bar entrance bays. The train arcades, adjacent passages and escalators stop at short public thresholds.

## Registration and shell integration

| Item | Manhattan V2 registration |
| --- | --- |
| Existing terminal shell, SQLite key and packet key | `blocks-17558`, layer `blocks` |
| Shell identity | Grand Central Terminal, NYC BIN 1035381, source ID 49507 |
| Booth centre and Main Concourse datum | `[1346.475, -3171.775, 16.176]` |
| Approximate WGS84 booth position | `40.752881° N, 73.977126° W` |
| East axis, UTM grid azimuth 118.549° clockwise from north | `[0.878406, -0.477915]` |
| North axis, UTM grid azimuth 28.549° | `[0.477915, 0.878406]` |
| 42nd Street threshold / sampled Manhattan grade | `[1316.557, -3226.763, 17.326]` m |
| Balcony / Dining Concourse / vault crown | `20.426 / 11.076 / 54.276` m |

Coordinates are EPSG:32618 metres minus `[585000,4515000]`, with Z up. The generator derives heading and lateral centring from the minimum-area rectangle of the existing terminal shell. It puts the booth 63 m along station north from the 42nd Street edge, by scaling the published main plan to the public hall. The street datum comes from `grade.npy` sampled 0.4 m inside the south edge. The Main Concourse sits 1.15 m below that sample, reflecting the ramp from the former waiting room. There is one metre per model metre throughout.

**Hide `blocks-17558` for interior cameras.** The existing city shell includes a solid base and coarse roof surfaces. Sampled intersections put the shell base near Main Concourse level and put portions of its roof inside the upper walls and vault. Keep the shell visible for exterior cameras. Use its key as the station-level visibility override for interior sections, and suppress city terrain or other city layers where they occlude the lower floor. The mesh leaves the surveyed envelope and city database intact. The Dining Concourse footprint extends beneath adjacent areas as shown in the lower plan.

## Dimensions and interpretation

- The Main Concourse uses the published nominal 275 × 120 × 125 ft proportions, approximately 83.82 × 36.58 × 38.10 m. The Landmarks report gives 375 ft for the length, which differs materially from the published nominal length and the scaled plan. This model uses 275 ft across the east–west room, includes approximately 0.75 m of paving tolerance beyond the nominal vault width for its gallery thresholds, and takes the positions of the walls, stair voids and axes from the plans. [Main Concourse dimensions](https://en.wikipedia.org/wiki/Main_Concourse) · [NYC Landmarks Preservation Commission, LP-1099](https://s-media.nyc.gov/agencies/lpc/lp/1099.pdf) · [GCT architectural plans and sections, pp. 8–11](https://grandcentralterminal.com/wp-content/uploads/2024/01/GCT_RETAIL_ArchDesign_Guidelines_100720-20-July-2010.pdf#page=8)
- The east and west stair assemblies use mirrored upper flights, paired lower runs, stone balustrades and lower-level stair openings. Their treads and landing elevations are inferred. The room includes the three large round-arched end windows, five gallery bays on each long side, lunette windows, dentilled cornices, ticket counters and suspended bronze lanterns. Window profiles and grille spacing are interpreted from the drawings and landmark description. [GCT architectural plans and sections, pp. 8–11](https://grandcentralterminal.com/wp-content/uploads/2024/01/GCT_RETAIL_ArchDesign_Guidelines_100720-20-July-2010.pdf#page=8) · [NYC Landmarks interior description, printed pp. 10–12](https://s-media.nyc.gov/agencies/lpc/lp/1099.pdf#page=11)
- The centre booth uses a circular Tennessee-marble and bronze composition, estimated 4.76 m across the counter. The bronze clock includes four pale opal dials, raised indices, hands and an acorn finial. Dial and booth dimensions, clock time, and the glazing colours are artistic estimates. The barrel ceiling has a blue-green field, framed rosette coffers, two gilt astronomical bands, 2,500 modelled stars and the principal named constellation figures. The figures are original line interpretations of the documented subjects and order. Star positions and brightness are illustrative. [Terminal landmarks](https://m.grandcentralterminal.com/what-to-see/) · [Official terminal description of the opal clock](https://grandcentralterminal.com/about/) · [Celestial mural detail photographs](https://www.iridetheharlemline.com/2022/02/28/grand-central-stargazing-secret-signatures-on-the-ceiling/) · [Mural orientation and historic design](https://www.untappedcities.com/the-hidden-history-of-the-celestial-grand-central-ceiling/)
- The lower plan defines the public Dining Concourse, its two terrazzo rings, octagonal booth, platform threshold arcade, and south approach to the Whispering Gallery and Oyster Bar. The two medallions use 45-foot outer diameters with interpreted compass inlays. Dining floor depth of 5.10 m, pier spacing, ramp geometry and the restaurant entrance bays are approximate. The model includes groin vaults and tile courses interpreted from the Guastavino description. [Lower concourse plan and sections, pp. 10–11](https://grandcentralterminal.com/wp-content/uploads/2024/01/GCT_RETAIL_ArchDesign_Guidelines_100720-20-July-2010.pdf#page=10) · [Landmarks description of the lower level and Oyster Bar](https://s-media.nyc.gov/agencies/lpc/lp/1099.pdf#page=13) · [45-foot Dining Concourse medallions](https://en.wikipedia.org/wiki/Grand_Central_Terminal#Dining_Concourse)
- Public ramp approaches and elevator entrances follow the terminal directory, including the paired north passage elevator locations and the west Oyster Bar approach. Elevator entrances are architectural markers. Slopes and door clearances are estimates, so use the official terminal directory for travel and accessibility. The reconstruction ends at public thresholds and covers no platforms beyond those thresholds, service rooms, track infrastructure or Grand Central Madison. [Official upper, balcony and lower directory](https://grandcentralterminal.com/wp-content/uploads/2023/05/23063-MTA-GCT-Map-Update_Digital-Directory_V5.1.pdf) · [Official accessibility information](https://grandcentralterminal.com/about/)

## Recommended cameras

Coordinates are absolute Manhattan V2 XYZ metres. A 58–70° horizontal field of view works for the balcony and clock. Use approximately 90° for the ceiling and gallery. Use Z up, with a near plane of 0.05–0.12 m.

| View | Eye XYZ | Look-at XYZ |
| --- | --- | --- |
| West balcony across the Main Concourse | `[1309.595, -3164.233, 22.076]` | `[1354.858, -3175.198, 26.176]` |
| East staircase | `[1376.868, -3188.311, 22.076]` | `[1336.011, -3163.805, 25.176]` |
| Information booth and clock | `[1339.215, -3174.656, 17.826]` | `[1347.831, -3171.375, 20.276]` |
| South entrance facing the hall and vault | `[1338.828, -3185.830, 17.856]` | `[1351.500, -3168.817, 34.176]` |
| Ceiling looking east from floor level | `[1326.349, -3158.548, 17.876]` | `[1359.250, -3177.588, 51.676]` |
| Dining Concourse and lower booth | `[1360.374, -3183.891, 12.746]` | `[1346.475, -3171.775, 12.526]` |
| Whispering Gallery | `[1330.108, -3195.999, 13.356]` | `[1337.488, -3193.525, 15.176]` |

## Reproduce

Run from `~/Manhattan`.

```sh
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python V2/gct/generate.py
```

The generator opens `V2/Manhattan.sqlite` read-only and atomically replaces `V2/gct/gct.jsonl`. All records use `[name, "#rrggbb", vertices, triangles]` with record-local, zero-based indices. Output contains 204 records, 198,846 vertices, and 277,715 triangles.

## IFC readback

IFC-Lite decoded all 204 products in Interiors/gct.ifc with 41 colors and 277,713 triangles. Two source triangles fell below the mesh area threshold after millimetre rounding. Hide blocks-17558 when viewing the interior with the city.
