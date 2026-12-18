# Manhattan V2 pedestrian scan bank

Ten different fully clothed adults from **HSRD-100 by Digital Reality Lab, modified**, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Dataset and license statement](https://huggingface.co/datasets/digitalrealitylab/HSRD-100) · [Publisher and attribution guidance](https://www.digitalrealitylab.com/blog/hsrd-100/).

The source identifier in each filename and record matches the pose ID in HSRD-100. The source archive for each pose is its `Scan-LOD1.zip` at dataset revision `d4d8029fd97e4823573555a5812743d21553693a`. The descriptions below reflect the rendered scans. Heights are export targets based on the publisher's standing-height metadata, applied to each posed mesh including hair, hats and shoes.

| JSONL | Visible pose and clothing | Height (m) |
| --- | --- | ---: |
| [HSR0015-Body-035](HSR0015-Body-035.jsonl) | Stepping, striped green sweater, blue jeans and boots | 1.63 |
| [HSR0023-Body-017](HSR0023-Body-017.jsonl) | Walking, blue sweater and blue jeans | 1.67 |
| [HSR0027-Body-025](HSR0027-Body-025.jsonl) | Walking, patterned hoodie and red sneakers | 1.64 |
| [HSR0028-Body-010](HSR0028-Body-010.jsonl) | Looking at phone, gray coat and blue beanie | 1.63 |
| [HSR0040-Body-004](HSR0040-Body-004.jsonl) | Standing with crossed arms, olive jacket and jeans | 1.80 |
| [HSR0042-Body-008](HSR0042-Body-008.jsonl) | Standing on a phone call, green jacket and black pants | 1.79 |
| [HSR0081-Body-020](HSR0081-Body-020.jsonl) | Walking, patterned shirt and light blue jeans | 1.75 |
| [HSR0102-Body-019](HSR0102-Body-019.jsonl) | Standing and looking at phone, green sweater and white sneakers | 1.66 |
| [HSR0112-Body-036](HSR0112-Body-036.jsonl) | Walking, gray cardigan and trousers | 1.65 |
| [HSR0161-Body-006](HSR0161-Body-006.jsonl) | Walking, dark hoodie, bucket hat and tan sneakers | 1.72 |

## Mesh format and changes

One JSONL per subject and one `[name,"#rrggbb",vertices,triangles]` record per color. Vertices are `[x,y,z]` in metres and triangles are zero-based triples indexing their own record. All records in one file share the same name and coordinate frame. The natural body heading is +Y and Z is up, as confirmed by views from eight azimuths. The lowest sole sits at Z=0, with the horizontal origin centered on the bounds of the foot geometry within 8 cm of ground. Individual captured head turns and strides are preserved.

The generator reduces each LOD1 mesh from about 100,000 triangles to about 18,000. It projects four samples per reduced face onto the original textured surface, averages the diffuse samples in linear light, then quantizes each figure to 32 sRGB face colors. It removes zero-area faces after rounding positions to micrometre precision and compacts the vertex indices within each color record.

[Rendered export review](scan-review.jpg) shows the actual JSONL geometry and colors from the front, three-quarter and side views. The review script checks palette and triangle counts, finite positions, the coordinate origin, target heights, face areas and index bounds.

## Regeneration

Run from this directory with Python 3.12 and `uv`. The downloader uses `curl` and fetches the ten LOD1 archives sequentially under `source/`.

```sh
uv venv --python 3.12 .env
uv pip install --python .env/bin/python -r requirements.txt
.env/bin/python fetch.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .env/bin/python generate.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .env/bin/python review.py
```
