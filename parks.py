"""Create local-UTM Manhattan park meshes from the GIS snapshots in parks-sources."""
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

import mapbox_earcut
import numpy as np
from pyproj import Transformer
from shapely import make_valid, prepare, transform
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import linemerge, unary_union
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parent
SOURCES = ROOT / "parks-sources"
PROJECT = Transformer.from_crs(4326, 32618, always_xy=True)
MAX_VERTICES = 30_000


def local(lon, lat, z=None):
    east, north = PROJECT.transform(lon, lat)
    return np.asarray(east) - 585_000, np.asarray(north) - 4_515_000


def polygons(geom):
    if geom.is_empty:
        return
    if geom.geom_type == "Polygon":
        yield geom
    elif hasattr(geom, "geoms"):
        for part in geom.geoms:
            yield from polygons(part)


def feature_geometry(feature):
    return make_valid(transform(shape(feature["geometry"]), local, interleaved=False))


def features(name):
    return json.loads((SOURCES / name).read_text())["features"]


class Meshes:
    def __init__(self, output):
        self.output = output
        self.batches = {}
        self.stats = Counter()

    def flush(self, key):
        vertices, triangles = self.batches.pop(key)
        if triangles:
            json.dump([*key, vertices, triangles], self.output, separators=(",", ":"), allow_nan=False)
            self.output.write("\n")
            self.stats["objects"] += 1
            self.stats["triangles"] += len(triangles)
            self.stats["vertices"] += len(vertices)

    def add(self, key, vertices, triangles):
        if len(vertices) > MAX_VERTICES:
            raise ValueError(f"Feature exceeds vertex cap: {key}")
        batch = self.batches.setdefault(key, ([], []))
        if len(batch[0]) + len(vertices) > MAX_VERTICES:
            self.flush(key)
            batch = self.batches.setdefault(key, ([], []))
        offset = len(batch[0])
        batch[0].extend(vertices)
        batch[1].extend([[i + offset for i in face] for face in triangles])

    def surface(self, key, geom, z):
        for polygon in polygons(geom):
            if polygon.area < 0.01:
                continue
            rings = [list(ring.coords)[:-1] for ring in [polygon.exterior, *polygon.interiors]]
            if sum(map(len, rings)) > MAX_VERTICES:
                x0, y0, x1, y1 = polygon.bounds
                if x1 - x0 >= y1 - y0:
                    mid = (x0 + x1) / 2
                    tiles = [box(x0, y0, mid, y1), box(mid, y0, x1, y1)]
                else:
                    mid = (y0 + y1) / 2
                    tiles = [box(x0, y0, x1, mid), box(x0, mid, x1, y1)]
                for tile in tiles:
                    self.surface(key, polygon.intersection(tile), z)
                continue
            xy = np.concatenate(rings).astype(np.float64)
            ends = np.cumsum([len(ring) for ring in rings], dtype=np.uint32)
            faces = mapbox_earcut.triangulate_float64(xy, ends).reshape(-1, 3)
            a, b, c = xy[faces[:, 0]], xy[faces[:, 1]], xy[faces[:, 2]]
            cross = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
            faces = faces[cross != 0]
            clockwise = cross[cross != 0] < 0
            faces[clockwise] = faces[clockwise][:, [0, 2, 1]]
            self.add(key, [[float(x), float(y), z] for x, y in xy], faces.tolist())


def osm_data():
    nodes, ways, relations = {}, {}, {}
    for path in sorted(SOURCES.glob("central-*.osm")):
        for _, element in ET.iterparse(path, events=("end",)):
            if element.tag not in {"node", "way", "relation"}:
                continue
            tags = {tag.get("k"): tag.get("v") for tag in element.findall("tag")}
            eid = int(element.get("id"))
            if element.tag == "node":
                nodes[eid] = ((float(element.get("lon")), float(element.get("lat"))), tags)
            elif element.tag == "way":
                ways[eid] = ([int(nd.get("ref")) for nd in element.findall("nd")], tags)
            else:
                relations[eid] = ([
                    (int(member.get("ref")), member.get("role"))
                    for member in element.findall("member") if member.get("type") == "way"
                ], tags)
            element.clear()
    return nodes, ways, relations


PATH_WIDTHS = {"footway": 2.4, "path": 1.8, "pedestrian": 4, "steps": 2.6,
               "cycleway": 3, "bridleway": 3.5, "track": 3.5}


def area_kind(tags):
    natural, landuse, leisure = (tags.get(key) for key in ("natural", "landuse", "leisure"))
    if natural == "water" or landuse == "reservoir":
        return "water"
    if natural == "wood" or landuse == "forest":
        return "woodland"
    if landuse in {"grass", "meadow", "recreation_ground"} or leisure in {"garden", "pitch", "recreation_ground"}:
        return "lawn"
    if tags.get("highway") == "pedestrian" and tags.get("area") == "yes":
        return "path"


def width(tags):
    try:
        value = float(tags.get("width", "").removesuffix(" m"))
        if 0.5 <= value <= 30:
            return value
    except ValueError:
        pass
    return PATH_WIDTHS[tags["highway"]]


def central_details(park):
    nodes, ways, relations = osm_data()
    lines = {}

    def line(eid):
        if eid not in lines:
            ids = ways.get(eid, ([], {}))[0]
            if len(ids) < 2 or not all(node in nodes for node in ids):
                lines[eid] = LineString()
            else:
                lon, lat = zip(*(nodes[node][0] for node in ids))
                lines[eid] = LineString(np.column_stack(local(lon, lat)))
        return lines[eid]

    areas = defaultdict(list)
    used = set()
    for members, tags in relations.values():
        kind = area_kind(tags)
        if tags.get("type") != "multipolygon" or not kind:
            continue
        outer, inner = [], []
        complete = True
        for eid, role in members:
            if role not in {"outer", "inner", ""}:
                continue
            geom = line(eid)
            if geom.is_empty:
                complete = False
                break
            (inner if role == "inner" else outer).append(geom)
        if not complete or not outer:
            continue
        rings = []
        for group in (outer, inner):
            merged = linemerge(group)
            parts = [merged] if merged.geom_type == "LineString" else list(merged.geoms)
            rings.append([Polygon(ring) for ring in parts if ring.is_ring])
        if not rings[0]:
            continue
        geom = unary_union([make_valid(poly) for poly in rings[0]])
        if rings[1]:
            geom = geom.difference(unary_union([make_valid(poly) for poly in rings[1]]))
        clipped = geom.intersection(park)
        if clipped.area:
            areas[kind].append(clipped)
            used.update(eid for eid, _ in members)

    for eid, (_, tags) in ways.items():
        kind = area_kind(tags)
        path = tags.get("highway") in PATH_WIDTHS and tags.get("tunnel") not in {"yes", "building_passage", "culvert"}
        if not kind and not path:
            continue
        geom = line(eid)
        if geom.is_empty or not park.intersects(geom):
            continue
        if kind and geom.is_ring and eid not in used:
            areas[kind].append(make_valid(Polygon(geom)).intersection(park))
        elif path and tags.get("area") != "yes":
            path_kind = "bridge" if tags.get("bridge") in {"yes", "boardwalk", "viaduct"} else "path"
            areas[path_kind].append(geom.buffer(width(tags) / 2, quad_segs=3).intersection(park))

    lonlat = [loc for loc, tags in nodes.values() if tags.get("natural") == "tree"]
    xs, ys = local(*zip(*lonlat))
    trees = [Point(x, y) for x, y in zip(xs, ys) if park.covers(Point(x, y))]
    print("Central Park mapped feature counts", {key: len(value) for key, value in areas.items()})
    return {key: unary_union(geom) for key, geom in areas.items()}, trees


def tree(meshes, name, x, y, diameter):
    radius = min(5.2, max(1.25, 1.05 + diameter * 0.085))
    height = min(17, max(4.2, 3.2 + diameter * 0.38))
    sides = 6
    canopy = [[x + radius * math.cos(math.tau * i / sides),
               y + radius * math.sin(math.tau * i / sides), height * 0.73]
              for i in range(sides)]
    canopy.extend([[x, y, height], [x, y, height * 0.43]])
    crown_color = ("#427345", "#4D8048", "#55874D")[int(abs(x * 173 + y * 379)) % 3]
    crown_faces = [[i, (i + 1) % sides, sides] for i in range(sides)]
    crown_faces += [[(i + 1) % sides, i, sides + 1] for i in range(sides)]
    meshes.add((f"{name} tree crowns", crown_color), canopy, crown_faces)
    r = max(0.07, min(0.45, diameter * 0.0127))
    trunk = [[x + dx * r, y + dy * r, z] for z in (0.10, height * 0.60)
             for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    trunk_faces = []
    for i in range(4):
        j = (i + 1) % 4
        trunk_faces.extend([[i, j, j + 4], [i, j + 4, i + 4]])
    meshes.add((f"{name} tree trunks", "#79604A"), trunk, trunk_faces)


def render_trees(meshes, park_names, park_geoms, water, osm_trees, central):
    parks_index = STRtree(park_geoms)
    occupied = set()
    accepted = {"Central Park": 0, "Other parks": 0}
    for index in range(6):
        live = [feature for feature in features(f"trees-{index}.geojson")
                if feature["geometry"] and feature["properties"].get("tpcondition") != "Dead"]
        if not live:
            continue
        lon, lat = zip(*(feature["geometry"]["coordinates"] for feature in live))
        xs, ys = local(lon, lat)
        for feature, x, y in zip(live, xs, ys):
            p = Point(x, y)
            cell = (round(x), round(y))
            if cell in occupied or water.covers(p):
                continue
            if central.covers(p):
                label = "Central Park"
            else:
                hits = parks_index.query(p, predicate="covered_by")
                if not len(hits):
                    continue
                label = park_names[min(hits, key=lambda i: park_geoms[i].area)]
            occupied.add(cell)
            diameter = float(feature["properties"].get("dbh") or 12)
            tree(meshes, label, x, y, diameter)
            accepted["Central Park" if label == "Central Park" else "Other parks"] += 1
    fallback = 0
    city_cells = set(occupied)
    for p in osm_trees:
        x, y = p.x, p.y
        cell = (round(x), round(y))
        if cell in occupied or water.covers(p):
            continue
        if any((cell[0] + dx, cell[1] + dy) in city_cells for dx in range(-2, 3) for dy in range(-2, 3)):
            continue
        tree(meshes, "Central Park", x, y, 12)
        occupied.add(cell)
        fallback += 1
    print("Trees from NYC inventory", accepted, "additional OSM trees", fallback)


def main():
    boro = next(f for f in features("nyc-boundary.geojson") if f["properties"]["BoroName"] == "Manhattan")
    island = max(polygons(feature_geometry(boro)), key=lambda g: g.area)
    prepare(island)
    parks = {}
    for feature in features("nyc-parks.geojson"):
        props = feature["properties"]
        if not feature["geometry"] or props.get("retired") is True:
            continue
        geom = feature_geometry(feature)
        if not island.intersects(geom):
            continue
        geom = geom.intersection(island)
        if geom.area >= 0.5:
            parks[props["gispropnum"]] = (props.get("signname") or props.get("name311") or props["gispropnum"], geom)
    _, central = parks.pop("M010")
    prepare(central)
    areas, osm_trees = central_details(central)
    water, lawn, wood, path = [areas[key] for key in ("water", "lawn", "woodland", "path")]
    prepare(water)
    path = path.difference(water).union(areas.get("bridge", Polygon()))
    lawn = lawn.difference(water)
    wood = wood.difference(water.union(lawn))
    temp = ROOT / "parks.jsonl.tmp"
    with temp.open("w") as output:
        meshes = Meshes(output)
        for name, geom in parks.values():
            meshes.surface((name, "#79A962"), geom.difference(central), 0.10)
        meshes.surface(("Central Park", "#79A962"), central.difference(unary_union([water, lawn, wood])), 0.10)
        meshes.surface(("Central Park lawns and gardens", "#94BD68"), lawn, 0.10)
        meshes.surface(("Central Park woodland", "#598A50"), wood, 0.10)
        meshes.surface(("Central Park lakes and ponds", "#5B9CA9"), water, 0.10)
        meshes.surface(("Central Park paths", "#C9B894"), path, 0.15)
        park_names, park_geoms = zip(*parks.values())
        render_trees(meshes, park_names, park_geoms, water, osm_trees, central)
        for key in list(meshes.batches):
            meshes.flush(key)
        if meshes.stats["triangles"] >= 1_000_000:
            raise ValueError(f"Mesh exceeds triangle budget: {meshes.stats['triangles']}")
    temp.replace(ROOT / "parks.jsonl")
    print("Island park properties including Central Park", len(parks) + 1)
    print(f"Central Park area {central.area:,.0f} m², water {water.area:,.0f} m², paths {path.area:,.0f} m²")
    print(dict(meshes.stats))


if __name__ == "__main__":
    main()
