# Chrysler Building ground-floor lobby

The model follows the 1930 ground-floor plan. A narrow Lexington Avenue approach opens into the triangular concourse, with two octagonal piers ahead, East 43rd Street to the left, East 42nd Street to the right, and four elevator halls behind the piers. The model includes 28 paired elevator doors with geometric lotus marquetry, diagonal Siena travertine, veined Rouge Flammé marble, stepped Mexican onyx and Nirosta reflector fixtures, directory and shop fronts, a clock and information booth, and schematic curved stair approaches.

## Sources

- William Van Alen’s first-floor plan as published in *Architectural Forum*, October 1930. The ground-floor trace follows the street approaches, concourse, pier locations, and elevator hall mouths. [Public-domain plan scan](https://commons.wikimedia.org/wiki/File:Chrysler_Building_first_floor_plan.png)
- New York City Landmarks Preservation Commission designation LP-0996, especially printed pages 3–5. This identifies materials, the stepped onyx reflector system, the original information booth, the door motif and the ceiling imagery. [Designation report](https://s-media.nyc.gov/agencies/lpc/lp/0996.pdf)
- Photographs of the entrance and elevator hall illustrate the fixture rhythm and wall palette. [Landmark Interiors gallery](https://landmarkinteriors.nysid.net/landmarkinteriors-sub/gallery/chrysler-building/) · [Photographs and plan commentary](https://www.artificial.com.tr/en/articles/the-chrysler-building/)

## Registration and estimates

Coordinates use EPSG:32618 in metres, subtracting (585000, 4515000), with Z up. The generator matches the read-only tower packet anchor at (1496.600460, −3307.350389) and uses the footprint axes from `towers.py`. Its local +X axis points across Lexington into the building and +Y faces East 43rd Street. The plan trace is fitted to the Lexington, 42nd and 43rd Street faces of the tower shell. The flat interior floor is at Z 13.260 m, 0.120 m above the 13.140 m tower datum.

The main ceiling height of 7.85 m above the tower datum, the lower elevator ceilings, and construction details are estimates. Elevator door spacing and wood tones are approximated. The stair flights are abbreviated at the lobby boundaries, and the cabs are represented by their closed doors. The ceiling is an original faceted interpretation of Trumbull’s Atlas, ironworkers, aviation, natural forces, and Chrysler tower imagery. The lighting is represented by colored geometry. The existing tower mesh has generic frontage and stays available separately for integration.

Generate with `OPENBLAS_NUM_THREADS=1 ~/Manhattan/.venv/bin/python generate.py`. The JSONL contains 149 records and 218,784 nondegenerate triangles. The camera file contains five interior views with horizontal FOV in degrees.
