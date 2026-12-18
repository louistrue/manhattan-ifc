# Midtown pedestrian links

`midtown.jsonl` adds 11 pedestrian links in two independent station complexes. Each UTF-8 line is `[name, "#rrggbb", [[x,y,z],…], [[i,j,k],…]]`. Coordinates are absolute V2 metres with Z up. Face indices are zero-based within each product. The import is an overlay on the existing V2 meshes.

## Public routes and their translation into V2

Grand Central Terminal’s directory shows the Shuttle Passage and the connection toward One Vanderbilt and the subways. The Vanderbilt Corridor planning memo shows public circulation on B1, an east-wall B1–B2 stair, and a corridor at shuttle level toward the Lexington Avenue lines. The developer’s opening report confirms the public transit hall, new entrances, and subway circulation work. The planning drawings establish route intent and relative location. [Grand Central Terminal directory](https://grandcentralterminal.com/wp-content/uploads/2022/04/GCT_DigitalDirectory_Download_2022_040622.pdf) · [NYC Planning TM003, figures 1–3](https://www.nyc.gov/assets/planning/download/pdf/applicants/env-review/vanderbilt/14dcp188m_tm003.pdf) · [SL Green opening report](https://slgreen.com/sl-green-celebrates-the-historic-opening-of-one-vanderbilt-avenue/)

The Moynihan directory identifies the West End Concourse and the A/C/E connection at Eighth Avenue. Moynihan’s access guide identifies the 1/2/3 at Seventh Avenue via Penn Station or West 33rd Street. This model follows the indoor Penn route. [Moynihan map and directory](https://moynihantrainhall.nyc/wp-content/uploads/2023/12/2023-12-12-MTH-Small-Map_Generic_compress.pdf) · [Moynihan getting here](https://moynihantrainhall.nyc/visit/getting-here/)

| Complex | Added link | Plan length | Width |
|---|---|---:|---:|
| Grand Central | Vanderbilt Hall to Shuttle Passage / existing subway transfer slab | 63.2 m | 3.4 m |
| Grand Central | East 43rd Street transit hall to One Vanderbilt public B1 | 51.7 m | 3.2 m |
| Grand Central | Public B1 to SUMMIT ticketing approach, a terminal spur | 18.4 m | 2.0 m |
| Grand Central | One Vanderbilt B1 to existing crosstown subway transfer slab | 41.5 m | 3.3 m |
| Grand Central | One Vanderbilt public circulation to Shuttle platform | 30.9 m | 2.8 m |
| Grand Central | Transfer slab to 4/5/6 mezzanine | 34.9 m | 3.2 m |
| Grand Central | 4/5/6 mezzanine to 7 mezzanine | 82.1 m | 3.0 m |
| Penn–Moynihan | Moynihan concourse to West End Concourse / Penn lower level | 32.2 m | 4.4 m |
| Penn–Moynihan | West End Concourse to A/C/E platform | 58.2 m | 3.6 m |
| Penn–Moynihan | Penn lower concourse to upper concourse | 27.7 m | 3.4 m |
| Penn–Moynihan | Penn lower east concourse to 1/2/3 platform | 33.0 m | 3.4 m |

Widths, all intermediate positions and levels, and stair and finish details are estimates. The overlay has stair treads, nosings, rails, posts, junction and intermediate landings, edge plinths, and low-level lights. It uses V2's indicative level ordering. That puts the Shuttle mesh 1.806 m above the Vanderbilt B1 deck in this model. The 4/5/6 and 7 links end at the modeled mezzanines, which have their own platform access geometry in V2. The Penn links end directly on the available A/C/E and 1/2/3 platform meshes, representing the intervening subway access and fare-control space schematically. The SUMMIT spur ends at its modeled floor approach, with the paid attraction outside the pedestrian network.

The overlay represents the selected public routes and omits elevator/escalator layouts, fare gates, additional street entrances, Grand Central Madison, and the separate Herald Square complex. Host walls, slabs and tracks remain in the base. Door clearances, floor openings, track clearance, and clashes with existing inferred stair geometry require coordination before using this as a walkable or as-built model. Station service hours and fare boundaries are outside the geometric test.

## Connection checks

Read-only SQLite queries decoded the model packets and used horizontal upper-face triangles for each endpoint. Every endpoint is inside its named mesh surface and touches the generated walking surface at the same Z. The overlap column is the intersection area of the host surface and generated coplanar triangles incident to the endpoint, rather than the total overlap of an entire link. DB names below are relative to V2.

| Endpoint | Database / key | Absolute V2 XYZ, m | Local overlap |
|---|---|---|---:|
| Vanderbilt Hall floor | `audit/model.sqlite` / `gct-v2-113` | (1307, −3195, 17.276) | 24.67 m² |
| Vanderbilt transit hall grade proxy | audit / `summit-a-87-0-0` | (1255, −3148, 19.169) | 18.23 m² |
| Vanderbilt B1 public circulation proxy | audit / `summit-a-85-0-0` | (1242, −3194, 13.569) | 59.44 m² |
| SUMMIT ticketing approach proxy | audit / `summit-l3-247` | (1248, −3160, 13.569) | 4.62 m² |
| Shuttle platform | `Manhattan.sqlite` / `stations-v2-362` | (1213, −3204, 15.375) | 12.31 m² |
| Subway transfer slab west | Manhattan / `stations-v2-404` | (1252, −3227, 13.601) | 23.64 m² |
| Subway transfer slab center | Manhattan / `stations-v2-404` | (1304, −3253, 13.601) | 16.83 m² |
| Subway transfer slab east | Manhattan / `stations-v2-404` | (1355, −3277, 13.601) | 11.83 m² |
| Lexington Avenue mezzanine | Manhattan / `stations-v2-298` | (1387, −3282.5, 8.388) | 31.07 m² |
| Flushing Line mezzanine | Manhattan / `stations-v2-344` | (1448, −3336, −3.988) | 23.10 m² |
| Moynihan concourse | audit / `penn-v2-6` | (−150, −3340, 5.524) | 32.58 m² |
| West End Concourse proxy | audit / `penn-v2-2` | (−122, −3325, 0.324) | 53.72 m² |
| Penn lower central | audit / `penn-v2-2` | (−38, −3376, 0.324) | 15.43 m² |
| Penn upper concourse | audit / `penn-v2-0` | (−42, −3403, 5.524) | 20.51 m² |
| Penn lower east | audit / `penn-v2-2` | (145, −3449, 0.324) | 21.01 m² |
| Eighth Avenue A/C/E platform | Manhattan / `stations-v2-120` | (−66, −3328, 4.089) | 24.95 m² |
| Seventh Avenue 1/2/3 platform | Manhattan / `stations-v2-235` | (175, −3454, 5.142) | 18.91 m² |

- **Endpoint contact.** 17 of 17 selected mesh endpoints passed at 0.0001 m vertical comparison tolerance. Coplanar patches can show depth fighting when rendered over the existing floor.
- **Connectivity.** The route graph had two components. Grand Central had 41 connected nodes and Penn–Moynihan had 25. The three subway-transfer anchors share one connected host-floor component in `stations-v2-404`. The three Penn lower-concourse anchors share one connected host-floor component in `penn-v2-2`.
- **Stairs.** 21 modeled flights, 11–17 risers per flight. Rounded riser heights are 0.164–0.175 m and modeled goings are 0.267–0.559 m. Split flights along the same running line have 1.3 m intermediate landings.
- **JSONL readback.** 61 uniquely named products, 7,544 vertices, and 11,316 nondegenerate triangles. Finite XYZ, hexadecimal colors and row-local zero-based face indices checked. Largest product has 624 vertices against the 24,000-vertex cap.

Checks ran with V2’s `../.venv/bin/python`, SQLite read-only, and Shapely on one thread.
