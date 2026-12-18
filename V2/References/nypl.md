# Stephen A. Schwarzman Building public interiors

`nypl.jsonl` is a standalone interior layer for Manhattan V2. Each line contains `[name, "#rrggbb", vertices, triangles]`. Vertices are meters in the shared frame (EPSG:32618 minus [585000, 4515000], Z up). Triangle indices are zero-based within each record. Material-split parts share descriptive room and component names.

## Registration and shell visibility

- The registration target is `blocks-17281` in `V2/Manhattan.sqlite`, BIN **1034194**, 476 Fifth Avenue. The minimum rotated rectangle of the packet's XY vertices sets the origin at **(915.959, −3142.034)** and yields a footprint envelope of approximately **118.79 × 88.44 m**. The positive longitudinal direction toward 42nd Street is **(0.475154, 0.879903)**, 28.37° clockwise from UTM grid north. The positive transverse direction toward Fifth Avenue is **(0.879903, −0.475154)**. Interior dimensions use meters at 1:1 scale.
- The terrain grade sampled on the Fifth Avenue axis at **(952.915, −3161.990)** is **22.129 m**. The model places Astor Hall's entry floor at **25.509 m**, the second-floor stair landing at **31.829 m**, and level three at **40.209 m**. These floor offsets are estimates from the section and the exterior entry relationship. Rose's ceiling is **56.058 m**. Vertical ray checks on the source shell along the Reading Room's center aisle found the outside roof at **60.173–62.799 m** at five stations.
- The nearby envelope overlays with geometry substantially overlapping this shell are `frontage-v2-25994`, `frontage-v2-26363`, `frontage-v2-26364`, and `upper-v2-7353`. These are batch IDs and may also contain neighboring geometry. For exterior cutaways, hide the blocks packet and spatially clip any overlapping facade mesh that obscures the cut. Interior camera coordinates assume the camera starts inside the building. The generator reads the shell by BIN and writes only its own interior export.

## Sources and interpretation

| Source | Use |
| --- | --- |
| [NYC LPC designation LP-2592, pp. 6–16 and 23–30](https://s-media.nyc.gov/agencies/lpc/lp/2592.pdf) | Room dimensions, third-floor plan, tile and material descriptions, statutory inventory, and photos of windows, trim, chandeliers and cabinetry. Rose is 297 × 78 ft, Catalog is 81 × 77 ft, and both ceilings are 52 ft high. |
| [Carrère & Hastings first- and ground-floor plans, 1911](https://www.usmodernist.org/NYA/NYA-1911-05.pdf#page=10) and [second- and third-floor plans](https://www.usmodernist.org/NYA/NYA-1911-05.pdf#page=11) | Footprint proportions, centerlines, court positions, reading halls, stair locations and public-room relationships. |
| [Carrère & Hastings center-building transverse section](https://old-digitalcollections.nypl.org/items/510d47db-e2af-a3d9-e040-e00a18064a99) and [1991 published section and renovation photographs, p. 89](https://www.usmodernist.org/I/I-1991-09.pdf#page=89) | Relative elevations and the composition of the Rose–Catalog axis, including the axial viewing window and oak casework. |
| [NYC LPC designation LP-0880, pp. 1–2](https://s-media.nyc.gov/agencies/lpc/lp/0880.pdf) and [Astor Hall photo](https://www.newyorkstatesearch.com/photos/new-york-public-library/vincent-desjardins-astor-hall-new-york-public-library-nypl-1.html) | Astor Hall's 70 × 44 ft footprint and roughly 34 ft vault, twin marble stairs, arched openings and McGraw Rotunda's vault and murals. |
| [NYPL visitor map, upper floors](https://www.nypl.org/sites-drupal/default/files/2024-03/Schwarzman_Map_Handout_ES_240311.pdf#page=1), [entry and ground floors](https://www.nypl.org/sites-drupal/default/files/2024-03/Schwarzman_Map_Handout_ES_240311.pdf#page=2), and [NYPL Visitor Center guide](https://visitorcenter.nypl.org/) | Current names, public/research access distinctions and post-renovation program. |

The Rose model includes both reading halls, three sky panels, relief coffers, rosettes, grilles, 18 four-tier chandeliers, oak trestle desks with four lamps each, chairs, the central delivery desk, shelf runs and balcony rails. The Catalog Room has one sky panel and four equivalent chandeliers. Individual spine colors, art geometry, lamp dimensions, ornament spacing and furniture counts are representative. Diagonal tile diamond modules group the report's nine-inch tile pattern. The paint is procedural color geometry, with an uninterrupted opening reserved for the central sightline between Rose and Catalog. Lighting fixtures carry flat mesh colors and can receive lights in the importing renderer.

Astor Hall and McGraw have modeled barrel vaults and openings. The stairs follow the public circulation sequence with estimated turning geometry. The catalogued adjacent rooms use plan-derived envelopes and indicative fittings, including Gottesman Treasures, the visitor and gallery spaces, the Shop and Café, reading rooms on floors one and three, selected second-floor research spaces, and the ground-level event rooms. Present-day exhibitions, exact Laning mural imagery, access controls, staff spaces, service routes and research stacks are outside the modeled scope. Secondary-room entrances and circulation are schematic.

## Camera coordinates

World coordinates are in meters. Use Z-up and a horizontal FOV of roughly 65–75° for room interiors. For the ceiling shot, aim up with the given target and use approximately 80°.

| View | Eye XYZ | Target XYZ |
| --- | --- | --- |
| Rose South Hall | (872.166, −3162.708, 41.869) | (888.797, −3131.912, 45.609) |
| Rose North Hall | (909.228, −3094.076, 41.869) | (892.598, −3124.872, 45.509) |
| Rose ceiling | (879.294, −3149.510, 41.959) | (881.669, −3145.110, 56.009) |
| Bill Blass Catalog Room | (919.875, −3144.148, 41.879) | (904.327, −3139.162, 47.209) |
| McGraw Rotunda | (931.446, −3150.396, 41.859) | (923.086, −3145.882, 45.409) |
| Astor Hall, Fifth Avenue side | (948.252, −3159.472, 27.149) | (938.133, −3154.008, 30.759) |
| Gottesman Hall | (924.934, −3146.880, 27.179) | (911.560, −3139.658, 27.909) |
| Salomon Room | (933.909, −3151.727, 41.859) | (947.178, −3156.619, 44.709) |

## Rebuild

From `~/Manhattan`, run:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python V2/nypl/generate.py
```

The generator prints scene counts, registration and cameras. It checks the record vertex ceiling and total triangle budget, removes triangles that collapse at millimeter precision, and replaces the JSONL on success.
