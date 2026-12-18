# Hall envelope audit

## Assembly

Append each named additions file to its corresponding **Landmarks.sqlite** interior. For Oculus, use **oculus-replace.jsonl + oculus.jsonl** in place of the original Oculus layer. The replacement carries the surviving original structure, retail bands, stairs, glazing and trim. Its companion additions file contains the new floor slab and envelope. Append the original **visitors** layer only if the staged figures are wanted. The empty visitors additions file records that all ten figures were retained as staged.

All rows contain `[name, "#rrggbb", [[x,y,z],…], [[i,j,k],…]]` in absolute Manhattan model metres, Z up. Use zero-based face indices. Grouped products reuse names across materials and may contain several disconnected components. The colors are RGB only. A viewer that treats glass as opaque will show blue/grey panels, so section or hide those products for interior camera views.

| Slug | Products | Triangles | Largest product, vertices |
|---|---:|---:|---:|
| met | 19 | 49,608 | 9,888 |
| oculus | 11 | 6,700 | 916 |
| oculus-replace | 38 | 109,644 | 18,944 |
| atrium | 14 | 2,704 | 498 |
| penn | 25 | 35,728 | 6,144 |
| concourse | 31 | 22,464 | 1,922 |
| visitors | 0 | 0 | 0 |

## Findings and repairs

- **Met Fifth Avenue.** The two traced floors are at Z 30.10 and 36.80 m, with freestanding partitions and roof members above the courts and Dendur. Added caps over exposed lower gallery plates and the upper gallery trace, a distinct European Paintings skylight field, court glazing, roof fascias, Dendur ceiling and sloping glazing, and Great Hall spandrels and oculus curbs. The tall rooms and Grand Staircase are excluded from the ordinary gallery roofs. The survey Met shell `blocks-40160` reaches Z 65.027 m and encloses the entire registration, so its opaque roof and walls would cover the new work. The modeled extents follow the existing traced registration. Leftover inter-wing and circulation voids, additional off-map floors and full façade reconstruction remain outside this repair. [Met visitor maps](https://www.metmuseum.org/fr/-/media/files/events/programs/teen-programs/edu4891_tttm2023_soe_v6_digital_042723-final.pdf#page=3) · [Great Hall architecture](https://www.metmuseum.org/press-releases/the-great-hall-of-the-metropolitan-museum-of-art-2010-general-information) · [European Paintings skylight project](https://www.metmuseum.org/fr/press-releases/new-look-old-masters-2020-news) · [Natural-light gallery map](https://www.metmuseum.org/-/media/files/events/programs/progs-for-visitors-with-disabilities/sensory-friendly-map.pdf#page=6)
- **Oculus.** The original concourse slab was rectangular around the elliptical retail shell. The two tips were open beneath the skylight and the upper-gallery landings stopped inside the atrium void. Added an ellipse-aligned slab with short open-end passage thresholds, lower enclosure, fascia edges, end glazing and entrance returns, and connectors from the stair landings to the gallery. The replacement drops the rectangular slab, trims unsupported paving, and clears the bridge crossings in the upper railing. It retains the existing roof spine and operable skylight. The original city glazing `places-1` peaks at Z 31.10, while the interior roof spine peaks at Z 41.622. The city ribs `places-0` also overlap the footprint and reach Z 50.135. Exclude both base products. Passage ends stop at the assembly edge and retain open portals. [Calatrava project dimensions and description](https://calatrava.com/projects/world-trade-center-transportation-hub-new-york.html?view_mode=overview) · [WTC retail plan](https://www.officialworldtradecenter.com/content/dam/wtc/site-resources/maps/WTC_Retail.pdf)
- **180 Maiden Lane.** The two products were a public-plaza plate and a boundary strip, both near Z 2 m. Added a model-registered glass enclosure with a roof grid, mullions, columns, entry breaks and a limited upper terrace with stairs. Terrace height, roof height, entrances and framing are indicative. The mapped floor does not establish the lower plaza layout, which remains unresolved. Exclude the tower survey mesh `blocks-124`; it occupies the same base area. [APOPS public-space description](https://apops.mas.org/pops/m010011/) · [Perkins Eastman renovation](https://www.perkinseastman.com/projects/180-maiden-lane/)
- **Penn and Moynihan.** Existing products were five mapped planes and their boundary strips. Added indicative soffits above the public concourses and an independent Moynihan main hall over the mapped undercroft. The hall includes stair openings, guards, limestone perimeter and four vaulted skylight bays with simplified trusses. The roof crown is 92 ft above the modeled main hall floor. The added hall floor clears the mapped Farley plate in plan. Rail-platform geometry, tenant layouts and station-wide circulation remain schematic. Exclude the survey Farley shell `blocks-40737`, which occupies the same building volume. [Official level maps](https://moynihantrainhall.nyc/map/) · [Skanska roof description](https://www.skanska.com/us/en/media/news--foresight/project-case-study/behind-the-scenes-look-inside-the-skanska-built-moynihan-train-hall-in-new-york-city) · [Four-bay glazing and trusses](https://ominy.org/project/moynihan-train-hall)
- **Concourse.** Reviewed all 130 original mapped areas for level and footprint. Added soffits with open sides to eleven selected circulation ways around Times Square, Columbus Circle, Fulton and Chambers while keeping railway platform edges open. At Fulton Center, the base packet `blocks-43755` registers the stand-alone atrium footprint, with ring levels, a tapered skylight drum and simplified reflector rings. The 34 m reference height informs the section; gallery levels and glazing pattern are indicative. Leave the city block mesh out. The other mapped plates remain plan studies. Across the network, the source estimates each area's ground elevation separately and uses nominal 5.2 m level spacing. Adjacent floors can therefore differ in height. No station-wide connection or track clearance is inferred from those outlines. [Fulton Center architect](https://grimshaw.global/projects/rail-and-mass-transit/fulton-center/) · [MTA Times Square complex description](https://www.mta.info/document/22171#page=18)
- **Visitors.** Checked all 320 original products across ten scans. Every lowest sole is Z −7.252 m, about 1 mm above the paving and 11 mm above the backing slab. Every sole falls within the repaired slab projection. Original staged geometry and credits can be reused. HSRD-100 by Digital Reality Lab, modified, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Scan dataset](https://huggingface.co/datasets/digitalrealitylab/HSRD-100)

The mapped interior areas derive from © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). See the source project's `mapped.md` for selection and datum assumptions.

## Readback

Run from Manhattan/V2:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:..:extension OPENBLAS_NUM_THREADS=1 ../.venv/bin/python audit/halls/build.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:..:extension OPENBLAS_NUM_THREADS=1 ../.venv/bin/python audit/halls/check.py
```

Both passed. Readback validates shape, finite coordinates, color and index bounds, triangle area, and the product vertex cap. It also checks retained paving support, guest sole elevation and support, both Oculus landing crossings, and roof/floor projections for the stand-alone repairs. The input databases were opened read-only. Full rendering, swept overlap checks and IFC export were outside this pass.
