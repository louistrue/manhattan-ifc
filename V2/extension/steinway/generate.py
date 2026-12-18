#!/usr/bin/env python3
"""Colored triangle reconstruction of the Steinway Hall reception room."""
from collections import defaultdict
from math import cos, sin, pi, sqrt, tan
from pathlib import Path
import sqlite3
import sys

sys.dont_write_bytecode = True
import numpy as np
import orjson
from shapely import Polygon, box as clip_box, constrained_delaunay_triangles

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
import towers

parts = defaultdict(lambda: ([], []))
cream = '#e3d4bb'
light = '#f1e4ce'
shadow = '#bdad97'
gold = '#bb8e49'
brass = '#78532f'
green = '#49554c'
olive = '#80795c'
dark = '#293033'
wood = '#463027'
tau = 2*pi

def mesh(name, color, points, triangles):
    vertices, faces = parts[name, color]
    start = len(vertices)
    vertices.extend(points)
    faces.extend(tuple(start+i for i in t) for t in triangles)

def quad(name, color, *points):
    mesh(name, color, points, [(0,1,2),(0,2,3)])

def fill(name, color, outline, f):
    for tri in constrained_delaunay_triangles(Polygon(outline)).geoms:
        mesh(name, color, [f(*point) for point in list(tri.exterior.coords)[:3]], [(0,1,2)])

def strips(name, color, rings, closed=True):
    n = len(rings[0])
    faces = []
    for k in range(len(rings)-1):
        for i in range(n if closed else n-1):
            a, b = k*n+i, k*n+(i+1)%n
            faces.extend([(a,b,b+n),(a,b+n,a+n)])
    mesh(name, color, [p for ring in rings for p in ring], faces)

def solid(name, color, outline, lo, hi, f=lambda x,y,z:(x,y,z)):
    strips(name,color,[[f(x,y,z) for x,y in outline] for z in (lo,hi)])
    fill(name,color,outline,lambda x,y:f(x,y,hi))
    fill(name,color,outline[::-1],lambda x,y:f(x,y,lo))

def rect(x1,y1,x2,y2):
    return [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]

def box(name,color,x1,y1,z1,x2,y2,z2,f=lambda x,y,z:(x,y,z)):
    solid(name,color,rect(x1,y1,x2,y2),z1,z2,f)

def tube(name,color,points,r,n=7):
    rings=[]
    for i,p in enumerate(points):
        p=np.asarray(p)
        direction=np.asarray(points[min(i+1,len(points)-1)])-points[max(i-1,0)]
        direction=direction/np.linalg.norm(direction)
        u=np.cross(direction,(0,0,1) if abs(direction[2])<.92 else (1,0,0))
        u=u/np.linalg.norm(u)
        v=np.cross(direction,u)
        rings.append([p+r*(cos(tau*j/n)*u+sin(tau*j/n)*v) for j in range(n)])
    strips(name,color,rings,False if n==1 else True)

def lathe(name,color,x,y,profile,n=32,f=lambda x,y,z:(x,y,z),flutes=0):
    rings=[]
    for z,r in profile:
        rings.append([f(x+(r-(.021 if flutes else 0)*sin(flutes*tau*i/n)**2)*cos(tau*i/n),
                        y+(r-(.021 if flutes else 0)*sin(flutes*tau*i/n)**2)*sin(tau*i/n),z)
                      for i in range(n)])
    strips(name,color,rings)

def oval_points(x,y,rx,ry,n=20):
    return [(x+rx*cos(tau*i/n),y+ry*sin(tau*i/n)) for i in range(n)]

def gem(name,color,x,y,z,r,h):
    lathe(name,color,x,y,[(z-h,.001),(z-h*.30,r*.72),(z+h*.22,r),(z+h,.001)],7)

def octagon(a,b):
    return [(-b,-a),(b,-a),(a,-b),(a,b),(b,a),(-b,a),(-a,b),(-a,-b)]

A,B=5.65,3.38
outline=octagon(A,B)

def wall(k):
    a=np.asarray(outline[k])
    b=np.asarray(outline[(k+1)%8])
    u=(b-a)/np.linalg.norm(b-a)
    v=np.array([-u[1],u[0]])
    c=(a+b)/2
    def f(s,d,z):
        x,y=c+s*u+d*v
        return x,y,z
    return f, np.linalg.norm(b-a)/2

def band(name,color,f,r1,r2,z,depth,back,n=36):
    rings=[[
        f(r*cos(pi*i/n),d,z+r*sin(pi*i/n))
        for i in range(n+1)] for r,d in ((r1,depth),(r2,depth),(r2,back),(r1,back),(r1,depth))]
    strips(name,color,rings,False)

def panel_frame(name,color,points,r):
    tube(name,color,[*points,points[0]],r,6)

def structure():
    solid('Kasota limestone floor', '#c5a574',outline,-.15,0)
    for i in range(-8,9):
        for j in range(-8,9):
            x,y=i*.66,j*.66
            if abs(x)+abs(y)<8.7:
                solid('Alps green marble floor inlays',green,rect(x-.059,y-.059,x+.059,y+.059),0,.003)
    for k in range(8):
        f,w=wall(k)
        for depth,col in ((.21,dark),(.35,green),(.41,shadow)):
            box('Perimeter inlaid stone band',col,-w+.03,depth,.001,w-.03,depth+.055,.007,f)
        for z,depth,col in ((.11,.075,dark),(.93,.13,green),(1.02,.17,shadow),(4.61,.20,shadow),
                            (4.73,.27,cream),(4.86,.34,light),(5.03,.25,cream),(5.17,.18,shadow)):
            spans=[(-w,-2.26),(2.26,w)] if k%2==0 else [(-w,w)]
            for l,r in spans:
                box('Continuous marble cornice and dado',col,l,-.015,z-.032,r,depth,z+.033,f)
        if k%2:
            box('Diagonal plaster and green marble dado',olive,-w,-.09,.02,w,0,4.78,f)
            box('Tinos marble dado',green,-w,.005,.13,w,.08,1.00,f)
            frame=rect(-.80,1.83,.80,3.90)
            fill('Gilt frame composer portraits',wood,frame,lambda s,z:f(s,.035,z))
            panel_frame('Gilt frame composer portraits',gold,[f(s,.070,z) for s,z in frame],.040)
            portrait=[(-.62,2.0),(.62,2.0),(.46,2.62),(.19,2.8),(-.22,2.84),(-.52,2.56)]
            fill('Composer coat',dark,portrait,lambda s,z:f(s,.079,z))
            fill('Composer face', '#b18462', oval_points(.04,3.08,.235,.34),lambda s,z:f(s,.085,z))
            fill('Composer hair', '#544031', oval_points(-.03,3.31,.30,.21),lambda s,z:f(s,.091,z))
            fill('Composer cravat',light,[(-.18,2.82),(.21,2.82),(.09,2.38)],lambda s,z:f(s,.091,z))
            box('Portrait title tablet',cream,-.29,.035,1.58,.29,.10,1.69,f)
            for side in (-1,1):
                path=[f(side*(.14+.28*sin(pi*i/18)),.24,4.02+.022*i) for i in range(19)]
                tube('Bronze portrait sconces',brass,path,.028)
                p=f(side*.15,.24,4.52)
                gem('Sconce flame shades', '#fff0ba',*p,.064,.135)
            # Rising corner pendentive, with shallow octagonal coffers.
            for row in range(4):
                for j in range(5-row%2):
                    s=(j-(4-row%2)/2)*.53
                    z=5.44+row*.61
                    depth=.095+(z-5)**2*.09
                    ring=[f(x,depth+.02,zz) for x,zz in oval_points(s,z,.248,.27,6)]
                    panel_frame('Hexagonal pendentive coffers',light,ring,.023)
                    inner=[f(x,depth+.025,zz) for x,zz in oval_points(s,z,.192,.21,6)]
                    panel_frame('Hexagonal pendentive coffers',shadow,inner,.012)
            strips('Rising octagonal pendentives',cream,[
                [f(-w+.115*i,.08+(.43*i)**2*.09,5.0+.43*i),
                 f(w-.115*i,.08+(.43*i)**2*.09,5.0+.43*i)] for i in range(10)],False)
        else:
            for side in (-1,1):
                s=side*2.32
                box('Ionic marble plinths',dark,s-.315,.18,.025,s+.315,.82,.19,f)
                lathe('Fluted Brescia marble shafts',cream,s,.49,
                      [(.19,.29),(.25,.30),(.30,.26),(.39,.246),(.57,.232),(2.4,.226),
                       (4.26,.189),(4.39,.198),(4.44,.237)],96,f,24)
                box('Ionic abaci',light,s-.30,.21,4.55,s+.30,.77,4.68,f)
                for handed in (-1,1):
                    spiral=[]
                    for i in range(25):
                        t=i*tau*1.35/24
                        r=.139*(1-i/28)
                        spiral.append(f(s+handed*(.183+r*cos(t)),.757,4.513+r*sin(t)))
                    tube('Ionic capital volutes',light,spiral,.023)
                p=side*3.07
                box('Fluted green marble pilasters',green,p-.275,.015,.17,p+.275,.23,4.54,f)
                for j in range(-5,6):
                    tube('Pilaster fluting','#71796a',[f(p+j*.039,.234,.39),f(p+j*.039,.234,4.32)],.014,6)
                for j in range(-4,5):
                    x,y,z=f(p+j*.058,.265,4.53)
                    gem('Egg and dart pilaster capitals',shadow,x,y,z,.033,.067)
                box('Arch side panels',olive,min(side*2.38,side*w),-.08,1.03,max(side*2.38,side*w),0,5.16,f)
            arch_edge=[(2.09*cos(a),4.68+2.09*sin(a)) for a in np.linspace(0,pi,45)]
            spandrel=[(-w,4.68),(-w,7.39),(w,7.39),(w,4.68),*arch_edge]
            fill('Plaster above the marble arches',shadow,spandrel,lambda s,z:f(s,-.16,z))
            for r,d,col in [(2.10,.38,light),(2.19,.33,shadow),(2.37,.30,cream),(2.54,.22,light),
                            (2.72,.15,shadow),(2.90,.10,cream)]:
                band('Marble arch archivolts',col,f,r,r+.095,4.68,d,-.13)
            band('Coffered arch soffits',shadow,f,2.43,2.87,4.68,.09,-.35)
            for i in range(17):
                t=pi*(i+.5)/17
                for r in (2.58,2.76):
                    corners=[f(rr*cos(tt),.102,4.68+rr*sin(tt))
                             for rr,tt in ((r-.061,t-.062),(r+.061,t-.062),(r+.061,t+.062),(r-.061,t+.062))]
                    panel_frame('Arch coffers and beading',light,corners,.017)
            for i in range(-12,13):
                x=i*.25
                if abs(x)>2.18:
                    box('Cornice dentils',light,x-.048,.26,4.84,x+.048,.40,4.93,f)
            # Paired curling horns and the elongated central keystone mask.
            for side in (-1,1):
                tube('Ram head keystones',gold,[f(side*(.16+(.16-i*.006)*cos(i*.31)),.40,7.02+(.16-i*.006)*sin(i*.31)) for i in range(23)],.027)
            x,y,z=f(0,.40,6.99)
            gem('Ram head keystones',cream,x,y,z,.102,.195)
        # Plaster backing closes the spaces behind the modeled pendentives.
        if k%2:
            box('Pendentive backing',cream,-w-.12,-.19,4.64,w+.12,-.035,7.42,f)
        else:
            for side in (-1,1):
                x=side*2.28
                box('Marble reveals',cream,x-.23,-.38,.02,x+.23,.10,4.73,f)
                x=side*(w-.49)
                box('Spandrel backing',cream,x-.66,-.27,.02,x+.66,-.13,7.40,f)
            if k in (0,2,6):
                box('Lunette glazing','#aaafb0' if k!=2 else cream,-2.25,-.54,4.56,2.25,-.46,6.87,f)
            if k==0:
                box('Display plinth',green,-2.2,-1.06,0,2.2,0,.46,f)
                for side in (-1,1):
                    x=side*2.12
                    box('Display returns',cream,x-.06,-1.06,.45,x+.06,0,4.71,f)
            if k==4:
                box('Balcony ceiling',cream,-3.05,-2.82,6.98,3.05,0,7.14,f)
    # Bridge the octagonal top to the circular plaster dome.
    rings=[]
    for t in np.linspace(0,1,11):
        row=[]
        for i in range(128):
            a=tau*i/128
            x,y=cos(a),sin(a)
            r=min(A/max(abs(x),abs(y)),(A+B)/(abs(x)+abs(y)))
            row.append(((r*(1-t)+5.03*t)*x,(r*(1-t)+5.03*t)*y,7.36+1.18*t))
        rings.append(row)
    strips('Plaster dome pendentive transition',cream,rings)

def dome_z(x,y):
    return 8.52+2.12*(1-(x*x+y*y)/5.04**2)

def dome():
    radii=np.linspace(.012,5.04,26)
    strips('Shallow parchment dome','#d2aa68',[
        [(r*cos(tau*i/144),r*sin(tau*i/144),dome_z(r*cos(tau*i/144),r*sin(tau*i/144)))
         for i in range(144)] for r in radii])
    for r,col,w in [(5.02,cream,.071),(4.89,light,.046),(4.75,brass,.035),(4.56,gold,.029),
                    (4.46,green,.035),(4.33,shadow,.022),(.72,gold,.035),(.51,green,.041),(.26,light,.037)]:
        ring=oval_points(0,0,r,r,144)
        panel_frame('Dome rings and painted friezes',col,[(x,y,dome_z(x,y)-.055) for x,y in ring],w)
    for i in range(100):
        a=tau*i/100
        x,y=4.92*cos(a),4.92*sin(a)
        gem('Pearled dome cornice',light,x,y,dome_z(x,y)-.086,.037,.045)
    for i in range(64):
        a=tau*i/64
        x,y=4.65*cos(a),4.65*sin(a)
        ring=oval_points(x,y,.105,.105,12)
        fill('Painted portrait roundels','#85503a',ring,lambda u,v:(u,v,dome_z(u,v)-.035))
        panel_frame('Painted portrait roundels',gold,[(u,v,dome_z(u,v)-.047) for u,v in ring],.014)
        gem('Painted portrait roundels',cream,x,y,dome_z(x,y)-.046,.039,.010)
    for k in range(4):
        angle=k*pi/2
        def painted(s,r,d=.075):
            x,y=s*cos(angle)-r*sin(angle),s*sin(angle)+r*cos(angle)
            return x,y,dome_z(x,y)-d
        scene=[(-.47,.93),(.47,.93),(.47,1.65),(.78,1.65),(1.20,3.89),
               (-1.20,3.89),(-.78,1.65),(-.47,1.65)]
        # Tessellate the flat mural plan so the design follows the dome.
        poly=Polygon(scene)
        for s in np.arange(-1.2,1.2,.16):
            for r in np.arange(.92,3.9,.16):
                clipped=poly.intersection(clip_box(s,r,s+.16,r+.16))
                if clipped.geom_type=='Polygon' and clipped.area>1e-8:
                    fill('Four T-shaped music allegories','#674733',list(clipped.exterior.coords)[:-1],painted)
        for (s,r),(u,v) in zip(scene,scene[1:]+scene[:1]):
            tube('Gilt allegory moldings',gold,[painted(s+(u-s)*i/16,r+(v-r)*i/16,.105) for i in range(17)],.040)
        for j,(s,r) in enumerate(((-.55,2.67),(.38,2.35),(.28,3.33))):
            col=('#a86248','#85948b','#c19a67')[j]
            fill('Allegory draped robes',col,[(s-.29,r-.42),(s+.28,r-.49),(s+.24,r-.12),(s+.10,r+.13),(s-.11,r+.19),(s-.21,r-.10)],lambda x,y:painted(x,y,.117))
            fill('Allegory faces','#d6a879',oval_points(s,r+.24,.105,.135),lambda x,y:painted(x,y,.12))
            tube('Allegory arms','#d6a879',[painted(s-.1,r+.05,.13),painted(s-.25,r+.28,.13),painted(s-.33,r+.29,.13)],.032)
        for side in (-1,1):
            for j in range(5):
                r=1.25+j*.57
                s=side*(.7+j*.20)
                for col,sz in [(brass,1),(green,.76)]:
                    scroll=[painted(s+side*.23*sz*(i/16)+.087*sz*cos(i*.6),r+.20*sz*sin(i*.6),.095) for i in range(17)]
                    tube('Painted foliate grotesques',col,scroll,.018,6)

def surround():
    for k in (0,2,4,6):
        f,_=wall(k)
        if k==0:
            # Shadow-box bow and gathered silk, with a bright opaque window proxy.
            for j in range(34):
                x=-2.15+j*4.30/34
                x2=x+4.30/34
                def window(s,z):
                    return f(s,-.97+.32*(1-(s/2.17)**2),z)
                quad('Curved street display glazing', '#becbd0',window(x,.45),window(x2,.45),window(x2,4.72),window(x,4.72))
            for z in (.47,2.18,4.64):
                tube('Curved brass window tracery', brass,[window(x,z) for x in np.linspace(-2.14,2.14,38)],.036)
            for side in (-1,1):
                folds=[]
                for z in np.linspace(.48,6.74,33):
                    t=(z-.48)/6.26
                    outer=2.09*sqrt(max(.008,1-((max(0,z-4.68))/2.10)**2))
                    inner=outer*(.91-.83*t**2)
                    row=[f(side*(inner+(outer-inner)*j/32),-.37+.095*cos(j*tau/5.3),z) for j in range(33)]
                    folds.append(row)
                strips('Gathered champagne silk drapery','#9a774f',folds,False)
                for j in range(0,33,3):
                    tube('Drapery highlights','#b39063',[row[j] for row in folds],.019,6)
                tube('Gold tassel cords',gold,[f(side*x,-.216-.08*sin(i*pi/16),2.13+.07*sin(i*pi/16))
                                              for i,x in enumerate(np.linspace(1.51,2.04,17))],.028)
                x,y,z=f(side*1.76,-.23,1.98)
                gem('Gold tassel cords',gold,x,y,z,.052,.13)
        if k in (2,6):
            depth=2.12 if k==2 else 2.25
            box('Foyer floors',shadow,-2.26,-depth,.0,2.26,.02,.042,f)
            for side in (-1,1):
                x=side*2.15
                box('Hall limestone walls',cream,x-.08,-depth,.05,x+.08,.01,3.85,f)
                box('Hall marble dado',green,x-.10,-depth,.06,x+.10,.01,.76,f)
            for i in range(12):
                for j in range(4):
                    x=-2.10+.35*i
                    y=-depth+.47*j
                    if (i+j)%2==0:
                        box('Black and ivory hall paving',dark,x,y,.042,x+.35,y+.47,.047,f)
            strips('Hall barrel vault',light,[[f(2.15*cos(a),d,3.05+1.53*sin(a)) for a in np.linspace(0,pi,36)]
                                             for d in (-depth,.015)],False)
            box('Hall end wall',olive,-2.25,-depth-.09,.05,2.25,-depth,4.82,f)
            door_z=3.02
            for x in (-1.30,-.69,0,.69,1.30):
                box('Bronze glazed doors',brass,x-.026,-depth+.015,.06,x+.026,-depth+.082,door_z,f)
            for z in (.08,.86,2.27,door_z):
                box('Bronze glazed doors',brass,-1.32,-depth+.016,z-.026,1.32,-depth+.085,z+.026,f)
            box('Glazed door reflection proxy','#879598',-1.27,-depth+.017,.11,1.27,-depth+.031,door_z-.03,f)
            for x in (-.17,.17):
                tube('Door pull hardware',gold,[f(x,-depth+.13,1.0),f(x,-depth+.17,1.11),f(x,-depth+.17,1.38),f(x,-depth+.13,1.47)],.025)
            if k==6:
                band('West glazed arched screen',gold,f,1.98,2.04,4.66,-.025,-.1)
                for x in (-1.9,-1.31,-.69,0,.69,1.31,1.9):
                    h=4.66+sqrt(1.98**2-x*x)
                    tube('West arched glazing mullions',brass,[f(x,-.09,.17),f(x,-.09,h)],.029)
                for z in (2.37,3.71,4.58,5.45):
                    w=sqrt(1.98**2-max(0,z-4.66)**2)
                    tube('West arched glazing transoms',brass,[f(-w,-.09,z),f(w,-.09,z)],.028)
            else:
                for i in range(10):
                    box('East foyer marble stair',cream,.91,-2.01+i*.176,.045,2.02,-1.83+i*.176,.17*(i+1),f)
                tube('East stairs wood handrail',wood,[f(.88,-2.04,.94),f(.88,-.24,2.68)],.043)
                for i in range(6):
                    d=-2+i*.296
                    tube('East stair balusters',brass,[f(.88,d,.18+.277*i),f(.88,d,.94+.277*i)],.016)
        if k==4:
            box('North alcove floor',cream,-3.05,-2.74,-.05,3.05,.03,.04,f)
            box('North curved balcony rear wall',olive,-3.1,-2.80,.04,3.10,-2.71,7.1,f)
            for side in (-1,1):
                x=side*2.31
                box('North alcove side walls',olive,x-.08,-2.73,.03,x+.08,0,7.06,f)
            xs=np.linspace(-2.26,2.26,43)
            def nose(s):
                return .34-.58*(s/2.26)**2
            solid('Convex green balcony fascia',green,[(x,nose(x)) for x in xs]+[(2.26,-2.70),(-2.26,-2.70)],3.81,4.19,f)
            for z in (4.12,4.22,5.10):
                tube('Curved balcony brass and walnut rail',wood if z==5.10 else gold,
                     [f(x,nose(x)+.021,z) for x in xs],.043)
            for s in np.linspace(-2.17,2.17,31):
                d=nose(s)+.033
                tube('Balcony iron balusters',dark,[f(s,d,4.23),f(s,d,5.07)],.017)
            for s in np.linspace(-1.94,1.94,9):
                panel_frame('Balcony scrollwork',gold,[f(x,nose(x)+.045,z) for x,z in oval_points(s,4.66,.115,.31)],.013)
                for sign in (-1,1):
                    tube('Balcony scrollwork',brass,[f(s+sign*(.045+i*.005)*cos(i*.34),nose(s)+.058,4.67+(.04+.009*i)*sin(i*.34)) for i in range(24)],.011)
            # Three green marble arches in the rear alcove.
            for s in (-1.48,0,1.48):
                def arch(t,d,z):
                    return f(s+t,-2.68+d,z)
                fill('Recessed alcove openings','#39332d', [(-.62,.07),(.62,.07)]+[(.62*cos(a),2.23+.62*sin(a)) for a in np.linspace(0,pi,22)],lambda x,z:arch(x,.004,z))
                band('Green marble alcove arch surrounds',green,arch,.62,.72,2.23,.055,-.02,22)
                for j in (-1,1):
                    box('Green marble alcove jambs',green,j*.67-.05,.01,.05,j*.67+.05,.05,2.23,arch)
            # Single-stroke geometric lettering follows the curved fascia.
            letters = {
                'S': [[(1,1),(0,1),(0,.5),(1,.5),(1,0),(0,0)]],
                'T': [[(0,1),(1,1)],[(.5,1),(.5,0)]],
                'E': [[(1,1),(0,1),(0,0),(1,0)],[(0,.5),(.8,.5)]],
                'I': [[(.5,0),(.5,1)],[(.2,0),(.8,0)],[(.2,1),(.8,1)]],
                'N': [[(0,0),(0,1),(1,0),(1,1)]],
                'W': [[(0,1),(.2,0),(.5,.62),(.8,0),(1,1)]],
                'A': [[(0,0),(.5,1),(1,0)],[(.22,.42),(.78,.42)]],
                'Y': [[(0,1),(.5,.5),(1,1)],[(.5,.5),(.5,0)]],
                'O': [[(.17,0),(0,.18),(0,.82),(.17,1),(.83,1),(1,.82),(1,.18),(.83,0),(.17,0)]],
                '&': [[(1,0),(0,.76),(.2,1),(.54,1),(.69,.79),(.06,.28),(.06,.10),(.28,0),(.55,0),(1,.48)]],
            }
            caption='STEINWAY & SONS'
            for i,char in enumerate(caption):
                for stroke in letters.get(char, []):
                    points=[]
                    for x,z in stroke:
                        s=(i-(len(caption)-1)/2)*.19+(x-.5)*.137
                        points.append(f(s,nose(s)+.025,3.895+z*.182))
                    tube('STEINWAY & SONS fascia inscription',gold,points,.012,6)

def chandelier():
    lathe('Chandelier ceiling rose',gold,0,0,[(10.30,.10),(10.38,.34),(10.48,.37),(10.55,.22),(10.62,.14)])
    for i in range(16):
        z=10.27-i*.107
        panel_frame('Suspension chain',brass,[(.044*cos(tau*j/14)*(1 if i%2 else .23),
                                              .044*cos(tau*j/14)*(.23 if i%2 else 1),z+.075*sin(tau*j/14)) for j in range(14)],.011)
    lathe('Chandelier crystal stem','#cfcfd3',0,0,[(6.33,.048),(6.44,.12),(6.62,.22),(6.80,.09),(7.08,.14),
                                                   (7.26,.24),(7.47,.10),(7.81,.15),(8.14,.052),(8.65,.064)],20)
    for tier,(r,z,n) in enumerate(((.86,7.47,12),(1.27,6.91,18),(.58,6.55,9))):
        panel_frame('Chandelier gilt gallery',gold,[(x,y,z) for x,y in oval_points(0,0,r*.68,r*.68,64)],.034)
        for j in range(n):
            a=tau*(j+.12*tier)/n
            def radial(d,zz):
                return d*cos(a),d*sin(a),zz
            arm=[radial(.145+(r-.145)*i/20,z-.18*sin(pi*i/20)+.13*(i/20)**3) for i in range(21)]
            tube('Scrolled chandelier arms',brass,arm,.024)
            x,y,_=arm[-1]
            lathe('Candle cups and stems',gold,x,y,[(z+.08,.12),(z+.13,.105),(z+.18,.044),(z+.34,.043)],14)
            gem('Candle bulbs','#fff3c9',x,y,z+.40,.047,.086)
            for h in range(3):
                d=r*(.45+.18*h)
                for m in range(3):
                    gem('Faceted crystal drops',('#d4dce2','#ede9da','#b9b5a6')[m],*radial(d,z-.15-.09*m),.036 if m<2 else .058,.06 if m<2 else .12)
            next_a=a+tau/n
            swag=[(r*.87*cos(a+(next_a-a)*i/15),r*.87*sin(a+(next_a-a)*i/15),z-.10-.24*sin(pi*i/15))
                  for i in range(16)]
            tube('Crystal bead swags','#d6ccc0',swag,.013,5)
            for p in swag[2:-1:3]:
                gem('Crystal bead swags','#e9dfcb',*p,.027,.034)

def furnishings():
    solid('Octagonal olive reception carpet','#515141',octagon(3.43,2.05),.009,.034)
    panel_frame('Carpet perimeter braid','#837453',[(x,y,.036) for x,y in octagon(3.33,1.99)],.013)
    def piano(x,y,z):
        a=-.27
        return 1.68+x*cos(a)-y*sin(a),-3.59+x*sin(a)+y*cos(a),z
    # The straight keyboard cheek and wing-shaped rim of the ivory grand.
    rim=[(-.78,-.31),(.78,-.31),(.78,.50),(.71,.83),(.56,1.08),(.35,1.28),(.23,1.59),
         (.22,1.98),(.13,2.23),(-.06,2.40),(-.32,2.46),(-.55,2.36),(-.72,2.15),(-.78,1.87)]
    solid('Ivory grand piano case',cream,rim,.76,.91,piano)
    strips('Ivory grand molded rim',light,[[piano(x,y,z) for x,y in rim] for z in (.91,1.01)])
    solid('Grand piano soundboard', '#ab7950',rim,.89,.924,piano)
    for i in range(43):
        x=-.65+i*.030
        tube('Piano strings and harp',gold,[piano(x,.25,.947),piano(x*.38-.18,2.17-.91*i/43,.947)],.003,4)
    lid=[(x,y) for x,y in rim if y>=.49]
    lid=[(-.78,.48),*lid,(.78,.48)] if lid[0][0]<0 else [(-.78,.48),*lid]
    def raised(x,y,z):
        return piano(x,y,z+1.00+.50*(x+.78))
    solid('Propped white grand piano lid',light,lid,.018,.075,raised)
    tube('Piano lid prop',brass,[piano(.55,1.09,.922),raised(.52,1.07,.02)],.015)
    box('Grand piano keyboard bed',cream,-.78,-.47,.74,.78,-.01,.83,piano)
    for i in range(52):
        x=-.686+i*.0264
        box('Ivory piano keys','#fcf4db',x,-.469,.83,x+.024,-.104,.861,piano)
        if i<51 and i%7 in (0,1,3,4,5):
            box('Ebony piano keys','#222125',x+.019,-.311,.861,x+.032,-.101,.885,piano)
    for x,y in ((-.62,-.08),(.62,-.08),(-.24,2.15)):
        lathe('Turned grand piano legs',cream,x,y,[(.059,.077),(.16,.057),(.39,.055),(.56,.071),(.71,.10),(.78,.085)],16,piano)
        lathe('Grand piano brass casters',gold,x,y,[(.023,.045),(.045,.052),(.069,.04)],12,piano)
    for x in (-.11,.11):
        tube('Piano pedal lyre',cream,[piano(x,.38,.74),piano(x*1.4,.38,.43),piano(x*.72,.36,.18)],.038)
    for x in (-.083,0,.083):
        box('Grand piano pedals',gold,x-.021,.10,.09,x+.021,.36,.12,piano)
    box('Piano bench lacquer frame',cream,-.57,-1.38,.46,.57,-.88,.54,piano)
    box('Piano bench leather cushion',dark,-.56,-1.36,.54,.56,-.90,.61,piano)
    for x in (-.49,.49):
        for y in (-1.30,-.96):
            lathe('Piano bench legs',cream,x,y,[(.017,.037),(.22,.028),(.47,.045)],12,piano)
    for k in (1,3,5,7):
        f,_=wall(k)
        # Small bronzed scallop grille set into the wainscot.
        box('Radiator grille recess',dark,-.65,.087,.30,.65,.115,.83,f)
        for s in np.linspace(-.60,.60,15):
            for z in (.44,.63):
                tube('Scalloped radiator grille',brass,[f(s+.043*cos(a),.132,z+.071*sin(a)) for a in np.linspace(0,pi,10)],.009,5)
        # A pair of historically inspired wood-and-leather seats at diagonal walls.
        if k in (3,7):
            def seat(x,y,z):
                return f(x,y+1.32,z)
            box('Mahogany reception armchair',wood,-.40,-.35,.38,.40,.38,.47,seat)
            box('Oxblood seat upholstery','#784835',-.37,-.32,.47,.37,.31,.59,seat)
            box('Oxblood seat upholstery','#784835',-.35,-.37,.59,.35,-.22,1.21,seat)
            for x in (-.33,.33):
                for y in (-.29,.29):
                    lathe('Armchair turned legs',wood,x,y,[(.04,.048),(.13,.032),(.36,.052),(.48,.044)],14,seat)
                tube('Armchair shaped arms',wood,[seat(x,-.29,.96),seat(x,.02,.86),seat(x,.34,.81),seat(x,.34,.54)],.041)
            panel_frame('Armchair brass nailheads',gold,[seat(x,-.212,z) for x,z in rect(-.31,.68,.31,1.15)],.014)

def registration():
    name='111 West 57th Street'
    tower=towers.Tower(name,orjson.loads((ROOT/'towers-footprints.json').read_bytes())[name])
    anchor=tower.center-towers.ORIGIN
    with sqlite3.connect(f'file:{OUT.parents[1]/"Manhattan.sqlite"}?mode=ro',uri=True) as db:
        rows=db.execute("SELECT x,y,packet FROM geometry WHERE layer='towers' AND name=?",(name,)).fetchall()
    assert rows
    assert all(np.linalg.norm(np.array([x,y])-anchor)<.01 for x,y,_ in rows)
    vertices=np.concatenate([np.asarray(orjson.loads(data)[4]) for _,_,data in rows])
    local=(vertices[:,:2]-anchor)@tower.rotation.T
    lo=float(local[:,1].min())
    grade=float(vertices[:,2].min())
    assert -31.0<lo<-30.5 and 18<grade<19
    return tower.rotation,anchor,np.array([-3.55,-23.72,round(grade+.27,3)])

def export():
    rotation,anchor,offset=registration()
    def world(points):
        xyz=np.asarray(points)+offset
        xyz[:,:2]=xyz[:,:2]@rotation+anchor
        return xyz.round(5)
    with (OUT/'steinway.jsonl').open('wb') as out:
        for (name,color),(v,f) in parts.items():
            points,index=np.unique(world(v),axis=0,return_inverse=True)
            faces=index[np.asarray(f)]
            a,b,c=points[faces].transpose(1,0,2)
            faces=faces[np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-9]
            for start in range(0,len(faces),7900):
                chunk=faces[start:start+7900]
                used,remap=np.unique(chunk,return_inverse=True)
                out.write(orjson.dumps(['Steinway Hall | '+name,color,points[used].tolist(),remap.reshape(-1,3).tolist()])+b'\n')
    cameras=[
        ['Rotunda from southwest',(-3.14,-4.01,1.69),(.20,4.90,4.02),92],
        ['South display and white grand',(-3.47,3.03,1.65),(1.13,-3.65,2.87),83],
        ['Balcony toward the display arch',(-.34,6.64,5.46),(.20,-2.48,4.82),80],
        ['Chandelier, murals and coffers',(0.22,-2.20,2.46),(-.20,.76,8.49),91],
        ['Keyboard and reception room',(3.22,-5.16,1.40),(1.60,-3.76,.82),84],
    ]
    (OUT/'cameras.json').write_bytes(orjson.dumps([
        [name,*world([eye,target]).tolist(),fov] for name,eye,target,fov in cameras
    ],option=orjson.OPT_INDENT_2))
    print('Registration:',anchor.tolist(), 'local room origin:',offset.tolist())

if __name__=='__main__':
    structure()
    dome()
    surround()
    chandelier()
    furnishings()
    export()
