#!/usr/bin/env python3
"""Chrysler ground-floor concourse and public approaches."""
import math
import random
import re
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import orjson
from shapely import constrained_delaunay_triangles, orient_polygons
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
import towers

NAME = 'Chrysler Building'
tower = towers.Tower(NAME, orjson.loads((ROOT/'towers-footprints.json').read_bytes())[NAME])
with sqlite3.connect(f'file:{ROOT}/V2/Manhattan.sqlite?mode=ro', uri=True) as db:
    records = db.execute('SELECT x,y,packet FROM geometry WHERE layer=? AND name=?',
                         ('towers', NAME)).fetchall()
center = tower.center - towers.ORIGIN
assert records and all(np.linalg.norm(np.array(row[:2])-center) < .002 for row in records)
shell = np.asarray(orjson.loads(records[0][2])[4])
assert np.isclose(shell[:, 2].max()-231, 13.14)
datum = round(float(shell[:, 2].max()-231), 3)
floor = .12

RNG = random.Random(405)
mesh = defaultdict(list)
MARBLE = ['#713a30','#824438','#79392f','#673329','#8c493d','#763a33','#82483d']
VEINS = ['#a36551','#9b5544','#ba8368','#b27159','#925041','#ca9d7f','#55312a']
FLOOR = ['#ae8663','#b9906a','#ba936e','#aa805c','#c19970','#b38b61']
STEEL = '#acaaa2'
DARK = '#302427'
BRONZE = '#8e6547'
ONYX = ['#ba753b','#dd9a4e','#f5c070','#e7a957','#c98741']
GLOW = '#ffe0a0'

def pos(p):
    """Fit the three orthogonal street faces to the shell and rectify scan skew."""
    u, v = p
    return np.array([-27.98 + (835-v)*.0772, 28.90-(u-85)*.07925])

def rect(u1,v1,u2,v2):
    return Polygon([pos(p) for p in [(u1,v1),(u2,v1),(u2,v2),(u1,v2)]])

def traced(*points):
    return Polygon([pos(p) for p in points])

def world(p):
    x,y = np.asarray(p[:2]) @ tower.rotation + center
    return [round(float(x),6),round(float(y),6),round(float(p[2]+datum),6)]

def emit(name,color,verts,faces):
    mesh[name,color].append((verts,faces))

def poly(name,color,shape,map_point,reverse=False):
    if shape.is_empty or shape.area < 1e-9:
        return
    if shape.geom_type != 'Polygon':
        for part in shape.geoms:
            if part.area:
                poly(name,color,part,map_point,reverse)
        return
    for tri in orient_polygons(constrained_delaunay_triangles(shape)).geoms:
        a,b,c = list(tri.exterior.coords)[:3]
        emit(name,color,[map_point(*p) for p in (a,b,c)],[(0,2,1) if reverse else (0,1,2)])

def horizontal(name,color,shape,z,down=False):
    poly(name,color,shape,lambda x,y:(x,y,z),down)

def slab(name,color,shape,z0,z1):
    horizontal(name,color,shape,z1)
    horizontal(name,color,shape,z0,True)
    for a,b in edges(shape):
        emit(name,color,[(*a,z0),(*b,z0),(*b,z1),(*a,z1)],[(0,1,2),(0,2,3)])

def edges(shape):
    for ring in [shape.exterior,*shape.interiors]:
        pts = tuple(ring.coords)
        yield from zip(pts,pts[1:])

class Face:
    """Coordinates along a wall, up, and inward from the face."""
    def __init__(self,a,b):
        self.a = np.asarray(a)
        delta = np.asarray(b)-a
        self.length = float(np.linalg.norm(delta))
        self.axis = delta/self.length
        self.inward = np.array([-self.axis[1],self.axis[0]])

    def point(self,u,z,d=0):
        return (*(self.a+u*self.axis+d*self.inward),z)

    def sheet(self,name,color,shape,d=0):
        poly(name,color,shape,lambda u,z:self.point(u,z,d))

    def block(self,name,color,u0,z0,u1,z1,d0,d1):
        pts = [self.point(u,z,d) for d in (d1,d0) for u,z in
               ((u0,z0),(u1,z0),(u1,z1),(u0,z1))]
        emit(name,color,pts,[(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),
                             (1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)])

def stone(face,a,b,base,top,name='Rouge Flammé marble',depth=0):
    columns = max(1,math.ceil((b-a)/1.35))
    for col in range(columns):
        u = a+(b-a)*col/columns
        end = a+(b-a)*(col+1)/columns
        for j in range(max(1,math.ceil((top-base)/1.65))):
            z = base+j*1.65
            hi = min(top,z+1.65)
            panel = box(u,z,end,hi)
            face.sheet(name,RNG.choice(MARBLE),panel,depth)
            # Branching seams of calcite, mirrored slab to slab.
            for k in range(10):
                offset = RNG.uniform(-1.5,1.4)
                x = np.linspace(0,1,9)
                points = [(u+(end-u)*(t if col%2==0 else 1-t),
                           z+offset+1.16*t+.17*math.sin(8*t+k)+RNG.uniform(-.06,.06))
                          for t in x]
                line = LineString(points).buffer(RNG.uniform(.003,.027),resolution=1)
                face.sheet(name+' veining',RNG.choice(VEINS),line.intersection(panel),
                           depth+.002+k*.00022)
            face.sheet(name+' joints','#542c27',box(u,z,end,min(z+.011,hi)),depth+.006)

def strips(face,mid,z,count,pitch,height,step,depth):
    for i in range(count):
        u = mid+(i-(count-1)/2)*pitch
        top = z+height-step*abs(i-(count-1)/2)
        face.block('Mexican onyx backing','#75462f',u-pitch*.49,z-.12,u+pitch*.49,top+.04,depth,depth+.038)
        for j in range(5):
            lo = u-pitch*.44+pitch*.176*j
            face.block('Amber Mexican onyx',ONYX[j],lo,z,lo+pitch*.176,top,depth+.04,
                       depth+.073+(.016 if j in [1,2,3] else 0))
        face.block('Nirosta reflector trough',STEEL,u-.024,z+.08,u+.024,top-.12,depth+.08,depth+.19)
        for h in np.arange(z+.16,top-.09,.27):
            face.block('Amber reflector highlights',GLOW,u-.011,h,u+.011,h+.085,depth+.19,depth+.196)

main = traced((272,482),(651,482),(651,542),(613,542),(503,660),
              (503,833),(430,833),(428,663),(315,543),(272,543))
north = rect(85,485,280,546)
south = traced((643,481),(839,481),(839,535),(643,543))
bank_spans = [(268,307),(366,413),(515,562),(618,658)]
banks = [rect(a,340,b,491) for a,b in bank_spans]
plan = orient_polygons(unary_union([main,north,south,*banks]))
assert plan.is_valid and plan.geom_type == 'Polygon' and tower.footprint.buffer(.06).covers(plan)
height = 7.85

def paving():
    slab('Travertine substrate','#866348',plan,floor-.09,floor-.011)
    xmin,ymin,xmax,ymax = plan.bounds
    diagonal = rotate(plan,-45,origin=(0,0))
    l,b,r,t = diagonal.bounds
    for row in range(math.floor(b/.72),math.ceil(t/.72)):
        shift = (row%2)*.61
        for col in range(math.floor((l-shift)/1.22),math.ceil((r-shift)/1.22)):
            u = col*1.22+shift
            v = row*.72
            tile = box(u+.007,v+.007,u+1.213,v+.713).intersection(diagonal)
            horizontal('Diagonal Siena travertine',RNG.choice(FLOOR),
                       rotate(tile,45,origin=(0,0)),floor)
            for _ in range(3):
                n = v+RNG.uniform(.02,.66)
                a = u+RNG.uniform(.03,.40)
                vein = box(a,n,a+RNG.uniform(.20,.73),n+.005).intersection(tile)
                horizontal('Travertine bedding','#c7a382',rotate(vein,45,origin=(0,0)),floor+.002)
    for i,c in enumerate(['#493331','#ceab7f','#805a45']):
        boundary = plan.buffer(-.09-i*.085)
        horizontal('Travertine perimeter inlay',c,
                   boundary.difference(boundary.buffer(-.045)),floor+.003+i*.001)

def elevator(face,u,index):
    name = 'Passenger elevator lotus marquetry'
    face.block('Elevator reveal shadow',DARK,u-.79,floor,u+.79,2.85,.008,.035)
    for side in (-1,1):
        a,b = sorted([u+side*.014,u+side*.705])
        face.block('Walnut elevator leaf','#52332c',a,floor+.035,b,2.65,.04,.060)
        face.block('Elevator polished jamb',STEEL,u+side*.74-.045,floor,u+side*.74+.045,2.78,.04,.16)
        palette = ['#a17147','#d1a773','#865534','#ba8759','#deb287']
        for i in range(15):
            roots = .012+i*.044
            for k in range(2):
                tip = .05+i*.044+k*.009
                z = 2.46-.051*i
                coords = [(u+side*roots,.32),(u+side*(roots+.038),.32),
                          (u+side*(tip+.020),1.72),(u+side*(tip+.032),z-.12),
                          (u+side*tip,z),(u+side*(tip-.018),z-.10),
                          (u+side*(tip-.010),1.68)]
                face.sheet(name,palette[(i+index+k)%len(palette)],Polygon(coords).buffer(0),.064+k*.002)
        for w,z in [(.66,.27),(.54,.40),(.43,.53)]:
            face.sheet('Elevator stainless inlay',STEEL,
                       LineString([(u+side*.021,z-.06),(u+side*w,z+.16),(u+side*w,z+.24)]).buffer(.009),.074)
    face.block('Elevator header and threshold',STEEL,u-.80,2.65,u+.80,2.77,.055,.135)
    face.block('Elevator header and threshold',STEEL,u-.76,floor,u+.76,floor+.038,.055,.145)
    face.block('Elevator indicator housing',BRONZE,u-.24,2.91,u+.24,3.12,.012,.11)
    face.sheet('Elevator indicator arrows',GLOW,Polygon([(u-.077,2.961),(u+.077,2.961),(u,3.074)]),.114)
    face.block('Elevator call plate',STEEL,u+.88,1.02,u+.99,1.26,.013,.066)
    for h in (1.08,1.19):
        face.sheet('Elevator call buttons','#e5c297',Point(u+.935,h).buffer(.022,quad_segs=7),.068)

def grille(face,u,z,w,h,depth=.025):
    face.block('Vent grille recess',DARK,u,z,u+w,z+h,0,depth)
    for x in np.linspace(u+.03,u+w-.03,max(3,int(w/.044))):
        face.block('Nirosta grille ribs',STEEL,x-.008,z+.02,x+.008,z+h-.02,depth,depth+.022)

def doorway(face,mid,width,open_clear=False):
    a,b = mid-width/2,mid+width/2
    for z in [floor+.14,2.17,2.9]:
        face.block('Nirosta entrance transoms',STEEL,a,z,b,z+.07,0,.13)
    for j in range(7):
        u = a+j*width/6
        face.block('Nirosta entrance mullions',STEEL,u-.027,floor,u+.027,3.03,0,.14)
    if not open_clear:
        for j in range(6):
            u = a+j*width/6
            face.block('Entrance smoked glazing','#5f514d',u+.029,floor+.21,u+width/6-.029,2.88,-.03,.002)
    for j in range(6):
        u = a+(j+.5)*width/6
        face.block('Door pull bars',BRONZE,u-.17,1.025,u+.17,1.08,.12,.22)

def wall_system():
    index = 0
    for a,b in edges(plan):
        face = Face(a,b)
        L = face.length
        if L < .012:
            continue
        x,y = (np.array(a)+b)/2
        near_bank = x > pos((460,482))[0]+.04
        h = 3.62 if near_bank else height
        # Long east/west elevator walls are the surviving vertical sides of the traced banks.
        elevator_side = x > pos((460,482))[0]+1 and abs(a[1]-b[1])<.005 and L>9
        entrance = x < -27.9 or y > 28.85 or y < -30.80
        if elevator_side:
            count = 3 if index in (2,6) else 4
            for u in np.linspace(1.05,L-1.25,count):
                elevator(face,u,index)
            index += 1
        stone(face,0,L,floor,h)
        face.block('Marble dado plinth','#50322c',0,floor,L,floor+.17,.008,.082)
        face.block('Nirosta base bead',BRONZE,0,floor+.17,L,floor+.193,.008,.05)
        if entrance and L>3:
            doorway(face,L/2,min(5.4,L-.24))
            strips(face,L/2,3.25,15,.25,3.65,.245,.051)
        elif h>5 and L>2.2:
            face.block('Concourse upper shadow course','#492c29',0,5.94,L,6.12,.006,.12)
            if L>5.0:
                for u in np.arange(1.05,L-.50,4.25):
                    strips(face,u,3.4,5,.15,2.25,.27,.028)
                    grille(face,u-.37,2.82,.74,.29)
    assert index == 8, index

def octagon(x,y,r):
    return Polygon([(x+r*math.cos((j+.5)*math.pi/4),y+r*math.sin((j+.5)*math.pi/4)) for j in range(8)])

def piers():
    for u in [431,498]:
        x,y = pos((u,608))
        outline = orient_polygons(octagon(x,y,.73))
        for a,b in edges(outline):
            face = Face(b,a)
            stone(face,0,face.length,floor,height,'Octagonal pier marble')
            if face.inward[0]<.3:
                strips(face,face.length/2,2.32,5,.095,3.4,.43,.014)
        for z0,z1,r,c in [(floor,.25,.80,'#512e29'),(.25,.286,.79,BRONZE),(5.93,6.03,.76,BRONZE),
                           (7.64,7.86,.85,'#552e29')]:
            slab('Octagonal pier trim',c,octagon(x,y,r),z0,z1)

def fixturework():
    # East wall directly across from Lexington, between two central lift halls.
    x,y = pos((465,478))
    f = Face((x,y-2.62),(x,y+2.62))
    for u in [.42,4.36]:
        f.block('Nirosta service door',BRONZE,u,floor,u+.50,2.48,.0,.068)
        grille(f,u+.07,1.97,.35,.31,.071)
    desk = traced((444,490),(485,490),(490,496),(486,507),(443,507),(439,496))
    slab('Information booth red marble','#723a30',desk,floor,1.17)
    slab('Information counter bullnose','#a96d53',desk.buffer(.055,join_style=2),1.17,1.235)
    slab('Desk Nirosta kick plate',STEEL,desk.buffer(.021),floor+.02,floor+.15)
    for i in range(23):
        f.block('Information booth ribbed Nirosta screen',STEEL,1.52+i*.096,1.20,
                1.57+i*.096,3.25-abs(i-11)*.025,.022,.073)
    f.block('Information booth clock cabinet',DARK,2.15,2.86,3.09,3.10,.08,.18)
    for i, digit in enumerate('1200'):
        u = 2.29+i*.15+(.064 if i>=2 else 0)
        seg = [(0,.12,.075,.128),(.075,.064,.084,.12),(.075,0,.084,.064),
               (0,0,.075,.009),(-.009,0,0,.064),(-.009,.064,0,.12),(0,.06,.075,.068)]
        for index in {'1':[1,2],'2':[0,1,6,4,3],'0':[0,1,2,3,4,5]}[digit]:
            a,b,c,d=seg[index]
            f.block('Clock amber numerals',GLOW,u+a,2.92+b,u+c,2.92+d,.18,.183)

    # Shop windows and directories on the diagonal concourse faces.
    for start,end in [((430,667),(315,543)),((613,542),(503,660))]:
        a,b = pos(start),pos(end)
        f = Face(b,a)
        if not plan.covers(Point(f.point(f.length/2,1,.2)[:2])):
            f = Face(a,b)
        for u,w in [(1.15,1.24),(3.22,2.75),(6.68,1.24)]:
            if u+w>f.length:
                continue
            f.block('Steel directory and shop window casing',STEEL,u,.69,u+w,2.78,.015,.13)
            f.block('Bronze-black directory glazing','#3b2c2a',u+.052,.75,u+w-.052,2.71,.13,.145)
            for i in range(int(w/.108)):
                h=2.85-.034*abs(i-int(w/.216))
                f.block('Crenellated Nirosta crest',STEEL,u+i*.108,2.72,u+i*.108+.085,h,.08,.14)
            if w<2:
                for j in range(16):
                    z=2.53-j*.1
                    for k in range(2):
                        p=u+.15+k*.54
                        f.block('Directory engraved rows','#c4a77f',p,z,p+RNG.uniform(.23,.44),z+.015,.146,.15)
            else:
                for i in range(1,5):
                    p=u+w*i/5
                    f.block('Shop display window mullions',BRONZE,p-.017,.76,p+.017,2.72,.146,.17)
    # Stair landings against the north and south wall of the concourse.
    for u,v,angle in [(321,544,.58),(609,542,math.pi-.58)]:
        x,y = pos((u,v))
        c = np.array([x+.18,y])
        for i in range(10):
            a = angle+i*.108
            b = a+.109
            arc = lambda r,h: [c+r*np.array([math.cos(j),math.sin(j)])
                                for j in np.linspace(h[0],h[1],5)]
            step = Polygon(arc(1.8,(a,b))+arc(.72,(b,a))).intersection(plan.buffer(-.035))
            if step.geom_type=='Polygon' and step.area>.001:
                slab('Curved stair Siena treads',FLOOR[i%len(FLOOR)],step,floor,floor+.145*(i+1))
            for r in [1.72,.79]:
                p=c+r*np.array([math.cos(a),math.sin(a)])
                q=c+r*np.array([math.cos(b),math.sin(b)])
                if plan.buffer(-.03).covers(LineString([p,q])):
                    f=Face(p,q)
                    f.block('Stair Nirosta balusters',STEEL,0,floor+.145*(i+1),.026,
                            floor+.145*(i+1)+.91,-.010,.014)
                    pts=[(*p,floor+.145*(i+1)+.88),(*q,floor+.145*(i+2)+.88),
                         (*q,floor+.145*(i+2)+.933),(*p,floor+.145*(i+1)+.933)]
                    emit('Curved stair polished rail',STEEL,pts,[(0,1,2),(0,2,3),(2,1,0),(3,2,0)])

def ceiling():
    split = pos((460,484))[0]
    for area,h in [(plan.intersection(box(-50,-45,split,45)),height),
                   (plan.intersection(box(split,-45,50,45)),3.62)]:
        horizontal('Lobby ceiling ground','#4d3933',area,h,True)
        for j,c in enumerate(['#9c7960','#74564a','#b29776']):
            ring=area.buffer(-.08-.16*j)
            horizontal('Stepped ceiling border',c,ring.difference(ring.buffer(-.078)),h-.014-.009*j,True)
    for a,b in bank_spans:
        x,y=pos(((a+b)/2,485))
        f=Face((x,y+1.32),(x,y-1.32))
        for z,span in [(3.65,1.31),(3.82,1.25),(3.97,1.14)]:
            f.block('Stepped elevator hall canopy','#633c32',1.32-span,z,1.32+span,z+.18,-.05,.22)
        strips(f,1.32,4.14,11,.2,2.14,.19,.042)
        for v in [360,407,456]:
            q=pos(((a+b)/2,v))
            disk=Point(q).buffer(.43,quad_segs=12)
            horizontal('Elevator hall ceiling rosette',BRONZE,disk,3.59,True)
            for r in [.34,.23,.10]:
                ring=Point(q).buffer(r,quad_segs=12)
                horizontal('Elevator hall ceiling diffuser',GLOW,ring.difference(ring.buffer(-.038)),3.565,True)

def mural():
    """Original faceted geometric interpretation of Trumbull's mural themes."""
    bounds = main.buffer(-.40)
    z = height-.055
    def paint(name,c,points,layer=0):
        shape=traced(*points).buffer(0).intersection(bounds)
        horizontal('Mural • '+name,c,shape,z-layer*.006,True)
    paint('Lexington tower panel','#786457',[(428,658),(503,658),(503,816),(430,816)])
    paint('Atlas panel','#574845',[(406,492),(522,492),(468,576)])
    paint('Construction frieze','#846854',[(303,503),(398,493),(461,579),(430,636),(384,593)])
    paint('Aviation frieze','#53656a',[(526,492),(620,505),(557,562),(504,626),(472,581)])
    paint('Forces of nature','#697574',[(433,638),(466,580),(501,631),(497,664),(434,664)])
    palette=['#a8886a','#806b5b','#c0a486','#665b53','#a3937c','#908178']
    for i in range(190):
        u=RNG.uniform(305,614)
        v=RNG.uniform(496,650)
        paint('Cloud and masonry facets',RNG.choice(palette),
              [(u,v),(u+RNG.uniform(4,22),v-3),(u+13,v+5),(u-9,v+3)],1)
    for u,v,s in [(530,515,1.0),(567,530,.7),(516,565,.62)]:
        def plane(c,coords,layer):
            paint('Aircraft',c,[(u+i*s,v+j*s) for i,j in coords],layer)
        plane('#d1bb99',[(-30,-3),(-4,-2),(7,-15),(14,-15),(11,-2),(31,1),(29,5),(8,5),
                         (0,14),(-8,14),(-4,5),(-26,5)],3)
        plane('#52494a',[(-29,0),(25,1),(31,3),(25,5),(-28,4)],4)
        plane('#958476',[(2,-16),(5,-17),(10,-12),(0,-12)],4)
    for u,v,s in [(349,520,.82),(375,530,.91),(396,555,.88),(415,572,.72),(465,522,1.48)]:
        atlas=u==465
        def figure(c,coords,layer):
            paint('Atlas' if atlas else 'Ironworkers',c,[(u+i*s,v+j*s) for i,j in coords],layer)
        figure('#4c3830',[(-12,-10),(-3,-17),(5,-17),(13,-11),(9,4),(12,20),(9,27),(3,27),
                         (0,10),(-5,24),(-12,25),(-11,18),(-9,2)],3)
        figure('#bd9475',[(-11,-11),(-6,-14),(-4,-3),(-8,2),(-13,-5),(-22,-13),(-19,-17)],4)
        figure('#bc8d6a',[(6,-13),(12,-11),(18,-16),(21,-23),(25,-21),(23,-12),(12,-2),(8,3)],4)
        figure('#c49d7c',[(-5,-15),(4,-16),(9,-7),(3,-1),(-5,-4)],4)
        figure('#ceaa87',[(-5,-21),(-2,-26),(4,-26),(7,-22),(4,-17),(-2,-16)],4)
        figure('#89664e',[(-8,6),(-2,8),(-6,24),(-10,25)],4)
        figure('#9f795d',[(2,6),(7,4),(11,21),(8,26),(4,23)],4)
    for i in range(7):
        u=321+i*14
        paint('Steel trusses','#554843',[(u,544),(u+12,571),(u+15,573),(u+3,541)],2)
        paint('Steel trusses','#b19b81',[(u,575),(u+12,544),(u+16,541),(u+4,577)],2)
    for u in range(436,496,6):
        paint('Lexington rays','#a28e75',[(464,679),(u,805),(u+2,805)],1)
    for a,b,h,c in [(444,488,796,'#6b615d'),(449,483,780,'#9f8e77'),(452,480,758,'#b1a286'),
                    (456,476,741,'#c9b89b'),(460,472,721,'#cfbea1'),(465,467,686,'#dbcaab')]:
        paint('Chrysler tower portrait',c,[(a,h),(b,h),(b,811),(a,811)],3+(796-h)//10)
    for i in range(7):
        w=21-i*2.55
        v=761-i*6.4
        paint('Chrysler stainless crown','#e0c7a5',[(466-w,v+10),(466-w*.72,v+3),(466,v),
              (466+w*.72,v+3),(466+w,v+10),(466,v+4)],15+i)
    for u in range(448,485,3):
        for v in range(772,807,5):
            if v>784 or 451<u<481:
                paint('Chrysler window rhythms','#504d49',[(u,v),(u+1,v),(u+1,v+3),(u,v+3)],24)

def write():
    total=0
    chunks=0
    with (OUT/'chrysler.jsonl').open('wb') as out:
        for (name,color),blocks in mesh.items():
            assert re.fullmatch(r'#[0-9a-f]{6}',color)
            points,triangles=[],[]
            def flush():
                nonlocal total,chunks
                if not triangles:
                    return
                vertices=np.asarray(points)
                indices=np.asarray(triangles)
                assert len(vertices)<=24000 and np.isfinite(vertices).all()
                assert indices.min()>=0 and indices.max()<len(vertices)
                t=vertices[indices]
                area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
                valid=indices[area>1e-10].tolist()
                if valid:
                    out.write(orjson.dumps([name,color,points,valid])+b'\n')
                    total+=len(valid)
                    chunks+=1
            for verts,faces in blocks:
                if len(points)+len(verts)>24000:
                    flush()
                    points,triangles=[],[]
                first=len(points)
                points.extend(world(p) for p in verts)
                triangles.extend([first+i for i in tri] for tri in faces)
            flush()
    assert 30000<=total<=220000, total
    print(f'{chunks} records, {total:,} triangles')

def cameras():
    specs = [
        ('Lexington approach and amber piers',(465,741,1.64),(464,535,4.66),75),
        ('43rd Street along the triangular concourse',(183,514,1.67),(501,534,3.9),70),
        ('Concourse looking toward Lexington',(464,524,1.64),(467,725,4.72),78),
        ('Lexington mural and crown panel',(465,710,1.68),(465,753,7.80),78),
        ('42nd Street elevator lotus doors',(633,426,1.59),(655,408,1.65),77),
    ]
    output=[]
    obstacle=unary_union([octagon(*pos((u,608)),.85) for u in [431,498]])
    for name,eye,target,fov in specs:
        a,b=pos(eye[:2]),pos(target[:2])
        sight=LineString([a,b])
        assert plan.covers(sight) and not obstacle.intersects(sight),name
        output.append([name,world((*a,eye[2])),world((*b,target[2])),fov])
    (OUT/'cameras.json').write_bytes(orjson.dumps(output,option=orjson.OPT_INDENT_2)+b'\n')

if __name__ == '__main__':
    paving()
    wall_system()
    piers()
    fixturework()
    ceiling()
    mural()
    cameras()
    write()
