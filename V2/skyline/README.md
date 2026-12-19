# Rebuilding the skyline edition

The base is the original public V2 geometry database. The [build workflow](../../.github/workflows/skyline.yml) pins the download by SHA-256, regenerates the two study buildings, reconstructs the towers and adds four civic and street details. [The catalogue](../extension/catalog.py) maps short IDs to the 15 towers. The resulting 21 layers replace their counterparts in a copy of the base. All other layers retain the base geometry, including public transfers and illustrative utilities. The separate citywide façade packs remain optional.

## Reproduce the IFCs

Use Python 3, Node 22 and the repository checkout. In a clean directory outside the checkout, extract [the original database](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/manhattan-source-db.zip) and [the changed layers](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Skyline-Delta.zip) into separate directories named `original` and `skyline`. Set REPO to the absolute checkout path. Run these commands from the skyline directory.

```sh
python3 apply.py ../original/city.sqlite
python3 "$REPO/tools/export.py" city.sqlite Manhattan-Skyline.ifc
python3 "$REPO/tools/export.py" city.sqlite MySelection.ifc --layers wtc3,wtc4,oculus
```

The script refuses to overwrite a database. The [IFC-Lite exporter](../../tools/export.py) checks product counts against SQLite. The build also opens each landmark separately in [IFC-Lite WASM](../../wasm.mjs) and compares decoded product IDs with the number of triangulated sets. The split archive includes those results. Standalone layers share coordinates with the city. Load each location only once.

## Reading the evidence

* [Plan registration](../../docs/audit/wtc-plans.md) traces two different changes of section. The 3 WTC shoulders move in from opposite streets. At 4 WTC a single corner moves in, which changes the direction of an entire wall. The outline checks use the modeled cross sections at 110 and 260 m. The 230 m terrace height is estimated.
* [Uptown dimensions](../../docs/audit/uptown-controls.md) set the lower section of 220 Central Park South, the Central Park Tower cantilever and the area of Edge. The published heights for Edge disagree. We retained the operator’s 1,100 ft datum. The five open intervals at 432 Park have estimated elevations.
* [Historic towers](../../docs/audit/crown-controls.md) supplied the Woolworth setbacks and Chrysler ornament scale. Stone carving, crown curvature, terracotta, interior fit-outs, openings and glass colors are interpreted. The reconstructed Empire State mast levels represent landings.
* [Street observations](../../docs/audit/civic.md) guided additional cast-iron relief on Haughwout, clock and portico trim at Grand Central and nested west portal arches at St Patrick’s. The [architect’s description of the Oculus](https://prod.calatrava.com/motion/world-trade-center-transportation-hub-new-york.html) identifies the projecting banks of ribs. The extension lengths and fan angles are estimates registered to the earlier interior. These details do not certify every entrance or assembly.
* The two [museum comparison cameras](../extension/gugfix/cameras.json) use additional lens shifts in [verify.py](../extension/gugfix/verify.py). The overhead shot also uses a 119° roll. The rendered building is isolated from street context. The closest soffit grilles, ramp thickness and tower proportions still differ from the photos.

## Film

On Apple silicon, use the dependencies, edit list and audio from [the film recipe](https://github.com/louistrue/manhattan-ifc/releases/download/v2.0.0/Manhattan-Film-Recipe.zip). Use a fresh directory with the rebuilt city.sqlite, the [current full.py](film/full.py) with the extended harbor backdrop and [mac.py](film/mac.py) and only edit.txt under stable. Set RENDER_DEADLINE to a future Unix timestamp. Run `STREET_ONLY=1 python full.py`, then `python full.py`, then `python mac.py`. The second invocation skips completed shots. Follow the recipe to concatenate and mux the original score.

The camera origin is subtracted in double precision before conversion to GPU floats. The two street shots resolve a 7680 × 4320 color target to 1920 × 1080 using four bilinear samples per output pixel. Fine grating, fabric and paint can still shimmer in motion. The camera sequence selects layers by shot to keep the wide views practical.

## Grand Central on 42nd Street

To include the revised exterior, start from a fresh copy of the extracted Skyline directory **before** applying the delta. Install NumPy, SciPy, orjson, Pillow, Shapely 2 and pyproj. The [release workflow](../../.github/workflows/clock.yml) gives the full sequence.

```sh
export SKY_INPUT="$PWD/delta.sqlite" SKY_OUTPUT="$PWD/delta.sqlite" PYTHONPATH="$REPO:$REPO/V2"
(cd "$REPO/V2" && python3 skyline/clock.py)
python3 apply.py ../original/city.sqlite
python3 "$REPO/tools/export.py" city.sqlite Manhattan-42nd.ifc
python3 "$REPO/tools/export.py" delta.sqlite Grand-Central-Clock.ifc --layers gct
```

The script replaces the old figure group in the working delta. The clock hands, dial and Roman numerals are separate geometry from the surrounding stone. The [traced relief](relief.py) uses the photograph credited in [the source register](../../docs/reality/architecture/notes.md). The shape behind the figures and the cropped east edge are inferred. The front elevation is the best supported view.
