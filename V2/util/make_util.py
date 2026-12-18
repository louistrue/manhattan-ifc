"""Export Manhattan utility assets from the three NYC DEP input snapshots."""
from collections import Counter, defaultdict
from pathlib import Path
import sys

import numpy as np
import shapely as s

sys.path.insert(0, str(Path.cwd()))
import geo
import relief

DEST = Path(__file__).resolve().parent
LIMIT = 24_000
relief.grid[:] = np.load("grade.npy")
STATS = {}


class Layer:
    def __init__(self, stem):
        self.path = DEST / f"{stem}.jsonl"
        self.groups = defaultdict(list)
        self.stats = Counter()

    def add(self, name, color, xy, vertices, triangles):
        tile = tuple(np.floor(np.asarray(xy) / 150).astype(int))
        self.groups[name, color, tile].append((xy, vertices, triangles))

    def write(self):
        pending = self.path.with_suffix(".pending")
        with pending.open("wb") as stream:
            for (name, color, tile), parts in sorted(self.groups.items()):
                anchors, vertices, triangles = [], [], []
                size = 0
                batch = 0

                def flush():
                    nonlocal size, batch
                    if not size:
                        return
                    label = f"{name} | {tile[0]},{tile[1]} / {batch + 1}"
                    geo.write(stream, label, color, np.concatenate(vertices),
                              np.concatenate(triangles), np.mean(anchors, axis=0).tolist())
                    batch += 1
                    anchors.clear()
                    vertices.clear()
                    triangles.clear()
                    size = 0

                for xy, v, t in parts:
                    assert len(v) <= LIMIT
                    if size + len(v) > LIMIT:
                        flush()
                    vertices.append(v)
                    triangles.append(t + size)
                    anchors.append(xy)
                    size += len(v)
                flush()
        pending.replace(self.path)
        STATS[self.path.stem] = dict(self.stats)


BOX_TRIANGLES = np.array([
    (0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
    (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7),
])


def box(x0, x1, y0, y1, z0, z1):
    return np.array([(x, y, z) for z in (z0, z1)
                     for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]), BOX_TRIANGLES


def combine(parts):
    vs, ts = zip(*parts)
    offsets = np.cumsum([0] + [len(v) for v in vs[:-1]])
    return np.concatenate(vs), np.concatenate([t + k for t, k in zip(ts, offsets)])


def profile(rings, sides):
    a = np.arange(sides) * (2 * np.pi / sides)
    v = np.concatenate([np.column_stack((r*np.cos(a), r*np.sin(a), np.full(sides, z)))
                        for r, z in rings])
    t = []
    for k in range(len(rings) - 1):
        for i in range(sides):
            a0, a1 = k*sides+i, k*sides+(i+1) % sides
            b0, b1 = a0+sides, a1+sides
            t.extend([(a0, a1, b1), (a0, b1, b0)])
    top = (len(rings) - 1) * sides
    for i in range(1, sides - 1):
        t.extend([(0, i+1, i), (top, top+i, top+i+1)])
    return v, np.array(t)


def place(layer, name, color, mesh, xyz, angle=0.0):
    v, t = mesh
    c, a = np.cos(angle), np.sin(angle)
    rotation = np.array([(c, a, 0), (-a, c, 0), (0, 0, 1)])
    layer.add(name, color, xyz[:2], v @ rotation + xyz, t)


def load(name):
    data = geo.j.loads((DEST / f"{name}.json").read_bytes())
    rows = [r for r in data if r.get("the_geom", {}).get("type") == "Point"]
    coords = np.asarray([r["the_geom"]["coordinates"][:2] for r in rows])
    return rows, geo.ll(coords)


def near_land(xy):
    return s.intersects_xy(geo.land.buffer(5), *xy.T)


def street_assets():
    water = Layer("waterworks")
    storm = Layer("drainage")
    rows, xy = load("hydrants-mn")
    keep = near_land(xy)
    water.stats["NYC DEP Manhattan hydrant points excluded beyond 5 m from land"] = int((~keep).sum())
    hydrant = profile([(0.17, -0.08), (0.105, 0.18), (0.121, 0.60),
                       (0.125, 0.65), (0.065, 0.74)], 6)
    vertices, triangles = hydrant
    bonnet_faces = np.min(vertices[triangles, 2], axis=1) >= 0.60
    def submesh(faces):
        indices, remapped = np.unique(triangles[faces], return_inverse=True)
        return vertices[indices], remapped.reshape(-1, 3)

    barrel = submesh(~bonnet_faces)
    bonnet = submesh(bonnet_faces)
    outlets = box(-0.19, 0.19, -0.062, 0.062, 0.36, 0.49)
    stem = box(-0.035, 0.035, -0.035, 0.035, 0.72, 0.78)
    pumper = box(-0.065, 0.065, -0.205, -0.075, 0.33, 0.46)
    center = geo.ll(np.array([[-73.9876, 40.7564]]))[0]
    seen = set()
    for i, z in zip(np.flatnonzero(keep), relief.elev(xy[keep])):
        key = rows[i]["unitid"]
        if key in seen:
            continue
        seen.add(key)
        xyz = (*xy[i], z + 0.04)
        angle = np.deg2rad(61)
        place(water, "DEP mapped hydrant | generic black barrel", "#303439", barrel, xyz, angle)
        place(water, "DEP mapped hydrant | generic silver bonnet", "#A9AFB1", bonnet, xyz, angle)
        place(water, "DEP mapped hydrant | generic caps", "#3C4146", outlets, xyz, angle)
        place(water, "DEP mapped hydrant | generic operating nut", "#969EA0", stem, xyz, angle)
        if np.linalg.norm(xy[i] - center) < 200:
            place(water, "DEP mapped hydrant | generic pumper nozzle", "#3C4146", pumper, xyz, angle)
            water.stats["Times Square hydrants with additional pumper detail"] += 1
        water.stats["Mapped fire hydrants"] += 1

    rows, xy = load("basins-full")
    keep = near_land(xy)
    # Muted shallow frame with visible openings and three raised cast-iron bars.
    frame = combine([
        box(-0.46, 0.46, -0.29, -0.224, -0.07, 0.00),
        box(-0.46, 0.46, 0.224, 0.29, -0.07, 0.00),
        box(-0.46, -0.40, -0.224, 0.224, -0.07, 0.00),
        box(0.40, 0.46, -0.224, 0.224, -0.07, 0.00),
    ])
    # The bars use only their top and visible sides. Ends tuck into the frame.
    bar_triangles = BOX_TRIANGLES[[2, 3, 6, 7, 10, 11]]
    bars = combine([(box(x-.022, x+.022, -.23, .23, -.04, -.004)[0], bar_triangles)
                    for x in [-.20, 0., .20]])
    interior = box(-.40, .40, -.23, .23, -.08, -.068)
    interior = (interior[0], BOX_TRIANGLES[2:4])
    seen = set()
    section_candidates = []
    for i, z in zip(np.flatnonzero(keep), relief.elev(xy[keep])):
        key = rows[i]["unitid"]
        if key in seen:
            continue
        seen.add(key)
        # Display lift preserves visibility against the separately triangulated roads.
        xyz = (*xy[i], z + 0.075)
        angle = np.deg2rad(61)
        place(storm, "DEP mapped catch basin | generic cast iron frame", "#565B60", frame, xyz, angle)
        place(storm, "DEP mapped catch basin | generic grate bars", "#73787B", bars, xyz, angle)
        place(storm, "DEP mapped catch basin | grate recess", "#252B2F", interior, xyz, angle)
        storm.stats["Mapped catch basins"] += 1
        section_candidates.append((key, xy[i], z))
    return water, storm, section_candidates


def outfalls(storm, sewer):
    rows, xy = load("outfalls")
    boroughs = [geo.project(f["geometry"]).buffer(0) for f in geo.features("boroughs")]
    manhattan = next(i for i, f in enumerate(geo.features("boroughs"))
                     if f["properties"]["borocode"] == "1")
    points = s.points(xy)
    distances = np.array([s.distance(points, b) for b in boroughs])
    keep = (distances.argmin(axis=0) == manhattan) & (distances[manhattan] <= 50)
    categories = {
        "CSO": (sewer, "DEP mapped combined sewer overflow", "#D18B38", 0.76),
        "MS4": (storm, "DEP mapped MS4 outfall", "#5DAFBD", 0.62),
    }
    # A hexagonal marker makes clear this is an inventory symbol, not a portal.
    for i in np.flatnonzero(keep):
        kind = rows[i].get("outfall_ty")
        if kind not in categories:
            continue
        layer, name, color, r = categories[kind]
        point = xy[i]
        z = max(0.15, relief.elev([point])[0] + 0.15)
        place(layer, f"{name} | {rows[i]['unitid']}", color,
              profile([(r, 0), (r, .22), (.75*r, .36)], 6), (*point, z))
        layer.stats[name] += 1


def pipe_piece(a, b, diameter, depth):
    path = np.array([a, b])
    heights = relief.elev(path) - depth
    direction = b - a
    direction /= np.linalg.norm(direction)
    side = np.array([-direction[1], direction[0]])
    sides = 16
    angles = np.arange(sides) * (2 * np.pi / sides)
    points = []
    for radius in [diameter / 2, diameter / 2 * 0.81]:
        for xy, z in zip(path, heights):
            points.append(np.column_stack((xy + np.cos(angles)[:, None] * side * radius,
                                           z + np.sin(angles) * radius)))
    triangles = []
    for i in range(sides):
        j = (i+1) % sides
        for u, v, reverse in [(0, sides, False), (2*sides, 3*sides, True),
                              (0, 2*sides, True), (sides, 3*sides, False)]:
            quad = [(u+i, u+j, v+j), (u+i, v+j, v+i)]
            triangles.extend([tri[::-1] if reverse else tri for tri in quad])
    return np.concatenate(points), np.asarray(triangles)


def schematic_pipe(layer, label, color, ll, offset, inches, depth):
    path = geo.ll(np.array(ll))
    a, b = path
    vector = b - a
    length = np.linalg.norm(vector)
    direction = vector / length
    a = a + offset * np.array([-direction[1], direction[0]])
    for start in np.arange(1.5, length - 2.5, 12.0):
        p = a + start * direction
        q = a + min(length - 1.5, start + 9.0) * direction
        v, t = pipe_piece(p, q, inches * 0.0254, depth)
        layer.add(f"SCHEMATIC | {label} | {inches} in nominal | Z estimated",
                  color, (p+q)/2, v, t)
        layer.stats["Dashed pipe pieces"] += 1
    layer.stats[label + " corridor metres"] = round(float(length), 1)


def cutaway(candidates):
    sewer = Layer("sewer-cutaway")
    water = Layer("water-cutaway")
    eighth42 = (-73.9897914, 40.7572335)
    seventh42 = (-73.9869489, 40.7560361)
    seventh41 = (-73.9874470, 40.7553730)
    broadway42 = (-73.9864249, 40.7558193)
    broadway41 = (-73.9866712, 40.7550539)
    schematic_pipe(water, "W 42nd St, 8th to 7th Ave trunk water", "#367DAA",
                   [eighth42, seventh42], 1.5, 48, 1.95)
    schematic_pipe(water, "7th Ave, W 42nd to W 41st St trunk water", "#367DAA",
                   [seventh42, seventh41], -2.2, 48, 1.95)
    schematic_pipe(water, "7th Ave, W 42nd to W 41st St distribution water", "#56AFC8",
                   [seventh42, seventh41], 2.1, 12, 1.35)
    schematic_pipe(water, "W 42nd St, 7th Ave to Broadway distribution water", "#56AFC8",
                   [seventh42, broadway42], 2.1, 12, 1.35)
    schematic_pipe(water, "Broadway, W 42nd to W 41st St distribution water", "#56AFC8",
                   [broadway42, broadway41], 0.8, 20, 1.55)
    schematic_pipe(sewer, "7th Ave, W 42nd to W 41st St combined sewer", "#C28B52",
                   [seventh42, seventh41], 0.0, 15, 2.80)

    # Open on one side to show the form of a standard-derived chamber.
    chamber = combine([
        box(-.81, .81, -.735, .735, -1.76, -1.61),
        box(-.81, -.64, -.735, .735, -1.61, -.22),
        box(.64, .81, -.735, .735, -1.61, -.22),
        box(-.64, .64, .565, .735, -1.61, -.22),
        box(-.81, .81, -.735, .735, -.22, -.12),
    ])
    targets = geo.ll(np.array([eighth42, seventh42, seventh41, broadway42]))
    selected = set()
    for target in targets:
        key, p, z = min(candidates, key=lambda row: np.linalg.norm(row[1] - target))
        if key in selected or np.linalg.norm(p - target) > 25:
            continue
        selected.add(key)
        place(sewer, f"SCHEMATIC | example catch basin cutaway at DEP point {key}",
              "#A39C89", chamber, (*p, z), np.deg2rad(61))
        sewer.stats["Illustrative catch basin sections"] += 1
    return sewer, water


def main():
    water, storm, candidates = street_assets()
    sewer = Layer("sewer")
    outfalls(storm, sewer)
    for layer in (water, storm, sewer, *cutaway(candidates)):
        layer.write()
    (DEST / "counts.json").write_bytes(geo.j.dumps(STATS, option=geo.j.OPT_INDENT_2) + b"\n")


if __name__ == "__main__":
    main()
