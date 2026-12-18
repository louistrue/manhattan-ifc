> Historical build notes. File links refer to earlier local exports. See the [current release](https://github.com/louistrue/manhattan-ifc/releases/latest).

# Manhattan • IFC-Lite
**Exterior city model, 18 December 2026 edition.** Open Manhattan.ifc for the full scene, or start with Highlights/WTC.ifc for a smaller file. All models use IFC4X3_ADD2, metres, Z up, with IfcProjectedCRS EPSG:32618 and IfcMapConversion at 585000 E, 4515000 N. Local Z is an estimated elevation with water at zero. No certified vertical datum is asserted.

## Ways to split the scene

* Open Split-Manhattan.html in a desktop browser and choose the supplied, unchanged Manhattan.ifc. Drag a rectangle on the map, select layers, optionally filter by an English name or NYC building identification number (BIN), and save. Runs offline. Reset with Entire map, All, and an empty search field. The map selects product anchors. A building or mesh batch can cross a boundary. Small selections sometimes omit part of a road, bridge, or park. Expand the rectangle to include surrounding batches.
* Districts contains four complete, non-overlapping sets of product IDs. Their edges follow approximate cross-town bands. Layers contains the same model in fifteen thematic files. Load one partition scheme at a time. Loading the combined file and its parts together duplicates geometry. Each file preserves the same map conversion and product GlobalIds. Use shared coordinates when federating.
* Highlights are overlapping selections. Battery-to-Central-Park includes the full park up to roughly 110th Street. Central-Park is the park itself, without surrounding buildings. WTC, Midtown-East and Times-Square use intersecting product bounds. Brooklyn-Bridge and Chrysler are isolated assemblies. Standalone highlights may have an arbitrary amount of adjoining ground from the source tiles.
* For scripted exports use export.py from the working folder with Python and Node. Standard district, layer, grid, and size splits use the standard library plus the bundled IFC-Lite writer. Bounds and polygon selection use the supplied Python environment. The alternative --flat uses Flat.sqlite at zero local grade and water at -3 m. Keep it separate from terrain-aware outputs.

```sh
cd ~/Manhattan
.venv/bin/python export.py Custom --split grid --metres 750 --layers blocks,facades,towers --dry-run
.venv/bin/python export.py Custom --split grid --metres 750 --layers blocks,facades,towers
.venv/bin/python export.py Parts --split size --mb 30
.venv/bin/python export.py ParkSouth.ifc --bbox -73.985 40.761 -73.965 40.772
.venv/bin/python export.py South.ifc --polygon south.geojson
.venv/bin/python export.py Rockefeller.ifc --name Rockefeller
```

Size targets refer to geometry payloads before IFC formatting. Products stay whole. Arbitrary GeoJSON polygons select by anchor. Bounds use a projected enclosing rectangle and intersecting object bounds. Changing a selection does not retessellate existing products.

## What the data supports

The 45,149 ordinary Manhattan building shells use the [NYC footprint inventory](https://data.cityofnewyork.us/d/5zhs-2jue). The model records identification numbers and available building names. CityGML from the [NYC 3-D Building Model](https://data.cityofnewyork.us/d/tnru-abg2) supplied complex roof and wall faces when city IDs, plan extents and height tests agreed. Newer footprint extrusions fill gaps. Of 45,167 initial records, 42,874 used survey geometry and 2,293 used footprints, including 80 provisional 4 m heights before replacement. Seventeen records were replaced by the landmark towers and Oculus, and one by the TKTS steps. The five borough sources have different vintages. Buildings added, altered or removed since survey may differ from present conditions.

The survey-to-footprint comparison showed a systematic XY discrepancy. Survey meshes were translated 0.13235 m west and 0.91645 m north. This aligns two related municipal records. It does not imply millimetre accuracy in the real world. Before replacement the median absolute difference between maximum survey height and recorded roof height was 1.23 m, with a 90th percentile of 5.31 m. Mechanical structures and spires can exceed the main roof.

Roads follow [NYC roadbed polygons](https://data.cityofnewyork.us/d/i36f-5ih7). The [borough boundary](https://data.cityofnewyork.us/d/gthc-hcne) supplies coastlines and piers. The 60 m terrain grid interpolates municipal ground elevations with smoothing and shoreline constraints. The plaza and lake surfaces are locally leveled. Ground, paths, and roads are subdivided at grid boundaries. Buildings use a level base reference with embedded wall feet. Ramps, tunnels, rail, shore engineering, and exact bridge abutment connections are incomplete. The model includes limited adjacent shore areas and 7,581 nearby building extrusions for context. Fort Lee is a simplified bluff. Offshore islands are incidental context.

The [street tree census](https://data.cityofnewyork.us/d/uvpi-gqnh) contributes 60,500 modeled street trees after filtering and proximity checks. Park records and mapping provide 27,553 park trees, including 1,553 in Central Park. An independently switchable layer adds 15,170 inferred Central Park trees within mapped vegetation and other eligible areas, excluding mapped water, lawns, paths and structures. The [Conservancy describes roughly 18,000 trees](https://assets.centralparknyc.org/media/images/CPCWeb_Downloadablemaps_2022_CPFallFoliageMap_Final.pdf). The inferred positions are estimates. Tree sizes and crown forms are schematic.

The World Trade Center details use the [site plan](https://www.officialworldtradecenter.com/content/dam/wtc/site-resources/maps/WTC_Retail.pdf), [Memorial description](https://www.911memorial.org/visit/memorial/about-memorial), mapped pool outlines, 415 mapped grove points, and a modeled interpretation of the Oculus ribs. Times Square includes the mapped red steps, ball, mast, and illustrative display panels. See towers-references.md, bridges-references.md and parks-references.md for individual sources. Those notes describe intermediate geometry at grade before terrain adjustment.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). OSM-derived data, including the park paths, grove, plaza and New Jersey shoreline mapping, is available under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/). Keep attribution with displayed or redistributed views. NYC Open Data, NYC Parks, NYC OTI and NYC Planning are the main public data sources.

## Verification and limits

The full IFC contains 70,001 site-contained IfcBuildingElementProxy products and 9,612,673 triangles. ObjectType records the layer. This is a visual exterior model. There are no interior floors, structural member schedules or surveyed window-by-window façades. Roof form, upper setbacks, glass, colors and inferred window bands vary in fidelity. Mesh surfaces can be open. Use for visualization and context, not construction or clearance decisions.

IFC-Lite commit 77673481c8441219a386a1fdfea6e6c8ccc861e3 supplied the creator, STEP utilities and parser on PC/WSL. IFC-Lite CLI validation returned zero errors and one expected warning about absent building storeys. The CLI initially stayed open after printing its result. Calling its validateCommand directly and exiting after the result flushed completed successfully. IFC-Lite WASM 1.16.4 decoded every product and matched all triangles by layer. The combined file and 25 preset exports passed IFC-Lite parser readback. Chromium exported the separate Chrysler example through the splitter and IFC-Lite decoded all 8 products and 15,402 triangles. ID comparisons showed both partition schemes reconstruct the full product set without duplicate IDs. Rendered views show the geometry supplied to IFC-Lite with custom lighting. A full interactive viewer performance run was not performed.

The project is independent of the IFC-Lite source checkout. No repository source changes were required. Evidence is in production.log, validation-final.json, acceptance.log and SHA256SUMS. Tower elevations in acceptance.log include terrain. Architectural heights are in towers-references.md.
