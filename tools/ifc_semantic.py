"""Shared IFC4X3 semantic mapping, property-set attachment, and EXPRESS validation.

Replaces generic IfcBuildingElementProxy outputs with concrete IFC4X3 classes,
attaches structured IfcPropertySet metadata, deduplicates surface styles,
assigns IfcPresentationLayerAssignment entries, and validates files against
the IFC4X3 EXPRESS schema and WHERE rules via ifcopenshell.validate.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import Any

import ifcopenshell
import ifcopenshell.api.layer
import ifcopenshell.api.pset
import ifcopenshell.validate


SCHEMA_NAME = "IFC4X3"
EPSG_CODE = "EPSG:32618"
WORLD_ORIGIN_EASTINGS = 585000.0
WORLD_ORIGIN_NORTHINGS = 4515000.0


@dataclass(frozen=True)
class EntitySpec:
    """Target IFC4X3 entity specification for a Manhattan model layer."""

    ifc_class: str
    predefined_type: str | None = None
    object_type: str | None = None


# Every Manhattan layer (from qa/fixtures.json and V2/extension/catalog.py)
# maps to a concrete, non-proxy IFC4X3 entity class.
# Note: When predefined_type == "USERDEFINED", IFC4X3 WHERE rules require
# ObjectType to be populated.
LAYER_MAPPING: dict[str, EntitySpec] = {
    # City massing & envelopes
    "blocks": EntitySpec("IfcBuiltElement"),
    "neighbors": EntitySpec("IfcBuiltElement"),
    "upper": EntitySpec("IfcBuiltElement"),
    "frontage": EntitySpec("IfcCurtainWall", "USERDEFINED", "Facade"),
    "craft": EntitySpec("IfcCovering", "CLADDING"),
    "atelier": EntitySpec("IfcCurtainWall", "USERDEFINED", "Storefront"),
    "corner": EntitySpec("IfcCurtainWall", "USERDEFINED", "StreetCorner"),
    "thresholds": EntitySpec("IfcSlab", "FLOOR"),
    # Towers & landmark buildings
    "towers": EntitySpec("IfcBuiltElement"),
    "places": EntitySpec("IfcBuiltElement"),
    "empire": EntitySpec("IfcBuiltElement"),
    "aspire": EntitySpec("IfcBuiltElement"),
    "centralpark": EntitySpec("IfcBuiltElement"),
    "chrysler": EntitySpec("IfcBuiltElement"),
    "cps220": EntitySpec("IfcBuiltElement"),
    "edge": EntitySpec("IfcBuiltElement"),
    "one57": EntitySpec("IfcBuiltElement"),
    "park432": EntitySpec("IfcBuiltElement"),
    "rainbow": EntitySpec("IfcBuiltElement"),
    "steinway": EntitySpec("IfcBuiltElement"),
    "summit": EntitySpec("IfcBuiltElement"),
    "west53": EntitySpec("IfcBuiltElement"),
    "woolworth": EntitySpec("IfcBuiltElement"),
    "wtc3": EntitySpec("IfcBuiltElement"),
    "wtc4": EntitySpec("IfcBuiltElement"),
    "gct": EntitySpec("IfcBuiltElement"),
    "guggenheim": EntitySpec("IfcBuiltElement"),
    "haughwout": EntitySpec("IfcBuiltElement"),
    "met": EntitySpec("IfcBuiltElement"),
    "nypl": EntitySpec("IfcBuiltElement"),
    "oculus": EntitySpec("IfcBuiltElement"),
    "patrick": EntitySpec("IfcBuiltElement"),
    "penn": EntitySpec("IfcBuiltElement"),
    "times": EntitySpec("IfcBuiltElement"),
    "downtown": EntitySpec("IfcBuiltElement"),
    "midtown": EntitySpec("IfcBuiltElement"),
    "atrium": EntitySpec("IfcSlab", "FLOOR"),
    "concourse": EntitySpec("IfcSlab", "FLOOR"),
    "liberty": EntitySpec("IfcBuiltElement"),
    "memorial": EntitySpec("IfcBuiltElement"),
    # Bridges, roads & streetscape
    "bridges": EntitySpec("IfcCivilElement"),
    "streets": EntitySpec("IfcPavement", "FLEXIBLE"),
    "pavement": EntitySpec("IfcPavement", "RIGID"),
    "sidewalks": EntitySpec("IfcSlab", "SIDEWALK"),
    # Use IfcCovering(.TOPPING.) rather than IfcSurfaceFeature so standalone
    # exports satisfy IfcFeatureElement.NotContained and AdheresToElement rules.
    "markings": EntitySpec("IfcCovering", "TOPPING"),
    "signs": EntitySpec("IfcSign", "MARKER"),
    "furniture": EntitySpec("IfcFurniture", "USERDEFINED", "StreetFurniture"),
    # Transit & underground access
    "metro": EntitySpec("IfcTrackElement", "USERDEFINED", "SubwayInfrastructure"),
    "stations": EntitySpec("IfcBuiltElement"),
    "portals": EntitySpec("IfcStair", "USERDEFINED", "SubwayEntrance"),
    "access": EntitySpec("IfcStair", "USERDEFINED", "SubwayAccess"),
    # Underground utilities & waterworks
    "utility": EntitySpec("IfcDistributionElement"),
    "sewer": EntitySpec("IfcPipeSegment", "RIGIDSEGMENT"),
    "sewer-cutaway": EntitySpec("IfcPipeSegment", "RIGIDSEGMENT"),
    "drainage": EntitySpec("IfcDistributionChamberElement", "INSPECTIONCHAMBER"),
    "cisterns": EntitySpec("IfcDistributionChamberElement", "SUMP"),
    "waterworks": EntitySpec("IfcPipeSegment", "RIGIDSEGMENT"),
    # Parks, landscape, vegetation & water
    "parks": EntitySpec("IfcGeographicElement", "TERRAIN"),
    "trees": EntitySpec("IfcGeographicElement", "VEGETATION"),
    "canopy": EntitySpec("IfcGeographicElement", "VEGETATION"),
    "grove": EntitySpec("IfcGeographicElement", "VEGETATION"),
    "banks": EntitySpec("IfcGeographicElement", "TERRAIN"),
    "shore": EntitySpec("IfcGeographicElement", "TERRAIN"),
    "water": EntitySpec("IfcGeographicElement", "USERDEFINED", "WaterBody"),
    "water-cutaway": EntitySpec("IfcGeographicElement", "USERDEFINED", "WaterBody"),
    # Staged urban assets & vehicles
    "ships": EntitySpec("IfcTransportElement", "USERDEFINED", "Vessel"),
    "flight": EntitySpec("IfcTransportElement", "USERDEFINED", "Aircraft"),
    "people": EntitySpec("IfcFurnishingElement"),
    "visitors": EntitySpec("IfcFurnishingElement"),
    "life": EntitySpec("IfcFurnishingElement"),
}

# Layers that should receive Pset_NYCBuilding metadata when available.
BUILDING_LAYERS = frozenset({
    "blocks", "neighbors", "upper", "frontage", "craft", "towers", "places",
    "empire", "aspire", "centralpark", "chrysler", "cps220", "edge", "one57",
    "park432", "rainbow", "steinway", "summit", "west53", "woolworth", "wtc3",
    "wtc4", "gct", "guggenheim", "haughwout", "met", "nypl", "oculus", "patrick",
    "penn", "times", "downtown", "midtown", "liberty", "memorial",
})

# Matches pipe-delimited names emitted by city.py:
#   "<name> | BIN <bin> | <doitt_id> | <mode>[ | inferred glazing]"
_BIN_RE = re.compile(r"^BIN\s+(\S+)$", re.IGNORECASE)
_INT_RE = re.compile(r"^\d+$")


def normalize_layer(layer: str | None) -> str:
    """Normalize layer names such as 'frontage-1' -> 'frontage'."""
    if not layer:
        return "unknown"
    base = layer.strip().lower()
    base = re.sub(r"-\d+$", "", base)
    return base


def resolve_entity_spec(layer: str | None, name: str | None = None) -> EntitySpec:
    """Return the target concrete IFC4X3 EntitySpec for a layer.

    Never returns IfcBuildingElementProxy.
    """
    norm = normalize_layer(layer)
    spec = LAYER_MAPPING.get(norm)
    if spec is not None:
        if name and "inferred glazing" in name.lower() and spec.ifc_class == "IfcBuiltElement":
            return EntitySpec("IfcCurtainWall", "USERDEFINED", "InferredGlazing")
        return spec
    return EntitySpec("IfcBuiltElement")


def parse_metadata(
    raw_name: str | None,
    key: str | None,
    layer: str | None,
    info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Parse structured metadata out of pipe-delimited names and packet info."""
    parts = [p.strip() for p in (raw_name or "").split("|") if p.strip()]
    clean_name = parts[0] if parts else (key or "Manhattan")
    meta: dict[str, Any] = {
        "clean_name": clean_name[:250],
        "layer": layer or "unknown",
        "key": key or "",
        "is_inferred_glazing": False,
    }
    for token in parts[1:]:
        m = _BIN_RE.match(token)
        if m:
            meta["bin"] = m.group(1)
        elif token.lower() in ("survey", "footprint", "inferred", "reconstructed"):
            meta["geometry_mode"] = token.lower()
        elif token.lower() == "inferred glazing":
            meta["is_inferred_glazing"] = True
        elif _INT_RE.match(token) and "doitt_id" not in meta:
            meta["doitt_id"] = token

    if info:
        if "building" in info:
            meta["building"] = str(info["building"])
        if "label" in info:
            meta["storey_label"] = str(info["label"])
        if "z" in info:
            meta["storey_elevation"] = float(info["z"])
        if "description" in info:
            meta["description"] = str(info["description"])
        if "height_roof" in info and info["height_roof"] is not None:
            meta["height_roof"] = float(info["height_roof"])
        if "construction_year" in info and info["construction_year"] is not None:
            meta["construction_year"] = int(info["construction_year"])
    return meta


def build_product_attributes(spec: EntitySpec, meta: dict[str, Any]) -> dict[str, Any]:
    """Build valid IFC4X3 attribute dict respecting PredefinedType WHERE rules."""
    attrs: dict[str, Any] = {"Name": meta["clean_name"]}
    if meta.get("key"):
        attrs["Tag"] = str(meta["key"])[:250]
    if meta.get("description"):
        attrs["Description"] = str(meta["description"])[:250]
    if spec.predefined_type is not None:
        attrs["PredefinedType"] = spec.predefined_type
        if spec.predefined_type == "USERDEFINED":
            # Required by IFC4X3 CorrectPredefinedType WHERE rule.
            attrs["ObjectType"] = spec.object_type or meta["layer"] or "Custom"
    elif spec.object_type is not None:
        attrs["ObjectType"] = spec.object_type
    return attrs


def attach_property_sets(
    ifc: ifcopenshell.file,
    product: ifcopenshell.entity_instance,
    meta: dict[str, Any],
) -> None:
    """Attach structured IFC4X3 property sets to a product."""
    source_props: dict[str, Any] = {
        "Layer": meta["layer"],
        "ObjectKey": meta["key"],
    }
    if meta.get("geometry_mode"):
        source_props["GeometryMode"] = meta["geometry_mode"]
    if meta.get("building"):
        source_props["BuildingName"] = meta["building"]
    if meta.get("storey_label"):
        source_props["StoreyLabel"] = meta["storey_label"]
    source_props["SourceDataset"] = "NYC Open Data + OpenStreetMap (ODbL)"

    pset_src = ifcopenshell.api.pset.add_pset(ifc, product=product, name="Pset_ManhattanSource")
    ifcopenshell.api.pset.edit_pset(ifc, pset=pset_src, properties=source_props)

    norm_layer = normalize_layer(meta["layer"])
    bldg_props: dict[str, Any] = {}
    if meta.get("bin"):
        bldg_props["BIN"] = meta["bin"]
    if meta.get("doitt_id"):
        bldg_props["DOITT_ID"] = meta["doitt_id"]
    if meta.get("is_inferred_glazing"):
        bldg_props["IsInferredGlazing"] = True
    if meta.get("height_roof") is not None:
        bldg_props["HeightRoofMetres"] = float(meta["height_roof"])
    if meta.get("construction_year") is not None:
        bldg_props["ConstructionYear"] = int(meta["construction_year"])

    if bldg_props or norm_layer in BUILDING_LAYERS:
        if not bldg_props:
            bldg_props["LayerCategory"] = norm_layer
        pset_bldg = ifcopenshell.api.pset.add_pset(ifc, product=product, name="Pset_NYCBuilding")
        ifcopenshell.api.pset.edit_pset(ifc, pset=pset_bldg, properties=bldg_props)


def parse_hex_color(hex_color: str) -> tuple[float, float, float]:
    """Convert '#rrggbb' to normalized (r, g, b) floats in [0, 1]."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Expected 6-digit hex color, got {hex_color!r}")
    return (
        round(int(cleaned[0:2], 16) / 255.0, 4),
        round(int(cleaned[2:4], 16) / 255.0, 4),
        round(int(cleaned[4:6], 16) / 255.0, 4),
    )


def get_or_create_style(
    ifc: ifcopenshell.file,
    hex_color: str,
    cache: dict[str, ifcopenshell.entity_instance],
) -> ifcopenshell.entity_instance:
    """Return a deduplicated IfcSurfaceStyle for the given hex color."""
    key = hex_color.strip().lower()
    if key in cache:
        return cache[key]
    r, g, b = parse_hex_color(key)
    colour = ifc.create_entity("IfcColourRgb", Name=key, Red=r, Green=g, Blue=b)
    shading = ifc.create_entity("IfcSurfaceStyleShading", SurfaceColour=colour)
    style = ifc.create_entity("IfcSurfaceStyle", Name=key, Side="BOTH", Styles=[shading])
    cache[key] = style
    return style


def assign_presentation_layer(
    ifc: ifcopenshell.file,
    layer_name: str,
    shape_rep: ifcopenshell.entity_instance,
    cache: dict[str, ifcopenshell.entity_instance],
) -> None:
    """Assign a shape representation to a cached IfcPresentationLayerAssignment."""
    existing = cache.get(layer_name)
    if existing is None:
        layer = ifcopenshell.api.layer.add_layer(ifc, name=layer_name)
        cache[layer_name] = layer
        existing = layer
    ifcopenshell.api.layer.assign_layer(ifc, items=[shape_rep], layer=existing)


def validate_ifc(
    path: str | Path,
    *,
    express_rules: bool = True,
) -> dict[str, Any]:
    """Validate an IFC file against the EXPRESS schema and WHERE rules.

    Returns a structured JSON-serializable report dict.
    """
    ifc_path = Path(path)
    logger = ifcopenshell.validate.json_logger()
    ifc_file = ifcopenshell.open(str(ifc_path))
    ifcopenshell.validate.validate(
        ifc_file,
        logger,
        express_rules=express_rules,
    )
    # Stringify entity_instance references so the report is JSON-serializable.
    issues = json.loads(json.dumps(list(logger.statements), default=str))
    errors = [i for i in issues if i.get("level") == "error"]
    warnings = [i for i in issues if i.get("level") == "warning"]
    return {
        "path": str(ifc_path),
        "schema": ifc_file.schema,
        "express_rules": express_rules,
        "valid": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "issues": issues,
    }


def format_validation_summary(report: dict[str, Any]) -> str:
    """Format a validation report concisely for CLI output."""
    status = "PASS" if report["valid"] else "FAIL"
    header = (
        f"[{status}] {report['path']} ({report['schema']}, "
        f"express_rules={report['express_rules']}): "
        f"{report['error_count']} errors, {report['warning_count']} warnings"
    )
    if report["issues"]:
        lines = [header]
        for issue in report["issues"][:20]:
            lines.append(f"  - {json.dumps(issue, default=str)}")
        if len(report["issues"]) > 20:
            lines.append(f"  ... ({len(report['issues']) - 20} more issues)")
        return "\n".join(lines)
    return header
