# HWM42 street utility cutaway

Integrate [water-cutaway-replace.jsonl](water-cutaway-replace.jsonl) in place of the entire V2 `water-cutaway` layer and [sewer-cutaway-replace.jsonl](sewer-cutaway-replace.jsonl) in place of the entire V2 `sewer-cutaway` layer. Append [utility.jsonl](utility.jsonl) once for the five branch meshes. The sewer replacement retires the four disconnected example chambers and includes two open-sided chambers at the selected mapped basin grates. Retain V2's existing `waterworks`, `drainage`, `sewer`, terrain, transit, and other layers. Clip or hide grade locally to inspect the underground meshes.

Every row is `[name, "#RRGGBB", vertices, faces]`. Vertices are absolute V2 XYZ metres with the existing projected XY origin (EPSG:32618 minus [585000, 4515000]). Triangle indices are zero-based within each product. Every generated name begins with `SCHEMATIC`.

## Documented scope and modeled estimates

The January 2025 HWM42PSM/MED679 briefing establishes the street extents and nominal diameters. The alignment starts with V2's OSM-derived street chords. At W 42nd and 7th Avenue, the like-diameter legs are continuous through a shared miter ring. The separate Broadway run ends within the documented extent, with an open bore at each end. The separate combined sewer also has open bores at its corridor ends. Depths are illustrative centerline offsets from V2's interpolated `grade.npy`. [HWM42 briefing, pp. 5 and 20](https://www.nyc.gov/assets/ddc/downloads/presentations/20250113HWM42PSM.pdf#page=5) · [V2 utility source notes](../../util/util.md) · [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)

| Continuous schematic run | Nominal diameter | Center below modeled grade | Modeled XY length |
|---|---:|---:|---:|
| W 42nd, 8th to 7th Ave, then 7th to W 41st | 48 in | 1.95 m | 358.38 m |
| 7th Ave, W 41st to W 42nd, then W 42nd to Broadway | 12 in | 1.35 m | 135.14 m |
| Broadway, W 42nd to W 41st | 20 in | 1.55 m | 87.48 m |
| 7th Ave, W 42nd to W 41st combined sewer | 15 in | 2.80 m | 84.78 m |

DEP inventory points locate the existing V2 hydrant and catch-basin symbols. Branch assignments, routing, diameters (110 mm hydrant leads and 170 mm basin laterals), profiles, and the two chamber placements and depths are illustrative. The open-sided chamber uses the nominal Type 1 footprint and a 1.76 m modeled depth. Its riser meets the grate recess. Branch meshes overlap the main shell and remain separate products. This is a corridor visualization with estimated placement and display-only contacts. As-built alignment, connectivity, invert, operating status, hydraulic behavior, and clearances are unknown. [DEP Hydrants](https://data.cityofnewyork.us/d/5bgh-vtsn) · [DEP Citywide Catch Basins](https://data.cityofnewyork.us/d/2w2g-fk3i) · [DEP Standard Sewer Drawings, SE47](https://www.nyc.gov/assets/dep/downloads/pdf/about/water-and-sewer-forms/sewer-design-standards.pdf#page=63) · [DEP records requests](https://www.nyc.gov/site/dep/about/request-records.page)

## Checks

The generator read `Manhattan.sqlite` in read-only mode and intersected the branch axes with the actual stored barrel or grate-recess triangles. Each upper cap center extended approximately 12 mm past the hit. Each branch axis also crossed both inner and outer surfaces of its assigned serialized main shell, and missed the other main shells. Both basin riser axes crossed their chamber floor. These checks establish mesh contact and centerline intersections. Full-volume clash and transit clearance were outside this geometry check.

| DEP asset | Schematic host | Horizontal reach | V2 surface mesh hit Z |
|---|---|---:|---:|
| H102780 | 12 in distribution | 12.83 m | 16.270 m |
| H102792 | 12 in distribution | 6.49 m | 16.382 m |
| H102906 | 20 in Broadway distribution | 13.57 m | 16.847 m |
| CB106652 | 15 in combined sewer | 7.84 m | 16.032 m |
| CB106633 | 15 in combined sewer | 24.69 m | 16.331 m |

JSONL readback verified unique schematic names, hex colors, finite coordinates, zero-based in-range triangle indices, nondegenerate triangles, and two incident faces per indexed edge. The output has 11 products and 22,380 triangles, with a maximum of 5,824 vertices per product.

Regenerate all three files from V2 with the single-threaded check below. The generator writes only beside itself.

```sh
cd ~/Manhattan/V2
PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
  ../.venv/bin/python fusion/utility/build.py
```
