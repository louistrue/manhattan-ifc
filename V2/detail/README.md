# From comparisons to IFC

The two studies replace the shared city layers for the Guggenheim Museum and the Schwarzman Building. The citywide relief files are **additive**. Load them alongside a city, one part at a time. All coordinates use UTM zone 18N with the same 585000 m east and 4515000 m north offset.

## Reproduce the studies

From the repository root, use Node 22 and Python 3.12. The build uses saved survey control points, axes and grade samples so it can run without the unpublished intermediate database. See the registration functions in [the museum](../extension/gugfix/generate.py) and [the library](../nypl/generate.py) to recover the controls from the upstream survey. The first step also builds and checks both IFCs independently.

```sh
python -m pip install numpy shapely orjson mapbox-earcut
npm ci --prefix qa --ignore-scripts
bash V2/detail/studies.sh
# Extract city.sqlite from the published manhattan-source-db.zip first.
python V2/detail/assemble.py city.sqlite study.sqlite
python tools/export.py study.sqlite Manhattan-Study.ifc
```

The new database path must be unused. The assembler copies the original database, removes both old layers and their containment entries and inserts the two new packets. It retains the library's three public level groups. The museum ramp spans multiple levels, so its products use site containment. [IFC-Lite](../fusion/city.mjs) writes the tessellation, colors, placement and map conversion. Its [WASM reader](../../wasm.mjs) compares represented product counts with decoded IDs for the standalone files.

## Find the remaining blank faces

```sh
python V2/detail/test_detail.py
python V2/detail/survey.py city.sqlite 0 8
python V2/detail/build.py walls-0.jsonl parts
```

Repeat with indices 1 through 7 for the other strips, ordered by south bounding coordinate. Every strip sees neighbors from the entire city. Each output ledger records the source key, name, profile, evidence, numbered part, triangle count and counts of individual details. A null part means no geometry was safe to add under these rules. To change the split, choose a different strip count in the survey. For separate file sizes, adjust the 480,000-triangle budget in the builder.

1. [Wall analysis](coverage.py) projects vertical triangles into local planes, subtracts sections of neighboring buildings and masks areas near existing window panels. Party walls, narrow slivers and sloped surfaces are potential sources of omissions. Trim can be added above existing glazing.
2. [Building profiles](typology.md) estimate bay width, pitch, finish and glass from available metadata. The widest qualifying unserved ground-level face is used as a possible frontage. Its entrance, retail canopies and windows are visual suggestions. No storefront tenancy, passage or opening in the solid host is asserted.
3. [Roof analysis](roofs.md) looks for flat areas, including light wells. The builder sets a narrow raised curb inside accepted boundaries. It avoids placing speculative tanks or mechanical equipment.
4. [The builder](build.py) checks geometry after decimal rounding and runs IFC-Lite readback on every part. The checks detect malformed geometry and missing represented products. They cannot establish architectural accuracy, lot ownership or clearances to every fixture.

The survey unit is a geometry record. Separate wings may belong to one address. The fifteen tower models and other special layers have their own [photographic](../../docs/audit/civic.md) and [plan](../../docs/audit/towers.md) reviews. A detected panel on an otherwise blank wall does not establish that its design matches the real building.
