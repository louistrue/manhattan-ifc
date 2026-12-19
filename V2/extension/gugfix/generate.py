"""Generate the public-interior mesh from the Manhattan project root."""
from collections import defaultdict
from math import atan2, ceil, cos, pi, sin, tau
from pathlib import Path
import sqlite3
import sys

import numpy as np
import orjson
from mapbox_earcut import triangulate_float64
from shapely.geometry import Polygon, box as plan_box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
import os

FT = 0.3048
SHELL_KEY = "blocks-21543"
WHITE = "#eee9dd"
PLASTER = "#f5f2e9"
FASCIA = "#e6dfd2"
SOFFIT = "#ddd6c9"
TERRAZZO = "#c9bba5"
METAL = "#766b56"
GLASS = "#bbd0d7"
BRONZE = "#62574a"
OAK = "#957455"
PITCH = 11 * FT
TURNS = 6
PHASE = 77 * pi / 180
PARTS = defaultdict(lambda: ([], []))


def register():
    if "--published-control" in sys.argv:
        east=np.array([.87926883,-.47632586])
        return np.array([2840.43508333,181.49575]), np.array([east,[-east[1],east[0]]]),32.439678123,32.319678123
    import relief
    uri = (Path(os.getenv("MANHATTAN_DATA", ROOT)) / "V2" / "Manhattan.sqlite").as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as database:
        packet, = database.execute(
            "SELECT packet FROM geometry WHERE key = ?", (SHELL_KEY,)
        ).fetchone()
    layer, key, name, _, points, _ = orjson.loads(packet)
    assert layer == "blocks" and key == SHELL_KEY and "BIN 1046946" in name
    v = np.array(points)
    # Twelve vertices of the upper crown ring determine the survey-shell axis.
    crown = v[np.isclose(v[:, 2], 68.908), :2]
    assert len(crown) == 12
    center = crown.mean(axis=0)
    # Long east parapet edge of the tower, paired by north/south extremity.
    roof = v[np.isclose(v[:, 2], 80.223), :2] - center
    coarse = 29 * pi / 180
    across = roof @ [cos(coarse), -sin(coarse)]
    edge = roof[across > across.max() - 0.4]
    edge = edge[edge[:, 1].argsort()]
    north = edge[-1] - edge[0]
    north /= np.linalg.norm(north)
    east = np.array([north[1], -north[0]])
    basis = np.array([east, north])
    relief.grid[:] = np.load(Path(os.getenv("MANHATTAN_DATA", ROOT)) / "grade.npy")
    walk = center + np.array([-17.8, 16]) @ basis
    street = float(relief.elev(walk[None, :])[0])
    return center, basis, street + 0.12, street


def poly(name, color, pts, faces):
    vertices, triangles = PARTS[name, color]
    base = len(vertices)
    vertices.extend(pts)
    triangles.extend(tuple(base + i for i in face) for face in faces)


def quad(name, color, a, b, c, d):
    poly(name, color, [a, b, c, d], [(0, 1, 2), (0, 2, 3)])


def prism(name, color, footprint, bottom, top):
    # Input footprints are convex and counterclockwise.
    count = len(footprint)
    vertices = [(x, y, z) for z in (bottom, top) for x, y in footprint]
    faces = [(0, i + 1, i) for i in range(1, count - 1)]
    faces += [(count, count + i, count + i + 1) for i in range(1, count - 1)]
    for i in range(count):
        j = (i + 1) % count
        faces += [(i, j, count + j), (i, count + j, count + i)]
    poly(name, color, vertices, faces)


def box(name, color, x1, y1, x2, y2, z1, z2):
    prism(name, color, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)], z1, z2)


def radial(theta, radius, z, center=(0, 0)):
    return center[0] + radius * cos(theta), center[1] + radius * sin(theta), z


def circle(center, radius, count=48):
    return [radial(tau * i / count, radius, 0, center)[:2] for i in range(count)]


def cylinder(name, color, x, y, radius, bottom, top, count=36):
    prism(name, color, circle((x, y), radius, count), bottom, top)


def strip(name, color, rows):
    rows = list(rows)
    width = len(rows[0])
    faces = []
    for i in range(len(rows) - 1):
        for j in range(width - 1):
            a = i * width + j
            faces.extend([(a, a + width, a + width + 1), (a, a + width + 1, a + 1)])
    poly(name, color, [p for row in rows for p in row], faces)


def arc(name, color, center, a, b, profile, count=None):
    count = count or max(3, ceil(abs(b - a) * 26))
    strip(name, color, (
        [radial(a + (b - a) * i / count, r, z, center) for r, z in profile]
        for i in range(count + 1)
    ))


def cap_ring(name, color, center, inner, outer, z, thickness):
    arc(name, color, center, 0, tau,
        [(inner, z - thickness), (outer, z - thickness), (outer, z),
         (inner, z), (inner, z - thickness)])


def bar(name, color, a, b, width, depth=None):
    a, b = np.array(a), np.array(b)
    direction = b - a
    direction /= np.linalg.norm(direction)
    side = np.cross(direction, [0., 0., 1.])
    if np.linalg.norm(side) < 1e-6:
        side = np.array([1., 0., 0.])
    side /= np.linalg.norm(side)
    up = np.cross(side, direction)
    s, t = side * width / 2, up * (depth or width) / 2
    corners = [p + q for p in (a, b) for q in (-s-t, s-t, s+t, -s+t)]
    poly(name, color, corners, [
        (0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
        (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
        (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0),
    ])


def spiral(turn):
    # Constructor's radii are keyed to the first and fifth elevated landings.
    inner = (32 + (1 - turn) * 7 / 4) * FT
    outer = (48 + (turn - 1) * 9 / 4) * FT
    angle = PHASE + tau * turn
    offset = (angle - 111 * pi / 180 + pi) % tau - pi
    half = 29 * pi / 180
    if abs(offset) < half:
        inner -= 2.28 * cos(offset / half * pi / 2) ** 2
    return angle, inner, outer, PITCH * turn


def ramp_point(turn, radius_offset, height=0):
    a, inner, _, z = spiral(turn)
    return radial(a, inner + radius_offset, z + height)


def ramp_gap(level, angle):
    # The monitor branches west of the core. East portals access High Gallery
    # and the tower. The cylindrical elevator has its own opening into each turn.
    if level == 0 and (115 < angle < 146 or 323 < angle < 345):
        return True
    if 32 < angle < 52 and level in (1, 3, 4, 5):
        return True
    return 99 < angle < 118 and level in (1, 2, 3)


def ramp():
    for level in range(TURNS):
        turns = np.linspace(level, level + 1, 361)
        band = f"Grand Ramp {level + 1:02d}"
        sections = [spiral(t) for t in turns]
        # Narrower slab at the parapet thickens toward the exterior beam.
        finish = '#cdbfaa' if level == 1 else '#d3c5b1' if level == 5 else TERRAZZO
        strip(band + ' / terrazzo', finish, (
            [radial(a, ro, z), radial(a, ri, z)] for a, ri, ro, z in sections
        ))
        strip(band + ' / curved concrete soffit', SOFFIT, (
            [radial(a, ri, z), radial(a, ri, z - .19),
             radial(a, ri + (ro - ri) * .65, z - .23),
             radial(a, ro, z - .34), radial(a, ro, z)] for a, ri, ro, z in sections
        ))
        # Atrium face rises from the slab edge. The first rail grows out of the
        # rotunda floor so its end does not obstruct the approach.
        def rail_profile(t, a, ri, z):
            h = .9144 * min(1, t / .035)
            return [radial(a, ri, z - .015), radial(a, ri, z + h - .013),
                    radial(a, ri + .035, z + h), radial(a, ri + .215, z + h),
                    radial(a, ri + .255, z + h - .035), radial(a, ri + .26, z)]

        rail_ranges = [list(zip(turns, sections))]
        if level == 0:
            rail_ranges = [[row for row in rail_ranges[0] if row[1][0] < np.radians(122)],
                           [row for row in rail_ranges[0] if row[1][0] > np.radians(138)]]
        for rail_range in rail_ranges:
            strip(band + ' / plaster parapet', WHITE, (
                list(reversed(rail_profile(t, a, ri, z))) for t, (a, ri, ro, z) in rail_range
            ))
        strip(band + ' / parapet toe joint', FASCIA, (
            [radial(a, ri + .261, z + .055), radial(a, ri + .261, z + .015)]
            for t, (a, ri, ro, z) in zip(turns, sections) if t >= .035
        ))
        for j, (s0, s1) in enumerate(zip(sections, sections[1:])):
            a0, ri0, ro0, z0 = s0
            a1, ri1, ro1, z1 = s1
            angle = ((a0 + a1) / 2) * 180 / pi % 360
            if ramp_gap(level, angle):
                continue
            for name, color, bottom, top, r0, r1 in [
                ('easel walls', PLASTER, 0., 2.8956, 0., .355),
                ('clerestory sill', FASCIA, 2.8956, 2.98, .355, .39),
                ('clerestory glazing', GLASS, 2.98, 3.14, .39, .46),
                ('clerestory edge beam', WHITE, 3.14, PITCH, .46, .562),
            ]:
                quad(band + ' / ' + name, color,
                     radial(a1, ro1 + r0, z1 + bottom), radial(a0, ro0 + r0, z0 + bottom),
                     radial(a0, ro0 + r1, z0 + top), radial(a1, ro1 + r1, z1 + top))
            if j % 5 == 0:
                bar(band + ' / clerestory mullions', BRONZE,
                    radial(a0, ro0 + .385, z0 + 2.97),
                    radial(a0, ro0 + .46, z0 + 3.15), .034)
        for bay in range(12):
            turn = level + (bay + .50) / 12
            a, ri, ro, z = spiral(turn)
            if ramp_gap(level, a * 180 / pi % 360):
                continue
            # Graduated web gets deeper as the ramp widens. Walking space
            # remains clear between the web tips and the plaster parapet.
            tip = ro - min(ro - ri - 2.0, 1.26 + turn * .82)
            half = .1016
            verts = [
                (r * cos(a) - w * sin(a), r * sin(a) + w * cos(a), z + dz)
                for w in (-half, half) for r, dz in
                [(ro - .03, .015), (ro + .43, 3.15), (tip, 3.12), (tip + .56, .015)]
            ]
            poly(band + ' / concrete stiffener webs', WHITE, verts,
                 [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
                  (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
                  (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)])
            next_a = a + .25
            # Thin ceiling track with aimable housings. Detail is generic.
            for radius in (tip + .75, ro - .65):
                bar(band + ' / gallery light tracks', BRONZE,
                    radial(next_a - .085, radius, z + 2.96),
                    radial(next_a + .085, radius, z + 3.04), .031)
                for angle in (next_a - .06, next_a, next_a + .06):
                    x, y, _ = radial(angle, radius, z)
                    cylinder(band + ' / spot housings', WHITE, x, y, .045, z + 2.867, z + 2.983, 8)
        # Terrazzo metal control joints.
        for turn in np.linspace(level + 1/12, level + 11/12, 11):
            a, ri, ro, z = spiral(turn)
            quad(band + ' / terrazzo divider strips', METAL,
                 radial(a + .0004, ri + .27, z + .005), radial(a - .0004, ri + .27, z + .005),
                 radial(a - .0004, ro - .07, z + .005), radial(a + .0004, ro - .07, z + .005))
    a, ri, ro, z = spiral(TURNS)
    arc('Upper landing / terrazzo', TERRAZZO, (0, 0), a, a + .25,
        [(ro, z), (ri, z)])
    arc('Upper landing / parapet return', WHITE, (0, 0), a, a + .25,
        [(ri + .26, z), (ri + .26, z + .9144), (ri, z + .9144), (ri, z - .19)])
    arc('Upper landing / end wall', PLASTER, (0, 0), a + .25, a + .254,
        [(ri + .26, z), (ri + .26, z + 2.48), (10.0, z + 2.48), (10.0, z)])


def skylight():
    radius = 29.6 * FT
    rim = 77 * FT
    apex = 95 * FT
    hub = radius * .051
    radii = np.linspace(hub, radius, 8)
    z = lambda r: rim + (apex - rim) * (1 - (r / radius) ** 1.65)
    ring = [(radius - .12, rim + .025), (radius + .25, rim - .18),
            (radius + .82, rim - .42), (15.9, rim - .60), (19.28, 24.12)]
    arc('Oculus / concrete compression ring and roof soffit', PLASTER, (0, 0), 0, tau, ring)
    rib_phase = (PHASE + tau / 24) % (tau / 12)
    for j in range(24):
        a, b = rib_phase + j * tau / 24, rib_phase + (j + 1) * tau / 24
        for k, (inner, outer) in enumerate(zip(radii, radii[1:])):
            if j % 2 == 0:
                pane = '#fcfcfc' if k % 3 else '#f6f8fa'
            else:
                pane = '#f5f8fa' if k % 3 else '#f9fafb'
            # Tight curvature subdivision without splitting the visible panes.
            strip('Oculus / 168 radial glazing panels', pane, (
                [radial(t, r, z(r) + .044) for r in np.linspace(inner, outer, 4)]
                for t in np.linspace(a, b, 5)
            ))
        samples = np.concatenate([np.linspace(r, s, 4)[:-1] for r, s in zip(radii, radii[1:])] + [[radius]])
        width = .022 if j % 2 else .083
        for r, s in zip(samples, samples[1:]):
            bar('Oculus / radial steel glazing bars' if j % 2 else 'Oculus / twelve primary ribs',
                '#4b4947' if j % 2 else '#625f5d', radial(a, r, z(r) - .08),
                radial(a, s, z(s) - .08), width, width * 1.32)
    for k,r in enumerate(radii):
        # Straight bars meet at the radial stops. The inner rings are finer.
        for i in range(24):
            a=rib_phase+i*tau/24
            b=a+tau/24
            bar('Oculus / polygonal glazing frame','#393938',
                radial(a,r,z(r)-.063),radial(b,r,z(r)-.063),.036 if k else .088,.092)
    for i in range(12):
        a=rib_phase+i*tau/12
        b=a+tau/12
        r=radii[2]
        bar('Oculus / inner structural curb','#373638',
            radial(a,r,z(r)-.205),radial(b,r,z(r)-.205),.125,.285)
    # Crown disk counts as the 169th panel.
    cylinder('Oculus / crown glass', '#fcfcfc', 0, 0, hub - .045,
             z(hub) + .035, apex, 48)


def join(level, angle, name, length, width, max_east=None):
    """Branch off the spiral, matching the floor along the actual curved seam."""
    turn = level + (angle * pi / 180 - PHASE) % tau / tau
    a, _, outer, z = spiral(turn)
    reach = outer + length
    half_angle = width / (2 * outer)
    rows = []
    for b in np.linspace(a - half_angle, a + half_angle, 25):
        _, _, rim, height = spiral(turn + (b - a) / tau)
        end = reach / cos(b - a)
        if max_east is not None:
            end = min(end, max_east / cos(b))
        rows.append([radial(b, end, z), radial(b, rim - .16, height)])
    strip(name + ' / connected terrazzo threshold', TERRAZZO, rows)
    for b in (a - half_angle, a + half_angle):
        _, _, rim, height = spiral(turn + (b - a) / tau)
        p = radial(b, rim, height)
        end = reach / cos(b - a)
        if max_east is not None:
            end = min(end, max_east / cos(b))
        q = radial(b, end, z)
        quad(name + ' / portal reveal', WHITE, p, q,
             (q[0], q[1], q[2] + 2.65), (p[0], p[1], p[2] + 2.65))
    return z


def stairs(name, x1, x2, y1, y2, z, rise, count, reverse=False):
    for i in range(count):
        j = count - i - 1 if reverse else i
        start = y1 + (y2 - y1) * j / count
        end = y1 + (y2 - y1) * (j + 1) / count
        top = z + rise * (i + 1) / count
        box(name + ' / treads and risers', TERRAZZO, x1, start, x2, end, top - .33, top)
        y = end if reverse else start
        box(name + ' / contrasting nosings', METAL, x1, y - .018, x2, y + .018,
            top, top + .012)
    for x in (x1 + .07, x2 - .07):
        start, end = (y2, y1) if reverse else (y1, y2)
        bar(name + ' / handrails', BRONZE, (x, start, z + .97),
            (x, end, z + rise + .97), .042)
        for fraction in (0., .5, 1.):
            y = start + (end - start) * fraction
            height = z + rise * fraction
            bar(name + ' / handrail posts', BRONZE, (x, y, height + .12),
                (x, y, height + .97), .029)


def elevator(name, x, y, floors):
    # Doors occupy a chord facing into the ramp-side landing.
    a, b = -pi / 2 - .43, -pi / 2 + .43
    r = 1.49
    cap = floors[-1] + 2.85
    arc(name + ' / cylindrical concrete surround', WHITE, (x, y), b, a + tau,
        [(r, -.11), (r, cap)])
    p, q = (radial(t, r, 0, (x, y)) for t in (a, b))
    last = -.11
    for z in floors:
        if z > last:
            quad(name + ' / spandrel', WHITE,
                 (p[0], p[1], last), (q[0], q[1], last), (q[0], q[1], z), (p[0], p[1], z))
        quad(name + ' / stainless landing doors', '#8e8981',
             (p[0], p[1], z), (q[0], q[1], z), (q[0], q[1], z + 2.22), (p[0], p[1], z + 2.22))
        for u in (0, .5, 1):
            xx = p[0] + (q[0] - p[0]) * u
            bar(name + ' / jambs and door seam', BRONZE,
                (xx, p[1] - .016, z), (xx, p[1] - .016, z + 2.22), .021 if u == .5 else .045)
        box(name + ' / call stations', BRONZE, q[0] + .055, q[1] - .08, q[0] + .14,
            q[1] - .035, z + .94, z + 1.14)
        last = z + 2.22
    quad(name + ' / head spandrel', WHITE,
         (p[0], p[1], last), (q[0], q[1], last), (q[0], q[1], cap), (p[0], p[1], cap))
    cylinder(name + ' / cap', WHITE, x, y, r, cap - .12, cap)


def rotunda_floor():
    ground = unary_union([
        Polygon(circle((0, 0), 13.96, 144)),
        plan_box(-17.82, 12.05, -4.1, 23.85),
        plan_box(-13.3, 8.35, 4.16, 17.9),
        plan_box(-9.75, 18.8, -2.88, 30.05),
        Polygon(circle((-7.8, 32.92), 7.22, 92)),
    ])
    ground = ground.difference(plan_box(-9.63, 6.65, -5.95, 11.22))
    slab('Rotunda and lobby / continuous ground terrazzo', TERRAZZO, ground, -.28, 0)
    for x in (-9.64, -5.97):
        box('Theater lobby / stair opening cheek wall', WHITE, x, 6.65,
            x + .17, 11.23, -.22, .94)
    box('Theater lobby / stair opening guard', WHITE, -9.64, 6.65, -5.8, 6.82, -.22, .94)
    for x, y, r in [(0, 0, 3.73), (0, 0, 7.28), (0, 0, 10.02),
                    (-6.45, 8.48, 2.18), (-8, 6.15, 1.13), (-8.88, 3.41, .72)]:
        cap_ring('Rotunda / metal circles in terrazzo', METAL, (x, y), r - .012, r + .012, .008, .006)
    # Fountain tucked against the base of the ramp. Clear central court.
    center = (2.5, 8.35)
    arc('Rotunda / circular fountain coping', WHITE, center, 0, tau,
        [(2.23, .005), (2.23, .44), (2.13, .51), (1.93, .51), (1.88, .39), (1.88, .14)])
    cylinder('Rotunda / fountain water', '#778d8a', *center, 1.91, .16, .176, 64)
    arc('Rotunda / oak information desk', OAK, (-10.8, 10.0), -.45, 2.68,
        [(1.93, .02), (1.93, .93), (1.88, 1.015), (1.42, 1.015), (1.42, .12)])
    for x, y in [(-10.47, 3.65), (-11.03, 5.16)]:
        cap_ring('Rotunda / shallow planter curb', WHITE, (x, y), .51, .65, .34, .32)
        cylinder('Rotunda / planter soil', '#716451', x, y, .51, .24, .26, 24)
    elevator('Rotunda elevator', 2.92, 12.7, [i * PITCH for i in range(7)])
    # Folded stair in the core beside the elevator.
    for i in range(6):
        z = i * PITCH
        box('Triangular stair / ramp-side landing', TERRAZZO, 4.42, 11.1, 7.45, 12.55, z - .24, z)
        box('Triangular stair / half landing', TERRAZZO, 4.42, 15.98, 7.45, 17.05,
            z + PITCH / 2 - .24, z + PITCH / 2)
        stairs('Triangular stair / first flight', 4.44, 5.82, 12.55, 15.98, z, PITCH / 2, 10)
        stairs('Triangular stair / return flight', 6.04, 7.42, 12.55, 15.98, z + PITCH / 2, PITCH / 2, 10, True)
    prism('Sixth-floor triangular gallery / floor', '#a38769',
          [(4.42, 11.1), (7.45, 11.1), (9.1, 15.48), (7.45, 17.05), (4.42, 17.05)],
          6 * PITCH - .24, 6 * PITCH)
    for x, y in [(6.1, 12.8), (7.0, 14.5), (6.0, 16.1)]:
        cylinder('Sixth-floor triangular gallery / recessed fixtures', '#fcf0d6',
                 x, y, .11, 6 * PITCH + 2.58, 6 * PITCH + 2.63, 12)
    prism('Sixth-floor triangular gallery / soffit', SOFFIT,
          [(4.42, 11.1), (7.45, 11.1), (9.1, 15.48), (7.45, 17.05), (4.42, 17.05)],
          6 * PITCH + 2.63, 6 * PITCH + 2.78)
    for start, end in [((7.43, 11.11), (9.2, 15.48)), ((9.2, 15.48), (7.5, 17.04))]:
        quad('Triangular stair / angled concrete enclosure', WHITE,
             (*start, -.16), (*end, -.16), (*end, TURNS * PITCH + 2.5),
             (*start, TURNS * PITCH + 2.5))


def portal_wall(name, x1, x2, y, z, height, gap_start, gap_end):
    box(name, PLASTER, x1, y, gap_start, y + .16, z, z + height)
    box(name, PLASTER, gap_end, y, x2, y + .16, z, z + height)
    box(name + ' header', PLASTER, gap_start, y, gap_end, y + .16,
        z + min(height - .15, 2.60), z + height)


def monitor():
    center = (-8.74, 33.94)
    level_heights = [0.] + [join(i, 108, f'Monitor level {i+1} / connector',
                                10.8 - .48 * i, 3.1) for i in (1, 2, 3)]
    labels = ['Museum Store', 'Thannhauser Gallery', 'Café Rebay', 'Monitor upper gallery']
    for i, (z, name) in enumerate(zip(level_heights, labels)):
        top = level_heights[i + 1] - .24 if i < 3 else z + 3.03
        if i:
            floor = Polygon(circle(center, 7.22, 92)).union(plan_box(-9.6, 23.6, -2.95, 30.75))
            floor = floor.difference(plan_box(-7.72, 28.06, -4.7, 32.0))
            slab(name + ' / floor with stair opening', TERRAZZO if i != 1 else '#b09376',
                 floor, z - .24, z)
        box(name + ' / foyer return wall', WHITE, -9.78, 23.68, -9.60, 29.11, z, top)
        box(name + ' / interior return wall', WHITE, -3.0, 24.64, -2.83, 28.03, z, top)
        # Curved west and north façades. Opening on the southeast receives the connector.
        if i == 1:
            arc(name + ' / curved plaster exhibition wall', PLASTER, center, -.16, 4.27,
                [(7.22, z), (7.22, top), (7.02, top), (7.02, z)], 96)
            cap_ring(name + ' / curved floor joint', METAL, center, 6.93, 6.951, z + .006, .005)
            for a in np.linspace(.05, 4., 16):
                p = radial(a, 6.33, top - .12, center)
                q = radial(a + .13, 6.33, top - .12, center)
                bar(name + ' / ceiling tracks', BRONZE, p, q, .028)
        elif i > 1:
            arc(name + ' / low curved plinth', WHITE, center, -.16, 4.27,
                [(7.22, z), (7.22, z + .29), (7.08, z + .29), (7.08, z)])
            arc(name + ' / faceted ribbon glazing', GLASS, center, -.16, 4.27,
                [(7.15, top - .16), (7.15, z + .29)], 24)
            arc(name + ' / window head', WHITE, center, -.16, 4.27,
                [(7.11, top - .16), (7.11, top), (7.22, top)], 24)
            for a in np.linspace(-.16, 4.27, 25):
                bar(name + ' / window mullions', BRONZE, radial(a, 7.13, z + .28, center),
                    radial(a, 7.13, top - .14, center), .05)
        if i == 1:
            # Chordal display partitions and the central lozenge stair enclosure.
            for x, y in [(-10.8, 31.8), (-10.8, 34.5), (-5.25, 34.6), (-5.25, 31.7)]:
                prism(name + ' / lozenge piers', WHITE,
                      [(x, y - .43), (x + .24, y), (x, y + .43), (x - .24, y)], z, top)
            box(name + ' / display partition', PLASTER, -6.4, 36.3, -3.0, 36.48, z, top)
            box(name + ' / oak bench', OAK, -11.4, 32.7, -10.1, 33.16, z + .39, z + .48)
        if i == 2:
            box(name + ' / café service counter', OAK, -8.85, 27.4, -4.52, 28.19, z, z + .98)
            for x, y in [(-11.4, 31.4), (-11.9, 34.1), (-10.3, 36.55), (-8.0, 37.55), (-5.65, 37.0)]:
                cylinder(name + ' / café table top', OAK, x, y, .39, z + .71, z + .765, 20)
                cylinder(name + ' / café table pedestal', BRONZE, x, y, .041, z, z + .71, 10)
        if i == 0:
            for x, y in [(-10., 32), (-7.2, 34.5), (-5.5, 31.1), (-9.7, 36.4)]:
                box(name + ' / freestanding oak display', OAK, x - .56, y - .32,
                    x + .56, y + .32, z, z + .78)
        if i < 3:
            stairs('Monitor / public stair', -7.67, -6.34, 28.04, 30.98,
                   z, (level_heights[i + 1] - z) / 2, 10)
            stairs('Monitor / public stair return', -6.07, -4.76, 28.04, 30.98,
                   (z + level_heights[i + 1]) / 2, (level_heights[i + 1] - z) / 2, 10, True)
            box('Monitor / stair half-landing', TERRAZZO, -7.69, 30.98, -4.72, 31.99,
                (z + level_heights[i + 1]) / 2 - .22, (z + level_heights[i + 1]) / 2)
    cylinder('Monitor / upper ceiling', SOFFIT, *center, 7.21, top, top + .20, 96)


def lobby_and_galleries():
    for x, y, r in [(-14.56, 16.38, 1.25), (-14.56, 16.38, 2.06), (-11.6, 19.72, 1.45)]:
        cap_ring('Fifth Avenue lobby / metal floor circles', METAL, (x, y), r - .012, r + .012, .008, .006)
    box('Fifth Avenue lobby / compression soffit', SOFFIT, -17.8, 12.08, -4.1, 23.85, 2.72, 3.02)
    for y in [12.12, 13.7, 15.1, 16.5, 17.9, 19.3, 20.95, 22.35, 23.8]:
        box('Fifth Avenue lobby / bronze storefront mullions', BRONZE,
            -14.57, y - .034, -14.47, y + .034, .01, 2.72)
    for a, b in [(12.16, 13.67), (13.74, 15.07), (19.36, 20.91), (20.99, 22.31), (22.39, 23.76)]:
        quad('Fifth Avenue lobby / sidelights', GLASS,
             (-14.53, a, .12), (-14.53, b, .12), (-14.53, b, 2.64), (-14.53, a, 2.64))
    for i in range(5):
        x = -16.6 + i * 2.3
        for y in (14.1, 21.7):
            prism('Fifth Avenue lobby / triangular recessed luminaires', '#fff5d7',
                  [(x - .24, y - .11), (x + .24, y - .11), (x, y + .22)], 2.696, 2.72)
    for x, y in [(-10.76, 14.18), (-6.14, 18.16), (-12.28, 22.22)]:
        cylinder('Fifth Avenue lobby / concrete piers', WHITE, x, y, .31, 0, 2.76)
    z = join(0, 334, 'High Gallery entry', 4.4, 3.4)
    gallery('High Gallery', 13.8, -15.35, 19.55, -4.30, z, 6.45, west_portal=(-10.0, -6.05))
    heights = [join(i, 42, f'Tower level {label} / link', 2.55, 3.0, max_east=15.23)
               for i, label in [(1, 2), (3, 4), (4, 5), (5, 7)]]
    for i, (label, z) in enumerate(zip((2, 4, 5, 7), heights)):
        x1, x2, y1, y2 = 4.85, 14.95, 16.1, 41.48
        height = heights[i + 1] - z - .26 if i < 3 else 5.65
        gallery(f'Tower Gallery {label}', x1, y1, x2, y2, z, height,
                south_portal=(7.61, 14.18) if label == 7 else (10.91, 14.18),
                roof_access=label == 7)
        # Offset baffle preserves a route on each side while defining a second room.
        if label != 7:
            box(f'Tower Gallery {label} / partition', PLASTER, 7.72, 26.72, 12.49, 26.9, z, z + height)
        box(f'Tower Gallery {label} / link landing', TERRAZZO, 10.6, 11.77, 15.72,
            16.27, z - .23, z)
    elevator('Tower public elevator', 5.90, 38.65, heights)


def slab(name, color, shape, bottom, top):
    if shape.geom_type == "MultiPolygon":
        for piece in shape.geoms:
            slab(name, color, piece, bottom, top)
        return
    rings = [np.array(r.coords[:-1]) for r in [shape.exterior, *shape.interiors]]
    pts = np.concatenate(rings)
    indices = triangulate_float64(pts, np.cumsum([len(r) for r in rings], dtype=np.uint32))
    tri = indices.reshape(-1, 3).tolist()
    poly(name, color, [(x, y, top) for x, y in pts], tri)
    poly(name, color, [(x, y, bottom) for x, y in pts], [face[::-1] for face in tri])
    for ring in rings:
        for a, b in zip(ring, np.roll(ring, -1, axis=0)):
            quad(name, color, (*a, bottom), (*b, bottom), (*b, top), (*a, top))


def gallery(name, x1, y1, x2, y2, z, height, south_portal=None, west_portal=None, roof_access=False):
    box(name + ' / gallery floor', '#ac9478', x1, y1, x2, y2, z - .23, z)
    ceiling = plan_box(x1, y1, x2, y2)
    if roof_access:
        ceiling = ceiling.difference(plan_box(5.12, y1, 9.84, 39.5))
    slab(name + ' / ceiling', SOFFIT, ceiling, z + height, z + height + .15)
    if south_portal:
        if roof_access:
            box(name + ' / south portal side walls', PLASTER, x1, y1, 7.61, y1 + .16, z, z + height)
            box(name + ' / south portal side walls', PLASTER, 14.18, y1, x2, y1 + .16, z, z + height)
            box(name + ' / bridge portal head', PLASTER, 9.65, y1, 14.18, y1 + .16, z + 2.6, z + height)
        else:
            portal_wall(name + ' / south portal', x1, x2, y1, z, height, *south_portal)
    else:
        box(name + ' / south wall', WHITE, x1, y1, x2, y1 + .16, z, z + height)
    if west_portal:
        a, b = west_portal
        box(name + ' / west portal jambs', WHITE, x1, y1, x1 + .16, a, z, z + height)
        box(name + ' / west portal jambs', WHITE, x1, b, x1 + .16, y2, z, z + height)
        box(name + ' / west portal header', WHITE, x1, a, x1 + .16, b, z + 2.65, z + height)
    else:
        box(name + ' / west wall', WHITE, x1, y1, x1 + .16, y2, z, z + height)
    box(name + ' / north wall', WHITE, x1, y2 - .16, x2, y2, z, z + height)
    box(name + ' / east wall', WHITE, x2 - .16, y1, x2, y2, z, z + height)
    for x in (x1 + (x2-x1)*.25, x1 + (x2-x1)*.75):
        if roof_access and x < 9.84:
            continue
        for y in np.arange(y1 + 1.7, y2 - .55, 2.08):
            box(name + ' / recessed light', '#fcf4db', x - .18, y - .56,
                x + .18, y + .56, z + height - .048, z + height)
    x = (x1 + x2) / 2
    y = y1 + (y2 - y1) * .36
    box(name + ' / bench seat', OAK, x - 1.14, y - .26, x + 1.14, y + .26, z + .39, z + .48)
    for leg in (-.92, .92):
        box(name + ' / bench supports', BRONZE, x + leg - .034,
            y - .19, x + leg + .034, y + .19, z, z + .40)


def theater():
    c = (0., -6.8)
    room = Polygon(circle(c, 10.23, 100)).intersection(plan_box(-10.3, -14.4, 10.3, 1.4))
    slab('Peter B. Lewis Theater / base', '#61554d', room, -5.76, -5.51)
    box('Peter B. Lewis Theater / stage', '#655449', -6.4, -13.38, 6.4, -10.45, -5.51, -4.98)
    box('Peter B. Lewis Theater / screen surround', '#48413c', -5.10, -13.48, 5.10, -13.34,
        -4.98, -1.45)
    box('Peter B. Lewis Theater / screen', '#d7cdbb', -4.65, -13.335, 4.65, -13.31,
        -4.42, -1.88)
    for row in range(10):
        y = -9.82 + row * 1.041
        z = -5.49 + row * .175
        extent = min(9.13, 7.25 + row * .29)
        for x in np.arange(-extent, extent, .565):
            if abs(x) < .76 or abs(x) > extent - .23:
                continue
            yy = y - .011 * x*x
            box('Peter B. Lewis Theater / seat shell', '#776051',
                x - .237, yy - .222, x + .237, yy + .22, z + .405, z + .50)
            box('Peter B. Lewis Theater / seat back', '#82695a',
                x - .239, yy + .155, x + .239, yy + .245, z + .49, z + .865)
            box('Peter B. Lewis Theater / seat pedestal', '#433b35',
                x - .072, yy - .045, x + .072, yy + .046, z, z + .41)
        box('Peter B. Lewis Theater / raked floor terraces', '#655b55',
            -extent, y - 1.03, extent, y + .57, -5.52, z)
    arc('Peter B. Lewis Theater / plaster perimeter cove', '#c9baa6', c, -.77, 3.91,
        [(10.23, -5.5), (10.23, -1.86), (9.93, -1.33), (9.42, -.92), (8.8, -.77)])
    arc('Peter B. Lewis Theater / balcony front', '#b4a391', c, .43, 2.7,
        [(8.05, -2.15), (8.05, -1.15), (8.25, -1.15), (8.25, -2.15)])
    arc('Peter B. Lewis Theater / balcony slab', '#7b6c5c', c, .43, 2.7,
        [(10.23, -2.06), (8.17, -2.06)])
    stairs('Theater / public lobby stairs', -9.44, -7.88, 7.82, 11.21, -3.91, 1.98, 11, True)
    stairs('Theater / second public flight', -7.68, -6.06, 7.82, 11.21, -1.93, 1.93, 11)
    box('Theater / intermediate landing', TERRAZZO, -9.44, 6.83, -6.06, 7.83, -2.16, -1.93)
    box('Theater / lower approach', TERRAZZO, -9.44, -.6, -7.88, 11.23, -4.14, -3.91)
    box('Theater / lower approach lining', PLASTER, -9.60, .15, -9.43, 11.23, -4.13, -.28)
    box('Theater / lower approach lining', PLASTER, -7.88, .15, -7.72, 7.82, -4.13, -.28)
    for a in np.linspace(.48, 2.62, 11):
        x, y, _ = radial(a, 8.96, 0, c)
        cylinder('Peter B. Lewis Theater / cove lights', '#f9e6b7', x, y, .11, -.887, -.83)


def pack(points, triangles):
    """Split parts by the vertex cap, retaining original winding and names."""
    vertices, faces, remap = [], [], {}
    for face in triangles:
        if len(vertices) + sum(i not in remap for i in face) > 24000:
            yield vertices, faces
            vertices, faces, remap = [], [], {}
        triangle = []
        for i in face:
            if i not in remap:
                remap[i] = len(vertices)
                vertices.append(points[i])
            triangle.append(remap[i])
        faces.append(triangle)
    if faces:
        yield vertices, faces


def main():
    center, basis, grade, street = register()
    ramp()
    skylight()
    from tracery import lantern, finish
    lantern(sys.modules[__name__])
    rotunda_floor()
    monitor()
    lobby_and_galleries()
    theater()
    from exterior import build
    build(sys.modules[__name__])
    finish(sys.modules[__name__])
    counts = {'records': 0, 'vertices': 0, 'triangles': 0, 'quantized_degenerate_faces_removed': 0}
    all_min = np.full(3, np.inf)
    all_max = np.full(3, -np.inf)
    output = HERE / 'gugfix.jsonl'
    temporary = output.with_suffix('.jsonl.tmp')
    with temporary.open('wb') as f:
        for (name, color), (vertices, triangles) in PARTS.items():
            coords = np.array(vertices, dtype=np.float64)
            coords[:, :2] = coords[:, :2] @ basis + center
            coords[:, 2] += grade
            coords = np.round(coords, 4)
            faces = np.array(triangles, dtype=np.int32)
            corners = coords[faces]
            area = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
            valid = (np.abs(area) > 1e-10).any(axis=1)
            counts['quantized_degenerate_faces_removed'] += int((~valid).sum())
            for piece, (points, indices) in enumerate(pack(coords.tolist(), faces[valid].tolist()), 1):
                label = f'Guggenheim | {name}' + (f' ({piece})' if piece > 1 else '')
                f.write(orjson.dumps([label, color, points, indices]) + b'\n')
                counts['records'] += 1
                counts['vertices'] += len(points)
                counts['triangles'] += len(indices)
                all_min = np.minimum(all_min, np.min(points, axis=0))
                all_max = np.maximum(all_max, np.max(points, axis=0))
    assert 0 < counts['triangles'] <= 470000
    temporary.replace(output)
    print(counts)
    print('bounds', all_min, all_max)
    print('center', center, 'east/north', basis, 'Z0', grade, 'sampled grade', street)
    print('north heading', np.degrees(atan2(basis[1, 0], basis[1, 1])))
    print('ramp line length @ 2.95 m from inside edge',
          sum(np.linalg.norm(np.subtract(ramp_point(a, 2.95), ramp_point(b, 2.95)))
              for a, b in zip(np.linspace(0, 6, 2161)[:-1], np.linspace(0, 6, 2161)[1:])))
    def world(point):
        x, y = np.array(point[:2]) @ basis + center
        return [round(float(v), 3) for v in (x, y, point[2] + grade)]

    cameras = [
        ('Fifth Avenue threshold', (-16.22, 16.58, 1.62), (-6.8, 10., 1.42)),
        ('Rotunda floor', (-4.7, 3.1, 1.66), (1.1, 1., 13.4)),
        ('Rotunda floor looking straight up', (0, 0, 1.65), (0, 0, 28.95)),
        ('Middle ramp', ramp_point(2.55, 1.13, 1.62), (1.1, 3.6, 13.9)),
        ('Upper ramp looking across', ramp_point(5.48, .70, 1.64), (1.4, 3.5, 14.5)),
        ('Thannhauser', (-12.12, 34.58, 5.22), (-6.1, 34., 5.05)),
        ('Tower Gallery 4', (12.9, 20.1, 15.02), (10., 35., 15.0)),
        ('Theater', (0, -.25, -2.29), (0, -13.35, -3.15)),
    ]
    cameras = [
        ('Roof and tower junction', (63, -4, 69), (3, 12, 23), 61),
        ('East elevation and annex junction', (73, -7, 43), (3, 12, 23), 58),
        ('Fifth Avenue and East 89th Street', (-44.43, 60.63, 1.65), (-15.42, 33.09, 1.65), 82.42),
        ('Rotunda court', (-7.6, -3.7, 5.2), (-2.6, -1.7, 18.7), 56),
        ('Middle ramp toward the core', ramp_point(2.55, 1.13, 1.62), (1.1, 3.6, 13.9), 95),
        ('Fifth Avenue threshold', (-13.05, 16.58, 1.62), (-7.1, 8.4, 1.45), 95),
    ]
    (HERE / 'cameras.json').write_bytes(orjson.dumps(
        [[name, world(eye), world(look), fov] for name, eye, look, fov in cameras],
        option=orjson.OPT_INDENT_2
    ) + b'\n')


if __name__ == '__main__':
    main()
