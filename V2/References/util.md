# Manhattan V2 public utilities

Integrate the three DEP inventory layers for borough coverage. The two cutaway layers are optional and cover the south end of Times Square. Product names in these layers start with `SCHEMATIC`. Show the cutaway with terrain and street surfaces hidden or clipped locally.

| File | Inventory or interpretation | Mesh products | Triangles |
|---|---|---:|---:|
| `waterworks.jsonl` | 13,348 mapped hydrants | 9,313 | 1,068,332 |
| `drainage.jsonl` | 13,358 mapped catch basins and 14 mapped MS4 outfalls | 6,005 | 908,792 |
| `sewer.jsonl` | 169 mapped combined sewer overflow (CSO) outfalls | 169 | 5,408 |
| `water-cutaway.jsonl` | Five plan-backed street runs, 581.8 m of street extent, 48 illustrative pipe pieces | 9 | 6,144 |
| `sewer-cutaway.jsonl` | One plan-backed 84.8 m street run, seven illustrative pipe pieces and four example catch-basin sections | 6 | 1,136 |
| **Total** | | **15,502** | **1,989,812** |

## DEP inventory sources

All three Socrata tables reported December 18, 2025 as their last row update. The source JSON exports are preserved alongside the meshes.

- `basins-full.json` contains 33,558 records from a rectangular city query spanning 40.680–40.881° N and 74.051–73.899° W. The model keeps unique `unitid` records inside the Manhattan land polygon plus a 5 m tolerance. Dark gray grate frames and bars are generic and follow a common display orientation. The grate is lifted 75 mm relative to local terrain for display over the road mesh. [NYC DEP Citywide Catch Basins](https://data.cityofnewyork.us/d/2w2g-fk3i)
- `hydrants-mn.json` contains 13,348 records selected with `boro='1'`. All have usable points and pass the Manhattan land-plus-5 m check. The generic black barrel and aluminum bonnet follow a DEP standard finish. Type, orientation, branch pipe, finish, and service status at individual locations are unknown. Forty-one locations within 200 m of the modeling center at W 42nd Street have an additional illustrative pumper nozzle. [NYC DEP Hydrants](https://data.cityofnewyork.us/d/5bgh-vtsn), [DEP Standard Sewer and Water Main Specifications, §20.08](https://www.nyc.gov/assets/ddc/downloads/publications/scops/NYCDEPSTANDARDSEWERANDWATERMAINSPECIFICATIONS.pdf#page=82)
- `outfalls.json` contains 5,428 citywide records. The export retains the explicit `CSO` and `MS4` categories when the nearest borough land polygon is Manhattan and the record is within 50 m of it. Amber hexagons mark CSO points and cyan hexagons mark MS4 points. XY is the inventory point, including offshore points. Marker diameter, height, and vertical position are for display. This shoreline selection omits other outlet classes and may exclude Manhattan-served discharge points farther offshore. It establishes geographic proximity, not ownership or the service area. [NYC DEP Citywide Outfalls](https://data.cityofnewyork.us/d/8rjn-kpsh), [NYC DEP MS4 map and data](https://data.cityofnewyork.us/d/j57c-rqtq)

## Times Square cutaway

The January 2025 DDC/DOT/DEP HWM42 community board presentation gives street extents and nominal sizes on slide 5, and a plan of the existing utilities targeted for replacement on slide 20. The modeled extents follow those street descriptions. The existing Manhattan OpenStreetMap snapshot `times.osm` supplies street reference locations. The model uses simplified centerline chords with small lateral offsets to make parallel runs legible. The differing blues separate the trunk and distribution water pipes. Orange depicts the combined sewer. Dashes and open ends deliberately break apparent network continuity. [HWM42 presentation, scope and utility plan](https://www.nyc.gov/assets/ddc/downloads/presentations/20250113HWM42PSM.pdf#page=20), [OpenStreetMap contributor attribution and ODbL](https://www.openstreetmap.org/copyright)

| Street extent | Plan nominal diameter | Illustrative pipe center below modeled grade |
|---|---:|---:|
| W 42nd, 8th to 7th Ave | 48 in trunk water | 1.95 m |
| 7th Ave, W 42nd to W 41st | 48 in trunk water | 1.95 m |
| 7th Ave, W 42nd to W 41st | 12 in distribution water | 1.35 m |
| W 42nd, 7th Ave to Broadway | 12 in distribution water | 1.35 m |
| Broadway, W 42nd to W 41st | 20 in distribution water | 1.55 m |
| 7th Ave, W 42nd to W 41st | 15 in combined sewer | 2.80 m |

The four open-sided catch-basin examples sit under mapped grate points near intersections in the plan area. They borrow the 5 ft 4 in by 4 ft 10 in nominal envelope from DEP's Type 1 standard detail. The chamber type at each installed grate, orientation, wall thickness, and modeled depth of 1.76 m are illustrative. The chambers have no modeled lateral connection. [NYC DEP Standard Sewer Drawings, SE47](https://www.nyc.gov/assets/dep/downloads/pdf/about/water-and-sewer-forms/sewer-design-standards.pdf#page=63)

DDC separately documents sewer and water-main renewals for the Times Square plazas along Broadway from W 42nd to W 47th, completed in December 2016. The exported pipes depict the different HWM42 scope at the south end. The public records consulted establish that these utilities were present in the indicated project corridors. Exact pipe placement, invert, material, wall thickness, individual connections, utility clearances and present-day replacement status remain unverified. DEP lists a request route for survey and as-built records. [DDC account of the completed plaza project](https://www.nyc.gov/site/ddc/about/press-releases/2017/pr-042017-times-square.page), [DEP records requests](https://www.nyc.gov/site/dep/about/request-records.page)

## Mesh contract and verification

Vertices use metres in EPSG:32618 less [585000, 4515000]. Z uses `relief.elev` against Manhattan's `grade.npy`. Terrain interpolation, display offsets and schematic depths supply all Z values. The files support visualization and have no certified datum, hydraulic topology, flow direction or excavation clearances.

Each record is `[name, "#RRGGBB", vertices, zero-based triangles, xy anchor]`. Point meshes share 150 m tiles, asset type and color where practical. Outfall glyphs keep their inventory ID in the product name. The mesh readback checked finite coordinates, color format, zero-based indices, triangle areas, anchor bounds, the separation of schematic labels and pipe edge incidence. Maximum product size is 1,056 vertices. File hashes and bounds are in `validation.json`. This verification reads the exported JSONL directly.

To regenerate from the saved snapshots, run this from the Manhattan directory.

```sh
cd ~/Manhattan
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python V2/util/make_util.py
```
