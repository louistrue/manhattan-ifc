# Semantic IFC4X3 Export & Upgrade Tools

These tools replace generic `IfcBuildingElementProxy` output with concrete **IFC4X3** entities, attach structured `IfcPropertySet` metadata, deduplicate `IfcSurfaceStyle` definitions, assign `IfcPresentationLayerAssignment` entries, and validate every output against the IFC4X3 **EXPRESS schema and `WHERE` rules** via `ifcopenshell.validate`.

## Setup

```sh
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
```

Requires `ifcopenshell` and `lark` (for EXPRESS `WHERE` rule evaluation).

## Tools

| Script | Purpose |
| --- | --- |
| [`ifc_semantic.py`](ifc_semantic.py) | Shared layer-to-IFC4X3 entity mapping, metadata parser, `IfcPropertySet` builder, style deduplication, layer assignment, and `validate_ifc()` helper. |
| [`ifc_export.py`](ifc_export.py) | Standalone exporter reading `.jsonl` or `.sqlite` geometry packets (including optional `storeys` table) and writing georeferenced (`EPSG:32618`) IFC4X3 files. |
| [`ifc_upgrade.py`](ifc_upgrade.py) | Upgrades existing proxy-based IFC4X3 files in place (writing to a new output file) via `ifcopenshell.util.schema.reassign_class`, preserving `GlobalId`, placements, geometry, styles, and spatial containment. |
| [`test_ifc_semantic.py`](test_ifc_semantic.py) | Pytest suite covering schema validity of all layer mappings, JSONL/SQLite export, proxy upgrade, Psets, style deduplication, and `express_rules=True` validation. |

## Usage

```sh
# Export from JSONL or SQLite packets (runs EXPRESS + WHERE validation by default)
.venv/bin/python tools/ifc_export.py input.jsonl output.ifc
.venv/bin/python tools/ifc_export.py Manhattan.sqlite output.ifc --layers blocks,bridges

# Upgrade an existing proxy-based IFC4X3 file
.venv/bin/python tools/ifc_upgrade.py legacy.ifc semantic.ifc

# Run tests
.venv/bin/pytest -v tools/test_ifc_semantic.py
```

Add `--json` for machine-readable output or `--no-validate` / `--no-express-rules` to skip validation when iterating on large files.

## What Changes in the IFC4X3 Output

- **Concrete IFC4X3 entities (zero proxies):** Maps Manhattan layers to `IfcBuiltElement`, `IfcCurtainWall`, `IfcCovering`, `IfcSlab`, `IfcPavement`, `IfcCivilElement`, `IfcGeographicElement`, `IfcPipeSegment`, `IfcDistributionChamberElement`, `IfcDistributionElement`, `IfcTrackElement`, `IfcStair`, `IfcSign`, `IfcFurniture`, `IfcFurnishingElement`, and `IfcTransportElement`. `ObjectType` is populated only when `PredefinedType == "USERDEFINED"` to satisfy `CorrectPredefinedType`.
- **Structured property sets:** Parses pipe-delimited names (`Name | BIN ... | doitt_id | mode | inferred glazing`) into a clean `Name` plus `Pset_ManhattanSource` and `Pset_NYCBuilding`.
- **Validation note:** Pavement `markings` map to `IfcCovering(.TOPPING.)` rather than `IfcSurfaceFeature` so standalone exports satisfy IFC4X3 `IfcFeatureElement.NotContained` and `IfcSurfaceFeature.AdheresToElement` rules.

## Scale Note

For very large models (such as the full 1.6 GB Manhattan master), run `ifc_export.py` or `ifc_upgrade.py` per part or landmark rather than loading the entire city into Python memory at once.
