# Building Manhattan, from ground to roof and back underground

[City and downloads](../README.md) · [Published geometry](https://github.com/louistrue/manhattan-ifc/releases/tag/v2.0.0) · [References by subject](../V2/Connected/Sources)

The first question was how to keep a street corner, a tower and a subway entrance in the same place as the model grew. We agreed on one projected origin and a shared geometry record. That let parallel modeling teams work on individual buildings, bridges, street detail, people and transit without having to move their results by eye.

## 01 · Establish the island

We compared the [NYC footprint inventory](https://data.cityofnewyork.us/d/5zhs-2jue) with the [NYC 3-D Building Model](https://data.cityofnewyork.us/d/tnru-abg2). We tested city identifiers, footprint overlap and height agreement before accepting surveyed geometry. Of 45,167 initial records, 42,874 used survey geometry and 2,293 started from footprints. Later passes replaced some of these buildings. The [base notes](../V2/Connected/Sources/base.md) record those differences.

We projected sources to UTM zone 18N and subtracted 585,000 m east and 4,515,000 m north. The model keeps metre-scale geometry near a local origin. IFC-Lite records how to restore the projected coordinates. Elevations come from a shared interpolated terrain model. The harbor surface is local Z zero.

![Lower Manhattan and its waterfront](Lower-Manhattan-review.png)

## 02 · Work at street scale

A building inventory gets the block pattern right, but it tells you very little about the last few metres of an approach. We picked Broadway and Broome as a close-up test. A [storefront generator](../V2/atelier/generate_atelier.py) fills 23 bays. A [pavement pass](../V2/pavement/generate.py) adds tactile panels, ramps and cast hardware. The [scan pipeline](../V2/scanbank/generate.py) reduces dressed human scans to colored faces for a viewer that can display IFC surface colors without a texture atlas.

| Façade and displays | Pedestrian view |
| --- | --- |
| ![Broadway façade](Arcade-review.png) | ![Broadway street detail](Walkers-review.png) |

Those scenes are staged. The street files retain the distinction between mapped inventory and inferred lane offsets, furniture details and individual placements. [Street sources](../V2/Connected/Sources/street.md) · [Scan credits](../V2/Connected/Sources/scans.md)

## 03 · Let visual inspection challenge the data

The first Empire State interior had public destinations separated by empty vertical space. The initial Guggenheim passed triangle checks while its roof visibly floated above a gap. These two failures changed the acceptance process.

- At the [Empire State Building](../V2/Connected/Sources/empire.md) we added 102 numbered levels and two basements, matched the observatories to elevation anchors and labeled estimated mast landings separately. A modeled plate does not imply a surveyed tenant plan.
- At the [Guggenheim](../V2/Connected/Sources/gugfix.md) we rebuilt the annular roof and clerestories and enclosed the connection to the tower around the existing ramp. We compared roof, east, street and interior views.
- We then audited [tower levels](../V2/audit/levels.json), [civic envelopes](../V2/audit/civic/notes.md), [public halls](../V2/audit/halls/notes.md), [street landmarks](../V2/audit/street/notes.md) and [harbor structures](../V2/audit/harbor/notes.md).

![Guggenheim roof and tower junction after the envelope pass](Roof-junction-review.png)

## 04 · Merge and cut openings

The [assembly script](../V2/fusion/base.py) replaces nine older building shells and screens out 34,441 obsolete façade triangles by centroid. The [cutting pass](../V2/fusion/cuts.py) retriangulates surfaces around building and portal masks. The [door pass](../V2/fusion/doors.py) tests six sightlines through each of 15 tower entrances. Those rays check the façade opening only.

Public MTA data locate tracks and entrances in plan. We inferred levels and paths, checked the connections against the model and retained the flags. We cut 800 openings, excluding 51 indoor passage easements and 17 rising entrances. The [surface check](../V2/Connected/Checks/surface.json) tested a 10 mm inset. Eleven Midtown and two downtown links required a separate cutting pass over 432 walking patches.

| Access geometry | A schematic utility branch |
| --- | --- |
| ![Port Authority approach](Access-review.png) | ![Water main and hydrant](Branch-review.png) |

Of 868 access IDs, 112 flagged the wider rail envelope on new routes and 98 on retained geometry. The groups overlap, giving [124 distinct IDs](../V2/Connected/Checks/Access-review.csv). Seven retained approaches reach the narrow rail-height band. Search an ID in the IFC and compare its [path record](../V2/Connected/Checks/evidence.jsonl) with the [test definition](../V2/Connected/Sources/access.md). Four [utility runs](../V2/Connected/Sources/utility.md) use published project extents and nominal diameters. Their connections and burial depths are illustrative.

## 05 · Author, split and read back through IFC-Lite

The team used [IFC-Lite source at 7767348](https://github.com/LTplus-AG/ifc-lite/tree/77673481c8441219a386a1fdfea6e6c8ccc861e3). The [writer source](../V2/levels-writer.ts) and [multi-building adaptation](../V2/fusion/writer.py) produce the [bundled writer](../V2/fusion/city.mjs). It spools STEP records to disk to avoid building a gigabyte-scale JavaScript string. Each product key seeds a stable IFC GlobalId. The [offline splitter](../V2/browser.ts) uses byte ranges from the original master to retrieve only the geometry selected in the browser. A re-export has a different byte layout and needs its own index.

The [readback script](../V2/fusion/check.py) compares parser counts, WASM mesh counts, triangle totals and spatial containment. The 74 parts form a disjoint inventory. The seven studies are overlapping subsets. The master was streamed for structural and inventory checks. [Results by file](../V2/Connected/Checks/readback.json)

## Reproducing a model

The supported entry point is the published SQLite snapshot and [tools/export.py](../tools/export.py). It opens the database read-only. The geometry table stores the product key, layer, bounds, triangle count and a JSON packet containing layer, key, name, RGB hex string, XYZ vertices and zero-based triangle indices. The storeys table joins by product key. The exporter appends building and storey information before passing each line to Node.

```sh
python3 tools/export.py city.sqlite out/transport.ifc --layers metro,stations,portals,access,midtown,downtown
python3 tools/export.py city.sqlite out/city.ifc
node verify.mjs out/transport.ifc
```

For a geometry check, set IFC_WASM_DIR to an installed IFC-Lite WASM package directory containing ifc-lite.js and ifc-lite_bg.wasm, then run `node wasm.mjs out/transport.ifc`. Use individual parts for the JavaScript checks. The master exceeds the single-string limit.

The root scripts record the first generation. V2 contains scene-specific generators, extension contains the tower studies, audit contains the subsequent repairs and fusion combines them. The full research pipeline used separate source snapshots, Python environments, compiled clipping helpers, an IFC-Lite source checkout and intermediate databases. The historical scripts document that work and retain some local build assumptions. Reacquiring every original input is a separate undertaking. Raw scans, reference photographs, machine-specific deployment scripts, caches and old superseded IFC editions are excluded. Re-exporting the released database requires none of those inputs.

[Licensing and attribution](../NOTICE.md) · [Limitations](../V2/Connected/README.md)

## Looking for errors in motion

The initial film passed a decode check and a review of the cuts. It still showed moving stripes across Broadway. Pausing on one frame hid the failure. In the next cut the renderer subtracted the camera origin in double precision before handing coordinates to the GPU, narrowed the depth range and disabled shadow maps on three problem shots. That last change flattened the sidewalk lighting.

For the [Skyline cut](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Skyline.mp4) the Mac rendered the street views at four times delivery resolution on each axis. Reviewing the harbor dolly revealed the far edge of the water, so a second pass extended the backdrop just below the modeled surface. The city IFC contains the original water geometry. The 57-second cut shares the [Stable cut’s](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Stable.mp4) audio packets.

Across the 200 frames of Broadway and Passers, the review counted local brightness peaks and troughs. A hit required a difference of at least five luma levels from both neighboring frames in the same direction, with those frames within seven levels of each other and four spatial neighbors within fourteen levels of the center. The Skyline run reported 36.2% and 57.6% fewer hits than the first film and 3.5% and 2.0% more than Stable, respectively. Fine moving details also register. A clean decode, or a lower score for a whole shot, cannot rule out visible shimmer on an individual seam.

[Render scripts and reproduction](../V2/skyline/README.md) · [Independent IFC release checks](https://github.com/louistrue/manhattan-ifc/actions/runs/50472221860)
