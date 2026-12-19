# Manhattan in IFC

[![Midtown looking north to Central Park, rendered from the integrated model](docs/Midtown-review.png)](https://github.com/louistrue/manhattan-ifc/releases/tag/v2.0.0)

**[▶ Manhattan · 57-second film · 1080p MP4](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Skyline.mp4)**　Start at Liberty Island, pass beneath the ribs of the Oculus and finish over both rivers. The final camera move pulls back from the Guggenheim skylight to the city around it.

**[Latest city · 42nd Street edition · ZIP](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-42nd.zip)**　The Skyline city with Grand Central’s revised clock and sculpture. [Open just the terminal](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Grand-Central-Clock.ifc).

**[Skyline edition · 1.69 GB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Skyline.ifc)**　252,414 products. Or download [21 separate landmarks · 79 MB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Skyline-Landmarks.zip). Add [façade and roof files](#the-blank-walls) for street detail. Choose one city base to avoid overlapping surfaces.

**[Original Manhattan · 1.67 GB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Connected.ifc)**　·　[74 parts · 481 MB](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/manhattan-parts.zip)　·　[Try the revised Guggenheim](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Guggenheim-Rotunda.ifc)　·　[Open IFC-Lite](https://www.ifclite.com/)

I wanted to fly over Manhattan, pick a corner on Broadway, look into a shop window and follow a staircase down to the subway. Could all those scales live in the same IFC?

**I wrote no code.** I directed the project in T3 Code, opened the results in IFC-Lite and sent screenshots back when the geometry looked wrong. Codex agents researched the references, wrote the generators, built the model and checked the exports. In a second T3 thread, I asked another team to take the same idea down to the nuts and bolts of the [Eiffel Tower](https://github.com/louistrue/eiffel-tower-ifc).

| IFC4X3 products | Triangles | Layers | Named storeys | Subway entrances |
| ---: | ---: | ---: | ---: | ---: |
| 244,350 | 33,987,235 | 68 | 1,201 across 21 buildings | 868 |

[Making the city](#how-we-built-it-in-t3-code)　·　[Photo comparisons](#why-the-roofs-missed-the-walls)　·　[Landmark downloads](#pick-a-starting-point)　·　[Custom exports](#split-combine-or-explore)　·　[IFC-Lite checks](#how-we-used-ifc-lite)

## How we built it in T3 Code

**2 h 39 min** from the first brief to the connected model on 18 December 2026. I could ask for a change at one intersection while other agents worked on the rest of the island. The hard part was making their pieces fit.

| Codex model | Responsibility | Uncached input | Cached input | Output |
| --- | --- | ---: | ---: | ---: |
| **GPT-6.3 Astra** | Coordinated the build, matched survey data, integrated the layers and checked IFC exports | 996,381 | 87,308,555 | 206,314 |
| **GPT-6.2 Sol** | Built and repaired landmarks, streets, harbor and underground systems across 40 delegated runs | 3,044,652 | 73,725,894 | 629,884 |
| **Total tokens** | | **4,041,033** | **161,034,449** | **836,198** |

*98% of input was cached as the agents reused context. T3 recorded tokens across overlapping runs, including reasoning in output. Time and tokens cover modeling and checks through integration. Publishing took another 10 minutes.*

## Why the roofs missed the walls

The city publishes both [building footprints](https://data.cityofnewyork.us/d/5zhs-2jue) and a [3D building survey](https://data.cityofnewyork.us/d/tnru-abg2). In theory, a roof from one should sit over the outline from the other. When Astra compared them, the mismatch kept pointing in the same direction. The team shifted the survey **13 cm west and 92 cm north**. At skyline scale you would never see it. At a shop entrance, a metre can put the door on the wrong side of the wall.

| Lower Manhattan from a helicopter · 2014 | The assembled city |
| --- | --- |
| ![Phil Dolby’s helicopter view across the Hudson toward One World Trade Center](docs/reality/sky/lower-manhattan-helicopter.jpg) | ![One World Trade Center and the waterfront from the model](docs/Lower-Manhattan-review.png) |
| [Phil Dolby · CC BY 2.0](docs/reality/sky/notes.md) | Find the spire, then follow the shorter towers between it and the Hudson. |

The photographer was farther west and closer to the horizon than the model camera. It also catches an earlier city, when the Oculus was still under construction. We selected these comparison photographs after the build to check form and proportion. The aircraft photograph below also served as a modeling reference. The links in the text take you to the records the agents used to build the geometry.

Astra checked identifiers, plan overlap and height before accepting each survey match. Of the initial 45,167 buildings, 42,874 took their geometry from the survey and 2,293 started with footprints. The [height comparison](V2/Connected/Sources/base.md) still showed a median absolute difference of 1.23 m. A mechanical penthouse can be higher than the roof listed in the inventory.

## A park with most of its trees missing

The [NYC Parks inventory](https://data.cityofnewyork.us/d/hn5i-inap) and [OpenStreetMap](https://www.openstreetmap.org/copyright) gave us **1,553** individual trees inside Central Park in this pass. The [Conservancy’s fall foliage map](https://assets.centralparknyc.org/media/images/CPCWeb_Downloadablemaps_2022_CPFallFoliageMap_Final.pdf) describes roughly **18,000**. How much of that gap should a model fill?

**Mapped trees** · Each rust-colored dot is a trunk in the park inventory layer. South is to the left.

![1,553 mapped Central Park tree positions](docs/reality/park-inventory.svg)

**With the canopy layer switched on** · Green marks the 15,170 positions the generator inferred. Look for the reservoir and the open lawns.

![The same mapped positions together with inferred trees](docs/reality/park-combined.svg)

The [generator](canopy.py) favored mapped woodland, kept clear of water, lawns, paths and buildings, and rejected points too close to another tree. Keeping those positions in their own layer lets you turn the guesswork off. The dots come from the [actual trunk geometry](tools/park_comparison.py). The map uses NYC Parks data and © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).

## What the skyline hid

Broadway and Broome became our street test. I kept seeing repetitive surfaces and people who looked wrong. Sol agents filled 23 shop bays, modeled the grilles underfoot and converted ten clothed adult scans from [Digital Reality Lab](V2/Connected/Sources/scans.md) into meshes. They sampled the clothing and skin textures into 32 colors per figure so the folds still read in an IFC viewer without a texture atlas.

| The corner | A few steps closer |
| --- | --- |
| [![Cast iron storefronts on Broadway](docs/Arcade-review.png)](V2/atelier/atelier.md) | [![Pedestrians and shop displays](docs/Walkers-review.png)](V2/scanbank/scans.md) |

The people are staged. So are the displays. The [street records](V2/Connected/Sources/street.md) locate crossings and furniture, but no database told us who was walking past a shop at that instant.

## Two files that passed the checks and still looked wrong

I opened the Empire State Building on its own. The lobby and observatories were there, but most of the floors between them were missing. At the Guggenheim I could see into the museum through the roof junction. I sent screenshots back to the Manhattan thread.

For the Empire State Building, the agents worked from [1929 leasing plans](https://old.skyscraper.org/EDUCATION/lesson_plans/DBQ%20sheets/dossier2_student_p1.pdf#page=7), a [historic elevation](https://old.skyscraper.org/Pics/towertube/TT2_Part1.pdf) and the [owner’s observatory heights](https://www.esbnyc.com/visit/faq). They cut plates to fit the setbacks and left room for the core. The [result](V2/Connected/Sources/esbstack.md) has two basements and 102 numbered levels. Levels 87–101 are estimated mast landings. Try a vertical section through [the tower](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/empire.ifc).

### Where two eras of the Guggenheim meet

The first repair closed the hole in the roof. Then I compared the two pictures and spotted a much bigger problem. We had made the small cylindrical building on the corner look like a stack of glass rings. Look at the photograph. The lower curve is solid, a square terrace projects across the glass, and a dark rim sits above it.

The [revised museum IFC](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Guggenheim-Rotunda.ifc) follows the [National Register description](https://s3.amazonaws.com/NARAprodstorage/lz/electronic-records/rg-079/NPS_NY/05000443.pdf#page=5) and [photographs from several directions](docs/audit/guggenheim.md). Count the four strips of glazing in the limestone tower. We had five. The corner, the terrace and the roofline are still estimates. The standalone view omits the surrounding street.

| Fifth Avenue · photograph | Rebuilt envelope |
| --- | --- |
| ![Guggenheim Museum from Fifth Avenue](docs/reality/architecture/guggenheim-fifth-avenue.jpg) | ![Modeled Fifth Avenue entrance, rotunda and annex](docs/Fifth-Avenue-review.png) |
| [Ajay Suresh · CC BY 4.0](docs/reality/architecture/notes.md) | Look at the projecting corner of the terrace above the curved glass. |

Even after the first rebuild, the round corner looked too small. The clue was the shadow beneath it. We scaled the [renovation section and plan, figures 27 and 28](https://architecture-history.org/library/AJ/Frank%20Lloyd%20Wright%27s%20Guggenheim%20Museum.pdf#page=18) against the annex. They suggest a drum about 15–16 m across, projecting roughly 1.7–2 m beyond the wall at the sidewalk. The old model gave it just 25 cm of overhang. The new drum is 16 m across with a 1.82 m projection. Those are our drawing estimates. The [museum’s own 48 ft dimension](https://artsandculture.google.com/story/wAUxLGZeShvfKw) leaves the measured face unspecified.

The [construction section](https://cdnassets.hw.net/cb/87/9a3502ae41a9bdeae153b892bad0/frank-lloyd-wright-27s-guggenheim-museum-tcm45-339863.pdf#page=4) gave the ramp an 11-foot rise per turn. It could tell us where the spiral should end. It couldn’t show how Wright’s building would meet the [1992 addition](https://www.gwathmey-siegel.com/2013/08/solomon-r-guggenheim-museum-2/) decades later.

| Looking up from the rotunda | Looking up in the model |
| --- | --- |
| ![Sol Robayo’s photograph up the winding ramps toward the skylight](docs/reality/architecture/guggenheim-rotunda.jpg) | ![Modeled ramp and radial skylight](docs/Rotunda-interior-review.png) |
| [Sol Robayo · CC BY 2.0](docs/reality/architecture/notes.md) | Six pairs of dark ribs turn back on themselves around the central hub. |

Look inside the left and right U-shaped ribs. The two thin rods cross **inside each U**. We had put all six crosses one bay over. Counting the [169 panes](https://www.guggenheim.org/audio/track/description-of-the-contemplation-space-on-rotunda-level-6) missed that error. A GPT-6.2 Sol agent measured the photo and GPT-6.3 Astra rebuilt the ties and glazing bars, then tested camera positions until the central hub sat 45.5% across and 15% down the frame. The nearest ramp now enters from the right. You can still see differences in its thickness, the square grilles and the distribution of light.

The repair kept the survey’s tower orientation, set the roof from the ramp and skylight, and rebuilt the connection between them. The last two incline runs are estimates. [See the repaired junction from above](docs/Roof-junction-review.png) or [inspect the repair notes](V2/Connected/Sources/gugfix.md).

I asked the team to check the other landmarks too. One recurring problem was an old shell occupying the same space as its replacement. The agents removed overlapping geometry and checked entrances and roof heights before putting the interiors back in the city.

## A tower can have the right height and the wrong footprint

From across the Hudson the upper floors of 4 World Trade Center almost disappear into the sky. A [tenant plan](https://inspireworkspace.com/wp-content/uploads/2021/02/4-WTC-Office-74.pdf#page=1) and [leasing sheets for levels 57 and 58](https://www.nmrk.com/properties/4-world-trade-center-new-york-lease) let us see what changes. Align the southeast tip and the two small notches. One corner moves almost halfway across the north edge. The orange wedge below is the space that opens up.

[![Typical and upper floor outlines for 3 and 4 World Trade Center. Orange marks the setbacks.](docs/reality/wtc-plates.svg)](docs/audit/wtc-plans.md)

Next door, [RSHP’s terrace heights](https://rshp.com/projects/office/3-world-trade-center/) put the south setback first and the north one 66 m higher. We rebuilt both towers from the [traced outlines](docs/audit/wtc-plans.md). The generator checks the area at two heights in 4 WTC. About three quarters of the lower floor remains upstairs. The terrace elevation there is still estimated.

[![Fifteen separately framed renders of the revised towers](docs/skyline.jpg)](V2/skyline/README.md)

Each tower is framed separately. Look for the five open bands at 432 Park Avenue in the center, the slender shaft above the shorter villa at 220 Central Park South at top right, and the pair of World Trade Center towers at bottom right. The [uptown dimensions](docs/audit/uptown-controls.md) and [historic crown notes](docs/audit/crown-controls.md) explain where photographs and plans left gaps.

## Six o’clock on 42nd Street

A close view from across 42nd Street caught a piece of the old sculpture sticking through the bottom of the dial. We rebuilt the clock around its [13-foot diameter](https://culturenow.org/site/hercules-mercurius-and-minerva), laid out the glass, rays, hands and Roman numerals, then fitted the figures around the stone rim.

| Glory of Commerce in 2014 | 42nd Street edition |
| --- | --- |
| ![Mercury above the clock, with Hercules and Minerva](docs/reality/architecture/commerce.jpg) | ![The reconstructed group and dial from the street](docs/Clock-review.png) |
| [Acediscovery](https://commons.wikimedia.org/wiki/File:Glory-of-Commerce-statue-Grand-Central-New-York-2014.jpg) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | [Grand Central IFC](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Grand-Central-Clock.ifc) · [How to rebuild it](V2/skyline#grand-central-on-42nd-street) |

One photograph gave us the silhouette of Mercury’s wings and the stone shading. It left the backs of the figures hidden. We modeled the group as a shallow relief, estimated its depth and mirrored part of the cropped pediment. The film and the 21-landmark archive predate this exterior correction. The film goes inside the terminal.

## How long is a reading room?

The first [library model](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/nypl.ifc) had nine high windows facing Bryant Park from inside and thirteen from outside. Two scripts had divided up the same wall independently. The [revised Schwarzman Building IFC](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/NYPL-Study.ifc) places the openings on nine matching axes. The end wall shows what the plan alone missed. Zoom in to see the stone courses, projecting keystone and dentils beneath the pediment.

| Rose Main Reading Room · photograph | Model from the central aisle |
| --- | --- |
| ![Reading tables, lamps and arched windows in the New York Public Library](docs/reality/architecture/nypl-rose-room.jpg) | ![Rose Main Reading Room’s tables, aisle and painted ceiling in the model](docs/Rose-review.png) |
| [Nan Palmero · CC BY 2.0 · cropped](docs/reality/architecture/notes.md) | Follow the aisle to the paired doors, timber pediment and blind arch. |

The [1911 plans](https://www.usmodernist.org/NYA/NYA-1911-05.pdf#page=11) put the reading halls on the same axis as the catalog room. The [landmark designation report](https://s-media.nyc.gov/agencies/lpc/lp/2592.pdf) supplied the scale, **297 feet long, 78 wide and 52 high**. The agent modeled 18 chandeliers and kept the sightline through the central opening clear. The [room notes](V2/nypl/nypl.md) explain which details, down to book colors and lamp spacing, were invented.

The comparison views show the [Skyline edition](V2/skyline/README.md). The original Connected release preserves the earlier geometry. [Rebuild the studies](V2/detail/README.md) or inspect the remaining [civic landmark](docs/audit/civic.md) and [tower](docs/audit/towers.md) discrepancies. Some street-level panoramas led inside the wrong building. The notes identify where published photographs or drawings supplied the evidence instead.

## A scan, a map and an accident report

| Liberty Island · 2011 | The island in the model |
| --- | --- |
| ![Liberty Island showing both docks and Fort Wood](docs/reality/sky/liberty-island-aerial.jpg) | ![The modeled fort, docks, museum and statue](docs/Island-review.png) |
| [Sidvics · CC BY-SA 3.0](docs/reality/sky/notes.md) | Compare the points of Fort Wood and the two piers. The model includes the newer museum. |

The most detailed shape on the island came from a much smaller object. The agent found [Metron3D’s scan of a physical replica](https://sketchfab.com/models/8e808365b5a6453497826b114b02f155), removed its base and scaled the figure to the [National Park Service’s 46.05 m](https://www.nps.gov/stli/learn/historyculture/statue-statistics.htm). The star fort and pedestal drew on the [Library of Congress engineering record](https://www.loc.gov/item/ny1251/). [LiDAR and map data](V2/Connected/Sources/liberty.md) put the ensemble on the island. The scan preserves folds and fingers, along with any differences between the replica and the original.

Farther up the Hudson, I asked for a moment in time. The team needed two very different kinds of evidence.

| N106US before the accident | Flight 1549 just after contact |
| --- | --- |
| ![The actual dark-blue US Airways Airbus N106US in flight](docs/reality/N106US.jpg) | ![Reconstruction of N106US ditching in the Hudson](docs/reality/Hudson-review.png) |
| [Colin Brown Photography · CC BY 2.0 · Commons crop](https://commons.wikimedia.org/wiki/File:N106US_-_Airbus_A320-214_-_US_Airways_(cropped).jpg) | Compare the red stripe, flag on the tail and registration behind the wing. |

The photograph settled the paint scheme. [Page 19 of the NTSB performance study](https://www.exosphere3d.com/pubwww/pdf/flight_1549/ntsb_docket/431658.pdf#page=19) placed first contact at 15:30:43 EST with a true heading of 209.9°. The [accident report](https://www.ntsb.gov/investigations/AccidentReports/Reports/AAR1003.pdf) describes the missing left engine. The [model](V2/Connected/Sources/flight.md) advances the aircraft 19 m along its track and estimates the pitch, immersion and spray. That short interval is an interpretation. Choose **Present day** in the splitter to remove it.

## The last test was underground

The [MTA track network](https://data.ny.gov/d/dyuj-5if7) gives horizontal alignments. The [entrance inventory](https://data.ny.gov/d/i9wp-a4ja) gives points on the street. Neither describes every turn a passenger takes between them. The agents used [station plans](https://esd.ny.gov/sites/default/files/app_s.4_transit_analysis_fgeis_final.pdf) where available, cut the terrain at entrances and tested whether the new passages actually met the existing floors.

| At an entrance | Beneath the World Trade Center |
| --- | --- |
| ![Access geometry with the ground hidden](docs/Access-review.png) | ![Oculus and Dey Street passages isolated below grade](docs/Dey-Street-review.png) |

All 868 mapped accesses have modeled links. A stair can reach a platform and still pass too close to a track. That is why the [124 access IDs needing clearance review](V2/Connected/Checks/Access-review.csv) are part of the release.

## Pick a starting point

Open one IFC in the [IFC-Lite viewer](https://www.ifclite.com/). Start with a small study if you’re on a laptop. The full city can be demanding even after it opens.

| Study | What to look for |
| --- | --- |
| [Empire State Building](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/empire.ifc) | Make a vertical section through the setbacks, two basements, numbered levels and estimated mast landings. |
| [Guggenheim](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Guggenheim-Rotunda.ifc) | Slice below the oculus to follow six turns of the spiral ramp. |
| [New York Public Library](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/nypl.ifc) | Look along the reading tables in the Rose Main Reading Room. |
| [Grand Central](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Grand-Central-Clock.ifc) · [Street to station](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Street-to-station.ifc) | Compare the concourse and the street entrances in two overlapping selections. |
| [Oculus to Fulton](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Oculus-Fulton.ifc) | Follow Dey Street east, then look west toward Brookfield Place. |
| [Liberty Island](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/liberty.ifc) · [Flight 1549](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Hudson-1549.ifc) | Inspect Fort Wood and the replica-derived sculpture, or open the separate 2009 Hudson reconstruction. |

## Split, combine or explore

1. **Open the master alone** for the entire scene. It includes a historical Flight 1549 vignette alongside the contemporary city.
2. **Federate parts** for a lighter scene. Extract the [parts archive](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/manhattan-parts.zip) and open `index.html`. All parts use the same projected origin. The seven study files overlap the parts.
3. **Make a custom IFC** with the [offline splitter](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Split.html). Open the downloaded HTML locally, select the original master and choose layers, a name or an area. **Present day** removes the aircraft. Custom selections group products at site level. Use the prebuilt parts or the exporter below to retain storeys.

## The blank walls

A blank rectangle can be a street façade, an exposed wall above a shorter neighbor or a party wall that should stay blank. We cut horizontal sections through neighboring buildings at different heights and checked for existing panels before fitting new bays. The [building profiles](V2/detail/typology.md) use dates, material descriptions and building names where available. Without those clues, height and color can only suggest a plausible rhythm.

Of **45,130 building records**, 39,030 received window or door bays. Another 3,992 received cornices, sometimes with roof curbs, and 1,818 received roof curbs alone. The first pass skipped 290 records. A record can represent a wing or part of a building. These counts measure modeled geometry. They don’t tell us whether a particular window exists on the street.

Load the [revised city](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Skyline.ifc) and open any selection of the following IFCs in the same scene. The eight archives run south to north by building bounds. Each contains a ledger mapping building keys to file numbers. With 28.25 million extra triangles across 64 files, start with one part.

| Façade strip | ZIP | IFC files | Records with new bays |
| --- | ---: | ---: | ---: |
| [0](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Facades-0.zip) | 46.2 MB | 8 | 4,907 |
| [1](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Facades-1.zip) | 36.4 MB | 7 | 4,773 |
| [2](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Facades-2.zip) | 46.2 MB | 8 | 4,948 |
| [3](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Facades-3.zip) | 59.7 MB | 10 | 4,961 |
| [4](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Facades-4.zip) | 44.0 MB | 8 | 5,047 |
| [5](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Facades-5.zip) | 41.5 MB | 7 | 4,929 |
| [6](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Facades-6.zip) | 39.2 MB | 7 | 4,610 |
| [7](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Facades-7.zip) | 51.9 MB | 9 | 4,855 |

[Coverage and hashes](V2/detail/coverage.json) · [How to build different splits](V2/detail/README.md) · [IFC-Lite readback](https://github.com/louistrue/manhattan-ifc/actions/runs/50468164739)

### Get closer to the storefronts

The second pass adds sash returns, lintel edges, masonry joints and door hardware. It reaches **598,434 bays** and adds surface detail to 261 of the 290 missed records. [29 records still have no additions](V2/detail/unchanged.csv). Six already had panels, eight had no eligible exposed rectangle and fifteen had fragments that still couldn’t take a complete bay.

[Compare eight isolated buildings before and after both passes](docs/audit/samples.md). The sixth example shows a limitation. A neighboring building can mask much of the elevation during generation, leaving large bare faces when viewed alone.

For a close-up, load the corresponding **Finish** strip alongside the façade strip above. These 121 optional IFCs add 55.84 million triangles. Use the [lookup tool](V2/detail/README.md#close-up-details) to find the files that cover a particular address. Part numbers within each ZIP differ between passes.

[Finish 0](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Finish-0.zip) · [Finish 1](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Finish-1.zip) · [Finish 2](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Finish-2.zip) · [Finish 3](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Finish-3.zip) · [Finish 4](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Finish-4.zip) · [Finish 5](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Finish-5.zip) · [Finish 6](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Finish-6.zip) · [Finish 7](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Finish-7.zip)

[Finish counts and SHA-256 hashes](V2/detail/finish-coverage.json) · [IFC-Lite checks](https://github.com/louistrue/manhattan-ifc/actions/runs/50468754854)

## How we used IFC-Lite

Astra gave each team the same origin, terrain and mesh format. The [build journal](docs/PROCESS.md) follows the data through assembly.

```mermaid
flowchart LR
  A[Maps and plans] --> B[Layer generators]
  B --> C[(Shared city database)]
  C --> D[IFC-Lite export]
  D --> E[Read back and inspect]
  E -->|Repair| B
```

The [TypeScript writer](V2/levels-writer.ts) uses IFC-Lite’s creator state for the project, units, placements and storeys. The [city writer](V2/fusion/city.mjs) streams colored tessellations into STEP, assigns stable product IDs and groups the floor stacks under individual buildings. Geometry uses `IfcTriangulatedFaceSet` in `IfcBuildingElementProxy`. The model is in metres, Z up, with an EPSG:32618 offset of 585,000 m east and 4,515,000 m north.

For the original Connected edition we reopened every part and study with the [IFC-Lite parser](verify.mjs) and [WASM geometry engine](wasm.mjs). We streamed the master’s product IDs and spatial relationships and compared them with the parts. All 244,350 products matched, each in exactly one part. These checks establish inventory and decoding coverage. They do not measure interactive frame rate.

[Build journal](docs/PROCESS.md) · [IFC checks](V2/Connected/Checks/readback.json) · [Source register](V2/Connected/Sources) · [All downloads and checksums](https://github.com/louistrue/manhattan-ifc/releases/tag/v2.0.0)

## Rebuild a selection

For the latest buildings, [apply the Skyline changes](V2/skyline/README.md). To reproduce the original edition, download the [editable SQLite snapshot](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/manhattan-source-db.zip) and extract `city.sqlite` at the repository root. Python 3.10+ and Node.js 22+ are enough for this path. The bundled IFC-Lite writer is included.

```sh
python3 tools/export.py city.sqlite --list
python3 tools/export.py city.sqlite out/landmarks.ifc --layers empire,guggenheim
node verify.mjs out/landmarks.ifc
```

This selection contains **1,248 products**. Omit `--layers` for the entire city. See the [process notes](docs/PROCESS.md) for the difference between re-exporting and rebuilding from raw data.

## Test IFC-Lite with both projects

The [public QA corpus](qa/README.md) combines the original 82 Manhattan and 17 Eiffel IFC files. The [Skyline check](qa/skyline.py) independently tests the revised city and its 21 landmarks. Use the five-file smoke check for a quick readback, or verify all 99 downloads and compare each master with its parts. [Workflow runs](https://github.com/louistrue/manhattan-ifc/actions/workflows/ifc-qa.yml)

## Where the evidence ends

This is an architectural reconstruction. Private layouts, glass, street life, grades and underground clearances include estimates. The 880 platform connections are schematic. The [utility study](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Utilities.ifc) illustrates one West 41st–42nd Street corridor. Do not use these meshes for navigation, construction or excavation.

**Credits and reuse** · [MPL-2.0 software](LICENSE) · [ODbL database and CC BY 4.0 artwork](NOTICE.md) · © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), NYC Open Data, MTA, Digital Reality Lab and Metron3D. See [NOTICE](NOTICE.md) for third-party rights and modifications.

**Another IFC-Lite study** · [The Eiffel Tower](https://github.com/louistrue/eiffel-tower-ifc) takes the same approach down to a single structure, its lifts and its foundations. [Explore the tower in 3D](https://louistrue.github.io/eiffel-tower-ifc/Explore.html).
