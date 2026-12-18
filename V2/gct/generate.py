"""Generate the Grand Central public interior from plan-space architectural geometry."""
from collections import defaultdict
from math import atan2, ceil, cos, pi, sin, sqrt, tau
from pathlib import Path
import random
import sqlite3
import sys

import numpy as np
import orjson
from shapely.geometry import MultiPoint, Polygon, box as rectangle
from shapely.ops import unary_union

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
sys.path.insert(0, str(ROOT))
import geo
import relief

SHELL = 'blocks-17558'
groups = defaultdict(lambda: ([], []))
zone = 'Main Concourse'
STONE = '#d6bc97'
SHADE = '#b89773'
CREAM = '#eddbba'
MARBLE = '#cbb394'
FLOOR = '#bca88e'
BRONZE = '#594433'
GILT = '#b58945'
DARK = '#342b28'
GLASS = '#93b4b5'
IVORY = '#fff0c3'
BLUE = '#367f83'
DINING = -5.10
BALCONY = 4.25


def mesh(part, color, vertices, faces):
    vs, fs = groups[f'Grand Central Terminal | {zone} | {part}', color]
    offset = len(vs)
    vs.extend(vertices)
    fs.extend(tuple(offset + i for i in face) for face in faces)


def quad(part, color, a, b, c, d):
    mesh(part, color, [a, b, c, d], [(0, 1, 2), (0, 2, 3)])


def box(part, color, x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    vertices = [(x, y, z) for z in (z0, z1) for x, y in
                [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
    mesh(part, color, vertices, [
        (0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4),
        (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])


def plane(part, color, shape, coordinates, reverse=False):
    for polygon in geo.polys(shape):
        xy, faces, _ = geo.plane(polygon)
        mesh(part, color, [coordinates(u, v) for u, v in xy],
             faces[:, ::-1] if reverse else faces)


def profile(part, color, center, axis, rings, sides=20):
    base = np.asarray(center, dtype=float)
    n = np.asarray(axis, dtype=float)
    n /= np.linalg.norm(n)
    u = np.cross([0, 1, 0], n)
    if np.linalg.norm(u) < .001:
        u = np.cross([1, 0, 0], n)
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    circle = [cos(a * tau/sides)*u + sin(a * tau/sides)*v for a in range(sides)]
    vertices = [base + n*h + r*p for h, r in rings for p in circle]
    faces = []
    for row in range(len(rings)-1):
        for i in range(sides):
            a = row*sides+i
            b = row*sides+(i+1)%sides
            faces.extend(((a, b, b+sides), (a, b+sides, a+sides)))
    last = (len(rings)-1)*sides
    faces.extend((0, j+1, j) for j in range(1, sides-1))
    faces.extend((last, last+j, last+j+1) for j in range(1, sides-1))
    mesh(part, color, vertices, faces)


def rod(part, color, a, b, radius, sides=6):
    d = np.subtract(b, a)
    length = np.linalg.norm(d)
    if length > .001:
        profile(part, color, a, d, [(0, radius), (length, radius)], sides)


def prism(part, color, a, b, half_width, depth):
    x, y, z = a
    X, Y, Z = b
    d = sqrt((X-x)**2+(Y-y)**2)
    px, py = -(Y-y)*half_width/d, (X-x)*half_width/d
    v = [(x-px, y-py, z), (X-px, Y-py, Z),
         (X+px, Y+py, Z), (x+px, y+py, z)]
    quad(part, color, *v)
    if depth:
        q = [(xx, yy, zz-depth) for xx, yy, zz in v]
        quad(part, color, *reversed(q))
        for i in range(4):
            j = (i+1)%4
            quad(part, color, q[i], q[j], v[j], v[i])


def balustrade(a, b, stone=True):
    part = 'marble balustrades' if stone else 'bronze railings'
    color = CREAM if stone else BRONZE
    x, y, z = a
    X, Y, Z = b
    count = ceil(sqrt((X-x)**2+(Y-y)**2)/(.42 if stone else .8))
    if stone:
        prism(part, SHADE, (x,y,z+.15), (X,Y,Z+.15), .17, .15)
        prism(part, color, (x,y,z+.98), (X,Y,Z+.98), .18, .12)
        prism(part, MARBLE, (x,y,z+1.025), (X,Y,Z+1.025), .19, .045)
    else:
        rod(part, GILT, (x,y,z+.98), (X,Y,Z+.98), .045, 8)
    for i in range(count+1):
        f = i/count
        base = (x+f*(X-x), y+f*(Y-y), z+f*(Z-z))
        rings = [(.14,.115),(.19,.11),(.25,.077),(.36,.103),(.46,.106),
                 (.58,.069),(.73,.055),(.82,.09),(.87,.11)] if stone else [(0,.033),(.98,.029)]
        profile(part, color, base, (0,0,1), rings, 8)


def arch_shape(c, half, bottom, spring, rise, steps=32):
    return Polygon([(c-half,bottom),(c+half,bottom)]+[
        (c+half*cos(pi*i/steps), spring+rise*sin(pi*i/steps))
        for i in range(steps+1)])


def wall(label, axis, position, inward, outline, openings, color=STONE):
    def xyz(u, z, depth=0):
        p = position + inward*depth
        return (u,p,z) if axis == 'y' else (p,u,z)
    reverse = inward > 0 if axis == 'y' else inward < 0
    plane(label, color, outline.difference(unary_union([o[0] for o in openings])),
          xyz, reverse)
    for aperture, trim, backing, depth in openings:
        if trim:
            plane(label+' mouldings', CREAM, aperture.buffer(trim, join_style=2).difference(aperture),
                  lambda u,z: xyz(u,z,.07), reverse)
        boundary = list(aperture.exterior.coords)
        for i in range(len(boundary)-1):
            a,b = boundary[i:i+2]
            points = [xyz(*a),xyz(*b),xyz(*b,-depth),xyz(*a,-depth)]
            quad(label+' reveals', SHADE, *(reversed(points) if reverse else points))
        if backing:
            plane(label+' infill', backing, aperture, lambda u,z: xyz(u,z,-depth), reverse)
    return xyz


def window_grid(xyz, opening, center, bottom, spring, half, rise, depth, number):
    for i in range(1, number):
        u = center-half+2*half*i/number
        top = spring+rise*sqrt(max(0,1-((u-center)/half)**2))
        rod('bronze window mullions', BRONZE, xyz(u,bottom,depth), xyz(u,top,depth),
            .067 if i % 3 else .105, 4)
    for z in np.arange(bottom+1.1, spring+rise-.15, 1.36):
        hw = half*sqrt(max(0,1-(max(0,z-spring)/rise)**2))
        rod('bronze window transoms', BRONZE, xyz(center-hw,z,depth), xyz(center+hw,z,depth), .045, 4)
    if rise > 2:
        for i in range(9):
            a,b = pi*(i+.08)/9, pi*(i+.92)/9
            def stone(t, margin):
                return xyz(center+(half+margin)*cos(t),spring+(rise+margin)*sin(t),.127)
            quad('arched window voussoirs', STONE if i%2 else MARBLE,
                 stone(a,.12),stone(b,.12),stone(b,.29),stone(a,.29))


def pier(x, y, bottom, top, w=.72, d=.78):
    for z0,z1,extra,color in [(bottom,bottom+.23,.18,SHADE),(bottom+.23,bottom+.42,.13,CREAM),
                               (bottom+.42,bottom+.64,.06,MARBLE),(bottom+.64,top-.57,0,STONE),
                               (top-.57,top-.40,.08,SHADE),(top-.40,top-.18,.16,CREAM),
                               (top-.18,top,.22,MARBLE)]:
        box('pilasters and piers', color,x-w/2-extra,x+w/2+extra,y-d/2-extra,y+d/2+extra,z0,z1)
    for t in [-.27,-.135,0,.135,.27]:
        box('pier fluting', MARBLE, x+w*t-.025,x+w*t+.025,y-d/2-.025,y+d/2+.025,bottom+.8,top-.72)


def clock(x, y, z):
    part = 'four-faced opal clock'
    profile(part, GILT,(x,y,z-.75),(0,0,1),[(0,.25),(.1,.24),(.22,.12),(.35,.13),
                                           (.4,.27),(.55,.39),(.75,.44),(.98,.39),(1.13,.23),
                                           (1.19,.14),(1.28,.10),(1.35,.15),(1.49,.11),(1.57,.022)],36)
    for angle in [0,pi/2,pi,3*pi/2]:
        n = np.array([cos(angle),sin(angle),0])
        transverse = np.array([-sin(angle),cos(angle),0])
        c = np.array([x,y,z]) + .34*n

        def at(u, v, d):
            return c+u*transverse+np.array([0,0,v])+d*n
        profile(part,GILT,c,n,[(0,.355),(.1,.347),(.14,.32)],40)
        profile('opal faces',IVORY,at(0,0,.141),n,[(0,.304),(.013,.299)],40)
        for minute in range(60):
            a = minute*tau/60
            outside = .278
            inside = .230 if minute%5==0 else .263
            rod('clock dial indices',DARK,at(inside*sin(a),inside*cos(a),.157),
                at(outside*sin(a),outside*cos(a),.157),.008 if minute%5==0 else .0035,5)
        for a,length,width in [(-pi/3,.147,.014),(pi/3,.223,.011)]:
            rod('clock hands',DARK,at(0,0,.172),at(length*sin(a),length*cos(a),.172),width,6)


def booth():
    part = 'circular information booth'
    for color,rings in [
        (SHADE,[(0,2.30),(.15,2.30),(.19,2.20)]),
        (MARBLE,[(.19,2.20),(.93,2.18),(1.05,2.27)]),
        (CREAM,[(1.05,2.35),(1.15,2.38),(1.20,2.29)]),
        (BRONZE,[(1.2,1.66),(2.58,1.64),(2.69,1.8),(2.79,1.80)]),
        (GILT,[(2.79,1.82),(2.85,1.82),(2.99,1.56),(3.12,1.14),(3.23,.30)]),
    ]:
        profile(part,color,(0,0,0),(0,0,1),rings,64)
    for i in range(12):
        a = tau*i/12
        d = tau*.39/12
        def pos(radius, angle, z):
            return (radius*cos(angle),radius*sin(angle),z)
        quad('information booth glazing',GLASS,pos(1.68,a-d,1.26),pos(1.68,a+d,1.26),
             pos(1.67,a+d,2.49),pos(1.67,a-d,2.49))
        for h in [1.27,2.48,2.58,2.77]:
            rod(part,GILT,pos(1.70,a-d,h),pos(1.70,a+d,h),.034)
        for t in [-d,d]:
            rod(part,GILT,pos(1.69,a+t,1.20),pos(1.69,a+t,2.64),.062)
        rod('counter panel divisions',SHADE,pos(2.203,a,.23),pos(2.205,a,.97),.029)
    clock(0,0,3.97)


def flight(label, x0, x1, y0, y1, z0, z1, side_rails=True):
    steps = ceil(abs(z1-z0)/.165)
    for i in range(steps):
        a,b = x0+(x1-x0)*i/steps,x0+(x1-x0)*(i+1)/steps
        z = z0+(z1-z0)*(i+1)/steps
        box(label,MARBLE,a,b,y0,y1,z-.31,z)
        edge = a if z1>z0 else b
        box(label+' nosings',CREAM,edge-.025,edge+.025,y0,y1,z-.046,z+.003)
    if side_rails:
        for y in [y0,y1]:
            balustrade((x0,y,z0),(x1,y,z1))


def end_stairs():
    for sign, label in [(-1,'Vanderbilt west staircase'),(1,'East staircase')]:
        for y0,y1 in [(-7,-3.15),(3.15,7)]:
            flight(label,sign*22.0,sign*28.6,y0,y1,0,2.78)
        for y0,y1 in [(-7,-2.55),(2.55,7)]:
            box(label,MARBLE,sign*28.6,sign*30.5,y0,y1,2.48,2.78)
        box(label,MARBLE,sign*29.6,sign*30.5,-2.55,2.55,2.48,2.78)
        flight(label,sign*30.5,sign*34.1,-7,7,2.78,BALCONY)
        for y0,y1 in [(-18.3,-2.55),(2.55,18.3)]:
            box('end balcony decks',MARBLE,sign*34.1,sign*42,y0,y1,3.72,BALCONY)
        box('end balcony decks',MARBLE,sign*34.1,sign*42,-2.55,2.55,3.72,BALCONY)
        for a,b in [(-18.2,-7),(7,18.2)]:
            balustrade((sign*34.1,a,BALCONY),(sign*34.1,b,BALCONY))
        flight('dining stair flights',sign*22,sign*32.0,-2.13,2.13,0,DINING+1.25,False)
        box('dining landing',MARBLE,sign*32,sign*34,-2.13,2.13,DINING+.97,DINING+1.25)
        flight('dining stair flights',sign*34,sign*37,-2.13,2.13,DINING+1.25,DINING,False)
        for y in [-2.1,2.1]:
            balustrade((sign*22,y,0),(sign*32.,y,DINING+1.25),False)
            balustrade((sign*32,y,DINING+1.25),(sign*34,y,DINING+1.25),False)
            balustrade((sign*34,y,DINING+1.25),(sign*37,y,DINING),False)
        for y in [-2.23,2.23]:
            balustrade((sign*22,y,0),(sign*33.7,y,0),False)


def lantern(x, y, ceiling, length=3.3, size=.72):
    top = ceiling-length
    if size < .50:
        rod('bowl lamp suspension',BRONZE,(x,y,ceiling),(x,y,top),.025,5)
        profile('leafy inverted dining lamp bowls',GILT,(x,y,top),(0,0,1),
                [(-.29,.066),(-.24,.126),(-.19,.22),(-.12,.265),(-.09,.285)],12)
        profile('dining lamp opal bowls',IVORY,(x,y,top),(0,0,1),
                [(-.085,.272),(-.052,.265),(.012,.195)],12)
        for j in range(6):
            a=j*tau/6
            def p(r,h,t):
                return (x+r*cos(a+t),y+r*sin(a+t),top+h)
            quad('leaf ornament on lamp bowls',BRONZE,p(.285,-.10,0),p(.226,-.182,.14),
                 p(.15,-.223,0),p(.226,-.182,-.14))
        return
    rod('chandelier suspension',BRONZE,(x,y,ceiling),(x,y,top),.043)
    profile('chandelier crowns',GILT,(x,y,top),(0,0,1),[(0,size*.53),(.12,size*.55),
                    (.18,size*.39),(.28,size*.13)],20)
    for i in range(12):
        a=i*tau/12
        rings = [(0,.52),(-.32,.84),(-.73,1),(-1.23,.88),(-1.66,.54),(-1.84,.22)]
        path = [(x+r*size*cos(a),y+r*size*sin(a),top+h*size) for h,r in rings]
        for p,q in zip(path,path[1:]):
            rod('elliptical bronze chandelier cages',GILT,p,q,.031)
        if i%2==0:
            profile('chandelier opal lamps',IVORY,(x+.49*size*cos(a),y+.49*size*sin(a),top-size),
                    (0,0,1),[(0,.05),(.06,.12),(.22,.115),(.32,.043)],12)
    for h,r in [(-.38,.88),(-.98,.98),(-1.63,.57)]:
        ring = [(x+size*r*cos(i*tau/24),y+size*r*sin(i*tau/24),top+h*size) for i in range(25)]
        for p,q in zip(ring,ring[1:]):
            rod('elliptical bronze chandelier cages',BRONZE,p,q,.028)


def ceiling_z(y):
    # Circular segment with 36.576 m chord and 11.0 m rise.
    radius = ((18.288)**2+11**2)/22
    return 38.10-radius+sqrt(max(0,radius**2-(y-.75)**2))


def vault_map(x, y, gap=0):
    return (x,y,ceiling_z(y)-gap)


def vault_ribbon(part, color, points, width):
    for (x,y),(X,Y) in zip(points,points[1:]):
        length = sqrt((X-x)**2+(Y-y)**2)
        if length<.001:
            continue
        p,q = -(Y-y)*width/length,(X-x)*width/length
        quad(part,color,vault_map(x+p,y+q,.085),vault_map(X+p,Y+q,.085),
             vault_map(X-p,Y-q,.085),vault_map(x-p,y-q,.085))


def ceiling():
    ymin,ymax = .75-18.288,.75+18.288
    ys = np.linspace(ymin,ymax,129)
    ends = [-41.91,-37.4,-36.35,36.35,37.4,41.91]
    for j,(x,X) in enumerate(zip(ends,ends[1:])):
        color = [MARBLE,GILT,BLUE,GILT,MARBLE][j]
        for y,Y in zip(ys,ys[1:]):
            quad('barrel vault and arch bands',color,vault_map(x,Y),vault_map(X,Y),
                 vault_map(X,y),vault_map(x,y))
    for y in [ymin+.18,ymin+.49,ymax-.18,ymax-.49]:
        vault_ribbon('gilt ceiling frame',GILT,[(-37.45,y),(37.45,y)],.055)
    for sign in [-1,1]:
        for y in np.arange(ymin+.52,ymax-.5,1.05):
            x = 39.6*sign
            for x0,x1 in [(x-1.16,x+1.16)]:
                arr=[(x0,y-.42),(x1,y-.42),(x1,y+.42),(x0,y+.42),(x0,y-.42)]
                vault_ribbon('arch coffer borders',CREAM,arr,.036)
            for j in range(8):
                a=j*tau/8
                px,py=x+.19*cos(a),y+.19*sin(a)
                quad('arch coffer rosettes',GILT,vault_map(x,y,.085),
                     vault_map(px+.052*sin(a),py-.052*cos(a),.085),
                     vault_map(x+.27*cos(a),y+.27*sin(a),.085),
                     vault_map(px-.052*sin(a),py+.052*cos(a),.085))
    rng = random.Random(1913)
    for i in range(2500):
        x,y = rng.uniform(-35.95,35.95),rng.uniform(-16.75,18.25)
        r = rng.uniform(.018,.058) if i>=59 else rng.uniform(.075,.16)
        color = IVORY if i<59 else ['#b6b078','#a6a172','#d6bd78'][i%3]
        points = [vault_map(x+r*cos(j*pi/4)*(1 if j%2==0 else .32),
                           y+r*sin(j*pi/4)*(1 if j%2==0 else .32),.078) for j in range(8)]
        mesh('celestial stars',color,[vault_map(x,y,.079),*points],
             [(0,1+(j+1)%8,1+j) for j in range(8)])
    for sign in [-1,1]:
        for offset in [-.18,0,.18]:
            track=[(x,sign*4.6*sin(x/33)+.58+offset) for x in np.linspace(-36,36,145)]
            vault_ribbon('equator and ecliptic',GILT if offset==0 else '#d4b66e',track,.029 if offset else .060)
    figures = [
        ('Aquarius',-30,-5,5,[[(0,1),(-.28,.62),(-.8,.5),(-.96,.22),(-.57,.07),(-.2,.29),(.08,-.25),(.54,-.76),(.96,-.82)],
                                 [(-.28,.62),(.32,.43),(.58,.7),(.79,.64),(.85,.24),(.57,.17),(.32,.43)],
                                 [(.85,.24),(1.16,-.02),(1.13,-.4),(.93,-.64)]]),
        ('Pegasus',-26,10,5,[[(-1,-.75),(-.59,-.33),(-.54,.12),(-.83,.44),(-.49,.92),(-.17,1),(.07,.61),(.46,.43),(.86,.34),(1,.13),(.82,-.12),(.21,-.24),(-.45,-.41)],
                               [(-.21,.32),(.03,.72),(.63,1),(.34,.63),(.94,.8),(.69,.47),(.38,.26)],
                               [(.21,-.24),(.67,-.59),(.45,-.81),(.25,-.65),(-.04,-.37)]]),
        ('Pisces',-20,1,4,[[(-1,.27),(-.63,.59),(-.14,.31),(-.33,.19),(-.15,-.03),(-.66,-.06),(-1,.27),(-.07,-.4),(.53,-.79),(.96,-.2)],
                            [(.96,-.2),(.64,.16),(.59,.56),(.79,.91),(.93,.75),(1.13,.91),(1.09,.53),(.96,-.2)]]),
        ('Aries',-10,1.2,4,[[(-1,-.05),(-.68,.31),(-.39,.63),(.3,.57),(.64,.28),(.92,.19),(.96,-.1),(.62,-.27),(.41,-.09),(.38,-.77),(.12,-.81),(.05,-.13),(-.5,-.23),(-.74,-.79),(-.93,-.76),(-.79,-.28),(-1,-.05)],
                             [(.78,.22),(.81,.63),(.54,.84),(.43,.62),(.57,.46),(.69,.56)]]),
        ('Triangulum',-9,9.2,2,[[(-.9,-.55),(.99,-.28),(.12,.76),(-.9,-.55)]]),
        ('Musca',-4,10.8,1.7,[[(-.6,.64),(.05,.26),(.56,.74),(.68,.25),(.22,-.13),(.13,-.7),(-.12,-.64),(-.2,-.11),(-.63,.25),(-.6,.64)]]),
        ('Taurus',1.1,-1.6,4.7,[[(-1,.93),(-.63,.71),(-.44,.38),(-.12,.32),(.18,.65),(.42,.94),(.36,.48),(.01,.12),(-.32,-.35),(-.61,-.47),(-.8,-.32),(-.66,-.13),(-.61,.24),(-1,.93)],
                               [(.01,.12),(.63,.34),(.92,.18),(.65,-.16),(.21,-.2),(.54,-.6),(.4,-.82),(.1,-.65),(-.18,-.26)]]),
        ('Orion',12,-6,4.5,[[(-.14,.87),(.07,1),(.26,.84),(.12,.65),(.35,.54),(.74,.74),(.83,1.06),(.97,1.18),(.98,.69),(.49,.19),(.39,-.21),(.57,-.93),(.26,-.91),(.04,-.39),(-.27,-.59),(-.56,-.88),(-.79,-.83),(-.51,-.47),(-.34,-.07),(-.32,.3),(-.65,.14),(-.84,.49),(-.74,.73),(-.51,.55),(-.24,.64),(-.14,.87)],
                             [(-.33,-.05),(.38,-.17)],[(-.99,.23),(-1.2,.58),(-1.19,.87),(-.96,1.06)]]),
        ('Gemini',20.5,4,4,[[(-.6,.71),(-.47,.94),(-.25,.9),(-.18,.72),(-.37,.61),(-.3,.35),(.22,.29),(.41,.57),(.25,.75),(.41,.96),(.63,.86),(.63,.66),(.48,.58),(.75,.4),(.86,-.15),(.63,-.04),(.61,-.69),(.43,-.94),(.24,-.76),(.31,-.18),(-.24,-.1),(-.27,-.72),(-.45,-.96),(-.61,-.79),(-.6,-.17),(-.92,-.25),(-.82,.29),(-.6,.55),(-.6,.71)]]),
        ('Cancer',31,5,4,[[(-.75,.16),(-.98,.49),(-.92,.82),(-.69,.59),(-.54,.87),(-.42,.63),(-.47,.28),(-.17,.4),(.19,.39),(.49,.27),(.45,.61),(.62,.88),(.72,.6),(.91,.8),(.99,.49),(.77,.13),(.64,-.17),(.29,-.35),(-.24,-.35),(-.6,-.18),(-.75,.16)],
                             [(-.6,-.06),(-1,-.18),(-.91,-.58)],[(-.31,-.28),(-.68,-.43),(-.61,-.81)],[(.53,-.13),(.93,-.25),(.79,-.63)],[(.29,-.29),(.66,-.52),(.52,-.88)]])]
    for label,cx,cy,size,paths in figures:
        for path in paths:
            points = [(cx+size*x,cy+size*y) for x,y in path]
            sampled=[]
            for a,b in zip(points,points[1:]):
                sampled.extend((a[0]+(b[0]-a[0])*i/6,a[1]+(b[1]-a[1])*i/6) for i in range(6))
            sampled.append(points[-1])
            vault_ribbon('celestial figure · '+label,'#d7bd82',sampled,.037)


def concourse():
    openings = unary_union([rectangle(22,-2.3,38,2.3),rectangle(-38,-2.3,-22,2.3)])
    footprint=rectangle(-41.91,-18.29,41.91,19.09)
    floor=footprint.difference(openings)
    plane('Tennessee marble paving',FLOOR,floor,lambda x,y:(x,y,0))
    plane('Main Concourse floor soffit',STONE,floor,lambda x,y:(x,y,-.31),True)
    palette=['#bfaa90','#c3ae94','#c6b298','#c0aa91','#c5b198','#c0ab92']
    rng=random.Random(124)
    for x in np.arange(-41.9,41.9,2.03):
        for y in np.arange(-18.25,19,1.55):
            tile=rectangle(x+.017,y+.017,x+1.995,y+1.515).intersection(floor)
            plane('Tennessee marble paving panels',rng.choice(palette),tile,lambda u,v:(u,v,.007))
    end_stairs()
    booth()
    ceiling()
    for sign in [-1,1]:
        windows=[]
        for center in [-11.20,.75,12.7]:
            half=4.35 if center==.75 else 4.06
            spring=22.7 if center==.75 else 22.1
            rise=half*1.13
            windows.append((arch_shape(center,half,8.12,spring,rise),.41,GLASS,.48))
        for center in [-11.65,.75,13.15]:
            windows.append((arch_shape(center,2.25,BALCONY,6.55,.72),.26,'#888274',.57))
        for center in [-13.75,13.75]:
            windows.append((arch_shape(center,3.45,0,3.18,1.0),.28,None,1.05))
        outline=Polygon([(-18.30,0),(19.1,0)]+[(y,ceiling_z(y)) for y in np.linspace(19.1,-18.3,76)])
        xyz=wall('triumphal end walls', 'x',sign*41.91,-sign,outline,windows)
        for center in [-11.20,.75,12.7]:
            half=4.35 if center==.75 else 4.06
            spring=22.7 if center==.75 else 22.1
            window_grid(xyz,None,center,8.12,spring,half,half*1.13,-.34,11)
            box('end window sills',CREAM,sign*41.4,sign*42.15,center-half-.44,center+half+.44,7.86,8.09)
        for y in [-16.94,-5.34,6.64,18.12]:
            pier(sign*41.39,y,7.85,25.4,1.12,.86)
        for z in [7.73,8.0,26.17]:
            box('end wall entablatures',CREAM,sign*41.32,sign*41.91,-17.9,18.8,z,z+.20)

    bays=[-28,-14,0,14,28]
    for side in [-1,1]:
        y=side*18.288+.75
        aps=[]
        for x in bays:
            aps.append((arch_shape(x,4.4,23.95,24.40,3.02),.31,'#9daaa2',.80))
            if side>0:
                for dx in [-3.0,3.0]:
                    aps.append((arch_shape(x+dx,2.58,0,2.7,.67),.18,None,.71))
            if side<0 and x!=0:
                aps.append((arch_shape(x,4.7,8.2,18.13,.10),.34,'#b9baa5',.76))
            if side>0:
                aps.append((arch_shape(x,4.7,9.25,18.13,.10),.34,'#b9baa5',.76))
        if side<0:
            aps.append((arch_shape(0,5.2,0,5.8,1.1),.35,None,.65))
            for x in [-30.48,30.48]:
                aps.append((arch_shape(x,1.52,0,3.1,.5),.18,None,.62))
        xyz=wall('five-bay gallery walls','y',y,-side,rectangle(-41.92,0,41.92,27.11),aps)
        for x in bays:
            window_grid(xyz,None,x,23.95,24.4,4.4,3.02,-.62,11)
            for dx in [-1,1]:
                cx=x+dx*5.39
                for leaf in range(7):
                    angle=leaf*pi/6
                    px,pz=cx+.68*cos(angle),24.39+.77*sin(angle)
                    quad('foliate lunette plaster ornaments',CREAM,xyz(cx,24.32,.13),
                         xyz(px-.11*sin(angle),pz+.11*cos(angle),.16),
                         xyz(cx+.88*cos(angle),24.39+sin(angle),.16),
                         xyz(px+.11*sin(angle),pz-.11*cos(angle),.16))
            if side>0 or x!=0:
                window_grid(xyz,None,x,9.25 if side>0 else 8.2,18.13,4.7,.10,-.63,10)
            lantern(x,y-side*2.7,20.9,4.25,1.01)
            for dx in np.arange(-3.7,4.1,.59):
                box('dentils and cornices',CREAM,x+dx,x+dx+.26,y-.35,y+.35,21.83,22.19)
        for x in [-35,-21,-7,7,21,35]:
            pier(x,y-side*.47,0,22.42,1.62,1.13)
        for z,w,h,color in [(21.32,.31,.2,SHADE),(21.55,.45,.26,MARBLE),(22.2,.55,.31,CREAM),
                            (22.52,.43,.26,STONE),(23.38,.38,.21,CREAM),(23.64,.37,.14,SHADE)]:
            box('dentils and cornices',color,-41.9,41.9,y-w,y+w,z,z+h)

    # North balcony spans across the platform entrance arcade.
    box('north gallery deck',MARBLE,-33.95,33.95,16.1,19.06,4.01,BALCONY)
    for a,b in [(-33.9,-6.2),(-6.2,6.2),(6.2,33.9)]:
        balustrade((a,16.14,BALCONY),(b,16.14,BALCONY))
    for x in [-24,-20,-16,-12,12,16,20,24]:
        box('south ticket window bases',MARBLE,x-1.31,x+1.31,-17.6,-16.82,0,2.6)
        box('south ticket window bronze glazing',BRONZE,x-1.03,x+1.03,-16.82,-16.76,1.10,2.34)
        box('south ticket window opal bands',IVORY,x-.80,x+.80,-16.76,-16.72,1.97,2.24)
        for j in range(-3,4):
            box('south ticket grille bars',GILT,x+j*.245-.018,x+j*.245+.018,-16.72,-16.69,1.15,1.96)
        box('south ticket counters',CREAM,x-1.16,x+1.16,-16.95,-16.53,.99,1.13)


def corridor(label,x,y0,y1,half,z0,z1,height,ceiling=True):
    prism(label+' paving',MARBLE,(x,y0,z0),(x,y1,z1),half,.21)
    for sign in [-1,1]:
        xx=x+sign*half
        pts=[(xx,y0,z0),(xx,y1,z1),(xx,y1,z1+height),(xx,y0,z0+height)]
        quad(label+' sidewall',STONE,*(pts if sign>0 else reversed(pts)))
        xx-=sign*.018
        pts=[(xx,y0,z0+.08),(xx,y1,z1+.08),(xx,y1,z1+.93),(xx,y0,z0+.93)]
        quad(label+' marble dado',SHADE,*(pts if sign>0 else reversed(pts)))
    if ceiling:
        quad(label+' ceiling',CREAM,(x-half,y1,z1+height),(x+half,y1,z1+height),
             (x+half,y0,z0+height),(x-half,y0,z0+height))


def lift(x,y,levels):
    for z in levels:
        box('public elevator surrounds',SHADE,x-1.48,x+1.48,y,y+.35,z,z+2.96)
        box('public elevator door lintel',GILT,x-1.12,x+1.12,y-.045,y,z+2.38,z+2.57)
        for d in [-1,1]:
            box('public elevator door leaves',BRONZE,x+d*.015,x+d*1.09,y-.05,y,z+.04,z+2.34)
        box('elevator call station',GILT,x+1.18,x+1.33,y-.06,y,z+.87,z+1.15)


def south_rooms():
    corridor('central ticket ramp',0,-28.8,-18.25,5.2,1.10,0,6.85)
    box('Vanderbilt Hall stone floor',FLOOR,-27.2,27.2,-48.1,-28.78,.85,1.10)
    for x in np.arange(-27,27,2.25):
        box('Vanderbilt Hall paving joints',SHADE,x,x+.028,-47.99,-28.85,1.10,1.111)
    for y in np.arange(-47.8,-29,2.25):
        box('Vanderbilt Hall paving joints',SHADE,-26.99,26.99,y,y+.026,1.10,1.111)
    for y,opening in [(-48.1,4.2),(-28.8,5.25)]:
        wall('Vanderbilt Hall long walls','y',y,1 if y< -40 else -1,
             rectangle(-27.2,1.1,27.2,14.4),
             [(arch_shape(0,opening,1.1,6.3,1.1),.29,None,.65)]+[
              (arch_shape(x,3.3,8.15,11.92,.73),.26,'#a8aea0',.48) for x in [-20,-10,10,20]])
        for x in [-25,-15,-5,5,15,25]:
            pier(x,y+(.36 if y<-40 else -.36),1.10,12.77,1.09,.80)
    for x in [-27.2,27.2]:
        wall('Vanderbilt Hall end walls','x',x,-1 if x>0 else 1,rectangle(-48.1,1.1,-28.8,14.4),
             [(arch_shape(-38.4,2.8,1.1,4.33,.79),.29,BRONZE,.59)])
    quad('Vanderbilt Hall bronze-toned ceiling',BRONZE,(-27.2,-28.8,14.4),(27.2,-28.8,14.4),
         (27.2,-48.1,14.4),(-27.2,-48.1,14.4))
    for x in [-21.5,-10.75,0,10.75,21.5]:
        for inset in [0,.40,.74,1.1]:
            a,b=x-5+inset,x+5-inset
            u,v=-47.6+inset,-29.3-inset
            z=14.4-inset*.55
            for y in [u,v]:
                box('Vanderbilt Hall ceiling coffers',GILT,a,b,y-.11,y+.11,z-.18,z)
            for xx in [a,b]:
                box('Vanderbilt Hall ceiling coffers',GILT,xx-.11,xx+.11,u,v,z-.18,z)
        lantern(x,-38.4,14.4,3.4,1.27)
    corridor('42nd Street central entrance',0,-62.6,-48.1,4.14,1.15,1.10,5.9)
    for y in [-61.3,-56.1,-51.1]:
        box('entrance cross beams',CREAM,-4.17,4.17,y-.18,y+.18,6.48,7.07)
        lantern(0,y,6.50,.65,.42)


def shallow_vault(part,x,y,rx,ry,z,rise,color):
    # Four intersecting half-barrels form a groin vault over a square or rectangle.
    m=28
    def at(i,j):
        u,v=(i-m/2)/(m/2),(j-m/2)/(m/2)
        return (x+rx*u,y+ry*v,z+rise*sqrt(max(0,1-min(u*u,v*v))))
    vertices=[at(i,j) for i in range(m+1) for j in range(m+1)]
    faces=[]
    for i in range(m):
        for j in range(m):
            a=i*(m+1)+j
            b=a+m+1
            faces.extend([(a,a+1,b+1),(a,b+1,b)])
    mesh(part,color,vertices,faces)
    for t in np.linspace(-1,1,41)[:-1]:
        T=t+.05
        for side in [-1,1]:
            def p(f):
                return (x+rx*f,y+side*ry*f,z+rise*sqrt(max(0,1-f*f))-.032)
            rod('Guastavino diagonal tile joints','#b68863',p(t),p(T),.018,5)
    for j in range(-11,12):
        f=j/12
        h=z+rise*sqrt(1-f*f)-.038
        for bound in [-1,1]:
            if abs(f)>.93:
                continue
            rod('Guastavino tile courses','#bd8c65',(x+rx*f,y+bound*ry*abs(f),h),
                (x+rx*f,y+bound*ry,h),.014,4)
            rod('Guastavino tile courses','#bd8c65',(x+bound*rx*abs(f),y+ry*f,h),
                (x+bound*rx,y+ry*f,h),.014,4)


def dining():
    z=DINING
    base=rectangle(-47,-15.2,47,19.3)
    plane('terrazzo floor','#b09e8b',base,lambda x,y:(x,y,z))
    for x in [-10.9,10.9]:
        for radius,width,color in [(6.86,.20,'#7c594c'),(6.45,.065,'#e1c6a2'),(2.9,.11,'#916851')]:
            vertices=[]
            for i in range(96):
                a=i*tau/96
                vertices.extend([(x+r*cos(a),r*sin(a),z+.011) for r in [radius-width,radius]])
            mesh('45-foot terrazzo medallions',color,vertices,
                 [(2*i,2*i+1,(2*i+3)%192) for i in range(96)]+
                 [(2*i,(2*i+3)%192,(2*i+2)%192) for i in range(96)])
        for i in range(32):
            a=i*tau/32
            pts=[(r,a+t) for r,t in [(3.12,0),(4.88,-.076),(6.12,0),(4.88,.076)]]
            quad('terrazzo compass inlays','#967366' if i%2 else '#d5b68e',
                 *[(x+r*cos(t),r*sin(t),z+.013) for r,t in pts])
    profile('octagonal lower information booth',MARBLE,(0,0,z),(0,0,1),
            [(0,1.53),(.26,1.56),(.98,1.48),(1.06,1.62),(1.18,1.58)],8)
    profile('octagonal booth bronze and glass',BRONZE,(0,0,z),(0,0,1),[(1.18,1.21),(2.43,1.21)],8)
    profile('octagonal booth red marble frieze','#81554d',(0,0,z),(0,0,1),
            [(2.42,1.32),(2.77,1.32),(2.84,1.41),(2.92,1.41)],8)
    for i in range(8):
        a=(i+.5)*tau/8
        px,py=cos(a),sin(a)
        center=np.array([1.237*px,1.237*py,z+2.6])
        profile('lower booth clocks',GILT,center,(px,py,0),[(0,.128),(.03,.129)],16)
        profile('lower booth clocks',IVORY,center,(px,py,0),[(.031,.105),(.036,.105)],16)
    partition=unary_union([rectangle(-41,-2.6,-21.8,2.6),rectangle(21.8,-2.6,41,2.6),
                             rectangle(-29,-16,-6,-12),rectangle(6,-16,29,-12)])
    plane('beamed dining ceiling',CREAM,base.difference(partition),
          lambda x,y:(x,y,z+4.63),True)
    for x in np.arange(-44,46,5.5):
        for a,b in [(-15.2,-3),(3,19.3)]:
            box('dining ceiling beams',MARBLE,x-.17,x+.17,a,b,z+4.26,z+4.63)
        for y in [-11,-5.6,5.6,12.3,17]:
            if int(round((x+44)/5.5))%2==0:
                pier(x,y,z,z+4.42,.57,.57)
            lantern(x,y+.9,z+4.59,.52,.38)
    for a,b in [(-47,-4.6),(4.6,47)]:
        box('dining south wall',STONE,a,b,-15.48,-15.2,z,z+4.63)
        for h in [.87,3.12,3.24]:
            box('dining gallery marble bands',CREAM,a,b,-15.2,-15.12,z+h,z+h+.08)
    for x in [-47,47]:
        box('dining end walls',STONE,x-.22,x+.22,-15.2,19.3,z,z+4.63)
    wall('lower track entrance arcade','y',19.3,-1,rectangle(-47,z,47,z+4.65),
         [(arch_shape(x,2.05,z,z+2.12,.91),.19,None,.75) for x in range(-42,43,7)])
    for x in range(-42,43,7):
        box('lower platform threshold',FLOOR,x-2.06,x+2.06,19.3,21.3,z-.15,z)
    for x in [-35,-25,25,35]:
        box('public dining counters',MARBLE,x-2.8,x+2.8,-13.0,-11.77,z,z+1.09)
        box('public dining counter tops',CREAM,x-2.91,x+2.91,-13.1,-11.68,z+1.09,z+1.16)
    corridor('Oyster Bar approach ramp',0,-21.45,-15.2,4.6,z+.63,z,4.30)
    for x in [-4.6,4.6]:
        pier(x,-21.45,z+.63,z+3.30,.59,.62)
        pier(x,-30.55,z+.63,z+3.30,.59,.62)
    for a,b in [(-29.5,-4.61),(4.61,29.5)]:
        box('Whispering Gallery overhead transition',STONE,a,b,-23.04,-14.95,-.39,-.31)
    for y in [-29.65,-22.34]:
        lantern(0,y,z+4.59,.45,.42)
    corridor('Whispering Gallery',0,-30.55,-21.45,4.6,z+.63,z+.63,4.36,False)
    shallow_vault('Whispering Gallery Guastavino vault',0,-26,4.6,4.55,z+3.28,1.53,'#d6a379')
    for sign in [-1,1]:
        # Public parallel ramps from the upper cross passage descend to the gallery.
        a=(sign*29,-26,z+4.75)
        b=(sign*4.6,-26,z+.63)
        prism('Oyster Bar cross ramps',a=a,b=b,color='#b58365',half_width=3.0,depth=.22)
        for side in [-1,1]:
            y=-26+side*2.89
            balustrade((a[0],y,a[2]),(b[0],y,b[2]),False)
        for x in [sign*8,sign*15,sign*22]:
            zz=z+.63+(abs(x)-4.6)*4.12/24.4
            shallow_vault('ramp tile vaults',x,-26,3.5,3,zz+3.04,.78,'#d2a380')
    wall('Oyster Bar public entrance','y',-30.55,1,rectangle(-4.6,z+.63,4.6,z+4.65),
         [(arch_shape(0,2.22,z+.63,z+2.67,.75),.21,None,.65)])
    for y in [-33.65,-39.85]:
        for x in [-6.2,0,6.2]:
            shallow_vault('Oyster Bar entry dining vaults',x,y,3.1,3.1,z+3.21,1.45,'#d3a078')
            for xx in [x-3.10]:
                pier(xx,y-3.10,z+.63,z+3.38,.52,.52)
    box('Oyster Bar entry quarry tile floor','#9e6b51',-9.3,9.3,-42.95,-30.55,z+.44,z+.63)
    for x in [-23,23]:
        lift(x,18.9,[z,0])
    lift(-22,-28.95,[-.35])


def public_thresholds():
    for x in [-31,-25,-17,-11,-3,3,11,17,25,31]:
        box('upper platform thresholds',MARBLE,x-2.58,x+2.58,19.03,22.3,-.23,0)
    for sign in [-1,1]:
        for y in [-13.75,13.75]:
            box('end hall thresholds',MARBLE,sign*41.9,sign*44.35,y-3.42,y+3.42,-.26,0)
        box('upper Oyster Bar ramp landing',MARBLE,sign*28.9,sign*32.0,-29,-23,-.63,-.35)
        corridor('east and west ramp approaches',sign*30.48,-23,-17.42,1.52,-.35,0,4.08)

    # Short representation of public approach at the north balcony connection.
    for x in [-1.65,1.65]:
        prism('north balcony escalator incline','#777572',(x,19.05,BALCONY),(x,23.4,6.13),.78,.24)
        for dx in [-.79,.79]:
            rod('north balcony escalator rail',BRONZE,(x+dx,19.05,5.15),(x+dx,23.4,7.03),.054)


def registration():
    with sqlite3.connect(f'file:{OUT.parent / "Manhattan.sqlite"}?mode=ro',uri=True) as database:
        row=database.execute('SELECT name,layer,packet FROM geometry WHERE key=?',(SHELL,)).fetchone()
    name,layer,packet=row
    packet_layer,key,_,_,vertices,_=orjson.loads(packet)
    assert (key,packet_layer)==(SHELL,layer)
    v=np.asarray(vertices)
    shell=np.asarray(MultiPoint(v[:,:2]).convex_hull.minimum_rotated_rectangle.exterior.coords)[:4]
    south=sorted(shell,key=lambda p: p @ np.array([.48,.88]))[:2]
    southwest,southeast=sorted(south,key=lambda p:p[0])
    east=(southeast-southwest)/np.linalg.norm(southeast-southwest)
    north=np.array([-east[1],east[0]])
    origin=(southwest+southeast)/2+63.0*north
    relief.grid[:]=np.load(ROOT/'grade.npy')
    threshold=(southwest+southeast)/2+.4*north
    grade,=relief.elev(threshold[None,:])
    floor=round(float(grade)-1.15,3)
    return name,origin,np.stack([east,north]),floor,threshold,float(grade)


def write_meshes(origin,basis,floor):
    destination=OUT/'gct.jsonl'
    records=triangles=vertices=0
    with destination.with_suffix('.tmp').open('wb') as out:
        for (name,color),(points,faces) in groups.items():
            v=np.asarray(points,dtype=float)
            v[:,:2]=v[:,:2]@basis+origin
            v[:,2]+=floor
            v=v.round(4)
            t=np.asarray(faces,dtype=np.int32)
            a,b,c=v[t].transpose(1,0,2)
            t=t[np.sum(np.cross(b-a,c-a)**2,axis=1)>1e-14]
            for i in range(0,len(t),9000):
                chunk=t[i:i+9000]
                ids,local=np.unique(chunk,return_inverse=True)
                label=f'{name} · {i//9000+1}' if len(t)>9000 else name
                out.write(orjson.dumps([label,color,np.ascontiguousarray(v[ids]),
                                       np.ascontiguousarray(local.reshape(-1,3))],
                                       option=orjson.OPT_SERIALIZE_NUMPY)+b'\n')
                records+=1
                triangles+=len(chunk)
                vertices+=len(ids)
    assert triangles<=350000
    destination.with_suffix('.tmp').replace(destination)
    print(f'{records} records, {vertices:,} vertices, {triangles:,} triangles')


CAMERAS = {
    'West balcony, across the hall': ((-36,-11,5.9),(9,1,10)),
    'East staircase, across the hall': ((34.6,0,5.9),(-13,2,9)),
    'Main floor, clock and windows': ((-5,-6,1.65),(1,1,4.1)),
    'South entrance, hall and vault': ((0,-16,1.68),(3,5,18)),
    'Ceiling from the Main Concourse': ((-24,2,1.7),(14,1,35.5)),
    'Dining Concourse, lower booth': ((18,-4,-3.43),(0,0,-3.65)),
    'Whispering Gallery': ((-2.8,-29.1,-2.82),(2.5,-23.4,-1.0)),
}


def main():
    global zone
    name,origin,basis,floor,threshold,grade=registration()
    concourse()
    public_thresholds()
    zone='Vanderbilt Hall and 42nd Street'
    south_rooms()
    zone='Dining Concourse and Oyster Bar approach'
    dining()
    write_meshes(origin,basis,floor)
    print('shell',SHELL,name)
    print('origin',origin,'floor',floor,'east/north',basis,'threshold',threshold,'grade',grade)
    print('east heading clockwise from UTM north',90-np.degrees(atan2(basis[0,1],basis[0,0])))
    def absolute(point):
        return tuple(map(float,np.round([*(np.asarray(point[:2])@basis+origin),point[2]+floor],3)))
    for label,(eye,target) in CAMERAS.items():
        print(label,absolute(eye),absolute(target))


if __name__=='__main__':
    main()
