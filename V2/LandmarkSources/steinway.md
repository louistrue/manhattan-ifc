# Steinway Hall reception room and hallway

Colored geometric reconstruction of the landmarked rotunda at 111 West 57th Street. The model uses the 2013 designation photography for the ivory display grand and takes architectural details from the designation report and restoration photographs. It represents a historic showroom arrangement assembled from these references.

## Sources

- The New York City Landmarks Preservation Commission designation describes the octagonal plan, roughly 35-foot height, Ionic arches, ram keystones, coffered pendentives, painted dome, display window, north balcony, east stair, and west hallway. Pages 16–26 show the historic interior, including the white grand and south drapery on page 19, the balcony and fascia lettering on page 21, and the dome motifs on page 24. Page 27 locates the designated space within the 57th Street frontage. [LPC designation LP-2551](https://s-media.nyc.gov/agencies/lpc/lp/2551.pdf)
- The restoration portfolio and photographs informed the warm plaster, contrasting green and pale marbles, painted panels, gold trim, and chandelier. [John Canning & Co. restoration portfolio](https://johncanningco.com/portfolio/old-steinway/)
- Restoration photography helped establish the room's visual proportion and relationship between the dome, arches, and floor. [Architectural Digest restoration coverage](https://www.architecturaldigest.com/story/the-rotunda-at-manhattans-historic-steinway-hall-shines-again)

## Registration and interpretation

The output uses EPSG:32618 minus (585000, 4515000) metres, Z up. The rotation and anchor are taken from the project's exact tower footprint and the anchor is checked against the read-only tower packets. In tower-local coordinates, the rotunda center is (-3.55, -23.72) m, with the south display facing 57th Street along local -Y. The visible model floor is at Z 18.905 m, approximately 0.27 m above the minimum tower packet Z. The octagonal main room is estimated at 11.30 m across opposing wall faces, and the 10.64 m crown height follows the report's approximate 35 feet. The center offset, width, relative placement and sizes of adjacent foyer, stair and hallway elements are estimates from photographs and the designation map. The north alcove ends at shallow opening proxies.

**Existing shell interaction.** Tower packets towers-75 and towers-79 include horizontal faces at Z 28.338 m. These cross the upper dome volume. Interior camera scenes should isolate the detailed interior or clip/suppress these shell faces. This extension leaves the source tower and database untouched.

The painted allegories, grotesques, composer portraits, brass furniture hardware, and other fine detailing are stylized colored geometry. Glass is represented by opaque color proxies and open bronze tracery. Piano and furniture geometry interpret the photographs. The short east stair and the adjoining hallway are contextual reconstructions within the available evidence.

## Reproduction and checks

Run from this directory with the Manhattan virtual environment.

```sh
OPENBLAS_NUM_THREADS=1 ../../../.venv/bin/python generate.py
OPENBLAS_NUM_THREADS=1 ../../../.venv/bin/python validate.py
```

The mesh has 138 records and 218,012 triangles, with at most 5,270 vertices per record. The geometric checks cover packet shape, finite coordinates, valid zero-based triangle indices, nondegenerate faces, budget, and five unobstructed camera center rays through the interior toward scene geometry. Camera composition and compositing with the city shell remain for the parent render.
