# Metropolitan Museum of Art, Fifth Avenue

Two public visitor levels, with 305 individually named room outlines or groups of adjacent rooms. The Great Hall has a limestone colonnade, eight springing arches, three saucer domes and oculi, marble-colored floor bands, and balcony segments. The interior Grand Staircase connects the two modeled elevations. Gallery 131 includes a sloping window grid, a ceiling grid, the reflecting pool, and simplified masses for the platform, freestanding gate, pronaos, and sanctuary. The Greek and Roman courts, Medieval Sculpture Hall, Charles Engelhard Court, Lehman court, and Astor Court have distinct architectural features.

## Shell and registration

| Item | Value |
|---|---|
| Shell to filter for the dollhouse or section views | `blocks-40160` |
| City building identifier | BIN `1083810` |
| Survey identifier in the shell record | `120474` |
| Catalog name | The Metropolitan Museum, Fifth Avenue at East 82nd Street |
| Coordinates | EPSG:32618 minus `[585000, 4515000]`, absolute Z-up meters in the Manhattan scene |
| Map-to-model scale | 0.475 m/px for the 734 × 1700 reference render |
| Heading | 61.4° counterclockwise from local +X toward +Y, along Fifth Avenue toward the uptown end |
| Reference anchor | Map pixel `(370, 1058)` → project XY `(2531.37, -246.47)` at the entrance axis |
| Elevation | Sidewalk sampled at the foot of the entrance stair Z = 26.649 m. Floors 1 and 2 are modeled at Z = 30.10 m and 36.80 m. |

The Fifth Avenue frontage, opposing gallery wings, and park-side Lehman projection set the registration. Level 2 was aligned by shifting its map down 628 reference pixels before applying the same transform. Before clipping, the model shell projection covered about 99% of the traced room area on each floor. The generator clips gallery floors and partitions against the shared shell projection with a 0.35 m inset. The street stair deliberately projects beyond the shell. The exterior database packet is a single opaque building mesh. Use a section plane or hide its key for interior and overhead views.

## Camera positions

Use project XYZ in meters with +Z up. The target is a point to look at. Interior views are intended for eye-height shots with the shell filtered as needed.

| View | Eye XYZ | Target XYZ |
|---|---|---|
| Great Hall toward the Grand Staircase | `2526.37, -243.74, 31.76` | `2495.51, -226.91, 37.10` |
| Grand Staircase from the foot of the steps | `2500.93, -229.87, 31.76` | `2479.24, -218.04, 38.45` |
| Dendur across the reflecting pool | `2558.60, -108.21, 31.77` | `2530.43, -93.39, 33.25` |
| Leon Levy and Shelby White Court | `2476.31, -336.55, 31.75` | `2454.13, -344.48, 34.90` |
| Charles Engelhard Court | `2481.12, -117.36, 31.75` | `2458.03, -126.95, 36.40` |
| European Paintings rooms | `2449.44, -213.16, 38.45` | `2443.75, -193.83, 38.45` |
| Dollhouse above Fifth Avenue | `2648.73, -221.73, 163.10` | `2468.89, -216.19, 38.90` |

## Sources and assumptions

- The room outlines and numbers were traced by hand from the Met's public visitor map, mirrored by Civitatis. The PDF's production metadata dates this version to 2017, so its historic wing layouts and gallery numbers may differ from current installations. The Met's later event map corroborates the major level-one zones, Great Hall, and Dendur location. [Visitor map PDF](https://cdn.civitatis.com/estados-unidos/nueva-york/galeria/plano-met-quinta-avenida.pdf) · [The Met's 2023 floor maps](https://www.metmuseum.org/fr/-/media/files/events/programs/teen-programs/edu4891_tttm2023_soe_v6_digital_042723-final.pdf#page=3)
- The Great Hall's arch count, limestone, three shallow domes, and marble aggregate floor come from the Met's architectural description. Historic and recent photos establish the sightline from the hall toward the Grand Staircase. [The Great Hall, The Met](https://www.metmuseum.org/press-releases/the-great-hall-of-the-metropolitan-museum-of-art-2010-general-information) · [Great Hall photographs](https://lostnewengland.com/2020/06/great-hall-metropolitan-museum-of-art-new-york-city-1/)
- The pavilion and temple follow the Met's photographs and published temple plan and section. The sloping window wall is shown as framing, allowing a clear view through the gallery using opaque scene materials. The temple has architectural massing and simplified columns, with carvings and exhibited objects omitted. [Architectural history, p. 73](https://resources.metmuseum.org/resources/metpublications/pdf/The_Metropolitan_Museum_of_Art_An_Architectural_History_The_Metropolitan_Museum_of_Art_Bulletin_v_53_no_1_Summer_1995.pdf#page=73) · [Temple of Dendur plan and section](https://www.metmuseum.org/essays/temple-of-dendur-architecture-and-ritual) · [Gallery 131 and reflecting pool](https://www.metmuseum.org/perspectives/temple-of-dendur-2)
- The two-story Roman court, barrel vault in the Jaharis Gallery, and skylit American Wing court follow the Met's department descriptions. Court furnishings and artworks are omitted. [Greek and Roman Art](https://www.metmuseum.org/de/departments/greek-and-roman-art) · [American Wing](https://www.metmuseum.org/departments/the-american-wing)
- The visitor diagrams provide approximate relationships and shapes. Floor heights above the sampled grade, door positions, wall thicknesses, vault profiles, finishes, and smaller room subdivisions are modeling estimates. Gallery roofs are generally open for cutaway viewing. The model covers public architectural spaces on Floors 1 and 2, and leaves out basements, mezzanines, most services, and upper floors.

## Regeneration

From `~/Manhattan`:

```sh
OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python V2/met/generate.py
```

`layout.py` contains the map traces. `generate.py` uses the existing NumPy, Shapely, and orjson environment, reads the shared SQLite shell in read-only mode, and loads the existing terrain grid. It outputs `[name, "#rrggbb", vertices, triangles]` records with three-component vertices and zero-based triangle indices. It writes and replaces only the JSONL in this directory.
