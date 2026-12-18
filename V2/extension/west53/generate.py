"""Procedural 53 West 53 amenity interiors registered to the Manhattan V2 shell."""
from collections import defaultdict
from pathlib import Path
import math
import random
import sqlite3
import sys

import numpy as np
import orjson
from shapely import constrained_delaunay_triangles
from shapely.geometry import MultiPoint, box as rectangle

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT))
import towers

STONE = '#797976'
DARK = '#303435'
METAL = '#858b8b'
WHITE = '#dcd8cd'
LIGHT = '#fff0cd'
WOOD = '#bc966b'
OAK = '#805439'
BRONZE = '#6d5542'
BLACK = '#212526'
GREEN = '#183529'
RNG = random.Random(5353)
MESH = defaultdict(list)
VIEWS = []
LEVEL = 0.
ROOM = ''
NAME = '53 West 53rd Street'
FACES = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
         (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]


def mesh(name, color, vertices, faces):
    MESH[ROOM + ' / ' + name, color].append((vertices, faces, LEVEL))


def box(name, color, x, y, z, u, v, w):
    assert x < u and y < v and z < w, (name, x,y,z,u,v,w)
    mesh(name, color, [(a,b,h) for h in (z,w) for a,b in
                      [(x,y),(u,y),(u,v),(x,v)]], FACES)


def bar(name, color, start, end, width, facets=8):
    a, b = np.array(start), np.array(end)
    direction = b-a
    direction /= np.linalg.norm(direction)
    axis = [0.,0.,1.] if abs(direction[2]) < .9 else [1.,0.,0.]
    tangent = np.cross(direction, axis)
    tangent *= width / (2*np.linalg.norm(tangent))
    normal = np.cross(direction, tangent)
    ring = [math.cos(i*math.tau/facets)*tangent + math.sin(i*math.tau/facets)*normal
            for i in range(facets)]
    faces = []
    for i in range(facets):
        j = (i+1)%facets
        faces.extend([(i,j,j+facets),(i,j+facets,i+facets)])
    for i in range(1,facets-1):
        faces.extend([(0,i+1,i),(facets,facets+i,facets+i+1)])
    mesh(name,color,[p+t for p in (a,b) for t in ring], faces)


def tiles(name, shades, x,y,u,v, step, z=0., gap=.012):
    for i in range(math.ceil((u-x)/step)):
        for j in range(math.ceil((v-y)/step)):
            a,b = x+i*step,y+j*step
            c,d = min(a+step,u)-gap,min(b+step,v)-gap
            if c>a and d>b:
                box(name,RNG.choice(shades),a,b,z-.035,c,d,z)


def room(name, height, x,y,u,v, wall=STONE, floor=STONE, open_side='', door=None):
    box('Floor',floor,x,y,-.14,u,v,0.)
    box('Ceiling',DARK,x,y,height,u,v,height+.16)
    for side,a,b,edge in [('S',x,u,y),('N',x,u,v),('W',y,v,x),('E',y,v,u)]:
        if side in open_side:
            continue
        spans = [(a,b,0.)]
        if door and side == door[0]:
            f,g = door[1:]
            spans = [(a,f,0.),(f,g,2.25),(g,b,0.)]
        for f,g,z in spans:
            if side in 'SN':
                box('Wall lining',wall,f,edge-.09,z,g,edge+.09,height)
            else:
                box('Wall lining',wall,edge-.09,f,z,edge+.09,g,height)


def view(name, eye, target, fov):
    VIEWS.append((name,eye,target,fov,LEVEL))


def planter_wall(x, inward, y0,y1,height):
    a,b = sorted((x-inward*.10,x))
    box('Living wall substrate','#20342a',a,y0,0.,b,y1,height)
    a,b = sorted((x-inward*.17,x+inward*.30))
    box('Living wall stone toe',STONE,a,y0,0.,b,y1,.15)
    palettes = [
        ['#26502c','#366136','#487541','#598347'],
        ['#5a792f','#709541','#87a74b','#9cae57'],
        ['#173e30','#24523c','#326846','#3d7952'],
        ['#39462a','#516133','#637448','#718350'],
    ]
    for i in range(37):
        for j in range(34):
            y = y0+(i+.5)*(y1-y0)/37
            z = .22+(j+.5)*(height-.32)/34
            y += RNG.uniform(-.12,.12)
            z += RNG.uniform(-.085,.085)
            patch = math.sin(i*.20+j*.27)+.72*math.cos(j*.43-i*.31)
            palette = palettes[0 if patch > .6 else 1 if patch > .1 else 2 if patch > -.9 else 3]
            fern = (i//4+j//7)%3 == 0
            angle = RNG.uniform(-math.pi,math.pi)
            for n in range(5 if fern else 4):
                theta = angle+n*1.5
                dy,dz = math.cos(theta), math.sin(theta)
                length = RNG.uniform(.085,.265) * (1.4 if fern else 1)
                spread = length*(.16 if fern else .34)
                root = (x+inward*.027,y,z)
                tip = (x+inward*(.06+length*.52),y+dy*length,z+dz*length)
                ridge = (x+inward*(.095+length*.39),y+dy*length*.47,z+dz*length*.47)
                for k in (range(3) if fern else range(1)):
                    f = .24+k*.22 if fern else .49
                    yn,zn = y+dy*length*f,z+dz*length*f
                    s = spread*(1.85-k*.36 if fern else 1)
                    left = (x+inward*.07,yn-dz*s,zn+dy*s)
                    right = (x+inward*.07,yn+dz*s,zn-dy*s)
                    verts = [root,left,tip,right,ridge]
                    faces = [(0,1,4),(1,2,4),(2,3,4),(3,0,4)]
                    if inward < 0:
                        faces = [tri[::-1] for tri in faces]
                    mesh('Patrick Blanc vertical gardens',RNG.choice(palette),verts,faces)


def basin(label,x,y,u,v,shallow,deep):
    mesh(label+' sloping tile bed','#368286',
         [(x,y,-shallow),(u,y,-deep),(u,v,-deep),(x,v,-shallow)],[(0,1,2),(0,2,3)])
    for name,a,b,c,d in [('S',x,y-.12,u,y),('N',x,v,u,v+.12),('W',x-.12,y,x,v),('E',u,y,u+.12,v)]:
        box(label+' tiled side '+name,'#387a7c',a,b,-deep-.04,c,d,-.035)
    for a,b,c,d in [(x-.23,y-.23,u+.23,y),(x-.23,v,u+.23,v+.23),
                    (x-.23,y,x,v),(u,y,u+.23,v)]:
        box(label+' cut stone coping','#a09f97',a,b,-.08,c,d,.018)
    mesh(label+' water','#43b6c2',[(x,y,-.105),(u,y,-.105),(u,v,-.105),(x,v,-.105)],
         [(0,1,2),(0,2,3)])
    for k in range(max(24,int((u-x)*(v-y)*4))):
        a,b = RNG.uniform(x+.03,u-.06), RNG.uniform(y+.02,v-.02)
        length = min(RNG.uniform(.055,.70),u-a)
        mesh(label+' water highlights',RNG.choice(['#58c3ca','#4bbac3','#69c7ce']),
             [(a,b,-.103),(a+length*.44,b-.011,-.103),(a+length,b,-.103),
              (a+length*.38,b+.009,-.103)],[(0,1,2),(0,2,3)])
    if label == 'Lap pool':
        for frac in (.25,.75):
            yy = y+(v-y)*frac
            box('Lap lane marker visible through water','#347f8b',x+.42,yy-.042,-.104,u-.42,yy+.042,-.102)
            for xx in (x+.55,u-.55):
                box('Lane end cross','#347f8b',xx-.04,yy-.23,-.104,xx+.04,yy+.23,-.102)


def rail(x,y):
    for xx in (x-.27,x+.27):
        path = [(xx,y+.32,.03),(xx,y+.32,.49),(xx,y+.26,.70),
                (xx,y+.11,.80),(xx,y-.06,.76),(xx,y-.29,.54),
                (xx,y-.53,.24),(xx,y-.67,-.13)]
        for a,b in zip(path,path[1:]):
            bar('Curved stainless handrail','#acb7b6',a,b,.044)


def pool():
    global ROOM
    ROOM = '12 Wellness / Natatorium'
    a,b,c,d = -16.8,-25.2,9.5,-11.
    x,y = -14.2,-20.4
    u,v = x+65*.3048,y+14*.3048
    spa = (1.9,-14.65,1.9+8*.3048,-14.65+5.833333333*.3048)
    plunge = (6.,-14.65,6.+3.5*.3048,-14.65+5.833333333*.3048)
    deck = rectangle(a,b,c,d).difference(
        rectangle(x,y,u,v).union(rectangle(*spa)).union(rectangle(*plunge)))
    shades = ['#747572','#797a76','#7e7e79','#82827d']
    for i in range(44):
        for j in range(24):
            xx,yy = a+i*.6,b+j*.6
            cut = deck.intersection(rectangle(xx,yy,xx+.587,yy+.587))
            parts = cut.geoms if hasattr(cut,'geoms') else [cut]
            for p in parts:
                if p.is_empty or p.area < 1e-6:
                    continue
                for tri in constrained_delaunay_triangles(p).geoms:
                    ring = list(tri.exterior.coords)[:3]
                    if not tri.exterior.is_ccw:
                        ring.reverse()
                    mesh('Matrix stone deck',RNG.choice(shades),[(tx,ty,0.) for tx,ty in ring],[(0,1,2)])
    basin('Lap pool',x,y,u,v,1.2192,1.3716)
    basin('Whirlpool',*spa,.9144,.9144)
    basin('Cold plunge',*plunge,1.2192,1.2192)
    for xx in (x+.60,u-1.05):
        for i in range(4):
            box('Recessed pool entry stair','#55959a',xx,v-.762+i*.169,-.79,
                xx+2.6162,v-.762+(i+1)*.169,-.65+i*.171)
        rail(xx+1.30,v+.14)
    rail(6.54,plunge[3]+.14)
    for i in range(5):
        box('Deck overflow grate','#424b48',x-.18,y-.30-i*.047,.019,u+.18,y-.279-i*.047,.029)
        box('Deck overflow grate','#424b48',x-.18,v+.26+i*.047,.019,u+.18,v+.281+i*.047,.029)
    box('North wall dark stone',DARK,a,d-.09,0.,c,d+.09,5.32)
    for xx in np.arange(a+.25,c-.25,1.36):
        box('Glazing mullions',DARK,xx,b+.06,0.,xx+.065,b+.18,5.32)
    box('Glazing sill',DARK,a,b,0.,c,b+.22,.37)
    for xx in (-13.3,-4.9,3.6):
        bar('Inclined diagrid reveal','#959695',(xx,b+.46,.1),(xx+3.65,b+.46,5.16),.63,4)
    planter_wall(a,+1,b+.36,d-.43,5.04)
    planter_wall(c,-1,b+.35,d-.39,5.04)
    for xx in (a,a+2.85,a+8.55,a+14.25,a+19.95,c-.39):
        box('Deep charcoal ceiling ribs',DARK,xx,b,4.96,xx+.37,d,5.35)
    for yy in (b,b+2.38,b+6.49,b+10.85,d-.36):
        box('Deep charcoal ceiling ribs',DARK,a,yy,4.96,c,yy+.35,5.35)
    for xx in np.arange(a+.48,c-1.,1.1):
        for yy in (b+2.65,b+6.77,b+11.10):
            box('Inset ceiling panel','#595854',xx,yy,5.31,xx+.97,yy+1.38,5.38)
    for xx in (a+.33,c-.37):
        box('Vertical garden wash light',LIGHT,xx,b+.45,4.96,xx+.055,d-.58,5.01)
    box('Glazing bench plinth','#525656',a+.45,b+.31,.06,c-.45,b+.99,.43)
    for xx in np.arange(a+.57,c-.75,.79):
        box('Bench seat cushion',WHITE,xx,b+.37,.43,xx+.75,b+.98,.57)
        box('Bench back cushion','#c8c6bb',xx+.052,b+.39,.57,xx+.70,b+.62,.92)
    for xx in (-12.5,-9.8,-7.1,-4.4,-1.7):
        chaise(xx,-13.9)
    view('53 West 53 / Lap pool and west living wall',(8.38,-22.4,1.68),(-15.2,-18.5,2.45),71)
    view('53 West 53 / East garden from pool deck',(-15.3,-13.2,1.65),(8.9,-18.1,2.4),74)


def chaise(x,y):
    for xx in (x-.26,x+.26):
        for yy in (y,y+.93):
            box('Pool lounger legs',BRONZE,xx-.035,yy-.05,.02,xx+.035,yy+.05,.36)
    box('Pool lounger frame',BRONZE,x-.31,y-.52,.32,x+.31,y+1.12,.39)
    box('Pool lounger pad',WHITE,x-.285,y-.50,.39,x+.285,y+.63,.49)
    bar('Reclining back cushion',WHITE,(x,y+.61,.49),(x,y+1.09,.81),.63,4)
    bar('Rolled towel','#ebe9dc',(x-.20,y-.34,.54),(x+.20,y-.34,.54),.12,12)


def squash():
    global ROOM
    ROOM = '12 Wellness / Squash'
    x,y,u,v = 10.85,8.2,17.25,17.95
    room(ROOM,5.66,x,y,u,v,WOOD,'#d5af81','N')
    for xx in np.arange(x+.18,u,.14):
        box('Maple floor joints','#c9a479',xx,y,.001,xx+.008,v,.006)
    for zz in np.arange(.12,5.60,.13):
        for xx in (x+.10,u-.11):
            box('Maple wall courses','#c59d73',xx,y+.09,zz,xx+.009,v-.09,zz+.008)
    red = '#a94636'
    for zz in (.47,1.78,4.57):
        box('Front wall rule',red,x+.10,y+.093,zz,u-.10,y+.11,zz+.038)
    for yy in (v-4.26,v-5.86):
        box('Short and service box lines',red,x+.10,yy,.008,u-.10,yy+.04,.015) if yy > v-5 else None
    box('Half court line',red,13.98,v-4.26,.008,14.02,v,.014)
    for xx in (x+.11,u-1.61):
        box('Service box end',red,xx,v-2.66,.009,xx+1.50,v-2.62,.015)
        dx = 1.47 if xx < 12 else 0
        box('Service box side',red,xx+dx,v-4.26,.009,xx+dx+.033,v-2.66,.015)
    for xx in np.arange(x+.42,u-.2,1.43):
        box('Linear court light',LIGHT,xx,y+.9,5.61,xx+.14,v-1.,5.65)
    for xx in (x+.04,x+2.18,x+4.31,u-.10):
        box('Glass back wall fittings',METAL,xx,v-.05,0.,xx+.055,v+.02,2.22)
    view('53 West 53 / Maple squash court',(14.05,17.45,1.65),(14.05,8.52,2.34),68)


def treadmill(x,y):
    box('Treadmill base',BLACK,x-.38,y-.72,.04,x+.38,y+.82,.19)
    box('Treadmill belt','#424440',x-.29,y-.66,.19,x+.29,y+.65,.205)
    for xx in (x-.34,x+.34):
        bar('Treadmill arms',METAL,(xx,y+.65,.12),(xx,y+.51,1.14),.067)
        bar('Treadmill grips',BLACK,(xx,y+.51,1.14),(xx,y+.08,1.12),.056)
    box('Treadmill display',BLACK,x-.28,y+.37,1.09,x+.28,y+.60,1.32)
    box('Treadmill display glass','#55717b',x-.20,y+.351,1.15,x+.20,y+.375,1.28)


def strength(x,y):
    for xx in (x-.52,x+.52):
        bar('Strength rack uprights',METAL,(xx,y,.07),(xx,y,2.12),.085,4)
        bar('Strength rack floor runners',BLACK,(xx,y-.48,.065),(xx,y+.47,.065),.11,4)
        for zz in np.arange(.30,1.91,.15):
            box('Rack adjustment slots',BLACK,xx-.018,y-.046,zz,xx+.018,y-.037,zz+.047)
    bar('Rack crossbar',METAL,(x-.54,y,2.12),(x+.54,y,2.12),.075,4)
    bar('Barbell',METAL,(x-.86,y-.15,1.18),(x+.86,y-.15,1.18),.036)
    for dx in (-.65,-.59,.59,.65):
        bar('Weight plates',BLACK,(x+dx,y-.15,1.18),(x+dx+.05,y-.15,1.18),.36,16)
    box('Padded bench',BLACK,x-.17,y-.80,.40,x+.17,y+.39,.56)


def wellness():
    global ROOM
    ROOM = '12 Wellness / Fitness gallery'
    room(ROOM,4.22,-11.45,10.0,10.70,21.45,DARK,'#474a48','N')
    box('North window sill',BLACK,-11.45,21.32,0.,10.70,21.45,.30)
    for xx in np.arange(-11.35,10.7,1.36):
        box('Fitness window mullions',BLACK,xx,21.31,.29,xx+.07,21.45,4.22)
    for xx in (-10.8,-4.8,1.2,7.2):
        bar('Exposed inclined diagrid','#777c7b',(xx,21.18,0.18),(xx+3.0,21.18,4.12),.66,4)
        box('Long ceiling housing','#222728',xx,10.08,3.91,xx+.24,21.39,4.22)
        box('Long ceiling lighting',LIGHT,xx+.066,10.40,3.90,xx+.160,20.92,3.915)
    for xx in np.arange(-9.6,9.5,1.64):
        treadmill(xx,19.48)
    for xx in (-8.7,-5.8,-2.9,0.,2.9,5.8,8.7):
        strength(xx,13.31)
    for xx in (-8.,-5.,-2.,1.):
        box('Dumbbell rack',BLACK,xx-.95,16.36,.57,xx+.95,16.91,.68)
        for k in range(8):
            at=xx-.80+k*.225
            bar('Dumbbell grip',METAL,(at-.075,16.6,.75),(at+.075,16.6,.75),.046)
            for off in (-.085,.064):
                bar('Hex dumbbell heads',BLACK,(at+off,16.6,.75),(at+off+.022,16.6,.75),.15,6)
    view('53 West 53 / Fitness gallery and diagrid',(-10.7,11.1,1.63),(7.,18.8,1.7),74)
    for name,x,y,u,v in [('High energy studio',-7.9,3.65,-.55,9.86),
                         ('Yoga and Pilates studio',2.85,-.65,10.03,4.7)]:
        ROOM = '12 Wellness / '+name
        room(ROOM,3.48,x,y,u,v,DARK,'#c9a57d','N')
        for xx in np.arange(x+.08,u-.07,.22):
            box('Timber floor joints','#b7926d',xx,y+.10,.002,xx+.008,v,.008)
            box('Acoustic oak ceiling slats',WOOD,xx,y+.13,3.38,xx+.17,v-.12,3.48)
        for xx in np.arange(x+.62,u-.68,1.32):
            box('Studio mullion',METAL,xx,v-.045,.02,xx+.042,v+.036,3.37)
            box('Exercise mat','#555653',xx-.33,y+.79,.014,xx+.32,y+2.49,.035)
            box('Yoga block','#a58461',xx-.31,y+.89,.036,xx-.13,y+1.16,.135)
    ROOM = '12 Wellness / Golf simulator'
    room(ROOM,3.38,-7.75,-3.15,-.72,3.45,DARK,'#3e6250',door=('S',-2.18,-1.08))
    box('Projection screen','#a9bec0',-7.47,3.27,.35,-1.0,3.4,3.03)
    for i in range(29):
        xx = -7.46+i*.222
        hh = .62+.28*math.sin(i*.47)
        box('Projected fairway',RNG.choice(['#809c62','#739260','#95aa72']),xx,3.251,.36,xx+.222,3.269,.36+hh)
    box('Tee mat','#2f5540',-5.47,-.38,.006,-3.12,1.32,.061)
    bar('Ceiling projector',BLACK,(-4.3,-1.2,3.18),(-4.3,-.88,3.18),.28,4)
    ROOM = '12 Wellness / Reception'
    room(ROOM,3.22,-10.8,-7.1,5.7,-3.22,'#61574e','#838178','SN')
    box('Reception stone counter','#aca298',-6.1,-5.76,.04,-2.65,-4.77,1.12)
    for j in range(5):
        xx = -10.61+j*1.43
        box('Lift door brushed metal',METAL,xx,-7.07,.06,xx+1.19,-6.99,2.44)
        box('Lift door meeting stile',BLACK,xx+.58,-6.985,.07,xx+.60,-6.976,2.43)
    for xx in np.arange(-9.8,5.5,1.58):
        box('Reception ceiling slot',LIGHT,xx,-5.95,3.16,xx+.06,-4.36,3.21)
    squash()


def spa_rooms():
    global ROOM
    for wing,x,u in [('West',-9.36,-2.4),('East',-.4,6.3)]:
        ROOM = '12 Wellness / '+wing+' changing suite'
        room(ROOM,2.92,x,-10.82,u,-7.26,'#67615a',STONE,door=('N',x+.42,x+1.5))
        for i in range(7):
            for j in (0,1):
                xx=x+.35+i*.43
                z=.12+j*.94
                box('Oak locker',OAK,xx,-10.68,z,xx+.40,-10.15,z+.91)
                box('Recessed bronze locker pull',BRONZE,xx+.27,-10.15,z+.36,xx+.33,-10.12,z+.56)
        box('Locker room bench',WOOD,x+.60,-9.12,.36,x+2.82,-8.73,.49)
        for i in range(3):
            yy=-10.32+i*.91
            bar('White crystal washbasin',WHITE,(u-.48,yy,.87),(u-.48,yy,.98),.53,20)
            bar('Vanity tap',METAL,(u-.19,yy,.83),(u-.19,yy,1.15),.045)
        if wing == 'West':
            for i in range(14):
                xx=x+3.54+i*.151
                box('Sauna cedar lining',RNG.choice([OAK,WOOD,'#99704f']),
                    xx,-10.70,.08,xx+.139,-10.57,2.78)
                box('Sauna slatted upper bench',WOOD,xx,-10.56,.80,xx+.139,-9.96,.91)
                box('Sauna slatted lower bench',WOOD,xx,-10.00,.41,xx+.139,-9.43,.52)
        else:
            box('Steam room stone seat','#504b46',x+3.3,-10.69,.06,x+5.78,-10.1,.51)
            box('Steam room under-bench light',LIGHT,x+3.36,-10.09,.38,x+5.72,-10.04,.41)
            for i in range(5):
                xx=x+3.27+i*.49
                box('Steam glass fittings',METAL,xx,-9.52,0.,xx+.043,-9.44,2.60)
    ROOM = '12 Wellness / Treatment room'
    room(ROOM,2.97,-16.45,-10.8,-10.94,-6.31,'#cdc4b8','#a79c91',door=('E',-8.15,-7.2))
    box('Treatment table base',OAK,-14.69,-9.42,.07,-13.77,-8.05,.71)
    box('Treatment table linen',WHITE,-14.82,-9.78,.71,-13.64,-7.61,.85)
    box('Treatment head bolster','#eee6d7',-14.63,-7.92,.85,-13.83,-7.64,.98)
    box('Oak cabinet and sink',OAK,-15.63,-6.96,.06,-12.98,-6.41,.96)
    box('Backlit cabinet niche',LIGHT,-15.63,-6.46,1.73,-12.98,-6.37,1.79)
    for xx in (-16.22,-11.15):
        box('Vertical treatment room light',LIGHT,xx,-6.44,.16,xx+.035,-6.38,2.78)


def chair(x,y, color=WHITE, back=1, width=.54):
    for xx in (x-width*.42,x+width*.42):
        for yy in (y-.24,y+.24):
            box('Furniture legs',BRONZE,xx-.023,yy-.023,.045,xx+.023,yy+.023,.46)
    box('Upholstered chair seat',color,x-width/2,y-.27,.43,x+width/2,y+.27,.55)
    yy=y+back*.24
    box('Upholstered chair back',color,x-width/2,yy-.056,.54,x+width/2,yy+.056,1.0)


def sofa(x,y,length,color,back=1):
    box('Sofa plinth',OAK,x,y-.44,.06,x+length,y+.44,.30)
    count=max(2,round(length/.69))
    for i in range(count):
        xx=x+length*i/count
        uu=x+length*(i+1)/count
        box('Sofa upholstery',color,xx+.018,y-.42,.30,uu-.018,y+.42,.53)
        yy=y+back*.32
        box('Sofa back cushions',color,xx+.022,yy-.135,.53,uu-.022,yy+.135,.93)
    for xx in (x,x+length-.13):
        box('Sofa arm',color,xx,y-.46,.29,xx+.13,y+.46,.73)


def dining_table(x,y,count=12):
    length=(count-2)/2*.78
    box('Dining table top','#70503f',x-length/2-.24,y-.56,.72,x+length/2+.24,y+.56,.80)
    for xx in (x-length*.33,x+length*.33):
        box('Dining table pedestal',BRONZE,xx-.13,y-.38,.05,xx+.13,y+.38,.72)
    for i in range((count-2)//2):
        xx=x-length/2+.39+i*.78
        for sign in (-1,1):
            chair(xx,y+sign*.94,'#b4a99b',sign)
            bar('Dining porcelain plate',WHITE,(xx,y+sign*.33,.803),(xx,y+sign*.33,.822),.24,14)
            bar('Glass stem','#b7b1a1',(xx+.19,y+sign*.18,.81),(xx+.19,y+sign*.18,.94),.019)
    chair(x-length/2-.62,y,'#b4a99b')
    chair(x+length/2+.62,y,'#b4a99b')


def club():
    global ROOM
    ROOM = '46–47 Club 53 / Park lounge'
    x,y,u,v=-8.32,6.50,3.60,18.24
    room(ROOM,7.15,x,y,u,v,'#827166','#78695b','N',('S',-6.5,-5.25))
    colors=['#9a755b','#a17c61','#a88266','#94715a','#9e7d66']
    for i in range(24):
        xx=x+.26+i*.477
        for j in range(23):
            yy=y+.27+j*.48
            for k in range(3):
                offset=.151*k
                if (i+j)%2:
                    box('Alternating oak parquet',RNG.choice(colors),xx+offset,yy,.002,
                        xx+offset+.146,yy+.466,.019)
                else:
                    box('Alternating oak parquet',RNG.choice(colors),xx,yy+offset,.002,
                        xx+.458,yy+offset+.146,.019)
    for xx in np.arange(x+.07,u,1.07):
        box('Park-facing mullions',BRONZE,xx,v-.14,.06,xx+.073,v-.018,7.13)
    for zz in (.41,3.58):
        box('Window transom',BRONZE,x+.05,v-.15,zz,u-.04,v-.015,zz+.095)
    for xx in np.arange(x+.1,u-1,2.93):
        box('Oak ceiling coffer rails',OAK,xx,y,6.83,xx+.20,v,7.14)
        box('Inset ceiling light',LIGHT,xx+.27,y+.25,7.07,xx+.30,v-.2,7.105)
    for yy in np.arange(y+.06,v-1,2.79):
        box('Oak ceiling coffer rails',OAK,x,yy,6.84,u,yy+.17,7.16)
    for yy in (10.2,14.65):
        box('Lounge rug','#ac9a84',-7.22,yy-1.28,.023,-2.72,yy+1.39,.056)
        sofa(-6.93,yy-.90,3.48,'#bdb09b',-1)
        chair(-6.42,yy+.97,'#827d6b',1,.69)
        chair(-4.66,yy+.97,'#827d6b',1,.69)
        bar('Oval-form coffee table',BRONZE,(-5.39,yy,.06),(-5.39,yy,.46),.99,24)
        bar('Stone coffee table surface','#b0a398',(-5.39,yy,.46),(-5.39,yy,.53),1.44,24)
    dining_table(.47,14.1)
    for xx in (-.62,.48,1.58):
        bar('Dining pendant stem',BRONZE,(xx,14.1,3.12),(xx,14.1,6.95),.035)
        bar('Dining pendant opal shade',LIGHT,(xx,14.1,2.91),(xx,14.1,3.15),.32,20)
    view('53 West 53 / Club 53 double-height lounge',(-7.7,7.15,1.72),(-.8,16.8,3.18),73)


def wine():
    global ROOM
    ROOM = '13–14 / Octagonal wine tasting room'
    x,y=-3.2,-4.8
    angle=lambda i: (i+.5)*math.tau/8
    ring=[(x+4.25*math.cos(angle(i)),y+4.25*math.sin(angle(i))) for i in range(8)]
    for z,color,name in [(0.,'#55453c','Dark oak tasting floor'),(5.74,'#28211d','Octagonal ceiling')]:
        faces=[(0,i,i+1) for i in range(1,7)]
        if z:
            faces=[f[::-1] for f in faces]
        mesh(name,color,[(a,b,z) for a,b in ring],faces)
    for i,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
        dx,dy=(b[0]-a[0])/8,(b[1]-a[1])/8
        for j in range(9):
            xx,yy=a[0]+j*dx,a[1]+j*dy
            bar('Octagonal bronze uprights',BRONZE,(xx,yy,.04),(xx,yy,5.74),.085,4)
        for z in np.arange(.3,5.50,.29):
            bar('Wine rack shelf',OAK,(*a,z),(*b,z),.23,4)
        if i == 1:
            continue
        for row in range(14):
            for k in range(12):
                f=(k+.45)/12
                xx,yy=a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f
                xx,yy=xx+(x-xx)*.043,yy+(y-yy)*.043
                z=.36+row*.29
                neck=(xx+(x-xx)*.06,yy+(y-yy)*.06,z)
                shoulder=(xx+(x-xx)*.043,yy+(y-yy)*.043,z)
                color=RNG.choice(['#372c26','#423627','#553f2b','#3a4432'])
                bar('Bottles in rack',color,(xx,yy,z),shoulder,.074,6)
                bar('Bottle neck',color,shoulder,neck,.031,6)
    dining_table(x,y,10)
    for xx in (x-1.38,x,x+1.38):
        bar('Tasting pendant stem',BRONZE,(xx,y,2.72),(xx,y,5.7),.028)
        bar('Tasting pendant glow',LIGHT,(xx,y,2.52),(xx,y,2.74),.21,12)
    view('53 West 53 / Octagonal wine tasting room',(-.43,-6.29,1.63),(-6.07,-4.36,2.19),77)


def ground():
    global ROOM
    ROOM = '1 / Lobby library'
    room(ROOM,4.31,-5.9,1.9,5.04,11.68,'#6f5240','#47362e',door=('S',2.34,3.76))
    for xx in np.arange(-5.7,4.88,1.16):
        box('Bronze inlaid stone floor grid','#232426',xx,2.,.002,xx+.07,11.57,.018)
    for yy in np.arange(2.02,11.56,1.18):
        box('Crosswise stone floor grid','#232426',-5.7,yy,.002,4.87,yy+.067,.018)
    for bay in range(6):
        xx=-5.49+bay*1.63
        box('Oak bookcase back',OAK,xx,11.40,.08,xx+1.48,11.57,3.76)
        for side in (xx,xx+1.41):
            box('Oak bookcase stile',BRONZE,side,11.12,.08,side+.072,11.55,3.77)
        for row in range(6):
            z=.30+row*.55
            box('Bookshelf',OAK,xx,11.10,z,xx+1.48,11.55,z+.064)
            for i in range(13):
                at=xx+.11+i*.098
                height=RNG.uniform(.17,.41)
                box('Book spines',RNG.choice(['#a79c85','#665948','#515454','#b29b78']),
                    at,11.16,z+.064,at+RNG.uniform(.044,.084),11.40,z+.064+height)
    box('Stone fireplace surround','#252529',4.44,5.48,.08,5.00,8.,2.09)
    box('Firebox recess',BLACK,4.424,5.89,.27,4.445,7.56,1.38)
    box('Fireplace lintel','#434144',4.37,5.41,1.46,5.02,8.08,1.65)
    sofa(-5.18,6.79,3.50,'#a69880',-1)
    chair(-3.4,9.04,'#b0a592',1,.71)
    chair(-1.7,9.04,'#b0a592',1,.71)
    bar('Library low table',BRONZE,(-2.72,7.99,.09),(-2.72,7.99,.47),1.18,20)
    view('53 West 53 / Fireplace library',(3.5,2.7,1.63),(-2.2,10.9,1.96),73)
    ROOM = '1 / Residents screening room'
    room(ROOM,3.93,-10.25,13.1,-2.91,23.55,'#382e2b','#332e2c',door=('N',-9.79,-8.55))
    box('Cinema screen','#d8d5cb',-9.93,13.22,.89,-3.24,13.31,3.45)
    for row in range(4):
        y=15.71+row*1.61
        z=row*.18
        box('Raked seating platform','#50413f',-9.72,y-.63,-.02,-3.42,y+.93,z+.025)
        for i in range(5):
            x=-9.14+i*1.12
            box('Screening seat cushion','#74625e',x-.40,y-.40,z+.27,x+.40,y+.35,z+.52)
            box('Screening seat back','#806e68',x-.40,y+.27,z+.51,x+.40,y+.43,z+1.11)
            for dx in (-.45,.36):
                box('Screening seat arm',OAK,x+dx,y-.32,z+.36,x+dx+.09,y+.38,z+.65)


def playroom():
    global ROOM
    ROOM = '16 / Children’s playroom'
    room(ROOM,3.14,-10.9,1.2,-3.45,9.42,'#ded5c7','#bcab97',door=('S',-5.0,-3.85))
    for j,color in enumerate(['#7e9d9b','#d4a571','#b3796c','#bfc1a1']):
        box('Padded activity floor',color,-10.40+j*1.48,2.25,.01,-8.95+j*1.48,6.03,.082)
    for i in range(14):
        xx=-10.48+i*.47
        box('Storage cubby','#b49472',xx,8.77,.045,xx+.43,9.27,.67)
        box('Toy bin',RNG.choice(['#b18178','#c6aa75','#8d9fa1']),xx+.05,8.58,.075,xx+.38,8.85,.46)
    for xx in (-9.1,-6.34):
        bar('Activity table pedestal',WOOD,(xx,6.93,.03),(xx,6.93,.51),.43,12)
        bar('Activity table surface',WHITE,(xx,6.93,.50),(xx,6.93,.57),1.07,20)
        for dy in (-.82,.82):
            bar('Child stool',WOOD,(xx,6.93+dy,.045),(xx,6.93+dy,.34),.34,12)
    for i in range(24):
        x,y=RNG.uniform(-10.05,-5.1),RNG.uniform(2.70,5.63)
        size=RNG.uniform(.11,.21)
        box('Wooden play blocks',RNG.choice(['#a96560','#79949b','#d2ab68']),
            x,y,.083,x+size,y+size,.083+size)


def registration():
    footprints = orjson.loads((ROOT/'towers-footprints.json').read_bytes())
    tower = towers.Tower(NAME,footprints[NAME])
    center = tower.center-towers.ORIGIN
    with sqlite3.connect(f'file:{OUT.parents[1]/"Manhattan.sqlite"}?mode=ro',uri=True) as db:
        x,y,packet = db.execute(
            'SELECT x,y,packet FROM geometry WHERE layer=? AND name=? ORDER BY rowid LIMIT 1',
            ('towers',NAME)).fetchone()
    np.testing.assert_allclose((x,y),center,atol=.001,rtol=0)
    _,key,_,_,vertices,_ = orjson.loads(packet)
    assert key == 'towers-109'
    local = np.array(vertices)
    local[:,:2] = (local[:,:2]-center) @ tower.rotation.T
    top = local[:,2].max()
    datum = float(top-320.04)
    local[:,2] -= datum
    for height,width,depth in [(67,35,48),(129,32,44),(200,26,37)]:
        ring = local[np.isclose(local[:,2],height,atol=.002),:2]
        np.testing.assert_allclose(np.ptp(ring,axis=0),(width,depth),atol=.003)
    return tower,center,datum


def write(tower,center,datum):
    def world(points):
        result = np.array(points,dtype=float)
        result[:,:2] = result[:,:2] @ tower.rotation+center
        result[:,2] += datum
        return np.round(result,5)

    heights=[14,67,129,200,248]
    widths=[36,35,32,26,17]
    depths=[49,48,44,37,29]
    offsets=[-2,-2,-1,2,5]
    def validate_fit(points, label):
        if np.max(points[:,2]) < 14:
            assert tower.footprint.buffer(.001).covers(MultiPoint(points[:,:2]).convex_hull), label
            return
        wx=np.interp(points[:,2],heights,widths)/2
        dy=np.interp(points[:,2],heights,depths)/2
        cy=np.interp(points[:,2],heights,offsets)
        assert np.all(np.abs(points[:,0]) < wx), label
        assert np.all(np.abs(points[:,1]-cy) < dy), label

    path=OUT/'west53.jsonl'
    triangles=records=0
    tmp=path.with_suffix('.tmp')
    with tmp.open('wb') as out:
        def flush(name,color,vertices,faces):
            nonlocal triangles,records
            points=world(vertices)
            assert len(points)<=24000 and np.isfinite(points).all()
            indices=np.array(faces)
            assert indices.shape[1]==3 and indices.min()==0 and indices.max()==len(points)-1
            a,b,c=points[indices].transpose(1,0,2)
            assert np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-10), name
            out.write(orjson.dumps([name,color,points.tolist(),faces])+b'\n')
            triangles+=len(faces)
            records+=1

        for (name,color), pieces in MESH.items():
            vertices,faces=[],[]
            for points,indices,z in pieces:
                if len(vertices)+len(points)>24000:
                    flush(name,color,vertices,faces)
                    vertices,faces=[],[]
                start=len(vertices)
                shifted=np.asarray(points)+[0,0,z]
                if np.max(shifted[:,2]) >= 14:
                    validate_fit(shifted,name)
                vertices.extend(shifted.tolist())
                faces.extend([start+i for i in f] for f in indices)
            if vertices:
                if max(p[2] for p in vertices) < 14:
                    validate_fit(np.asarray(vertices),name)
                flush(name,color,vertices,faces)
    assert 30000<=triangles<=220000
    tmp.replace(path)
    cameras=[]
    for name,eye,target,fov,z in VIEWS:
        points=np.asarray([eye,target])+[0,0,z]
        validate_fit(points,name)
        a,b=world(points).tolist()
        cameras.append([name,a,b,fov])
    (OUT/'cameras.json').write_bytes(orjson.dumps(cameras,option=orjson.OPT_INDENT_2)+b'\n')
    print(f'{records} mesh records, {triangles} triangles, {len(cameras)} cameras; grade {datum:.3f} m')


if __name__=='__main__':
    tower,center,datum=registration()
    LEVEL=1.
    ground()
    LEVEL=33.528
    pool()
    wellness()
    spa_rooms()
    LEVEL=40.
    wine()
    LEVEL=51.1
    playroom()
    LEVEL=164.
    club()
    write(tower,center,datum)
