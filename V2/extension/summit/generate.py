#!/usr/bin/env python3
"""Build the SUMMIT observation levels in the Manhattan city mesh frame."""
from collections import defaultdict
from math import ceil, cos, pi, sin
import os
from pathlib import Path
import random
import sqlite3
import sys

sys.dont_write_bytecode = True
os.environ['OPENBLAS_NUM_THREADS'] = '1'

import numpy as np
import orjson
from shapely import constrained_delaunay_triangles, orient_polygons
from shapely.geometry import Point, Polygon, box as rectangle
from shapely.ops import unary_union

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
rng = random.Random(91293)
mesh = defaultdict(list)
cameras = []

WHITE = '#eae7e4'
METAL = '#a7b7c5'
JOINT = '#495562'
WOOD = '#ba8f65'
TIMBER = '#805d45'
PALE = '#d6c3ac'
DARK = '#2b3039'
F1, F2, F3 = 319.8, 326.136, 332.232


def register():
    sys.path.insert(0, str(ROOT))
    previous = Path.cwd()
    try:
        os.chdir(ROOT)
        import relief
        import towers
        name = 'One Vanderbilt'
        source = orjson.loads(Path('towers-footprints.json').read_bytes())
        tower = towers.Tower(name, source[name])
        anchor = tower.center - towers.ORIGIN
        relief.grid[:] = np.load('grade.npy')
        grade = round(float(relief.elev(anchor[None, :])[0]), 3)
        with sqlite3.connect(f'file:{ROOT / "V2/Manhattan.sqlite"}?mode=ro', uri=True) as db:
            rows = db.execute('SELECT x,y,packet FROM geometry WHERE layer=? AND name=?',
                              ('towers', name)).fetchall()
        assert rows, 'One Vanderbilt missing from shared tower layer'
        for x, y, _ in rows:
            np.testing.assert_allclose([x, y], anchor, atol=.003, rtol=0)
        packet = next(orjson.loads(blob) for _, _, blob in rows
                      if orjson.loads(blob)[1] == 'towers-46')
        vertices = np.asarray(packet[4])
        vertices = vertices[(vertices[:, 2] >= grade + 301.999) &
                            (vertices[:, 2] <= grade + 327.001)]
        np.testing.assert_allclose(vertices[:, 2].max(), grade + 327, atol=.002, rtol=0)
        local = (vertices[:, :2] - anchor) @ tower.rotation.T
        np.testing.assert_allclose([local.min(0), local.max(0)],
                                   [[-12, -13.5], [16, 5.5]], atol=.002, rtol=0)
        return anchor, tower.rotation, grade
    finally:
        os.chdir(previous)


def add(name, color, vertices, faces):
    pieces = mesh[name, color]
    if not pieces or len(pieces[-1][0]) + len(vertices) > 24000:
        pieces.append(([], []))
    points, triangles = pieces[-1]
    start = len(points)
    points.extend(vertices)
    triangles.extend(tuple(start + i for i in face) for face in faces)


def quad(n, c, a, b, d, e):
    add(n, c, [a, b, d, e], [(0, 1, 2), (0, 2, 3)])


def box(n, c, x0, y0, x1, y1, z0, z1):
    if x1 <= x0 or y1 <= y0 or z1 <= z0:
        raise ValueError((n, x0, y0, x1, y1, z0, z1))
    v = [(x, y, z) for z in (z0, z1)
         for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
    add(n, c, v, [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7),
                  (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5),
                  (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])


def profile(n, c, shape, z, down=False):
    if shape.is_empty:
        return
    for tri in orient_polygons(constrained_delaunay_triangles(shape)).geoms:
        xy = list(tri.exterior.coords)[:3]
        add(n, c, [(x, y, z) for x, y in xy], [(0, 2, 1) if down else (0, 1, 2)])


def slab(n, c, shape, z, thickness=.18):
    profile(n, c, shape, z)
    profile(n, c, shape, z - thickness, down=True)
    for p in [shape] if shape.geom_type == 'Polygon' else shape.geoms:
        p = orient_polygons(p)
        for ring in (p.exterior, *p.interiors):
            xy = list(ring.coords)
            for (x, y), (u, v) in zip(xy, xy[1:]):
                quad(n, c, (x, y, z-thickness), (u, v, z-thickness),
                     (u, v, z), (x, y, z))


def tiled(n, shape, z, palette, pitch=1.22, down=False):
    profile(n + ' • joints', JOINT, shape, z + (.018 if down else -.018), down)
    x0, y0, x1, y1 = shape.bounds
    for i in range(int(x0//pitch), ceil(x1/pitch)):
        for j in range(int(y0//pitch), ceil(y1/pitch)):
            cell = rectangle(i*pitch+.012, j*pitch+.012,
                             (i+1)*pitch-.012, (j+1)*pitch-.012)
            panel = shape.intersection(cell)
            if panel.area > .00005:
                profile(n, palette[(3*i+7*j+i*j) % len(palette)], panel, z, down)


def walls(n, color, path, z, height, width=.13):
    for a, b in zip(path, path[1:]):
        x, y = a
        u, v = b
        dx, dy = u-x, v-y
        length = (dx*dx+dy*dy)**.5
        nx, ny = -dy*width/(2*length), dx*width/(2*length)
        slab(n, color, Polygon([(x+nx,y+ny),(x-nx,y-ny),(u-nx,v-ny),(u+nx,v+ny)]),
             z+height, height)


def beam(n, c, a, b, width, depth, z):
    walls(n, c, [a, b], z, depth, width)


def glazing(n, a, b, z, h, pitch=1.6, open_bays=()):
    x, y = a
    dx, dy = b[0]-x, b[1]-y
    count = ceil((dx*dx+dy*dy)**.5/pitch)
    point = lambda f: (x+dx*f, y+dy*f)
    for i in range(count):
        u, v = point(i/count)
        box(n+' • mullions', METAL, u-.036,v-.036,u+.036,v+.036,z,z+h)
        if i not in open_bays:
            beam(n+' • sill', METAL, point(i/count), point((i+1)/count), .085, .07, z)
    box(n+' • mullions', METAL, b[0]-.036,b[1]-.036,b[0]+.036,b[1]+.036,z,z+h)
    beam(n+' • head', METAL, a,b,.085,.085,z+h-.085)


def ring(n, c, x, y, r0, r1, z, height, steps=64, start=0, end=2*pi):
    angles = [start + (end-start)*i/steps for i in range(steps+1)]
    if abs(end-start-2*pi) < 1e-8:
        annulus = Point(x,y).buffer(r1, quad_segs=steps//4).difference(
            Point(x,y).buffer(r0, quad_segs=steps//4))
    else:
        outer = [(x+r1*cos(a), y+r1*sin(a)) for a in angles]
        inner = [(x+r0*cos(a), y+r0*sin(a)) for a in reversed(angles)]
        annulus = Polygon(outer+inner)
    slab(n,c,annulus,z+height,height)


def lathe(n, c, x, y, sections, steps=24):
    vertices = [(x+r*cos(2*pi*i/steps),y+r*sin(2*pi*i/steps),z)
                for r,z in sections for i in range(steps)]
    faces = []
    for k in range(0,len(vertices)-steps,steps):
        for i in range(steps):
            j=(i+1)%steps
            faces.extend([(k+i,k+j,k+steps+j),(k+i,k+steps+j,k+steps+i)])
    for k, reverse in [(0,True),(len(vertices)-steps,False)]:
        for i in range(1,steps-1):
            faces.append((k,k+i+1,k+i) if reverse else (k,k+i,k+i+1))
    add(n,c,vertices,faces)


def orb(n, center, radii, seed, irregularity=.015, steps=28, bands=14):
    """Use reflected sky and room colors as a diffuse-metal approximation."""
    x,y,z=center
    a,b,c=radii
    phase=seed*1.618
    palette=['#35414e','#65768a','#8c9ba8','#bbc7cf','#d9e2e9','#eff4f6']
    verts=[(x,y,z-c)]
    for k in range(1,bands):
        latitude=-pi/2+k*pi/bands
        for j in range(steps):
            t=2*pi*j/steps
            r=1+irregularity*(sin(3*t+phase)*cos(latitude)+.45*cos(5*t-2*latitude+phase))
            verts.append((x+a*r*cos(latitude)*cos(t),y+b*r*cos(latitude)*sin(t),
                          z+c*sin(latitude)*r))
    verts.append((x,y,z+c))
    faces=defaultdict(list)
    def tint(k,j):
        t=2*pi*(j+.5)/steps
        p=-pi/2+pi*(k+.5)/bands
        f=.49+.22*sin(p)+.20*cos(2*t+phase)*cos(p)**2+.08*sin(6*t+2*p)
        return palette[min(5,max(0,int(f*6)))]
    for j in range(steps):
        q=(j+1)%steps
        faces[tint(0,j)].append((0,1+q,1+j))
        for k in range(bands-2):
            a0=1+k*steps
            b0=a0+steps
            faces[tint(k+1,j)].extend([(a0+j,a0+q,b0+q),(a0+j,b0+q,b0+j)])
        a0=1+(bands-2)*steps
        faces[tint(bands-1,j)].append((a0+j,a0+q,len(verts)-1))
    for color, triangles in faces.items():
        used=sorted({i for f in triangles for i in f})
        lookup={j:i for i,j in enumerate(used)}
        add(n,color,[verts[i] for i in used],[tuple(lookup[i] for i in f) for f in triangles])


def view(name, eye, target, fov):
    cameras.append([name, eye, target, fov])


MIRRORS=['#8496a8','#98aabc','#a7b9c8','#b5c3cf','#91a4b6','#a4b4c2','#bbc9d3']


def transcendence():
    n='Air: Transcendence'
    room=Polygon([(-18,-19),(11,-19),(11,-16.4),(19,-16.4),(19,-10),
                  (-18,-10)])
    slab(n+' • slab',DARK, room,F1-.025)
    tiled(n+' 1 • mirror floor',room,F1,MIRRORS)
    box(n+' • privacy path','#a7a9ae',-18,-11.15,19,-10,F1,F1+.025)
    for a,b in [((-18,-19),(11,-19)),((11,-19),(11,-16.4)),((11,-16.4),(19,-16.4)),
                ((19,-16.4),(19,-10)),((-18,-19),(-18,-12.5))]:
        glazing(n,a,b,F1,F3-F1-.14)
    beam(n+' • mirror core','#96aabb',(-11,-10),(10.4,-10),.15,12.2,F1)
    beam(n+' • mirror core','#96aabb',(13.5,-10),(19,-10),.15,12.2,F1)
    beam(n+' • Reflect threshold','#b0bac5',(-14.8,-10),(-11,-10),.12,8.5,F1+3.4)
    portals=[(-14.1,-14.5),(14.1,-13.65)]
    mezz=room.difference(rectangle(-10.5,-21,11,-12.7))
    # The plan's open center reaches the south glazing. The two end platforms
    # remain connected by the inner privacy path.
    for x,y in portals:
        mezz=mezz.difference(Point(x,y).buffer(1.4,quad_segs=16))
        ring(n+' • portal mirror lining','#afbfcd',x,y,1.4,1.44,F2-.44,.44)
        ring(n+' • portal silver cap','#dbe6ed',x,y,1.40,1.46,F2+1.04,.065)
        ring(n+' • portal curb','#99acbb',x,y,1.4,1.5,F2,.045)
        for i in range(18):
            u,v=x+1.43*cos(i*pi/9),y+1.43*sin(i*pi/9)
            lathe(n+' • portal glazing clips',METAL,u,v,[(.014,F2),(.014,F2+1.04)],8)
    slab(n+' • mezzanine structure','#657686',mezz,F2-.015,.38)
    tiled(n+' 2 • mirror floor',mezz,F2,MIRRORS)
    tiled(n+' 1 • mezzanine soffit',mezz,F2-.402,MIRRORS,down=True)
    tiled(n+' • overhead mirrors',room,F3-.1,MIRRORS,down=True)
    box(n+' 2 • privacy path','#a4a9ad',-18,-11.2,19,-10,F2,F2+.026)
    edge=[(-10.5,-19),(-10.5,-12.7),(11,-12.7),(11,-16.4)]
    for a,b in zip(edge,edge[1:]):
        glazing(n+' • mezzanine balustrade',a,b,F2,1.08,pitch=1.45)
    for x,y in [(-16.7,-17.7),(-7.4,-17.7),(.6,-17.7),(8.7,-17.7),
                (17.5,-15.6),(-16.9,-11.3),(17.65,-11.35)]:
        for i,c in enumerate(['#bbcad7','#899dad','#cbd8e0','#718799']):
            if i==0:
                box(n+' • mirrored columns', c,x-.32,y-.32,x+.32,y+.32,F1,F3-.1)
            else:
                lo,hi=F1+.1,F3-.17
                sides=[None,((x-.322,y+.32),(x+.322,y+.32)),
                       ((x+.322,y-.32),(x+.322,y+.32)),
                       ((x-.322,y-.32),(x+.322,y-.32))]
                (a,b),(d,e)=sides[i]
                quad(n+' • column facing',c,(a,b,lo),(d,e,lo),(d,e,hi),(a,b,hi))
    for x in np.arange(-17.5,18.8,1.52):
        beam(n+' • sunset lighting','#c7bdea',(x,-10.14),(x+.66,-10.14),.035,.039,F3-.2)
    view('Transcendence 1 | double-height mirrors',(-7,-13.8,F1+1.64),(7,-15.9,F2+.75),92)
    view('Transcendence 2 | mezzanine and portals',(-13.9,-12,F2+1.64),(.5,-15.8,F1+3.8),88)


def hall():
    n='Air: Hall of Light'
    z=F1
    path=[(12,-10.1),(12,-8.6),(13,-7.9),(16.3,-7.9)]
    path += [(16.3+1.35*cos(a),-6.55+1.35*sin(a)) for a in np.linspace(-pi/2,pi/2,15)[1:]]
    path += [(9,-5.2)]
    from shapely.geometry import LineString
    shape=LineString(path).buffer(1.12,cap_style='flat',join_style='round')
    slab(n+' • graphite floor',DARK,shape,z)
    slab(n+' • graphite ceiling',DARK,shape,z+3.05,.12)
    border=list(shape.exterior.coords)
    for a,b in zip(border,border[1:]):
        if abs(a[1]+10.1)<.03 and abs(b[1]+10.1)<.03 or abs(a[0]-9)<.03 and abs(b[0]-9)<.03:
            continue
        beam(n+' • cladding','#3a3a56',a,b,.08,3.05,z)
    line=LineString(path)
    for i,d in enumerate(np.arange(.25,line.length-.14,.23)):
        p=line.interpolate(d)
        q=line.interpolate(d+.10)
        a=np.array([p.x,p.y])
        v=np.array([q.x,q.y])-a
        v=np.array([-v[1],v[0]])/np.linalg.norm(v)
        l,r=a-v*.99,a+v*.99
        color=['#f3f4ff','#c5d5ff','#a3b9fc','#dbcaef'][i//6%4]
        for xy in (l,r):
            box(n+' • luminous ribs',color,xy[0]-.024,xy[1]-.024,xy[0]+.024,xy[1]+.024,z+.07,z+2.99)
        beam(n+' • luminous ribs',color,l,r,.048,.032,z+2.96)


def reflect():
    n='Reflect | Yayoi Kusama, Clouds'
    z=F1
    box(n+' • neutral gallery','#e2e0dc',-18,-10,-11,4.7,z-.19,z)
    box(n+' • white ceiling',WHITE,-18,-10,-11,4.7,z+4.8,z+4.98)
    glazing(n,(-18,-10),(-18,4.7),z,4.8)
    walls(n+' • white wall',WHITE,[(-11,-10),(-11,4)],z,4.8)
    box(n+' • white gallery bench','#f1eeeb',-11.78,-8.5,-11.12,2.8,z+.06,z+.48)
    for group,cy in enumerate((-6.35,-.18)):
        for i in range(15):
            row,col=divmod(i,3)
            x=-15.32+col*1.03+rng.uniform(-.13,.13)
            y=cy+(row-2)*.95+rng.uniform(-.13,.13)
            orb(n+' • silver biomorphic forms',(x,y,z+.20),
                (rng.uniform(.33,.52),rng.uniform(.27,.46),rng.uniform(.15,.195)),
                i+group*15,.25,24,12)
    for x in (-16.95,-12.65):
        for y in (-8.9,-3.65,-2.65,2.4):
            lathe(n+' • discreet stanchion',METAL,x,y,[(.07,z),(.07,z+.04),(.012,z+.04),(.012,z+.7)],10)
        for lo,hi in [(-8.9,-3.65),(-2.65,2.4)]:
            box(n+' • gallery barrier','#969a9a',x-.011,lo,x+.011,hi,z+.64,z+.659)
    box(n+' • tower model plinth',WHITE,-14.6,3,-13,3.9,z,z+1)
    for i in range(4):
        box(n+' • tower model','#a2aeb7',-13.8+i*.07-.28,-.23+3.48,
            -13.8+i*.07+.26,3.67,z+1,z+2.0-i*.14)
    view('Reflect | Clouds gallery',(-16.7,-9.15,z+1.58),(-14.7,-.6,z+.32),78)


def affinity():
    n='Air: Affinity'
    z=F1
    x0,x1,y0,y1=-12.7,6.0,4.55,9.75
    room=rectangle(x0,y0,x1,y1)
    slab(n+' • slab',DARK,room,z-.022)
    tiled(n+' • mirror floor',room,z,MIRRORS)
    tiled(n+' • mirror ceiling',room,z+4.78,MIRRORS,down=True)
    glazing(n,(x0,y1),(x1,y1),z,4.78)
    walls(n+' • interior mirrors','#a4bacb',[(x0,y0),(x0,y1)],z+2.7,2.08)
    walls(n+' • interior mirrors','#a4bacb',[(-10.7,y0),(4.35,y0)],z,4.78)
    walls(n+' • end mirror','#a4bacb',[(x1,y0),(x1,y1)],z,4.78)
    box(n+' • cloudy privacy path','#b5bdc2',x0,y0,x1,y0+.58,z,z+.02)
    centers=[]
    while len(centers)<82:
        r=rng.uniform(.23,.48)
        p=(rng.uniform(x0+.85,x1-.6),rng.uniform(y0+.93,y1-.55),z+r+rng.uniform(.07,3.7))
        if (p[0] < -10.4 and p[2] < z+1.9
            or any(sum((a-b)**2 for a,b in zip(p,q))<(r+s+.08)**2 for q,s in centers)):
            continue
        centers.append((p,r))
    for i,(p,r) in enumerate(centers):
        orb(n+' • silver Mylar orbs',p,(r,r*.97,r*1.01),i,.017)
        x,y,h=p
        lathe(n+' • balloon valves','#bcc6cc',x,y,[(.026,h-r*1.03),(.016,h-r*.98)],8)
    view('Affinity | suspended silver orbs',(-11.9,5.21,z+1.61),(-.2,8.5,z+3.2),84)


def unity():
    n='Air: Unity'
    z=F2
    room=rectangle(-12.7,3.2,6,9.75)
    slab(n+' • slab',DARK,room,z-.022)
    tiled(n+' • mirror floor',room,z,MIRRORS)
    tiled(n+' • mirror ceiling',room,z+4.8,MIRRORS,down=True)
    glazing(n,(-12.7,9.75),(6,9.75),z,4.8)
    walls(n+' • mirrored end walls','#a8bac9',[(-12.7,3.2),(-12.7,9.75)],z+2.8,2)
    walls(n+' • mirrored end walls','#a8bac9',[(6,3.2),(6,9.75)],z,4.8)
    box(n+' • LED surround',DARK,-11.7,3.17,5.4,3.31,z,z+4.8)
    # A single abstract, geometry-based frame of the moving cloud display.
    puffs=[(rng.uniform(-13,7),rng.uniform(-.8,4.3),rng.uniform(.36,2.1),
            rng.uniform(.24,.74),rng.uniform(.4,.92)) for _ in range(81)]
    palette=['#5389b8','#6193bf','#76a0c6','#8cb2d1','#a2bed8','#bbcfe2',
             '#cedcea','#e0e8f1','#edf0f3','#f6f7f7']
    for i in range(150):
        for j in range(41):
            x=-11.57+i*.112
            h=.10+j*.112
            density=max(strength*(1-((x-px)/rx)**2-((h-ph)/ry)**2)
                        for px,ph,rx,ry,strength in puffs)
            color=palette[min(9,max(0,int((density*1.12+.15)*9)))]
            y=3.322
            quad(n+' • LED sky and clouds',color,(x,y,z+h),(x,y,z+h+.112),
                 (x+.112,y,z+h+.112),(x+.112,y,z+h))
    view('Unity | cloud display and mirrored room',(-11.72,8.7,z+1.64),(0,3.322,z+2.22),88)


def levitation():
    n='Levitation'
    z=F2
    box(n+' • white gallery','#dadcdd',-18,-10,-12.7,4.55,z-.2,z)
    box(n+' • ceiling',WHITE,-18,-10,-12.7,4.55,z+4.15,z+4.32)
    for a,b in [(-10,-5.8),(-3.25,-2.75),(-.2,4.55)]:
        glazing(n,(-18,a),(-18,b),z,4.15)
    walls(n+' • back wall',WHITE,[(-12.7,-8.15),(-12.7,2.1)],z,4.15)
    box(n+' • continuous white bench',WHITE,-13.38,-7.8,-12.8,1.45,z+.12,z+.49)
    for y in (-5.8,-2.75):
        end=-19.62
        width=2.55
        name=n+' • glass step-out'
        for px in (end,-18):
            for py in (y,y+width):
                box(name+' frame',METAL,px-.026,py-.026,px+.026,py+.026,z,z+2.82)
        for zz in (z,z+2.82):
            beam(name+' frame',METAL,(end,y),(end,y+width),.052,.043,zz)
            for py in (y,y+width):
                beam(name+' frame',METAL,(end,py),(-18,py),.052,.043,zz)
        for i in range(2):
            beam(name+' floor glass edge','#a7c8cf',(end,y+.86*(i+1)),
                 (-18,y+.86*(i+1)),.019,.024,z)
        beam(name+' threshold',METAL,(-18,y),(-18,y+width),.095,.03,z)
        box(n+' • overhead camera',DARK,-17.84,y+1.17,-17.65,y+1.37,z+3.91,z+4.12)
    view('Levitation | two Madison Avenue skyboxes',(-13.65,-7.9,z+1.61),(-19,-3.5,z+.96),85)


def escalator(n,x,y,z,next_z):
    count=31
    run=7.3
    rise=next_z-z
    for i in range(count):
        ty=y+i*run/count
        h=z+(i+1)*rise/count
        box(n+' • ridged treads','#656b72',x,ty,x+1.08,ty+run/count,h-.24,h)
        box(n+' • step nosing','#dec655',x+.04,ty,x+1.04,ty+.025,h,h+.008)
        for side in (x-.13,x+1.21):
            box(n+' • balustrade cladding',METAL,side-.068,ty,side+.068,
                ty+run/count,h-.24,h+.65)
            box(n+' • dark handrail',DARK,side-.041,ty,side+.041,
                ty+run/count,h+.86,h+.91)


def furnishing(n,x,y,z):
    lathe(n+' • café table',DARK,x,y,[(.28,z),(.28,z+.032),(.056,z+.042),(.056,z+.74)])
    lathe(n+' • café table',WOOD,x,y,[(.47,z+.735),(.49,z+.76),(.49,z+.787)])
    for s in (-1,1):
        u=x+s*.75
        for dx in (-.19,.19):
            for dy in (-.18,.18):
                box(n+' • chair frame',TIMBER,u+dx-.022,y+dy-.022,
                    u+dx+.022,y+dy+.022,z,z+.5)
        box(n+' • upholstered chair',PALE,u-.24,y-.24,u+.24,y+.24,z+.44,z+.53)
        bx=u+s*.21
        box(n+' • upholstered chair',PALE,bx-.036,y-.24,bx+.036,y+.24,z+.50,z+.89)


def apres():
    n='Après'
    z=F3
    terrace=unary_union([rectangle(-18,-19,11,-16.35), rectangle(-18,-16.35,-12.7,4.55),
                         rectangle(-18,-16.35,-1,-11.4)])
    slab('SUMMIT Terrace • weathered decking','#898a85',terrace,z-.016)
    tiled('SUMMIT Terrace • paving',terrace,z,['#a29c94','#a9a49b','#97948d','#b2a99e'],.74)
    for a,b in [((-18,4.55),(-18,-19)),((-18,-19),(11,-19)),((11,-19),(11,-16.35))]:
        glazing('SUMMIT Terrace • glass windscreen',a,b,z,2.68)
    cafe=Polygon([(-1,-16.35),(11,-16.35),(11,-16.05),(19,-16.05),
                  (19,-8.6),(13.65,-8.6),(13.65,-10.7),(-1,-10.7)])
    slab(n+' • light café floor','#c4b09a',cafe,z)
    slab(n+' • café ceiling',WHITE,cafe,z+4.05,.17)
    glazing(n+' • lounge windows',(2.8,-16.34),(19,-16.05),z,4.05)
    glazing(n+' • lounge windows',(19,-16.05),(19,-8.6),z,4.05)
    walls(n+' • back of café',WHITE,[(-1,-10.7),(13.65,-10.7),(13.65,-8.6),(19,-8.6)],z,4.05)
    walls(n+' • contour bench base',TIMBER,[(0,-15.93),(3,-15.93)],z,.37,.53)
    for i in range(18):
        x=-.94+i*.219
        box(n+' • oak bench slats',WOOD,x,-16.25,x+.206,-15.58,z+.36,z+.48)
    ring(n+' • curved timber lounge bench',WOOD,18.93,-16.0,1.39,2.07,z,.51,
         40,pi/2,pi*.97)
    ring(n+' • curved lounge upholstery','#d5c2ab',18.93,-16.0,1.51,2.02,z+.51,.12,
         40,pi/2,pi*.97)
    for x,y in [(2.65,-13.55),(5.6,-14.45),(8.15,-13),(11.18,-14.21),
                (14.35,-13.2),(16,-10.7)]:
        furnishing(n,x,y,z)
    box(n+' • smooth timber counter',WOOD,-.75,-12.46,4.9,-11.23,z,z+1.06)
    box(n+' • café counter top','#b4a392',-.86,-12.55,5.03,-11.14,z+1.06,z+1.13)
    for i in range(32):
        x=-.69+i*.172
        box(n+' • counter flutes',TIMBER,x,-12.492,x+.028,-12.461,z+.10,z+1.04)
    box(n+' • fireplace recess','#3a3734',7.4,-10.78,10.26,-10.66,z+.19,z+.82)
    for i in range(29):
        x=7.5+i*.092
        box(n+' • vapor hearth',rng.choice(['#f7bc72','#d79553','#f9d0a3']),
            x,-10.83,x+.046,-10.79,z+.26,z+rng.uniform(.32,.50))
    for x,y in [(-16.9,-14),(-16.9,-7),(-16.9,-1.6),(-2.0,-17.6),(5.7,-17.6)]:
        name='SUMMIT Terrace'
        box(name+' • alpine planter',DARK,x-.45,y-1.13,x+.45,y+1.13,z,z+.59)
        box(name+' • planter soil','#675c51',x-.39,y-1.06,x+.39,y+1.06,z+.59,z+.605)
        for _ in range(180):
            u=x+rng.uniform(-.375,.375)
            v=y+rng.uniform(-1.02,1.02)
            h=rng.uniform(.10,.46)
            dx=rng.uniform(-.14,.14)
            dy=rng.uniform(-.14,.14)
            a=(u-.017,v,z+.605)
            b=(u+.017,v,z+.605)
            tip=(u+dx,v+dy,z+.605+h)
            color=rng.choice(['#66764d','#879568','#536b55','#9a9e73','#506555'])
            add(name+' • alpine grasses',color,[a,b,tip],[(0,1,2),(1,0,2)])
            if rng.random()<.2:
                w=.034
                quad(name+' • seasonal flowers',rng.choice(['#d2c4e0','#e3d8ae','#e6e3dd']),
                     (tip[0]-w,tip[1],tip[2]),(tip[0],tip[1]-w,tip[2]+w*.3),
                     (tip[0]+w,tip[1],tip[2]),(tip[0],tip[1]+w,tip[2]+w*.3))
    for x,y in [(-14.7,-16.8),(-13.1,-16.75),(2.45,-17.55),(7.8,-17.5),(-15.1,-6.0)]:
        lathe('SUMMIT Terrace • high tops',DARK,x,y,[(.25,z),(.25,z+.044),(.047,z+.05),
                                                    (.047,z+1.08),(.35,z+1.08),(.35,z+1.12)])
    for y in (-10.2,-3.9,2.1):
        box('SUMMIT Terrace • bench',WOOD,-13.65,y,-12.95,y+2,z+.34,z+.47)
        for d in (.1,1.79):
            box('SUMMIT Terrace • bench',DARK,-13.54,y+d,-13.07,y+d+.10,z,z+.34)
    box('Après Bar • terrace kiosk',TIMBER,-13.45,-15.06,-10.93,-12.82,z,z+2.24)
    box('Après Bar • bar top',WOOD,-13.62,-15.21,-10.78,-14.6,z+1.03,z+1.10)
    view('Après | timber lounge and terrace',(.42,-14.37,z+1.62),(12.7,-13.98,z+1.0),89)
    view('SUMMIT Terrace | alpine planters and lounge',(-14,-17.43,z+1.64),(5,-17.35,z+.95),91)


def ascent():
    z=F3
    top=368.808
    for x in (-8.65,-5.92):
        n='Ascent • exterior glass elevator'
        y=-15.72
        for u in (x-.99,x+.99):
            box(n+' rails',METAL,u-.035,y+.95,u+.035,y+1.025,z,top+2.7)
            box(n+' cabin jambs',METAL,u-.034,y-1,u+.034,y-.93,z,z+2.64)
        for h in (z,z+2.62):
            for a,b in [((x-.99,y-1),(x+.99,y-1)),((x-.99,y-1),(x-.99,y+1)),
                        ((x+.99,y-1),(x+.99,y+1)),((x-.99,y+1),(x+.99,y+1))]:
                beam(n+' glass perimeter',METAL,a,b,.045,.045,h)
        for h in np.arange(z+.38,top,2.0):
            beam(n+' rail header',METAL,(x-.99,y+.99),(x+.99,y+.99),.15,.10,h)


def circulation():
    # Colored finishes and fixture groups in visitor circulation. Service core excluded.
    for level,z,color in [(1,F1,'#76aaba'),(2,F2,'#305977'),(3,F3,'#d1824b')]:
        n=f'OB{level}'
        box(n+' • east circulation','#b9bbc0',14.5,-10,19,6.9,z-.16,z)
        box(n+' • north circulation','#c2c5c8',-12.7,1.55,14.5,3.2,z-.16,z)
        box(n+' • north amenity floor',color,10.0,4.55,19,7.58,z-.17,z)
        walls(n+' • colored amenity surround',color,[(10,4.55),(10,7.58),(19,7.58),(19,4.55)],z,2.76)
        for i in range(5):
            x=11.6+i*1.23
            box(n+' • lavatory partitions',color,x,6.05,x+.053,7.51,z+.17,z+2.05)
        for i in range(3):
            x=14+i*1.28
            box(n+' • wash counter',WHITE,x,4.72,x+1.17,5.29,z+.79,z+.89)
            lathe(n+' • basin',WHITE,x+.54,5.02,[(.14,z+.89),(.17,z+.91),(.16,z+.95),(.13,z+.95),(.10,z+.895)],18)
            lathe(n+' • faucet',METAL,x+.54,4.83,[(.019,z+.89),(.019,z+1.07)],10)
    escalator('OB1 to OB2 escalator',16.15,-6,F1,F2)
    escalator('OB2 to OB3 escalator',17.78,-6,F2,F3)
    box('OB2 • exit corridor','#c3c4c8',-12.7,-8.05,14.5,-5.87,F2-.17,F2)
    walls('OB2 • exit corridor wall',WHITE,[(-12.7,-5.88),(14.5,-5.88)],F2,3.05)
    box('OB3 • Boutique and Portal floor','#b9b6b3',-12.7,1.55,6.58,9.75,F3-.16,F3)
    glazing('OB3 • Boutique windows',(-12.7,9.75),(6.58,9.75),F3,3.8)
    box('OB3 • Boutique checkout',WOOD,2.6,5,4.75,5.65,F3,F3+1.04)
    for z in (F3+.25,F3+.61,F3+.97,F3+1.33,F3+1.69):
        box('OB3 • Boutique merchandise display',WOOD,-1.1,8.84,5.7,9.34,z,z+.08)
        for i in range(30):
            x=-1.02+i*.221
            box('OB3 • Boutique merchandise',rng.choice([WHITE,DARK,'#9a9daa','#637b8b']),
                x,8.97,x+rng.uniform(.07,.17),9.16,z+.08,z+rng.uniform(.19,.39))
    ring('OB3 • Portal photo capture',METAL,-8.1,6.25,1.55,1.58,F3,.055,48)
    for i in range(11):
        a=i*2*pi/11
        x,y=-8.1+1.77*cos(a),6.25+1.77*sin(a)
        box('OB3 • Portal camera posts',DARK,x-.045,y-.045,x+.045,y+.045,F3,F3+2.45)
        for h in (.65,1.45,2.34):
            box('OB3 • Portal camera modules',METAL,x-.077,y-.077,x+.077,y+.077,F3+h,F3+h+.085)
    box('OB3 • Memento floor','#c3bfb8',13.4,2.45,19,4.52,F3-.17,F3)
    for i in range(4):
        x=13.55+i*1.24
        box('OB3 • Memento touchscreen kiosks',DARK,x,2.58,x+.47,3.01,F3,F3+1.59)
        box('OB3 • Memento display','#7197b2',x+.044,3.011,x+.426,3.021,F3+1.12,F3+1.54)


def entrance():
    n = "B1 | SUMMIT entry and launch"
    z = -5.6
    queue = rectangle(-18, -9, -7, 9)
    route = unary_union([queue, rectangle(-7, 6.2, 17, 9),
                         rectangle(-8, -12, 4, -9), rectangle(15, 9, 19, 16),
                         Point(-11, -10).buffer(3.3, quad_segs=24)])
    slab(n+" • porcelain floor", "#aaa7a6", route, z)
    slab(n+" • dark ceiling", DARK, route, z+3.1, .14)
    outline = list(route.exterior.coords)
    for a,b in zip(outline, outline[1:]):
        if a[0] == b[0] == 4:
            continue
        beam(n+" • walls", "#43454f", a,b,.12,3.1,z)
    for r in (1.5,2.5,3.5):
        ring(n+" • curved queue dividers", "#98969f", -12.7,3.0,r,r+.052,z,.92,36,pi,2*pi)
    for x in np.arange(-6.6,14.9,.46):
        for y in (6.32,8.87):
            box(n+" • pulsing corridor lighting", "#b7a8de",x,y,x+.043,y+.044,z+.14,z+2.97)
    for i in range(4):
        px=-5.6+i*1.76
        box(n+" • ticket center desks", PALE,px,-11.7,px+1.50,-11.04,z,z+1.03)
        box(n+" • ticket terminals",DARK,px+.41,-11.53,px+.91,-11.43,z+1.03,z+1.40)
    for y in np.arange(9.5,15.9,1.06):
        for h in (.40,.81,1.22,1.63):
            box("B1 | SUMMIT Shop • shelving",WOOD,18.20,y,18.94,y+.95,z+h,z+h+.055)
            for i in range(4):
                u=y+.11+i*.205
                box("B1 | SUMMIT Shop • merchandise",rng.choice([WHITE,DARK,METAL]),
                    18.31,u,18.6,u+.14,z+h+.055,z+h+.23)
    for y in (6.46,7.13,7.80):
        box(n+" • Air: Rise elevator portals",METAL,14.47,y,14.54,y+.5,z,z+2.64)
        box(n+" • Air: Rise door seams",DARK,14.45,y+.247,14.47,y+.257,z,z+2.64)
    view("B1 | launch corridor",(-10.25,7.55,z+1.62),(12.6,7.55,z+1.58),76)


def export():
    anchor, rotation, grade = register()
    total=0
    count=0
    def world(points):
        v=np.asarray(points,dtype=float).copy()
        v[:,:2]=v[:,:2]@rotation+anchor
        v[:,2]+=grade
        return v.round(5).tolist()
    with (OUT/'summit.jsonl').open('wb') as output:
        for (name,color), chunks in mesh.items():
            for index,(points,faces) in enumerate(chunks):
                verts=np.asarray(world(points))
                triangles=np.asarray(faces)
                assert verts.shape[1]==triangles.shape[1]==3
                assert 0 <= triangles.min() <= triangles.max() < len(verts) <= 24000
                p,q,r=verts[triangles].transpose(1,0,2)
                assert np.all(np.linalg.norm(np.cross(q-p,r-p),axis=1)>1e-10),name
                assert np.isfinite(verts).all()
                label='SUMMIT | '+name
                if len(chunks)>1:
                    label+=f' ({index+1})'
                output.write(orjson.dumps([label,color,verts.tolist(),faces])+b'\n')
                total+=len(faces)
                count+=1
    assert 30000<=total<=220000,total
    result=[]
    for name,eye,target,fov in cameras:
        e,t=world([eye,target])
        result.append([name,e,t,fov])
    (OUT/'cameras.json').write_bytes(orjson.dumps(result,option=orjson.OPT_INDENT_2)+b'\n')
    print(f'{count} records, {total:,} triangles, {len(result)} cameras')


if __name__ == '__main__':
    transcendence()
    hall()
    reflect()
    affinity()
    unity()
    levitation()
    apres()
    ascent()
    circulation()
    entrance()
    export()
