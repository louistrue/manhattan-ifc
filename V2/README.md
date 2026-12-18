> Historical build notes. File links refer to earlier local exports. See the [current release](https://github.com/louistrue/manhattan-ifc/releases/latest).

# Manhattan • Edition 2

Start with [the revised standalone landmarks](Landmark-Review/index.html) for reconstructed tower floors, repaired envelopes and the landmark splitter. The city and earlier interior sets below retain the previous geometry. Load each version separately.

Open **TowerViews/index.html** for the revised Empire State Building, Guggenheim and 13 additional tower interiors. Open **Views/index.html** for the illustrated guide. For the first IFC, try **Interiors/nypl.ifc** or **Scenes/Street-Corner.ifc**. The first shows the New York Public Library, the second shows Broadway at Broome Street in SoHo. PNGs in Views are renders of the model meshes with custom shading. IFC viewers will light them differently.

## Landmark update

Start with **Interiors/empire.ifc** or **Interiors/guggenheim.ifc** in a fresh viewer session. Reopen the saved files if you already loaded the earlier versions. **Empire-Floors** contains B2, B1 and L001–L102 as separate IFCs. **Landmarks/Empire-Structure-and-Rooms.ifc** removes the exterior for a vertical cutaway. **Landmarks/Suite-4205.ifc** contains the entire 42nd floor. Hide the ceiling and exterior for a plan view. All these options overlap.

The full Empire State file preserves its floor tree. Public-Interiors.ifc and browser subsets use site-level containment. Products are colored tessellated proxies. The assembly is a visual reconstruction. Floors 87–101 are estimated mast landings. Typical tenant levels contain structure and service openings. The suite layout follows the published 2020 test fit. Actual occupancy is unknown.

Use Landmarks/Skyline.ifc for neighboring blocks above the model Z threshold of 60 m. Landmarks/Tower-Shells.ifc replaces Parts/towers.ifc when used with Interiors/empire.ifc and Interiors/edge.ifc. It omits the earlier Empire State and the two pre-existing Edge deck objects. In the city, hide the original Guggenheim block with tag blocks-21543, BIN 1046946. Keep the original city master separate to avoid duplicates. Hide host shells when viewing the tower studies, especially Steinway Hall and SUMMIT. Facade openings, through-routes and adjacent rooms are incomplete. 432 Park Avenue has two choices. Use Interiors/park432.ifc for a light room or add Interiors/crystals.ifc for the crystal drops. Landmarks/432-Park-with-crystals.ifc contains both.

See LandmarkSources for references and camera coordinates. The 13 additional studies in Interiors are listed below.

- centralpark.ifc • Central Park Tower
- chrysler.ifc • Chrysler Building
- cps220.ifc • 220 Central Park South
- edge.ifc • 30 Hudson Yards
- one57.ifc • One57
- park432.ifc • 432 Park Avenue
- rainbow.ifc • 30 Rockefeller Plaza
- steinway.ifc • 111 West 57th Street
- summit.ifc • One Vanderbilt
- west53.ifc • 53 West 53rd Street
- woolworth.ifc • Woolworth Building
- wtc3.ifc • 3 World Trade Center
- wtc4.ifc • 4 World Trade Center

From the Linux model workspace use `../.venv/bin/python floor-export.py selection.ifc --levels 2 42 86 102`. Add `--rooms` to omit the envelope. Use a directory and `--split` to write one IFC per level.

## Choosing files

| File or directory | Contents |
|---|---|
| Manhattan-V2.ifc | City including 45,139 ordinary shells, 15 detailed towers, streets, parks, rivers, ships, Liberty Island and underground layers. 1.37 GB. |
| Parts | Same 224,975 products in 44 files across 38 layers. Frontage is subdivided for memory. |
| Public-Interiors.ifc | Additional architecture, mapped indoor plans and staged Oculus visitors. 7,649 products and 5,194,677 triangles. |
| Interiors | Same public interior collection in 26 independent IFCs. |
| Scenes | 14 overlapping selections. SoHo, Times Square, Grand Central, isolated details, rail, utilities, Liberty, ferry, and the separate historical Flight 1549 reconstruction. |
| InteriorDetail | A sample skylight selection made by the offline splitter. |

Use one combined model or its corresponding parts. Loading both duplicates geometry. The two combined models can share map coordinates. Hide or section exterior shells and terrain to study public interiors. Their walls, roofs and slabs have not been cut through the whole city. Open the indoor file alone for clean cutaways. The Oculus study uses a higher, architect-dimensioned roof than the original city shell. Hide the original Oculus when combining. Plan layers and rail elevations were reconstructed independently.

**Split-Manhattan.html** takes the unchanged Manhattan-V2.ifc. **Split-Interiors.html** takes the unchanged Public-Interiors.ifc. Both run offline. Choose a file, select layers, optionally drag a map rectangle and filter names, then save an IFC. Selection uses product anchors. Expand the rectangle when an object crosses its edge. Reset with Entire map, All and an empty filter. The IFC-Lite writer preserves product GlobalIds.

For scripted work in ~/Manhattan/V2 use the existing environment. The size target uses geometry packet bytes before IFC formatting and preserves whole products. Bounding boxes select intersecting bounds. Polygon selection uses anchors.

```sh
cd ~/Manhattan/V2
../.venv/bin/python export.py Custom --split grid --metres 750 --layers blocks,frontage,towers
../.venv/bin/python export.py Districts --split district
../.venv/bin/python export.py Small --split size --mb 35
../.venv/bin/python export.py Local.ifc --bbox -74.0016 40.7206 -73.9986 40.7233
../.venv/bin/python export.py Polygon.ifc --polygon area.geojson
../.venv/bin/python export.py Rose.ifc --database Landmarks.sqlite --layers nypl --name Rose
```

## Public interiors

| Layer | Modeled scope |
|---|---|
| nypl | Rose Main Reading Room halls, Astor Hall, catalog room, McGraw Rotunda, public rooms, ceiling paintings, chandeliers, desks and shelves |
| patrick | St. Patrick’s nave, choir, transepts, vaults, glass, altars, pews and organs |
| gct | Grand Central Main and Dining concourses, clock, vault, balconies and Whispering Gallery |
| met | The Met Fifth Avenue, 305 room groups from the 2017 visitor map, stairs, Great Hall and Temple of Dendur |
| guggenheim | Rebuilt exterior, closed roof junction, continuous spiral ramp, skylight, galleries and theater |
| empire | 104 populated storeys including B2 and B1, rebuilt envelope, lobby, Suite 4205, galleries and observatories. |
| aspire | Partial One World Trade Center 102nd-floor Horizon Level, west event area with illustrative banquet setting |
| oculus, visitors | WTC Transit Hall, two retail levels and optional scanned figures |
| penn, atrium, concourse | Mapped outline studies of Penn, Moynihan, Farley, 180 Maiden Lane and other named below-grade areas. These are floor plates and boundary strips. |

See References for source links, camera coordinates where available and interpretation by building. The landmark index records research leads for the other towers. Interior dimensions, secondary partitions, openings, finishes, lighting and artworks vary in certainty. The project models selected public spaces. It does not document every floor, tenant or service.

## Street, water and underground

The most developed street study is Broadway at Broome. Other districts have different levels of detail. Facade bays, colors and window patterns are largely inferred. The 115 people across three street areas reuse ten posed scans. Traffic, pedestrians, storefront displays, the four ships and weathering are staged. The Statue of Liberty uses a scaled scan of a physical replica. Flight-1549.ifc includes water. Flight-1549-overlay.ifc adds only the aircraft and impact effects to the city. Both depict the same estimated moment just after contact in January 2009. Neither belongs to the contemporary combined file.

Subway and Times-Square-Underground isolate the rail model. Approximately 414 km refers to individual track centerlines, including parallel tracks. Elevations, tunnels, station details and connections are inferred. Waterworks, drainage and sewer contain mapped point inventories. Utility-Section isolates six indicative pipe runs on documented street segments near West 41st and 42nd Streets. Hide surface layers for the cutaway. There is no verified citywide buried pipe network.

## Technical checks and credits

All IFCs use IFC-Lite, IFC4X3_ADD2, metres, Z up, EPSG:32618 and IfcMapConversion at 585000 E, 4515000 N. Water is local Z zero. Vertical registration is approximate. Site-contained IfcBuildingElementProxy products use colored IfcTriangulatedFaceSet meshes. ObjectType records the layer. The model is intended for visualization. Some meshes are open. It is unsuitable for construction, navigation or excavation.

IFC-Lite parsed and decoded every city part and scene, and the combined interiors and their parts. The city sum is 27,408,677 triangles. Product ID sets exactly reconstruct both masters. The 1.37 GB city was checked by its export totals, STEP structure and exact part union. It was not decoded in a single WASM session. Chromium exercised both local splitters. SoHo validation found zero errors and one expected warning for absent storeys. See acceptance.log, IFC-readback.json, interiors.log, validation.json, SHA256SUMS and Interiors.sha256. Counts in modeling notes can precede removal of collapsed triangles at millimetre precision.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL](https://opendatacommons.org/licenses/odbl/1-0/). NYC Open Data, NYC Planning, NYC Parks, NYC DEP, NYC DOT, MTA and sources listed in References. Modified [Digital Reality Lab HSRD-100](https://huggingface.co/datasets/digitalrealitylab/HSRD-100) and [Metron3D Statue of Liberty 3D Scan](https://sketchfab.com/models/8e808365b5a6453497826b114b02f155), both [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the credits and accompanying source notes when sharing.
