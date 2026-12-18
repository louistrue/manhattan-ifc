> Historical build notes. File links refer to earlier local exports. See the [current release](https://github.com/louistrue/manhattan-ifc/releases/latest).

# Manhattan landmark review

Use [the gallery](index.html) to open one of the 27 standalone IFC4X3 files. For tower floors, open the individual file in IFC-Lite and expand its building tree. Hide products named Exterior and Roofline or use a section plane. The exposed floor images use that filter. The [combined file](Landmarks.ifc) contains the same products grouped at site level. [Split.html](Split.html) reads that file locally and writes a new IFC-Lite selection by product name, map or layer. Map selection uses product centres. Long features can extend outside the rectangle.

These files replace overlapping geometry for standalone inspection. Loading the earlier city or public interiors alongside them will duplicate products and can mask rooms. The previously corrected [Empire State Building](../Interiors/empire.ifc) and [Guggenheim](../Interiors/guggenheim.ifc) remain separate. Optional [Oculus visitors](../Interiors/visitors.ifc) are also separate. The historic Flight 1549 and fleet are unchanged.

## What changed

The 14 towers now include 1,056 above-ground structural levels and two selected basement levels. The model estimates physical floor numbering and spacing from the [source register](Sources/levels.json), room heights, setbacks and observation levels. Individual JSON files in Sources give absolute scene elevations. Room names retain marketed floor numbers. These are colored tessellated proxies. Core layouts, mechanical bands, columns, podiums and the placement of double-height voids are schematic. Most tenant floors contain structure only. Highlights include room clearance at 3 WTC, a taller Steinway podium, a revised One Vanderbilt crown, openings at Edge and restored façade bands. The 1 WTC event interior moved down 5 m. Earlier camera positions can differ.

Read the [civic](Sources/civic.md), [hall](Sources/halls.md), [street](Sources/street.md) and [harbor](Sources/harbor.md) reports as component tests before final integration. The final build also splits the four cathedral roof valleys along their ridges, fits the Met survey envelope over the reconstructed rooms with an estimated roof clearance, and mounts the Duffy sign with a frame at the 2 Times Square survey shell. That second building is context only. The Times Square levels refer to One Times Square. Met entrances and exterior ornament remain approximate. The concourse collection contains partial mapped surfaces and selected enclosures. See [Liberty credits](Sources/liberty.md) for the adapted statue scan.

## Checks

IFC-Lite parsed each export. All 16,314 product GlobalIds in the 27 files form a disjoint union matching the combined file. IFC-Lite WASM decoded 6,976,762 triangles in the combined model. The [individual checks](Checks/summary.json) compare product triangle counts, bounding boxes and spatial membership. Every modeled tower storey contains deck geometry. There are 74 views of decoded geometry with custom lighting. A browser test exported 27 skylight products and IFC-Lite decoded 34,708 triangles from that selection. This review does not certify all intersections, watertight solids, circulation, structural capacity or as-built dimensions.
