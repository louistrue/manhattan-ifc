# Manhattan in IFC

**From the skyline to the subway platform.** A georeferenced model of Manhattan and its harbor, assembled from public maps, survey geometry and architectural references with [IFC-Lite](https://github.com/LTplus-AG/ifc-lite).

[**Download the city** · 1.67 GB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Connected.ifc)　/　[**Get the 74 parts** · 481 MB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/manhattan-parts.zip)　/　[**Try the Guggenheim** · 8 MB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/guggenheim.ifc)

![Midtown looking north to Central Park, rendered from the integrated model](docs/Midtown-review.png)

| IFC4X3 products | Triangles | Layers | Named storeys | Subway entrances |
| ---: | ---: | ---: | ---: | ---: |
| 244,350 | 33,987,235 | 68 | 1,201 across 21 buildings | 868 |

## Pick a starting point

Open one IFC in the [IFC-Lite viewer](https://www.ifclite.com/). Start with a small study if you’re on a laptop. The full city can be demanding even after it opens.

| Study | What to look for |
| --- | --- |
| [Empire State Building](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/empire.ifc) | Make a vertical section through the setbacks, two basements, numbered levels and estimated mast landings. |
| [Guggenheim](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/guggenheim.ifc) | Slice below the oculus to follow six turns of the spiral ramp. |
| [New York Public Library](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/nypl.ifc) | Look along the reading tables in the Rose Main Reading Room. |
| [Grand Central](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Grand-Central.ifc) · [Street to station](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Street-to-station.ifc) | Compare the concourse and the street entrances in two overlapping selections. |
| [Oculus to Fulton](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Oculus-Fulton.ifc) | Follow Dey Street east, then look west toward Brookfield Place. |
| [Liberty Island](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/liberty.ifc) · [Flight 1549](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Hudson-1549.ifc) | Inspect Fort Wood and the replica-derived sculpture, or open the separate 2009 Hudson reconstruction. |

## Three scales of the city

| Broadway at Broome Street | New York Public Library |
| --- | --- |
| ![Cast-iron storefront, shoppers and curb details](docs/AtGrade-review.png) | ![Reading lamps and painted ceiling of the Rose Main Reading Room](docs/Rose-review.png) |
| The storefront has 23 modeled display bays. The people and merchandise are staged. | Public plans and photographs informed the room. Furniture, murals and finish details are interpretations. |

| Fifth Avenue | Inside the rotunda |
| --- | --- |
| ![Guggenheim exterior and tower junction](docs/Fifth-Avenue-review.png) | ![Guggenheim ramp and skylight viewed from inside](docs/Rotunda-interior-review.png) |
| The first assembly left gaps at the roof and annex. We rebuilt the envelope around the ramp. | The spiral and the tower share a datum. [Read the repair notes](V2/Connected/Sources/gugfix.md). |

| Lower Manhattan | Under the street |
| --- | --- |
| ![Lower Manhattan and World Trade Center](docs/Lower-Manhattan-review.png) | ![Filtered transfer passages under the World Trade Center](docs/Dey-Street-review.png) |
| Earlier building shells and façade batches were trimmed where detailed replacements took their place. | Hiding grade reveals the Oculus and connecting passages. The underground alignments and depths are estimates. |

*These are renders from the model pipeline, including isolated detail studies. See [credits](NOTICE.md) for map and scan sources.*

## Split, combine or explore

1. **Open the master alone** for the entire scene. It includes a historical Flight 1549 vignette alongside the contemporary city.
2. **Federate parts** for a lighter scene. Extract the [parts archive](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/manhattan-parts.zip) and open `index.html`. All parts use the same projected origin. The seven study files overlap the parts.
3. **Make a custom IFC** with the [offline splitter](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Split.html). Open the downloaded HTML locally, select the original master and choose layers, a name or an area. **Present day** removes the aircraft. Custom selections group products at site level. Use the prebuilt parts or the exporter below to retain storeys.

## How we used IFC-Lite

The [TypeScript writer](V2/levels-writer.ts) uses IFC-Lite’s creator state for the project, units, placements and storeys. The [city writer](V2/fusion/city.mjs) streams colored tessellations into STEP, assigns stable product IDs and groups the floor stacks under individual buildings. Geometry uses `IfcTriangulatedFaceSet` in `IfcBuildingElementProxy`. The model is in metres, Z up, with an EPSG:32618 offset of 585,000 m east and 4,515,000 m north.

We reopened every part and study with the [IFC-Lite parser](verify.mjs) and [WASM geometry engine](wasm.mjs). We streamed the master’s product IDs and spatial relationships and compared them with the parts. All 244,350 products matched, each in exactly one part. These checks establish inventory and decoding coverage. They do not measure interactive frame rate.

[Build journal](docs/PROCESS.md) · [IFC checks](V2/Connected/Checks/readback.json) · [Source register](V2/Connected/Sources) · [All downloads and checksums](https://github.com/louistrue/manhattan-ifc/releases/tag/v2.0.0)

## Rebuild a selection

Download the [editable SQLite snapshot](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/manhattan-source-db.zip) and extract `city.sqlite` at the repository root. Python 3.10+ and Node.js 22+ are enough for this path. The bundled IFC-Lite writer is included.

```sh
python3 tools/export.py city.sqlite --list
python3 tools/export.py city.sqlite out/landmarks.ifc --layers empire,guggenheim
node verify.mjs out/landmarks.ifc
```

This selection contains **1,248 products**. Omit `--layers` for the entire city. See the [process notes](docs/PROCESS.md) for the difference between re-exporting and rebuilding from raw data.

## Test IFC-Lite with both projects

The [public QA corpus](qa/README.md) combines all 82 Manhattan and 17 Eiffel IFC files. Use the five-file smoke check for a quick readback, or verify all 99 downloads and compare each master with its parts. [Workflow runs](https://github.com/louistrue/manhattan-ifc/actions/workflows/ifc-qa.yml)

## Where the evidence ends

This is an architectural reconstruction. Private layouts, glass, street life, grades and underground clearances include estimates. The model has 880 platform connections. **[124 access IDs](V2/Connected/Checks/Access-review.csv)** need clearance review. The [utility study](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Utilities.ifc) illustrates one West 41st–42nd Street corridor. Do not use these meshes for navigation, construction or excavation.

**Credits and reuse** · [MPL-2.0 software](LICENSE) · [ODbL database and CC BY 4.0 artwork](NOTICE.md) · © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), NYC Open Data, MTA, Digital Reality Lab and Metron3D. See [NOTICE](NOTICE.md) for third-party rights and modifications.

**Another IFC-Lite study** · [The Eiffel Tower](https://github.com/louistrue/eiffel-tower-ifc) takes the same approach down to a single structure, its lifts and its foundations. [Explore the tower in 3D](https://louistrue.github.io/eiffel-tower-ifc/Explore.html).
