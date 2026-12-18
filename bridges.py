#!/usr/bin/env python3
"""Generate georeferenced visual meshes for five Manhattan crossings."""
from collections import defaultdict
from dataclasses import dataclass
import json
import math
from pathlib import Path

import mapbox_earcut
import numpy as np

OUTPUT = Path(__file__).with_name("bridges.jsonl")
ORIGIN = (585000, 4515000)
WATER = -3.0
FOOT = 0.3048
LIMIT = 30_000

ROAD = "#363A3D"
WHITE = "#D4D4CB"
YELLOW = "#D4AD58"
CONCRETE = "#A5A39B"
RAIL = "#555251"
TRACK = "#494648"
STEEL_BLUE = "#637D8A"
STEEL_GRAY = "#86898A"
STEEL_TAN = "#9D896B"
STONE = "#A8A29A"
TRIM = "#C0B8A9"


def feet(value):
    return value * FOOT


def samples(start, end, pitch):
    return np.linspace(start, end, max(1, math.ceil((end - start) / pitch)) + 1)


def profile(knots, s):
    return float(np.interp(s, *zip(*knots)))


def orthophoto_pixel(upper_left, pixel):
    """Reference exports had square pixels measuring 10/7 metres in the CRS."""
    return np.array((upper_left[0] + pixel[0] / 0.7, upper_left[1] - pixel[1] / 0.7))


@dataclass(frozen=True)
class Alignment:
    name: str
    upper_left: tuple
    left_pixel: tuple
    right_pixel: tuple
    span: float

    def frame(self):
        left = orthophoto_pixel(self.upper_left, self.left_pixel)
        right = orthophoto_pixel(self.upper_left, self.right_pixel)
        direction = (right - left) / np.linalg.norm(right - left)
        midpoint = (right + left) / 2
        return midpoint - direction * self.span / 2 - ORIGIN, direction


class Meshes:
    def __init__(self, alignment):
        self.name = alignment.name
        self.origin, self.axis = alignment.frame()
        self.cross = np.array((-self.axis[1], self.axis[0]))
        self.batches = defaultdict(list)

    def add(self, group, color, vertices, triangles):
        vertices = np.asarray(vertices, dtype=float)
        station = vertices[:, 0].mean()
        zone = math.floor(station / 240)
        xy = self.origin + vertices[:, :1] * self.axis + vertices[:, 1:2] * self.cross
        coordinates = np.round(np.column_stack((xy, vertices[:, 2])), 4).tolist()
        chunks = self.batches[group, color, zone]
        if not chunks or len(chunks[-1][0]) + len(vertices) > LIMIT:
            chunks.append(([], []))
        points, faces = chunks[-1]
        offset = len(points)
        points.extend(coordinates)
        faces.extend([int(index) + offset for index in face] for face in triangles)

    def sweep(self, group, color, rings):
        """Join equally sized CCW section rings and close both ends."""
        count = len(rings[0])
        triangles = []
        for station in range(len(rings) - 1):
            for side in range(count):
                a = station * count + side
                b = station * count + (side + 1) % count
                triangles.extend(((a, b, b + count), (a, b + count, a + count)))
        end = (len(rings) - 1) * count
        for i in range(1, count - 1):
            triangles.extend(((0, i + 1, i), (end, end + i, end + i + 1)))
        self.add(group, color, np.concatenate(rings), triangles)

    def prism(self, group, color, outline, start, end, transverse=False):
        """Extrude a potentially concave outline along local x or local y."""
        outline = np.asarray(outline, dtype=float)
        u, v = outline.T
        if np.dot(u, np.roll(v, -1)) - np.dot(v, np.roll(u, -1)) < 0:
            outline = outline[::-1].copy()
        cap = mapbox_earcut.triangulate_float64(
            outline, np.array([len(outline)], dtype=np.uint32)
        ).reshape(-1, 3)
        u, v = outline.T
        layers = []
        for station in (start, end):
            fixed = np.full(len(outline), station)
            layers.append(np.column_stack((v, fixed, u) if transverse else (fixed, u, v)))
        count = len(outline)
        triangles = [tuple(face[::-1]) for face in cap]
        triangles.extend(tuple(face + count) for face in cap)
        for a in range(count):
            b = (a + 1) % count
            triangles.extend(((a, b, b + count), (a, b + count, a + count)))
        self.add(group, color, np.concatenate(layers), triangles)

    def strip(self, group, color, stations, y, width, elevation, depth):
        for i in range(0, len(stations) - 1, 16):
            rings = []
            for s in stations[i:i + 17]:
                center = y(s) if callable(y) else y
                half = (width(s) if callable(width) else width) / 2
                z = elevation(s)
                rings.append([
                    (s, center - half, z - depth), (s, center + half, z - depth),
                    (s, center + half, z), (s, center - half, z),
                ])
            self.sweep(group, color, rings)

    def box(self, group, color, s, y, bottom, length, width, height):
        self.strip(group, color, [s - length / 2, s + length / 2], y, width,
                   lambda _: bottom + height, height)

    def beam(self, group, color, a, b, width, depth=None):
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        axis = b - a
        axis /= np.linalg.norm(axis)
        vertical = np.array((0., 0., 1.))
        cross = np.cross(vertical, axis)
        if np.linalg.norm(cross) < 0.05:
            cross = np.array((1., 0., 0.))
        cross /= np.linalg.norm(cross)
        up = np.cross(axis, cross)
        cross *= width / 2
        up *= (depth if depth is not None else width) / 2
        offsets = np.array([-cross - up, cross - up, cross + up, -cross + up])
        self.sweep(group, color, [a + offsets, b + offsets])

    def tube(self, group, color, points, radius, sides=8):
        points = np.asarray(points, dtype=float)
        tangents = np.empty_like(points)
        tangents[0] = points[1] - points[0]
        tangents[-1] = points[-1] - points[-2]
        tangents[1:-1] = points[2:] - points[:-2]
        tangents /= np.linalg.norm(tangents, axis=1)[:, None]
        reference = np.array((0., 1., 0.))
        if np.max(np.abs(tangents @ reference)) > 0.95:
            reference = np.array((1., 0., 0.))
        cross = np.cross(reference, tangents)
        cross /= np.linalg.norm(cross, axis=1)[:, None]
        up = np.cross(tangents, cross)
        angles = np.arange(sides) * math.tau / sides
        rings = points[:, None, :] + radius * (
            cross[:, None, :] * np.cos(angles)[None, :, None]
            + up[:, None, :] * np.sin(angles)[None, :, None]
        )
        for i in range(0, len(rings) - 1, 20):
            self.sweep(group, color, rings[i:i + 21])

    def records(self):
        for (group, color, zone), chunks in sorted(self.batches.items()):
            for i, (vertices, triangles) in enumerate(chunks, 1):
                yield [f"{self.name} | {group} | {zone:+03d}.{i} {color}", color, vertices, triangles]


def roadway(mesh, limits, elevation, width, lane_centers=(), y=0, depth=0.7):
    start, end = limits
    stations = samples(start, end, 8)
    mesh.strip("Road decks", ROAD, stations, y, width, elevation, depth)
    for edge in (-1, 1):
        edge_y = y + edge * (width / 2 - 0.22)
        mesh.strip("Edge barriers", CONCRETE, stations, edge_y, 0.32,
                   lambda s: elevation(s) + 0.67, 0.76)
    for lane_y in lane_centers:
        for s in np.arange(start + 2, end - 3, 11.5):
            mesh.strip("Lane markings", WHITE, [s, s + 3], y + lane_y, 0.14,
                       lambda x: elevation(x) + 0.023, 0.025)


def walkway(mesh, limits, elevation, width, y, color, rail_color):
    start, end = limits
    stations = samples(start, end, 8)
    mesh.strip("Walkways", color, stations, y, width, elevation, 0.36)
    for side in (-1, 1):
        edge = y + side * (width / 2 - 0.10)
        for height in (0.45, 1.19):
            mesh.strip("Pedestrian railings", rail_color, stations, edge, 0.08,
                       lambda s: elevation(s) + height, 0.08)
        for s in samples(start, end, 3.2):
            mesh.box("Pedestrian railings", rail_color, s, edge, elevation(s),
                     0.083, 0.083, 1.19)


def tracks(mesh, limits, elevation, centers):
    start, end = limits
    stations = samples(start, end, 8)
    for center in centers:
        mesh.strip("Track deck", TRACK, stations, center, 2.75, elevation, 0.55)
        for side in (-1, 1):
            y = center + side * 1.435 / 2
            mesh.strip("Running rails", RAIL, stations, y, 0.092,
                       lambda s: elevation(s) + 0.2, 0.14)
        for s in np.arange(start + 0.5, end, 1.2):
            mesh.box("Sleepers", "#67605A", s, center, elevation(s), 0.23, 2.3, 0.085)


def lamps(mesh, limits, elevation, y, color, step):
    for s in np.arange(limits[0] + step / 2, limits[1], step):
        z = elevation(s)
        side = math.copysign(1, y)
        points = [(s, y, z), (s, y, z + 5.6), (s, y - side * 0.44, z + 6.3),
                  (s, y - side * 1.9, z + 6.3)]
        mesh.tube("Lamp standards", color, points, 0.10, sides=6)
        mesh.box("Lamp heads", "#C2BBA4", s, y - side * 1.9, z + 6.20, 0.33, 0.67, 0.16)


def truss(mesh, start, end, y, bottom, top, panels, color, member,
          *, crossed=False, group="Deck trusses"):
    stations = np.linspace(start, end, panels + 1)
    for height in (bottom, top):
        mesh.strip(group, color, stations, y, member * 1.3,
                   lambda s: height(s) + member * 0.8, member * 1.6)
    for i, s in enumerate(stations):
        low = (s, y, bottom(s))
        high = (s, y, top(s))
        mesh.beam(group, color, low, high, member)
        if i == panels:
            continue
        t = stations[i + 1]
        if crossed or i % 2 == 0:
            mesh.beam(group, color, high, (t, y, bottom(t)), member * 0.75)
        if crossed or i % 2 == 1:
            mesh.beam(group, color, low, (t, y, top(t)), member * 0.75)


def crossframes(mesh, limits, y, elevation, color, count):
    for s in np.linspace(*limits, count):
        z = elevation(s)
        mesh.beam("Floor beams", color, (s, -y, z), (s, y, z), 0.56, 0.82)


def pier(mesh, s, y, deck_bottom, color, width, length, ground=0, pedestal=1.1):
    mesh.box("Pier foundations", CONCRETE, s, y, ground - 1.5,
             length * 1.23, width * 1.19, pedestal + 1.5)
    mesh.box("Piers", color, s, y, ground + pedestal,
             length, width, deck_bottom - ground - pedestal)
    mesh.box("Pier caps", color, s, y, deck_bottom - 0.7,
             length * 1.13, width * 1.15, 0.84)


def viaduct(mesh, limits, width, elevation, masonry=False, step=28):
    for start, end in limits:
        for a, b in zip(samples(start, end, step)[:-1], samples(start, end, step)[1:]):
            s = (a + b) / 2
            z = elevation(s) - 0.62
            if z < 2.8:
                continue
            if masonry and min(elevation(a), elevation(b)) > 5:
                half = (b - a) / 2
                opening = half - min(1.45, half * 0.28)
                spring = max(0.45, z - opening * 0.72 - 2.0)
                arch = [(s - opening * math.cos(t), spring + opening * 0.72 * math.sin(t))
                        for t in np.linspace(0, math.pi, 17)]
                elevation_outline = [(a, 0), (s - opening, 0), *arch,
                                     (s + opening, 0), (b, 0),
                                     (b, elevation(b) - 0.62), (a, elevation(a) - 0.62)]
                # prism's transverse plane has coordinates (z, x).
                mesh.prism("Masonry approach arches", STONE,
                           [(h, x) for x, h in elevation_outline], -width / 2, width / 2,
                           transverse=True)
            else:
                for side in (-1, 1):
                    pier(mesh, s, side * width * 0.29, z - 0.45, CONCRETE, 2.2, 2.15,
                         pedestal=0.4)
                mesh.beam("Approach crossheads", CONCRETE,
                          (s, -width * 0.46, z - 0.4), (s, width * 0.46, z - 0.4), 1.6, 0.95)


def suspension(mesh, span, sides, elevation, color, offsets, saddle, low, anchors,
               diameter, hanger_spacing, *, side_hangers=True, stays=False):
    left, right = sides
    def cable(s):
        if 0 <= s <= span:
            return low + (saddle - low) * (2 * s / span - 1) ** 2
        distance = -s if s < 0 else s - span
        length, anchor = (left, anchors[0]) if s < 0 else (right, anchors[1])
        u = distance / length
        return saddle + (anchor - saddle) * (1.32 * u - 0.32 * u * u)

    for y in offsets:
        for start, end in ((-left, 0), (0, span), (span, span + right)):
            spacing = min(4., hanger_spacing / 2)
            mesh.tube("Main cables", color,
                      [(s, y, cable(s)) for s in samples(start, end, spacing)],
                      diameter / 2, sides=10)
            if not side_hangers and start != 0:
                continue
            count = round((end - start) / hanger_spacing)
            for s in np.linspace(start, end, count + 1)[1:-1]:
                z = elevation(s)
                if cable(s) > z + 0.25:
                    mesh.tube("Vertical suspenders", color, [(s, y, z), (s, y, cable(s))],
                              max(0.045, diameter * 0.105), sides=6)
        for s in (0., span):
            mesh.box("Cable saddles", color, s, y, saddle - 0.48, 2.2, 1.08, 0.8)
            if stays:
                for direction in (-1, 1):
                    for distance in np.linspace(24, 127, 13):
                        end = s + direction * distance
                        mesh.tube("Diagonal stays", color,
                                  [(s, y, saddle - 1.45), (end, y, elevation(end))],
                                  0.052, sides=6)


def arched_wall(mesh, group, s, length, width, base, spring, top, openings,
                 color, trim, gothic=False):
    """Pier wall with open passages and individual voussoirs around the arches."""
    outline = [(-width / 2, base)]
    for y, half in openings:
        rise = min(top - spring - 1.6, half * (2.0 if gothic else 1.0))
        def arch_height(angle):
            if gothic:
                # Two circular arcs centered on the opposite spring points.
                u = abs(math.cos(angle))
                return rise * math.sqrt(max(0, 4 - (1 + u) ** 2)) / math.sqrt(3)
            return rise * math.sin(angle)
        angles = np.linspace(0, math.pi, 25)
        outline.extend([(y - half, base), *[
            (y - half * math.cos(a), spring + arch_height(a)) for a in angles
        ], (y + half, base)])
        for a, b in zip(angles[:-1], angles[1:]):
            key = []
            for angle, inset in ((a, 0), (b, 0), (b, 1.05), (a, 1.05)):
                key.append((y - (half + inset) * math.cos(angle),
                            spring + arch_height(angle) + inset * math.sin(angle)))
            mesh.prism(group + " voussoirs", trim, key, s - length / 2 - 0.23, s + length / 2 + 0.23)
    outline.extend([(width / 2, base), (width / 2, top), (-width / 2, top)])
    mesh.prism(group, color, outline, s - length / 2, s + length / 2)


def brooklyn():
    span = feet(1595.5)
    side = feet(930)
    mesh = Meshes(Alignment("Brooklyn Bridge", (584199.265036, 4507102.073631),
                            (290, 250), (526, 492), span))
    limits = (-810, span + 538)
    deck = lambda s: profile([
        (limits[0], 0.25), (-side, 25.3), (0, 34.0), (span / 2, 40.6),
        (span, 34.0), (span + side, 25.5), (limits[1], 0.25),
    ], s)
    for y in (-7., 7.):
        roadway(mesh, limits, deck, 10.2, (-1.6, 1.6), y)
    promenade = lambda s: deck(s) + min(2.6, max(0., min(s - limits[0], limits[1] - s)) * 0.10)
    walkway(mesh, limits, promenade, 4.6, 0, "#947D61", "#68655E")
    for y in (-12.2, -2.3, 2.3, 12.2):
        truss(mesh, -side, span + side, y, lambda s: deck(s) - 2.45,
              lambda s: deck(s) + 0.28, 116, "#70655E", 0.32, crossed=True)
    crossframes(mesh, (-side, span + side), 12.3, lambda s: deck(s) - 1.4, "#716A61", 114)
    for s in (0, span):
        mesh.box("Granite tower plinths", "#928C81", s, 0, -7., 25.5, 38, 8.3)
        mesh.box("Granite tower plinths", TRIM, s, 0, 1.2, 24.3, 36.5, 1.0)
        arched_wall(mesh, "Gothic granite towers", s, 15.7, 32.7, 2.2, 51.,
                    76.4, [(-7.2, 5.15), (7.2, 5.15)], STONE, TRIM, gothic=True)
        for y in (-14.2, 0, 14.2):
            mesh.box("Granite tower pilasters", STONE, s, y, 2.2, 19.3, 3.25, 33.2)
            mesh.box("Granite tower pilasters", "#B2ABA0", s, y, 35.4, 16.7, 2.7, 40.8)
        for z, length, width, height in ((75.7, 17.2, 34.5, 1.0),
                                           (77.5, 16.6, 33.5, 1.25),
                                           (79.5, 15.6, 32.2, 1.8)):
            mesh.box("Tower cornices", TRIM, s, 0, z, length, width, height)
        mesh.box("Flagstaff pedestal", TRIM, s, 0, 81.3, 1.4, 1.4, 0.7)
        mesh.tube("Flagstaffs", "#D7D5CD", [(s, 0, 82), (s, 0, 86.7)], 0.073)
    for s in (-side, span + side):
        mesh.box("Masonry anchorages", STONE, s, 0, 0, 45, 28, deck(s) - 0.7)
        mesh.box("Anchorage cornices", TRIM, s, 0, deck(s) - 1.45, 46, 29, 1.0)
    viaduct(mesh, ((limits[0], -side - 22.5), (span + side + 22.5, limits[1])),
            24.6, deck, masonry=True, step=17)
    suspension(mesh, span, (side, side), lambda s: deck(s) - 0.55, "#746E64",
               (-11.7, -2.8, 2.8, 11.7), 80.4, 42.8, (25.3, 25.5), 0.40, 6.5,
               stays=True)
    for y in (-11.9, 11.9):
        lamps(mesh, limits, deck, y, "#777168", 37)
    return mesh


def manhattan():
    span, side = feet(1470), feet(725)
    mesh = Meshes(Alignment("Manhattan Bridge", (584682.976708, 4507314.139200),
                            (354, 274), (480, 562), span))
    limits = (-831, span + 580)
    deck = lambda s: profile([
        (limits[0], 0.25), (-side, 30.0), (0., 38.0), (span / 2, 40.3),
        (span, 38.1), (span + side, 29.7), (limits[1], 0.25),
    ], s)
    upper = lambda s: deck(s) + min(6.3, (s - limits[0]) / 13, (limits[1] - s) / 13)
    roadway(mesh, limits, deck, 11.1, (-1.85, 1.85))
    for y in (-12.0, 12.0):
        roadway(mesh, limits, upper, 7.15, (0,), y)
        walkway(mesh, limits, deck, 2.8, math.copysign(16.7, y), CONCRETE, STEEL_BLUE)
        truss(mesh, -side, span + side, math.copysign(14.9, y),
              lambda s: deck(s) - 2.15, lambda s: upper(s) - 0.4, 75, STEEL_BLUE, 0.49)
    tracks(mesh, (-side - 323, span + side + 196), deck, (-11.25, -7.8, 7.8, 11.25))
    crossframes(mesh, (-side, span + side), 16.8, lambda s: deck(s) - 1.55, STEEL_BLUE, 84)
    saddle = feet(321.4) + WATER
    for s in (0, span):
        for side_sign in (-1, 1):
            y = side_sign * 15
            pier(mesh, s, y, 7.2, STONE, 12.4, 17.8, ground=-5.5)
            z_values = [7.0, 28., 46., 73., saddle - 1.4]
            halfwidths = [4.8, 3.75, 2.4, 1.65, 1.5]
            rings = []
            for z, w in zip(z_values, halfwidths):
                # The longitudinal tower frame narrows toward the saddle.
                length = w * 1.28
                rings.append([(s - length, y - w, z), (s + length, y - w, z),
                              (s + length, y + w, z), (s - length, y + w, z)])
            mesh.sweep("Tapered steel tower legs", STEEL_BLUE, rings)
            for z in (8.0, 44.0, saddle - 4.1, saddle - 1.4):
                mesh.box("Tower cornices", "#83949A", s, y, z, 6, 6.7, 0.85)
            mesh.tube("Tower finials", STEEL_BLUE,
                      [(s, y + side_sign * 2.2, saddle - 0.25),
                       (s, y + side_sign * 2.2, saddle + 5.1)], 0.26)
            mesh.tube("Spherical tower finials", "#82939B",
                      [(s, y + side_sign * 2.2, saddle + 4.2),
                       (s, y + side_sign * 2.2, saddle + 5.5)], 0.63)
        # Two faces on each tower carry the arched portal bracing.
        for x in (s - 2.02, s + 2.02):
            arch = [(x, y, 59. + 19. * math.sqrt(max(0., 1 - (y / 14.4) ** 2)))
                    for y in np.linspace(-14.4, 14.4, 17)]
            for a, b in zip(arch[:-1], arch[1:]):
                mesh.beam("Arched steel tower portals", STEEL_BLUE, a, b, 0.95, 1.35)
            for i, point in enumerate(arch[::2]):
                mesh.beam("Arched steel tower portals", STEEL_BLUE, point,
                          (x, min(14.4, point[1] + (1 if i % 2 else -1) * 3.6), 86.),
                          0.53)
            mesh.beam("Arched steel tower portals", STEEL_BLUE, (x, -15, 86.),
                      (x, 15, 86.), 0.9, 1.12)
        mesh.box("Tower crossheads", STEEL_BLUE, s, 0, saddle - 4.1, 6.2, 34.6, 2.7)
        mesh.box("Tower crossheads", STEEL_BLUE, s, 0, 32.7, 5.4, 34, 3.4)
    for s in (-side, span + side):
        top = deck(s) - 0.55
        arched_wall(mesh, "Anchorages", s, 64, 49.0, 0, 6.7, top,
                    [(0, 6.7)], "#A59C8F", TRIM)
        for y in (-18.5, 18.5):
            mesh.box("Anchorage terraces", TRIM, s, y, top - 0.6, 66, 11, 0.9)
            for t in np.linspace(s - 22, s + 22, 8):
                mesh.box("Anchorage parapets", TRIM, t, y + math.copysign(4.7, y), top,
                         0.7, 0.8, 1.2)
            mesh.strip("Anchorage parapets", TRIM, [s - 25, s + 25],
                       y + math.copysign(4.7, y), 0.67, lambda _: top + 1.3, 0.22)
    viaduct(mesh, ((limits[0], -side - 33), (span + side + 33, limits[1])), 35.,
            deck, masonry=True, step=23)
    suspension(mesh, span, (side, side), lambda s: deck(s) - 0.75, "#60717A",
               (-15.9, -14.1, 14.1, 15.9), saddle, 47., (30., 29.7), 0.533, 5.6)
    portal = limits[0] + 9
    arched_wall(mesh, "Bowery triumphal arch", portal, 6.7, 27, 0, 10.5, 22.0,
                [(0, 7.0)], "#C6C2B3", "#D3CFC0")
    mesh.box("Bowery triumphal arch", "#D3CFC0", portal, 0, 20., 8.0, 29, 1.0)
    for side_sign in (-1, 1):
        for i in range(1, 10):
            y = side_sign * (13. + i * 2.8)
            s = portal - (i * 0.49) ** 2 / 2
            mesh.tube("Bowery colonnade", TRIM, [(s, y, 0), (s, y, 5.2)], 0.55, sides=12)
            mesh.box("Bowery colonnade", TRIM, s, y, 5.05, 1.9, 2.85, 0.82)
        lamps(mesh, limits, upper, side_sign * 15.2, STEEL_BLUE, 38)
    return mesh


def lattice_leg(mesh, group, s, y, base, top, lx, ly, count, color, member):
    """Four chords with repeated diagonals on both exposed faces."""
    stations = np.linspace(base, top, count + 1)
    def corners(z):
        taper = 1 - 0.27 * (z - base) / (top - base)
        return [(s + a * lx * taper / 2, y + b * ly * taper / 2, z)
                for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
    for a, b in zip(corners(base), corners(top)):
        mesh.beam(group, color, a, b, member * 1.55)
    for low, high in zip(stations[:-1], stations[1:]):
        lower, upper = corners(low), corners(high)
        for i in range(4):
            j = (i + 1) % 4
            mesh.beam(group, color, lower[i], lower[j], member)
            mesh.beam(group, color, lower[i], upper[j], member * 0.62)
            mesh.beam(group, color, lower[j], upper[i], member * 0.62)
    crown = corners(top)
    for i in range(4):
        mesh.beam(group, color, crown[i], crown[(i + 1) % 4], member)


def williamsburg():
    span, side = feet(1600), feet(596.5)
    mesh = Meshes(Alignment("Williamsburg Bridge", (586242.295678, 4507789.304355),
                            (243, 158), (562, 280), span))
    limits = (-843, span + 897)
    deck = lambda s: profile([
        (limits[0], 0.25), (-side, 31.3), (0, 40.5), (span / 2, 43.1),
        (span, 40.5), (span + side, 30.4), (limits[1], 0.25),
    ], s)
    steel = "#898788"
    for y in (-13.7, -6.6, 6.6, 13.7):
        roadway(mesh, limits, deck, 6.6, (0,), y)
    tracks(mesh, (limits[0] + 102, limits[1] - 84),
           lambda s: deck(s) + min(abs(s - span / 2) / 155, 2.8), (-1.78, 1.78))
    for y in (-16.9, 16.9):
        walkway(mesh, (limits[0] + 46, limits[1] - 58),
                 lambda s: deck(s) + min(4.5, (s - limits[0]) / 16,
                                         (limits[1] - s) / 16), 2.55, y,
                 "#8F7E74", steel)
        truss(mesh, -side, span + side, y, lambda s: deck(s) - 4.9,
              lambda s: deck(s) + 5.35, 100, steel, 0.57, crossed=True)
        lamps(mesh, limits, deck, y, steel, 35)
    crossframes(mesh, (-side, span + side), 17.2, lambda s: deck(s) - 3.8, steel, 102)
    saddle = feet(310) + WATER
    for s in (0, span):
        for y in (-15.3, 15.3):
            pier(mesh, s, y, 5.2, STONE, 10.5, 17.3, ground=-6.0)
            lattice_leg(mesh, "Lattice tower legs", s, y, 5.2, saddle - 0.9,
                        9.8, 5.4, 13, steel, 0.82)
            mesh.box("Tower saddle housings", steel, s, y, saddle - 1.65, 8.6, 6.6, 2.2)
        for x in (s - 3.75, s + 3.75):
            for lo, hi in ((50., 68.6), (69.0, 88.8)):
                for sign in (-1, 1):
                    mesh.beam("X-braced tower portals", steel, (x, sign * 14.8, lo),
                              (x, -sign * 14.8, hi), 0.81, 0.95)
                mesh.beam("X-braced tower portals", steel, (x, -15, hi), (x, 15, hi), 0.9, 1.12)
        mesh.box("Tower crossheads", steel, s, 0, 34.1, 7.6, 34.4, 2.1)
    for s in (-side * 0.56, span + side * 0.56):
        for y in (-14.1, 14.1):
            pier(mesh, s, y, 4.1, CONCRETE, 5.8, 8.6, ground=-3.5)
            lattice_leg(mesh, "Side span towers", s, y, 4, deck(s) - 4.5, 7.3, 5.4, 5, steel, 0.60)
        for a, b in [(-14.1, 14.1), (14.1, -14.1)]:
            mesh.beam("Side span towers", steel, (s, a, 7), (s, b, deck(s) - 5), 0.65)
    for s in (-side, span + side):
        mesh.box("Cable anchor blocks", STONE, s, 0, 0, 30, 32, deck(s) - 1)
    viaduct(mesh, ((limits[0], -side - 15), (span + side + 15, limits[1])), 34,
            deck, step=23)
    suspension(mesh, span, (side, side), lambda s: deck(s) + 4.1, "#777578",
               (-16.3, -14.3, 14.3, 16.3), saddle, 49.1, (31.4, 30.5),
               feet(1.5), 6.1, side_hangers=False)
    return mesh


def queensboro():
    river_w, island, river_e = map(feet, (1182, 630, 984))
    p0, p1, p2, p3 = 0, river_w, river_w + island, river_w + island + river_e
    mesh = Meshes(Alignment("Ed Koch Queensboro Bridge", (587503.570205, 4512645.558721),
                            (247, 93), (770, 373), p3))
    core = (-feet(469.5), p3 + feet(459))
    limits = (-497, p3 + 531)
    knots = [(limits[0], 0.35), (core[0], 29), (p0, 39.5), ((p0 + p1) / 2, 42.5),
             (p1, 41.6), (p2, 40.5), ((p2 + p3) / 2, 40.0),
             (p3, 36.5), (core[1], 28.1), (limits[1], 0.35)]
    lower = lambda s: profile(knots, s)
    upper = lambda s: lower(s) + min(5.9, (s - limits[0]) / 17, (limits[1] - s) / 17)
    roadway(mesh, limits, lower, 14.0, (-3.5, 0, 3.5))
    roadway(mesh, limits, upper, 15.1, (-3.7, 0, 3.7))
    for y in (-12.0, 12.0):
        walkway(mesh, limits, lower, 3.8, y, CONCRETE, STEEL_TAN)
        lamps(mesh, core, lower, y, STEEL_TAN, 33)
    viaduct(mesh, ((limits[0], core[0]), (core[1], limits[1])), 26, lower, step=22)

    # HAER elevation shows four tall pier sections, two channel closures,
    # and a shallow profile in the anchor span over Roosevelt Island.
    top_knots = [
        (core[0], 11), (p0 - 49, 45), (p0, 54), (p0 + 42, 46),
        ((p0 + p1) / 2, 10.6), (p1 - 42, 46), (p1, 54), (p1 + 43, 32.0),
        ((p1 + p2) / 2, 19.4), (p2 - 43, 32.0), (p2, 51), (p2 + 40, 43),
        ((p2 + p3) / 2, 10.4), (p3 - 40, 43), (p3, 51), (p3 + 43, 35),
        (core[1], 11),
    ]
    top = lambda s: lower(s) + profile(top_knots, s)
    bottom = lambda s: lower(s) - 3.1
    endpoints = [core[0], p0, p1, p2, p3, core[1]]
    for left, right in zip(endpoints[:-1], endpoints[1:]):
        panels = round((right - left) / 12)
        for y in (-8.75, 8.75):
            truss(mesh, left, right, y, bottom, top, panels, STEEL_TAN, 0.84,
                  group="Cantilever through trusses")
            mesh.strip("Cantilever middle chords", STEEL_TAN, samples(left, right, 12),
                       y, 0.70, lambda s: upper(s) - 0.1, 0.73)
        for i, s in enumerate(np.linspace(left, right, panels + 1)):
            height = top(s) - 0.35
            mesh.beam("Overhead portal bracing", STEEL_TAN,
                      (s, -8.75, height), (s, 8.75, height), 0.58)
            if i < panels:
                t = s + (right - left) / panels
                for sign in (-1, 1):
                    mesh.beam("Overhead portal bracing", STEEL_TAN,
                              (s, sign * 8.75, height),
                              (t, -sign * 8.75, top(t) - 0.35), 0.35)
    for s in (p0, p1, p2, p3):
        for y in (-8.75, 8.75):
            pier(mesh, s, y, lower(s) - 2.7, "#A9A094", 11.2, 15.3,
                 ground=-4.5 if s in (p0, p3) else 0)
            mesh.box("Cantilever pier posts", STEEL_TAN, s, y, bottom(s), 2.8, 2.6,
                     top(s) - bottom(s) + 1.6)
            mesh.box("Cantilever pinnacles", "#918168", s, y, top(s) + 0.8, 3.35, 3.2, 1.1)
            mesh.tube("Cantilever pinnacles", "#918168",
                      [(s, y, top(s) + 1.9), (s, y, top(s) + 4.2)], 0.39)
    for s in core:
        mesh.box("Anchor piers", "#A9A094", s, 0, 0, 13.7, 26.0, lower(s) - 1.)
    crossframes(mesh, core, 14.0, lambda s: lower(s) - 2.45, STEEL_TAN, 101)
    return mesh


def george_washington():
    span = feet(3500)
    side_w, side_e = feet(630), feet(630)
    mesh = Meshes(Alignment("George Washington Bridge", (587517.377421, 4523272.332310),
                            (160, 213), (888, 405), span))
    core = (-side_w, span + side_e)
    limits = (-452, span + 414)
    # The crossing lands high above the Hudson on both bluffs.
    upper = lambda s: profile([
        (limits[0], 58.), (core[0], 65.2), (0, 67.3), (span / 2, 70.46),
        (span, 68.3), (core[1], 67.9), (limits[1], 63.8),
    ], s)
    lower = lambda s: upper(s) - 7.15
    roadway(mesh, limits, upper, 31.0, (-11.7, -7.8, -3.9, 3.9, 7.8, 11.7))
    roadway(mesh, (core[0] - 70, core[1] + 65), lower, 26.2, (-8.65, -4.33, 0, 4.33, 8.65))
    mesh.strip("Median barrier", CONCRETE, samples(*limits, 10), 0, 0.47,
               lambda s: upper(s) + 0.9, 0.87)
    for y in (-16.7, 16.7):
        walkway(mesh, core, upper, 2.5, y, CONCRETE, STEEL_GRAY)
        lamps(mesh, limits, upper, math.copysign(15.2, y), STEEL_GRAY, 46)
        truss(mesh, core[0], core[1], math.copysign(15.35, y),
              lambda s: upper(s) - 8.4, lambda s: upper(s) - 0.75, 111,
              STEEL_GRAY, 0.66)
    crossframes(mesh, core, 17.4, lambda s: upper(s) - 8.14, STEEL_GRAY, 110)
    saddle = feet(604) + WATER - 1.2
    for s in (0, span):
        ground = -6.0 if s == 0 else 0.0
        mesh.box("Tower pedestal", "#949287", s, 0, ground, 37, 52, 9 if s == 0 else 13)
        base = ground + (9 if s == 0 else 13)
        for y in (-16.8, 16.8):
            lattice_leg(mesh, "Open lattice tower legs", s, y, base, saddle - 0.55,
                        16.6, 10.8, 18, STEEL_GRAY, 1.16)
            mesh.box("Tower caps", "#A4A7A6", s, y, saddle - 1.0, 13.5, 10.5, 2.2)
        for x in (s - 6.5, s + 6.5):
            for low, high in ((16.0, 41.0), (43.0, 60.0), (99., 126.),
                              (126., 152.), (152., 174.)):
                for sign in (-1, 1):
                    mesh.beam("Tower portal bracing", STEEL_GRAY,
                              (x, sign * 16.8, low), (x, -sign * 16.8, high),
                              1.45, 1.65)
                mesh.beam("Tower portal bracing", STEEL_GRAY,
                          (x, -16.8, high), (x, 16.8, high), 1.9, 2.4)
        mesh.box("Tower crossheads", STEEL_GRAY, s, 0, 58.3, 13, 43, 2.0)
        mesh.box("Tower crossheads", STEEL_GRAY, s, 0, 176., 13, 43, 2.2)
    for n, s in enumerate(core):
        for y in (-17.0, 17.0):
            mesh.box("Anchorages", "#9C9A92", s, y, 0, 48.0, 16.5, upper(s) + 2.9)
        mesh.box("Abutments", "#9C9A92", s, 0, 0, 23., 29.4, lower(s) - 1.2)
        outer = limits[n]
        for x in np.linspace(s, outer, 5)[1:]:
            pier(mesh, x, 0, upper(x) - 1., CONCRETE, 21., 4.8)
    suspension(mesh, span, (side_w, side_e), lambda s: upper(s) - 0.7, "#797D7F",
               (-17.45, -15.95, 15.95, 17.45), saddle, 73.2,
               (upper(core[0]) + 2.5, upper(core[1]) + 2.5), feet(3), 10.7)
    return mesh


def validate(vertices, triangles):
    points = np.asarray(vertices)
    faces = np.asarray(triangles)
    if not (0 < len(points) <= LIMIT and np.isfinite(points).all() and len(faces)):
        raise ValueError("Empty, oversized or non-finite mesh")
    if faces.min() < 0 or faces.max() >= len(points):
        raise ValueError("Triangle index outside vertex array")
    a, b, c = points[faces].transpose(1, 0, 2)
    if np.any(np.linalg.norm(np.cross(b - a, c - a), axis=1) < 1e-9):
        raise ValueError("Degenerate triangle")


def main():
    temporary = OUTPUT.with_suffix(".jsonl.tmp")
    try:
        with temporary.open("w", encoding="utf-8") as out:
            for build in (brooklyn, manhattan, williamsburg, queensboro, george_washington):
                mesh = build()
                count, points, faces = 0, 0, 0
                for name, color, vertices, triangles in mesh.records():
                    try:
                        validate(vertices, triangles)
                    except ValueError as exc:
                        raise ValueError(name) from exc
                    out.write(json.dumps([name, color, vertices, triangles],
                                         separators=(",", ":"), allow_nan=False) + "\n")
                    count += 1
                    points += len(vertices)
                    faces += len(triangles)
                print(f"{mesh.name}: {count:,} batches, {points:,} vertices, {faces:,} triangles")
        temporary.replace(OUTPUT)
    finally:
        temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
