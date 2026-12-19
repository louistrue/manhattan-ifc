"""Upgrade existing IfcBuildingElementProxy IFC files to semantic IFC4X3.

Reassigns every IfcBuildingElementProxy to a concrete IFC4X3 class based on
its layer (ObjectType), preserves GlobalId, geometry, placements, styles, and
spatial containment, attaches structured IfcPropertySets and
IfcPresentationLayerAssignments, and validates against the IFC4X3 EXPRESS
schema and WHERE rules via ifcopenshell.validate.

Run with the project venv:
    .venv/bin/python tools/ifc_upgrade.py input.ifc output.ifc
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
import tempfile
from typing import Any

import ifcopenshell
import ifcopenshell.util.schema

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ifc_semantic import (
    SCHEMA_NAME,
    assign_presentation_layer,
    attach_property_sets,
    build_product_attributes,
    format_validation_summary,
    parse_metadata,
    resolve_entity_spec,
    validate_ifc,
)


def upgrade_ifc_file(
    input_path: Path,
    output_path: Path,
    *,
    validate: bool = True,
    express_rules: bool = True,
) -> dict[str, Any]:
    """Convert all IfcBuildingElementProxy entities in input_path to semantic IFC4X3."""
    ifc = ifcopenshell.open(str(input_path))
    if ifc.schema != SCHEMA_NAME:
        raise ValueError(
            f"Expected {SCHEMA_NAME} input file, got {ifc.schema!r} ({input_path})"
        )

    proxies = list(ifc.by_type("IfcBuildingElementProxy"))
    layer_cache: dict[str, ifcopenshell.entity_instance] = {}
    class_counts: Counter[str] = Counter()

    for existing_layer in ifc.by_type("IfcPresentationLayerAssignment"):
        if existing_layer.Name:
            layer_cache[existing_layer.Name] = existing_layer

    for proxy in proxies:
        layer_name = str(proxy.ObjectType or "unknown")
        raw_name = str(proxy.Name or "")
        key = str(proxy.Tag or "")

        spec = resolve_entity_spec(layer_name, raw_name)
        meta = parse_metadata(raw_name, key, layer_name)
        attrs = build_product_attributes(spec, meta)

        upgraded = ifcopenshell.util.schema.reassign_class(ifc, proxy, spec.ifc_class)
        upgraded.Name = attrs["Name"]
        if "Tag" in attrs and hasattr(upgraded, "Tag"):
            upgraded.Tag = attrs["Tag"]
        if hasattr(upgraded, "PredefinedType"):
            upgraded.PredefinedType = attrs.get("PredefinedType")
        # Enforce IFC4X3 CorrectPredefinedType WHERE rule:
        # ObjectType may only be populated when PredefinedType == 'USERDEFINED'.
        if hasattr(upgraded, "ObjectType"):
            upgraded.ObjectType = attrs.get("ObjectType")

        attach_property_sets(ifc, upgraded, meta)

        rep = upgraded.Representation
        if rep is not None and rep.Representations:
            for shape_rep in rep.Representations:
                assign_presentation_layer(ifc, layer_name, shape_rep, layer_cache)

        class_counts[spec.ifc_class] += 1

    remaining_proxies = len(ifc.by_type("IfcBuildingElementProxy"))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_path.parent) as tmp:
        tmp_path = Path(tmp) / output_path.name
        ifc.write(str(tmp_path))
        tmp_path.replace(output_path)

    result: dict[str, Any] = {
        "input": str(input_path),
        "output": str(output_path),
        "schema": ifc.schema,
        "upgraded_count": len(proxies),
        "remaining_proxies": remaining_proxies,
        "layers": len(layer_cache),
        "classes": dict(sorted(class_counts.items())),
    }
    if validate:
        result["validation"] = validate_ifc(output_path, express_rules=express_rules)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Input proxy-based IFC4X3 file")
    parser.add_argument("output", type=Path, help="Output semantic IFC4X3 file")
    parser.add_argument("--no-validate", action="store_true", help="Skip EXPRESS validation")
    parser.add_argument("--no-express-rules", action="store_true", help="Skip WHERE rule evaluation")
    parser.add_argument("--json", action="store_true", help="Print full JSON summary")
    args = parser.parse_args()

    summary = upgrade_ifc_file(
        args.input,
        args.output,
        validate=not args.no_validate,
        express_rules=not args.no_express_rules,
    )
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"Upgraded {summary['upgraded_count']} proxies in {summary['input']} -> "
            f"{summary['output']} (remaining proxies: {summary['remaining_proxies']})"
        )
        print("Classes:", json.dumps(summary["classes"]))
        if "validation" in summary:
            print(format_validation_summary(summary["validation"]))

    if "validation" in summary and not summary["validation"]["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
