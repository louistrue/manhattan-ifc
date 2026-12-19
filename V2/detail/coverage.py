"""Inventory modeled block walls and inferred façade coverage from city.sqlite.

Requires NumPy and Shapely 2 (already used by V2). Output coordinates are in
the packet's local metre grid. Coverage is inferred from nearby panel geometry.
"""

import argparse
from collections import defaultdict
from contextlib import closing
from functools import lru_cache
import json
import math
from pathlib import Path
import sqlite3

import numpy as np
import shapely as s
from shapely.geometry import LineString, Polygon, box

try:
    from orjson import loads
except ImportError:
    from json import loads


DETAIL_LAYERS = ("upper", "frontage", "craft", "facades", "haughwout")
MIN_WALL = 2.5
PARTY_PROBE = 0.12
PLANE_TOL = 0.025


def parts(geometry, kind):
    if geometry.is_empty:
        return
    if geometry.geom_type == kind:
        yield geometry
    elif hasattr(geometry, "geoms"):
        for item in geometry.geoms:
            yield from parts(item, kind)


class Mesh:
    def __init__(self, packet):
        _, _, _, self.color, vertices, faces = loads(packet)
        vertices = np.asarray(vertices, dtype=float).reshape(-1, 3)
        self.base = float(vertices[:, 2].min()) if len(vertices) else None
        self.top = float(vertices[:, 2].max()) if len(vertices) else None
        triangles = vertices[np.asarray(faces, dtype=np.intp).reshape(-1, 3)]
        self.low = triangles.min(axis=1)
        self.high = triangles.max(axis=1)
        self.triangles = triangles
        normals = np.cross(triangles[:, 1] - triangles[:, 0],
                           triangles[:, 2] - triangles[:, 0])
        horizontal = np.linalg.norm(normals[:, :2], axis=1)
        self.vertical = (horizontal > 1e-8) & (abs(normals[:, 2]) <= 0.01 * horizontal)
        self.normals = normals[self.vertical, :2] / horizontal[self.vertical, None]
        self.levels = np.unique(triangles[:, :, 2])

    def planes(self):
        triangles = self.triangles[self.vertical]
        if not len(triangles):
            return
        origin = triangles[0, 0, :2]
        groups = defaultdict(list)
        for tri, normal in zip(triangles, self.normals):
            # Fit in local coordinates so angular rounding does not grow with
            # the distance of a building from the city origin.
            center = tri[:, :2].mean(axis=0) - origin
            angle = math.atan2(normal[1], normal[0])
            key = (round(angle, 3), round(center @ normal / PLANE_TOL))
            groups[key].append((tri, normal))

        for faces in groups.values():
            first, normal = faces[0]
            tangent = np.array([-normal[1], normal[0]])
            anchor = first[0, :2]
            polys = []
            for tri, _ in faces:
                x = (tri[:, :2] - anchor) @ tangent
                polys.append(Polygon(np.column_stack((x, tri[:, 2]))))
            yield anchor, tangent, normal, s.union_all(polys, grid_size=0.001)

    @lru_cache(maxsize=96)
    def section(self, z):
        """Horizontal solid section, including courtyards and setbacks."""
        triangles = self.triangles[(self.low[:, 2] < z) & (self.high[:, 2] > z)]
        if not len(triangles):
            return Polygon()
        points = []
        for index in range(3):
            a = triangles[:, index]
            b = triangles[:, (index + 1) % 3]
            crosses = (a[:, 2] < z) != (b[:, 2] < z)
            xy = np.full((len(triangles), 2), np.nan)
            p, q = a[crosses], b[crosses]
            t = (z - p[:, 2]) / (q[:, 2] - p[:, 2])
            xy[crosses] = p[:, :2] + t[:, None] * (q[:, :2] - p[:, :2])
            points.append(xy)
        points = np.stack(points, axis=1)
        segments = points[np.isfinite(points[:, :, 0])].reshape(-1, 2, 2)
        if not len(segments):
            return Polygon()
        return s.build_area(s.union_all(s.linestrings(segments), grid_size=0.001))


def party_mask(anchor, tangent, normal, wall, neighbors):
    left, low, right, high = wall.bounds
    origin = anchor + PARTY_PROBE * normal
    line = LineString([origin + left * tangent, origin + right * tangent])
    masks = []
    for mesh in neighbors:
        if mesh.base is None or mesh.top <= low or mesh.base >= high:
            continue
        cuts = [low, *mesh.levels[(low < mesh.levels) & (mesh.levels < high)], high]
        for z0, z1 in zip(cuts, cuts[1:]):
            if z1 - z0 < 0.001:
                continue
            section = mesh.section((z0 + z1) / 2)
            for blocked in parts(section.intersection(line), "LineString"):
                x = (np.asarray(blocked.coords) - origin) @ tangent
                if x.max() - x.min() > 0.001:
                    masks.append(box(x.min(), z0, x.max(), z1))
    return s.union_all(masks, grid_size=0.001)


def detail_mask(anchor, tangent, normal, wall, details):
    left, low, right, high = wall.bounds
    ends = np.array([anchor + left * tangent, anchor + right * tangent])
    minimum, maximum = ends.min(0) - 0.23, ends.max(0) + 0.23
    panels = []
    for mesh in details:
        near = ((mesh.high[:, :2] >= minimum).all(axis=1)
                & (mesh.low[:, :2] <= maximum).all(axis=1)
                & (mesh.high[:, 2] > low) & (mesh.low[:, 2] < high))
        triangles = mesh.triangles[mesh.vertical & near]
        if not len(triangles):
            continue
        normals = mesh.normals[near[mesh.vertical]]
        delta = triangles[:, :, :2] - anchor
        offset = delta @ normal
        x = delta @ tangent
        z = triangles[:, :, 2]
        a, b, c, d = x.min(1), x.max(1), z.min(1), z.max(1)
        # The V2 panel faces sit about 8 cm in front of the shell.
        # Reject returns, thin trim and detail on the other side of the wall.
        panel = ((abs(normals @ normal) >= 0.995)
                 & (offset.min(1) >= 0.025) & (offset.max(1) <= 0.23)
                 & (b - a >= 0.25) & (d - c >= 0.45)
                 & (b > left) & (a < right))
        # Include normal bay margins around observed panels. Keep larger
        # horizontal gaps and unserved storeys available for new modeling.
        panels.extend(box(x0 - 0.8, z0 - 0.75, x1 + 0.8, z1 + 0.75)
                      for x0, x1, z0, z1 in zip(a[panel], b[panel], c[panel], d[panel]))
    return s.union_all(panels, grid_size=0.001)


def rectangles(poly):
    """Decompose orthogonal regions and inscribe strips at raking edges."""
    cuts = set()
    for ring in (poly.exterior, *poly.interiors):
        for (x0, z0), (x1, z1) in zip(ring.coords, list(ring.coords)[1:]):
            cuts.update((x0, x1))
            if abs(z1 - z0) > 0.001 and abs(x1 - x0) > 1:
                count = math.ceil(abs(x1 - x0))
                cuts.update(np.linspace(x0, x1, count + 1)[1:-1])
    _, low, _, high = poly.bounds
    active = {}
    ordered = sorted(cuts)
    for a, b in zip(ordered, ordered[1:]):
        if b - a < 0.0009:
            continue
        strip = poly.intersection(box(a, low - 1, b, high + 1))
        next_active = {}
        for part in parts(strip, "Polygon"):
            x0, z0, x1, z1 = part.bounds
            if x1 - x0 < 0.0009:
                continue
            # Across a strip with no vertex inside it, both boundaries are
            # linear. Their tightest heights are at the two ends.
            for edge, inward in ((x0, 1), (x1, -1)):
                x = edge + inward * min(1e-6, (x1 - x0) / 4)
                section = part.intersection(LineString([(x, low - 1), (x, high + 1)]))
                if section.is_empty:
                    break
                z0, z1 = max(z0, section.bounds[1]), min(z1, section.bounds[3])
            else:
                interval = (math.ceil((z0 - 1e-8) * 1000) / 1000,
                            math.floor((z1 + 1e-8) * 1000) / 1000)
                if interval[1] > interval[0]:
                    next_active[interval] = (active.pop(interval, (x0, x0))[0], x1)
        for (z0, z1), (x0, x1) in active.items():
            yield x0, x1, z0, z1
        active = next_active
    for (z0, z1), (x0, x1) in active.items():
        yield x0, x1, z0, z1


def catalog(db, layers, order):
    placeholders = ",".join("?" for _ in layers)
    return list(db.execute(
        f"SELECT key,name,west,south,east,north FROM geometry "
        f"WHERE layer IN ({placeholders}) ORDER BY {order}", layers))


def inventory(db, limit, index=0, count=1):
    blocks = catalog(db, ("blocks",), "south,west,key")
    details = catalog(db, DETAIL_LAYERS, "key")
    block_index = s.STRtree([box(*row[2:]) for row in blocks])
    detail_index = s.STRtree([box(*row[2:]) for row in details])

    @lru_cache(maxsize=64)
    def load_block(key):
        return load(key)

    @lru_cache(maxsize=48)
    def load_detail(key):
        return load(key)

    def load(key):
        packet, = db.execute("SELECT packet FROM geometry WHERE key=?", (key,)).fetchone()
        return Mesh(packet)

    for key, name, west, south, east, north in blocks[:limit][len(blocks)*index//count:len(blocks)*(index+1)//count]:
        mesh = load_block(key)
        walls = []
        for anchor, tangent, normal, footprint in mesh.planes():
            for wall in parts(footprint, "Polygon"):
                left, low, right, high = wall.bounds
                if min(right - left, high - low) <= MIN_WALL:
                    continue
                ends = np.array([anchor + left * tangent, anchor + right * tangent])
                line = LineString(ends)
                neighbors = (load_block(blocks[i][0])
                             for i in block_index.query(line.buffer(PARTY_PROBE + 0.001))
                             if blocks[i][0] != key)
                exposed = wall.difference(party_mask(anchor, tangent, normal, wall, neighbors),
                                          grid_size=0.001)
                for region in parts(exposed, "Polygon"):
                    a, b, c, d = region.bounds
                    if min(c - a, d - b) <= MIN_WALL:
                        continue
                    nearby = (load_detail(details[i][0])
                              for i in detail_index.query(line.buffer(0.231)))
                    covered = detail_mask(anchor, tangent, normal, region, nearby)
                    for flag, area in ((True, region.intersection(covered)),
                                       (False, region.difference(covered))):
                        for poly in parts(area, "Polygon"):
                            for a, b, z0, z1 in rectangles(poly):
                                xy = np.round(np.r_[anchor + a * tangent,
                                                    anchor + b * tangent], 3)
                                walls.append([*xy.tolist(), z0, z1, flag])
        yield dict(key=key, name=name, color=mesh.color, base=mesh.base, top=mesh.top,
                   walls=sorted(walls))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("city", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--limit", type=int, help="emit at most N blocks in south/west order")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be nonnegative")
    if (args.city.resolve() == args.output.resolve()
            or (args.output.exists() and args.city.exists() and args.output.samefile(args.city))):
        parser.error("output must differ from the input database")
    uri = args.city.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db, args.output.open("w", encoding="utf-8") as out:
        db.execute("BEGIN")
        for building in inventory(db, args.limit):
            out.write(json.dumps(building, separators=(",", ":"), ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
