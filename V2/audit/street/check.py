"""Check mesh contracts and selected spatial contacts on written JSONL."""
import numpy as np
from shapely.geometry import Point, Polygon

import json

from build import OUT, polygon, read_layer, validate


def load(name):
    rows = [json.loads(line) for line in (OUT / name).read_text().splitlines()]
    validate(rows)
    return rows


def plan(r):
    v = np.array(r[2])
    return Polygon(v[:len(v)//2, :2])


h = load("haughwout.jsonl")
assert len(h) == 9 and len(read_layer("haughwout")) == 70
h_shell = polygon(np.array(h[0][2]), list(range(11)))
for r in h[1:6]:
    assert h_shell.contains(plan(r))
for r in h[6:]:
    band = plan(r)
    assert band.intersection(h_shell).area > 0.2
    assert band.difference(h_shell).area > 0.2
arcade = read_layer("haughwout")
trim = [np.array(row[2]) for row in arcade if row[1] == "#efe4cb"]
for r in h[6:]:
    band = plan(r)
    # Existing belt backing edges at both limits of the 13.032–13.152 m trim.
    count = sum(band.buffer(0.1).covers(Point(x, y))
                for v in trim for x, y, z in v if z in (13.032, 13.152))
    assert count >= 4, (r[0], count)

t = load("times-replace.jsonl")
assert len(t) == 130
tv = np.array(t[0][2])
ground = polygon(tv, list(range(9)))
upper = polygon(tv, [1, 2, 3, 4, 5])
for r in t[1:27]:
    z = np.max(np.array(r[2])[:, 2])
    assert (ground if z < 84.477 else upper).contains(plan(r))
for frame, display in zip(t[27:95:2], t[28:95:2]):
    frame_plan, display_plan = plan(frame), plan(display)
    assert frame_plan.intersection(ground).area > 0.25
    assert frame_plan.intersection(display_plan).area > 0.12
    assert frame_plan.difference(ground).area > 1
    assert min(p[2] for p in display[2]) > min(p[2] for p in frame[2])
    assert max(p[2] for p in display[2]) < max(p[2] for p in frame[2])
    assert max(p[2] for p in frame[2]) < 84.477
collar, mast, ball = t[95:98]
assert upper.contains(plan(collar)) and plan(collar).contains(plan(mast))
assert min(p[2] for p in mast[2]) < 118.398 < max(p[2] for p in mast[2])
assert min(p[2] for p in ball[2]) < max(p[2] for p in mast[2])
for r in t[-3:-1]:
    assert len(r[2]) == 28*8
    for i, step in enumerate(t[99:127]):
        vv = np.array(r[2][i*8:i*8+8])
        assert plan(step).covers(Polygon(vv[:4, :2]))
        tread = np.asarray(step[2])[4:]
        origin = tread[0, :2]
        grade = np.linalg.lstsq(np.c_[tread[:, :2]-origin, np.ones(4)],
                                tread[:, 2], rcond=None)[0]
        dz = vv[:, 2] - np.c_[vv[:, :2]-origin, np.ones(8)] @ grade
        assert np.allclose(dz[:4], -0.030, atol=0.001)
        assert dz[4:].min() > 0.999

plaza_v = np.array(t[98][2])
plaza_f = np.array(t[98][3])
plaza_top = plaza_v[plaza_f[(plaza_f >= len(plaza_v)//2).all(axis=1)]]
tri_polys = [Polygon(tri[:, :2]).buffer(0.00001) for tri in plaza_top]
for step in t[99:127]:
    for pt in np.array(step[2])[:4]:
        triangle = next(tri for poly, tri in zip(tri_polys, plaza_top)
                        if poly.covers(Point(pt[:2])))
        z = np.linalg.solve(np.c_[triangle[:, :2]-pt[:2], np.ones(3)], triangle[:, 2])[2]
        assert 0 < z - pt[2] < 0.07

m = load("memorial.jsonl")
assert len(m) == 12
for parapet, basin, cascade, lining, bottom, falls in (m[:6], m[6:]):
    assert parapet[0].startswith(("Memorial North Pool", "Memorial South Pool"))
    bv, cv, lv, fv = map(lambda r: np.array(r[2]), (basin, cascade, bottom, falls))
    center = Point(lv[:, :2].mean(0))
    # No top face of the water annulus bridges the opening.
    for face in bv[basin[3]]:
        if np.all(face[:, 2] == -5.94):
            assert not Polygon(face[:, :2]).covers(center)
    assert np.isclose(cv[:, 2].max()-bv[:, 2].max(), 9.144)
    assert np.isclose(bv[:, 2].max()-lv[:, 2].max(), 6.096)
    assert np.isclose(fv[:, 2].max(), cv[:, 2].max())
    assert fv[:, 2].min() < bv[:, 2].max()
    assert len(falls[3]) == 640
    tri = fv[falls[3]]
    normals = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    toward_basin = lv[:, :2].mean(0) - tri[:, 0, :2]
    assert (np.einsum("ij,ij->i", normals[:, :2], toward_basin) > 0).all()
print("PASS: serialization, face geometry, shell and fixture contacts, and both pool openings")
