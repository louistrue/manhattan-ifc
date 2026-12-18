# Manhattan · Connected

Open index.html for the illustrated file list. Start with Scenes/Oculus-Fulton.ifc for the east–west transfer or Scenes/Street-to-station.ifc for a street section. Use a section plane in IFC-Lite to see through the roof, street or station floors. The model uses metres, Z up and EPSG:32618 with a shared origin at 585000 E, 4515000 N.

## Choose one assembly

* Manhattan-Connected.ifc includes the contemporary city and a historical US Airways Flight 1549 reconstruction on the Hudson. Ships, pedestrians and traffic are staged. The file is large and requires substantial memory.
* Parts contains the same products, divided by subject with seven separate façade bands. Federate the desired files with shared coordinates. Omit flight.ifc to keep the contemporary city. Storey assignments are available for 21 buildings. Other elements, including some detailed interiors, sit at site level.
* Scenes contains overlapping selections from the same model. An entire object is retained if its bounds intersect the district, so some extend outside the study area. Avoid loading scenes on top of the master or corresponding parts.
* Split.html works offline in a modern browser. Select the supplied master, choose a preset or layers and optionally filter by name or area. Custom exports preserve product identities and use site grouping. Choose Parts for full storey grouping. Selections can omit connecting objects.
* Earlier V2 exports and standalone landmark reviews overlap this edition. Load this edition separately.

## What connects

The city incorporates revised landmark shells and interiors, floor stacks, the Guggenheim replacement, Liberty Island, bridge corrections, the harbor, street detail and the subway. Nine older building shells were removed. A centroid filter removes competing façade details. Fifteen towers have inferred street thresholds and approaches. Six rays per entrance tested the façade opening only. An opening does not establish a walkable route through the lobby and up the tower. Floors include reconstructed plates, cores and estimated mast landings. Many private rooms and exact floor heights remain unknown.

Eleven Midtown links serve the Grand Central and Penn–Moynihan complexes separately. Two downtown links connect Fulton Center, the Oculus and Brookfield Place. West Street paving stands in for the Brookfield pavilion landing. The model trims selected overlapping layers through 2.28 m above 432 walking patches. This operation excludes running rail, utilities and many fittings. It cannot certify headroom or a continuous accessible path.

The 868 mapped accesses connect to 880 modeled platform destinations. The 800 grade openings exclude 51 indoor passages and 17 rising entrances. Projected surface checks found no residual overlap in the five tested grade layers with a 10 mm inset. Track XY, entrance locations and public maps constrain the model. Paths, depths, track sections, stairs and platform placement are schematic.

**124 access IDs need review.** Search the IFC by the MTA ID in Checks/Access-review.csv. Of these, 112 flag the wider modeled rail envelope on new paths and 98 on retained flights or shafts, with overlap. Seven retained approaches reach the rail-height band. No new path sampled in that narrow band. A flag indicates proximity in an estimated model. See Sources/access.md for thresholds and Checks/evidence.jsonl for all paths. The routes are static geometry. Do not use this model for navigation, engineering, excavation or emergency planning.

The West 41st–42nd Street example has four continuous utility runs and five branches touching three mapped hydrants and two catch basins. Other hydrants, grates and outfalls are mapped inventories. No citywide buried network is implied. Published corridor extents and nominal diameters inform this example. Alignments, depths and service connections are illustrative.

## Evidence

Checks/readback.json lists IFC-Lite parser and geometry results by part and scene. The master was checked by streaming its product IDs, containment and storey relationships and comparing the inventory with the parts. Views are renders of the assembled mesh database. They show selected layers and angles. They do not constitute a full viewer walkthrough. Geometry is colored tessellation carried by IfcBuildingElementProxy. It does not encode operational transit or hydraulic connectivity.

Sources collects the individual modeling notes. Some describe earlier components and refer to intermediate files in the generator workspace. The integration and clearance reports here describe the combined edition. Map data include NYC Open Data, MTA and © OpenStreetMap contributors (ODbL, https://www.openstreetmap.org/copyright). See scans.md and liberty.md for scan attribution and licenses.
