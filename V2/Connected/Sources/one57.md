# One57 Park Hyatt New York

The model covers the hotel's mezzanine event spaces. The Onyx Ballroom is furnished for a banquet, with two walls of staggered onyx panels, gridded blue shades in three window bays, a mirrored tree screen, suspended rectangular light bars, patterned carpet, and set tables. The neighboring foyer has oak-toned walls and interpretive watercolor panels. The meeting wing includes the lounge and its timber screen, Library Table, Show Kitchen, Terrace Boardroom, and Residences One through Three.

## Published references

- Hyatt’s labeled mezzanine plan supplied the ballroom and foyer adjacency and the arrangement of the meeting wing. The photographs in its header informed the lounge screen, banquet room, and boardroom furnishings. [Mezzanine floor plan](https://assets.hyatt.com/content/dam/hyatt/hyattdam/documents/2021/08/17/1645/Park-Hyatt-New-York-Floor-Plan-English.pdf)
- Hyatt’s chart supplied published room dimensions, including the ballroom at 56 × 55 × 28 ft and the boardroom at 35 × 19 × 12 ft. The foyer outline is simplified from the plan. Its published bounding dimensions and listed floor area cannot both describe a single rectangle. [Capacity chart](https://www.hyatt.com/content/dam/hotel/propertysites/assets/park/nycph/documents/en_us/Park-Hyatt-New-York-Capacity-Chart-English10421.pdf)
- Two Hyatt photographs informed the offset rectangular seams in the illuminated onyx, horizontal shade lines, mirrored tree motif, and fixtures. The more recent banquet photo informed the brown chairs, ivory tablecloths, and yellow centerpieces. [Banquet photo](https://assets.hyatt.com/content/dam/hyatt/hyattdam/images/2022/06/09/1124/NYCPH-P0728-Onyx-Ballroom-Banquet.jpg/NYCPH-P0728-Onyx-Ballroom-Banquet.16x9.jpg) · [Social setup photo](https://assets.hyatt.com/content/dam/hyatt/hyattdam/images/2017/05/04/1120/Park-Hyatt-New-York-P103-Onyx-Room-Social-Setup.jpg/Park-Hyatt-New-York-P103-Onyx-Room-Social-Setup.4x3.jpg)
- The stone supplier confirms white onyx cladding and credits Yabu Pushelberg for the hotel interiors. Hyatt's wedding brochure describes the foyer's nature-inspired artwork and carpeting. [Walker Zanger project](https://www.walkerzanger.com/park-hyatt-new-york/) · [Hyatt event brochure](https://www.hyatt.com/content/dam/hotel/propertysites/assets/park/nycph/documents/en_us/special-events/Park-Hyatt-New-York-Brochure.pdf#page=12)

## Alignment and estimates

Vertices and camera coordinates use EPSG:32618 with (585000, 4515000) m subtracted from XY, and Z up. The generator uses the One57 anchor and rotation from the Manhattan tower footprint and checks them against the existing read-only tower dataset in V2/Manhattan.sqlite. The shared tower anchor is (1170.54387, −1771.11949), with the local axes rotated approximately 28.46° clockwise from grid east and north. Every model vertex falls horizontally within the tower’s podium footprint.

The Hyatt diagram is schematic and lacks a north arrow or surveyed elevations. The wing positions and ballroom orientation were fitted to the podium footprint. The mezzanine floor is estimated at 5.4 m above the podium datum, or shared Z 27.604 m. Secondary partitions, openings, furnishings, art and finish patterns are interpretive. The fixture glow, glass and mirror read through solid RGB colors because the mesh payload has one flat color per record. The boardroom includes French doors and a terrace threshold. The full outdoor terrace, vertical circulation, restrooms and other service rooms, and separate lobby-level spaces are outside this mezzanine model.

## Validation

195 mesh records, 141,606 triangles, and six cameras. The largest record has 7,920 vertices. Checks covered finite coordinates, RGB syntax, index bounds, nondegenerate triangles, tower-footprint containment, and clear camera centerlines to the nominated targets. Cameras are supplied for three ballroom angles, the foyer, lounge, and boardroom. Rendering is left to the integration pass.

Regenerate from this directory with `OPENBLAS_NUM_THREADS=1 ~/Manhattan/.venv/bin/python generate.py`.
