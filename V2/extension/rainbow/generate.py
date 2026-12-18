#!/usr/bin/env python3
"""Build a color-mesh reconstruction of the Rainbow Room in city coordinates."""
from collections import defaultdict
from math import atan2, cos, pi, sin, tau
from pathlib import Path
import re
import sqlite3

import numpy as np
import orjson
from shapely import constrained_delaunay_triangles, orient_polygons
from shapely.geometry import Polygon, Point, box as rectangle

OUT = Path(__file__).resolve().parent
ROOM = "30 Rockefeller Plaza"
Z0 = 255.650
ROOM_X, ROOM_Y = 58.70, -.50
HX, HY = 10.973, 9.449
BRONZE = '#a38258'
GOLD = '#d6b37e'
LIGHT = '#fff0ce'
PEWTER = '#8b8994'
PLUM = '#504253'
CARPET = '#554950'
WOOD = '#4d2c22'
CRYSTAL = ('#fff8e4', '#d4e8ed', '#97b5ca', '#d0b6cb', '#f3d4aa', '#afc9c7')
MESH = defaultdict(list)


def add(name, color, points, faces):
    MESH[name, color].append((points, faces))


def quad(name, color, points):
    add(name, color, points, [(0, 1, 2), (0, 2, 3)])


def block(name, color, x, y, z, dx, dy, dz, a=0):
    points = [(x + u*cos(a) - v*sin(a), y + u*sin(a) + v*cos(a), z+w)
              for w in (-dz/2, dz/2) for u,v in
              [(-dx/2,-dy/2),(dx/2,-dy/2),(dx/2,dy/2),(-dx/2,dy/2)]]
    quads = [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    add(name, color, points, [(a,b,c) for i,j,k,l in quads for a,b,c in [(i,j,k),(i,k,l)]])


def radial(x,y,r,a,z):
    return x+r*cos(a), y+r*sin(a), z


def revolved(name, color, x, y, profile, n=80, start=0, end=tau, flip=False):
    for (r,z),(s,w) in zip(profile, profile[1:]):
        for i in range(n):
            a,b = [start+(end-start)*j/n for j in (i,i+1)]
            if not r:
                points = [(x,y,z),radial(x,y,s,a,w),radial(x,y,s,b,w)]
            elif not s:
                points = [radial(x,y,r,a,z),(x,y,w),radial(x,y,r,b,z)]
            else:
                points = [radial(x,y,r,a,z),radial(x,y,s,a,w),radial(x,y,s,b,w),radial(x,y,r,b,z)]
            if flip:
                points.reverse()
            add(name,color,points,[(0,i,i+1) for i in range(1,len(points)-1)])


def cylinder(name,color,x,y,z,r,h,n=16):
    revolved(name,color,x,y,[(0,z+h),(r,z+h),(r,z),(0,z)],n)


def rod(name,color,p,q,r,n=7):
    p,q = np.asarray(p),np.asarray(q)
    direction = (q-p)/np.linalg.norm(q-p)
    ax = np.cross(direction, [0,0,1] if abs(direction[2]) < .85 else [0,1,0])
    ax *= r/np.linalg.norm(ax)
    ay = np.cross(direction,ax)
    points = [c+ax*cos(tau*i/n)+ay*sin(tau*i/n) for c in (p,q) for i in range(n)]
    faces = []
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i,j,j+n),(i,j+n,i+n)])
    add(name,color,points,faces)


def crystal(name,x,y,z,r,h,seed=0,n=6):
    rings = [(r,z-h*.10),(r*.69,z+h*.25),(r*.48,z-h*.34)]
    points = [radial(x,y,w,tau*i/n+seed*.23,u) for w,u in rings for i in range(n)]
    points += [(x,y,z+h*.55),(x,y,z-h*.61)]
    for i in range(n):
        j=(i+1)%n
        faces = [(i,j,j+n),(i,j+n,i+n),(i+n,j+n,3*n),
                 (j,i,i+2*n),(j,i+2*n,j+2*n),(j+2*n,i+2*n,3*n+1)]
        for k,face in enumerate(faces):
            add(name,CRYSTAL[(i+k//2+seed)%len(CRYSTAL)],
                [points[index] for index in face],[(0,1,2)])


def surface(name,color,polygon,z,down=False):
    for tri in orient_polygons(constrained_delaunay_triangles(polygon)).geoms:
        points = [(x,y,z) for x,y in list(tri.exterior.coords)[:3]]
        add(name,color,points[::-1] if down else points,[(0,1,2)])


def floor_and_dome():
    name = 'Revolving parquet dance floor'
    woods = ('#9e6846','#a97550','#aa7852','#b18056','#a46f4b','#b38057')
    radii = [0,.30,.55,1.10,1.70,2.22,2.78,3.44,4.06,4.67,4.8768]
    for row,(inner,outer) in enumerate(zip(radii,radii[1:])):
        for i in range(160):
            revolved(name,woods[(i*37+row*11+i//7)%6],0,0,[(inner,.014),(outer,.014)],
                     1,tau*i/160,tau*(i+1)/160)
    for inner,outer,color in [(.28,.31,WOOD),(2.71,2.76,WOOD),(3.52,3.57,WOOD),
                              (3.66,3.69,GOLD),(4.51,4.56,WOOD),(4.69,4.85,WOOD),
                              (4.856,4.873,GOLD)]:
        revolved(name,color,0,0,[(inner,.021),(outer,.021)],160)
    for i in range(10):
        a=tau*i/10
        p=radial(0,0,2.65,a,.024)
        q=radial(0,0,.76,a+pi/10,.024)
        r=radial(0,0,.76,a-pi/10,.024)
        for col,face in [('#e0bb7e',[(0,0,.024),p,q]),(WOOD,[(0,0,.024),r,p])]:
            add(name,col,face,[(0,1,2)])
    for count,rad,width in [(20,3.13,.37),(30,4.10,.36)]:
        for i in range(count):
            a=tau*(i+.5)/count
            p=radial(0,0,rad-width,a,.023)
            q=radial(0,0,rad,a-.063,.023)
            r=radial(0,0,rad+width,a,.023)
            s=radial(0,0,rad,a+.063,.023)
            add(name,WOOD,[p,q,r],[(0,1,2)])
            add(name,'#d3a668',[p,r,s],[(0,1,2)])

    floor=rectangle(-HX,-HY,HX,HY).difference(Point(0,0).buffer(4.8768,quad_segs=40))
    surface('Ballroom carpet',CARPET,floor,0)
    ceiling=rectangle(-HX,-HY,HX,HY).difference(Point(0,0).buffer(6.2484,quad_segs=40))
    surface('Upholstered ceiling surround','#776b77',ceiling,7.03,True)
    shape=[(0,7.98),(.55,7.98),(1.48,7.94),(2.8,7.83),(3.97,7.69),
           (4.32,7.63),(4.35,7.50),(5.28,7.48),(5.87,7.40),(6.15,7.27),
           (6.23,7.13),(6.2484,7.03)]
    shades=['#d3c7c2','#c4bcca','#c3bac7','#beb5c1','#b9acbd','#8c737b',
            '#c4b7bf','#b3a5b6','#9c899f','#937c91','#82717f']
    for profile_start,profile_end,c in zip(shape,shape[1:],shades):
        revolved('Silver-leaf stepped dome',c,0,0,[profile_start,profile_end],160,flip=True)
    for r,z in [(4.34,7.58),(4.50,7.475),(5.82,7.375),(6.17,7.22),(6.23,7.095)]:
        revolved('Dome cove metalwork',GOLD,0,0,[(r-.027,z+.014),(r,z),(r+.027,z+.014)],160,flip=True)
    for r,z in [(4.61,7.466),(6.01,7.31)]:
        revolved('Concealed cove light',LIGHT,0,0,[(r-.045,z+.008),(r+.045,z)],160,flip=True)
    for i in range(36):
        a=tau*i/36
        x,y,_=radial(0,0,7.05,a,0)
        cylinder('Recessed downlight trim',BRONZE,x,y,7.008,.080,.022,12)
        cylinder('Recessed downlight lens',LIGHT,x,y,7.001,.058,.012,12)


def chandelier(x,y,ceiling,scale,label):
    def z(level):
        return ceiling+scale*(level-7.98)
    def p(r,a,h):
        return radial(x,y,r*scale,a,z(h))
    for r,h,d in [(.52,7.86,.12),(.39,7.80,.06),(.22,7.74,.06),(.075,6.47,1.27),
                  (.20,6.35,.12),(.13,5.14,1.21),(.23,5.11,.06)]:
        cylinder(label+' canopy and stem',BRONZE,x,y,z(h),r*scale,d*scale,24)
    for tier,(r,h,num,drop) in enumerate([(1.39,6.16,88,.40),(1.24,5.91,80,.46),
                                           (1.00,5.64,64,.52),(.72,5.37,52,.47),
                                           (.43,5.14,36,.41),(.19,4.97,16,.32)]):
        revolved(label+' concentric mounting rings',GOLD,x,y,
                 [(r*scale-.025,z(h)),(r*scale,z(h)-.02),(r*scale+.021,z(h)+.012)],96)
        if tier in (0,2,4):
            for i in range(12):
                a=tau*i/12
                rod(label+' radial suspension',GOLD,p(.09,a,h+.31),p(r,a,h),.012*scale)
        num = num if scale == 1 else num//2
        for i in range(num):
            a=tau*(i+.5*(tier%2))/num
            xx,yy,hh=p(r,a,h-.075)
            length=drop*(.93+.11*cos(8*a))
            rod(label+' crystal links',GOLD,(xx,yy,hh-.01),p(r,a,h+.012),.009*scale,5)
            crystal(label+' faceted pendants',xx,yy,z(h-.15),.032*scale,.13*scale,i+tier)
            crystal(label+' faceted pendants',xx,yy,z(h-.23-length*.35),
                    .047*scale,length*.54*scale,i+tier+1)
            if i%2==0:
                crystal(label+' faceted pendants',xx,yy,z(h-.24-length*.80),
                        .052*scale,length*.39*scale,i+tier+2)
    for i in range(16):
        a=tau*i/16
        points=[p(r,a,h) for r,h in [(.12,6.42),(.30,6.34),(.62,6.25),(1.08,6.23),(1.39,6.16)]]
        for first,last in zip(points,points[1:]):
            rod(label+' swept arms',GOLD,first,last,.018*scale)
        xx,yy,hh=points[-2]
        cylinder(label+' candle socket',BRONZE,xx,yy,hh,.052*scale,.11*scale,10)
        crystal(label+' candle lights',xx,yy,hh+.16*scale,.036*scale,.15*scale,i)
    crystal(label+' central finial',x,y,z(4.68),.104*scale,.30*scale,2,8)


def solid_platform(name, color, shape, z, low):
    surface(name,color,shape,z)
    for ring in (shape.exterior,*shape.interiors):
        for (x,y),(u,v) in zip(ring.coords,list(ring.coords)[1:]):
            quad(name+' fascia','#665261',[(x,y,low),(u,v,low),(u,v,z),(x,y,z)])


def rail(name, path, base, globe=True):
    for p,q in zip(path,path[1:]):
        for z,r in [(base+.31,.015),(base+.55,.015),(base+.91,.033)]:
            rod(name,BRONZE,(*p,z),(*q,z),r)
    for i,(x,y) in enumerate(path):
        if i%3 and i!=len(path)-1:
            continue
        cylinder(name,BRONZE,x,y,base,.046,.93,12)
        cylinder(name,GOLD,x,y,base+.9,.069,.06,12)
        if globe:
            crystal(name+' crystal globes',x,y,base+1.021,.092,.151,i,10)


def windows():
    for side,length,depth,count in [('north',2*HX,HY,9),('south',2*HX,HY,9),
                                     ('east',2*HY,HX,6)]:
        sign=-1 if side=='south' else 1
        angle=pi/2 if side=='east' else 0
        def at(u,inset,z):
            if side=='east':
                return depth-inset,u,z
            return u,sign*(depth-inset),z
        def panel(name,color,u,inset,z,w,d,h):
            block(name,color,*at(u,inset,z),w,d,h,angle)
        pitch=length/count
        for i in range(count):
            u=-length/2+(i+.5)*pitch
            gap=pitch-.49
            for k in [-1,1]:
                panel('Tall bronze casements',BRONZE,u+k*gap/2,.14,3.57,.064,.12,6.81)
                panel('Pewter mirror jambs',PEWTER,u+k*(gap/2+.077),.082,3.59,.074,.19,6.84)
            for z in [.30,2.47,4.72,6.96]:
                panel('Tall bronze casements',BRONZE,u,.14,z,gap,.12,.057)
            panel('Tall bronze casements',BRONZE,u,.14,3.61,.032,.083,6.60)
            panel('Window sills and radiator covers','#74616c',u,.29,.17,gap,.46,.33)
            panel('Window sill metal caps',GOLD,u,.31,.346,gap,.50,.021)
            for j in range(int(gap/.105)):
                panel('Radiator grille',PEWTER,u-gap/2+.055+j*.105,.526,.173,.025,.012,.165)
            panel('Window veil suspension',PEWTER,u,.225,6.88,gap,.060,.035)
            for j in range(6):
                q=u+gap*((j+.5)/6-.5)
                inset=.253+.07*cos(j*pi/4)
                rod('Crystal veil wires','#a6a2ae',at(q,inset,.59),at(q,inset,6.88),.004,4)
                for k in range(14):
                    h=.72+k*.454+.053*(j%3)
                    crystal('Window veils',*at(q,inset,h),.019+(k%5==0)*.012,
                            .073+(k%5==0)*.043,j+k+i,4)
            if i<count-1:
                p=u+pitch/2
                panel('Fabric-covered window piers',PLUM,p,.095,3.58,.35,.19,6.9)
                if i%2==0:
                    panel('Crystal wall sconce mounting',BRONZE,p,.224,3.66,.24,.1,.65)
                    for j in range(5):
                        y=p+(j-2)*.047
                        crystal('Crystal wall sconces',*at(y,.34,3.61+.054*(2-abs(j-2))),
                                .035,.39-.039*abs(j-2),i+j)
        for z,h,c in [(6.987,.09,GOLD),(.095,.19,'#3c303b')]:
            panel('Perimeter stringcourse',c,0,.19,z,length,.32,h)


def stage_and_terraces():
    for sign in [-1,1]:
        sector=rectangle(3.6,3.10 if sign>0 else -HY+.08,HX-.10,HY-.08 if sign>0 else -3.10)
        shape=sector.difference(Point(0,0).buffer(7.36,quad_segs=48))
        solid_platform('Curved eastern dining terraces','#695462',shape,.45,0)
        a,b=(.45,1.04) if sign>0 else (-1.04,-.45)
        rail('Bronze terrace rails',[radial(0,0,7.44,a+(b-a)*i/18,0)[:2] for i in range(19)],.45)
        for i in range(3):
            block('Terrace access treads','#75606d',8.1,sign*(2.24+i*.285),.075*(i+1),
                  1.68,.29,.15*(i+1))
            block('Terrace stair nosing',GOLD,8.1,sign*(2.10+i*.285),.149*(i+1),
                  1.68,.021,.016)
    block('Raised northwest entrance',CARPET,-9.56,7.33,.37,2.65,4.06,.74)
    for i in range(4):
        x=-7.68+i*.34
        block('Northwest entrance stairs','#715d68',x,7.34,.073*(4-i),.35,2.12,.146*(4-i))
        block('Northwest stair bronze nosing',GOLD,x+.16,7.34,.146*(4-i),.025,2.12,.02)
    rail('Entrance brass handrail',[(-10.1+i*.36,6.02) for i in range(7)],.74)
    stage=rectangle(-HX+.06,-3.84,-6.84,3.84).intersection(Point(-10.50,0).buffer(3.94,quad_segs=48))
    solid_platform('West bandstand',WOOD,stage,.31,0)
    balcony=rectangle(-HX+.08,-3.05,-8.17,3.05).intersection(Point(-10.64,0).buffer(3.27,quad_segs=48))
    solid_platform('Entertainers balcony',PLUM,balcony,3.05,2.82)
    rail('Balcony bronze balustrade',[(-8.18-.10*(i/9-1)**2,-2.08+4.16*i/18) for i in range(19)],3.05)
    for sign in [-1,1]:
        for i in range(16):
            y=sign*(5.94-.20*i)
            x=-10.08+.21*sin(i*pi/15)
            block('Balcony stair run',PLUM,x,y,.095*(i+1),1.12,.206,.19*(i+1))
            block('Balcony stair nosing',BRONZE,x,y+.095*sign,.19*(i+1),1.12,.028,.021)
            if i:
                rod('Balcony stair handrail',GOLD,(x+.54,y+.20*sign,.19*i+.82),
                    (x+.54,y,.19*(i+1)+.82),.025)
    for i in range(20):
        y=-3.8+i*.399
        x=-10.78+.40*(y/3.8)**2
        a=atan2(.80*y/3.8**2,1)+pi/2
        block('Curved bandstand mirror screen',('#777783','#8e8b91','#aaa1a4')[i%3],
              x,y,1.56,.398,.055,2.5,a)
        block('Mirror screen bronze divisions',BRONZE,x+.036,y-.19,1.56,.024,.04,2.5,a)
        block('Entertainers balcony fluted backing',('#383047','#524153','#463448')[i%3],
              -10.72,y,4.88,.18,.402,3.72)
    for x,y in [(-8.9,-6.7),(-8.9,6.7)]:
        chandelier(x,y,7.03,.48,'Satellite chandelier')
    for s in (-1,1):
        block('Smoky east alcove mirror pier',PEWTER,10.46,s*2.75,3.60,.58,.54,6.72)
        for j in range(5):
            block('Mirror pier bronze flutes',GOLD,10.153,s*2.75+(j-2)*.091,3.60,.034,.026,6.68)
    for y,w in [(-7.7,3.35),(7.75,3.23)]:
        block('West fabric wall',PLUM,-10.88,y,3.51,.18,w,7.02)
    block('West wall backing',PLUM,-10.94,0,3.5,.045,2*HY,7.0)
    bandstand_details()


def bandstand_details():
    for x,y in [(-8.55,-1.65),(-8.40,0),(-8.55,1.65)]:
        cylinder('Music stand pedestal','#342e36',x,y,.31,.17,.033)
        rod('Music stand stem',BRONZE,(x,y,.33),(x,y,1.43),.016)
        block('Music stand score panel','#3c343b',x,y,1.44,.08,.51,.32)
        block('Sheet music','#e3d8c8',x+.05,y,1.45,.012,.45,.25)
        chair(x-.65,y,.31,pi,'#756473')
    block('Piano case','#29232c',-9.60,-2.52,1.12,1.47,.94,.19,.22)
    block('Piano keys','#eee1cc',-8.89,-2.36,1.035,.22,.78,.045,.22)
    for i in range(21):
        block('Black piano keys','#252025',-8.91,-2.70+i*.032,1.061,.115,.013,.023,.22)
    for x,y in [(-9.96,-2.79),(-9.77,-2.18),(-9.13,-2.44)]:
        rod('Piano tapered legs','#332832',(x,y,.31),(x,y,1.08),.046)


def chair(x,y,z,a,color):
    name='Upholstered dining chairs'
    def p(u,v,h):
        return x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z+h
    for u in [-.19,.19]:
        for v in [-.18,.18]:
            rod(name+' hardwood frames',WOOD,p(u*1.08,v*1.1,0),p(u,v,.48),.023)
    block(name+' seat welting',BRONZE,*p(0,0,.432),.47,.48,.047,a)
    block(name+' seat cushions',color,*p(0,0,.48),.47,.48,.085,a)
    for v in [-.191,.191]:
        rod(name+' back uprights',BRONZE,p(.191,v,.46),p(.268,v,.95),.021)
    for i in range(7):
        u=.243+.029*cos((i-3)*pi/8)
        block(name+' padded back',color,*p(u,(i-3)*.059,.766),.070,.060,.29,a)
    rod(name+' crown rail',BRONZE,p(.269,-.212,.914),p(.269,.212,.914),.019)


def table(x,y,z,r,seats,phase,color):
    name='Set dining tables'
    cylinder(name+' pedestal foot',BRONZE,x,y,z,.30,.05)
    cylinder(name+' pedestal',WOOD,x,y,z+.043,.103,.69)
    for i in range(56):
        a,b=tau*i/56,tau*(i+1)/56
        v=r-.012+(i%2)*.024
        w=r-.012+((i+1)%2)*.024
        points=[radial(x,y,v,a,z+.19),radial(x,y,w,b,z+.19),
                radial(x,y,r,b,z+.749),radial(x,y,r,a,z+.749)]
        quad(name+' pleated linen',('#eee1d2','#d8c8bc','#e0cfc1','#f3e6da')[i%4],points)
    revolved(name+' linen top','#f0e5d9',x,y,[(0,z+.75),(r,z+.75)],56)
    cylinder(name+' votive base',GOLD,x,y,z+.751,.065,.10,14)
    crystal(name+' votive glass',x,y,z+.879,.051,.10,0)
    for i in range(5):
        a=i*tau/5
        u,v,h=radial(x,y,.103,a,z+.972+.024*sin(i*4.5))
        rod(name+' centerpiece stems','#63725b',(x,y,z+.77),(u,v,h),.008,5)
        for j in range(4):
            xx,yy,zz=radial(u,v,.026,tau*j/4,h)
            crystal(name+' small pale flowers',xx,yy,zz,.020,.031,i+j,4)
    for i in range(seats):
        a=phase+i*tau/seats
        u,v,h=radial(x,y,r+.30,a,z)
        chair(u,v,h,a,color)
        u,v,h=radial(x,y,r-.244,a,z+.752)
        cylinder(name+' charger',GOLD,u,v,h,.132,.012,14)
        cylinder(name+' china','#fff5e7',u,v,h+.012,.112,.014,14)
        block(name+' folded napkins','#ad919e',u,v,h+.034,.135,.062,.021,a+.35)
        for j in [-1,1]:
            m,n,_=radial(u,v,j*.158,a+pi/2,h)
            block(name+' silverware',PEWTER,m,n,h+.008,.164,.013,.013,a)
        m,n,_=radial(u,v,-.130,a-.8,h)
        rod(name+' stemware foot and stem',PEWTER,(m,n,h),(m,n,h+.112),.010,5)
        revolved(name+' stemware bowl','#d1e1e2',m,n,[(.019,h+.108),(.043,h+.162),(.034,h+.201)],8)


def furnish():
    for side in [-1,1]:
        for x in [-5.86,-2.94,0,2.94]:
            table(x,side*7.74,0,.76,5,pi/10,'#796571')
        for x in [5.86,8.91]:
            table(x,side*7.74,.45,.78,5,.23,'#82717e')
        table(9.29,side*4.87,.45,.70,4,.36,'#82717e')
    table(8.37,0,0,.81,5,.35,'#796571')
    table(-8.29,-6.65,0,.68,4,.20,'#796571')
    for side in [-1,1]:
        for i in range(12):
            a=side*(.14+.064*i)
            x,y,z=radial(0,0,6.28,a,0)
            revolved('Carpet border embroidery','#876c76',x,y,[(.024,.008),(.039,.008)],8)


CAMERAS = [
    ('Northwest entrance across the ballroom',(-8.85,7.40,2.43),(1.40,-.30,2.79),88),
    ('East aisle toward the bandstand',(7.18,-1.26,1.62),(-2.35,.24,2.85),92),
    ('South aisle across the compass rose',(-.90,-6.45,1.61),(0,1.12,2.95),94),
    ('Under the silver-leaf dome',(-4.85,-3.08,1.65),(0,0,4.14),82),
]


def placement():
    source = (OUT/'../../Manhattan.sqlite').resolve()
    with sqlite3.connect(f'{source.as_uri()}?mode=ro',uri=True) as db:
        cx,cy,blob=db.execute(
            'SELECT x,y,packet FROM geometry WHERE layer=? AND name=? AND key=?',
            ('towers',ROOM,'towers-52')).fetchone()
    _,_,_,_,points,_=orjson.loads(blob)
    shell=np.asarray(points)
    upper=shell[shell[:,2]==263.293,:2]
    delta=upper[:,None,:]-upper[None,:,:]
    candidates=delta[(delta[:,:,0]>0)&(delta[:,:,1]<0)]
    # Across-block shell edge is longer than 80 m at this setback.
    edge=min(candidates,key=lambda candidate: abs(np.linalg.norm(candidate)-84.4))
    assert abs(np.linalg.norm(edge)-84.4)<.002
    east=edge/np.linalg.norm(edge)
    north=np.array([-east[1],east[0]])
    rotation=np.array([east,north])
    origin=np.array([cx,cy])
    local=(shell[:,:2]-origin)@rotation.T
    for level,bounds in [(251.293,[-19.2,-16.25,76.,15.45]),
                         (263.293,[-14.50,-15.45,69.90,14.45]),
                         (270.293,[3.95,-11.25,69.85,10.25])]:
        tier=local[shell[:,2]==level]
        np.testing.assert_allclose([*tier.min(0),*tier.max(0)],bounds,atol=.002)
    return origin,rotation


def packets():
    for (name,color),parts in MESH.items():
        vertices,triangles=[],[]
        for points,faces in parts:
            if len(vertices)+len(points)>24000:
                yield name,color,vertices,triangles
                vertices,triangles=[],[]
            start=len(vertices)
            vertices.extend(points)
            triangles.extend(tuple(start+i for i in face) for face in faces)
        if vertices:
            yield name,color,vertices,triangles


def world(local,origin,rotation):
    local=np.array(local,dtype=float)
    local[...,:2]=(local[...,:2]+[ROOM_X,ROOM_Y])@rotation+origin
    local[...,2]+=Z0
    return local.round(5).tolist()


def validate(path,cameras_path,origin,rotation):
    count=total=largest=0
    triangles=[]
    with path.open('rb') as stream:
        for line in stream:
            name,color,vertices,faces=orjson.loads(line)
            v=np.array(vertices)
            f=np.array(faces)
            assert name and re.fullmatch(r'#[0-9a-fA-F]{6}',color)
            assert v.ndim==f.ndim==2 and v.shape[1]==f.shape[1]==3
            assert 0<len(v)<=24000 and len(f) and np.isfinite(v).all()
            assert f.dtype.kind in 'iu' and f.min()>=0 and f.max()<len(v)
            t=v[f]
            area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)
            assert (area>1e-10).all(),name
            east_north=(v[:,:2]-origin)@rotation.T
            shell_east=np.interp(v[:,2],[251.293,263.293,270.293],[76,69.9,69.85])
            shell_north=np.interp(v[:,2],[251.293,263.293,270.293],[15.45,14.45,10.25])
            shell_south=np.interp(v[:,2],[251.293,263.293,270.293],[-16.25,-15.45,-11.25])
            assert (east_north[:,0]<shell_east+.002).all(),name
            assert (east_north[:,1]<shell_north).all() and (east_north[:,1]>shell_south).all()
            count+=1
            total+=len(f)
            largest=max(largest,len(v))
            triangles.append(t)
    assert 30000<=total<=220000
    t=np.concatenate(triangles)
    e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0]
    cameras=orjson.loads(cameras_path.read_bytes())
    assert len(cameras)>=3
    for name,eye,target,fov in cameras:
        assert 0<fov<180
        direction=np.subtract(target,eye)
        h=np.cross(direction,e2)
        determinant=np.einsum('ij,ij->i',e1,h)
        mask=np.abs(determinant)>1e-10
        offset=np.subtract(eye,t[mask,0])
        q=np.cross(offset,e1[mask])
        u=np.einsum('ij,ij->i',offset,h[mask])/determinant[mask]
        v=(q@direction)/determinant[mask]
        d=np.einsum('ij,ij->i',e2[mask],q)/determinant[mask]
        assert not np.any((u>=0)&(v>=0)&(u+v<=1)&(d>0.0001)&(d<.9999)),name
    print(f'{count} packets, {total:,} triangles, maximum {largest:,} vertices per packet')
    print(f'{len(cameras)} clear camera sightlines, registration and mesh checks passed')


def main():
    origin,rotation=placement()
    floor_and_dome()
    windows()
    stage_and_terraces()
    chandelier(0,0,7.98,1,'Central Caldwell-style chandelier')
    furnish()
    destination=OUT/'rainbow.jsonl'
    cameras=OUT/'cameras.json'
    with destination.open('wb') as stream:
        for name,color,vertices,faces in packets():
            stream.write(orjson.dumps([name,color,world(vertices,origin,rotation),faces],
                                       option=orjson.OPT_APPEND_NEWLINE))
    cameras.write_bytes(orjson.dumps(
        [[name,world(eye,origin,rotation),world(target,origin,rotation),fov]
         for name,eye,target,fov in CAMERAS],option=orjson.OPT_INDENT_2|orjson.OPT_APPEND_NEWLINE))
    validate(destination,cameras,origin,rotation)
    print('Dance floor center',world((0,0,0),origin,rotation))


if __name__=='__main__':
    main()
