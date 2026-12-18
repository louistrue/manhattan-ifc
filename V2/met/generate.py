"""Build the Met interior for Manhattan V2, without modifying the shared database."""
import math
from collections import defaultdict
from pathlib import Path
import sqlite3
import sys

import numpy as np
import orjson
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
import relief
from layout import rooms

SCALE = 0.475
HEADING = 61.4
ORIGIN = np.array([2500., -210.])
ANCHOR = (370., 1058.)
SHELL = 'blocks-40160'
ANGLE = math.radians(HEADING)
U = np.array([math.cos(ANGLE), math.sin(ANGLE)])
V = np.array([-U[1], U[0]])
mesh = defaultdict(lambda: ([], []))


def xy(x, y):
    return ORIGIN + (-17 + (x - ANCHOR[0]) * SCALE) * U + (-45 + (ANCHOR[1] - y) * SCALE) * V


def plan(points):
    axes = (points - ORIGIN) @ np.array([U, V]).T
    return np.column_stack((ANCHOR[0] + (axes[:, 0] + 17) / SCALE,
                            ANCHOR[1] - (axes[:, 1] + 45) / SCALE))


def face(name, color, *points):
    if len(set(points)) != len(points):
        raise ValueError((name, points))
    vertices, triangles = mesh[name, color]
    offset = len(vertices)
    vertices.extend(points)
    triangles.extend((offset, offset + index, offset + index + 1)
                     for index in range(1, len(points) - 1))


def solid(name, color, shape, low, high, caps=True):
    if shape.is_empty:
        return
    if shape.geom_type != 'Polygon':
        for polygon in shape.geoms:
            if polygon.geom_type in ('Polygon', 'MultiPolygon'):
                solid(name, color, polygon, low, high, caps)
        return
    if caps:
        for tri in constrained_delaunay_triangles(shape).geoms:
            points = list(tri.exterior.coords)[:-1]
            if tri.exterior.is_ccw:
                points.reverse()
            face(name, color, *((x, y, high) for x, y in points))
            face(name, color, *((x, y, low) for x, y in reversed(points)))
    for index, ring in enumerate((shape.exterior, *shape.interiors)):
        points = list(ring.coords)
        if ring.is_ccw == (index == 0):
            points.reverse()
        for a, b in zip(points, points[1:]):
            face(name, color, (*a, low), (*b, low), (*b, high), (*a, high))


def block(name, color, x0, y0, x1, y1, low, high):
    solid(name, color, box(x0, y0, x1, y1), low, high)


def beam(name, color, a, b, width, depth=None):
    if depth is None:
        depth = width * SCALE
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = math.hypot(dx, dy)
    if length < 1e-8:
        return
    ox, oy = -dy*width/(2*length), dx*width/(2*length)
    corners = [(a[0]-ox,a[1]-oy,a[2]),(b[0]-ox,b[1]-oy,b[2]),
               (b[0]+ox,b[1]+oy,b[2]),(a[0]+ox,a[1]+oy,a[2])]
    top = [(x, y, z + depth) for x,y,z in corners]
    face(name,color,*corners)
    face(name,color,*reversed(top))
    for i in range(4):
        j = (i+1) % 4
        face(name,color,corners[j],corners[i],top[i],top[j])


def lathe(name, color, x, y, profile, count=24):
    rings = [[(x + radius * math.cos(angle), y + radius * math.sin(angle), z)
              for angle in np.arange(count) * 2 * math.pi / count] for radius,z in profile]
    for low, high in zip(rings, rings[1:]):
        for i in range(count):
            j = (i+1) % count
            face(name,color,low[i],high[i],high[j],low[j])
    face(name,color,*rings[0])
    face(name,color,*reversed(rings[-1]))


def shell_footprint():
    with sqlite3.connect(f'file:{ROOT / "V2/Manhattan.sqlite"}?mode=ro', uri=True) as db:
        packet, = db.execute('select packet from geometry where key=?',(SHELL,)).fetchone()
    _, key, _, _, vertices, faces = orjson.loads(packet)
    assert key == SHELL
    coords = plan(np.array(vertices).reshape(-1,3)[:,:2])
    triangles = (Polygon(coords[ids]) for ids in np.array(faces).reshape(-1,3))
    return unary_union([triangle for triangle in triangles if triangle.area > 0.04])


PALETTE = {
    'Greek and Roman': ('#ddd0b7','#eee6d7'),
    'Egyptian Art': ('#cbb598','#e4d6bb'),
    'Arms and Armor': ('#bba487','#d2c2a6'),
    'Medieval Art': ('#ad9e87','#bdaf97'),
    'Michael C. Rockefeller Wing': ('#c8b299','#e1d4c4'),
    'European Sculpture and Decorative Arts': ('#ae9177','#d6c6ae'),
    'American Wing': ('#b89b79','#e8dbc5'),
    'Robert Lehman Collection': ('#b09a80','#e1cfb6'),
    'Modern and Contemporary': ('#d4c2a8','#f0eae1'),
    'European Paintings': ('#a88769','#ac8577'),
    '19th- and Early 20th-Century European Paintings and Sculpture': ('#b89a7b','#b8b6a1'),
    'Islamic Art': ('#c4aa8b','#e0c6a9'),
    'Asian Art': ('#b8a786','#ddd0ad'),
}
HALL = 'Met | Great Hall'
STAIR = 'Met | Grand Staircase'
DENDUR = 'Met | 131 Temple of Dendur'
STONE = '#e2d1b3'
TRIM = '#f0e2c7'
DARK = '#b8a283'
METAL = '#655c50'
GLASS = '#89a8ad'


def galleries(footprint, floor):
    edges = defaultdict(list)
    layout = rooms()
    for level, wing, label, shape in layout:
        name = f'Met | Floor {level} | {wing} | {label}'
        floor_color, wall_color = PALETTE.get(wing, ('#c6b6a2','#ded2bd'))
        z = floor[level]
        if label.startswith('950–962'):
            court = Polygon([(370,695),(399,722),(370,751),(341,722)])
            shape = shape.difference(court)
            solid(name + ' | sunken court', floor_color, court, z-1.7, z-1.5)
        clipped = shape.intersection(footprint)
        solid(name + ' | floor', floor_color, clipped, z-0.22, z)
        inner = clipped.buffer(-0.65, join_style=2)
        if not inner.is_empty:
            border = inner.difference(inner.buffer(-0.22, join_style=2))
            solid(name + ' | floor inlay', '#e4d6bd', border, z, z+0.009)
        for ring in (shape.exterior, *shape.interiors):
            for a,b in zip(list(ring.coords), list(ring.coords)[1:]):
                if a[0] == b[0]:
                    edges[level, 0, a[0]].append((min(a[1],b[1]),max(a[1],b[1]),name,wall_color))
                elif a[1] == b[1]:
                    edges[level, 1, a[1]].append((min(a[0],b[0]),max(a[0],b[0]),name,wall_color))
                else:
                    partition(name, wall_color, a,b,z,4.5,0,footprint)

    for (level, axis, coordinate), entries in edges.items():
        divisions = sorted({point for row in entries for point in row[:2]})
        for start, end in zip(divisions,divisions[1:]):
            members = [row for row in entries if row[0] <= start and row[1] >= end]
            if not members:
                continue
            start_edge, end_edge, name, color = members[0]
            mid = (start+end)/2
            # Shared partitions gain a single open portal. Selected gallery edges
            # beside public circulation also gain one centered entrance.
            exterior_portal = end-start >= 12 and abs(mid - (start_edge+end_edge)/2) < 4
            doorway = min(5.6, 0.5*(end-start)) if end-start >= 5 and (
                len(members) >= 2 or exterior_portal) else 0
            a,b = ((coordinate,start),(coordinate,end)) if axis == 0 else (
                (start,coordinate),(end,coordinate))
            ceiling = 5.1 if any(key in name for key in ('Court','305 |','354 |','199 |')) else 3.8
            partition(name,color,a,b,floor[level],ceiling,doorway,footprint)
    return len(layout)


def partition(name, color, a,b,z,height,opening,footprint):
    line = LineString([a,b])
    length = line.length
    if opening:
        center = length/2
        jamb_a = line.interpolate(center-opening/2).coords[0]
        jamb_b = line.interpolate(center+opening/2).coords[0]
        spans = [(a,jamb_a,z),(jamb_b,b,z),(jamb_a,jamb_b,z+2.65)]
    else:
        spans = [(a,b,z)]
    for left,right,base in spans:
        area = LineString([left,right]).buffer(0.34,cap_style=2).intersection(footprint)
        solid(name + ' | partitions',color,area,base,z+height)
        if base == z:
            plinth = LineString([left,right]).buffer(0.45,cap_style=2).intersection(footprint)
            solid(name + ' | plinths','#b4a58f',plinth,z,z+0.15)


def column(name, x, y, z, height, radius, color=STONE):
    block(name + ' | plinths',DARK,x-radius*1.46,y-radius*1.46,x+radius*1.46,y+radius*1.46,z,z+0.34)
    profile = [(1.24,0.34),(1.28,0.48),(1.11,0.59),(1.00,0.78),
               (1.,0.95),(0.9,height*0.57),(0.78,height-0.70),(0.91,height-0.59),
               (1.04,height-0.34),(1.26,height-0.12),(1.26,height)]
    lathe(name + ' | columns',color,x,y,[(radius*r,z+h) for r,h in profile])
    block(name + ' | abaci',TRIM,x-radius*1.4,y-radius*1.4,x+radius*1.4,y+radius*1.4,
          z+height,z+height+0.20)


def arch(name, center, along_x, depth, radius, rise, spring):
    for index in range(24):
        section = []
        for r,extra in [(radius,0),(radius+1.15,0.60)]:
            for j in [index,index+1]:
                angle = math.pi*j/24
                section.append((r*math.cos(angle),spring+(rise+extra)*math.sin(angle)))
        (s0,z0),(s1,z1),(s2,z2),(s3,z3) = section
        color = TRIM if index % 5 == 0 else STONE
        def p(s,z,d):
            x,y = center
            return (x+s,y+d,z) if along_x else (x+d,y+s,z)
        a,b,c,d = [p(s,z,-depth/2) for s,z in [(s0,z0),(s1,z1),(s3,z3),(s2,z2)]]
        e,f,g,h = [p(s,z, depth/2) for s,z in [(s0,z0),(s1,z1),(s3,z3),(s2,z2)]]
        for quad in [(a,b,c,d),(h,g,f,e),(b,a,e,f),(d,c,g,h)]:
            face(name,color,*quad)
    for sign in (-1,1):
        left = -radius-1.15 if sign == -1 else radius
        right = left+1.15
        corners = [p(left,spring,-depth/2),p(right,spring,-depth/2),
                   p(right,spring,depth/2),p(left,spring,depth/2)]
        face(name,STONE,*corners)


def dome(x, y, z, rx, ry, rise):
    name = HALL + ' | coffered saucer domes'
    steps, segments = 9, 64
    rings = []
    for r in np.linspace(0.15,1.,steps+1):
        rings.append([(x+rx*r*math.cos(a),y+ry*r*math.sin(a),
                       z+rise*(1-r*r)**0.63) for a in np.arange(segments)*2*math.pi/segments])
    for i in range(steps):
        for j in range(segments):
            k = (j+1)%segments
            shade = '#e7dbc4' if (i+j)%2 else '#dfd0b3'
            face(name,shade,rings[i][j],rings[i+1][j],rings[i+1][k],rings[i][k])
    for r,ring in enumerate(rings):
        if r not in (0,2,5,8,9):
            continue
        for j in range(segments):
            beam(HALL+' | dome mouldings','#f1e4ca',ring[j],ring[(j+1)%segments],0.32,0.09)
    solid(HALL+' | oculus glazing','#b6c6c8',Polygon([(px,py) for px,py,_ in rings[0]]),
          rings[0][0][2]+0.10, rings[0][0][2]+0.16)


def hall(z, upper, footprint, sidewalk):
    solid(HALL+' | limestone floor','#d6c7ae',box(305,988,433,1054).intersection(footprint),z-0.25,z)
    for left,right in [(308,346),(350,390),(394,430)]:
        outer = box(left,994,right,1049)
        inlay = outer.difference(outer.buffer(-1.0,join_style=2))
        solid(HALL+' | yellow marble bands','#b39a62',inlay,z,z+0.014)
        inner = outer.buffer(-2.15,join_style=2)
        solid(HALL+' | marble aggregate','#ded1bc',inner,z,z+0.006)
    for x in (307,348,392,432):
        for y in (998,1042):
            block(HALL+' | masonry piers',STONE,x-2.9,y-3,x+2.9,y+3,z,z+11.6)
            column(HALL,x,y+(3.3 if y==998 else -3.3),z,8.8,1.68)
    for x in (328,370,412):
        arch(HALL+' | springing arches',(x,998),True,2.5,18.5,6.7,z+11.6)
        arch(HALL+' | springing arches',(x,1042),True,2.5,18.5,6.7,z+11.6)
        dome(x,1020,z+18.1,20.2,21.9,6.0)
    for x in (348,392):
        arch(HALL+' | cross arches',(x,1020),False,2.4,21,6.8,z+11.6)
    for a,b in [(307,332),(335,350),(390,405),(408,431)]:
        block(HALL+' | balcony walk',STONE,a,989,b,998,upper-0.36,upper)
        beam(HALL+' | balcony coping',TRIM,(a,998,upper+1),(b,998,upper+1),0.6,0.16)
        for x in np.arange(a+1,b,1.35):
            block(HALL+' | balcony balusters',TRIM,x-0.18,997.7,x+0.18,998.3,upper,upper+1)
    # Portal marker and public Fifth Avenue approach.
    steps = 21
    for i in range(steps):
        y = 1085 - (1085-1053)*i/steps
        depth = (1085-1053)/steps
        high = sidewalk+(z-sidewalk)*(i+1)/steps
        inset = i*0.18
        block(HALL+' | Fifth Avenue stair and landing',STONE,326+inset,y-depth,414-inset,y,sidewalk-0.15,high)
    # Main interior stairs rise away from Fifth Avenue to the second-floor landing.
    staircase(z,upper)


def staircase(z, upper):
    block(STAIR+' | lower landing',STONE,355,976,385,992,z-0.24,z)
    count = 38
    y = 978.0
    for i in range(count):
        depth = 0.92
        step_z = z+(upper-z)*(i+1)/count
        block(STAIR+' | treads',STONE,358,y-depth,382,y,z-0.14,step_z)
        block(STAIR+' | nosings',TRIM,357.8,y-0.13,382.2,y+0.14,step_z-0.10,step_z)
        y -= depth
    block(STAIR+' | upper landing',STONE,352,930,388,y,upper-0.34,upper)
    block(STAIR+' | upper gallery connection',STONE,348,918,392,930,upper-0.31,upper)
    for x in (356.5,383.5):
        beam(STAIR+' | sloping stone balustrade',TRIM,(x,978,z+0.96),(x,y,upper+0.96),1.38,0.22)
        for fraction in np.linspace(0,1,25):
            p = 978 + (y-978)*fraction
            h = z + (upper-z)*fraction
            block(STAIR+' | balusters',DARK,x-0.35,p-0.35,x+0.35,p+0.35,h,h+1.02)
    for x in (354,386):
        for y,p in ((979,z),(943,upper),(928,upper)):
            column(STAIR,x,y,p,5.85,1.22)


def dendur(z):
    # Clear-span gallery. The sloping park-facing grid is open between mullions.
    name = DENDUR
    pool = Polygon([(622,937),(635,948),(673,948),(680,937),(680,964),(621,964)])
    solid(name+' | terrazzo walking surface','#c3bca8',box(616,855,687,974).difference(pool),z-0.35,z)
    solid(name+' | reflecting pool','#536f70',pool,z-0.25,z-0.16)
    solid(name+' | pool coping','#a49b85',pool.buffer(0.55,join_style=2).difference(pool),z-0.16,z+0.09)
    block(name+' | stone sidewall','#bcb299',685,856,687,974,z,z+16.2)
    for y in (856,973):
        for a,b in ([(616,687)] if y==856 else [(616,623),(665,687)]):
            block(name+' | stone end walls','#c4b99f',a,y,b,y+0.85,z,z+16.2)
    for x in np.linspace(616,685,15):
        beam(name+' | sloped glazing rafters',GLASS,(x,856,z+0.45),(x,869,z+16.2),0.72,0.33)
        beam(name+' | ceiling rafters','#b6b6a8',(x,869,z+16.2),(x,973,z+16.2),0.65,0.23)
    for fraction in np.linspace(0,1,11):
        y = 856+13*fraction
        h = z+0.45+15.75*fraction
        beam(name+' | glazing transoms',GLASS,(616,y,h),(685,y,h),0.58,0.19)
    for y in range(872,974,7):
        beam(name+' | ceiling grid','#ccd2c6',(616,y,z+16.22),(685,y,z+16.22),0.72,0.20)
    block(name+' | granite platform','#a0957f',629,870,673,937,z,z+0.76)
    for i in range(4):
        block(name+' | platform steps','#b1a68c',638,937+i*0.64,665,937+(i+1)*0.64,
              z,z+0.66-0.15*i)
    base = z+0.76
    sandstone = '#b9976d'
    block(name+' | temple plinth','#aa8963',640,877,664,909,base,base+0.44)
    for a,b in [(640,643),(661,664)]:
        block(name+' | temple masonry',sandstone,a,877,b,900,base+0.44,base+4.5)
    block(name+' | sanctuary rear',sandstone,643,877,661,880,base+0.44,base+4.5)
    for y in (887,897):
        for a,b in [(643,650),(654,661)]:
            block(name+' | chamber partitions',sandstone,a,y,b,y+1.6,base+0.44,base+4.5)
        block(name+' | chamber lintels',sandstone,650,y,654,y+1.6,base+3,base+4.5)
    for x in (644,660):
        lathe(name+' | pronaos sandstone columns',sandstone,x,907,
              [(1.5,base+0.4),(1.3,base+0.65),(1.1,base+3.45),(1.28,base+3.7),
               (1.85,base+4.27),(1.85,base+4.50)])
    block(name+' | surviving screen wall',sandstone,640,906,644,907.5,base+0.44,base+2.15)
    for i in range(3):
        inset = -0.45*i
        block(name+' | temple cornice','#c7a77c',640+inset,876+inset,664-inset,909-inset,
              base+4.5+i*0.23,base+4.73+i*0.23)
    for x0,x1 in ((643,648.8),(655.2,661)):
        for i in range(8):
            retreat = i*0.10
            block(name+' | gateway masonry',sandstone if i%2==0 else '#bf9e73',
                  x0+retreat,922+retreat*0.35,x1-retreat*0.55,927-retreat*0.35,
                  base+i*0.53,base+(i+1)*0.53)
    block(name+' | gateway lintel','#c4a077',643.5,922.2,660.5,926.8,base+3.51,base+4.37)
    for i in range(3):
        inset = i*0.38
        block(name+' | gateway cavetto','#caad86',643.7-inset,922-inset,660.3+inset,927+inset,
              base+4.37+i*0.21,base+4.58+i*0.21)
    for x in (628,676):
        block(name+' | granite revetment','#8d8170',x,870,x+2.1,898,z,z+1.30)


def courts(floor):
    z, upper = floor[1], floor[2]
    for title, limits, height, columns in (
        ('162 | Leon Levy and Shelby White Court',(75,991,159,1053),11.5,True),
        ('700 | Charles Engelhard Court',(486,773,568,842),15.4,True),
        ('548 | Petrie Sculpture Court',(233,851,259,914),10.3,False),
    ):
        name = 'Met | '+title
        x0,y0,x1,y1 = limits
        for x in np.linspace(x0+2,x1-2,9):
            beam(name+' | skylight ribs','#d2d4cd',(x,y0,z+height),(x,y1,z+height),0.65,0.26)
        for y in np.linspace(y0,y1,7):
            beam(name+' | skylight bars','#bdc7c4',(x0,y,z+height),(x1,y,z+height),0.46,0.22)
        if columns:
            for x in np.linspace(x0+5,x1-5,7):
                for y in (y0+4.5,y1-4.5):
                    column(name,x,y,z,5.8,0.89)
            for y in (y0+4.5,y1-4.5):
                beam(name+' | entablature',STONE,(x0+4,y,z+6),(x1-4,y,z+6),3.2,0.58)
    name = 'Met | 153 Jaharis Gallery'
    # Overhead ribs leave the long barrel vault open in the cutaway.
    for x in np.linspace(166,300,12):
        arch(name+' | coffer vault ribs',(x,1021.5),False,0.58,8.3,2.55,z+3.94)
    name = 'Met | 305 Medieval Sculpture Hall'
    for y in (814,837,860,887):
        for x in (343,395):
            column(name,x,y,z,6.0,1.05)
        arch(name+' | transverse arches',(369,y),True,1.15,24,4.35,z+6.2)
    for x in np.linspace(353,386,17):
        block(name+' | screen ironwork',METAL,x-0.13,819,x+0.13,819.52,z+0.28,z+4.1)
    for h in (0.38,1.65,3.1,3.82):
        beam(name+' | screen rails',METAL,(352,819,z+h),(387,819,z+h),0.74,0.14)
    name = 'Met | 217 Astor Court'
    block(name+' | limestone edging','#c8bea9',603,391+628,635,399+628,upper,upper+0.10)
    for x in (599,639):
        for y in (385,404):
            column(name,x,y+628,upper,3.1,0.60,'#926850')
    for y in (384,404):
        beam(name+' | timber lintel','#725044',(598,y+628,upper+3.2),(640,y+628,upper+3.2),1.35,0.28)
    name = 'Met | Robert Lehman Collection'
    ring = [(370,695),(399,722),(370,751),(341,722)]
    for a,b in zip(ring,ring[1:]+ring[:1]):
        beam(name+' | court handrail',METAL,(*a,z+0.9),(*b,z+0.9),0.45,0.08)
        for x,y in [((a[0]*(8-i)+b[0]*i)/8,(a[1]*(8-i)+b[1]*i)/8) for i in range(8)]:
            block(name+' | court balusters',METAL,x-0.18,y-0.18,x+0.18,y+0.18,z,z+0.9)
    # Gallery circulation bridges inferred between traces.
    block('Met | second floor gallery cross-aisle','#d8c5a9',178,982,350,1002,upper-0.24,upper-0.012)
    block('Met | second floor stair approach','#d8c5a9',350,917,389,930,upper-0.24,upper-0.012)
    block('Met | west side of Grand Staircase','#d8c5a9',346,948,355,988,z-0.23,z)
    block('Met | east side of Grand Staircase','#d8c5a9',385,948,391,990,z-0.23,z)


CAMERAS = {
    'Great Hall looking toward the Grand Staircase': ((370,1046,1,1.66),(370,972,1,7.0)),
    'Grand Stair looking up from its foot': ((370,985,1,1.66),(370,933,2,1.65)),
    'Dendur looking across the pool toward the temple': ((653,969,1,1.67),(652,902,1,3.15)),
    'Roman Court from the southeast corner': ((148,1047,1,1.65),(111,1014,1,4.8)),
    'American Wing court from the south': ((558,835,1,1.65),(517,802,1,6.3)),
    'European Paintings middle galleries': ((349,245+628,2,1.65),(379,215+628,2,1.65)),
    'Dollhouse above Fifth Avenue': ((534,1250,1,133),(363,912,1,8.8)),
}


def write_mesh(target):
    triangles = 0
    records = 0
    with target.open('wb') as file:
        for (name,color), (vertices,faces) in mesh.items():
            # Construction helpers own vertices per face. Ordinary records are
            # below the cutoff; the remap also handles future larger objects.
            batch_vertices, batch_faces, remap = [], [], {}
            part = 0

            def flush():
                nonlocal part, records, triangles
                part += 1
                records += 1
                triangles += len(batch_faces)
                label = name if part == 1 else f'{name} | part {part}'
                file.write(orjson.dumps([label,color,batch_vertices,batch_faces])+b'\n')
                batch_vertices.clear()
                batch_faces.clear()
                remap.clear()

            coordinates = np.array(vertices)
            world = np.empty_like(coordinates)
            world[:, :2] = (ORIGIN + (-17 + (coordinates[:, 0:1] - ANCHOR[0]) * SCALE) * U
                            + (-45 + (ANCHOR[1] - coordinates[:, 1:2]) * SCALE) * V)
            world[:, 2] = coordinates[:, 2]
            world = world.round(4)
            indices = np.array(faces)
            a, b, c = world[indices].transpose(1, 0, 2)
            valid = np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-9
            for face_indices in indices[valid].tolist():
                if len(batch_vertices)+3 > 30000:
                    flush()
                for index in face_indices:
                    if index not in remap:
                        remap[index] = len(batch_vertices)
                        batch_vertices.append(world[index].tolist())
                batch_faces.append([remap[index] for index in face_indices])
            if batch_faces:
                flush()
    assert triangles <= 380000, triangles
    return records, triangles


def main():
    relief.grid[:] = np.load(ROOT / 'grade.npy')
    sidewalk = float(relief.elev(xy(370,1085)[None])[0])
    lower = round(sidewalk+3.45,2)
    floor = {1:lower,2:lower+6.70}
    footprint = shell_footprint().buffer(-0.35 / SCALE)
    count = galleries(footprint, floor)
    hall(lower, floor[2], footprint, sidewalk)
    dendur(lower)
    courts(floor)
    pending = HERE / 'met.jsonl.part'
    records, triangles = write_mesh(pending)
    pending.replace(HERE / 'met.jsonl')
    print(f'{count} mapped rooms/room groups; {records} records; {triangles} triangles')
    print(f'sidewalk={sidewalk:.3f}, floor1={lower:.2f}, floor2={floor[2]:.2f}')
    for name, pair in CAMERAS.items():
        def point(x,y,level,offset):
            return [round(float(k),2) for k in (*xy(x,y), floor[level]+offset)]
        print(f'{name}: {point(*pair[0])} -> {point(*pair[1])}')


if __name__ == '__main__':
    main()
