# Civic landmark envelopes

Combine each addition with its matching interior layer from `Landmarks.sqlite`. Each JSONL record is `[name, color, vertices, faces]`, in absolute Manhattan V2 XYZ metres with Z up and zero-based triangle indices. The envelopes use the registrations in the existing project references. All interiors are retained as supplied. No replacement JSONL is needed for these envelopes.

| Addition | Matched city shell | Products | Vertices | Triangles | Largest product |
|---|---|---:|---:|---:|---:|
| Grand Central | `blocks-17558`, BIN 1035381 | 31 | 9,707 | 7,829 | 1,998 vertices |
| Schwarzman Building | `blocks-17281`, BIN 1034194 | 26 | 41,159 | 31,529 | 12,300 vertices |
| St. Patrick’s | `blocks-38574`, BIN 1081150 | 41 | 21,643 | 16,485 | 3,660 vertices |

## Evidence and changes

- **Grand Central.** A vertical projection test found 20,203 interior vertices over 0.15 m above the old survey roof inside its XY footprint. The original base is also near the Main Concourse floor, above the Dining Concourse. The new raised roof covers the vault and the lower wing roofs cover the remaining public-room extents. A perimeter enclosure, setback cover and foundation accommodate the Dining Concourse’s 60 points beyond the upper footprint, including the lower marble bands and end walls. The 42nd Street front follows the tall arched composition and gives the terminal a separate Tiffany dial and a stylized outline for the sculptural group. The décor and clock hands are schematic. [Terminal façade photo](https://grandcentralterminal.com/wp-content/uploads/2021/11/GCT_Hyatt_WebOffers_v2_102921-2.pdf#page=1) · [Architectural sections](https://grandcentralterminal.com/wp-content/uploads/2024/01/GCT_RETAIL_ArchDesign_Guidelines_100720-20-July-2010.pdf#page=8)
- **Schwarzman Building.** The survey projected roof sits below 15 interior vertices, in the eastern part of the plan. The addition uses lower wings, a raised central pavilion and a higher Bryant Park reading-room roof. It extends the three Astor Hall entrances across the former gap to the portico and grand stair. The ground event-room foundation and slab thickening under the first-floor cross corridor and third-floor Reading Room follow the modeled levels. No full floor plate spans the Astor stair and vault. The portico spacing and lion silhouettes are approximations. [Published plans](https://www.usmodernist.org/NYA/NYA-1911-05.pdf#page=10) · [Reading Room designation](https://s-media.nyc.gov/agencies/lpc/lp/2592.pdf) · [NYPL exterior photograph](https://old-digitalcollections.nypl.org/items/510d47dd-a6e5-a3d9-e040-e00a18064a99) · [NYPL architectural overview](https://shop.nypl.org/collections/must-have-accessories-for-your-next-adventure/products/nypl-architecture-blanket)
- **St. Patrick’s.** The source is a flat-topped footprint extrusion at Z 62.77 m. All existing interior vertices were beneath it, while the unbroken walls screened the stained glass from outside. The replacement envelope uses separate nave and transept roof volumes, lower aisle and Lady Chapel roofs, a foundation below the pavement, twin towers and spires, buttresses and façade cutouts. The west rose and clerestory openings use the interior registration. The bronze portals and furnishings come from the existing interior. Spire profiles, exterior leaded panes, buttress dimensions and much of the masonry detail are interpreted. The adjacent rectory is a separate city property. [NPS landmark nomination](https://npgallery.nps.gov/pdfhost/docs/NHLS/Text/76001250.pdf#page=5) · [Cathedral spire history](https://www.saintpatrickscathedral.org/archbishops-of-new-york) · [Restoration documentation](https://www.mbbarch.com/work/st-patricks-cathedral/)

The standalone assemblies use the new envelopes in place of the three city shell packets. If assembled later alongside the broader city, review the frontage and upper-layer batches in `overlays.log`. The strongest signals were `upper-v2-7464` at Grand Central, `frontage-v2-26363` and `frontage-v2-26364` at NYPL, and `frontage-v2-29225` at the cathedral. This is a triangle-centroid proximity screen against the source footprint and roof. Batches can include neighboring geometry. For a city cutaway, clip local overlay triangles and review terrain or viaduct layers separately, particularly at the terminal’s lower level. Grand Central train/platform areas, NYPL internal stacks and court reconstruction, and cathedral service rooms fall outside this public-interior model.

## Validation

`base-sections.log` records the survey roof samples and vertex counts. `validation.log` records successful JSONL, finite-coordinate, local-index, non-degenerate triangle, 25,000-vertex limit and opening-ray checks. Entrance rays sampled the Grand Central central entrance, the three NYPL approaches and the three cathedral portals. A separate exterior ray checked the opening in front of the cathedral rose. The new roof projection had zero above-roof interior vertices at the 0.15 m tolerance for all three buildings. NYPL and the cathedral had zero interior vertices outside the new roof XY footprint. The 60 Grand Central exceptions are below the Main Concourse datum in the Dining Concourse extent.

These tests cover vertical roof clearance and selected approach lines. Full triangle-intersection checks, surveyed surface accuracy, daylight, rendered views and importer readback remain unverified. Glazing in this four-field format is opaque. Envelope and trim pieces are independent display meshes. Several roof and decorative surfaces are open sheets.

Reproduce from `V2`, with single-threaded numerical libraries and both SQLite sources opened in read-only mode.

```sh
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=.:..:extension OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
../.venv/bin/python audit/civic/build.py
../.venv/bin/python audit/civic/validate.py
../.venv/bin/python audit/civic/section.py
../.venv/bin/python audit/civic/overlays.py
```
