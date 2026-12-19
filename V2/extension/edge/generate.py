"""Build the Edge and Peak mesh extension in Manhattan scene coordinates."""
from collections import defaultdict
import math
from pathlib import Path
import re
import sqlite3
import sys

import numpy as np
import orjson
from shapely import constrained_delaunay_triangles, orient_polygons
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, Polygon, box

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import towers

NAME = '30 Hudson Yards'
STEEL = '#879399'
TRIM = '#454e56'
STONE = '#a5a9a8'
GOLD = '#ba9c73'
LIGHT = '#ffe1a6'
OAK = '#614b3d'
DARK = '#252831'
GLASS = '#a1c7d1'
BLUE = '#3c5262'
INDOOR_Y = 52.6
MESH = defaultdict(lambda: ([], []))
RNG = np.random.default_rng(30)


def registration():
    source = orjson.loads((ROOT / 'towers-footprints.json').read_bytes())
    tower = towers.Tower(NAME, source[NAME])
    center = tower.center - towers.ORIGIN
    import os
    if os.getenv("SKY_INPUT"):
        from snapshot import get
        altitude=get("edge").z+335.3
        t=9.3/37
        shell=Polygon([(x,y) for x,y,_ in towers.rect(0,51-5*t,47-9*t,-19+5*t,48,4)])
        low,high=0.,12.
        for _ in range(36):
            w=(low+high)/2
            poly=Polygon([(-16,26),(8,22-w),(37,6),(29,31+w),(0,50)])
            if poly.difference(shell).area<7500*.3048**2:low=w
            else:high=w
        assert abs(poly.difference(shell).area-7500*.3048**2)<.001
        return tower.rotation,center,poly,altitude,altitude-2.8
    with sqlite3.connect((HERE.parents[1] / 'Manhattan.sqlite').as_uri() + '?mode=ro',
                         uri=True) as db:
        rows = db.execute("SELECT x,y,packet FROM geometry WHERE layer='towers' AND name=?",
                          (NAME,)).fetchall()
    packets = {}
    for x, y, packet in rows:
        np.testing.assert_allclose([x, y], center, atol=.001)
        _, key, _, color, vertices, _ = orjson.loads(packet)
        packets[key] = color, np.asarray(vertices)
    outline = Polygon([(-16, 26), (8, 22), (37, 6), (29, 31), (0, 50)])
    color, slab = packets['towers-125']
    assert color == '#82949d' and len(slab) == 10
    z = slab[:, 2].max()
    top = (slab[slab[:, 2] == z, :2] - center) @ tower.rotation.T
    np.testing.assert_allclose(sorted(map(tuple, top)),
                               sorted(outline.exterior.coords[:-1]), atol=.002)
    color, rail = packets['towers-126']
    assert color == '#9cbdcb' and len(rail) == 10 and rail[:, 2].min() == z
    return tower.rotation, center, outline, z, slab[:, 2].min()


ROT, CENTER, DECK, Z, SOFFIT = registration()
PEAK = Z + 5.4


def add(name, color, vertices, faces):
    points, triangles = MESH[name, color]
    start = len(points)
    points.extend(vertices)
    triangles.extend(tuple(start + i for i in face) for face in faces)


def quad(name, color, a, b, c, d):
    add(name, color, [a, b, c, d], [(0, 1, 2), (0, 2, 3)])


def polygons(shape):
    if shape.geom_type == 'Polygon' and not shape.is_empty:
        yield shape
    elif hasattr(shape, 'geoms'):
        for part in shape.geoms:
            yield from polygons(part)


def surface(name, color, shape, z, downward=False):
    for polygon in polygons(shape):
        tris = orient_polygons(constrained_delaunay_triangles(polygon))
        for triangle in tris.geoms:
            vertices = [(x, y, z) for x, y in triangle.exterior.coords[:3]]
            add(name, color, vertices, [(0, 2, 1) if downward else (0, 1, 2)])


def solid(name, color, shape, lo, hi):
    surface(name, color, shape, lo, downward=True)
    surface(name, color, shape, hi)
    for polygon in polygons(orient_polygons(shape)):
        for ring in (polygon.exterior, *polygon.interiors):
            for (x, y), (u, v) in zip(ring.coords, list(ring.coords)[1:]):
                quad(name, color, (x, y, lo), (u, v, lo), (u, v, hi), (x, y, hi))


def block(name, color, x, y, z, w, d, h, angle=0):
    xy = np.array([[-w/2, -d/2], [w/2, -d/2], [w/2, d/2], [-w/2, d/2]])
    c, s = math.cos(angle), math.sin(angle)
    xy = xy @ [[c, s], [-s, c]] + [x, y]
    loft(name, color, [[(a, b, level) for a, b in xy] for level in (z, z+h)])


def loft(name, color, rings, cap=True):
    n = len(rings[0])
    vertices = [point for ring in rings for point in ring]
    faces = []
    for start in range(0, len(vertices)-n, n):
        for i in range(n):
            a, b = start+i, start+(i+1)%n
            faces.extend(((a, b, b+n), (a, b+n, a+n)))
    if cap:
        last = len(vertices)-n
        for i in range(1, n-1):
            faces.extend(((0, i+1, i), (last, last+i, last+i+1)))
    add(name, color, vertices, faces)


def round_part(name, color, x, y, z, profile, n=12, cap=True):
    angles = np.linspace(0, 2*math.pi, n, endpoint=False)
    loft(name, color, [[(x+r*math.cos(a), y+r*math.sin(a), z+h)
                       for a in angles] for h, r in profile], cap)


def bar(name, color, a, b, width):
    a, b = np.array(a), np.array(b)
    d = (b-a) / np.linalg.norm(b-a)
    ref = (0, 1, 0) if abs(d[2]) > .9 else (0, 0, 1)
    u = np.cross(ref, d)
    u *= width/(2*np.linalg.norm(u))
    v = np.cross(d, u)
    loft(name, color, [[tuple(p+q) for q in (-u-v, u-v, u+v, -u+v)]
                       for p in (a, b)])


def tower_ring(z):
    # Linear loft between the two nearby rings in towers.hudson.
    t = (z - (Z - 9.3)) / 37
    return Polygon([(x, y) for x, y, _ in towers.rect(
        z, 51-5*t, 47-9*t, -19+5*t, 48, 4)])


def reflected_geometry(start, transform):
    for key, (points, faces) in MESH.items():
        point_start, face_start = start.get(key, (0, 0))
        points[point_start:] = [(*transform(x,y), z) for x,y,z in points[point_start:]]
        faces[face_start:] = [(a,c,b) for a,b,c in faces[face_start:]]


def mesh_counts():
    return {key: (len(points), len(faces)) for key, (points, faces) in MESH.items()}


def indoor_ring(z):
    return affine_transform(tower_ring(z), [1,0,0,-1,0,INDOOR_Y])


def outdoor():
    glass = Polygon([(15, 25), (23, 25), (18.3, 30.225)])
    shell = tower_ring(Z)
    exposed = DECK.difference(shell)
    assert exposed.covers(glass) and abs(glass.area-20.9) < .01
    solid('Edge | cantilever steel fascia and soffit', STEEL,
          exposed.difference(glass), SOFFIT, Z-.045)
    # Stone pavers are individually jointed. Under the joints the structural
    # deck remains visible, while the glass cutout continues through the soffit.
    pavers = exposed.difference(glass)
    shades = ['#969da0', '#a1a8aa', '#a8aeaf', '#92999c', '#9da3a7']
    for iy, y in enumerate(np.arange(5.8, 50, .75)):
        for x in np.arange(-16 + (iy%2)*.675, 37, 1.35):
            tile = pavers.intersection(box(x+.008, y+.008, x+1.342, y+.742))
            surface('Edge | staggered exterior pavers', RNG.choice(shades), tile, Z)
    # The JSONL is RGB-only. The unfilled centres preserve the street view.
    rim = glass.difference(glass.buffer(-.072))
    solid('Edge | glass-floor laminate edges', GLASS, rim, Z-.085, Z)
    a, b, c = np.array(glass.exterior.coords[:3])
    for f in (.25, .50, .75):
        for u, v in ((a+(b-a)*f, a+(c-a)*f), (b+(a-b)*f, b+(c-b)*f)):
            bar('Edge | triangular glass-floor joints', GLASS, (*u, Z-.032),
                (*v, Z-.032), .035)
    for u, v in zip(glass.exterior.coords, list(glass.exterior.coords)[1:]):
        bar('Edge | glass-floor stainless shoes', TRIM, (*u, Z-.10), (*v, Z-.10), .11)

    outer = LineString(DECK.exterior.coords).difference(shell.buffer(.055))
    segments = [(np.array(a), np.array(b)) for line in getattr(outer, "geoms", [outer])
                for a, b in zip(line.coords, list(line.coords)[1:])]
    lengths = np.array([np.linalg.norm(b-a) for a,b in segments])
    ideal = 79 * lengths/lengths.sum()
    counts = np.floor(ideal).astype(int)
    counts[np.argsort(ideal-counts)[::-1][:79-counts.sum()]] += 1
    assert counts.min() > 0 and counts.sum() == 79
    for (a, b), count, length in zip(segments, counts, lengths):
        tangent = (b-a) / length
        lean = np.array([tangent[1], -tangent[0]]) * (2.743*math.tan(math.radians(6.6)))
        for i in range(count):
            u = a+(b-a)*i/count
            v = a+(b-a)*(i+1)/count
            for p, q in ((u, v), (v, u)):
                inset = p+(q-p)*.014
                bar('Edge | windscreen glass panel edges', GLASS, (*inset, Z+.12),
                    (*(inset+lean), Z+2.743), .028)
            bar('Edge | windscreen glass panel edges', GLASS, (*(u+lean), Z+2.743),
                (*(v+lean), Z+2.743), .039)
            bar('Edge | windscreen base channels', STEEL, (*u, Z+.055),
                (*v, Z+.055), .115)
            p = (u+v)/2
            block('Edge | windscreen stainless clamps', TRIM, *p, Z+.04, .23, .12, .22,
                  math.atan2(*tangent[::-1]))
    # The bleachers look south-east along the deck and rise back to the tower.
    before_stairs = mesh_counts()
    for i in range(30):
        y = 35.65 - (i+.5)*.30
        top = (i+1)*.18
        block('Edge | Skyline Steps stair treads', STONE, -1.62, y, Z, 1.8, .3, top)
        block('Edge | Skyline Steps anti-slip nosings', TRIM, -1.62, y+.126, Z+top, 1.78, .038, .011)
    for i in range(10):
        y = 35.65-(i+.5)*.9
        top = (i+1)*.54
        block('Edge | Skyline Seats bleachers', '#87898d', -5.38, y, Z, 5.5, .9, top)
        for j in range(36):
            block('Edge | Skyline Seats slatted benches', '#635c51',
                  -8.04+j*.151, y+.06, Z+top, .131, .55, .043)
        block('Edge | Skyline Seats tread lights', LIGHT, -5.38, y+.447,
              Z+top-.085, 5.38, .018, .029)
    for x in (-2.52, -.72):
        bar('Edge | Skyline Steps stair rails', STEEL, (x, 35.55, Z+1.10),
            (x, 26.65, PEAK+1.03), .049)
        for i in range(0, 30, 3):
            y = 35.65-(i+.5)*.30
            top = Z+(i+1)*.18
            bar('Edge | Skyline Steps stair rails', STEEL, (x,y,top), (x,y,top+1.03), .036)
    # Peak's exterior stair arrival and the L100 threshold meet the same facade.
    reflected_geometry(before_stairs, lambda x,y: (y-19.5, x+38))
    block('Edge | Level 100 exterior door threshold',STEEL,.65,25.63,Z-.074,4.3,.86,.074)
    block('Edge | Peak exterior door threshold',STEEL,7.34,33.55,PEAK-.074,.80,7.44,.074)


def frontage(label, floor, top):
    ring = indoor_ring(top).buffer(-.22)
    for a,b in zip(ring.exterior.coords, list(ring.exterior.coords)[1:]):
        a,b = np.array(a),np.array(b)
        length = np.linalg.norm(b-a)
        for f in np.linspace(0, 1, math.ceil(length/2.15), endpoint=False):
            x,y = a+(b-a)*f
            if ((floor == Z and y > 25 and -1.5 < x < 3.1)
                    or (floor != Z and x > 7 and 15.35 < y < 22.73)):
                continue
            block(label+' | panoramic window mullions', TRIM, x,y,floor,.085,.085,top-floor)
        for height in (floor+.07, top-.06):
            bar(label+' | perimeter window channels', STEEL, (*a,height), (*b,height),.065)


def ceiling(label, shape, z, champagne):
    for i,x in enumerate(np.arange(-46, 9, 1.35)):
        panel = shape.intersection(box(x+.014,-25,x+1.336,30))
        tint = champagne[i%len(champagne)]
        surface(label, tint, panel, z, downward=True)


def bench(name, x, y, z, width):
    block(name, TRIM,x,y,z,width-.18,.46,.34)
    block(name,'#746961',x,y,z+.32,width,.63,.16)
    for j in np.arange(-width/2+.11,width/2,.25):
        block(name,'#827770',x+j,y,z+.478,.015,.61,.009)


def bottles(name, x, y, z):
    for i in range(2):
        color = RNG.choice(['#546552','#965935','#475f67','#b29659'])
        bx = x+i*.14
        h = RNG.uniform(.23,.32)
        round_part(name,color,bx,y,z,[(0,.044),(h*.7,.044),(h*.82,.022),(h,.022)],10)
        round_part(name,'#c7b08a',bx,y,z+.065,[(0,.0445),(.067,.0445)],10)


def observation():
    main = indoor_ring(Z+.25).buffer(-.18)
    solid('Edge 100 | observation level slab', TRIM, main, Z-.16, Z-.007)
    for x in np.arange(-45,9,1.45):
        for y in np.arange(3.5,27,1.45):
            tile = main.intersection(box(x+.006,y+.006,x+1.444,y+1.444))
            surface('Edge 100 | large-format stone flooring',
                    RNG.choice(['#b5aea4','#bbb4aa','#aea89f']), tile, Z+.012)
    surface('Edge 100 | dark exhibit floor', '#32323c',
            main.intersection(box(-46,-2,9,3.5)), Z+.012)
    frontage('Edge 100',Z, Z+4.67)
    atrium = box(-34,3.5,-22,14.4)
    stair = box(-11.1,2.5,-7.8,14.7)
    ceiling('Edge 100 | champagne soffit', main.difference(atrium.union(stair)),
            Z+4.72,['#c2ad91','#cfbca0','#c9b49a'])
    for x in range(-39,6,3):
        if -35 < x < -21 or -12 < x < -7:
            continue
        for y in (7,16.5,21.5):
            block('Edge 100 | recessed linear luminaires', LIGHT,x,y,Z+4.66,1.6,.026,.025)
    for x in (-38, -26, -14, -2):
        for y in (1.5, 18.5):
            block('Edge 100 | champagne column cladding',GOLD,x,y,Z,.54,.56,4.73)
            for dx in (-.25,.25):
                block('Edge 100 | column light seams',LIGHT,x+dx,y+.286,Z+.15,.018,.012,4.38)
    for x in (-37,-30,-23,-16,-9):
        bench('Edge 100 | window-side upholstered benches',x,24.85,Z,3.25)
    # Entry to the public viewing gallery. The back wall is intentionally selective.
    for x in (-37.5,-33,-28,-22,-17,-11,-5,0):
        block('Edge 100 | brushed-metal arrival screens', '#73757b', x,-.6,Z,2.3,.17,4.25)
        for j in np.arange(-1.1,1.12,.075):
            block('Edge 100 | arrival screen ribs', '#94928f',x+j,-.49,Z+.16,.016,.041,3.9)
    block('Edge 100 | Skyline Bar counter body',OAK,-18.2,12.4,Z,6.4,1.05,1.08)
    block('Edge 100 | Skyline Bar stone top','#d2c7b6',-18.2,12.4,Z+1.08,6.62,1.17,.084)
    block('Edge 100 | Skyline Bar illuminated toe kick',LIGHT,-18.2,12.945,Z+.11,6.2,.02,.026)
    for x in np.linspace(-21.25,-15.15,72):
        block('Edge 100 | Skyline Bar reeded oak', '#846953',x,12.946,Z+.16,.034,.046,.87)
    for x in np.linspace(-20.8,-15.6,7):
        stool('Edge 100 | Skyline Bar stools', x,13.65,Z)
    for x in np.arange(-20.6,-15.4,.49):
        bottles('Edge 100 | Skyline Bar bottles',x,12.12,Z+1.164)

    # Indoor grand stair toward Level 101 with two slim under-slung stringers.
    for i in range(30):
        y = 3.1+(i+.5)*.34
        top = Z+(i+1)*.18
        block('Edge 100 | floating grand stair treads', '#cfbea5', -9.45,y,top-.116,2.6,.33,.116)
        block('Edge 100 | illuminated stair nosings', LIGHT,-9.45,y-.153,top-.08,2.54,.024,.021)
    block('Peak 101 | grand stair arrival landing',OAK,-9.45,14.02,PEAK-.14,3.1,1.38,.14)
    for x in (-10.77,-8.13):
        for offset, material, width in ((-.17,TRIM,.14),(1.01,STEEL,.046)):
            bar('Edge 100 | grand stair structure and rails',material,
                (x,3.13,Z+.18+offset),(x,13.27,PEAK+offset),width)
        for i in range(0,30,2):
            y = 3.1+(i+.5)*.34
            top = Z+(i+1)*.18
            bar('Edge 100 | grand stair glass balustrade edges',GLASS,
                (x,y,top),(x,y,top+.99),.027)
    for x in (-11.14,-7.76):
        bar('Peak 101 | stairwell guard', STEEL,(x,2.53,PEAK+1.02),(x,13.3,PEAK+1.02),.057)
        for y in np.arange(2.55,13.35,1.35):
            bar('Peak 101 | stairwell guard', STEEL,(x,y,PEAK),(x,y,PEAK+1.02),.044)
    bar('Peak 101 | stairwell guard', STEEL,(-11.14,2.53,PEAK+1.02),(-7.76,2.53,PEAK+1.02),.057)
    reflections(atrium)
    return atrium, stair


def reflections(atrium):
    name = 'Edge 100 | Reflections'
    solid(name+' inset dark floor', '#282a35', atrium, Z+.019,Z+.037)
    for x in (-34,-22):
        block(name+' side walls','#353545',x,8.95,Z,.12,10.9,8.5)
    block(name+' shadow backdrop','#292738',-28,3.55,Z,12,.12,8.5)
    surface(name+' shadow ceiling','#242330',atrium,Z+8.55,downward=True)
    for x in np.linspace(-33.6,-22.4,17):
        bar(name+' overhead suspension runners', TRIM,(x,3.7,Z+8.29),(x,14.25,Z+8.29),.053)
    tints = ['#9c85bd','#5f8fa1','#a6b8c9','#df9bb7','#6874ae','#c2b9d7','#b8d5d2']
    for col in range(17):
        for row in range(16):
            x=-33.46+col*.68
            y=4.05+row*.62
            h=float(RNG.uniform(.23,.69))
            z=Z+(.95+((col*7+row*11)%19)*.36) + RNG.uniform(-.11,.11)
            theta=RNG.uniform(0, math.tau)
            color=RNG.choice(tints)
            bar(name+' suspended pivots','#646574',(x,y,z+h),(x,y,Z+8.27),.016)
            block(name+' kinetic mirror facets', color,x,y,z,.281,.034,h,theta)
            dx,dy=np.cos(theta)*.145,np.sin(theta)*.145
            bar(name+' polished facet trim','#c6d0da',(x+dx,y+dy,z),
                (x+dx,y+dy,z+h),.014)
    for y in np.arange(4,14,.57):
        for x in (-33.77,-22.23):
            block(name+' RGB floor uplights',RNG.choice(tints),x,y,Z+.04,.13,.26,.047)


def stool(label,x,y,z):
    round_part(label,TRIM,x,y,z,[(0,.22),(.035,.22),(.06,.09),(.69,.049)],12)
    round_part(label,'#7b6a61',x,y,z+.68,[(0,.142),(.025,.2),(.085,.205),(.12,.18)],16)
    round_part(label,GOLD,x,y,z+.28,[(0,.145),(.036,.145),(.036,.125),(0,.125),(0,.145)],12,False)


def chair(x,y,z,angle):
    name='Peak 101 | mohair dining chairs'
    color='#5b6c76'
    c,s=math.cos(angle),math.sin(angle)
    def p(a,b,h):
        return x+a*c-b*s,y+a*s+b*c,z+h
    block(name,color,x,y,z+.413,.51,.49,.091,angle)
    for dx in (-.19,.19):
        for dy in (-.18,.18):
            bar(name+' bronze legs',GOLD,p(dx*1.19,dy*1.19,0),p(dx,dy,.44),.029)
    for i in range(12):
        a=math.radians(26+i*11.6)
        xx,yy,_=p(.282*math.cos(a),.274*math.sin(a),0)
        block(name,color,xx,yy,z+.46,.078,.058,.40+math.sin(a)*.063,angle+a+math.pi/2)


def table(x,y,z,n):
    name='Peak 101 | set dining tables'
    r=.54 if n==2 else .73
    round_part(name,TRIM,x,y,z,[(0,r*.59),(.035,r*.59),(.07,.09),(.71,.07)],16)
    round_part(name,'#a4866f',x,y,z+.704,[(0,r-.02),(.022,r),(.058,r),(.066,r-.02)],24)
    for i in range(n):
        a=math.tau*i/n + math.pi/2
        u,v=math.cos(a),math.sin(a)
        dx,dy=x+r*.70*u,y+r*.70*v
        chair(x+(r+.32)*u,y+(r+.32)*v,z,a-math.pi/2)
        round_part(name,'#e7ded0',dx,dy,z+.771,[(0,.104),(.013,.117),(.02,.112)],16)
        block(name,'#f6efe0',dx,dy,z+.792,.085,.124,.013,a)
        for off in (-.142,.142):
            block(name,'#c5b597',dx+off*v,dy-off*u,z+.773,.018,.133,.009,a-math.pi/2)
        gx,gy=dx-.16*u+.086*v,dy-.16*v-.086*u
        round_part(name+' stemware edges','#c4d6d6',gx,gy,z+.775,
                   [(0,.033),(.009,.033),(.013,.009),(.073,.006),(.081,.028),
                    (.118,.037),(.153,.026)],12)
    round_part(name+' tabletop lamps',LIGHT,x,y,z+.770,[(0,.071),(.035,.071),
               (.048,.017),(.140,.017),(.154,.066),(.209,.044)],16)


def peak(atrium, stair):
    main = indoor_ring(PEAK+3.7).buffer(-.22)
    occupied = main.difference(atrium.union(stair))
    sunken = box(-37.2,15.1,5,26.9).intersection(occupied)
    solid('Peak 101 | raised dining level slab',OAK,occupied.difference(sunken),PEAK-.44,PEAK)
    solid('Peak 101 | lower window dining tier slab',OAK,sunken,PEAK-.48,PEAK-.32)
    for i,y in enumerate(np.arange(3.0,27,.19)):
        tint=['#513e32','#59463a','#5c493c','#554338','#665043'][i%5]
        for j,x in enumerate(np.arange(-45+(i%3)*.81,7,2.45)):
            plank=box(x+.006,y+.004,x+2.444,y+.186)
            for area,h in ((occupied.difference(sunken),PEAK),(sunken,PEAK-.32)):
                surface('Peak 101 | staggered dark oak planks',tint,area.intersection(plank),h+.005)
    for i in range(2):
        block('Peak 101 | dining tier steps',OAK,-18.5,15.37+i*.30,
              PEAK-.314,5.2,.3,.31-i*.15)
    frontage('Peak 101',PEAK-.32,PEAK+3.69)
    ceiling('Peak 101 | mirror-polished champagne ceiling', main.difference(atrium),
            PEAK+3.62,['#c9ad86','#bda581','#c8b292','#c2ad8e'])
    for x in (-35,-31,-27,-23,-19,-15,-11,-7,-3,1):
        for y in (18.4,22.6):
            table(x,y,PEAK-.314,4 if y==18.4 else 2)
    for x in (-38,-19,-15,-3,1):
        table(x,10.7,PEAK+.006,4)
    # Banquettes and bronze mesh room divider.
    for x in (-19,-15,-3,1):
        bench('Peak 101 | upholstered lounge banquettes',x,8.65,PEAK,2.85)
        block('Peak 101 | mohair banquette back',BLUE,x,8.42,PEAK+.43,2.87,.23,.48)
    for x in (-38.5,-36.6,-20.3,-18.4):
        for j in range(49):
            px=x-.9+j*.037
            bar('Peak 101 | woven bronze privacy screens',GOLD,(px,5.93,PEAK+.16),
                (px,5.93,PEAK+3.55),.014)
        for h in np.arange(.16,3.55,.077):
            bar('Peak 101 | woven bronze privacy screens','#9b7853',
                (x-.9,5.947,PEAK+h),(x+.88,5.947,PEAK+h),.013)
    # Low-relief curved marble bar, ribbing, stools and illuminated bottle display.
    cx,cy=-2.2,1.0
    arc=np.linspace(.16,math.pi-.16,41)
    def p(radius,a):
        return cx+radius*math.cos(a),cy+radius*math.sin(a)
    def band(inner,outer):
        return Polygon([p(outer,a) for a in arc]+[p(inner,a) for a in arc[::-1]])
    solid('Peak 101 | curved grey marble bar', '#777779',band(3.9,4.56),PEAK,PEAK+1.06)
    solid('Peak 101 | curved grey marble bar top','#a2a09c',band(3.83,4.67),PEAK+1.06,PEAK+1.14)
    for a in np.linspace(.18, math.pi-.18, 124):
        block('Peak 101 | fluted marble bar front','#8c8a86',*p(4.555,a),PEAK+.15,.047,.052,.89,a)
    for a in np.linspace(.25,math.pi-.25,11):
        stool('Peak 101 | cocktail bar stools',*p(5.26,a),PEAK)
    for h in (.98,1.36,1.74,2.12):
        block('Peak 101 | illuminated back-bar shelving',GOLD,cx,.27,PEAK+h,5.8,.31,.057)
        block('Peak 101 | illuminated back-bar shelving',LIGHT,cx,.436,PEAK+h+.007,5.72,.02,.028)
        for x in np.linspace(cx-2.65,cx+2.5,21):
            bottles('Peak 101 | back-bar bottles',x,.29,PEAK+h+.058)
    block('Peak 101 | bronze bar back wall','#695743',cx,.05,PEAK,6.15,.14,2.68)
    # A low ribbon of suspended, staggered Lasvit-inspired glass droplets.
    for i in range(216):
        x=-36+i*.163
        y=19.75+1.11*math.sin(i*.091)+(i%3-1)*.48
        h=PEAK+2.42+.34*math.sin(i*.22)+RNG.uniform(0,.31)
        bar('Peak 101 | chandelier suspension wires',GOLD,(x,y,h),(x,y,PEAK+3.61),.009)
        round_part('Peak 101 | chandelier glass droplets',
                   RNG.choice(['#f9dcaa','#dbbd94','#e6d4be','#ffe9bf']),
                   x,y,h-.14,[(0,.02),(.04,.059),(.135,.071),(.23,.038),(.27,.015)],10)


def world(points):
    xyz = np.array(points,dtype=float)
    xyz[:, :2] = xyz[:, :2] @ ROT + CENTER
    return xyz.round(4)


def records():
    for (name,color),(points,triangles) in MESH.items():
        xyz,inverse=np.unique(world(points),axis=0,return_inverse=True)
        faces=inverse[np.asarray(triangles)]
        a,b,c=xyz[faces].transpose(1,0,2)
        faces=faces[np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-8]
        for chunk in np.array_split(faces, max(1, math.ceil(len(faces)/8000))):
            if not len(chunk):
                continue
            used, ids=np.unique(chunk.ravel(),return_inverse=True)
            yield [name,color,xyz[used].tolist(),ids.reshape(-1,3).tolist()]


def write():
    outdoor()
    before_indoor = mesh_counts()
    peak(*observation())
    reflected_geometry(before_indoor, lambda x,y: (x,INDOOR_Y-y))
    cameras=[
        ('Edge 100 | panorama and Skyline Bar', (-12.3,20.8,Z+1.67),(-27,17.7,Z+1.68),77),
        ('Edge 100 | Reflections from the gallery', (-28.5,17.25,Z+1.66),(-28.5,8.75,Z+3.25),77),
        ('Edge 100 | grand stair', (-5.65,1.6,Z+1.65),(-9.45,8.25,Z+3.1),72),
        ('Edge 100 | glass floor and Eastern Point', (21.1,34.1,Z+1.67),(22,23.3,Z+.92),81),
        ('Peak 101 | dining room and chandelier', (-20.3,15.0,PEAK+1.64),(-31,21.1,PEAK+1.8),76),
        ('Peak 101 | cocktail bar', (-2.15,8.75,PEAK+1.69),(-2.2,3.4,PEAK+1.25),73),
    ]
    with (HERE/'edge.jsonl').open('wb') as file:
        for record in records():
            file.write(orjson.dumps(record,option=orjson.OPT_APPEND_NEWLINE))
    camera_records=[]
    for name,eye,target,fov in cameras:
        if 'Eastern Point' not in name:
            eye,target = [(x,INDOOR_Y-y,z) for x,y,z in (eye,target)]
        camera_records.append([name,*world([eye,target]).tolist(),fov])
    (HERE/'cameras.json').write_bytes(orjson.dumps(camera_records,option=orjson.OPT_INDENT_2)+b'\n')


def validate():
    total_faces=total_vertices=count=max_vertices=0
    bounds=[]
    with (HERE/'edge.jsonl').open('rb') as file:
        for line in file:
            name,color,vertices,faces=orjson.loads(line)
            v,f=np.asarray(vertices),np.asarray(faces)
            assert name and re.fullmatch(r'#[0-9a-f]{6}', color)
            assert v.ndim == f.ndim == 2 and v.shape[1] == f.shape[1] == 3
            assert np.isfinite(v).all() and 0<len(v)<=24000 and len(f)>0
            assert np.issubdtype(f.dtype,np.integer) and f.min()==0 and f.max()==len(v)-1
            a,b,c=v[f].transpose(1,0,2)
            assert (np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-8).all()
            total_faces+=len(f)
            total_vertices+=len(v)
            max_vertices=max(max_vertices,len(v))
            count+=1
            bounds.append((v.min(axis=0),v.max(axis=0)))
    assert 30000<=total_faces<=220000
    cams=orjson.loads((HERE/'cameras.json').read_bytes())
    assert len(cams)>=3 and all(len(e)==len(t)==3 and e!=t and 0<f<180 for _,e,t,f in cams)
    assert np.isfinite([[e,t] for _,e,t,_ in cams]).all()
    print(f'{count} records, {total_vertices} vertices, {total_faces} triangles, '
          f'{max_vertices} vertices in largest record')
    print(np.array(bounds)[:,0].min(axis=0), np.array(bounds)[:,1].max(axis=0))
    print(f'{len(cams)} cameras, floor Z={Z:.3f}, Peak Z={PEAK:.3f}')


if __name__ == '__main__':
    write()
    validate()
