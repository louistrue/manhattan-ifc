# St. Patrick’s Cathedral interior

Fifth Avenue, Manhattan. A reference-based reconstruction of the public worship spaces in their restored configuration, with the historic Kilgen Gallery Organ installed. The export contains the narthex and bronze portals, seven nave bays, two side aisles, a crossing and transepts, choir and apse, ambulatory and Lady Chapel. Furnishings include oak pews, side devotional altars, the baptistery font, the high altar and bronze baldachin, the marble pulpit, gallery and chancel organ cases, and chandeliers. The plaster vault webs, carved ribs and window tracery are separate surfaces.

## Match in the shared model

| Field | Value |
|---|---|
| Database and table | `V2/Manhattan.sqlite`, `geometry` |
| Shell SQL key and packet key | `blocks-38574` |
| Layer and identifiers | `blocks`, BIN **1081150**, source footprint **328637** |
| Shell name | Saint Patrick's Cathedral, Fifth Avenue between East 50th and 51st Street |
| Adjacent separate property | `blocks-38573`, BIN **1081149**, rectory. Keep as context. |
| XY basis | EPSG:32618 metres minus (585000, 4515000), Z up |
| Plan origin | (1371.6425, −2519.2240), midpoint of Fifth Avenue shell facade edge |
| Liturgical east and north | East (+0.88446417, −0.46660811), north (+0.46660811, +0.88446417) |
| Eastward grid azimuth | 117.814° clockwise from UTM grid north |
| Z datum | Main floor Z **21.87 m**. Grade at the entrance setback is 21.074 m. The floor uses a +0.80 m threshold estimate. |
| Other levels | West gallery floor 29.20 m, sanctuary platform 22.305 m, high altar predella 22.758 m, aisle vault crown 36.82 m, nave vault crown 56.01 m. |
| Mesh extent | (1365.857, −2577.656, 21.785) to (1474.868, −2505.683, 56.180) m |

Authoring units are metres at 1:1 scale. Convert any authoring point `(s, n, h)` with `origin + s·east + n·north` for XY and `21.87 + h` for Z. The main nave has a 14.63 m column-centre span, a 7.92 m first bay and six 7.01 m bays. The nave vault crown is 34.14 m above floor. The shell footprint spans about 117 m along its axis through the Lady Chapel and about 45.9 m across the transepts. The historical 53 m exterior transept dimension includes construction beyond the width represented by the shared footprint. The model fits the transept arms to the available width and uses the historical dimensions for the nave and its section.

The shell is a low-detail closed extrusion with a flat top at Z 62.77 m. Use the shell for exterior context, camera cutaways and matching. The existing shell side faces will occlude exterior views of the modeled glass. For daylit interior rendering or near-shell section views, hide or clip `blocks-38574` in the scene. The JSONL has opaque per-mesh colors. Colored glass is tessellated with lead backing, and the Lady Chapel acoustic screen is shown by its perimeter and door divisions.

## Public sources and reconstruction assumptions

- The 2019 cathedral visitor plan locates the narthex, two seating blocks, aisles, crossing, raised sanctuary, ambulatory, baptistery, Guadalupe chapel and Lady Chapel. The room positions and bay sequence follow this plan, with longitudinal placement constrained by the shell footprint. [Archived cathedral virtual tour, PDF page 8](https://rd.uqam.ca/Tekakwitha/I/NYSPC/cathedral/W.pdf#page=8)
- The National Historic Landmark nomination records a 332 ft exterior length before the Lady Chapel, a 174 ft exterior transept span and a 112 ft interior vault. Historical descriptions give a 48 ft nave span and 26 ft first bay followed by 23 ft bays. The same period descriptions guide the arched aisle window and the four-light clerestory. [NPS nomination, page 5](https://npgallery.nps.gov/pdfhost/docs/NHLS/Text/76001250.pdf#page=5) · [Historical illustrated interior description, pp. 20–23](https://upload.wikimedia.org/wikipedia/commons/9/96/Books_from_the_Library_of_Congress_%28IA_saintpatrickscat00west%29.pdf#page=32)
- MBB restoration photographs and the LPC presentation guide the light plaster ribs, pale marble, dark pews and suspended lights. They also document the glass insertion to the Lady Chapel. Surface colors, individual carvings, furniture counts and positions, and window iconography are approximated. The nave and Lady Chapel use procedural colored panes and cast tracery. The west rose uses its published 26 ft diameter as a dimensional reference. [MBB Architects conservation project](https://www.mbbarch.com/work/st-patricks-cathedral/) · [NYC LPC restoration presentation](https://www.nyc.gov/assets/lpc/downloads/pdf/presentation-materials/20180313/St.%20Patrick%27s%20transfer%20air%20rights..pdf#page=23) · [Rose window description](https://en.wikipedia.org/wiki/St._Patrick%27s_Cathedral_(New_York_City)#Facade)
- The high altar depicts the 1942 Maginnis & Walsh marble altar and bronze four-pier baldachin, with a 3.7 × 1.2 m mensa. Ciborium ornament and liturgical furnishings are stylized. [Cathedral high altar and baldachin](https://www.saintpatrickscathedral.org/the-high-altar-baldachino)
- The west gallery and chancel organ cases depict the historic installed Kilgen instruments. The cathedral reports that the Gallery and Nave organs were dismantled starting in May 2025 and estimates their return in spring 2027. Case, visible pipe groups and console are visual approximations. Coverage is confined to above-grade public interiors. [Cathedral organ history and campaign status](https://www.saintpatrickscathedral.org/the-organs-of-st-patricks-cathedral) · [NYCAGO archival case photography](https://www.nycago.org/Organs/NYC/html/StPatrickCath.html)

## Recommended cameras

All points use the shared model’s absolute local metres. Use world up `(0, 0, 1)`. Horizontal field of view is a starting point.

| View | Eye (X, Y, Z) | Look at (X, Y, Z) | Horizontal FoV |
|---|---|---|---:|
| Nave from Fifth Avenue end | (1381.513, −2524.431, 23.530) | (1441.338, −2555.993, 30.270) | 84° |
| Crossing and high vault | (1408.790, −2538.822, 23.550) | (1420.288, −2544.887, 46.370) | 84° |
| South aisle and side glass | (1390.437, −2541.463, 23.550) | (1409.337, −2550.643, 29.270) | 84° |
| High altar and baldachin | (1430.123, −2550.076, 23.860) | (1441.515, −2556.086, 26.970) | 76° |
| Reverse toward organ and rose | (1396.584, −2532.382, 23.570) | (1376.684, −2521.884, 35.020) | 84° |
| Lady Chapel altar | (1462.444, −2567.851, 23.520) | (1471.111, −2572.423, 26.620) | 78° |

## Generate and validate

Run from `~/Manhattan`.

```sh
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python V2/patrick/generate.py
```

The generator reads the shell packet in SQLite read-only mode, samples the project grade grid, and writes `patrick.jsonl` atomically. Each record is `[name, "#rrggbb", [[x,y,z],…], [[a,b,c],…]]` with zero-based indices and millimetre-rounded coordinates. The final mesh contains **834 records, 377,110 triangles and at most 5,530 vertices per record**. All vertices fit the shell footprint within the 20 mm registration tolerance. An independent serialized-data check verified unique names, valid colors, finite coordinates, index ranges and nonzero triangle areas. Representative nave, aisle, high altar, organ and Lady Chapel cameras were reviewed with a simple local shaded render during development. SHA-256 `aacc99fb46c31254d2156e670a2d74699a6ab9c9a63cb5b27d45a9840d771b4a`.
