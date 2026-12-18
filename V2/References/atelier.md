# Haughwout storefront displays

A street-level interpretation of the MINISO SoHo flagship at the E. V. Haughwout Building, 488–492 Broadway. MINISO identifies its shop entrance as 490 Broadway. Its flagship launch describes the plush assortment, compact packaged goods and skyline-inspired fit-out. The landmark documentation establishes the Broadway and Broome cast-iron frame. The three supplied model runs govern the mesh layout. Merchandise, fixture arrangements and colors are modeled interpretations, since current window-by-window stock was not verified. [MINISO flagship announcement](https://www.miniso.com/brand/news_96.html) · [SoHo Broadway Initiative](https://sohobroadway.org/soho-broadway-retail-roundup-2021/) · [NYC Landmarks Preservation Commission designation](https://s-media.nyc.gov/agencies/lpc/lp/0017.pdf)

## Geometry and placement

| Ground wall run | Bays | Triangles |
| --- | ---: | ---: |
| Broadway | 9 | 82,252 |
| Broome west | 10 | 101,672 |
| Broome east | 4 | 36,144 |
| Total | 23 | 220,068 |

The JSONL contains one [name, color, vertices, triangles] array per line and 1,341 objects. Coordinates are Z-up EPSG:32618 metres with 585000 and 4515000 subtracted from easting and northing. All triangle indices are zero-based and local to their object.

The fit-out follows the grade-level vertical datum of `facade.py` and uses its outward-positive offset. The rear face is at d = 0.16 m and the glazing datum at d = 0.38 m, providing a 0.22 m display pocket. Light-colored edge geometry and dark gaskets describe the glazing in the opaque RGB format. The middle doorway openings preserve visibility of the existing handles in Broadway bay 5, Broome west bay 10 and Broome east bay 3. Window heads and jambs are inset from the existing fascia and cast-iron column positions.

The displays include warm rear panels, shelf brackets and tickets, luminaires, molded plush toys, bottle caps, packaging and raised feature pedestals. Light fittings and labels use colored mesh faces. Lighting intensity, transparency and reflections depend on the consumer renderer. No people or image textures are included.

## Regeneration

From `~/Manhattan`, run:

```sh
.venv/bin/python V2/atelier/generate_atelier.py
```

The generator uses the Python standard library and atomically replaces `atelier.jsonl`. The output is an additive layer for the existing facade.
