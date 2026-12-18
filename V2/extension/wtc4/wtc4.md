# 4 World Trade Center public lobby

150 Greenwich Street. Fumihiko Maki's 46–47 ft lobby is a long, quiet gallery facing the memorial. The model follows the street-level plan's west-facing public strip, with tall glazing, two white reception desks, widely spaced white columns, pale Oiros paving and a polished Swedish black granite core wall. White Thassos marble closes much of the north return. Three warm anigre elevator passages lead to the nature installations.

## Sources

- [Maki and Associates project description](https://www.maki-and-associates.co.jp/projects/WTC?lang=en), [Adamson and AAI project description](https://www.adamson-associates.com/project/4world-trade-center/) and [Silverstein opening description](https://www.silversteinproperties.com/news/4-world-trade-center-opens) for façade, orientation, public space and height.
- [Cushman & Wakefield street-level plans, page 15](https://assets.cushmanwakefield.com/-/pmedia/262134/0/the-retail-at-wtc-brochure.pdf#page=15) for the Greenwich frontage, entrance limits and lift-core arrangement.
- [The Architect's Newspaper lobby coverage](https://www.archpaper.com/2014/01/four-world-trade/) and [Observer stone report](https://observer.com/2011/01/exclusive-inside-the-4-world-trade-center-lobby/) for desk count, black granite, white Thassos, Oiros and bookmatched anigre.
- [WTC art catalog](https://wtc.art/artwork/kozo-nishino/) and [ARTCOURT Gallery installation imagery](https://www.artcourtgallery.com/eng/projects/3599/) for Kozo Nishino's *Sky Memory* (2013). The 98 ft diameter and seven-section lattice inform the truss geometry. Its position is fixed in this model.
- [WTC art catalog](https://wtc.art/artwork/tara-donovan/) for Tara Donovan's *Untitled* (2022). Its irregular field of soldered springs is approximated with hand-placed clusters of procedural steel loops.
- [Sanan Media](https://www.sanan.com/shortcuts) and [WTC art catalog](https://wtc.art/artwork/thinc-design-sanan-media/) for the three time-lapse media installations. The panels show procedural static interpretations of forest, water and sky imagery. Their order is estimated.

## Alignment and assumptions

Coordinates use EPSG:32618 minus (585000, 4515000), metres, Z up. The Greenwich face was fitted to the west edge in read-only city packet `towers-137`, with local origin (-1586.094, -7942.037, 3.285) and local north along (14.895, 55.44). The model is inset from the existing façade. The assumed finish floor sits 14 mm above the shell's 3.271 m sill, with a ceiling soffit about 14 m above that floor. The major column spacing is 24.38 m.

Lobby thickness, detailed portal and entry dimensions, and art mounting geometry are interpretive estimates. The RGB-only meshes capture the dark granite panel rhythm and the clear glazing's metal frames. Mirror reflections, transparent glass, moving artwork and playable media require renderer materials or media support. The adjacent retail suites and tenant areas are outside the public lobby model.

## Generate and validate

From this folder run `OPENBLAS_NUM_THREADS=1 ~/Manhattan/.venv/bin/python generate.py`. Output is `wtc4.jsonl` and `cameras.json`.

Verified 191,196 triangles in 481 records, maximum 17,700 vertices per record. Validated finite coordinates, zero-based indices, nondegenerate triangles, and containment in the tower podium ground footprint. Four camera center rays were checked against the output meshes.
