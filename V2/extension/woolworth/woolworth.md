# Woolworth Building interior

The geometry reconstructs the public interior at 233 Broadway as a Broadway vestibule, two intersecting vaulted arcades with a raised crossing, Park Place and Barclay Street elevator galleries, and the Marble Hall with the former Irving National Bank stair and clock. The model includes blue, green, and gold glass tesserae with red accents, Skyros marble paneling, Gothic cornices and bronze tracery, revolving doors, mailboxes, portrait grotesques, gallery triptychs, and the blue-green coffers and leaded skylight above the stair.

## Sources

- NYC Landmarks Preservation Commission LP-1121, especially description on printed pages 11–12 and the first-floor and mezzanine plans on PDF pages 17–18. The plans establish circulation, gallery openings, elevator spacing, and the sequence of vestibule, crossing, stair hall and smaller rear hall. [Interior designation report](https://s-media.nyc.gov/agencies/lpc/lp/1121.pdf)
- The Skyscraper Museum’s centennial exhibition provides views of the arcade and Marble Hall, including the distinction between the Byzantine mosaics and the coffered skylight. [Lobby walkthrough](https://old.skyscraper.org/EXHIBITIONS/WOOLWORTH/lobby.php)
- The Cass Gilbert Society identifies the Irving National Bank stair and the portrait caricatures. [Woolworth Building history](https://cassgilbertsociety.org/works/nyc-woolworth-bldg/)
- The Tribeca Citizen tour photographs show the gilded mosaic vault, marble stair, and polychrome ornament. [Inside the Woolworth Building](https://tribecacitizen.com/2011/12/18/inside-the-woolworth-building/)

## Registration and estimates

The generator takes the anchor and bearing from the existing tower footprint and verifies the anchor against the read-only tower packet in V2/Manhattan.sqlite. The model uses EPSG:32618 minus (585000, 4515000), in metres with Z up. The tower anchor is approximately (−1235.749, −7689.934). Local +X points toward Broadway and local +Y toward Park Place. The lobby floor is at Z = 9.879 m, estimated from the Broadway shell base plus 0.32 m. The gallery floor is 3.52 m above the lobby, the barrel springing is 5.75 m above it, and the cupola reaches approximately 9.55 m above it.

The shell footprint has a west notch across the lobby centerline. The reconstruction shifts the crossing east and compresses the west arcade, Marble Hall, and rear passage to fit east of that notch. The modeled stair rises toward the far side of the Marble Hall as interpreted from the floor-plan sheets. The designation text calls the upper bank entrance eastern, so the stair orientation needs verification against a measured plan. Heights, landings, moulding profiles and finishes are estimated. The mosaic motifs, mural figures, bronze reliefs, and glass patterns are procedural interpretations. Skylight inscriptions and the detailed portrait likenesses are omitted.

## Geometry and cameras

Run `OPENBLAS_NUM_THREADS=1 ~/Manhattan/.venv/bin/python generate.py` here. The result contains 169 mesh records and 186,160 triangles. Every record was checked for finite coordinates, valid indices, nonzero triangle area, and the 24,000-vertex limit. The generator also checks the full model against the notched tower footprint. All five eye-to-target segments in cameras.json were checked against the exported triangles for obstruction. Camera framing has not been rendered.
