# Solomon R. Guggenheim Museum replacement

`gugfix.jsonl` is one combined exterior and public-interior replacement. When integrating it into Manhattan V2, remove the coarse museum envelope `blocks-21543` (BIN 1046946) and the previous Guggenheim interior records to avoid overlapping shells. The adjacent buildings and city terrain remain separate. The review renders use a flat grade plane for context. That plane is absent from the packet.

The generator takes the rotunda axis and tower orientation from the read-only survey packet. Coordinates are meters, Z up, in EPSG:32618 with easting 585000 m and northing 4515000 m subtracted. The rotunda axis is [2840.435083, 181.495750] and local interior zero is Z 32.439678. The tower parapet follows the survey elevation, while the rotunda roof follows the dimensioned interior and oculus. This reconciles the openings and gallery pitch with the roof rather than inheriting the simplified survey crown.

The exterior includes the outward-swept concrete bands and recessed clerestories, annular roof with skylight flashing, the Fifth Avenue cantilever and recessed entry, the curved Monitor and its terrace, the glazed link, the supported High Gallery and theater foundation, and the limestone tower with slit windows and a glazed north panel. The interior retains the six-turn terrazzo promenade, oculus, elevator, folded stair, Monitor rooms and furnishings, tower galleries, and theater seating. The terminal gallery connects to the roof through two modeled incline runs in the tower junction. Their layout and gradients are modeling estimates and have no claim to represent the museum's access arrangements or an accessibility standard. The exact east service elevations, stone panel sizes, window dimensions, roof finishes and penthouse profiles are also estimates. RGB glazing is represented with solid-colored geometry. This is an architectural visualization mesh and has no building-code or watertight-solid certification.

## Sources

- Gwathmey Siegel project photographs and account document the glazed link, tower cladding, slit windows, terrace, and the recessed entry. [Architect's project record](https://www.gwathmey-siegel.com/2013/08/solomon-r-guggenheim-museum-2/)
- The museum timeline documents the 1992 addition and later restoration. [Guggenheim building timeline](https://www.guggenheim.org/about-us/architecture/timeline)
- The construction section provides the 11 ft ramp pitch and dimensioned cross-section. [George N. Cohen, construction account, p. 4](https://cdnassets.hw.net/cb/87/9a3502ae41a9bdeae153b892bad0/frank-lloyd-wright-27s-guggenheim-museum-tcm45-339863.pdf#page=4)
- The section, ground plan and original interior bibliography give the basis for the public rooms and circulation. [National Register nomination, Section 7](https://s3.amazonaws.com/NARAprodstorage/lz/electronic-records/rg-079/NPS_NY/05000443.pdf#page=4) · [Quinan, figs. 27–28](https://architecture-history.org/library/AJ/Frank%20Lloyd%20Wright%27s%20Guggenheim%20Museum.pdf#page=18) · [Original modeling notes](../../guggenheim/guggenheim.md)

## Verification

The updated packet has 391 records and 289,118 triangles. [Photo checks](../../../docs/audit/guggenheim.md) informed four west slit rows, the cantilevered terrace, dark lozenge fascia and paired roof ribs. The camera shift in the two comparison images keeps vertical lines parallel. [Export and validation instructions](../../detail/README.md).
