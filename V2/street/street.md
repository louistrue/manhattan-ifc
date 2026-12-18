# Manhattan V2 streets

Integrate `markings.jsonl`, `furniture.jsonl`, and `sidewalks.jsonl` as three switchable layers. Each line is `[name, "#rrggbb", vertices, triangles, anchorXY]` with metre coordinates, zero-based triangle indices, and a planar anchor. Coordinates are EPSG:32618 minus [585000, 4515000]. Z values already include the existing `grade.npy` terrain. Batches group material and object type by 150 m grid cell. Names identify Times Square, SoHo, World Trade Center, and Grand Central batches.

## Sources and placement

- The [NYC Roadbed](https://data.cityofnewyork.us/d/i36f-5ih7) clips paint to the road surface. The [NYC Centerline](https://data.cityofnewyork.us/d/inkn-q76z) supplies road axis, traffic direction, width and lane counts. The double yellow and white dashes are estimated, with gaps at junctions and near modeled crossings. [NYC Bike Routes](https://data.cityofnewyork.us/d/mzxg-pwib) supplies the bike corridors. Side selection, stripe offsets, green patches and stencils are visual approximations.
- [OpenStreetMap](https://www.openstreetmap.org/copyright) supplies mapped crossing ways and nodes, signal points, lamps, stop and yield nodes, benches and baskets. Crosswalk ways control orientation and span. Roadbed cross-sections supply the estimated span at crossing nodes. Explicitly unmarked crossings are excluded. Mapped parallel bars are retained where tagged. Other mapped crossings use a representative ladder layout. Supplementary point locations come from [DOT Enhanced Crossings](https://data.cityofnewyork.us/d/6ax4-q5k4), with additional footprints from [Crosswalk NYC on ArcGIS](https://services3.arcgis.com/ImYoiBnIj5kSaAsi/ArcGIS/rest/services/Crosswalk_NYC/FeatureServer/0). The secondary ArcGIS sample contains 65 records before island filtering and is not a citywide crosswalk inventory.
- [NYC 2022 Planimetrics Sidewalk](https://services6.arcgis.com/yG5s3afENB5iO9fj/arcgis/rest/services/Sidewalk_2022/FeatureServer/22) supplies the paving footprint. The query returned 9,514 distinct records within the acquisition envelope before island and area filtering. Curb strips follow the overlap between the sidewalk and the road edge band. The four detailed areas add clipped expansion joints. Sidewalk colours vary subtly across the island. Curb elevations and materials are schematic. No surveyed curb cuts or curb ramps are supplied.
- [Bus Stop Shelters](https://data.cityofnewyork.us/d/t4f2-8md7), [City Bench Locations](https://data.cityofnewyork.us/d/kuxa-tauh), [Leading Pedestrian Interval signals](https://data.cityofnewyork.us/d/xc4v-ntf4), and [installed City telecommunications pole reservations](https://data.cityofnewyork.us/d/tbgj-tdd6) supplement OpenStreetMap. Pole reservations proxy municipal lamp locations. DOT signal records locate intersections, so nearby road edges approximate the mast offset. The detailed areas add visors, pedestrian indications, lamp fittings, shelter panels, and bench armrests. Signal lens colours represent unlit lenses, and signs have generic faces. Shelter glazing is an opaque colour proxy for integration with the mesh colour field.
- [Citi Bike GBFS station information](https://gbfs.citibikenyc.com/gbfs/en/station_information.json) provides station anchors and capacities. Dock runs are placed along nearby street bearings. Long runs may be represented as two rows, and sizes are capped at 64 docks per station. Individual dock alignment is estimated. Geometry includes empty docks and station terminals.

Paint offsets are 0.228–0.249 m above the shared local ground, against the nominal 0.20 m road top. Paint and detailed-area sidewalk triangles are split on the terrain grid before applying the terrain height. General sidewalk surfaces sample terrain at mesh vertices. The sidewalk top sits at +0.163 m and curb stones at +0.189 m, so the road retains priority where source edges meet. Furniture uses locally level feet with embedded supports where practical. Asset geometry is suitable for exterior visualization. Inputs have different dates and alignment tolerances. Elevated or underground alignments and exact installation positions are incompletely represented.

OpenStreetMap attribution applies to source-derived geometry. © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL](https://opendatacommons.org/licenses/odbl/1-0/).

## Delivery checks

| Layer | Products | Triangles | Largest product, vertices |
| --- | ---: | ---: | ---: |
| markings | 7,632 | 927,300 | 2,235 |
| furniture | 24,707 | 1,450,662 | 2,056 |
| sidewalks | 6,564 | 257,029 | 1,998 |

Total **2,634,991 triangles** across 38,903 products. The minimum sampled paint clearance over the nominal terrain-following road top was 27.4 mm, checked at every vertex and triangle centroid. The validator checked finite coordinates, nondegenerate triangles, index bounds, and the vertex cap.

Source layouts include 13,298 crossings, 3,806 signals, 6,540 lamps, 365 signs, 5,133 benches, 597 shelters, 1,675 baskets, and 679 Citi Bike stations with 29,679 dock positions.

| Focus area | Crossing layouts | Marking triangles | Furniture triangles | Sidewalk triangles |
| --- | ---: | ---: | ---: | ---: |
| Times Square | 148 | 11,457 | 30,480 | 14,917 |
| SoHo | 413 | 23,181 | 79,166 | 31,360 |
| World Trade Center | 192 | 10,547 | 119,460 | 11,702 |
| Grand Central | 162 | 11,337 | 47,256 | 12,710 |
