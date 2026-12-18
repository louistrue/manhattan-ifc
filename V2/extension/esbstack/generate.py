#!/usr/bin/env python3
"""Build the Empire State Building structural floor stack in Manhattan coordinates."""
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
os.chdir(ROOT)  # geo loads its scene data relative to Manhattan.
sys.path.insert(0, str(OUT.parents[1] / "empire"))

import generate as public
import numpy as np
import orjson
from shapely import constrained_delaunay_triangles, orient_polygons
from shapely.affinity import translate
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
import towers

CX, CY = 4.6, 0.1
SLAB = 0.30
CLEARANCE = 0.045
LEVELS = list(range(-2, 0)) + list(range(1, 103))


class Envelope:
    """Read envelope rings by passing a recorder to the original shell builder."""

    def __init__(self, footprint):
        self.footprint = footprint
        self.sections = []
        towers.empire(self)

    def ground(self, facade, height):
        self.sections.append((height, self.footprint))

    def prism(self, facade, levels, **kwargs):
        self.loft(facade.shell, [towers.rect(*level) for level in levels])

    def loft(self, color, rings):
        for lower, upper in zip(rings, rings[1:]):
            self.sections.append((np.asarray(lower), np.asarray(upper)))

    def mast(self, color, levels, x=0, y=0, n=12):
        if n == 8:  # Mooring enclosure only. Other masts are antenna or bands.
            self.loft(color, [towers.round_ring(z, r, x, y, n) for z, r in levels])

    def brace(self, *args):
        pass

    def section(self, z):
        if z < self.sections[0][0]:
            return self.footprint
        rings = []
        for lower, upper in self.sections[1:]:
            a, b = lower[0, 2], upper[0, 2]
            if a <= z <= b:
                ring = lower + (upper - lower) * ((z - a) / (b - a))
                rings.append(Polygon(ring[:, :2]))
        if 378 <= z <= 383.65:
            # Interface for the parent's raised 102 observatory shell band.
            rings.append(Polygon([p[:2] for p in towers.round_ring(z, 5.20, CX, CY, 8)]))
        if not rings:
            raise ValueError(f"No envelope at {z}")
        return unary_union(rings)

    def throughout(self, low, high):
        samples = [low, high]
        for lower, upper in self.sections[1:]:
            for z in (lower[0, 2], upper[0, 2], 378):
                for side in (-0.001, 0.001):
                    if low < z + side < high:
                        samples.append(z + side)
        shape = self.section(samples[0])
        for z in sorted(set(samples[1:])):
            shape = shape.intersection(self.section(z))
        return shape.buffer(-0.24, join_style="mitre")


def floor_heights():
    # Published observation decks plus public-interior and shell tie points.
    anchors = {
        -2: -8.30, -1: -4.20, 1: 0.30, 2: 4.56, 3: 8.28, 4: 12.07,
        5: 15.85, 6: 22.40, 7: 26.32, 21: 84.34, 25: 96.34, 30: 117.34,
        72: 264.34, 79: 295.34, 80: 299.50, 81: 303.30, 85: 316.37,
        86: 320.04, 87: 326.34, 102: 381.00,
    }
    floors = list(anchors)
    return {n: round(float(np.interp(n, floors, list(anchors.values()))), 3) for n in LEVELS}


def reservations():
    """Public room envelopes, plus the ground concourse's two-story voids."""
    return [
        (box(46.40, -3.52, 68.44, 4.52), 0.10, 11.16),
        (box(-27.77, -13.37, 47.12, 14.71), 0.10, 8.73),
        (box(46.65, -7.20, 54.14, 8.22), 0.10, 8.65),
        (box(-22.98, -28.09, -17.42, 29.79), 0.10, 4.52),
        (box(26.37, -28.09, 31.94, 29.79), 0.10, 4.52),
        (box(-57.25, 19.35, -35.75, 29.88), 0.10, 4.53),
        (box(0.81, -14.60, 6.50, 15.95), 3.99, 5.55),
        (box(-57.25, -12.25, -28.75, 18.25), 4.37, 8.63),
        (box(-17.03, -13.79, 26.24, 13.99), 299.31, 302.69),
        (box(-16.40, -13.10, 25.61, 13.31), 319.80, 323.27),
        (box(-8.40, -8.70, 17.60, 8.90), 319.80, 323.27),
    ]


def free_area(shape, low, high, protected):
    for ring, start, end in protected:
        if low < end and start < high:
            shape = shape.difference(ring)
    return shape


def plan_core(level, outline):
    if level >= 87:
        half_x, half_y = 1.53, 1.21
        return box(CX-half_x, CY-half_y, CX+half_x, CY+half_y)
    if level == 86:
        return box(-0.50, -2.50, 9.70, 2.70)
    if level == 80:
        return box(-9.60, -7.50, 17.80, 7.70)
    if level in (1, 2):
        return box(-23.60, -7.30, 39.60, 8.20)
    x1, y1, x2, y2 = outline.bounds
    # The historical leasing plans show a roughly 28 ft perimeter office ring.
    half_x = min(30.5, max(2.40, (x2-x1)/2 - 8.53))
    half_y = min(11.8, max(2.50, (y2-y1)/2 - 8.53))
    return box(CX-half_x, CY-half_y, CX+half_x, CY+half_y)


def shafts(level, core):
    x1, y1, x2, y2 = core.bounds
    if level >= 87:
        return [core]
    if level in (1, 2, 80, 86):
        return []
    # Two banks along the length of the tower, with a corridor between and
    # segmented elevator/stair wells separated by solid cross walls.
    mid = (y1+y2)/2
    banks = [(y1+0.17, mid-1.03), (mid+1.03, y2-0.17)]
    count = max(1, round((x2-x1)/5.7))
    stations = np.linspace(x1+0.15, x2-0.15, count+1)
    return [
        box(a+0.12, y, b-0.12, yy)
        for a, b in zip(stations, stations[1:])
        for y, yy in banks
    ]


def polygons(shape):
    if shape.geom_type == "Polygon":
        if shape.area > 1e-5:
            yield orient_polygons(shape)
    elif hasattr(shape, "geoms"):
        for part in shape.geoms:
            yield from polygons(part)


class Mesh:
    def __init__(self):
        self.points = []
        self.faces = []

    def face(self, corners):
        first = len(self.points)
        self.points.extend(corners)
        self.faces.extend((first, first+i, first+i+1) for i in range(1, len(corners)-1))

    def extrude(self, shape, low, high):
        for part in polygons(shape):
            for triangle in orient_polygons(constrained_delaunay_triangles(part)).geoms:
                corners = list(triangle.exterior.coords)[:-1]
                self.face([(x, y, high) for x, y in corners])
                self.face([(x, y, low) for x, y in reversed(corners)])
            for boundary in [part.exterior, *part.interiors]:
                ring = list(boundary.coords)
                for (x, y), (u, v) in zip(ring, ring[1:]):
                    self.face([(x, y, low), (u, v, low), (u, v, high), (x, y, high)])

    def records(self, name, color, tower, center, datum):
        xyz = world(self.points, tower, center, datum)
        for start in range(0, len(self.faces), 8000):
            tri = xyz[self.faces[start:start+8000]]
            normal = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
            tri = tri[np.einsum("ij,ij->i", normal, normal) > 1e-12]
            assert len(tri), name
            points, ids = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
            yield [name, color, points, ids.reshape(-1, 3)]


def world(points, tower, center, datum):
    xyz = np.asarray(points, dtype=float).copy()
    xyz[:, :2] = xyz[:, :2] @ tower.rotation + center
    xyz[:, 2] += datum
    return xyz.round(4)


def steel_section(size, mast):
    if mast:
        outer = box(-size/2, -size/2, size/2, size/2)
        return outer.difference(outer.buffer(-0.045, join_style="mitre"))
    half, web = size/2, size*0.14
    shoulder = half-size*0.22
    return Polygon([
        (-half, -half), (half, -half), (half, -shoulder), (web, -shoulder),
        (web, shoulder), (half, shoulder), (half, half), (-half, half),
        (-half, shoulder), (-web, shoulder), (-web, -shoulder), (-half, -shoulder),
    ])


def columns(level, allowed, core):
    if allowed.is_empty:
        return
    size = 0.25 if level >= 87 else (0.74 if level < 7 else 0.58 if level < 72 else 0.43)
    section = steel_section(size, level >= 87)
    if level >= 87:
        candidates = [(CX+x, CY+y) for x in (-1.85, 1.85) for y in (-1.54, 1.54)]
    else:
        x1, y1, x2, y2 = allowed.bounds
        a, b, c, d = core.bounds
        candidates = [
            (CX+i*5.65, y)
            for i in range(-14, 15)
            for y in (y1+0.63, b-0.56, d+0.56, y2-0.63)
        ] + [
            (x, CY+i*5.55)
            for i in range(-6, 7, 2)
            for x in (x1+0.63, a-0.56, c+0.56, x2-0.63)
        ]
    accepted = []
    for x, y in candidates:
        origin = Point(x, y)
        if any(origin.distance(other) < size+0.12 for other in accepted):
            continue
        column = translate(section, xoff=x, yoff=y)
        if allowed.covers(column.buffer(CLEARANCE)) and not core.intersects(column):
            accepted.append(origin)
            yield column


def floor_plan(level, z, envelope):
    cover = {1: 0.22, 80: 0.18, 86: 0.25, 102: 0.18}.get(level, 0)
    top = z-cover
    perimeter = envelope.throughout(top-SLAB, top)
    assert perimeter.geom_type == "Polygon"
    if level == 86:
        perimeter = Polygon(public.oct_rect(CX, CY, 41.65, 26.05, 1.05))
    if level == 102:
        perimeter = Polygon([p[:2] for p in towers.round_ring(z, 4.97, CX, CY, 8)])
    assert envelope.section(top).covers(perimeter)
    return perimeter, top


def make_level(level, z, next_z, envelope, protected):
    outline, top = floor_plan(level, z, envelope)
    core = plan_core(level, outline)
    assert outline.covers(core)
    wells = shafts(level, core)
    slab = free_area(outline.difference(unary_union(wells)), top-SLAB, top, protected)

    substructure = Mesh()
    substructure.extrude(slab, top-SLAB, top)
    assert substructure.faces
    yields = [("Structural deck" if level != 102 else "Observatory substrate", "#b2a499", substructure)]
    if level in (1, 80):
        finish = Mesh()
        finish.extrude(free_area(slab, top, z, protected), top, z)
        yields.append(("Floor outside reserved public rooms", "#b2a499", finish))

    next_cover = {1: 0.22, 80: 0.18, 86: 0.25, 102: 0.18}.get(level+1, 0)
    high = next_z-next_cover-SLAB
    if level < 102 and level != 86:
        allowed = free_area(envelope.throughout(z, high), z, high, protected)
        frame = Mesh()
        for column in columns(level, allowed, core):
            frame.extrude(column, z, high)
        yields.append(("Steel columns", "#55565b", frame))
        if wells and level < 87:
            # Shaft wall envelopes remain open at both ends of each through-hole.
            service_core = Mesh()
            walls = unary_union([well.buffer(0.14, join_style="mitre").difference(well) for well in wells])
            service_core.extrude(walls.intersection(allowed), z, high)
            yields.append(("Lift and service shaft walls", "#8f8279", service_core))

    description = ("Estimated mast landing" if 87 <= level <= 101 else
                   "Estimated basement" if level < 0 else
                   "Observatory datum" if level in (86, 102) else "Estimated floor")
    metadata = {"level": level, "z": z, "outline": [list(p) for p in list(outline.exterior.coords)[:-1]],
                "core": list(core.bounds)}
    return metadata, [(f"{level} {description} | {name}", color, mesh)
                      for name, color, mesh in yields if mesh.faces]


def main():
    tower, center, datum, _ = public.registration()
    envelope = Envelope(tower.footprint)
    heights = floor_heights()
    protected = reservations()
    plans, cameras = [], []
    records = triangles = max_vertices = 0
    with (OUT / "esbstack.jsonl.tmp").open("wb") as output:
        for level, next_level in zip(LEVELS, LEVELS[1:]+[None]):
            z = heights[level]
            metadata, meshes = make_level(level, z, heights.get(next_level, z+3), envelope, protected)
            plans.append(metadata)
            for name, color, mesh in meshes:
                for entry in mesh.records(name, color, tower, center, datum):
                    _, _, points, faces = entry
                    assert len(points) <= 24000 and np.isfinite(points).all()
                    assert faces.min() == 0 and faces.max() == len(points)-1 and len(faces)
                    output.write(orjson.dumps(entry, option=orjson.OPT_SERIALIZE_NUMPY)+b"\n")
                    records += 1
                    triangles += len(faces)
                    max_vertices = max(max_vertices, len(points))

    for level, label in [(6, "Podium"), (30, "Low tower"), (62, "Mid tower"), (82, "Upper tower")]:
        z = heights[level]
        y = plans[LEVELS.index(level)]["core"][3]+3.0
        pair = world([(-9, y, z+1.60), (10, y+0.65, z+1.55)], tower, center, datum)
        cameras.append([f"{label} | Level {level} office ring", *pair.tolist(), 64])

    assert 30000 <= triangles <= 380000
    assert [plan["level"] for plan in plans] == LEVELS
    assert all(a["z"] < b["z"] for a, b in zip(plans, plans[1:]))
    for filename, content in [("levels.json", plans), ("cameras.json", cameras)]:
        target = OUT / filename
        temp = target.with_suffix(".json.tmp")
        temp.write_bytes(orjson.dumps(content, option=orjson.OPT_INDENT_2)+b"\n")
        temp.replace(target)
    (OUT / "esbstack.jsonl.tmp").replace(OUT / "esbstack.jsonl")
    print(f"{len(plans)} levels, {records} records, {triangles:,} triangles, max {max_vertices:,} vertices")


if __name__ == "__main__":
    main()
