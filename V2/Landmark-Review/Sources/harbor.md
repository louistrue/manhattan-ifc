# Harbor geometry audit

Read V2 `Manhattan.sqlite` through SQLite `mode=ro`. Used the V2 virtual environment entry point `../.venv/bin/python` with `PYTHONPATH=.:..:extension` and single-threaded numerical libraries. All elevations and distances below are in scene metres.

## Integration

| File | Apply as | Products | Triangles | Largest product |
| --- | --- | ---: | ---: | ---: |
| `liberty.jsonl` | Append to `liberty` | 29 | 2,856 | 688 vertices |
| `bridges-replace.jsonl` | Replace all of `bridges` | 691 | 771,348 | 6,400 vertices |

Each line is `[name, "#rrggbb", vertices, faces]`, with absolute coordinates in the model's offset UTM grid and zero-based triangle indices. No SQLite or IFC changes were made. The source contained 275 Liberty products with 444,443 triangles and 682 bridge products with 768,652 triangles. The replacement preserves 678 bridge products with identical names, colors, vertices and faces.

## Liberty Island

- Sampled the actual DB terrain triangles at underside vertices, edge midpoints and triangle centroids. Fort Wood’s rampart had a gap of up to 0.343 m. The Crown Cafe, Gift Pavilion and island building 1251842931 had sampled gaps of 0.627 m, 0.677 m and 0.879 m. Added 27 closed foundation infills, including Fort Wood, using the existing base footprints and wall colors. The tops overlap the underside planes by 15 mm and the bottoms reach at least 100 mm below the lowest sampled ground on each footprint. Used 80 mm as the sampled threshold for adding a foundation.
- West ferry and East service pier deck undersides are at Z 1.91. Existing pilings reach Z 2.30 and run below the Z 0 water plane to Z −1.60. The timber curbs met the deck, but the top rails were suspended 0.67 m above the curbs. Added 86 and 75 posts respectively. Vertical centerline checks hit both the curb and rail at all 161 posts. Open dock edges and spaces between pilings were preserved.
- The pedestal plinth top is Z 51.72 and the copper mesh extends down to Z 51.68. Welding identical coordinates across the scan chunks and both materials left 342 boundary edges, of which six were wholly above Z 51.73. Those six edges measure 0.020–0.106 m each. The scan also has one edge incident to more than two faces. Left the small scan defects and pedestal cut as supplied. The revetment runs below the water plane. Sampled top-to-ground differences were up to 42 mm where the independently tessellated surfaces meet.

## Bridges

- **Brooklyn.** Both granite walls and their center pilasters blocked the center promenade. Cut a 3.68 m wide passage through each wall and cleared the corresponding pilaster section. The passage spans Z 39.05–43.80 at the crown. Before-and-after longitudinal rays at Z 41 cleared the rebuilt walls at offsets −1.5, 0 and +1.5 m at both towers. Rays at offsets ±7 m confirmed the existing side portals at road level stayed open. Added backing courses below two cornice bands on each tower where the modeled slabs were suspended above the course below.
- **Williamsburg.** The core track trays were detached from the modeled floor beams. Added 204 risers at the existing transverse frames. At the riser centerlines the minimum measured overlaps were 0.100 m into the floor beams and 0.126 m into the track trays. The side-span hanger omissions are explicit in the generator and were preserved.
- **George Washington.** Eight modeled approach pier caps stopped below the upper roadway. Added bearing seats. At the seat centerlines the minimum measured overlaps were 0.060 m into the caps and 0.074 m into the roadway. The west roadway endpoint is over the modeled Z 58 bank, and the east endpoint is over a lower bank around Z 49.6–49.8. The model explicitly retains elevated approaches and omits connecting ramps and local earthworks.
- **Manhattan and Queensboro.** Both road endpoints overlap the scene's bank/shore mesh vertically. Reviewed tower and anchorage bases, representative floor-beam and deck sections and the modeled crossing arrangements. Preserved the Bowery arch, the Queensboro channel openings and the stacked deck spacing. This was a visual-mesh audit with local triangle probes, so it does not certify clearances at every road, track or pedestrian intersection.
- Along-deck strip segments are emitted with shared end rings and capped bodies. Intentional openings, approach cutoffs, separate products and the navigable spans were preserved. No channel infill was added.

Re-read both JSONL payloads and checked the four-field shape, finite coordinates, local face indices, nondegenerate triangles and the 25,000-vertex cap. Measurements refer to the model geometry. No IFC export, physical foundation adequacy or bathymetric bearing was tested.
