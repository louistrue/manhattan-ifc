"""Tests for IFC4X3 semantic export, proxy upgrade, and EXPRESS validation."""
from __future__ import annotations

import json
from pathlib import Path
import sqlite3
import sys

import ifcopenshell
import ifcopenshell.api.spatial
import ifcopenshell.util.element as ifc_elem

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ifc_export import create_placement, export_packets, init_ifc_project, iter_packets_from_jsonl, iter_packets_from_sqlite
from ifc_semantic import LAYER_MAPPING, SCHEMA_NAME, validate_ifc
from ifc_upgrade import upgrade_ifc_file


# Simple unit tetrahedron mesh for geometry tests.
VERTS = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
TRIS = [[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]


def _sample_packets() -> list[list]:
    return [
        ["blocks", "blocks-101", "Empire Annex | BIN 1001234 | 42001 | survey", "#aa785d", VERTS, TRIS],
        ["blocks", "blocks-102", "Midtown Loft | BIN 1005678 | 42002 | footprint | inferred glazing", "#aa785d", VERTS, TRIS],
        ["frontage-1", "frontage-1", "Broadway Facade", "#c6ab89", VERTS, TRIS],
        ["bridges", "bridges-1", "Brooklyn Bridge", "#8a9fa8", VERTS, TRIS],
        ["streets", "streets-1", "Broadway", "#504e4b", VERTS, TRIS],
        ["sidewalks", "sidewalks-1", "East Sidewalk", "#d1c5af", VERTS, TRIS],
        ["markings", "markings-1", "Crosswalk", "#ffffff", VERTS, TRIS],
        ["parks", "parks-1", "Central Park", "#4a7c59", VERTS, TRIS],
        ["trees", "trees-1", "Oak Tree", "#2e6f40", VERTS, TRIS],
        ["water", "water-1", "Hudson River", "#123644", VERTS, TRIS],
        ["sewer", "sewer-1", "West 42nd Sewer", "#657984", VERTS, TRIS],
        ["drainage", "drainage-1", "Storm Chamber", "#506874", VERTS, TRIS],
        ["signs", "signs-1", "One Way", "#d6c9b3", VERTS, TRIS],
        ["furniture", "furniture-1", "Bench", "#935f50", VERTS, TRIS],
        ["ships", "ships-1", "Staten Island Ferry", "#e7ab56", VERTS, TRIS],
        ["people", "people-1", "Pedestrian 1", "#b78e75", VERTS, TRIS],
        [
            "empire",
            "esb-slab-42-1",
            "Suite 4205 Floor",
            "#c4b8a8",
            VERTS,
            TRIS,
            {
                "building": "Empire State Building",
                "label": "042",
                "z": 165.0,
                "description": "Empire State Building level 42",
                "height_roof": 381.0,
                "construction_year": 1931,
            },
        ],
    ]


def test_all_layer_mappings_valid_in_ifc4x3_schema() -> None:
    schema = ifcopenshell.schema_by_name(SCHEMA_NAME)
    for layer, spec in LAYER_MAPPING.items():
        assert spec.ifc_class != "IfcBuildingElementProxy", f"{layer} still maps to proxy"
        decl = schema.declaration_by_name(spec.ifc_class)
        assert not decl.is_abstract(), f"{layer} maps to abstract class {spec.ifc_class}"
        if spec.predefined_type is not None:
            attrs = {a.name(): a for a in decl.all_attributes()}
            pt_attr = attrs["PredefinedType"]
            enum_items = set(pt_attr.type_of_attribute().declared_type().enumeration_items())
            assert spec.predefined_type in enum_items, (
                f"{layer}: {spec.predefined_type} not in {spec.ifc_class}.PredefinedType"
            )
            if spec.predefined_type == "USERDEFINED":
                assert spec.object_type, f"{layer}: USERDEFINED requires ObjectType"


def test_export_jsonl_semantic_and_validated(tmp_path: Path) -> None:
    jsonl_path = tmp_path / "sample.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as fh:
        for pkt in _sample_packets():
            fh.write(json.dumps(pkt) + "\n")

    out_ifc = tmp_path / "manhattan_semantic.ifc"
    summary = export_packets(
        iter_packets_from_jsonl(jsonl_path),
        out_ifc,
        name="Manhattan Test",
        validate=True,
        express_rules=True,
    )

    assert summary["validation"]["valid"], json.dumps(summary["validation"]["issues"], indent=2)
    assert summary["validation"]["error_count"] == 0
    assert summary["products"] == len(_sample_packets())
    assert summary["buildings"] == 1
    assert summary["storeys"] == 1
    # Two 'blocks' items share #aa785d so unique styles < products.
    assert summary["styles"] < summary["products"]

    ifc = ifcopenshell.open(str(out_ifc))
    assert ifc.schema == SCHEMA_NAME
    assert len(ifc.by_type("IfcBuildingElementProxy")) == 0
    assert len(ifc.by_type("IfcProjectedCRS")) == 1
    assert len(ifc.by_type("IfcMapConversion")) == 1
    assert len(ifc.by_type("IfcPresentationLayerAssignment")) == summary["layers"]

    # Check parsed metadata in Psets on blocks-101
    bldg1 = next(e for e in ifc.by_type("IfcBuiltElement") if e.Tag == "blocks-101")
    assert bldg1.Name == "Empire Annex"
    psets = ifc_elem.get_psets(bldg1)
    assert psets["Pset_NYCBuilding"]["BIN"] == "1001234"
    assert psets["Pset_NYCBuilding"]["DOITT_ID"] == "42001"
    assert psets["Pset_ManhattanSource"]["GeometryMode"] == "survey"

    # Check inferred glazing remapping + Pset flag
    glazing = next(e for e in ifc.by_type("IfcCurtainWall") if e.Tag == "blocks-102")
    assert glazing.PredefinedType == "USERDEFINED"
    assert glazing.ObjectType == "InferredGlazing"
    assert ifc_elem.get_psets(glazing)["Pset_NYCBuilding"]["IsInferredGlazing"] is True

    # Check storey-level properties on Empire State Building packet
    esb = next(e for e in ifc.by_type("IfcBuiltElement") if e.Tag == "esb-slab-42-1")
    esb_psets = ifc_elem.get_psets(esb)
    assert esb_psets["Pset_NYCBuilding"]["HeightRoofMetres"] == 381.0
    assert esb_psets["Pset_NYCBuilding"]["ConstructionYear"] == 1931
    assert esb_psets["Pset_ManhattanSource"]["StoreyLabel"] == "042"


def test_export_sqlite_with_storeys(tmp_path: Path) -> None:
    db_path = tmp_path / "mini.sqlite"
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE geometry(key TEXT PRIMARY KEY, layer TEXT, packet BLOB)")
    conn.execute("CREATE TABLE storeys(key TEXT PRIMARY KEY, info TEXT)")
    for pkt in _sample_packets()[:3] + [_sample_packets()[-1]]:
        layer, key = pkt[0], pkt[1]
        info = pkt[6] if len(pkt) > 6 else None
        conn.execute(
            "INSERT INTO geometry VALUES (?, ?, ?)",
            (key, layer, json.dumps(pkt[:6]).encode()),
        )
        if info:
            conn.execute("INSERT INTO storeys VALUES (?, ?)", (key, json.dumps(info)))
    conn.commit()
    conn.close()

    out_ifc = tmp_path / "from_sqlite.ifc"
    summary = export_packets(
        iter_packets_from_sqlite(db_path),
        out_ifc,
        validate=True,
        express_rules=True,
    )
    assert summary["validation"]["valid"], json.dumps(summary["validation"]["issues"], indent=2)
    assert summary["products"] == 4
    assert summary["storeys"] == 1


def test_upgrade_legacy_proxy_ifc(tmp_path: Path) -> None:
    # Build a synthetic legacy proxy-only IFC4X3 file mimicking writer.ts output.
    legacy_path = tmp_path / "legacy_proxy.ifc"
    ifc, _proj, site, body_ctx = init_ifc_project("Legacy Test", "Proxy test file")
    original_guids: dict[str, str] = {}
    for layer, key, raw_name in [
        ("blocks", "blocks-77", "Chrysler Annex | BIN 1036156 | 99001 | survey"),
        ("bridges", "bridges-77", "Williamsburg Bridge"),
        ("trees", "trees-77", "Elm Tree"),
        ("sewer", "sewer-77", "Main Sewer"),
    ]:
        pts = ifc.create_entity("IfcCartesianPointList3D", CoordList=VERTS)
        faces = ifc.create_entity(
            "IfcTriangulatedFaceSet",
            Coordinates=pts,
            CoordIndex=[[a + 1, b + 1, c + 1] for a, b, c in TRIS],
        )
        rep = ifc.create_entity(
            "IfcShapeRepresentation",
            ContextOfItems=body_ctx,
            RepresentationIdentifier="Body",
            RepresentationType="Tessellation",
            Items=[faces],
        )
        proxy = ifc.create_entity(
            "IfcBuildingElementProxy",
            GlobalId=ifcopenshell.guid.new(),
            Name=raw_name,
            ObjectType=layer,
            Tag=key,
            PredefinedType="USERDEFINED",
            ObjectPlacement=create_placement(ifc, relative_to=site.ObjectPlacement),
            Representation=ifc.create_entity("IfcProductDefinitionShape", Representations=[rep]),
        )
        ifcopenshell.api.spatial.assign_container(ifc, products=[proxy], relating_structure=site)
        original_guids[key] = proxy.GlobalId
    ifc.write(str(legacy_path))

    upgraded_path = tmp_path / "upgraded.ifc"
    summary = upgrade_ifc_file(legacy_path, upgraded_path, validate=True, express_rules=True)

    assert summary["upgraded_count"] == 4
    assert summary["remaining_proxies"] == 0
    assert summary["validation"]["valid"], json.dumps(summary["validation"]["issues"], indent=2)

    out = ifcopenshell.open(str(upgraded_path))
    assert len(out.by_type("IfcBuildingElementProxy")) == 0
    assert len(out.by_type("IfcBuiltElement")) == 1
    assert len(out.by_type("IfcCivilElement")) == 1
    assert len(out.by_type("IfcGeographicElement")) == 1
    assert len(out.by_type("IfcPipeSegment")) == 1

    # Confirm GlobalIds preserved and Psets attached.
    bldg = out.by_type("IfcBuiltElement")[0]
    assert bldg.GlobalId == original_guids["blocks-77"]
    assert bldg.Name == "Chrysler Annex"
    psets = ifc_elem.get_psets(bldg)
    assert psets["Pset_NYCBuilding"]["BIN"] == "1036156"
    assert psets["Pset_ManhattanSource"]["Layer"] == "blocks"
    assert validate_ifc(upgraded_path, express_rules=True)["valid"] is True
