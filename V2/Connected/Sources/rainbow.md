# Rainbow Room at 30 Rockefeller Plaza

A color-mesh reconstruction of the 65th-floor ballroom, using the 2014 restoration as the finish reference. The model includes the compass-rose parquet and diamond bands, stepped silver-leaf dome, central chandelier with six concentric tiers of faceted drops, two smaller chandeliers, tall bronze casements with crystal veils, a west bandstand and balcony, curved eastern terraces with crystal-topped railings, and a supper-club table setting.

## References and interpretation

- The 2012 designation report supplies the 72 × 62 ft room dimensions, 32 ft dance floor, 41 ft dome, 24 tall windows on three sides, northwest approach, western stage and balcony, 10-point marquetry and concentric diamond bands, historic terrace arrangement and Caldwell fixtures. The report records changes to the terraces over time. The model uses one raised seating level in the eastern corners and a raised northwest entrance. [NYC Landmarks Preservation Commission, LP-2505](https://s-media.nyc.gov/agencies/lpc/lp/2505.pdf)
- The restoration architect documents the rebuilt floor, silver leaf, bronze, smoky mirrors, crystal replacements and crystal window veils. The model represents these with colored facets and geometry. The window openings are open for the city view, and the mirror and crystal colors approximate the finishes in an opaque color mesh. [Gabellini Sheppard Associates, Rainbow Room](https://www.gabellinisheppard.com/portfolio/rainbow-room)
- The operator’s event plan and gallery document the ballroom’s current use and appearance. Its 18 ft ceiling specification and the designation report’s approximately 24 ft window openings describe different vertical references. The model uses an approximately 7 m ceiling surround above the dance floor with a roughly 1 m stepped recess. The ceiling profile, chandelier dimensions and crystal counts, window subdivisions, wood grain, stage furnishings and table arrangement are approximate. The table layout leaves the dance floor clear. [Rockefeller Center venue and gallery](https://www.rockefellercenter.com/private-events/venue/rainbow-room/) · [Operator floor plan](https://cdn.sanity.io/files/bs9rmafh/main/df4f2521a26b02f757cb24b79e5636e5f2fefa4f.pdf)

## Registration and rendering

The generator opens `../../Manhattan.sqlite` read-only and derives orientation from the limestone shell packet `towers-52`. Its grid-east axis in EPSG:32618 points approximately (0.87772, −0.47918), with its grid-north axis perpendicular. The ballroom sits at the plaza-facing end of the eastern tower. The dance-floor center in the city mesh is **(1176.45267, −2505.12090, 255.65000) m**. XY uses the city offset of (585000, 4515000) m and Z is up.

Floor height is an estimate fitted to the tower mesh. The modeled finished floor and dome span approximately Z 255.65–263.63 m. The generator checks the model against the actual tower setbacks at Z 251.293, 263.293 and 270.293 m. The existing opaque tower facade may occlude the views through the tall windows. For the interior shots, use the provided inside cameras and hide or clip the conflicting exterior shell where needed. Light-colored cove and lamp meshes represent fixtures for the mesh renderer.

## Files and checks

`rainbow.jsonl` contains 199 packets and 217,472 triangles. Every packet has at most 24,000 vertices, finite coordinates, valid zero-based indices and nondegenerate triangles. `cameras.json` contains four inside views with horizontal FOV values. The generator tests each eye-to-target segment against the exported triangles.

Rebuild from this directory with:

```sh
OPENBLAS_NUM_THREADS=1 ~/Manhattan/.venv/bin/python generate.py
```
