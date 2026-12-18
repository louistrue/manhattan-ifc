# Manhattan V2 pedestrian access

`access.jsonl` uses one JSON array per mesh object, with fields `[name, "#rrggbb", vertices, faces]`. Vertices are absolute V2 XYZ in metres, with Z up. Faces are zero-based triangles. The `MTA-NNNN` prefix is a local ID assigned in rail-generator source order after its deduplication. Multiple objects can share an access ID.

`openings.geojson` is a terrain-cut handoff in V2 local XY metres. The coordinates are EPSG:32618 easting/northing minus [585000, 4515000]. Import the numeric coordinates directly into the local terrain operation. The MTA snapshot provides points. Each polygon follows the mouth of the corresponding modeled portal. For descending stairs the cut starts beyond the existing surface threshold and stops when the flight reaches 2.25 m of modeled cover, or at the end of that flight if shallower. Elevator cuts follow the clear space between the existing shaft walls. Street easements and station houses use their modeled opening, which may lie inside the real building envelope. Passage easements and rising entrances have no terrain polygon. Polygon overlap is possible at shared entrances.

## Integration

Use with the existing rail running geometry, platform slabs, mapped thresholds, headhouses, elevator shaft shells and **first** portal stair flights. Supersede the existing portal products named `inferred lower flight`, `inferred intermediate landing`, `inferred passage to platform`, `inferred landing` and `inferred elevator landing` (including the old lower-flight handrails). Loading both routing layers would leave the older direct links visible. Keep first-flight handrails. This release includes the continuation from the first flight or the modeled elevator floor and leaves the terrain cuts to the terrain author.

## How the routes were inferred

- Uses the V2 rail generator's deduplicated MTA entrance snapshot and start geometry. Station association is by GTFS stop ID, with the original generator's station/complex fallback for composite IDs. The twelve entries explicitly mapped to two constituents at West 4 St and 145 St carry a branch to each listed constituent.
- The platform landing is constrained to the top of a platform slab for the associated constituent. Candidate landings run along the generated platform centerline. A single lane is selected for each access/constituent. The mapped points lack platform direction and fare-control detail, so additional side-platform service is unverified.
- Routes use level slabs, separate step flights and landings. Candidate crossings prefer a clear track-overpass level with a stair descent aligned with the platform. Lower passages and bent concourses are also considered where the modeled section warrants them. Portal and platform endpoints constrain the route search.
- The clearance screen regenerates the track centerline using the same LRS slices and graded elevation samples used for `metro.jsonl`. It samples the proposed walkway profile against a nominal rail envelope. This is a model check. The public track data provide XY, and the rail, portal and station generators estimate elevation and section. Building interiors, utilities, structural bays, shared mezzanines, fare controls, passenger flow and accessibility were outside the available geometry. The elevator shells have no cabin or door operation. Candidate stair dimensions are schematic.

## Evidence and reproduction

`evidence.jsonl` maps each access ID back to source coordinates, access type, stop and complex, the selected platform lane, path endpoints and any remaining model conflicts. The first path point is the tie-in to the retained portal and the final point is on the platform top. The route search screens the nominal pedestrian/rail envelope, counts near-rail-height samples separately, and tracks low-cover samples on routes starting below grade. Legacy counts apply to the retained first flight or shaft envelope. Positive counts identify access IDs for review before using the inferred layout as clearance evidence.

From V2, run `../.venv/bin/python -B fusion/access/build.py` and `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ../.venv/bin/python -B fusion/access/verify.py`. The generator reads the existing snapshots, V2 grade grid and rail mesh packets. It opens no databases. Source attribution and the basis for estimated station levels are in `rail/rail.md`.

The input readback matched 294 platform slab vertex blocks and 1,724 first-flight, threshold and elevator-shaft vertex blocks at serialized precision. A rail spot check also matched 282 regenerated running-rail vertices against `metro.jsonl` across the Broadway BMT, Eighth Avenue IND and Seventh Avenue IRT families.

### Export readback

- 868 unique mapped accesses and 880 platform destinations across 149 constituent stops.
- 3,464 objects, 294,224 vertices and 332,940 triangles. The largest object has 1,672 vertices. All faces have valid zero-based indices and positive area.
- Every route starts at its modeled portal endpoint and finishes on the selected constituent platform top. Across all 880 destinations the farthest endpoint is 0.731 m from its nearest serialized mesh vertex, measured to a tread or slab edge.
- 800 valid opening polygons. The 68 omitted accesses comprise 51 indoor passage easements and 17 entrances modeled as rising. The cut footprints are estimates tied to the V2 portal meshes.
- The new routes had zero samples in the near-rail-height band (0.65 m below to 0.35 m above modeled running rail) within the lateral screen. A wider clearance envelope flags 112 accesses, including the D20 branch for MTA-0283. The nominal envelope test uses walkway half-width plus 1.70 m laterally and a walkway elevation band of −3.00 m to +4.85 m relative to modeled rail. Final new-route samples are spaced at most 0.40 m along the 3D path. Candidate screening does not establish a physical clearance guarantee.
- Among retained first flights and shafts, 98 have a nominal envelope flag and seven reach the near-rail-height band. Those inherited flags are MTA-0006 (Lexington Av/63 St), MTA-0341 and MTA-0343 (215 St), MTA-0345 through MTA-0347 (207 St), and MTA-0348 (Dyckman St). The specific modeled route and flag counts are in `evidence.jsonl`.
- 414 routes have a transfer level at least 0.50 m above the destination platform. Low-cover sampling flagged zero new routes that start below grade. This check uses the V2 grade grid.


