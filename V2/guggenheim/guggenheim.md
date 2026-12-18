# Solomon R. Guggenheim Museum public interior

An architectural reconstruction of the public interior at 1071 Fifth Avenue, with the 1959 Wright rotunda and the public rooms and connections present after the Gwathmey Siegel alterations. The mesh represents a continuous counterclockwise ascent from the rotunda floor under the Lawson-Johnston Family Oculus. The low Fifth Avenue entry opens toward the tall central court. A cylindrical rotunda elevator and folded stair serve the spiral landings. The Monitor contains the shop, Thannhauser Gallery, Café Rebay, and an upper public gallery. Other modeled spaces include the High Gallery, four Tower Galleries, and the Peter B. Lewis Theater.

## Registration and shell matching

| Item | Value |
|---|---|
| Database layer and persistent key | `blocks`, `blocks-21543` |
| NYC building identifiers | BIN `1046946`, survey identifier `741520`, tax block `1500`, lot `1` |
| Database rowid in inspected snapshot | `47547`. Use the persistent key for selection. |
| Coordinate system | EPSG:32618, subtract 585000 m easting and 4515000 m northing. Z up in meters. |
| Rotunda axis in project XY | `[2840.435083, 181.495750]` |
| Interior zero and sampled sidewalk grade | `Z = 32.43968` and `Z = 32.31968`, respectively |
| Local building axes in project XY | Toward Madison/east `[0.879269, -0.476326]`, toward East 89th/north `[0.476326, 0.879269]` |
| Heading of the building's north axis | `28.44571°` clockwise from project grid north |
| Interior mesh bounds, XYZ | `[2821.7351, 158.6868, 26.6797]` to `[2873.0392, 221.3761, 61.3957]` |
| Existing shell bounds, XYZ | `[2819.171, 156.932, 31.976]` to `[2873.826, 224.808, 80.223]` |

The generator opens `V2/Manhattan.sqlite` in SQLite read-only mode. It averages the twelve crown-ring coordinates for the rotunda axis and uses the tower's long east roof edge for heading. Interior dimensions use the source sections at 1:1 metric scale. The ground datum is terrain sampled at the modeled Fifth Avenue entry plus a 120 mm threshold allowance.

Keep the existing shell for city and exterior views. Hide the exact museum packet by key for interior views or cutaways. It is a single coarse survey envelope with closed surfaces at entrances and roofs, including crown geometry near Z 70.12. The independently modeled 95 ft interior oculus reaches Z 61.40. The shell and interior may overlap locally. The theater extends below sidewalk and terrain, so clip or hide the ground surface for below-grade views. The Bandshell (BIN 1085731) is a different site.

## Dimensions and modeling assumptions

- The 1958 construction section sets the **11 ft (3.3528 m) rise per revolution**, the **32/48 ft** inner/outer radii at the first elevated reference and **25/57 ft** at the fifth, the **3 ft** inner parapet, and the **+77 ft** dome springing reference. The generator interpolates those radii and applies a local inward crescent at the north connection, informed by the published second-floor plan. It models the entry-to-rise sequence and reopened upper ramp as six pitch intervals, with a terminal landing. The nomination's five-coil description uses a different tally. At 2.95 m from the inner edge, this mesh measures roughly 439 m against the museum's published 1,416 ft (432 m) of terrazzo ramp. The published approximate grade varies across the width of the modeled ramp. [George N. Cohen, construction account and dimensioned transverse section, p. 4](https://cdnassets.hw.net/cb/87/9a3502ae41a9bdeae153b892bad0/frank-lloyd-wright-27s-guggenheim-museum-tcm45-339863.pdf#page=4) · [Museum account of the terrazzo and its later alterations](https://www.guggenheim.org/articles/checklist/frank-lloyd-wrights-inspiration-for-the-guggenheims-terrazzo-floor)
- The ramp gallery has **9 ft 6 in** outward-leaning easel walls, with a **7°** lean, bands of clerestory glazing, and a twelve-position rhythm of **8 in** structural webs with interruptions for public connectors. The terrazzo includes metal circles and divider strips. The court also includes a low circular fountain, oak information desk, planters, and triangular recessed lights. Web tips, soffit transitions, fixture profiles, fountain location, and floor inlay positions are modeled interpretations. [National Register nomination, Section 7](https://s3.amazonaws.com/NARAprodstorage/lz/electronic-records/rg-079/NPS_NY/05000443.pdf#page=4) · [NYC Landmarks Preservation Commission designation report](https://s-media.nyc.gov/agencies/lpc/lp/1774.pdf) · [Ramp handedness observed during the 2024 installation](https://world-architects.com/en/architecture-news/found/writing-words-in-space)
- The oculus spans **59.2 ft** and rises **95 ft** above the court. Twelve primary radial ribs, intermediate glazing bars, concentric frames, 168 radial panels, and a central crown panel represent the museum's stated **169 panes**. The mesh regularizes the individual pane boundaries and dome curvature. Muted cool solids represent glazing because the JSONL color field carries RGB only. [Museum audio description of the oculus](https://www.guggenheim.org/audio/track/description-of-the-contemplation-space-on-rotunda-level-6) · [National Register nomination, Section 7](https://s3.amazonaws.com/NARAprodstorage/lz/electronic-records/rg-079/NPS_NY/05000443.pdf#page=5)
- The second-floor drawing and Monitor section govern the relative locations of the Thannhauser rooms, northeast tower, north core and public bridges. The current visitor map supplies public uses and Tower Gallery labels **2, 4, 5, 7**. The current map labels the upper Wright ramp **6**. The High Gallery is double-height. Tower galleries have planar walls and higher ceilings. Individual portal widths, floor heights outside the main section, galleries' internal divisions, stair layouts, shop and café furnishings, and theater seating geometry are approximate. Some stairs and connectors use simplified landings. [Quinan, JSAH 52(4), p. 482, figs. 27–28, post-renovation section and floor plan](https://architecture-history.org/library/AJ/Frank%20Lloyd%20Wright%27s%20Guggenheim%20Museum.pdf#page=18) · [Museum visitor map, March 2026, p. 3](https://www.guggenheim.org/wp-content/uploads/2026/03/260305_VE_VisitorGuide_v02.pdf#page=3) · [Gwathmey Siegel project record](https://www.gwathmey-siegel.com/2013/08/solomon-r-guggenheim-museum-2/)
- Scope covers public architecture. Exhibition art, staff and service rooms, equipment, and private circulation are omitted. The distinct original proposal for a steep Quick Ramp was unbuilt and is omitted. The curved north-side ramp edge in the mesh comes from the observed plan geometry. [Museum blueprint notes on the Quick Ramp](https://www.guggenheim.org/articles/checklist/illuminating-details-from-frank-lloyd-wrights-guggenheim-blueprints)

## Recommended cameras

Use absolute project coordinates, Z up, and a near plane around 0.05 m. FOV is vertical. For the straight-up view use a horizontal camera-up vector such as `[0,1,0]`.

| Shot | Eye XYZ | Target XYZ | FOV |
|---|---|---|---:|
| Fifth Avenue threshold | `[2834.071,203.800,34.060]` | `[2839.219,193.527,33.860]` | 60° |
| Rotunda floor across the atrium | `[2837.779,186.460,34.100]` | `[2841.879,181.851,45.840]` | 72° |
| Rotunda floor straight up | `[2840.435,181.496,34.090]` | `[2840.435,181.496,61.390]` | 70° |
| Middle ramp toward the core | `[2836.434,172.269,42.609]` | `[2843.117,184.137,46.340]` | 68° |
| Upper ramp looking across | `[2834.382,176.168,52.453]` | `[2843.333,183.906,46.940]` | 64° |
| Thannhauser Gallery | `[2846.250,217.674,37.660]` | `[2851.267,214.296,37.490]` | 62° |
| Tower Gallery 4 | `[2861.352,193.024,47.460]` | `[2865.899,207.507,47.440]` | 57° |
| Theater toward the screen | `[2840.316,181.276,30.150]` | `[2834.076,169.758,29.290]` | 60° |

## Regeneration

From `~/Manhattan`:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -B V2/guggenheim/generate.py
```

Each record is `[name, "#rrggbb", [[x,y,z],...], [[i,j,k],...]]` with record-local zero-based indices. The validated mesh contains **273 records, 125,906 vertices, and 155,146 triangles**. The SHA-256 of the generated file is `bf8c7796fdab856cd76a56d265d2ae33b226998fe3915cb727a1594832be306c`.
