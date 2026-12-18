# Manhattan Edition 2 subway

Three independent, terrain-aware mesh layers for IFC-Lite. Each JSONL packet contains `[name, hexColor, vertices, triangles, xyAnchor]`. Vertices are in local metres, Z up, and face indices are zero-based. XY is EPSG:32618 minus [585000, 4515000]. Local Z uses Edition 2’s shared `grade.npy` ground model. Product names and spatial bins carry the geometry type and provenance. Anchor-based selections can omit part of a long track, entrance or passage near a selection boundary.

| File | Coverage | Source and reconstruction |
| --- | --- | --- |
| `metro.jsonl` | 497 clipped track parts from 471 route IDs, about 414 km of individual track centerlines | Active physical track XY from MTA LRS, including mapped switching, storage and yard tracks in the clip. Swept rail heads, roadbeds, representative sleepers near stations and selected open tunnel haunches use estimated sections and Z. Corridor accent colors aid identification and can be shared across services. |
| `stations.jsonl` | 153 Manhattan MTA station records in 121 complexes | MTA station reference points and associated LRS tracks locate constituent stations. Platform edges, lengths, thicknesses and levels are reconstructed. The two featured complexes include stairs, concourses, columns, sign bands and schematic transfers. |
| `portals.jsonl` | 868 Manhattan MTA access records | Mapped access XY and reported type and entry/exit designation. Geometry includes 607 stairs, 131 street easements, 51 passage easements, 39 elevators, 26 station houses, seven stair/escalator accesses and seven escalators. Opening dimensions, access orientations, below-grade routes and shaft geometry are inferred. Passage easements start at an estimated indoor level. |

The track clip is the Edition 1 Manhattan borough land geometry plus 255 m of context. It includes Manhattan Island, Roosevelt Island, Marble Hill and near-shore approaches where the MTA data intersect the clip. River links can end at the clip boundary. Service territory beyond the clip, PATH, commuter rail, and rail terminal interiors are outside scope. Some unused or out-of-service infrastructure can appear where a route in the LRS has no recorded end date.

## Typical cross sections

| Element | Modeled section |
| --- | --- |
| Track | Twin nominal 1.435 m gauge rail heads over a 3.08 m wide roadbed. Sleeper instances illustrate tying near station areas and are spaced for mesh economy. |
| Deep tunnel illustration | Selected Flushing, 63rd Street and Second Avenue segments show two swept lining haunches to about 4 m above rail, with a crown opening for legibility. |
| Station | Platform top approximately 1.10 m above adjacent modeled rail and slab thickness 0.48 m. Edge bands are 0.32 m wide. At many stations, neighboring mapped tracks and their separating gaps drive side and island platform placement. |
| Access | Separate thresholds, stepped treads and risers, handrails and schematic elevator shafts. Typical stairs are about 1.9 m wide, with flights using a nominal maximum 0.175 m rise between steps. Multi-flight geometry represents deeper links; shaft and stair connections can cross modeled structures. |

The LRS track Z field is uniformly zero in the delivered source archive. The rail profile uses local ground minus corridor depth estimates with local changes for stacked stations, the 1 line viaducts, bridge approaches and some underwater runs. These estimates can produce track grades, crossings, and vertical clearances that differ substantially from the actual railway. The project uses a visual local Z reference with no certified vertical datum. Platform, track and entrance geometry supports visualization and cutaways. Its level and connection choices have limited value for routing, accessibility, engineering or clearance checks.

## Midtown interpretation

- **Times Square–42 St and Port Authority** model four tracks and two island platforms each for the 7th Avenue IRT, Broadway BMT and 8th Avenue IND portions. The Flushing 7 and reconstructed 42nd Street Shuttle each use single islands between two tracks. Selected links depict the Port Authority passage, the Times Square transfers, and the Shuttle-to-Bryant Park passage. Nominal running-rail depths at the hub are around 5 m for the Shuttle, 8–11 m for the north–south corridors and 24 m for the Flushing line.
- **Grand Central–42 St** models the Lexington Avenue four-track, two-island middle level, the deeper Flushing island and an upper Shuttle island. Stepped links depict the Shuttle-to-Lexington and Lexington-to-Flushing connections. Nominal running-rail depths are around 6 m for the Shuttle, 13 m for Lexington Avenue and 23 m for Flushing.

The level sequences and platform types are based on the references below. The modeled paths, corridor walls, stair placement, depths and dimensions are estimates. Surface structures, fare controls, street furniture and all construction details have limited representation. City geometry has no automatic holes cut for these layers.

## Public data and attribution

- Metropolitan Transportation Authority / New York City Transit, **MTA DOS Track Linear Referencing System**. The `DOS_Track_Network` layer supplies physical track XY and identifiers. State Plane EPSG:2263 was transformed to the project grid. Catalog modification date June 8, 2026. [Dataset and download](https://data.ny.gov/d/dyuj-5if7)
- Metropolitan Transportation Authority, **MTA Subway Stations**, for MTA station IDs, stop coordinates, routes, structure types, and complex membership. Manhattan records use borough code `M`. [State open data](https://data.ny.gov/d/39hk-dx4f)
- Metropolitan Transportation Authority, **MTA Subway Entrances and Exits: 2024**, for access XY, type, direction and station associations. Catalog modification date December 5, 2025. [State open data](https://data.ny.gov/d/i9wp-a4ja)
- NYC Department of City Planning, **Borough Boundaries**, via this project’s Edition 1 land snapshot. [NYC Open Data](https://data.cityofnewyork.us/d/gthc-hcne)
- Empire State Development, **Hudson Yards FEIS transit chapter and station plan appendix**, for published station configurations and circulation context. These historical plans depict earlier configurations and proposed changes. [Transit chapter](https://esd.ny.gov/sites/default/files/HY-EIS-20-merged.pdf) · [Station plan appendix](https://esd.ny.gov/sites/default/files/app_s.4_transit_analysis_fgeis_final.pdf)
- NY Transit Museum **Deep Dive IND Tour Backgrounder**, for the 8th Avenue express layout and full mezzanine. [Tour backgrounder](https://www.nytransitmuseum.org/wp-content/uploads/2023/09/Deep-Dive-IND-Tour-Backgrounder.pdf#page=12)
- MTA’s **Grand Central station connection project** and Electric Railroaders’ Association **August 2021 bulletin** for modern interchange work and the Shuttle–Bryant Park connection. [MTA report](https://www.mta.info/document/192116#page=22) · [ERA bulletin](https://erausa.org/pdf/bulletin/2020s/2021/2021-08-bulletin.pdf#page=4)

## Reproduction and checks

From `~/Manhattan`, run `PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python -B V2/rail/model.py`. The generator uses the adjacent source snapshots and `geo.write`. Run `.venv/bin/python -B V2/rail/verify.py` for the packet validation, including finite coordinates, face bounds and area, anchors, unique product names within layers and the 25,000-vertex cap. See `validation.json` for the final measured totals.
