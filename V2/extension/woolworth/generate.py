#!/usr/bin/env python3
"""Generate the Woolworth public interior in V2's shared metre coordinates."""
from collections import defaultdict
from math import atan2, cos, hypot, pi, sin, sqrt
from pathlib import Path
import random
import sqlite3
import sys

import numpy as np
import orjson

sys.dont_write_bytecode = True
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[2]))
import towers

NAME = 'Woolworth Building'
rng = random.Random(1121)
mesh = defaultdict(lambda: ([], []))
MARBLE = '#b9a18d'
IVORY = '#d6bd9e'
SHADE = '#80665c'
ROSE = '#a67d73'
BRONZE = '#6d492d'
GOLD = '#c3a05c'
TEAL = '#276069'
BLUE = '#244759'
DARK = '#302827'
LAMP = '#fff0c8'
X, R, SPRING, MEZZ = 12.1, 2.58, 5.75, 3.52


def add(name, color, points, faces):
    vertices, triangles = mesh[name, color]
    offset = len(vertices)
    vertices.extend(points)
    triangles.extend(tuple(offset + i for i in face) for face in faces)


def quad(name, color, a, b, c, d):
    add(name, color, [a, b, c, d], [(0, 1, 2), (0, 2, 3)])


def solid(name, color, points):
    add(name, color, points, [(i, j, k) for a, b, c, d in [
        (3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7)] for i, j, k in [(a, b, c), (a, c, d)]])


def box(name, color, x, y, z, dx, dy, dz):
    solid(name, color, [(x + i*dx/2, y + j*dy/2, h)
                        for h in [z, z+dz] for i, j in [(-1,-1),(1,-1),(1,1),(-1,1)]])


def rod(name, color, a, b, radius, sides=6):
    a, b = np.asarray(a), np.asarray(b)
    direction = b-a
    direction /= np.linalg.norm(direction)
    axis = np.eye(3)[np.argmin(abs(direction))]
    u = np.cross(direction, axis)
    u *= radius / np.linalg.norm(u)
    v = np.cross(direction, u)
    points = [tuple(p + u*cos(i*2*pi/sides) + v*sin(i*2*pi/sides))
              for p in [a,b] for i in range(sides)]
    faces = []
    for i in range(sides):
        j = (i+1) % sides
        faces.extend([(i,j,j+sides),(i,j+sides,i+sides)])
    for i in range(1,sides-1):
        faces.extend([(0,i+1,i),(sides,sides+i,sides+i+1)])
    add(name,color,points,faces)


def line(name, color, points, r, sides=4):
    points = np.asarray(points)
    tangent = points[np.minimum(np.arange(len(points))+1,len(points)-1)] - points[np.maximum(np.arange(len(points))-1,0)]
    tangent /= np.linalg.norm(tangent,axis=1)[:,None]
    axis = np.eye(3)[np.argmin(np.max(abs(tangent),axis=0))]
    u = np.cross(tangent,axis)
    u *= (r/np.linalg.norm(u,axis=1))[:,None]
    v = np.cross(tangent,u)
    rings = [tuple(p + q*cos(i*2*pi/sides) + w*sin(i*2*pi/sides))
             for p,q,w in zip(points,u,v) for i in range(sides)]
    faces = []
    for k in range(len(points)-1):
        for i in range(sides):
            a = k*sides+i
            b = k*sides+(i+1)%sides
            faces.extend([(a,b,b+sides),(a,b+sides,a+sides)])
    add(name,color,rings,faces)


def gem(name, color, position, size):
    x,y,z = position
    a,b,c = size
    add(name,color,[(x+a,y,z),(x,y+b,z),(x-a,y,z),(x,y-b,z),(x,y,z+c),(x,y,z-c)],
        [(i,(i+1)%4,4) for i in range(4)]+[((i+1)%4,i,5) for i in range(4)])


def panel_box(name,color,axis,along,across,z,width,depth,height):
    if axis == 'x':
        box(name,color,along,across,z,width,depth,height)
    else:
        box(name,color,across,along,z,depth,width,height)


def local(axis,u,v,z):
    return (u,v,z) if axis == 'x' else (v,u,z)


def wall(axis,start,end,side,low,high,inward):
    n = round((end-start)/.85)
    for i in range(n):
        a = start+(end-start)*i/n
        b = start+(end-start)*(i+1)/n
        for j,(bottom,top) in enumerate(zip([low,low+.17,low+1.11],[low+.17,low+1.11,high])):
            if top <= bottom:
                continue
            color = [SHADE,rng.choice([MARBLE,IVORY,'#b09686',ROSE]),
                     rng.choice([MARBLE,IVORY,'#c4ad96','#c8ad99'])][j]
            panel_box('Skyros marble ashlar',color,axis,(a+b)/2,side,bottom,b-a-.008,.14,top-bottom-.008)
        # Inlaid branching veins on each dado slab.
        for k in range(3):
            u = a+.11+(b-a-.22)*rng.random()
            z = low+.24+rng.random()*.31
            face = side+inward*.072
            pts = [local(axis,u,face,z),local(axis,(u+b)/2,face,z+.11),
                   local(axis,b-.018,face,z+.27+rng.random()*.14)]
            line('Marble veining',rng.choice(['#a9897e','#cbb09d']),pts,.0035,3)


def cornice(axis,a,b,side,z,inward):
    for dz,d,h,color in [(0,.24,.11,SHADE),(.11,.31,.21,IVORY),(.32,.38,.09,GOLD),(.41,.26,.07,IVORY)]:
        panel_box('Carved arcade cornice',color,axis,(a+b)/2,side+inward*.08,z+dz,b-a,d,h)
    for u in np.linspace(a+.13,b-.13,max(2,int((b-a)/.24))):
        p = local(axis,u,side+inward*.255,z+.21)
        gem('Cornice foliate crockets',IVORY,p,(.068,.068,.115))
        gem('Cornice foliate crockets',SHADE,local(axis,u,side+inward*.289,z+.14),(.046,.046,.043))


def floor(a,b,c,d):
    nx,ny = round((b-a)/.55),round((d-c)/.55)
    for i in range(nx):
        for j in range(ny):
            x1,x2 = a+(b-a)*i/nx,a+(b-a)*(i+1)/nx
            y1,y2 = c+(d-c)*j/ny,c+(d-c)*(j+1)/ny
            rim = i in (0,nx-1) or j in (0,ny-1)
            color = rng.choice([MARBLE,IVORY,'#d4baa3','#bd9f8b']) if not rim else rng.choice([SHADE,ROSE,BRONZE])
            quad('Polished marble pavement',color,(x1+.004,y1+.004,0),(x2-.004,y1+.004,0),
                 (x2-.004,y2-.004,0),(x1+.004,y2-.004,0))
            if rim:
                x,y=(x1+x2)/2,(y1+y2)/2
                dx,dy=(x2-x1)*.23,(y2-y1)*.23
                quad('Pavement border lozenge',IVORY,(x-dx,y,.003),(x,y-dy,.003),
                     (x+dx,y,.003),(x,y+dy,.003))


def vault_skin(title, surface, nu, nv, winding=False, crossing=False):
    gold = ['#a27c39','#b48e43','#ca9f4e','#d9b361','#e4bf70','#edca7d']
    cobalt = ['#1c455f','#255570','#2a6280','#347e92','#286778']
    green = ['#2c5e55','#378074','#508977','#6a986b']
    red = ['#923f3a','#ac5049','#c06347']
    for i in range(nu):
        for j in range(nv):
            u,v = (i+.5)/nu,(j+.5)/nv
            if crossing:
                dx,dy = (u-.5)*2,(v-.5)*2
                radius,angle = hypot(dx,dy),atan2(dy,dx)
                flower = .52+.10*cos(8*angle)
                if radius < .12 or abs(radius-.79)<.032:
                    palette = red
                elif abs(radius-flower)<.038 or abs(radius-.71)<.025 or radius<.18:
                    palette = gold
                elif radius < flower:
                    palette = cobalt if cos(8*angle)>.0 else green
                else:
                    palette = cobalt if abs(dx)<.83 and abs(dy)<.83 else gold
            else:
                phase = 2*pi*u*max(1,round(nu/39))
                axis = abs(v-.5)*2
                vine = .51+.15*sin(phase)
                petal = hypot((v-.5)*5,sin(phase/2)*.82)
                if axis > .92 or abs(axis-.84)<.019 or abs(axis-vine)<.024:
                    palette = gold if axis < .96 else cobalt
                elif petal < .20 or abs(axis-.875)<.018:
                    palette = red
                elif petal < .44 or abs(axis-vine)<.099:
                    palette = green if sin(phase*2)>-.45 else cobalt
                elif abs(axis-.76)<.024:
                    palette = cobalt
                else:
                    palette = gold if axis < .33 or axis>.84 else cobalt
            color = rng.choice(palette)
            # Raised tesserae on a continuous grouted backing.
            gap = .035
            corners = [surface((i+a)/nu,(j+b)/nv,-.011)
                       for a,b in [(gap,gap),(1-gap,gap),(1-gap,1-gap),(gap,1-gap)]]
            if winding:
                corners.reverse()
            quad(title,color,*corners)
    mu,mv = min(nu,30), min(nv,42)
    for i in range(mu):
        for j in range(mv):
            points = [surface((i+a)/mu,(j+b)/mv,.055) for a,b in [(0,0),(1,0),(1,1),(0,1)]]
            if winding:
                points.reverse()
            quad('Mosaic mortar bed','#4c554f',*points)


def barrel(axis,a,b,c,r=R,spring=SPRING):
    def shell(u,v,offset=0):
        theta = pi*v
        return local(axis,a+(b-a)*u,c+(r+offset)*cos(theta),spring+(r+offset)*sin(theta))
    vault_skin('Heinigke and Bowen barrel mosaic',shell,round((b-a)/.113),72,axis=='y')
    for u in np.linspace(0,1,round((b-a)/3.2)+1):
        for du,radius,color in [(0,.055,GOLD),(.012,.025,IVORY),(-.012,.025,IVORY)]:
            if not 0 <= u+du <= 1:
                continue
            line('Transverse vault ribs',color,[shell(u+du,j/32,-.07) for j in range(33)],radius)
    for v in [.065,.935]:
        line('Vault gilt bead',GOLD,[shell(u,v,-.043) for u in np.linspace(0,1,8)],.029)


def crossing():
    def surface(u,v,offset):
        a,b=cos(pi*u),cos(pi*v)
        z=SPRING+R*sqrt(max(0,1-min(abs(a),abs(b))**2))+1.22*(1-a*a)*(1-b*b)
        return X+R*a,R*b,z+offset
    vault_skin('Crossing cupola floral medallion',surface,64,64,True)


def arch(axis,u,v,z,width,rise,name='Cast bronze tracery',color=GOLD,pointed=True):
    def profile(t):
        return rise*(1-abs(t))**.55 if pointed else rise*sqrt(max(0,1-t*t))
    pts = [local(axis,u+width*t/2,v,z+profile(t)) for t in np.linspace(-1,1,9)]
    line(name,color,pts,.029)


def grille(axis,u,v,z,w,h):
    for i in ([-.36,-.18,0,.18,.36] if w>.65 else [-.24,.24]):
        p = u+w*i
        rod('Bronze grille mullions',BRONZE,local(axis,p,v,z),local(axis,p,v,z+h*.68),.021)
        arch(axis,p,v,z+h*.61,w*.18,h*.34)
    for i in ([-.24,0,.24] if w>.65 else [0]):
        p = u+w*i
        line('Bronze quatrefoil',GOLD,[local(axis,p+w*.09*cos(t)*(1+.19*cos(4*t)),v,
             z+h*.44+h*.20*sin(t)*(1+.19*cos(4*t))) for t in np.linspace(0,2*pi,11)],.013)


def door(axis,u,wall_v,z,w,h,inward,elevator=True):
    name = 'Bronze elevator doors' if elevator else 'Bronze shopfront and glass'
    panel_box(name,BRONZE,axis,u,wall_v+inward*.09,z,w,.13,h)
    panel_box(name,'#493833' if elevator else '#343f42',axis,u,wall_v+inward*.165,z+.12,w-.13,.027,h-.23)
    v = wall_v+inward*.19
    for uu in [u-w*.47,u,u+w*.47]:
        rod(name,GOLD,local(axis,uu,v,z+.05),local(axis,uu,v,z+h-.04),.022)
    for zz in [z+.08,z+h*.77,z+h-.056]:
        rod(name,GOLD,local(axis,u-w*.47,v,zz),local(axis,u+w*.47,v,zz),.024)
    grille(axis,u,v,z+h*.73,w*.94,h*.32)
    if elevator:
        for s in [-1,1]:
            arch(axis,u+s*w*.235,v,z+h*.45,w*.42,h*.22)
            arch(axis,u+s*w*.235,v,z+h*.12,w*.42,h*.22)
        gem('Elevator lantern',LAMP,local(axis,u+w*.41,v,z+h+.15),(.057,.056,.09))


def railing(axis,a,b,v,z):
    for zz,r,col in [(z+.09,.034,BRONZE),(z+.86,.045,GOLD),(z+.94,.054,BRONZE)]:
        rod('Mezzanine bronze handrail',col,local(axis,a,v,zz),local(axis,b,v,zz),r,8)
    n=max(1,round((b-a)/.41))
    for i in range(n+1):
        u=a+(b-a)*i/n
        rod('Mezzanine stanchions',BRONZE,local(axis,u,v,z),local(axis,u,v,z+.94),.028)
        if i<n:
            grille(axis,u+(b-a)/(2*n),v,z+.12,(b-a)/n,.70)


def corbel(x,y,z,sign,prop):
    for h,w,col in [(0,.29,SHADE),(.11,.44,IVORY),(.26,.53,MARBLE)]:
        box('Portrait grotesque corbel',col,x,y,z+h,w,w,.15)
    gem('Portrait grotesque tunic',MARBLE,(x,y,z+.51),(.24,.20,.27))
    gem('Portrait grotesque head',IVORY,(x,y,z+.79),(.141,.132,.175))
    gem('Portrait grotesque nose',MARBLE,(x+sign*.128,y,z+.79),(.062,.055,.05))
    for f in [-1,1]:
        rod('Portrait grotesque sleeves',IVORY,(x,y+f*.19,z+.56),(x+sign*.19,y+f*.10,z+.40),.062)
    if prop == 'model':
        for h,w in [(0,.13),(.12,.10),(.23,.064)]:
            box('Gilbert’s tower maquette',GOLD,x+sign*.22,y,z+.31+h,w,w,.125)
    elif prop == 'coins':
        for j in range(4):
            rod('Woolworth’s coins',GOLD,(x+sign*.19,y-.07+j*.045,z+.47),
                (x+sign*.19,y-.07+j*.045,z+.486),.031,10)
    else:
        box('Grotesque attribute',BRONZE,x+sign*.20,y,z+.39,.06,.33,.08)


def coffer(name,x,y,z,w,d,glass=False):
    box(name,BRONZE,x,y,z,w,d,.12)
    box(name,GOLD,x,y,z-.035,w-.065,d-.065,.034)
    box(name,TEAL,x,y,z-.048,w-.14,d-.14,.015)
    for i in [-1,1]:
        for j in [-1,1]:
            xx,yy=x+i*w*.215,y+j*d*.215
            box(name,rng.choice(['#dbc47f','#d8a46b','#86b1a3','#b9c3a0']) if glass else BLUE,
                xx,yy,z-.063,w*.38,d*.38,.015)
    gem(name,GOLD,(x,y,z-.07),(w*.19,d*.19,.032))
    if glass:
        for a in [-1,1]:
            line('Skylight lead cames',BRONZE,[(x-w*.40,y+a*d*.39,z-.085),
                 (x,y,z-.085),(x+w*.40,y-a*d*.39,z-.085)],.014)


def stair_along_x(start,end,width,height,center=0,base=0,n=21):
    run=(end-start)/n
    for i in range(n):
        z=base+height*(i+1)/n
        x=start+(i+.5)*run
        box('Marble stair treads',IVORY,x,center,base,abs(run),width,z-base)
        box('Marble stair nosings',MARBLE,x-run*.43,center,z-.037,.066,width+.07,.043)
    for side in [-1,1]:
        y=center+side*width/2
        if abs(width)>2:
            for i in range(n):
                z=base+height*(i+1)/n
                box('Stair marble stringer',MARBLE,start+(i+.5)*run,y,z,abs(run),.24,.19)
        for i in range(7):
            t=i/6
            x=start+t*(end-start)
            z=base+height*t
            rod('Stair bronze balusters',BRONZE,(x,y,z),(x,y,z+.88),.042)
            if i<6:
                gem('Stair baluster knops',GOLD,(x,y,z+.54),(.074,.074,.085))
        for dz in [.16,.48,.88]:
            rod('Stair bronze handrail',GOLD if dz==.88 else BRONZE,
                (start,y,base+dz),(end,y,base+height+dz),.051 if dz==.88 else .026)


def clock(x,y,z):
    rod('Irving Bank bronze clock',BRONZE,(x-.09,y,z),(x+.075,y,z),.77,40)
    rod('Irving Bank ivory dial','#dfc785',(x+.075,y,z),(x+.086,y,z),.632,40)
    for j in range(60):
        a=2*pi*j/60
        r=.49 if j%5==0 else .548
        rod('Clock minute marks',DARK,(x+.093,y+r*sin(a),z+r*cos(a)),
            (x+.093,y+.58*sin(a),z+.58*cos(a)),.018 if j%5==0 else .006,4)
    for angle,r in [(5.28,.48),(.96,.34)]:
        rod('Clock hands',DARK,(x+.11,y,z),(x+.11,y+r*sin(angle),z+r*cos(angle)),.026)
    gem('Clock hands',GOLD,(x+.137,y,z),(.035,.045,.045))


def end_glass(x,half,z,rise):
    for i in range(16):
        a,b = -half+2*half*i/16,-half+2*half*(i+1)/16
        for j in range(5):
            lo,hi=j*(rise+1.15)/5,(j+1)*(rise+1.15)/5
            ha=1.15+rise*sqrt(max(0,1-(a/half)**2))
            hb=1.15+rise*sqrt(max(0,1-(b/half)**2))
            if lo>=min(ha,hb):
                continue
            quad('Broadway leaded transom',rng.choice(['#a7aaa1','#9db6ae','#c4c4ab','#d5cbb5']),
                 (x,a+.012,z+lo+.014),(x,a+.012,z+min(hi,ha)),
                 (x,b-.012,z+min(hi,hb)),(x,b-.012,z+lo+.014))
    arch('y',0,x-.042,z+1.15,half*2,rise,'Tudor window archivolt',GOLD,False)
    for t in [-.75,-.5,-.25,0,.25,.5,.75]:
        rod('Tudor window bronze mullions',BRONZE,(x-.031,t*half,z),
            (x-.031,t*half,z+1.15+rise*sqrt(1-t*t)),.026)


def vestibule(axis,a,b,c,width):
    n=round((b-a)/.51)
    panel_box('Vestibule ceiling backing',BRONZE,axis,(a+b)/2,c,3.06,b-a,width,.11)
    for i in range(n):
        for j in range(round(width/.45)):
            u=a+.27+i*(b-a-.54)/max(1,n-1)
            v=c-width/2+.25+j*.45
            if i%2:
                v+=.115
            points=[local(axis,u+.24*cos(t*pi/3),v+.20*sin(t*pi/3),3.035) for t in range(6)]
            if axis=='x':
                points.reverse()
            add('Vestibule bronze hexagons',GOLD,points,[(0,i,i+1) for i in range(1,5)])
            gem('Vestibule rosettes',IVORY,local(axis,u,v,3.025),(.094,.094,.042))
    panel_box('Entrance bronze threshold',BRONZE,axis,b-.07,c,.01,.12,width,.04)


def arcade():
    for a,b,c,d in [(8.2,26.61,-R,R),(9.52,14.68,-21.55,-R),(9.52,14.68,R,21.59)]:
        floor(a,b,c,d)
    barrel('x',8.2,X-R,0)
    barrel('x',X+R,22.13,0)
    barrel('y',-16,-R,X)
    barrel('y',R,16,X)
    crossing()
    for side in [-1,1]:
        v=side*(R+.075)
        for a,b in [(8.2,X-R),(X+R,22.2),(22.2,26.61)]:
            wall('x',a,b,v,0,SPRING if b<25 else 3.1,-side)
            cornice('x',a,b,v,5.24 if b<25 else 2.55,-side)
        for x in [8.93,16.15,18.19]:
            door('x',x,v,.03,1.26,2.52,-side)
        for x in [X-R-.12,X+R+.12,20.96]:
            box('Clustered crossing pier',MARBLE,x,side*(R+.02),0,.34,.37,5.29)
            rod('Clustered crossing shafts',IVORY,(x,side*(R-.195),.17),(x,side*(R-.195),5.24),.063,8)
            corbel(x,side*(R-.22),4.28,-1 if x>X else 1,
                   'model' if side==1 and x<19 else 'coins' if side==-1 and x<19 else 'beam')
        for bank in [-1,1]:
            c=X+bank*(R+.075)
            a,b=sorted([side*R,side*16])
            wall('y',a,b,c,0,SPRING,-bank)
            cornice('y',a,b,c,5.25,-bank)
            for i in range(4):
                y=side*(4.05+i*2.18)
                door('y',y,c,.04,1.32,2.46,-bank)
                door('y',y,c,MEZZ+.03,1.20,1.66,-bank)
            wall('y',*sorted([side*16,side*21.55]),c,0,3.23,-bank)
        # One gallery deck per wing, open to the central crossing.
        box('Marble elevator gallery deck',MARBLE,X,side*9.3,MEZZ-.26,R*2,13.32,.26)
        box('Carved bronze gallery fascia',BRONZE,X,side*(R+.065),MEZZ-.29,R*2,.19,.27)
        railing('x',X-R+.04,X+R-.04,side*(R+.13),MEZZ)
        # Painted triptych in the gallery lunette.
        for j in [-1,0,1]:
            xx=X+j*1.38
            y=side*15.92
            title='Labor triptych' if side>0 else 'Commerce triptych'
            box(title,GOLD,xx,y,3.9,1.36,.16,2.08 if j==0 else 1.72)
            box(title,['#50686b','#6f453b','#57605b'][j+1],xx,y-side*.092,3.96,1.21,.023,1.94 if j==0 else 1.59)
            gem(title,'#bd996e',(xx,y-side*.12,5.27),(.16,.026,.18))
            gem(title,['#769495','#cc9d5b','#9e5d50'][j+1],(xx,y-side*.13,4.67),(.33,.04,.55))
            for k in [-1,1]:
                rod(title,'#be976f',(xx,y-side*.14,4.97),(xx+k*.37,y-side*.14,4.78),.057)
        for ix in range(3):
            for iy in range(8):
                coffer('Elevator hall blue-gilt coffers',X+(ix-1)*1.53,side*(3.45+iy*1.55),MEZZ-.30,1.47,1.48)
        vestibule('y',min(side*16,side*21.55),max(side*16,side*21.55),X,2*R)
        # Revolving doors, bronze axles and two glass leaves.
        cy=side*20.35
        rod('Side vestibule revolving door',GOLD,(X,cy,.06),(X,cy,2.68),.072,10)
        for angle in [pi/5,pi/5+pi/2]:
            dx,dy=.91*cos(angle),.91*sin(angle)
            a,b=(X-dx,cy-dy),(X+dx,cy+dy)
            solid('Vestibule revolving door glazing','#839694',
                  [(xx,yy,z) for z in [.16,2.56] for xx,yy in
                   [(a[0],a[1]),(b[0],b[1]),(b[0],b[1]+.025),(a[0],a[1]+.025)]])
            rod('Vestibule bronze door rail',BRONZE,(*a,2.56),(*b,2.56),.036)
        # Mailbox in each arcade corner.
        for x in [X-R-.27,X+R+.27]:
            y=side*(R-.13)
            box('Gothic bronze mailbox',BRONZE,x,y,.84,.27,.22,.88)
            grille('x',x,y-side*.125,.94,.25,.66)
    vestibule('x',22.10,26.61,0,2*R)
    end_glass(22.12,R,4.59,2.57)
    for side in [-1,1]:
        # Lateral approach stairs with upper overflow landing at vestibule.
        stair_along_x(21.5,17.0,1.04,MEZZ,side*3.42,n=20)
        box('Side stair landing',MARBLE,16.34,side*3.42,MEZZ-.24,1.32,1.07,.24)
        box('Side stair enclosure',MARBLE,19.25,side*4.04,0,4.65,.13,MEZZ+2)
        rod('Vestibule pendant suspension',BRONZE,(23.9,side*1.4,3.03),(23.9,side*1.4,2.69),.031)
        gem('Vestibule opal pendant',LAMP,(23.9,side*1.4,2.63),(.128,.128,.17))


def marble_hall():
    floor(-2.60,8.2,-3.97,3.97)
    for s in [-1,1]:
        side=s*4.05
        wall('x',-.7,8.2,side,0,7.51,-s)
        cornice('x',-.7,8.2,side,3.32,-s)
        cornice('x',-.7,8.2,side,7.05,-s)
        for x in [1.55,4.06,6.62]:
            door('x',x,side,.03,1.83,2.69,-s,False)
            panel_box('Arched upper shop windows','#446065', 'x',x,side-s*.114,4.1,1.82,.05,1.68)
            arch('x',x,side-s*.156,5.62,1.82,1.0,'Gilded upper window arches',GOLD,False)
            grille('x',x,side-s*.155,4.13,1.81,1.87)
            gem('Hall coats of arms',GOLD,(x,side-s*.255,3.5),(.15,.053,.17))
        wall('y',*sorted([s*R,s*4.05]),8.2,0,7.5,-1)
        wall('x',-2.6,-.7,side,0,3.16,-s)
        door('x',-1.65,side,.03,1.55,2.58,-s,False)
    wall('y',-4.05,4.05,-2.63,0,3.17,1)
    wall('y',-4.05,4.05,-.73,3.13,7.55,1)
    stair_along_x(5.88,2.90,2.91,1.98,n=12)
    box('Stair intermediate landing',IVORY,2.54,0,1.78,.72,2.91,.20)
    stair_along_x(2.18,-.01,2.91,1.54,base=1.98,n=9)
    box('Irving Bank mezzanine landing',IVORY,-.40,0,MEZZ-.23,.78,3.15,.23)
    door('y',0,-.73,MEZZ,2.65,2.59,1,False)
    clock(-.55,0,6.33)
    for i in range(10):
        for j in range(9):
            x,y=-.24+i*.864,-3.56+j*.89
            coffer('Marble Hall stained-glass skylight' if 1<=i<=8 and 2<=j<=6
                   else 'Marble Hall blue-green gilt coffers',x,y,7.56,.858,.885,
                   1<=i<=8 and 2<=j<=6)
    for i in range(2):
        for j in range(9):
            coffer('Rear hall coffers',-2.12+i*.88,-3.56+j*.89,3.16,.87,.885)
    for s in [-1,1]:
        for x in [0.1,2.82,5.5,7.69]:
            corbel(x,s*3.86,6.45,1,'beam')
        for x in [1.4,4.15,6.74]:
            rod('Marble Hall bronze wall light',BRONZE,(x,s*3.79,2.85),(x,s*3.79,3.07),.044)
            gem('Marble Hall opal wall light',LAMP,(x,s*3.76,3.14),(.108,.105,.17))


def registration():
    root=OUT.parents[2]
    t=towers.Tower(NAME,orjson.loads((root/'towers-footprints.json').read_bytes())[NAME])
    center=t.center-towers.ORIGIN
    with sqlite3.connect(f'file:{OUT.parents[1] / "Manhattan.sqlite"}?mode=ro',uri=True) as db:
        x,y,blob=db.execute("SELECT x,y,packet FROM geometry WHERE layer='towers' AND name=? ORDER BY rowid",
                             (NAME,)).fetchone()
    assert np.linalg.norm(center-[x,y])<.002
    _,key,_,_,verts,_=orjson.loads(blob)
    assert key=='towers-145'
    points=np.asarray(verts)
    xy=(points[:,:2]-center)@t.rotation.T
    east=points[xy[:,0]>26]
    z=round(float(east[east[:,2]<20,2].mean()),3)
    # Finished lobby level inferred from Broadway frontage grade plus two risers.
    return t,center,z+.32


def export():
    t,center,datum=registration()
    def world(points):
        a=np.asarray(points)
        return np.column_stack((a[:,:2]@t.rotation+center,a[:,2]+datum)).round(5)
    total=records=0
    all_points=[]
    with (OUT/'woolworth.jsonl').open('wb') as f:
        for (name,color),(points,faces) in sorted(mesh.items()):
            all_points.extend(points)
            for start in range(0,len(faces),8000):
                faceset=np.asarray(faces[start:start+8000])
                indices,codes=np.unique(faceset,return_inverse=True)
                vertices=world(np.asarray(points)[indices])
                codes=codes.reshape((-1,3))
                assert 0<len(vertices)<=24000 and codes.min()==0 and codes.max()==len(vertices)-1
                tri=vertices[codes]
                areas=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
                codes=codes[areas>1e-10]
                assert len(codes)>0 and np.isfinite(vertices).all()
                f.write(orjson.dumps([name,color,vertices.tolist(),codes.tolist()])+b'\n')
                total+=len(codes)
                records+=1
    assert 30000<=total<=220000,total
    # Each vertex must stay in the actual notched footprint, not merely its bounding box.
    from shapely import contains_xy
    a=np.asarray(all_points)
    inside=contains_xy(t.footprint.buffer(.002),a[:,0],a[:,1])
    assert np.all(inside),a[~inside][:10]
    cameras=[
        ('Broadway to the mosaic crossing',(24.45,.0,1.64),(12.3,.0,4.3),75),
        ('Beneath the crossing cupola',(13.28,-1.46,1.57),(11.75,.35,7.48),81),
        ('Park Place gallery toward the mosaic nave',(12.69,6.45,5.05),(11.72,-1.0,6.11),77),
        ('Marble Hall staircase and Irving Bank clock',(7.73,-.17,1.64),(.0,.0,5.45),76),
        ('Bank stair landing toward the stained-glass coffers',(.42,.02,4.65),(5.32,.2,6.96),75),
    ]
    data=[[name,*world([eye,aim]).tolist(),fov] for name,eye,aim,fov in cameras]
    (OUT/'cameras.json').write_bytes(orjson.dumps(data,option=orjson.OPT_INDENT_2)+b'\n')
    print(f'{records} records, {total} triangles, {len(cameras)} cameras, floor datum {datum:.3f} m')


if __name__=='__main__':
    arcade()
    marble_hall()
    export()
