#!/usr/bin/env python3
"""Generate Manhattan landmark meshes and replacement masks from local source data."""
import argparse
import json
import math
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely import constrained_delaunay_triangles, orient_polygons, transform, union_all
from shapely.geometry import Polygon, mapping, shape

HERE = Path(__file__).resolve().parent
UTM = Transformer.from_crs(4326, 32618, always_xy=True)
ORIGIN = np.array([585000., 4515000.])

STONE = '#c0b39d'
LIMESTONE = '#d7cbb4'
TAN = '#b7a28a'
DARK = '#293a46'
METAL = '#a5b1b6'
SILVER = '#cbd3d4'
BLUE = '#7393a5'
BLUE_DARK = '#526e80'
BLUE_LIGHT = '#8ca8b6'
BRONZE = '#886d56'
WHITE = '#e4dfd3'


@dataclass(frozen=True)
class Facade:
    shell: str
    glass: tuple
    frame: str
    pitch: float
    story: float
    fill: float
    opening: float
    fins: float = 0.0


ART = Facade(STONE, ('#4b5559', '#566268', '#636d70'), TAN, 2.75, 3.7, .55, .67, .10)
BRICK = Facade('#c7bda9', ('#454d52', '#5b656a'), '#827d73', 2.65, 3.65, .55, .68, .08)
ROCK = Facade(LIMESTONE, ('#465257', '#556469'), '#a79b84', 2.65, 3.62, .56, .72, .11)
CPS = Facade('#e0d6c2', ('#566a72', '#647981'), '#b6a387', 3.15, 3.9, .62, .76, .11)
GLASS = Facade(BLUE, (BLUE, BLUE_LIGHT, '#7f9caa'), '#9bb1bd', 2.06, 4.08, .94, .91, .055)
MIRROR = Facade(BLUE, ('#7798ae', '#91aebf', '#819bad'), '#aebfc7', 1.85, 4.12, .97, .94, .04)
VANDERBILT = Facade('#c3bfae', ('#658593', '#7498a7', '#6d8e9c'), '#c0beb1', 2.45, 4.9, .96, .84, .065)
NORDSTROM = Facade('#9da9ae', ('#7e9aa8', '#96b3c3'), '#c4cac9', 2.35, 5.15, .91, .87, .07)
GRID = Facade('#e9e4dc', ('#69808b', '#7e969e', '#58717e'), WHITE, 4.74, 4.72, .68, .69)
STEINWAY = Facade('#b49578', ('#5d7785', '#7893a0'), BRONZE, 3.0, 4.8, .83, .81, .075)
STEINWAY_SIDE = Facade('#bc997c', ('#806d5d', '#a38368'), '#debb99', 1.58, 4.8, .61, .8, .21)
ONE57 = Facade('#7a99aa', ('#587b91', '#9ab6c8', '#789caf', '#aac4cd'), '#aec1ca', 1.85, 4.5, .96, .90, .05)
DIAGRID = Facade('#577383', ('#476374', '#688699', '#567689'), '#a1a9aa', 2.11, 4.13, .95, .90, .045)


class Tower:
    def __init__(self, name, source):
        self.name = name
        footprint = union_all([shape(feature['geometry']) for feature in source])
        absolute = transform(footprint, UTM.transform, interleaved=False)
        rings = list(absolute.minimum_rotated_rectangle.exterior.coords)
        edges = np.diff(rings, axis=0)
        direction = min(
            (edge / np.linalg.norm(edge) for edge in edges),
            key=lambda edge: abs(math.atan2(edge[1], edge[0]) + .50),
        )
        self.rotation = np.array([direction, [-direction[1], direction[0]]])
        self.center = np.asarray(absolute.centroid.coords[0])
        self.footprint = orient_polygons(transform(
            absolute, lambda points: (points - self.center) @ self.rotation.T
        ))
        self.bins = sorted({feature['properties']['BIN'] for feature in source})
        self.parts = defaultdict(lambda: ([], []))

    def add(self, color, points, faces):
        verts, indices = self.parts[color]
        base = len(verts)
        verts.extend(tuple(p) for p in points)
        indices.extend(tuple(base + i for i in face) for face in faces)

    def sheet(self, color, points):
        self.add(color, points, [(0, i, i + 1) for i in range(1, len(points) - 1)])

    def ring_strip(self, color, lower, upper):
        count = len(lower)
        self.add(color, [*lower, *upper], [
            face for i in range(count) for j in [(i + 1) % count]
            for face in ((i, j, count + j), (i, count + j, count + i))
        ])

    def cap(self, color, ring, up):
        triangles = constrained_delaunay_triangles(Polygon([point[:2] for point in ring]))
        for triangle in orient_polygons(triangles).geoms:
            corners = [(x, y, ring[0][2]) for x, y in list(triangle.exterior.coords)[:3]]
            self.sheet(color, corners if up else corners[::-1])

    def loft(self, color, rings, caps=True):
        for a, b in zip(rings, rings[1:]):
            self.ring_strip(color, a, b)
        if caps:
            self.cap(color, rings[0], False)
            self.cap(color, rings[-1], True)

    def ground(self, facade, height):
        polygons = [self.footprint] if self.footprint.geom_type == 'Polygon' else self.footprint.geoms
        for polygon in polygons:
            for boundary in [polygon.exterior, *polygon.interiors]:
                outline = list(boundary.coords)[:-1]
                lo = [(x, y, 0.) for x, y in outline]
                hi = [(x, y, height) for x, y in outline]
                self.ring_strip(facade.shell, lo, hi)
                self.clad(lo, hi, facade, base=True)
            for tri in orient_polygons(constrained_delaunay_triangles(polygon)).geoms:
                corners = list(tri.exterior.coords)[:3]
                self.sheet(facade.shell, [(x, y, height) for x, y in corners])
                self.sheet(facade.shell, [(x, y, 0.) for x, y in corners[::-1]])

    def clad(self, lower, upper, facade, *, base=False, omit=(), sides=None, vents=()):
        for i in range(len(lower)):
            if i in omit:
                continue
            material = sides.get(i, facade) if sides else facade
            a, b = np.array(lower[i]), np.array(lower[(i + 1) % len(lower)])
            d, c = np.array(upper[i]), np.array(upper[(i + 1) % len(lower)])
            length = (np.linalg.norm(b-a) + np.linalg.norm(c-d)) / 2
            height = d[2]-a[2]
            if length < 1.0 or height < 1.0:
                continue
            normal = np.cross(b-a, d-a)
            normal /= np.linalg.norm(normal)

            def point(u, v, offset):
                surface = (1-v)*((1-u)*a+u*b) + v*((1-u)*d+u*c)
                surface += normal*offset
                surface[2] = max(a[2], min(d[2], surface[2]))
                return surface

            def panel(color, u, v, w, t, offset=.045):
                self.sheet(color, [point(u,v,offset), point(w,v,offset),
                                   point(w,t,offset), point(u,t,offset)])

            cols = max(1, round(length/material.pitch))
            rows = max(1, round(height/material.story))
            for j in range(rows):
                v = (j + (1-material.opening)*.5) / rows
                t = (j + (1+material.opening)*.5) / rows
                elevation = a[2] + (j+.5)*height/rows
                if any(lo <= elevation < hi for lo,hi in vents):
                    panel('#354951', .011, (j+.14)/rows, .989, (j+.86)/rows)
                    for louver in range(4):
                        y = (j+.20+louver*.17)/rows
                        panel('#748283', .011, y, .989, y+.028/rows, .10)
                    continue
                for k in range(cols):
                    glass = material.glass[(i + 3*k + k//4 + 2*(j//8) + (j*k)%2) % len(material.glass)]
                    left = (k + (1-material.fill)*.5) / cols
                    right = (k + (1+material.fill)*.5) / cols
                    panel(glass, left, v, right, t)
                if material.fill > .79 or (base and j == 0):
                    panel(material.frame, .001, j/rows+.004/rows, .999,
                          (j+.055)/rows, .10)
            if material.fins:
                half = material.fins / (2*length)
                for k in range(1, cols):
                    u = k/cols
                    for border, sign in [(u-half, -1), (u+half, 1)]:
                        edge = [point(border,0,0), point(border,0,.22),
                                point(border,1,.22), point(border,1,0)]
                        self.sheet(material.frame, edge if sign < 0 else edge[::-1])
                    panel(material.frame, u-half, 0, u+half, 1, .22)

    def prism(self, facade, levels, *, sides=None, vents=(), trim=0):
        """Levels are (z, width, depth[, x, y[, clipped corner]])."""
        rings = [rect(*level) for level in levels]
        self.loft(facade.shell, rings)
        for a, b in zip(rings, rings[1:]):
            self.clad(a, b, facade, sides=sides, vents=vents)
        if trim:
            z, w, d, *rest = levels[-1]
            x, y = (rest+[0,0])[:2]
            cut = rest[2] if len(rest)>2 else 0
            self.loft(facade.frame, [rect(z-trim,w+.36,d+.36,x,y,cut),
                                     rect(z,w+.36,d+.36,x,y,cut)])

    def mast(self, color, levels, x=0, y=0, n=12):
        self.loft(color, [round_ring(z, r, x, y, n) for z,r in levels])

    def brace(self, color, a, b, width):
        a, b = np.array(a), np.array(b)
        axis = (b-a)/np.linalg.norm(b-a)
        seed = (0,0,1) if abs(axis[2]) < .9 else (1,0,0)
        cross = np.cross(axis, seed)
        u = cross*width/(2*np.linalg.norm(cross))
        v = np.cross(axis,u)
        ring = [-u-v,u-v,u+v,-u+v]
        bottom = [a+p for p in ring]
        top = [b+p for p in ring]
        self.ring_strip(color, bottom, top)
        self.sheet(color, bottom[::-1])
        self.sheet(color, top)

    def records(self):
        for color, (vertices, faces) in self.parts.items():
            xyz = np.array(vertices)
            xyz[:, :2] = xyz[:, :2] @ self.rotation + self.center - ORIGIN
            # Weld equal positions within each material and drop any face whose
            # tiny features collapsed when coordinates were rounded to 0.1 mm.
            xyz, index = np.unique(xyz.round(4), axis=0, return_inverse=True)
            face_ids = index[np.asarray(faces)]
            a, b, c = xyz[face_ids].transpose(1, 0, 2)
            face_ids = face_ids[np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-8]
            used, renumbered = np.unique(face_ids.ravel(), return_inverse=True)
            if len(used):
                yield [self.name, color, xyz[used].tolist(), renumbered.reshape(-1, 3).tolist()]


def rect(z, w, d, x=0, y=0, cut=0):
    w, d = w/2, d/2
    if cut:
        return [(x+a, y+b, z) for a,b in [
            (-w+cut,-d),(w-cut,-d),(w,-d+cut),(w,d-cut),
            (w-cut,d),(-w+cut,d),(-w,d-cut),(-w,-d+cut)
        ]]
    return [(x-w,y-d,z),(x+w,y-d,z),(x+w,y+d,z),(x-w,y+d,z)]


def round_ring(z, radius, x=0, y=0, n=16):
    return [(x+radius*math.cos(2*math.pi*i/n), y+radius*math.sin(2*math.pi*i/n), z)
            for i in range(n)]


def setbacks(tower, material, start, tiers, *, trim=.3):
    for z, w, d, *rest in tiers:
        tower.prism(material, [(start,w,d,*rest),(z,w,d,*rest)], trim=trim)
        start = z


def one_wtc(t):
    podium = Facade('#9dabb1', ('#8498a2','#a3b6bf','#718894'), '#b5c1c4', 1.05, 8, .89, .94, .09)
    t.ground(podium, 56.7)
    # At the base the corner chamfers vanish. At the parapet the cardinal
    # faces vanish, yielding the smaller square turned through 45 degrees.
    bottom, top = 30.5, 45.72/math.sqrt(2)
    a = np.array(rect(56.7, 2*bottom, 2*bottom, cut=.035))
    b = np.array(rect(416.97, 2*top, 2*top, cut=top-.035))
    colors = [BLUE, '#789cab', '#839bab', '#6e92a5', '#809faf', '#6d8a9e', '#8eacba', '#799bab']
    for i,color in enumerate(colors):
        j = (i+1)%8
        t.sheet(color, [a[i],a[j],b[j],b[i]])
    t.cap(BLUE_DARK,b,True)
    t.clad(a,b,MIRROR)
    terrace = a + (b-a)*.968
    t.ring_strip(METAL, terrace, terrace + [0,0,1.1])
    for z,r,depth in [(419.2,13.2,2.2),(423,12,.85),(425,9,.8),(427.3,6,.55)]:
        t.mast(METAL, [(z-depth,r),(z,r)])
    t.mast('#b7b9b7', [(416.9,4.2),(437,3.6),(461,2.4),(496,1.65),
                        (522,1.05),(538,.42),(541.3248,.16)])
    for z,r in [(436,4.6),(455,3.6),(476,2.9),(500,2.35),(521,1.8),(538,.65)]:
        t.mast(SILVER, [(z-.38,r),(z+.38,r)])
    for i in range(8):
        a = math.tau*i/8
        t.brace(METAL, (12*math.cos(a),12*math.sin(a),421),
                (3*math.cos(a),3*math.sin(a),438), .37)


def empire(t):
    t.ground(ART, 17.2)
    x, y = 4.6, .1
    setbacks(t, ART, 17.2, [
        (26,128.4,57.6,x,y),(84,93.8,49.9,x,y),(96,71.4,49.9,x,y),
        (117,69.7,41,x,y),(264,56.4,41,x,y),(295,52.4,36.8,x,y),
        (317,44.7,28.9,x,y),(326,42.1,26.5,x,y),(335,27.2,17.5,x+3.2,y)])
    t.loft('#b2a792', [rect(335,23,17,x,y),rect(339,16,14.5,x,y),rect(342,14,13.7,x,y)])
    # The mooring mast has an octagonal lantern, curved shoulders, and metallic fins.
    t.prism(ROCK, [(340,15,14,x,y,2.8),(351,11.7,11.3,x,y,2.3),(359,11,11,x,y,2.1)])
    t.mast(SILVER, [(355,5.9),(362,5.6),(372,5.5),(378,5.1),(381,4)],x,y,n=8)
    t.mast('#b9b8b4', [(378,3.4),(391,2.4),(403,1.8),(415,.90),
                      (430,.75),(443.1792,.16)],x,y)
    for z,r in [(383,3.1),(392,2.5),(405,1.32),(419,.93),(433,.63)]:
        t.mast(SILVER, [(z-.45,r),(z+.45,r)],x,y)
    for i in range(8):
        a = i*math.tau/8
        t.brace(LIMESTONE, (x+6.2*math.cos(a),y+6.2*math.sin(a),347),
                (x+4.9*math.cos(a),y+4.9*math.sin(a),374), .7)


def chrysler(t):
    t.ground(BRICK, 64)
    x, y = 2.95, -1.9
    setbacks(t, BRICK, 64, [(85,50.1,48.8,x,y),(106,44.8,43.4,x,y),
                            (118,27.1,37.8,x,y),(217,27.1,32.6,x,y),(231,27.1,27.5,x,y)])
    # Seven nested metal shells with arched fronts, radial seams and triangular glazing.
    for tier in range(7):
        z = [225,237,247,256,264,272,278][tier]
        half = [14,12.8,11.4,9.7,7.7,5.8,4.15][tier]
        rise = [17,17,16,15,14,12,10][tier]
        core = half*.72
        t.loft(SILVER, [rect(z,2*half,2*half,x,y),rect(z+rise,2*core,2*core,x,y)])
        for side in range(4):
            a = side*math.pi/2
            along = np.array([math.cos(a),math.sin(a),0.])
            face = np.array([math.sin(a),-math.cos(a),0.])

            def arch(u,v,offset=0):
                arch_z = max(0,1-u*u)**.57
                return along*(half*u*(1-.28*v)) + face*(half*(1-.28*v)+.38+offset) + [x,y,z+v*rise*arch_z]
            for i in range(24):
                u = -1+2*i/24
                v = -1+2*(i+1)/24
                t.sheet(SILVER if i%2 else '#bfc7cb', [arch(u,0),arch(v,0),arch(v,1),arch(u,1)])
                t.sheet(METAL, [arch(u,.92,.045),arch(v,.92,.045),arch(v,1,.045),arch(u,1,.045)])
            for i in range(7 if tier < 4 else 5):
                count = 7 if tier < 4 else 5
                u = (i-(count-1)/2)*1.58/count
                w = .54/count
                t.sheet(DARK,[arch(u-w,.31,.07),arch(u+w,.31,.07),arch(u,.86,.07)])
                t.brace(SILVER, arch(u-w*1.35,.15,.09), arch(u*.86,.86,.09), .09)
    for z, rx, ry, p in [(111,13.0,18.3,2.0),(189.8,13.,15.8,3.5)]:
        for sx in (-1,1):
            for sy in (-1,1):
                t.loft(SILVER, [rect(z,2,2,x+sx*rx,y+sy*ry),
                                rect(z+1.6,1.5,1.5,x+sx*(rx+p),y+sy*(ry+p)),
                                rect(z+2.45,.6,.65,x+sx*(rx+p+.45),y+sy*(ry+p+.4))])
    t.mast(SILVER, [(279,2.9),(287,2.2),(300,.91),(313,.39),(318.8208,.08)],x,y)


def vanderbilt(t):
    t.ground(VANDERBILT, 9)
    t.prism(VANDERBILT, [(9,65,60,0,0,2),(25,57,54,-1,1,2),(47,58,52,-2,1,2)])
    t.prism(VANDERBILT, [(47,59,54,-2,0),(205,51,46,-1,-1),(250,48,43,0,-1)])
    for h,x,y,w,d in [(276,12,11,26,24),(305,-10,10,29,23),
                         (335,-9,-10,25,25),(396,8,-9,29,26)]:
        t.prism(VANDERBILT, [(248,w,d,x,y),(h-19,w*.87,d*.87,x,y),
                           (h,w*.67,d*.73,x+1.9,y-1.8)],trim=.52)
    t.prism(MIRROR, [(302,28,19,2,-4),(327,26,18,2,-4)], trim=.48)
    t.prism(MIRROR, [(381,15,13,10,-10),(396,11,10,10,-10)])
    t.mast(SILVER, [(391,2.5),(402,1.3),(420,.48),(427.0248,.11)],10,-10)


def rockefeller(t):
    t.ground(ROCK, 15)
    # The cross-block building is low on Sixth Avenue and rises at the plaza.
    setbacks(t, ROCK, 15, [(46,162.4,51.5,.3,-.4),(63,162.4,46.8,.3,-1.8),
                          (74,154.5,31.7,4.4,-.4),(136,100.8,31.7,31.2,-.4),
                          (185,98.9,31.7,30.2,-.4),(232,95.2,31.7,28.4,-.4),
                          (244,84.4,29.9,27.7,-.5),(251,65.9,21.5,36.9,-.5),
                          (255,37,17,39.1,-.4),(259.08,12,9,39.1,-.4)])
    t.prism(MIRROR, [(251,39,18,39,-.4),(252.5,39,18,39,-.4)])


def central_park_tower(t):
    t.ground(NORDSTROM, 37)
    t.prism(NORDSTROM, [(37,45,45,-7,1,1.8),(88,43,40,-7,1,1.8),
                       (91,49,40,-3,1,1.8)])
    t.prism(MIRROR, [(91,49,40,-3,1,1.8),(307,46,37,-2,1,1.8),
                    (391,41,35,-3,1,1.8)], vents=[(147,155),(232,240),(309,318)])
    t.prism(MIRROR, [(391,37,33,-4,0,1.8),(449,33,29,-5,-1,1.8),
                    (472.44,33,29,-5,-1,1.8)], vents=[(440,453)], trim=.6)
    t.prism(GLASS, [(58,16,15,17,4),(91,16,15,17,4),(307,16,15,16,4),
                   (339,12,13,14,4)])


def steinway(t):
    t.ground(STEINWAY, 9)
    setbacks(t, ART, 9, [(23,29,23,0,-18),(42,26,21,0,-18),
                         (65,21,18,0,-18),(75,14,13,-.5,-18)])
    t.loft(TAN, [rect(73,16,14,-.5,-18),rect(79,11,10,-.5,-18),
                 rect(82,5,5,-.5,-18)])
    # North glazing stays on a common plane as the southern edge draws back.
    levels = [
        (21,19,29,0,.5),(184,19,29,0,.5),(237,19,27,0,1.5),
        (264,18.7,25,0,2.5),(290,18.4,22,0,4),(313,18,19,0,5.5),
        (331,17.8,17,0,6.5),(347,17.4,15,0,7.5),(362,17.2,13,0,8.5),
        (375,17,11,0,9.5),(387,15,10,0,10),(398,13.5,8.5,0,10.75),
        (408,11,7,0,11.5),(417,9,5.5,0,12.25),(426,6,4,0,13),
        (432,3.8,2.8,0,13.6),(435.2544,1.8,1.2,0,14.4),
    ]
    start = levels[0][0]
    for stop, w, d, x, y in levels[1:]:
        t.prism(STEINWAY, [(start,w,d,x,y),(stop,w,d,x,y)],
                sides={1: STEINWAY_SIDE,3: STEINWAY_SIDE},
                vents=[(161,170),(271,280),(350,359),(401,410)], trim=.22)
        start = stop


def park_avenue(t):
    t.ground(GRID, 13)
    x,y = -11.9,16.7
    width=28.96
    t.prism(GRID, [(13,width,width,x,y),(29,width,width,x,y)])
    # Five double-height wind breaks divide the pencil shaft into six blocks.
    cursor = 29
    for lo, hi in [(86,95.5),(152,161.5),(217,226.5),(281,290.5),
                   (347,356.5),(425.5,425.5)]:
        t.prism(GRID, [(cursor,width,width,x,y),(lo,width,width,x,y)])
        if hi > lo:
            t.prism(GLASS, [(lo,18,18,x,y),(hi,18,18,x,y)])
            for i in (-1,1):
                for j in (-1,1):
                    xx, yy = x+i*13.45, y+j*13.45
                    t.loft(WHITE, [rect(lo,2.05,2.05,xx,yy),rect(hi,2.05,2.05,xx,yy)])
            for z in (lo, hi):
                t.loft(WHITE, [rect(z-.42,width,width,x,y),rect(z+.42,width,width,x,y)])
        cursor = hi
    t.loft(WHITE, [rect(423.3,width,width,x,y),rect(425.5,width,width,x,y)])


def one57(t):
    t.ground(ONE57, 23)
    t.prism(ONE57, [(23,53,42.5,5.1,-4.4,4),(54,53,42.5,5.1,-4.4,4)])
    t.prism(ONE57, [(54,48.7,41.2,7.8,-5,3),(119,48.7,41.2,7.8,-5,3),
                    (126,44,41.2,5.4,-5,3)])
    t.prism(ONE57, [(126,43.5,41.2,5.2,-5,3),(149,43.5,41.2,5.2,-5,3),
                    (156,43.5,35.7,5.2,-2.2,4),(210,43.5,35.7,5.2,-2.2,4),
                    (218,40.3,34.1,3.8,-1.1,5),(223,31.1,28.5,-1,1.3,5)])
    t.prism(ONE57, [(221,31.1,28.5,-1,1.3,2),(278,31.1,28.5,-1,1.3,2),
                    (285,29.7,28.5,-1.6,1.3,2.5),(295,27.8,28.5,-2.6,1.3,3),
                    (300,24,23.5,-2.6,3,4),(304,19,18.5,-2.6,4.4,4),
                    (306.15,13,12.5,-2.6,5.3,3)])


def cps(t):
    t.ground(CPS, 15)
    setbacks(t, CPS, 15, [(34,38,31,0,14),(51,35,29,0,14),
                          (64,29,24,1,14),(69,23,20,1,14)])
    setbacks(t, CPS, 15, [(54,35,36,-5,-9),(102,31,31,-5,-9),
                          (213,28,27,-5,-9),(242,25,24,-5,-9),
                          (267,22,21,-5,-8),(283,18,18,-5,-8),
                          (290.17,14,14,-5,-8)], trim=.58)
    for x in (-11,-.5):
        for y in (-14,-2):
            t.loft(LIMESTONE, [rect(285,1.7,1.7,x,y),rect(290.17,1.1,1.1,x,y)])


def tower_verre(t):
    t.ground(DIAGRID, 14)
    levels=[(14,36,49,0,-2),(67,35,48,0,-2),(129,32,44,0,-1),
            (200,26,37,0,2),(248,17,29,-2,5),(284,11,18,-2,8),
            (309,6,11,-1,9),(320.04,1.8,3.5,0,10)]
    t.prism(DIAGRID, levels, vents=[(66,75),(152,160),(236,243)])
    rings = [np.array(rect(*level)) for level in levels]
    for segment,(a,b) in enumerate(zip(rings,rings[1:])):
        for side in range(4):
            end = (side+1)%4
            normal = np.cross(a[end]-a[side], b[side]-a[side])
            offset = .21*normal/np.linalg.norm(normal)
            diagonals = ([(0.,.70),(.62,0.),(1.,.7)] if (segment+side)%2
                         else [(0.,.35),(.35,1.),(1.,.35)])
            for start, stop in diagonals:
                lower = a[side]*(1-start)+a[end]*start+offset
                upper = b[side]*(1-stop)+b[end]*stop+offset
                if segment == len(rings)-2:
                    upper = .96*upper + .04*lower
                t.brace('#5a676b', lower, upper, .77)


def hudson(t):
    t.ground(GLASS, 20)
    t.prism(MIRROR, [(20,58,57,-27,49,4),(57,56,56,-27,48,4),
                    (228,53,52,-24,47,4),(326,51,47,-19,48,4),
                    (363,46,38,-14,48,4),(382,34,28,-7,48,4),
                    (395.0208,15,19,-2,50,4)])
    # Edge projects east and south as a kinked triangular steel platform.
    outline = [(-16,26), (8,22), (37,6), (29,31), (0,50)]
    t.loft('#82949d', [[(x,y,z) for x,y in outline] for z in (332.5,335.3)])
    for i,(x,y) in enumerate(outline):
        nxt = outline[(i+1)%len(outline)]
        t.sheet('#9cbdcb', [(x,y,335.3),(*nxt,335.3),(*nxt,338.2),(x,y,338.2)])


def wtc3(t):
    t.ground(GLASS, 19)
    t.prism(GLASS, [(19,87,53,0,0),(39,78,53,-2,0)])
    t.prism(MIRROR, [(39,63,48,-3,0),(299,63,48,-3,0)], trim=.36)
    t.prism(MIRROR, [(299,55,43,-3,0),(328.8792,55,43,-3,0)], trim=.54)
    for sx in (-1,1):
        for sy in (-1,1):
            t.brace(SILVER, (-3+sx*31.6,sy*24.2,38),(-3+sx*31.6,sy*24.2,300), 1.3)
            for z in (45,102,159,216,253):
                joint = (-3+sx*31.72,sy*24.2,z+22)
                t.brace(METAL, joint,(-3+sx*31.72,sy*11,z),.9)
                t.brace(METAL, joint,(-3+sx*31.72,sy*11,z+44),.9)


def wtc4(t):
    t.ground(GLASS, 19)
    t.prism(MIRROR, [(19,75,54,-2,0,7),(116,70,52,-3,0,7)])
    t.prism(MIRROR, [(116,66,51,-3,1,9),(230,65,51,-3,1,9)])
    t.prism(MIRROR, [(230,50,43,-7,3,10),(297.7896,50,43,-7,3,10)],trim=.37)


def woolworth(t):
    t.ground(ART, 120)
    x,y = 14.8,-.6
    setbacks(t, ART, 120, [(175,26.4,28.1,x,y),(186,24.9,26.1,x,y),
                           (197,22.3,23.7,x,y),(213,20.8,21.3,x,y)],trim=.53)
    green = '#597c72'
    t.loft(green, [rect(213,19.6,20.1,x,y,2.5),rect(220,17.2,18,x,y,1.9),
                   rect(233,5.2,4.9,x,y,1.05),rect(240,2.4,2.25,x,y,.42)])
    t.mast('#a0a28b', [(238,.8),(241.4016,.17)],x,y,8)
    for dx in (-1,1):
        for dy in (-1,1):
            for z, r in [(121,12.9),(174,12.2),(195,10.8),(212,9.5)]:
                px,py=x+dx*r,y+dy*r*1.02
                t.loft(LIMESTONE, [rect(z-4.5,2.35,2.35,px,py),
                                    rect(z+1,2.0,2.0,px,py),rect(z+5,.24,.24,px,py)])


DESIGNS = {
    'One World Trade Center': one_wtc,
    'Empire State Building': empire,
    'Chrysler Building': chrysler,
    'One Vanderbilt': vanderbilt,
    '30 Rockefeller Plaza': rockefeller,
    'Central Park Tower': central_park_tower,
    '111 West 57th Street': steinway,
    '432 Park Avenue': park_avenue,
    'One57': one57,
    '220 Central Park South': cps,
    '53 West 53rd Street': tower_verre,
    '30 Hudson Yards': hudson,
    '3 World Trade Center': wtc3,
    '4 World Trade Center': wtc4,
    'Woolworth Building': woolworth,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=HERE)
    args = parser.parse_args()
    sources = json.loads((HERE/'towers-footprints.json').read_text())
    args.output_dir.mkdir(parents=True, exist_ok=True)
    mask = []
    mesh_path = args.output_dir/'towers.jsonl'
    mask_path = args.output_dir/'towers-mask.geojson'
    with mesh_path.with_suffix('.jsonl.tmp').open('w') as file:
        for name, model in DESIGNS.items():
            tower = Tower(name, sources[name])
            model(tower)
            for row in tower.records():
                file.write(json.dumps(row, separators=(',', ':'), allow_nan=False)+'\n')
            # Retain the unprojected municipal boundary so filtering the source
            # buildings by representative point uses precisely the same shape.
            footprint = orient_polygons(union_all([
                shape(feature['geometry']) for feature in sources[name]
            ]))
            mask.append({'type':'Feature', 'properties':{'name':name,'bins':tower.bins},
                         'geometry':mapping(footprint)})
    mask_path.with_suffix('.geojson.tmp').write_text(
        json.dumps({'type':'FeatureCollection','features':mask}, separators=(',', ':'))+'\n'
    )
    mesh_path.with_suffix('.jsonl.tmp').replace(mesh_path)
    mask_path.with_suffix('.geojson.tmp').replace(mask_path)


if __name__ == '__main__':
    main()
