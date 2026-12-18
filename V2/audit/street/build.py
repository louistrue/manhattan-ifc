"""Build street-audit JSONL from the read-only V2 geometry inventory."""
import json
import sqlite3
from collections import Counter
from pathlib import Path

import numpy as np
from shapely import orient_polygons
from shapely.geometry import Point, Polygon

from city import prism

OUT = Path(__file__).resolve().parent
DB = sqlite3.connect("file:Manhattan.sqlite?mode=ro", uri=True)


def read_layer(layer):
    return [json.loads(p)[2:] for p, in DB.execute(
        "SELECT packet FROM geometry WHERE layer=? ORDER BY rowid", (layer,)
    )]


def read_block(key, bin_number):
    packet, = DB.execute(
        "SELECT packet FROM geometry WHERE layer='blocks' AND key=?", (key,)
    ).fetchone()
    record = json.loads(packet)[2:]
    assert f"BIN {bin_number}" in record[0]
    return record


def solid(name, color, poly, bottom, top):
    assert poly.is_valid and poly.area > 0
    v, f, _ = prism(poly, 1)
    z0 = bottom(v[:, :2]) if callable(bottom) else bottom
    z1 = top(v[:, :2]) if callable(top) else top
    v[:, 2] = np.where(v[:, 2] == 0, z0, z1)
    assert (v[:len(v)//2, 2] < v[len(v)//2:, 2]).all()
    return [name, color, v.round(3).tolist(), np.asarray(f).tolist()]


def polygon(v, ids):
    return orient_polygons(Polygon(v[ids, :2]))


def strip(a, b, along, inner, outer, left=0, right=0):
    """Rectangular strip at signed offsets from an oriented boundary edge."""
    a, b = a + along * left, b - along * right
    outward = np.array([along[1], -along[0]])
    return Polygon([a + outward*inner, b + outward*inner,
                    b + outward*outer, a + outward*outer])


def haughwout():
    host = read_block("blocks-4746", "1007227")
    v = np.array(host[2])
    outline = polygon(v, list(range(11)))
    products = [host]
    for level, top in enumerate((7.652, 13.522, 17.913, 22.303, 26.693), 1):
        footprint = outline.buffer(-0.14, join_style="mitre")
        products.append(solid(f"E.V. Haughwout | schematic floor {level:02}",
                              "#aaa18c", footprint, top - 0.22, top))
    # Three long arcade runs. The short corner jogs carry no corresponding trim.
    ring = list(outline.exterior.coords)
    edges = [(np.array(a), np.array(b)) for a, b in zip(ring, ring[1:])
             if {tuple(a), tuple(b)} in [
                 {tuple(v[i, :2]), tuple(v[j, :2])} for i, j in ((8, 9), (5, 4), (4, 3))
             ]]
    assert len(edges) == 3
    for i, (a, b) in enumerate(edges, 1):
        u = (b - a) / np.linalg.norm(b - a)
        backing = strip(a, b, u, -0.035, 0.060, 0.09, 0.09)
        products.append(solid(f"E.V. Haughwout | arcade backing {i:02}",
                              "#ddd4be", backing, 13.055, 13.125))
    return products


def times():
    old = read_layer("times")
    host = read_block("blocks-12730", "1022581")
    v = np.array(host[2])
    ground = polygon(v, list(range(9)))
    upper = polygon(v, [1, 2, 3, 4, 5])
    # Split two original wall triangles on the existing roof/setback junctions.
    repairs = {(1, 13, 12): ((1, 18, 12), (18, 13, 12)),
               (4, 9, 5): ((4, 9, 17), (4, 17, 5))}
    assert set(repairs) <= set(map(tuple, host[3]))
    host[3] = [list(g) for f in host[3] for g in repairs.get(tuple(f), (f,))]
    products = [host]
    for level, z in enumerate(np.linspace(16.25, 114.45, 26), 1):
        plan = ground if z <= 84.477 else upper
        products.append(solid(f"One Times Square | schematic floor {level:02}",
                              "#a49b8d", plan.buffer(-0.15, join_style="mitre"), z-0.24, z))

    # Match each old stack to its surveyed wall, keeping its panel count and palette.
    stacks = ((3, 2, 0, 5), (4, 3, 10, 5), (7, 5, 20, 5),
              (0, 7, 30, 9), (1, 0, 48, 5), (2, 1, 58, 5))
    for i, j, first, count in stacks:
        a, b = v[[i, j], :2]
        u = (b - a) / np.linalg.norm(b - a)
        out = np.array([u[1], -u[0]])
        assert not ground.covers(Point((a+b)/2+out*0.02))
        frame = strip(a, b, u, -0.085, 0.66, 0.29, 0.29)
        led = strip(a, b, u, 0.62, 0.75, 0.56, 0.56)
        pitch = 6.8 if count == 9 else 10
        for n in range(count):
            z = 22.4 + n*pitch
            border, display = old[first + n*2:first + n*2 + 2]
            assert border[0].endswith("surround") and display[0].endswith("LED display")
            products.extend((solid(*border[:2], frame, z, z+pitch-0.045),
                             solid(*display[:2], led, z+0.33, z+pitch-0.375)))
    mast = old[68]
    assert mast[0].endswith("mast")
    mast_v = np.array(mast[2])
    mast_plan = Polygon(mast_v[:len(mast_v)//2, :2])
    products.append(solid("One Times Square | mast mounting collar", "#878984",
                          mast_plan.buffer(0.20), 118.35, 118.70))
    ball = old[69]
    canonical, ids = np.unique(ball[2], axis=0, return_inverse=True)
    ball = [*ball[:2], canonical.tolist(), ids[np.asarray(ball[3])].tolist()]
    steps = old[71:99]
    return products + [mast, ball, old[70], *steps, *guards(steps), old[101]]


def guards(steps):
    products = []
    for side in (0, 2):
        vertices, faces = [], []
        for step in steps:
            v = np.array(step[2])
            a, b, opposite = v[[side, side+1, (side+2)%4], :2]
            run = np.linalg.norm(b-a)
            u = (b-a)/run
            inward = opposite-b
            inward -= (inward @ u)*u
            inward /= np.linalg.norm(inward)
            a, b = a+inward*0.075, b+inward*0.075
            # The two side edges run in opposite directions around each tread.
            grade = np.linalg.lstsq(np.column_stack((v[4:, :2]-a, np.ones(4))),
                                  v[4:, 2], rcond=None)[0]

            def tread(xy):
                return (xy-a) @ grade[:2] + grade[2]

            def top(xy):
                along = (xy-a) @ u / run
                return tread(xy) + 1.0 + 0.19*(along if side == 0 else 1-along)

            glass = strip(a, b, u, -0.035, 0.035, 0.013, 0.013)
            assert Polygon(v[:4, :2]).covers(glass)
            _, _, vv, ff = solid("TKTS | glass balustrade", "#91acb6", glass,
                                 lambda xy: tread(xy)-0.030, top)
            faces.extend((np.array(ff)+len(vertices)).tolist())
            vertices.extend(vv)
        products.append(["TKTS | glass balustrade", "#91acb6", vertices, faces])
    return products


def memorial():
    old = [r for r in read_layer("places") if r[0].startswith("Memorial ")]
    assert len(old) == 10
    products = []
    for offset in (0, 5):
        parapet, basin, void, cascade, falls = old[offset:offset+5]
        edge = np.array(cascade[2])[::4, :2]
        outline = orient_polygons(Polygon(edge))
        opening = orient_polygons(Polygon(np.array(void[2])[:4, :2]))
        water_z = -5.940
        rim_z = water_z + 9.144
        bottom_z = water_z - 6.096
        products.append(parapet)
        products.append(solid(*basin[:2], outline.buffer(0.025, join_style="mitre")-opening,
                              -6.10, water_z))
        products.append(solid(*cascade[:2], outline.buffer(0.55, join_style="mitre")-outline,
                              -6.10, rim_z))
        products.append(solid(void[0] + " lining", "#182528",
                              opening.buffer(0.16, join_style="mitre")-opening,
                              bottom_z-0.12, water_z-0.015))
        products.append(solid(void[0] + " recessed bottom", void[1],
                              opening.buffer(0.025, join_style="mitre"),
                              bottom_z-0.12, bottom_z))
        vv, ff = [], []
        for a, b in zip(edge, np.roll(edge, -1, axis=0)):
            u = (b-a) / np.linalg.norm(b-a)
            inward = np.array([-u[1], u[0]])
            assert outline.covers(Point((a+b)/2+inward*0.012))
            for fraction in (np.arange(80)+0.5)/80:
                xy = a+(b-a)*fraction+inward*0.012
                p, q = xy-(b-a)*0.0015, xy+(b-a)*0.0015
                n = len(vv)
                vv.extend([(*p, water_z-0.025), (*q, water_z-0.025),
                           (*q, rim_z), (*p, rim_z)])
                ff.extend([[n, n+2, n+1], [n, n+3, n+2]])
        products.append([*falls[:2], np.round(vv, 3).tolist(), ff])
    return products


def validate(records):
    for name, color, vertices, faces in records:
        v, f = np.asarray(vertices), np.asarray(faces)
        assert name and len(color) == 7 and color.startswith("#")
        int(color[1:], 16)
        assert v.ndim == f.ndim == 2 and v.shape[1] == f.shape[1] == 3
        assert 0 < len(v) <= 25000 and np.isfinite(v).all()
        assert f.dtype.kind in "iu" and 0 <= f.min() <= f.max() < len(v)
        tri = v[f]
        assert (np.linalg.norm(np.cross(tri[:,1]-tri[:,0], tri[:,2]-tri[:,0]),
                               axis=1) > 1e-9).all(), name
        if name.endswith("falls"):
            continue
        edges = Counter((int(a), int(b)) for face in f for a, b in zip(face, np.roll(face, -1)))
        assert all(count == edges.get((b, a)) == 1
                   for (a, b), count in edges.items()), name
        tri -= v.mean(0)
        assert np.einsum("ij,ij->i", tri[:,0], np.cross(tri[:,1],tri[:,2])).sum() > 0, name


def write(filename, records):
    p = OUT / filename
    staged = p.with_suffix(".tmp")
    with staged.open("w") as f:
        for r in records:
            f.write(json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n")
    readback = [json.loads(row) for row in staged.read_text().splitlines()]
    assert readback == records
    validate(readback)
    staged.replace(p)
    print(filename, len(records), "products", sum(len(r[3]) for r in records),
          "triangles", max(len(r[2]) for r in records), "max vertices")


if __name__ == "__main__":
    write("haughwout.jsonl", haughwout())
    write("times-replace.jsonl", times())
    write("memorial.jsonl", memorial())
