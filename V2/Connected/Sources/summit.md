# SUMMIT One Vanderbilt

The model follows the public visitor route from the B1 entrance and Launch corridor through OB1–OB3. It includes static interpretations of Kenzo Digital's Air and Yayoi Kusama's Clouds. The generator uses seeded procedural detail throughout.

| Level | Geometry and evidence |
| --- | --- |
| B1 | The accessibility playbook places an arc-shaped queue beside the Welcome Center, a narrow illuminated Launch route, the Rise elevator portals and a shop at its far end. The concourse connection, subsurface elevation, counter details and shop fixtures are estimates. |
| OB1 / 91 | A lit, curved Hall of Light leads into the southern double-height Transcendence room. A gridded silver floor, mirror-clad columns, glazing frames and an inner matte strip represent the daylight installation. Reflect occupies the west side and has white walls, a long white bench, two groups of irregular silver objects, discreet barriers and a tower-model plinth. Affinity occupies the north side with cool silver finish bands and 82 suspended Mylar orbs in a representative frozen arrangement. |
| OB2 / 92 | Transcendence wraps the central void with a silver-capped mezzanine and two circular portals with mirrored lining. Levitation has two west-facing glass step-outs over Madison Avenue, overhead cameras and a long white bench. Unity has a blue-white LED cloudscape opposite the north glazing. |
| OB3 / 93 | The south and west terrace has glazing frames, alpine planters, high tops and benches. The southeast Après lounge includes curved timber seating, café tables, a ribbed counter and a small vapor-fireplace treatment. Other visitor features include the terrace bar, pair of exterior Ascent lift cabins, Boutique shelves, Portal camera posts and Memento kiosks. |

## Placement

- Shared frame is EPSG:32618 minus (585000, 4515000) metres, Z up. The rotation and anchor come from One Vanderbilt's footprint. The generator reads and checks the named tower rows in the read-only city database, including the modeled 302–327 m mid-crown insert on packet `towers-46`. The anchor is (1226.14569, −3162.89573) with a modeled grade of 19.169 m. Local +X is east-southeast along the street grid, and local +Y is north-northeast along the avenues. Transform each local point by the tower rotation and add the anchor.
- OB1, OB2 and OB3 floors are 319.800, 326.136 and 332.232 m above modeled grade, or scene Z 338.969, 345.305 and 351.401 m. OB2 uses the operator's accessibility figure of 1,070 ft over Madison Avenue. The operator also markets Levitation as 1,100 ft high. The older playbook pairs the 1,210 ft Ascent top with an additional 120 ft of rise, implying 1,090 ft for OB3. OB1's floor-to-floor separation and B1's −5.6 m relative height are estimates.
- Room adjacency, openings and the terrace shape derive from the operator's unscaled visitor diagrams. Room dimensions, structural and fixture sizes, the B1 offset, Ascent track geometry, exact art counts and arrangements, and RGB finish swatches are inferred. The existing city shell has simplified intersecting crown prisms. Its opaque skins can cross these floorplates or mask windows. For the supplied interior cameras, hide the One Vanderbilt shell while keeping the surrounding skyline visible.
- The export carries opaque RGB mesh colors. Mirror finishes and metal forms use fixed color bands, glass uses open bays with edge detail, and Unity's cloud wall is an original procedural still. The model supports an interior scene and omits operating media, surveyed structure and inaccessible back-of-house spaces.

## Primary references

- [SUMMIT accessibility playbook, printed page 4](https://summitov.com/wp-content/uploads/2023/03/SUMMIT-One-Vanderbilt-NYC-accessibility-playbook-2023.pdf#page=5) — diagrams for B1 and all three observation levels, both portal positions, terrace footprint, amenity colors and visitor circulation.
- [SUMMIT accessibility guide and installation photos](https://summitov.com/accessibility/) — room-by-room finishes, art, mirrors and privacy paths, count of glass ledges, seating and café furnishings, and terrace planting.
- [Kenzo Digital's Air project](https://kenzodigital.com/project/air/) and [SUMMIT's Air guide](https://summitov.com/experience/air/) — installation authorship, silver orbs, cloud imagery and changing light.
- [Snøhetta's SUMMIT project](https://www.snohetta.com/projects/summit-one-vanderbilt) — architect's reference photography and project scope.
- [SUMMIT Levitation](https://summitov.com/experience/levitation/) and [SUMMIT Ascent](https://summitov.com/ascent/) — elevations, transparent cabins and the step-out position. [Earlier accessibility playbook](https://summitov.com/wp-content/uploads/2023/03/SUMMIT-One-Vanderbilt-accessibility-playbook-2023.pdf#page=6) — 120 ft rise and 1,210 ft high point.

The event deck listed in the shared landmark index describes a different, 72nd-floor venue. The observation model uses SUMMIT's visitor plans.

## Reproduction and checks

From this directory, run `OPENBLAS_NUM_THREADS=1 ../../../.venv/bin/python generate.py`. The generator checks registration, finite coordinates, triangle area after export rounding, zero-based index bounds and the 24,000-vertex record limit. It writes 260 geometry records with 133,078 triangles and 150,470 vertices. The largest record has 13,882 vertices. The camera file contains nine horizontal-FOV views. Sightline checks use the exported interior mesh. No render was requested in this handoff.
