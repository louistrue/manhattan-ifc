#!/usr/bin/env python3
"""Build the schematic Central Park Club fit-out in Manhattan scene coordinates."""
from collections import defaultdict
from math import cos, pi, sin
from pathlib import Path
import json
import random
import re
import sqlite3

import numpy as np
import orjson
from shapely.geometry import Point, Polygon

OUT = Path(__file__).resolve().parent
DATABASE = OUT.parents[2] / 'Manhattan.sqlite'
ANGLE = np.array([[.88308428, -.46921441], [.46921441, .88308428]])
FLOOR = 330.784
HEIGHT = 3.84
# Main shell's eight planes inset for taper during the height of the fit-out.
ENVELOPE = [(-24.84,-15.56),(-23.08,-17.32),(19.05,-17.32),(20.81,-15.56),
            (20.81,17.56),(19.05,19.32),(-23.08,19.32),(-24.84,17.56)]
rng = random.Random(217)
meshes = defaultdict(list)

PEARL = '#ded1bd'
CREAM = '#f5e9d6'
GOLD = '#c5a05b'
BRASS = '#9a7447'
LIGHT = '#ffe6a9'
SAPPHIRE = '#364762'
VELVET = '#4f526e'
BLACK = '#211e22'
DARK = '#302824'
STONE = '#433a3a'
WALNUT = '#624332'
SILVER = '#a19d98'
ROSE = '#a84770'


def add(name, color, vertices, faces):
    meshes[name, color].append((vertices, faces))


def solid(name, color, ring, bottom, top):
    n = len(ring)
    vertices = [(x, y, z) for z in (bottom, top) for x, y in ring]
    faces = [(0, i + 1, i) for i in range(1, n - 1)]
    faces += [(n, n + i, n + i + 1) for i in range(1, n - 1)]
    for i in range(n):
        j = (i + 1) % n
        faces.extend(((i, j, j + n), (i, j + n, i + n)))
    add(name, color, vertices, faces)


def rectangle(x, y, width, depth, angle=0, radius=0):
    if not radius:
        ring = [(-width/2, -depth/2), (width/2, -depth/2),
                (width/2, depth/2), (-width/2, depth/2)]
    else:
        corners = [(width/2-radius, -depth/2+radius), (width/2-radius, depth/2-radius),
                   (-width/2+radius, depth/2-radius), (-width/2+radius, -depth/2+radius)]
        ring = [(u + radius*cos(a), v + radius*sin(a))
                for i, (u, v) in enumerate(corners)
                for a in [(i-1)*pi/2 + j*pi/8 for j in range(5)]]
    return [(x+u*cos(angle)-v*sin(angle), y+u*sin(angle)+v*cos(angle)) for u,v in ring]


def box(name, color, x, y, width, depth, bottom, top, angle=0, radius=0):
    solid(name, color, rectangle(x, y, width, depth, angle, radius), bottom, top)


def band(name, color, a, b, width, bottom, top):
    from math import atan2, hypot
    dx, dy = b[0]-a[0], b[1]-a[1]
    box(name, color, (a[0]+b[0])/2, (a[1]+b[1])/2,
        hypot(dx, dy), width, bottom, top, atan2(dy, dx))


def lathe(name, color, x, y, profile, n=12):
    vertices = [(x+r*cos(2*pi*i/n), y+r*sin(2*pi*i/n), z)
                for z,r in profile for i in range(n)]
    faces = [(0, i+1, i) for i in range(1,n-1)]
    for k in range(len(profile)-1):
        for i in range(n):
            a=k*n+i
            b=k*n+(i+1)%n
            faces.extend(((a,b,b+n),(a,b+n,a+n)))
    end=(len(profile)-1)*n
    faces.extend((end,end+i,end+i+1) for i in range(1,n-1))
    add(name,color,vertices,faces)


def chair(x, y, angle, color, scale=1, club=False):
    name = 'Upholstered club chairs' if club else 'Upholstered dining chairs'
    def p(u,v):
        return x+scale*(u*cos(angle)-v*sin(angle)), y+scale*(u*sin(angle)+v*cos(angle))
    for u in (-.20,.20):
        for v in (-.19,.19):
            a,b=p(u,v)
            lathe(name+' feet', BRASS, a,b, [(0,.023),(.42,.033)],8)
    box(name,color,x,y,.57*scale,.55*scale,.40,.54,angle,.105*scale)
    a,b=p(0,.23)
    box(name,color,a,b,.57*scale,.15*scale,.49,.89,angle,.067*scale)
    if club:
        for u in (-.255,.255):
            a,b=p(u,.015)
            box(name,color,a,b,.12*scale,.50*scale,.49,.68,angle,.055*scale)


def sofa(x,y,angle,color,length=2.25):
    name='Tailored lounge sofas and banquettes'
    def p(u,v):
        return x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle)
    box(name,BRASS,x,y,length-.14,.71,.02,.13,angle,.12)
    box(name,color,x,y,length,.86,.11,.43,angle,.19)
    a,b=p(0,.31)
    box(name,color,a,b,length,.23,.40,.84,angle,.105)
    for u in (-length*.36,length*.36):
        a,b=p(u,.15)
        box('Velvet and silk throw pillows',PEARL if color==SAPPHIRE else VELVET,
            a,b,.38,.23,.46,.70,angle+.15,.08)


def flowers(x,y,z,large=False):
    s=1.7 if large else 1
    lathe('Bud vases',GOLD,x,y,[(z,.056*s),(z+.02,.071*s),(z+.13*s,.046*s),(z+.18*s,.049*s)])
    for _ in range(5 if large else 3):
        u=x+rng.uniform(-.07,.07)*s
        v=y+rng.uniform(-.07,.07)*s
        h=z+rng.uniform(.21,.34)*s
        lathe('Flower stems','#60714b',u,v,[(z+.10*s,.008),(h,.006)],5)
        lathe('Orchid and rose arrangements',rng.choice([ROSE,CREAM,'#a36c92']),u,v,
              [(h-.02,.022*s),(h,.045*s),(h+.025,.030*s)],7)


def table(x,y,r=.7,round_top=True,formal=False):
    name='Set banquet tables' if formal else 'Black lacquer and bronze tables'
    top=.76
    lathe(name,BRASS,x,y,[(0,.31),(.035,.31),(.07,.12),(.72,.09)])
    if round_top:
        lathe(name,BRASS,x,y,[(.71,r),(.75,r),(.755,r-.015)],24)
        lathe(name,CREAM if formal else BLACK,x,y,[(.75,r-.018),(.76,r-.018)],24)
    else:
        box(name,BRASS,x,y,2*r,2*r,.71,.75,0,.06)
        box(name,BLACK,x,y,2*r-.035,2*r-.035,.75,top,0,.05)
    flowers(x,y,top)
    return top


def place_setting(x,y,z=.76):
    lathe('Porcelain plates with gilded rims',GOLD,x,y,[(z,.105),(z+.012,.115)],10)
    lathe('Porcelain plates',CREAM,x,y,[(z+.012,.104),(z+.020,.102)],10)
    lathe('Stemware','#b6b9b2',x+.115,y+.10,
          [(z,.024),(z+.014,.020),(z+.063,.008),(z+.074,.026),(z+.12,.032)],8)


def coffee(x,y):
    box('Polished cocktail table',BRASS,x,y,1.72,1.02,.33,.39,0,.16)
    box('Polished cocktail table',BLACK,x,y,1.66,.96,.39,.42,0,.15)
    for dx in (-.61,.61):
        for dy in (-.31,.31):
            box('Polished cocktail table',BRASS,x+dx,y+dy,.056,.056,0,.35)
    flowers(x,y,.42,True)
    for i in range(3):
        box('Art monographs',[PEARL,SAPPHIRE,GOLD][i],x+.47,y+.19,.34,.23,
            .42+.026*i,.445+.026*i,i*.08)


def wall(a,b,color,base=0,top=HEIGHT,width=.18):
    band('Interior partitions',color,a,b,width,base,top)


def floor(x0,x1,y0,y1,finish):
    box('Finished floors',finish,(x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0,-.12,0)


def ceiling(x0,x1,y0,y1,nx,ny,kind):
    xmid,ymid=(x1+x0)/2,(y1+y0)/2
    dx,dy=(x1-x0)/nx,(y1-y0)/ny
    box('Ceiling substrate', BLACK if kind!='ballroom' else PEARL,
        xmid,ymid,x1-x0,y1-y0,HEIGHT-.08,HEIGHT)
    for i in range(nx):
        for j in range(ny):
            x,y=x0+(i+.5)*dx,y0+(j+.5)*dy
            if kind=='dining':
                box('Charcoal Rubelli ceiling panels', '#2d2834',x,y,dx-.05,dy-.05,3.63,3.73)
                for _ in range(20):
                    u=x+rng.uniform(-.42,.42)*dx
                    v=y+rng.uniform(-.42,.42)*dy
                    lathe('Fiber-optic ceiling points',rng.choice([LIGHT,CREAM,SILVER]),
                          u,v,[(3.612,.008),(3.63,.011)],5)
                continue
            pale=kind=='ballroom'
            box('Luminous coffer backing',CREAM if pale else '#a9947d',
                x,y,dx-.14,dy-.14,3.69,3.78)
            for u,v,w,d in [(x,y-dy/2,dx,.13),(x,y+dy/2,dx,.13),
                            (x-dx/2,y,.13,dy-.13),(x+dx/2,y,.13,dy-.13)]:
                box('Coffer grid',GOLD if pale else BLACK,u,v,w,d,3.48,3.70)
            if pale:
                for s in (-1,1):
                    box('Coffer cove strips',LIGHT,x,y+s*(dy*.5-.18),dx-.28,.055,3.648,3.68)
                    box('Coffer cove strips',LIGHT,x+s*(dx*.5-.18),y,.055,dy-.28,3.648,3.68)
            else:
                lathe('Coffer intersections',GOLD,x-dx/2,y-dy/2,[(3.448,.041),(3.49,.044)],8)


def parquet(x0,x1,y0,y1):
    palette=['#4a3027','#553628','#624132','#392827','#52372f']
    for j in range(round((y1-y0)/.19)):
        y=y0+(j+.5)*.19
        for x in np.linspace(x0+.64,x1-.64,round((x1-x0)/1.30)):
            box('Walnut parquet',rng.choice(palette),x,y,1.24,.185,.001,.009)
    for x in np.arange(x0+1.3,x1-1.1,2.25):
        for y in np.arange(y0+1.25,y1-1.1,2.22):
            ring=[(x,y-1.05),(x+1.05,y),(x,y+1.05),(x-1.05,y)]
            for a,b in zip(ring,ring[1:]+ring[:1]):
                band('Brass diamond floor inlay',GOLD,a,b,.038,.009,.016)
            box('Brass diamond floor inlay',GOLD,x,y,.105,.105,.009,.017,pi/4)


def drapery(x,y,angle):
    for i in range(17):
        u=(i-8)*.049
        lathe('Pleated champagne curtains',PEARL if i%3 else '#beab91',
              x+u*cos(angle),y+u*sin(angle),[(.06,.040),(3.48,.040)],8)


def chandelier(x,y):
    lathe('Ballroom chandelier stems',BRASS,x,y,[(2.80,.035),(3.70,.035)],10)
    for count,r,z in [(12,.49,2.97),(8,.32,2.75)]:
        for i in range(count):
            a=2*pi*i/count
            u,v=x+r*cos(a),y+r*sin(a)
            band('Chandelier brass arms',BRASS,(x,y),(u,v),.035,z+.13,z+.17)
            lathe('Chandelier pendant glass',LIGHT,u,v,[(z,.028),(z+.06,.054),(z+.26,.038)],10)


def piano(x,y):
    name='Open black grand piano'
    shape=[(-.72,-.75),(.72,-.75),(.71,.10),(.55,.54),(.24,.96),(-.08,1.08),
           (-.42,.98),(-.57,.73),(-.58,.35),(-.72,.14)]
    ring=[(x+u,y+v) for u,v in shape]
    # The outline is concave. Triangulate top and bottom independently.
    from shapely import constrained_delaunay_triangles
    for triangle in constrained_delaunay_triangles(Polygon(ring)).geoms:
        coords=list(triangle.exterior.coords)[:3]
        if not triangle.exterior.is_ccw:
            coords.reverse()
        for z,flip in [(.69,True),(1.01,False)]:
            add(name,BLACK,[(u,v,z) for u,v in coords],[(2,1,0) if flip else (0,1,2)])
        lid=[(u,v,1.04+.64*(u-x+.72)) for u,v in coords]
        add(name,BLACK,lid,[(0,1,2),(2,1,0)])
    for a,b in zip(ring,ring[1:]+ring[:1]):
        band(name,BLACK,a,b,.033,.69,1.015)
    for u,v in [(-.59,-.63),(.57,-.63),(-.20,.85)]:
        lathe(name,BLACK,x+u,y+v,[(0,.042),(.10,.056),(.70,.049)])
    box(name,BLACK,x,y-.84,1.40,.28,.69,.79)
    for i in range(52):
        u=x+(i-25.5)*.024
        box('Grand piano keyboard',CREAM,u,y-.88,.022,.18,.79,.801)
        if i<51 and i%7 in (0,1,3,4,5):
            box('Grand piano keyboard',BLACK,u+.012,y-.833,.013,.103,.801,.823)
    box(name,BLACK,x+.46,y+.12,.022,.026,1.01,1.78)
    box('Piano bench',SAPPHIRE,x,y-1.39,.93,.46,.36,.46,0,.07)
    for u in (-.35,.35):
        for v in (-.15,.15):
            box('Piano bench',BLACK,x+u,y-1.39+v,.055,.055,0,.38)


def ballroom():
    floor(-24.63,-8,-17.25,19.24,'#a69d91')
    ceiling(-24.50,-8.18,-17.20,19.15,4,10,'ballroom')
    for y in [-14,-9,-4,1,6,11,16]:
        drapery(-24.51,y,pi/2)
    for x in [-21.8,-17.4,-12.9]:
        drapery(x,19.02,0)
    for n in range(5):
        box('Carpet border piping',GOLD,-16.35,(-13.9+n*6.4),14.2,.038,.004,.014)
    for x,y in [(-20.3,13),(-13.2,12)]:
        sofa(x,y-1.4,pi,SAPPHIRE)
        coffee(x,y)
        chair(x-1.65,y,pi/2,PEARL,1.18,True)
        chair(x+1.65,y,-pi/2,PEARL,1.18,True)
    piano(-21.1,16.65)
    for x in (-20.6,-12.15):
        for y in (-12.25,-7,-1.75,3.5,8.0):
            table(x,y,.93,formal=True)
            for i in range(12):
                a=2*pi*i/12
                # Compact ballroom seating used for a banquet configuration.
                chair(x+1.51*cos(a),y+1.51*sin(a),a-pi/2,PEARL,.89)
                place_setting(x+.74*cos(a),y+.74*sin(a))
    for y in (-12.25,-3.9,4.6):
        chandelier(-16.35,y)
    for lo,hi in [(-17.2,-9.2),(-6.8,2.6),(4.9,11.3),(13.5,19.15)]:
        wall((-8,lo),(-8,hi),PEARL)
    for y in np.arange(-16.7,19,1.5):
        if not any(lo<y<hi for lo,hi in [(-9.3,-6.7),(2.5,5),(11.2,13.6)]):
            box('Ballroom wall pilasters',GOLD,-8.14,y,.10,.038,.10,3.48)


def bar():
    floor(-7.9,8.7,5,19.24,DARK)
    parquet(-7.78,8.58,5.15,19.1)
    ceiling(-7.78,8.55,5.1,19.1,6,6,'bar')
    wall((-7.79,5.10),(6.12,5.10),BLACK)
    wall((8.24,5.10),(8.56,5.10),BLACK)
    # Back bar against the south wall. Shelving faces the north window wall.
    for x in np.linspace(-5.6,4.6,5):
        box('Mirror and illuminated back bar', '#a88157',x,5.25,2.48,.08,.80,3.30)
        for dx in (-1.24,1.24):
            box('Back-bar frame',BLACK,x+dx,5.47,.075,.41,.74,3.42)
        for z in (1.04,1.57,2.10,2.63,3.16):
            box('Back-bar shelves',BLACK,x,5.51,2.44,.45,z-.048,z)
            box('Bottle shelf lighting',LIGHT,x,5.72,2.42,.018,z-.032,z-.01)
            for u in np.linspace(x-1.04,x+1.04,13):
                h=rng.uniform(.21,.40)
                r=rng.uniform(.033,.056)
                lathe('Back-bar bottles',rng.choice(['#6c4a2c','#3d4b32','#9b683a','#76453b','#a08c69']),
                      u,5.52+rng.uniform(-.06,.06),
                      [(z,r),(z+h*.61,r),(z+h*.76,r*.50),(z+h,r*.50)],9)
    box('Black marble bar fascia',BLACK,-.50,6.88,12.72,.86,.05,1.10)
    box('Black marble bar top',STONE,-.50,6.88,12.88,1.09,1.06,1.15,0,.06)
    box('Satin brass bar rails',GOLD,-.50,7.34,12.68,.05,.17,.22)
    for x in np.linspace(-6.58,5.58,57):
        box('Reeded bar fascia',BRASS,x,7.313,.022,.033,.20,1.06)
    for x in np.linspace(-5.95,5.0,12):
        lathe('Bar stools',BRASS,x,7.99,[(0,.21),(.045,.21),(.06,.035),(.71,.037)],10)
        lathe('Bar stools',BLACK,x,7.99,[(.69,.18),(.74,.217),(.80,.205)],16)
    for x in (-4.63,-.5,3.63):
        band('Roll & Hill-inspired cigar pendants',GOLD,(x-1.3,6.90),(x+1.3,6.90),.16,2.56,2.74)
        band('Cigar pendant diffusers',LIGHT,(x-1.22,6.903),(x+1.22,6.903),.14,2.54,2.65)
        for dx in (-.95,.95):
            box('Cigar pendant rods',BRASS,x+dx,6.90,.025,.025,2.70,3.73)
    for y in (11.2,14.9,17.55):
        sofa(-7.38,y,pi/2,PEARL,1.9)
        table(-5.96,y,.52,False)
        chair(-4.91,y,-pi/2,DARK)
        table(6.35,y,.5)
        chair(5.37,y,pi/2,PEARL,1.12,True)
        chair(7.35,y,-pi/2,PEARL,1.12,True)
    for x,y in [(-1.7,12),(2.4,12),(-1.7,16),(2.4,16)]:
        table(x,y,.56,False)
        for dx,dy,a in [(-1.03,0,pi/2),(1.03,0,-pi/2),(0,-1.03,pi),(0,1.03,0)]:
            chair(x+dx,y+dy,a,BLACK)
    for y in (9.2,9.7,10.2,16.8,17.3,17.8,18.3):
        for u in (8.35,8.58,8.81):
            box('Art Deco brass screens',BRASS,u,y,.026,.034,.02,3.50)
    for z in (.30,.68,1.42,2.29,3.17):
        for yl,yh in [(9.16,10.24),(16.75,18.35)]:
            band('Art Deco brass screens',GOLD,(8.8,yl),(8.8,yh),.027,z,z+.023)


def dining():
    floor(-7.9,9.1,-17.24,-5.15,'#57433d')
    ceiling(-7.88,9.05,-17.16,-5.18,6,4,'dining')
    wall((-7.9,-5.1),(-3.4,-5.1),DARK)
    wall((-1.1,-5.1),(9.1,-5.1),DARK)
    wall((9.1,-17.2),(9.1,-5.1),DARK)
    for x in (-5.4,-1.5,3.0,7.0):
        sofa(x,-16.62,0,VELVET,2.5)
    for x in (-5.4,-1.5,3.0,7.0):
        for y in (-15.15,-11.5,-7.8):
            table(x,y,.69)
            for i in range(4):
                a=pi*i/2
                if y!=-15.15 or i!=3:
                    chair(x+1.08*cos(a),y+1.08*sin(a),a-pi/2,PEARL)
                place_setting(x+.48*cos(a),y+.48*sin(a))
            lathe('Dining pendant drop',BRASS,x,y,[(2.75,.013),(3.62,.013)],8)
            lathe('Dining pendant globes',LIGHT,x,y,
                  [(2.57,.04),(2.61,.095),(2.71,.116),(2.79,.072),(2.82,.03)],16)


def cigar():
    floor(8.7,20.45,7,18.96,'#3d3029')
    ceiling(8.82,20.45,7.15,18.94,4,4,'bar')
    wall((8.8,7.08),(20.45,7.08),BLACK)
    wall((20.45,7.08),(20.45,17.36),DARK)
    for x in np.linspace(10.0,18.8,6):
        box('Cognac display backing',WALNUT,x,7.25,1.71,.20,.16,3.30)
        for z in (.66,1.21,1.76,2.31,2.86):
            box('Cognac display brass ledges',BRASS,x,7.48,1.69,.36,z-.06,z)
            for u in np.linspace(x-.66,x+.66,7):
                lathe('Cognac and wine bottles',rng.choice(['#6e4429','#47513b','#774137']),u,7.44,
                      [(z,.069),(z+.19,.068),(z+.24,.026),(z+.32,.024)],10)
    for x in (11.5,16.9):
        for y in (10.1,15.2):
            box('Wine lounge rug borders',GOLD,x,y,4.45,3.65,.01,.023,0,.12)
            box('Wine lounge wool rugs','#654d4c',x,y,4.36,3.56,.023,.034,0,.10)
            sofa(x,y+1.23,0,'#826149',2.05)
            coffee(x,y)
            chair(x-1.37,y-.43,pi/2,'#a68365',1.18,True)
            chair(x+1.37,y-.43,-pi/2,'#a68365',1.18,True)


def arrival():
    floor(-7.9,8.8,-5.15,5,'#cbc0ad')
    ceiling(-7.9,8.8,-5.15,5,5,3,'ballroom')
    wall((2.4,-4.99),(2.4,2.23),STONE,.0,HEIGHT,.27)
    for y in (-3.68,-1.2,1.28):
        box('Club arrival elevator portal',GOLD,2.23,y,.16,1.55,.02,2.66)
        box('Club arrival elevator doors',SILVER,2.13,y,.06,1.43,.04,2.53)
        box('Club arrival elevator door seams',BLACK,2.09,y,.01,.019,.05,2.52)
    for y in (-3,0,3):
        box('Marble floor border',BLACK,-3.55,y,7.9,.045,.001,.016)


def facade():
    # Inside jambs only. The parent scene supplies the glazing envelope.
    for lateral in (-17.22,19.23):
        band('Curtain wall sill',SILVER,(-23.1,lateral),(18.9,lateral),.14,.02,.15)
        band('Curtain wall head',SILVER,(-23.1,lateral),(18.9,lateral),.14,3.40,3.57)
        for x in np.arange(-22.8,19.0,1.83):
            if lateral<0 and x>9.0:
                continue
            box('Interior window mullions',SILVER,x,lateral,.055,.12,.13,3.48)
    for x,lo,hi in [(-24.78,-15.65,17.58),(20.77,11.75,17.59)]:
        band('Curtain wall sill',SILVER,(x,lo),(x,hi),.15,.02,.15)
        band('Curtain wall head',SILVER,(x,lo),(x,hi),.15,3.40,3.57)
        for y in np.arange(lo+.5,hi,1.83):
            box('Interior window mullions',SILVER,x,y,.12,.055,.13,3.48)
    for a,b in [((-24.78,-15.65),(-23.13,-17.29)),
                ((-24.78,17.58),(-23.13,19.24)),
                ((19.1,19.24),(20.77,17.57))]:
        band('Corner glazing sills',SILVER,a,b,.15,.02,.15)
        band('Corner glazing heads',SILVER,a,b,.15,3.40,3.57)


def register():
    query = 'SELECT x,y,packet FROM geometry WHERE layer=? AND name=?'
    with sqlite3.connect(f'file:{DATABASE}?mode=ro',uri=True) as db:
        records=db.execute(query,('towers','Central Park Tower')).fetchall()
    for x,y,packet in records:
        layer,key,name,color,vertices,faces=orjson.loads(packet)
        if key!='towers-65':
            continue
        vertices=np.asarray(vertices)
        ring=vertices[np.isclose(vertices[:,2],FLOOR,atol=.0002)]
        local=(ring[:,:2]-[x,y])@ANGLE.T
        np.testing.assert_allclose(local.min(0),[-25,-17.5],atol=.002)
        np.testing.assert_allclose(local.max(0),[24,19.5],atol=.002)
        return np.array([x,y])
    raise ValueError('Central Park Tower shell registration packet missing')


def world(vertices,origin):
    xyz=np.array(vertices,dtype=float)
    xyz[:,:2]=xyz[:,:2]@ANGLE+origin
    xyz[:,2]+=FLOOR
    return xyz.round(4)


def write_meshes(origin):
    paths=OUT/'centralpark.jsonl'
    count=0
    with paths.open('wb') as out:
        for (name,color),parts in meshes.items():
            vertices,faces=[],[]
            for points,triangles in parts:
                if len(points)+len(vertices)>24000:
                    count+=write_record(out,origin,name,color,vertices,faces)
                    vertices,faces=[],[]
                offset=len(vertices)
                vertices.extend(points)
                faces.extend(tuple(offset+i for i in tri) for tri in triangles)
            count+=write_record(out,origin,name,color,vertices,faces)
    return count


def clip_to_envelope(vertices, faces):
    polygon=np.asarray(ENVELOPE)
    edges=np.roll(polygon,-1,axis=0)-polygon
    xyz=np.asarray(vertices)
    distance=(edges[:,0]*(xyz[:,None,1]-polygon[:,1])
              -edges[:,1]*(xyz[:,None,0]-polygon[:,0]))
    inside=(distance>=-1e-9).all(axis=1)
    if inside.all():
        return vertices,faces
    result=[]
    for face in faces:
        if all(inside[i] for i in face):
            result.append(face)
            continue
        ring=[xyz[i] for i in face]
        for point,edge in zip(polygon,edges):
            distances=[edge[0]*(q[1]-point[1])-edge[1]*(q[0]-point[0]) for q in ring]
            output=[]
            for a,b,da,db in zip(ring,ring[1:]+ring[:1],distances,distances[1:]+distances[:1]):
                if da>=0:
                    output.append(a)
                if (da>0 and db<0) or (da<0 and db>0):
                    output.append(a+(b-a)*(da/(da-db)))
            ring=output
            if not ring:
                break
        if len(ring)>=3:
            start=len(vertices)
            vertices.extend(ring)
            result.extend((start,start+i,start+i+1) for i in range(1,len(ring)-1))
    used,reindexed=np.unique(np.asarray(result),return_inverse=True)
    return np.asarray(vertices)[used],reindexed.reshape(-1,3)


def write_record(out,origin,name,color,vertices,faces):
    vertices,faces=clip_to_envelope(vertices,faces)
    xyz=world(vertices,origin)
    indices=np.array(faces)
    assert len(vertices)<=24000,name
    a,b,c=xyz[indices].transpose(1,0,2)
    keep=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-8
    indices=indices[keep]
    if not len(indices):
        return 0
    out.write(orjson.dumps(['Central Park Club 100 - '+name,color,xyz,indices],
                           option=orjson.OPT_SERIALIZE_NUMPY)+b'\n')
    return len(indices)


def validate(expected):
    local_shell=Polygon([(-24.99,-15.69),(-23.19,-17.49),(19.18,-17.49),
                         (20.98,-15.69),(20.98,-3.51),(23.98,-3.51),
                         (23.98,11.49),(20.98,11.49),(20.98,17.68),
                         (19.18,19.48),(-23.19,19.48),(-24.99,17.68)])
    # Verify every exported mesh, then test the room envelopes before rounding.
    count=records=0
    for line in (OUT/'centralpark.jsonl').open('rb'):
        name,color,vertices,faces=orjson.loads(line)
        v=np.array(vertices)
        f=np.array(faces)
        assert name and re.fullmatch(r'#[0-9a-f]{6}',color)
        assert v.ndim==f.ndim==2 and v.shape[1]==f.shape[1]==3
        assert np.isfinite(v).all() and v.shape[0]<=24000
        assert f.dtype.kind in 'iu' and f.min()>=0 and f.max()<len(v)
        count+=len(f)
        records+=1
    assert count==expected and 30000<=count<=220000,(count,expected)
    for camera,eye,target,fov in CAMERAS:
        assert all(local_shell.contains(Point(*p[:2])) for p in (eye,target)),camera
        assert all(.12<p[2]<3.4 for p in (eye,target)) and 50<=fov<=90,camera
    print(f'Validated {records} records, {count:,} triangles, {len(CAMERAS)} cameras')


CAMERAS=[
    ('Ballroom - banquet and north lounge',(-16.4,-15.95,1.70),(-17.1,7.0,1.40),72),
    ('Ballroom - champagne coffers and piano',(-16.3,10.2,1.67),(-20.6,16.45,1.48),76),
    ('Black and gold bar - bottles and cigar pendants',(1.0,10.9,1.65),(-1.1,6.24,1.78),80),
    ('Bar lounge - diamond parquet toward the park',(.13,8.72,1.63),(.58,18.7,1.52),76),
    ('Cognac lounge - northern corner',(14.1,17.7,1.68),(14.7,9.5,1.44),77),
    ('10 Cubed dining room - star ceiling',(-2.1,-6.02,1.67),(-1.9,-15.6,1.88),74),
]


def main():
    origin=register()
    ballroom()
    bar()
    dining()
    cigar()
    arrival()
    facade()
    count=write_meshes(origin)
    validate(count)
    cameras=[]
    for label,eye,target,fov in CAMERAS:
        e,t=world([eye,target],origin).tolist()
        cameras.append([label,e,t,fov])
    (OUT/'cameras.json').write_text(json.dumps(cameras,indent=2)+'\n')


if __name__=='__main__':
    main()
