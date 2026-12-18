"""Build and verify HWM42 visualization meshes. Run from Manhattan/V2."""
from collections import Counter
from pathlib import Path
import json
import re
import sqlite3
import sys

import numpy as np
from shapely.geometry import LineString, Point

sys.path.insert(0, str(Path.cwd()))
import geo
import relief
from util.make_util import box, combine, load

OUT = Path(__file__).resolve().parent
SIDES = 16
relief.grid[:] = np.load("grade.npy")

E8, E7, S7, EB, SB = geo.ll(np.array([
    (-73.9897914, 40.7572335), (-73.9869489, 40.7560361),
    (-73.9874470, 40.7553730), (-73.9864249, 40.7558193),
    (-73.9866712, 40.7550539),
]))


def offset(a, b, metres):
    d = b - a
    shift = metres * np.array([-d[1], d[0]]) / np.linalg.norm(d)
    return a + shift, b + shift


def join(a, b):
    start, end = a
    other, last = b
    first_direction = end - start
    f, _ = np.linalg.solve(np.column_stack((first_direction, other - last)), other - start)
    return [start, start + f * first_direction, last]


def station_path(xy, depth):
    sampled = np.concatenate([
        np.linspace(a, b, int(np.ceil(np.linalg.norm(b - a) / 2)), endpoint=False)
        for a, b in zip(xy, xy[1:])
    ] + [np.array([xy[-1]])])
    return np.column_stack((sampled, relief.elev(sampled) - depth))


def unit(v):
    return v / np.linalg.norm(v)


def sweep(path, radius, hollow):
    directions = [unit(b - a) for a, b in zip(path, path[1:])]
    normals = [directions[0]] + [
        unit(a + b) for a, b in zip(directions, directions[1:])
    ] + [directions[-1]]
    angles = np.arange(SIDES) * 2 * np.pi / SIDES
    rings = []
    for point, tangent, segment in zip(path, normals, [directions[0]] + directions):
        # Place a miter ring in the bisector plane and stretch it along the turn.
        reference = np.array([0, 1, 0]) if abs(tangent[2]) > .9 else np.array([0, 0, 1])
        u = unit(np.cross(reference, tangent))
        v = np.cross(tangent, u)
        circle = np.cos(angles)[:, None] * u + np.sin(angles)[:, None] * v
        bend = segment - np.dot(segment, tangent) * tangent
        if np.linalg.norm(bend) > 1e-8:
            bend = unit(bend)
            circle += (circle @ bend)[:, None] * bend * (1 / np.dot(segment, tangent) - 1)
        rings.append(circle)
    radii = [radius, radius * .81] if hollow else [radius]
    vertices = np.concatenate([path[:, None, :] + r * np.array(rings) for r in radii]).reshape(-1, 3)
    faces = []

    def bridge(a, b, flip=False):
        for i in range(SIDES):
            j = (i + 1) % SIDES
            pair = [(a+i, a+j, b+j), (a+i, b+j, b+i)]
            faces.extend(t[::-1] if flip else t for t in pair)

    ring_count = len(path)
    inner = ring_count * SIDES
    end = inner - SIDES
    for i in range(0, end, SIDES):
        bridge(i, i + SIDES)
        if hollow:
            bridge(inner + i, inner + i + SIDES, True)
    if hollow:
        bridge(0, inner, True)
        bridge(end, inner + end)
    else:
        for i in range(1, SIDES - 1):
            faces.extend([(0, i+1, i), (end, end+i, end+i+1)])
    return vertices, np.array(faces)


def row(label, colour, mesh):
    vertices, faces = mesh
    return ["SCHEMATIC | " + label, colour, vertices.round(3).tolist(), faces.tolist()]


def intersections(a, b, triangles):
    """Distances along a segment to actual triangles, including edge hits."""
    direction = b - a
    p, q, r = triangles.transpose(1, 0, 2)
    e1, e2 = q - p, r - p
    h = np.cross(direction, e2)
    det = np.einsum("ij,ij->i", e1, h)
    valid = abs(det) > 1e-9
    inv = np.divide(1, det, out=np.zeros_like(det), where=valid)
    s = a - p
    u = inv * np.einsum("ij,ij->i", s, h)
    t = np.cross(s, e1)
    v = inv * (t @ direction)
    f = inv * np.einsum("ij,ij->i", e2, t)
    eps = 1e-7
    hit = valid & (u >= -eps) & (v >= -eps) & (u+v <= 1+eps) & (f >= 0) & (f <= 1)
    return np.unique(np.round(f[hit] * np.linalg.norm(direction), 5))


def triangles(product):
    return np.array(product[2])[np.array(product[3])]


def surface(db, xy, layer, label):
    x, y = xy
    packets = db.execute(
        """SELECT packet FROM geometry WHERE layer=? AND name LIKE ?
           AND west<=? AND east>=? AND south<=? AND north>=?""",
        (layer, label + "%", x, x, y, y),
    )
    local = []
    for packet, in packets:
        _, _, _, _, vertices, faces = geo.j.loads(packet)
        v = np.array(vertices)[np.array(faces)]
        local.extend(v[(abs(v[:, :, :2] - xy) < 1).all(axis=(1, 2))])
    return np.asarray(local)


def validate(products):
    names = set()
    for name, colour, vertices, faces in products:
        assert name.startswith("SCHEMATIC | ") and name not in names
        names.add(name)
        assert re.fullmatch(r"#[0-9A-F]{6}", colour)
        v, f = np.array(vertices), np.array(faces)
        assert 0 < len(v) <= 24000 and np.isfinite(v).all()
        assert f.ndim == 2 and f.shape[1] == 3 and f.min() == 0 and f.max() < len(v)
        a, b, c = v[f].transpose(1, 0, 2)
        assert np.min(np.linalg.norm(np.cross(b - a, c - a), axis=1)) > 1e-8
        edges = Counter(tuple(sorted((a, b))) for face in faces for a, b in zip(face, face[1:] + face[:1]))
        assert set(edges.values()) == {2}, name


def main():
    configs = {
        "trunk": (join(offset(E8, E7, 1.5), offset(E7, S7, -2.2)),
                  48, 1.95, "#367DAA", "W 42nd St and 7th Ave trunk water"),
        "distribution": (join(offset(S7, E7, -2.1), offset(E7, EB, 2.1)),
                         12, 1.35, "#56AFC8", "7th Ave and W 42nd St distribution water"),
        "broadway": (offset(EB, SB, .8), 20, 1.55, "#56AFC8", "Broadway distribution water"),
        "sewer": ([E7, S7], 15, 2.80, "#C28B52", "7th Ave combined sewer"),
    }
    paths, mains = {}, {}
    for key, (xy, inches, depth, colour, name) in configs.items():
        path = paths[key] = station_path(xy, depth)
        mains[key] = row(f"{name} | {inches} in nominal | alignment and Z estimated",
                         colour, sweep(path, inches * .0254 / 2, hollow=True))
        print(f"{key}: {LineString(path[:, :2]).length:.2f} m")

    inventory = {}
    for filename in ("hydrants-mn", "basins-full"):
        records, xy = load(filename)
        for record, point in zip(records, xy):
            inventory.setdefault(record["unitid"], point)

    additions, chambers, contacts = [], [], []
    examples = [
        ("H102780", "distribution"), ("H102792", "distribution"),
        ("H102906", "broadway"), ("CB106652", "sewer"), ("CB106633", "sewer"),
    ]
    with sqlite3.connect("file:Manhattan.sqlite?mode=ro", uri=True) as db:
        for asset, key in examples:
            xy = inventory[asset]
            is_basin = key == "sewer"
            layer, label = ("drainage", "DEP mapped catch basin | grate recess") if is_basin else (
                "waterworks", "DEP mapped hydrant | generic black barrel")
            surface_mesh = surface(db, xy, layer, label)
            z = relief.elev([xy])[0]
            floor, high = np.r_[xy, z - .25], np.r_[xy, z + .15]
            hits = intersections(floor, high, surface_mesh)
            assert len(hits) == 1, (asset, hits)
            surface_z = floor[2] + hits[0]

            host_path = paths[key]
            line = LineString(host_path)
            tap = np.array(line.interpolate(line.project(Point(xy))).coords[0])
            knee = np.r_[xy, tap[2]]
            end = np.r_[xy, surface_z + .012]
            branch = row(f"illustrative {'basin lateral' if is_basin else 'hydrant lead'} | DEP {asset}",
                         "#D4995C" if is_basin else "#64B9D0",
                         sweep(np.array([tap, knee, end]), .085 if is_basin else .055, hollow=False))
            additions.append(branch)
            host_hits = intersections(tap, knee, triangles(mains[key]))
            assert len(host_hits) >= 2 and host_hits[0] > .05, (asset, host_hits)
            for other, main_mesh in mains.items():
                if other != key:
                    assert not len(intersections(tap, knee, triangles(main_mesh))), (asset, other)
                    assert not len(intersections(knee, end, triangles(main_mesh))), (asset, other)
            # The center of the serialized upper cap must extend into the actual surface mesh.
            cap = np.array(branch[2])[-SIDES:].mean(axis=0)
            cap_hits = intersections(knee, cap, surface_mesh)
            assert len(cap_hits) == 1 and .009 < cap[2] - surface_z < .015, (asset, cap)
            if is_basin:
                x, y = xy
                chamber = row(f"open-sided standard-derived basin chamber | DEP {asset}", "#A39C89",
                              combine([box(x+a, x+b, y+c, y+d, z+e, z+f) for a,b,c,d,e,f in [
                                  (-.81, .81, -.735, .735, -1.76, -1.61),
                                  (-.81, -.64, -.735, .735, -1.61, -.22),
                                  (.64, .81, -.735, .735, -1.61, -.22),
                                  (-.64, .64, .565, .735, -1.61, -.22),
                              ]]))
                assert len(intersections(knee, cap, triangles(chamber))) == 2
                chambers.append(chamber)
            contacts.append((asset, key, float(np.linalg.norm(knee - tap)), surface_z, host_hits.tolist()))

    products = {
        "water-cutaway-replace": [mains[k] for k in ("trunk", "distribution", "broadway")],
        "sewer-cutaway-replace": [mains["sewer"], *chambers],
        "utility": additions,
    }
    validate([product for rows in products.values() for product in rows])
    for stem, rows in products.items():
        target = OUT / (stem + ".jsonl")
        target.write_text("".join(json.dumps(product, separators=(",", ":")) + "\n" for product in rows))
        serialized = [json.loads(line) for line in target.read_text().splitlines()]
        validate(serialized)
        print(f"{target.name}: {len(rows)} products, {sum(len(r[3]) for r in rows)} triangles, "
              f"max {max(len(r[2]) for r in rows)} vertices/product")
    for asset, key, run, z, hits in contacts:
        print(f"{asset} -> {key}: {run:.2f} m horizontal, mapped mesh Z {z:.3f} m, "
              f"shell hits at {hits} m from tap")


if __name__ == "__main__":
    main()
