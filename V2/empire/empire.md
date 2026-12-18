# Empire State Building public interiors

This mesh represents the Fifth Avenue landmark lobby and concourses, the public visitor experience entered from West 34th Street, and the 80th, 86th and 102nd floors. Names in the JSONL identify each level and architectural group.

## Sources and modeling decisions

| Area | Evidence and interpretation |
| --- | --- |
| Fifth Avenue lobby and ground-floor concourses | The city’s historic interiors designation describes the axial hall, the aluminum tower on a map of New York State, the compass clock, two-tone marble, terrazzo chevrons, entrance drums, side corridors and elevator doors. Ground-plan sheet at PDF page 27 and second-floor sheet at PDF page 26. I registered the historic drawing to the main shell rectangle and simplified the perimeter, banks and openings. The hall is about 21 m long by 7.3 m wide in the mesh. The 4.92 m lateral concourse width follows the report’s roughly 16 ft dimension. Furniture, plaques, marble pattern and relief outlines are stylized. [NYC LPC designation LP-2001, printed pp. 12–16 and appended plans](https://s-media.nyc.gov/agencies/lpc/lp/2001.pdf) |
| Art Deco ceiling and mezzanine | Public restoration material documents a gold and silver celestial motif and eight-pointed pendants. The mesh uses repeated low-relief sunbursts, stars and brass-toned pendants. Bridge locations follow the second-floor void drawing, with simplified aluminum bands, rounded-edge suggestions and short landings. The mesh combines the landmark plans with the restored lobby finishes. [Empire State Building design history](https://www.esbnyc.com/about/architecture-design), [EverGreene restoration](https://evergreene.com/pdf/evergreene_empire-state-building-ceiling.pdf), [Rambusch lighting restoration](https://rambusch.com/projects/empire-state-building-lobby-restoration/) |
| 20 West 34th Street visitor entry and second-floor exhibits | The owner describes the separate visitor entry. Corgan reports 2,100 ft² for ticketing and 9,100 ft² for second-floor exhibits. The 21 × 10 m arrival room and 28 × 30 m gallery are diagrammatic with an architectural model and display cases. Their footprints and display positions are inferred. These spaces are independent of the landmark lobby and bridge geometry. [Owner’s renovation announcement](https://www.esbnyc.com/press/empire-state-building-unveils-new-102nd-floor-observatory), [Corgan project and areas](https://www.corgan.com/projects/empire-state-building-observatories-grand-entrance-and-ticketing-office) |
| 80th floor | Window-lined public viewing gallery with viewfinders and exhibit room massing. The model depicts a shell-constrained 43 × 27.5 m portion of Corgan’s 16,500 ft² project area. Exact partitions, exhibit content and floor elevation are inferred. [Owner’s floor-by-floor exhibit guide](https://www.esbnyc.com/visit/observatories-exhibits), [Corgan photos and project areas](https://www.corgan.com/projects/empire-state-building-observatories-grand-entrance-and-ticketing-office) |
| 86th floor | Outdoor promenade on all four sides at 1,050 ft, indoor viewing area, ceiling compass rose, and viewfinders. The shell sets the 41.65 × 26.05 m envelope. The indoor room, railing profiles and interior furnishings are approximations. [Owner’s 86th-floor overview](https://www.esbnyc.com/buy-tickets/86th-floor-observation-deck), [SEGD project account](https://segd.org/projects/empire-state-building-observatory-upgrade/) |
| 102nd floor | The October 2019 materials give 24 eight-foot windows, a public glass elevator and 360-degree viewing. The modeled octagon has 24 clear apertures, a compact central elevator enclosure, and about 71 m² gross inside the modeled ring versus Corgan’s reported project area of 822 ft² (76.4 m²). Octagonal plan, inset and ceiling fit the shared mast geometry. The 8 ft openings are full-height within the room. The hex-color mesh encodes frames and leaves viewing apertures clear. [Owner’s reopening announcement](https://www.esbnyc.com/press/empire-state-building-unveils-new-102nd-floor-observatory), [Corgan project and areas](https://www.corgan.com/projects/empire-state-building-observatories-grand-entrance-and-ticketing-office) |

Scope is public architectural spaces. The mesh contains schematic public elevator fronts and fit-out. Below-grade concourses, private floors, back-of-house rooms and vertical shafts are outside the model.

## Shell registration

- Coordinates are metres in EPSG:32618 minus `[585000, 4515000]` for XY, with Z up in the Manhattan model datum. One local metre equals one scene metre.
- Anchor `[627.896291, -3671.667921]`, from the same Empire footprint centroid used by `towers.py`. Building +X points toward Fifth Avenue at a heading of −28.280592° from UTM east, with +Y toward West 34th Street. The mast axis uses building-local `[4.6, 0.1]`.
- Shell datum is Z **15.280 m** from `grade.npy` and `relief.elev` at the shell anchor. The generator checks the database anchor, tower tier corners and mast center against the resulting transform. Lobby and exhibit platforms are schematic level surfaces.
- Ground finish Z **15.580 m**, mezzanine finish **19.830 m**, second-floor gallery finish **19.840 m**, 80th-floor finish **314.780 m**, 86th-floor finish **335.320 m**. The 86th uses the published 1,050 ft converted to 320.040 m above the datum.
- 102nd-floor finish Z **393.460 m**. The public 1,250 ft figure is 381 m above datum, near the top of the corresponding shell segment. The model sets the finish at 378.180 m above datum to fit the 2.4384 m window band inside the segment. This is a visual registration offset of −2.820 m from the public figure.

| Cutaway area | Matching geometry keys in layer `towers` |
| --- | --- |
| Ground, second, 80th and 86th floors | `towers-21` through `towers-25` (main stone, trim and opaque window colors) |
| Crown context above the 86th floor | `towers-26` through `towers-30` (shoulder and crown lantern) |
| 102nd-floor windows | `towers-31` (mast, crown braces and metal bands), with `towers-27` as nearby lantern context |
| Complete exterior hide | `towers-21` through `towers-32`, including antenna |

Use the complete hide set for an unobstructed interior review. For a city view with the Empire exterior visible, use a renderer-local section or hide the mesh faces that cross the viewing apertures. The existing exterior combines opaque walls, caps, trim and window meshes, and hiding its keys can affect multiple levels at once. The 86th promenade fits inside the existing shell tier, so its rails and viewing apertures also benefit from a section. Camera positions below are computed coordinates and have been checked numerically. Appearance in a renderer has yet to be reviewed.

## Recommended cameras

Coordinates are absolute local scene XYZ. Use Z up and a near plane of about 0.05 m. A 55–65° field of view is a starting point.

| View | Eye | Aim |
| --- | --- | --- |
| Fifth Avenue toward aluminum relief | `(685.375, -3702.024, 17.23)` | `(669.259, -3693.354, 19.98)` |
| Fifth Avenue restored ceiling | `(683.613, -3701.076, 17.23)` | `(674.807, -3696.338, 26.23)` |
| 34th Street concourse beneath bridge | `(644.4, -3667.375, 17.3)` | `(634.273, -3661.926, 19.93)` |
| Landmarked elevator doors | `(644.857, -3676.024, 17.31)` | `(640.237, -3671.948, 17.13)` |
| Second-floor exhibit gallery | `(581.83, -3641.206, 21.48)` | `(592.074, -3651.714, 21.08)` |
| 80th-floor viewing gallery | `(621.647, -3657.745, 316.43)` | `(639.704, -3662.384, 316.48)` |
| 86th-floor indoor compass rose | `(629.025, -3665.348, 336.92)` | `(634.695, -3668.74, 338.3)` |
| 86th-floor promenade toward Midtown | `(648.031, -3670.123, 336.92)` | `(664.126, -3657.094, 336.82)` |
| 102nd-floor perimeter looking south | `(634.609, -3673.122, 395.06)` | `(632.269, -3682.537, 395.01)` |

## Reproduction

From `~/Manhattan`:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python V2/empire/generate.py
```

The generator opens `V2/Manhattan.sqlite` in read-only mode and writes `empire.jsonl` atomically. Records are `[name, "#rrggbb", vertices, triangles]` with zero-based indices. The model contains 87 records and 64,964 triangles. The largest record has 6,672 vertices.
