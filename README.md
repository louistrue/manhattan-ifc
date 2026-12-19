# Manhattan in IFC

[![Midtown looking north to Central Park, rendered from the integrated model](docs/Midtown-review.png)](https://github.com/louistrue/manhattan-ifc/releases/tag/v2.0.0)

**[Download Manhattan · 1.67 GB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Connected.ifc)**　·　[74 parts · 481 MB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/manhattan-parts.zip)　·　[Try the Guggenheim · 8 MB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/guggenheim.ifc)　·　[Open IFC-Lite](https://www.ifclite.com/)

I wanted to fly over Manhattan, pick a corner on Broadway, look into a shop window and follow a staircase down to the subway. Could all those scales live in the same IFC?

**I wrote no code.** I directed the project in T3 Code, opened the results in IFC-Lite and sent screenshots back when the geometry looked wrong. Codex agents researched the references, wrote the generators, built the model and checked the exports. In a second T3 thread, I asked another team to take the same idea down to the nuts and bolts of the [Eiffel Tower](https://github.com/louistrue/eiffel-tower-ifc).

| IFC4X3 products | Triangles | Layers | Named storeys | Subway entrances |
| ---: | ---: | ---: | ---: | ---: |
| 244,350 | 33,987,235 | 68 | 1,201 across 21 buildings | 868 |

**2 h 39 min 33 s elapsed** · 40 delegated runs · 836,198 output tokens

<details>
<summary>Time and token breakdown · 18 December 2026</summary>

The main T3 thread took six runs to model and check the release. Elapsed time includes waits and review between the first request and the completed model. Delegated runs overlapped. The Manhattan and Eiffel threads finished modeling within 21 seconds of each other.

| Work | Input tokens | Of which cached | Output tokens |
| --- | ---: | ---: | ---: |
| Main thread · GPT-6.3 Astra | 88,304,936 | 87,308,555 | 206,314 |
| 40 delegated runs · GPT-6.2 Sol | 76,770,546 | 73,725,894 | 629,884 |
| **Modeling and checks** | 165,075,482 | 161,034,449 | 836,198 |
| Publication, separate · 10 min 03 s | 7,969,277 | 7,917,018 | 21,784 |

We summed the usage recorded for each Codex turn in T3. Repeated context accounts for much of the input. Cached tokens are already included in input, and reasoning tokens in output. The records contain no billed amount. Later QA, documentation and video work are excluded.

</details>

## One origin for forty assignments

The first decision was how to split the work. The coordinating agent gave each team a shared local origin, a terrain height and a simple way to return colored triangles. That meant a team working on the Brooklyn Bridge could place its towers while another built the subway below Midtown. The [build journal](docs/PROCESS.md) shows how the agents matched 42,874 of the first 45,167 building records to survey geometry.

```mermaid
flowchart LR
  A[NYC maps and surveys] --> B[Shared coordinates]
  B --> C[Blocks and landmarks]
  B --> D[Streets and people]
  B --> E[Transit and utilities]
  C & D & E --> F[(City database)]
  F --> G[IFC-Lite export]
  G --> H[Open and inspect]
  H -->|Correct the generator| F
```

### The skyline worked. The sidewalk gave it away.

At street level I kept seeing the same surfaces and unconvincing people. We used Broadway and Broome as a test. The agents filled 23 storefront bays, modeled vault grilles and tactile paving, and converted ten clothed pedestrian scans into patches of IFC color. Zoom in on the figures and you can see the folds in their clothes.

| [![Cast iron storefronts on Broadway](docs/Arcade-review.png)](V2/atelier/generate_atelier.py) | [![Pedestrians and shop displays](docs/Walkers-review.png)](V2/scanbank/generate.py) |
| --- | --- |
| [Inside the shop windows](V2/atelier/atelier.md) | [How the scans became colored faces](V2/scanbank/scans.md) |

### The screenshots that changed the build

Opening the landmarks separately exposed two mistakes. The Empire State Building had detailed public rooms with most of the floors missing between them. At the Guggenheim, I could see into the building through gaps between the rotunda and the annex. Both files had passed mesh checks.

The agents built 102 numbered levels and two basements for the Empire State Building, treating levels 87–101 as estimated mast landings. They rebuilt the Guggenheim envelope around the ramp. Then I asked for the same inspection across the other landmarks. That led to changes ranging from floor stacks to bridge bearings.

| [![Repaired Guggenheim roof and annex connection](docs/Roof-junction-review.png)](V2/Connected/Sources/gugfix.md) | ![Guggenheim ramp and skylight from the rotunda](docs/Rotunda-interior-review.png) |
| --- | --- |
| The junction that was open in the first version. | The same roof from the ramp below. |

### Making the parts meet

The final pass brought the street, entrances and platforms into one model. The agents cut openings in the terrain, connected access points to platforms and checked passage endpoints against existing floors. A connection can touch both floors and still have a clearance problem. The [review list](V2/Connected/Checks/Access-review.csv) keeps those cases visible.

| ![Lower Manhattan and the World Trade Center](docs/Lower-Manhattan-review.png) | ![Connecting passages exposed below the World Trade Center](docs/Dey-Street-review.png) |
| --- | --- |
| Lower Manhattan above grade. | The Oculus and Dey Street with the ground hidden. |

*Images come from the modeling pipeline, including isolated studies. [Map, survey and scan credits](NOTICE.md).*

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
