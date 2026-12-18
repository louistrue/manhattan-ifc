#!/usr/bin/env python3
"""Build the Park Hyatt meeting interiors in the Manhattan V2 coordinate frame."""
from collections import defaultdict
from math import cos, sin, tau, hypot
from pathlib import Path
import random
import sqlite3
import sys

import numpy as np
import orjson
from shapely.geometry import Point

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import towers

rng = random.Random(570)
meshes = defaultdict(lambda: ([], []))
cameras = []
room = ''
ivory = '#e9e4db'
bronze = '#726453'
dark = '#34302d'
wood = '#654739'
linen = '#f3eee1'
taupe = '#918371'


def add(color, vertices, faces):
    vs, fs = meshes[room, color]
    base = len(vs)
    vs.extend(vertices)
    fs.extend(tuple(base+i for i in face) for face in faces)


def quad(color, a, b, c, d):
    add(color, [a,b,c,d], [(0,1,2),(0,2,3)])


def box(color, x, y, z, w, d, h, a=0):
    points = [(x+u*cos(a)-v*sin(a), y+u*sin(a)+v*cos(a), z+t)
              for t in (0,h) for u,v in [(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)]]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    add(color, points, [f for i,j,k,l in faces for f in [(i,j,k),(i,k,l)]])


def vessel(color, x, y, z, rings, n=16, ripple=0):
    points = [(x+(r+ripple*cos(5*a))*cos(a), y+(r+ripple*cos(5*a))*sin(a), z+h)
              for h,r in rings for i in range(n) for a in [tau*i/n]]
    faces = []
    for k in range(len(rings)-1):
        for i in range(n):
            j=(i+1)%n
            a,b,c,d=k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i
            faces.extend([(a,b,c),(a,c,d)])
    for i in range(1,n-1):
        t=(len(rings)-1)*n
        faces.extend([(0,i+1,i),(t,t+i,t+i+1)])
    add(color,points,faces)


def panel_wall(color, a, b, height, openings=()):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    length=hypot(dx,dy)
    def strip(start,end,z,h):
        if end>start and h>0:
            box(color,x+dx*(start+end)/2/length,y+dy*(start+end)/2/length,z,
                end-start,.14,h,np.arctan2(dy,dx))
    cursor=0
    for start,end,top in openings:
        strip(cursor,start,0,height)
        strip(start,end,top,height-top)
        cursor=end
    strip(cursor,length,0,height)


def rectangle(x0,y0,x1,y1,h, floor, walls=ivory, opening_map=None):
    box(floor,(x0+x1)/2,(y0+y1)/2,-.12,x1-x0,y1-y0,.12)
    box(ivory,(x0+x1)/2,(y0+y1)/2,h,x1-x0,y1-y0,.12)
    corners=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    for i,a in enumerate(corners):
        panel_wall(walls,a,corners[(i+1)%4],h,(opening_map or {}).get(i,()))


def chair(x,y,a,c=taupe):
    def part(color,u,v,z,w,d,h):
        box(color,x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z,w,d,h,a)
    for u in (-.205,.205):
        for v in (-.197,.197):
            part(dark,u,v,0,.035,.036,.46)
    part(c,0,0,.41,.51,.51,.105)
    part(c,0,-.222,.49,.49,.085,.44)
    part('#c8c2b3',0,-.269,.83,.12,.013,.027)


def flowers(x,y,z):
    vessel(wood,x,y,z,[(0,.13),(.16,.14)],12)
    gold=['#b57e25','#e4a82b','#eabb41','#e9d695','#a1aabe']
    for i in range(21):
        r=rng.uniform(.015,.23)
        a=rng.uniform(0,tau)
        dx,dy=r*cos(a),r*sin(a)
        zz=rng.uniform(.16,.31)
        vessel('#546143',x+dx,y+dy,z+.12,[(0,.017),(zz-.1,.029)],5)
        vessel(rng.choice(gold),x+dx,y+dy,z+zz,[(0,.021),(.035,.044),(.065,.022)],7)


def banquet(x,y):
    vessel(linen,x,y,0,[(.045,.95),(.25,.927),(.7,.916),(.762,.94),(.784,.89)],48,.023)
    flowers(x,y,.784)
    for i in range(8):
        a=tau*i/8+.16
        u,v=cos(a),sin(a)
        chair(x+1.22*u,y+1.22*v,a+tau/4)
        px,py=x+.72*u,y+.72*v
        vessel('#fff7e9',px,py,.785,[(0,.116),(.012,.121),(.02,.107)],12)
        box('#e8dfcc',px,py,.805,.125,.088,.013,a)
        vessel('#cad0cc',px-.133*v-.072*u,py+.133*u-.072*v,.785,
               [(0,.035),(.009,.035),(.012,.008),(.083,.008),(.094,.031),(.149,.033)],8)
        for s in (-1,1):
            box('#a8a4a0',px-s*.148*v,py+s*.148*u,.786,.15,.016,.012,a)


x0,x1=-17.55,-.786
y0,y1=16.75,33.8188
h=8.5344
room='Onyx Ballroom'
rectangle(x0,y0,x1,y1,h,'#454443',dark,
          {0:[(3.4,5.35,2.65),(11.65,13.6,2.65)],3:[(4.2,5.55,2.53)]})

# Low-pile mottling follows the photographed grey/tan carpet at room scale.
for i in range(3500):
    x,y=rng.uniform(x0+.19,x1-.19),rng.uniform(y0+.19,y1-.19)
    a=rng.uniform(0,tau)
    r=rng.uniform(.026,.172)
    points=[(x+r*rng.uniform(.55,1)*cos(a+tau*j/6),
             y+r*rng.uniform(.55,1)*sin(a+tau*j/6),.002+i*.0000006) for j in range(6)]
    add(rng.choice(['#615d58','#716b63','#81796e','#948b7a','#a69b88']),
        points,[(0,j,j+1) for j in range(1,5)])

onyx=['#e1cc9f','#f1ddb4','#f2e4c8','#e8d8b5','#e8d1a8','#f5e9d4','#cfb98f']
for side,x in [(1,x0),(-1,x1)]:
    for course in range(16):
        left=y0
        z=.08+course*.52
        while left<y1-.1:
            right=min(y1,left+rng.choice([.55,.8,1.03,1.55,1.9]))
            runs=[(left,right)]
            if side==1 and z<2.53:
                lo,hi=y1-5.55,y1-4.2
                runs=[(left,min(right,lo)),(max(left,hi),right)]
            for lo,hi in runs:
                if hi-lo<.08:
                    continue
                xx=x+side*.087
                box(rng.choice(onyx),xx,(lo+hi)/2,z, .026,hi-lo-.022,.508)
                # Tonal broken ribbons on the face give each panel distinct veining.
                for j in range(3):
                    start=lo+.025
                    finish=hi-.025
                    zz=z+rng.uniform(.085,.37)
                    px=xx+side*(.014+j*.00025)
                    path=[(start+(finish-start)*i/5,zz+rng.uniform(-.06,.07)) for i in range(6)]
                    color=rng.choice(['#c8b18a','#d6be96','#ead6b1','#f7e9cc'])
                    for (a,b),(c,d) in zip(path,path[1:]):
                        vertices=[(px,a,b),(px,c,d),(px,c,d+.014),(px,a,b+.008)]
                        quad(color,*(vertices if side==1 else vertices[::-1]))
            left=right

# Three bays of gridded blue shades behind the tall, mirrored tree screen.
for bx,w in [(x0+2.36,4.19),((x0+x1)/2,6.22),(x1-2.36,4.19)]:
    for lo,hi in [(.14,3.57),(4.43,8.36)]:
        box('#718ca9',bx,y1-.106,lo,w,.047,hi-lo)
        for j in range(25):
            box(['#9fb7ca','#a9becf','#8ea6bf'][j%3],bx,y1-.143,lo+(hi-lo)*(j+.5)/25,w,.023,.021)
        for j in range(13):
            box('#879db0',bx-w/2+w*(j+.5)/13,y1-.156,lo,.018,.025,hi-lo)
box(ivory,(x0+x1)/2,y1-.138,3.56,x1-x0,.18,.88)
for x in [x0+.2,x0+4.9,x1-4.9,x1-.2]:
    box(ivory,x,y1-.17,0,.42,.22,h)
for x in [x0+4.9,x1-4.9]:
    box('#b1a38f',x,y1-.31,3.55,.12,.12,1.25)

mid=(x0+x1)/2
for i in range(11):
    for j in range(18):
        x=mid+(i-5)*.39
        y=y1-.63-.063*abs(i-5)
        box(rng.choice(['#807968','#ada99a','#9b9d89','#c0b9a6','#666558','#d2c8ae']),
            x,y,.25+j*.421,.38,.05,.409)
        if rng.random()<.57:
            box('#d8ceb4',x+rng.uniform(-.08,.08),y-.026,.32+j*.421,.1,.011,.025)
def branch(x,z,w,length,a,level):
    dx,dz=sin(a)*length,cos(a)*length
    xx,zz=x+dx,z+dz
    y=y1-.99
    quad('#605b47',(x-w/2,y,z),(x+w/2,y,z),(xx+w*.26,y,zz),(xx-w*.26,y,zz))
    if level:
        branch(xx,zz,w*.56,length*.72,a-.43,level-1)
        branch(xx,zz,w*.53,length*.67,a+.63,level-1)
branch(mid-.87,.35,.32,2.4,.19,4)

# Suspended rectangular light bars and their fine bronze hangers.
for x in (-14.65,-9.18,-3.64):
    for y in (20.2,25.5,30.75):
        for k,(dx,dy,w,d) in enumerate([(-.65,0,.24,2.30),(.44,.57,1.92,.22),(.45,-.43,.21,1.42)]):
            z=h-.81+.17*k
            box('#fbf4df',x+dx,y+dy,z,w,d,.195)
            box('#c7bea8',x+dx,y+dy,z+.194,w,d,.014)
            for s in (-1,1):
                box(bronze,x+dx+s*(w*.33),y+dy+s*(d*.33),z+.2,.017,.017,h-z-.2)
for x in (-15.2,-12.16,-6.18,-3.15):
    for y in (20.55,24.25,28.05,31.15):
        if y==31.15 and x in (-12.16,-6.18):
            continue
        banquet(x,y)
for i in (22.42,26.19,30.2):
    banquet(mid,i)

cameras.extend([
    ('Onyx Ballroom | toward mirrored screen',(mid,17.3,1.64),(mid,31.8,3.25),85),
    ('Onyx Ballroom | banquet at eye level',(-1.49,22.35,1.57),(-11.0,32.72,2.9),84),
    ('Onyx Ballroom | onyx courses and suspended lights',(-16.79,30.43,1.63),(-5.0,22.3,4.0),85),
])

def sofa(x,y,a=0):
    def part(color,u,v,z,w,d,h):
        box(color,x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a),z,w,d,h,a)
    part(wood,0,0,.1,2.26,.87,.15)
    part('#bea98a',0,-.34,.24,2.23,.23,.67)
    for u in (-.72,0,.72):
        part('#d4c4a7',u,.036,.28,.703,.66,.18)
        part('#c9b696',u,-.24,.46,.686,.185,.41)
    for u in (-1.05,1.05):
        part('#bbac91',u,.015,.25,.19,.80,.40)
        for v in (-.30,.30):
            part(dark,u,v,0,.065,.065,.13)


def slats(x0,x1,y,height):
    for i in range(round((x1-x0)/.205)):
        x=x0+.12+i*.205
        box(wood,x,y,0,.048,.16,height)
        for j in range(5):
            if (i*7+j*3)%11<6:
                box(['#775040','#533329','#9d6a47'][(i+j)%3],x+.09,y,.3+j*.56,.17,.175,.31)


def timber_floor(x0,y0,x1,y1):
    for i in range(round((x1-x0)/.19)):
        x=x0+.09+i*.19
        for j in range(3):
            d=(y1-y0)/3
            box(rng.choice(['#a98b64','#bca47f','#b29874','#c8b38e','#ab916d']),
                x,y0+(j+.5)*d,.001,.186,d-.009,.009)


room='Onyx Ballroom Foyer'
rectangle(-16.55,7.25,x1,16.60,2.7432,'#b2a89a','#c1b5a5',
          {0:[(9.0,11.4,2.35)],2:[(3.164,5.114,2.65),(11.414,13.364,2.65)]})
for i in range(640):
    x,y=rng.uniform(-16.4,-.94),rng.uniform(7.4,16.44)
    box(rng.choice(['#a19a91','#afa597','#c1b5a2']),x,y,.001+i*.000006,
        rng.uniform(.025,.14),rng.uniform(.033,.115),.002,rng.uniform(0,tau))
for x,s in [(-16.55,1),(x1,-1)]:
    for i in range(20):
        y=7.48+i*.47
        box(['#baa992','#c4b59e','#b5a58e'][i%3],x+s*.074,y,.05,.014,.46,2.58)
    for y in (9.1,12.1,15.0):
        box(wood,x+s*.09,y,.71,.04,1.50,1.27)
        box('#d5d5c6',x+s*.116,y,.754,.023,1.39,1.18)
        for i in range(14):
            box(rng.choice(['#899a99','#9eaca5','#b6bfad','#a5a2ad','#c4c8b4']),
                x+s*(.131+i*.0005),y+rng.uniform(-.49,.49),rng.uniform(.86,1.54),
                .012,rng.uniform(.17,.37),rng.uniform(.052,.19),0)

for y in (8.5,10.7,12.9,15.1):
    box('#e8dcca',-8.8,y,2.66,9.9,.065,.083)
    box('#e8dcca',-2.2,y,2.66,.62,.065,.083)
for x in (-14.35,-4.14):
    box('#49413b',x,10.4,.08,2.07,.69,.75)
    box('#d1bea6',x,10.4,.83,2.13,.76,.065)
    flowers(x,10.4,.9)
cameras.append(('Onyx Ballroom Foyer',(-9.7,8.1,1.54),(-6.05,16.0,1.38),77))

# A circulation link continues south from the foyer and turns east into the meeting wing.
room='Mezzanine circulation and lounge'
box('#b2a89a',-6.35,-4.75,-.13,2.4,24,.13)
box('#b2a89a',7.65,-13.9,-.13,29.2,2.55,.13)
box('#b2a89a',16.9,-11.34,-.13,1.5,2.74,.13)
box(ivory,-6.35,-4.75,3.65,2.4,24,.12)
box(ivory,7.65,-13.9,3.65,29.2,2.55,.12)
rectangle(-9.8,-22.5,2.5,-15.23,3.65,'#ae977c','#b5a390',
          {2:[(7.4,10.5,2.8)]})
timber_floor(-9.72,-22.42,2.41,-15.33)
slats(-8.9,1.6,-21.85,3.65)
box('#eee4d4',-3.66,-20.64,3.53,7.7,1.25,.115)
for x in (-6.65,-.85):
    sofa(x,-20.6)
    for dx in (-1.46,1.46):
        chair(x+dx,-18.43,tau/2,'#624b40')
    vessel('#514139',x,-18.82,0,[(.11,.18),(.38,.18),(.39,.55),(.425,.55)],24)
    flowers(x,-18.82,.425)
for x in (-3.7,2,7.7,13.4,19.1,21.1):
    box('#f3e7d4',x,-13.95,3.59,3.15,.07,.062)
cameras.append(('Mezzanine Lounge | timber screen',(-6.1,-16.05,1.54),(-3.25,-21.3,1.82),84))

room='Library Table'
box('#92714c',1.55,-13.75,.73,3.55,.82,.075)
for x in (.24,2.86):
    box(wood,x,-13.75,.036,.16,.67,.70)
for j in range(9):
    box(rng.choice(['#586477','#5f4037','#a08c6e']),.52+j*.23,-13.76,.805,.18,.22,.033)

room='Show Kitchen'
rectangle(4.0,-12.55,10.8,-6.75,3.66,'#b8ad9e','#d5c9bd',{0:[(2.2,4.0,2.68)]})
for y in (-11.69,-10.91,-10.13,-9.35,-8.57,-7.79):
    box('#594941',4.54,y,.07,.86,.77,.8)
    box('#a9a29a',4.55,y,.87,.9,.77,.048)
box('#70594b',7.37,-9.62,.07,2.4,1.17,.85)
box('#c4b9a9',7.37,-9.62,.92,2.56,1.23,.09)
box('#6b6761',7.37,-9.62,2.47,2.35,1.0,.25)
for x in (6.78,7.37,7.96):
    vessel('#b3a498',x,-9.62,1.01,[(0,.085),(.13,.12),(.14,.16)],16)

room='Terrace Boardroom'
rectangle(15.1,-9.98,25.768,-4.189,3.6576,'#bca485',ivory,
          {0:[(1.1,2.52,2.43)],2:[(2.0,3.7,2.91),(6.6,8.3,2.91)]})
timber_floor(15.17,-9.9,25.7,-4.26)
mx,my=20.45,-7.1
box(wood,mx,my,.735,5.8,1.35,.07)
for x in (18.3,22.6):
    box(dark,x,my,.035,.22,.94,.7)
for x in (17.98,18.78,19.58,20.38,21.18,21.98,22.78):
    for s in (-1,1):
        chair(x,my+s*.97,0 if s<0 else tau/2,'#847b6b')
        box('#343946',x,my+s*.43,.805,.22,.157,.021)
        vessel('#39546b',x+.20,my+s*.27,.805,[(0,.033),(.145,.033),(.184,.018),(.235,.016)],10)
for i in range(12):
    x=18.9+i*.285
    y=my+rng.uniform(-.24,.24)
    vessel(rng.choice([bronze,dark,'#9d7b52']),x,y,2.85+rng.uniform(-.07,.02),[(0,.14),(.24,.14)],8)
    box(bronze,x,y,3.09,.015,.015,.567)
for x in (18.3,22.9):
    for s in (-1,1):
        xx=x+s*.42
        box('#7893a0',xx,-4.19,0,.78,.05,2.88)
        for z in (0,1.11,2.85):
            box(ivory,xx,-4.20,z,.79,.085,.045)
        for off in (-.389,.389):
            box(ivory,xx+off,-4.20,0,.049,.09,2.9)
cameras.append(('Terrace Boardroom | board table and French doors',(16.08,-9.12,1.56),(23.1,-5.86,1.45),78))

room='Boardroom Terrace Threshold'
box('#9d9385',20.42,-3.91,-.14,10.5,.48,.14)
for x in (16.4,20.4,24.45):
    box('#55514a',x,-3.75,.012,1.18,.27,.43)

for room,xlo,ylo,xhi,yhi in [
    ('Residence One',8.0,-23.75,15.62,-17.654),
    ('Residence Two',19.5,-23.75,27.12,-17.654),
    ('Residence Three',22.55,-17.53,27.122,-10.52)
]:
    width=xhi-xlo
    rectangle(xlo,ylo,xhi,yhi,3.6576,'#a89275','#dfd9d0',
              {2:[(width*.42,width*.69,2.47)]} if room!='Residence Three'
              else {3:[(2.0,3.55,2.47)]})
    timber_floor(xlo+.08,ylo+.08,xhi-.08,yhi-.08)
    mx,my=(xhi+xlo)/2,(yhi+ylo)/2
    box(wood,mx,my,.71,2.67,1.30,.072)
    for dx in (-.91,.91):
        box(dark,mx+dx,my,.04,.19,.83,.67)
    for dx in (-.89,0,.89):
        for s in (-1,1):
            chair(mx+dx,my+s*.98,0 if s<0 else tau/2)
            box('#e3daca',mx+dx,my+s*.42,.785,.17,.23,.014)
    box('#f2e6d1',mx,my,3.04,2.57,.32,.121)
    for dx in (-.96,.96):
        box(bronze,mx+dx,my,3.16,.019,.019,.497)
    box(wood,mx,ylo+.29,.04,2.86,.47,.84)
    box('#736c60',mx,ylo+.082,1.4,2.25,.041,1.27)
    box('#928170',mx,ylo+.111,1.49,2.04,.035,1.09)
    for i in range(8):
        box(rng.choice(['#655d57','#b5a085','#c7b7a3']),mx-.8+i*.22,
            ylo+.135,1.58+rng.uniform(0,.36),.22,.015,rng.uniform(.17,.48))


def export():
    raw = orjson.loads((ROOT/'towers-footprints.json').read_bytes())
    tower = towers.Tower('One57',raw['One57'])
    center = tower.center-towers.ORIGIN
    with sqlite3.connect(f'file:{OUT.parents[1]/"Manhattan.sqlite"}?mode=ro',uri=True) as db:
        sx,sy,blob = db.execute(
            "SELECT x,y,packet FROM geometry WHERE layer='towers' AND name='One57' AND key='towers-98'"
        ).fetchone()
    np.testing.assert_allclose(center,[sx,sy],atol=.001)
    shell=np.array(orjson.loads(blob)[4])
    grade=float(np.min(shell[shell[:,2]>40,2]))-23
    podium=shell[np.isclose(shell[:,2],grade+23,atol=.003)]
    assert len(podium)>=7
    for x,y in [(-22.107,35.98),(31.604,-24.904)]:
        assert tower.footprint.boundary.distance(Point(x,y)) < .01
    all_xy = [point[:2] for vertices,_ in meshes.values() for point in vertices]
    from shapely import contains_xy
    assert contains_xy(tower.footprint,np.array(all_xy)).all()
    floor=grade+5.4

    def world(points):
        xyz=np.array(points,dtype=float)
        xyz[:,:2]=xyz[:,:2] @ tower.rotation+center
        xyz[:,2]+=floor
        return xyz.round(5).tolist()

    records=triangles=0
    with (OUT/'one57.jsonl').open('wb') as f:
        for (name,color),(verts,faces) in meshes.items():
            # Each batch remaps face indices independently and shares vertices within itself.
            local={}
            points=[]
            batch=[]
            def emit():
                nonlocal records,triangles
                f.write(orjson.dumps([f'One57 Park Hyatt | {name}',color,world(points),batch])+b'\n')
                records+=1
                triangles+=len(batch)
            for face in faces:
                if len(points)>23997:
                    emit()
                    local,points,batch={},[],[]
                indices=[]
                for i in face:
                    if i not in local:
                        local[i]=len(points)
                        points.append(verts[i])
                    indices.append(local[i])
                batch.append(indices)
            if batch:
                emit()
    (OUT/'cameras.json').write_bytes(orjson.dumps(
        [[name,*world([eye,target]),fov] for name,eye,target,fov in cameras],
        option=orjson.OPT_INDENT_2)+b'\n')
    print(f'{records} records, {triangles} triangles, {len(cameras)} cameras, floor Z={floor:.3f}')


if __name__=='__main__':
    export()
