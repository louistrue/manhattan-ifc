"""Export Manhattan JSONL or SQLite geometry packets to semantic IFC4X3.

Uses IfcOpenShell instead of the legacy proxy-only writer so every product is
exported as a real IFC4X3 entity class with structured IfcPropertySets,
deduplicated IfcSurfaceStyles, IfcPresentationLayerAssignments, EPSG:32618
georeferencing, and automatic EXPRESS schema + WHERE-rule validation.

Run with the project venv:
    .venv/bin/python tools/ifc_export.py input.jsonl output.ifc
    .venv/bin/python tools/ifc_export.py Manhattan.sqlite output.ifc --layers blocks,bridges
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
from typing import Any, Iterator
import uuid

import ifcopenshell
import ifcopenshell.api.aggregate
import ifcopenshell.api.context
import ifcopenshell.api.georeference
import ifcopenshell.api.project
import ifcopenshell.api.root
import ifcopenshell.api.spatial
import ifcopenshell.api.unit
import ifcopenshell.guid

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ifc_semantic import (
    EPSG_CODE,
    SCHEMA_NAME,
    WORLD_ORIGIN_EASTINGS,
    WORLD_ORIGIN_NORTHINGS,
    assign_presentation_layer,
    attach_property_sets,
    build_product_attributes,
    format_validation_summary,
    get_or_create_style,
    parse_metadata,
    resolve_entity_spec,
    validate_ifc,
)


def deterministic_guid(key: str) -> str:
    """Generate a deterministic 22-character IFC GlobalId from a packet key."""
    return ifcopenshell.guid.compress(
        uuid.uuid5(uuid.NAMESPACE_URL, f"https://manhattan-ifc/Manhattan-2026/{key}").hex
    )


def create_placement(
    ifc: ifcopenshell.file,
    relative_to: ifcopenshell.entity_instance | None = None,
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> ifcopenshell.entity_instance:
    pt = ifc.create_entity("IfcCartesianPoint", Coordinates=[float(c) for c in location])
    axis = ifc.create_entity("IfcAxis2Placement3D", Location=pt)
    return ifc.create_entity("IfcLocalPlacement", PlacementRelTo=relative_to, RelativePlacement=axis)


def init_ifc_project(name: str, description: str) -> tuple[
    ifcopenshell.file,
    ifcopenshell.entity_instance,
    ifcopenshell.entity_instance,
    ifcopenshell.entity_instance,
]:
    """Create a georeferenced IFC4X3 project skeleton."""
    ifc = ifcopenshell.api.project.create_file(version=SCHEMA_NAME)
    project = ifcopenshell.api.root.create_entity(
        ifc, ifc_class="IfcProject", name=name
    )
    project.Description = description

    ifcopenshell.api.unit.assign_unit(
        ifc,
        length={"is_metric": True, "raw": "METRE"},
        area={"is_metric": True, "raw": "SQUARE_METRE"},
        volume={"is_metric": True, "raw": "CUBIC_METRE"},
    )

    model_ctx = ifcopenshell.api.context.add_context(ifc, context_type="Model")
    body_ctx = ifcopenshell.api.context.add_context(
        ifc,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=model_ctx,
    )

    site = ifcopenshell.api.root.create_entity(ifc, ifc_class="IfcSite", name="Manhattan")
    site.ObjectPlacement = create_placement(ifc, relative_to=None, location=(0.0, 0.0, 0.0))
    ifcopenshell.api.aggregate.assign_object(ifc, products=[site], relating_object=project)

    ifcopenshell.api.georeference.add_georeferencing(ifc)
    ifcopenshell.api.georeference.edit_georeferencing(
        ifc,
        projected_crs={"Name": EPSG_CODE},
        coordinate_operation={
            "Eastings": WORLD_ORIGIN_EASTINGS,
            "Northings": WORLD_ORIGIN_NORTHINGS,
            "OrthogonalHeight": 0.0,
            "XAxisAbscissa": 1.0,
            "XAxisOrdinate": 0.0,
            "Scale": 1.0,
        },
    )
    return ifc, project, site, body_ctx


def iter_packets_from_jsonl(
    path: Path,
    layers_filter: set[str] | None = None,
) -> Iterator[list[Any]]:
    with path.open("rb") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            packet = json.loads(line)
            if layers_filter and packet[0] not in layers_filter:
                continue
            yield packet


def iter_packets_from_sqlite(
    path: Path,
    layers_filter: set[str] | None = None,
) -> Iterator[list[Any]]:
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        has_storeys = bool(
            db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='storeys'"
            ).fetchone()
        )
        params: list[Any] = []
        where = ""
        if layers_filter:
            sorted_layers = sorted(layers_filter)
            where = "WHERE g.layer IN (" + ",".join("?" * len(sorted_layers)) + ")"
            params.extend(sorted_layers)
        if has_storeys:
            query = (
                f"SELECT g.packet, s.info FROM geometry g "
                f"LEFT JOIN storeys s USING(key) {where} ORDER BY g.rowid"
            )
            for packet_blob, info_json in db.execute(query, params):
                packet = json.loads(packet_blob)
                if info_json:
                    packet.append(json.loads(info_json))
                yield packet
        else:
            query = f"SELECT g.packet FROM geometry g {where} ORDER BY g.rowid"
            for (packet_blob,) in db.execute(query, params):
                yield json.loads(packet_blob)
    finally:
        db.close()


def export_packets(
    packets: Iterator[list[Any]],
    output_path: Path,
    *,
    name: str | None = None,
    description: str = "NYC Open Data + OpenStreetMap contributors (ODbL) | Semantic IFC4X3 export",
    validate: bool = True,
    express_rules: bool = True,
) -> dict[str, Any]:
    """Export an iterable of geometry packets to a semantic IFC4X3 file."""
    project_name = name or output_path.stem
    ifc, _project, site, body_ctx = init_ifc_project(project_name, description)

    style_cache: dict[str, ifcopenshell.entity_instance] = {}
    layer_cache: dict[str, ifcopenshell.entity_instance] = {}
    building_cache: dict[str, ifcopenshell.entity_instance] = {}
    storey_cache: dict[tuple[str, str], ifcopenshell.entity_instance] = {}
    seen_guids: set[str] = set()
    class_counts: Counter[str] = Counter()
    total_triangles = 0

    for packet in packets:
        if len(packet) < 6:
            raise ValueError(f"Invalid packet length ({len(packet)}); expected >= 6 elements")
        layer, key, raw_name, hex_color, verts, tris = packet[:6]
        info = packet[6] if len(packet) > 6 and isinstance(packet[6], dict) else None

        guid = deterministic_guid(str(key))
        if guid in seen_guids:
            raise ValueError(f"Duplicate product key/GlobalId: {key!r}")
        seen_guids.add(guid)

        spec = resolve_entity_spec(layer, raw_name)
        meta = parse_metadata(raw_name, str(key), str(layer), info=info)
        attrs = build_product_attributes(spec, meta)

        product = ifc.create_entity(spec.ifc_class, GlobalId=guid, **attrs)

        # Build tessellated geometry
        coord_list = ifc.create_entity(
            "IfcCartesianPointList3D",
            CoordList=[[float(x), float(y), float(z)] for x, y, z in verts],
        )
        face_set = ifc.create_entity(
            "IfcTriangulatedFaceSet",
            Coordinates=coord_list,
            CoordIndex=[[int(a) + 1, int(b) + 1, int(c) + 1] for a, b, c in tris],
        )
        style = get_or_create_style(ifc, hex_color, style_cache)
        ifc.create_entity("IfcStyledItem", Item=face_set, Styles=[style])

        shape_rep = ifc.create_entity(
            "IfcShapeRepresentation",
            ContextOfItems=body_ctx,
            RepresentationIdentifier="Body",
            RepresentationType="Tessellation",
            Items=[face_set],
        )
        product.Representation = ifc.create_entity(
            "IfcProductDefinitionShape",
            Representations=[shape_rep],
        )

        # Spatial container: IfcBuilding -> IfcBuildingStorey when info is provided,
        # otherwise IfcSite directly.
        if info and info.get("label"):
            bldg_name = str(info.get("building") or layer)
            bldg = building_cache.get(bldg_name)
            if bldg is None:
                bldg = ifcopenshell.api.root.create_entity(
                    ifc, ifc_class="IfcBuilding", name=bldg_name
                )
                bldg.ObjectPlacement = create_placement(ifc, relative_to=site.ObjectPlacement)
                ifcopenshell.api.aggregate.assign_object(
                    ifc, products=[bldg], relating_object=site
                )
                building_cache[bldg_name] = bldg
            storey_key = (bldg_name, str(info["label"]))
            storey = storey_cache.get(storey_key)
            if storey is None:
                elev = float(info.get("z", 0.0))
                storey = ifcopenshell.api.root.create_entity(
                    ifc, ifc_class="IfcBuildingStorey", name=str(info["label"])
                )
                storey.Elevation = elev
                if info.get("description"):
                    storey.Description = str(info["description"])[:250]
                storey.ObjectPlacement = create_placement(
                    ifc, relative_to=bldg.ObjectPlacement, location=(0.0, 0.0, elev)
                )
                ifcopenshell.api.aggregate.assign_object(
                    ifc, products=[storey], relating_object=bldg
                )
                storey_cache[storey_key] = storey
            container = storey
            # Geometry packets are stored in world-local coordinates (site frame).
            product.ObjectPlacement = create_placement(ifc, relative_to=site.ObjectPlacement)
        else:
            container = site
            product.ObjectPlacement = create_placement(ifc, relative_to=site.ObjectPlacement)

        ifcopenshell.api.spatial.assign_container(
            ifc, products=[product], relating_structure=container
        )
        assign_presentation_layer(ifc, str(layer), shape_rep, layer_cache)
        attach_property_sets(ifc, product, meta)

        class_counts[spec.ifc_class] += 1
        total_triangles += len(tris)

    if not seen_guids:
        raise ValueError("Empty selection: no geometry packets exported")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output_path.parent) as tmp:
        tmp_path = Path(tmp) / output_path.name
        ifc.write(str(tmp_path))
        tmp_path.replace(output_path)

    result: dict[str, Any] = {
        "output": str(output_path),
        "schema": SCHEMA_NAME,
        "products": len(seen_guids),
        "triangles": total_triangles,
        "styles": len(style_cache),
        "layers": len(layer_cache),
        "buildings": len(building_cache),
        "storeys": len(storey_cache),
        "classes": dict(sorted(class_counts.items())),
    }
    if validate:
        report = validate_ifc(output_path, express_rules=express_rules)
        result["validation"] = report
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Input .jsonl or .sqlite file")
    parser.add_argument("output", type=Path, help="Output .ifc file")
    parser.add_argument("--layers", help="Comma-separated layer IDs to include")
    parser.add_argument("--name", help="Override IfcProject Name")
    parser.add_argument("--no-validate", action="store_true", help="Skip EXPRESS validation")
    parser.add_argument("--no-express-rules", action="store_true", help="Skip WHERE rule evaluation")
    parser.add_argument("--json", action="store_true", help="Print full JSON summary")
    args = parser.parse_args()

    layers_filter = set(args.layers.split(",")) if args.layers else None
    if args.input.suffix.lower() in (".sqlite", ".db"):
        packets = iter_packets_from_sqlite(args.input, layers_filter)
    else:
        packets = iter_packets_from_jsonl(args.input, layers_filter)

    summary = export_packets(
        packets,
        args.output,
        name=args.name,
        validate=not args.no_validate,
        express_rules=not args.no_express_rules,
    )
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print(
            f"Exported {summary['output']}: {summary['products']} products, "
            f"{summary['triangles']} triangles, {summary['styles']} shared styles, "
            f"{summary['layers']} layers"
        )
        print("Classes:", json.dumps(summary["classes"]))
        if "validation" in summary:
            print(format_validation_summary(summary["validation"]))

    if "validation" in summary and not summary["validation"]["valid"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
