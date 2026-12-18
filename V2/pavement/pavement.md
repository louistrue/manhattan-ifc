# Broadway and Broome pavement

This additive mesh covers a 40 m radius around the Haughwout Building at local `(-518.65, -6643.29)`. The existing Broadway review image guided the scale and contrast of the street-level details. Each JSONL record is `[name, "#rrggbb", vertices, triangles]`. Vertices are absolute local metres in EPSG:32618 with `(585000, 4515000)` subtracted, Z up. Triangles use zero-based indices. Asphalt texture, repaired cuts, gutter seams, concrete mottling, stain fringes, ironwork and tactile domes are all coloured mesh faces.

## Placement and estimates

- **Curb ramps.** The five locations and surveyed widths come from the [NYC DOT Pedestrian Ramp Locations inventory](https://data.cityofnewyork.us/Transportation/Pedestrian-Ramp-Locations/ufzp-rrqu). [ramp-survey.json](ramp-survey.json) preserves the records used. The generator projects each surveyed point to the modeled road edge using the named street's alignment, adjusts the fitted width to suit the mesh, and clips the concrete to the sidewalk. The DWS panels use a gray-brown or worn brick-red treatment, with 610 mm nominal depth and molded truncated domes on a 51 mm grid. Four locations receive tactile panels. The survey marks the panel at 164869 as missing. The exact ramp runs, flare shapes, finishes and present-day condition are estimates. The [NYC Street Design Manual ramp guidance](https://www.nycstreetdesign.info/geometry/pedestrian-ramps-blended-transitions-cut-throughs) and its [detectable warning guidance](https://www.nycstreetdesign.info/material/detectable-warning-surface) inform the design.
- **Ironwork.** Six inferred roadway covers use 0.60–0.74 m circular lids, concentric iron edges, raised tread and paired lifting pockets. Seven estimated sidewalk vault grilles use cast frames, dark slot faces, bar highlights, cross braces and fasteners. The [SoHo Broadway Initiative's vault history](https://sohobroadway.org/let-there-be-light-the-vaulted-sidewalks-of-soho-broadway/) and the [LPC sidewalk guide](https://www.bers.nyc.gov/assets/lpc/downloads/pdf/LPCPermitGuidebook_Chapter10_Sidewalks.pdf#page=13) establish the neighborhood precedent. Exact cover and vault locations, operators and patterns are inferred. The existing DEP catch basin geometry remains in the drainage layer.
- **Surface wear.** Repair cuts and irregular sealing follow the modeled street approaches. The gutter strip follows the mapped roadbed edge. Mottling, aggregate and staining are deterministic appearance estimates. Colours stay close to the existing asphalt and concrete, with localized contrast on sealant and exposed hardware.

The generator obtains road, sidewalk, curb, joint, paint and ground-level obstacle masks from the existing triangulated layers. It clips details to the corresponding paving footprints and keeps clear of paint, furniture at grade and existing drainage assets. Terrain break lines are split before draping, with the current `grade.npy` and nominal road and sidewalk offsets of +0.200 m and +0.163 m. Thin offsets preserve visibility over the base materials. The ramp is a fitted concrete cap with a raised toe because the base model places its road top above its sidewalk. The capped ramp shows an apparent transition against that geometry. Its construction profile and the visible dark grille slots are appearance proxies.

## Regenerate

From `~/Manhattan`, with the existing V2 street and drainage layers and the root `clip.so` terrain splitter available:

```sh
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python V2/pavement/generate.py
```

## Delivery checks

The mesh contains **88,794 triangles across 182 records**. The largest record has 8,496 vertices, and the farthest vertex is 39.990 m from the center. All faces have valid indices, finite coordinates and upward winding. At every vertex and face centroid, the mesh stayed in its intended road or sidewalk footprint, cleared the opposite footprint and the paint and obstacle masks, and cleared the nominal underlying surfaces by at least 4 mm on the sidewalk and 5 mm on the road and sampled curbs (rounded).
