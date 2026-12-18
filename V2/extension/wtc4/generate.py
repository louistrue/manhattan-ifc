"""Generate the 4 WTC public lobby as absolute, color-batched triangle meshes."""
from collections import defaultdict
from math import cos, sin, pi, tau, sqrt
from pathlib import Path
import random

import numpy as np
import orjson

HERE = Path(__file__).resolve().parent


class Model:
    def __init__(self, origin, north):
        self.origin = np.array(origin)
        n = np.array(north) / np.linalg.norm(north)
        self.basis = np.array([[n[1], n[0], 0], [-n[0], n[1], 0], [0, 0, 1]])
        self.groups = defaultdict(lambda: [([], [])])
        self.rng = random.Random(128)

    def mesh(self, name, color, vertices, faces):
        group = self.groups[name, color]
        v, f = group[-1]
        if len(v) + len(vertices) > 24000:
            v, f = [], []
            group.append((v, f))
        start = len(v)
        v.extend(vertices)
        f.extend(tuple(start + i for i in triangle) for triangle in faces)

    def quad(self, name, color, a, b, c, d):
        self.mesh(name, color, [a, b, c, d], [(0, 1, 2), (0, 2, 3)])

    def box(self, name, color, x, y, z, dx, dy, dz):
        v = [(x+i*dx, y+j*dy, z+k*dz) for k in (0, 1)
             for i,j in [(0,0),(1,0),(1,1),(0,1)]]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
             (2, 3, 7, 6), (3, 0, 4, 7)]
        self.mesh(name, color, v, [t for a,b,c,d in f for t in [(a,b,c),(a,c,d)]])

    def rod(self, name, color, a, b, radius, sides=8):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        d /= sqrt(d @ d)
        ref = np.array((0, 0, 1) if abs(d[2]) < .95 else (0, 1, 0))
        u = np.cross(ref, d)
        u *= radius / sqrt(u @ u)
        w = np.cross(d, u)
        v = [p + cos(tau*i/sides)*u + sin(tau*i/sides)*w
             for p in (a, b) for i in range(sides)]
        faces = []
        for i in range(sides):
            j = (i+1) % sides
            faces.extend([(i,j,j+sides),(i,j+sides,i+sides)])
        for i in range(1, sides-1):
            faces.extend([(0,i+1,i),(sides,sides+i,sides+i+1)])
        self.mesh(name, color, v, faces)

    def world(self, p):
        return np.round(np.array(p) @ self.basis.T + self.origin, 5).tolist()

    def write(self, directory, slug, cameras):
        with (directory / f'{slug}.jsonl').open('wb') as out:
            for (name, color), batches in self.groups.items():
                for i, (v, f) in enumerate(batches, 1):
                    out.write(orjson.dumps([f'{name} [{color[1:]}-{i}]', color, self.world(v), f]) + b'\n')
        views = [(name, self.world(eye), self.world(target), fov)
                 for name, eye, target, fov in cameras]
        (directory / 'cameras.json').write_bytes(orjson.dumps(views, option=orjson.OPT_INDENT_2))


def tile_floor(m, x0, x1, y0, y1, color, name, step=1.2):
    m.box('Floor slab','#858686',x0,y0,-.16,x1-x0,y1-y0,.15)
    for row, y in enumerate(np.arange(y0,y1,step)):
        for x in np.arange(x0-(row%2)*step*.5,x1,step):
            left, right = max(x0,x)+.008,min(x1,x+step)-.008
            top = min(y1,y+step)-.008
            if right <= left or top <= y+.008:
                continue
            d = m.rng.choice((-5,-3,0,0,0,2,4))
            shade = '#'+''.join(f'{c+d:02x}' for c in color)
            m.box(name,shade,left,y+.008,-.01,right-left,top-y-.008,.01)


def elevator(m, x, y, side, material):
    y += .012*side
    m.box('Elevator stainless portal','#a4a4a0',x-.12,y-.05,0,1.68,.10,2.81)
    for i in range(2):
        m.box('Elevator sliding leaf',material,x+i*.715,y+.06*side-.015,.025,.704,.032,2.6)
    m.box('Elevator indicator','#171e22',x+.49,y+.07*side-.015,2.69,.42,.032,.08)
    m.box('Elevator call station','#888d8b',x+1.61,y+.03*side-.02,1.05,.13,.04,.27)


def facade(m, x, y0, y1, height, doors):
    for y in np.arange(y0,y1+.01,1.9):
        inside_door = any(abs(y-d)<1.2 for d in doors)
        bottom = 3.02 if inside_door else 0
        m.box('Vestibule curtain wall mullions','#758791',x-.11,y-.036,bottom,.22,.072,height-bottom)
    for z in (3.10,6.5,10,14,height-.1):
        if z < height:
            m.box('Curtain wall transom','#86969e',x-.09,y0,z,.18,y1-y0,.09)
    for y in doors:
        revolving_door(m,x+1.45,y)


def revolving_door(m,x,y):
    for z, thick in [(0.015,.03),(2.91,.15)]:
        m.rod('Revolving door circular rings','#646f77',(x,y,z),(x,y,z+thick),1.20,48)
    m.rod('Revolving door center spindle','#697477',(x,y,.04),(x,y,2.91),.039,12)
    for k in range(8):
        t = tau*k/8
        a,b=x+1.17*cos(t),y+1.17*sin(t)
        m.rod('Revolving door jamb','#829297',(a,b,.04),(a,b,2.91),.022)
    for k in range(3):
        t = tau*k/3 + .26
        a,b=x+1.10*cos(t),y+1.10*sin(t)
        for z in (.12,1.03,2.8):
            m.rod('Revolving door wing rail','#7e8c92',(x,y,z),(a,b,z),.026)


def sky_memory(m):
    """Seven bowed truss ribbons project into the hall from the black wall."""
    name='Kozo Nishino · Sky Memory titanium lattice'
    chord='#3e5778'
    web='#54779a'
    def point(section, t, rail):
        angle = pi*(section+t)/7
        taper = .12+.88*sin(pi*t)**.75
        r = 14.94 + (.28*rail)*taper
        return (19.17-r*sin(angle),
                31.5+r*cos(angle),
                6.78 + 2.62*sin(angle) + .42*rail*taper + .21*sin(3*angle))
    for section in range(7):
        for j in range(48):
            a,b=j/48,(j+1)/48
            for rail in (-1,0,1):
                m.rod(name,chord,point(section,a,rail),point(section,b,rail),.013,6)
            for rail in (-1,1):
                m.rod(name,web,point(section,a,0),point(section,b,rail),.007,5)
                m.rod(name,web,point(section,a,rail),point(section,a,0),.006,5)
        p=point(section,0,0)
        m.rod('Sky Memory hinge knuckle','#6e8198',(p[0],p[1],p[2]-.10),(p[0],p[1],p[2]+.10),.039,10)
    for y in (16.56,46.44):
        m.box('Sky Memory cantilever mount','#323a43',19.0,y-.16,6.66,.26,.32,.31)
    for i in range(3):
        a=.37+i*.10
        x,y,z=point(int(a*7),a*7%1,1)
        m.rod('Sky Memory fine suspension line','#8a929b',(x,y,z),(x,y,14.01),.0045,5)


def donovan(m):
    """Sinuous steel loops, arranged as the photographed irregular wall cluster."""
    name='Tara Donovan · Untitled (2022) steel spring wall sculpture'
    centers=[(8.1,4.2,1.3),(10.1,4.8,1.6),(11.7,6.1,1.2),
             (9.8,7.5,1.7),(8.3,6.6,1.3),(10.7,8.7,1.45),(11.45,9.6,.62)]
    for cx,cz,spread in centers:
        for _ in range(36):
            theta=m.rng.random()*tau
            radius=spread*sqrt(m.rng.random())
            x,z=cx+radius*cos(theta),cz+radius*sin(theta)
            angle=m.rng.uniform(0,tau)
            size=m.rng.uniform(.12,.27)
            def loop(i):
                t=i*tau/21
                r=size*(1+.27*sin(3*t+angle)+.12*cos(5*t-angle))
                return (x+r*cos(t+angle),51.48-.06*cos(2*t+angle),z+r*sin(t+angle))
            for i in range(21):
                m.rod(name,m.rng.choice(('#4b4742','#59534a','#6a6257')),
                      loop(i),loop(i+1),.012,5)


def film_panel(m, y, style):
    """Static color studies of the documented forest, waterfall and sky films."""
    name='Shortcuts to Nature · '+style
    x=36.89
    w,h=4.05,5.12
    m.box('Media screen black border','#252a2a',x,y-w/2-.06,.05,.07,w+.12,h+.14)
    ny,nz=53,62
    for row in range(nz):
        v=row/nz
        for col in range(ny):
            u=col/ny
            if style=='Forest path':
                t=sin(91*u+.5*sin(v*9))*sin(27*u+36*v)
                if v<.54 and abs(u-.51)<.035+.30*(.54-v):
                    base=(149,127,93)
                elif t>.31:
                    base=(57,55,38)
                else:
                    base=(65+int(51*v),79+int(46*v),38+int(12*v))
            elif style=='Waterfall':
                stream=.19+.12*cos(8*v)+.07*sin(21*v)
                t=abs(u-.52)
                base=(159,182,182) if t<stream else (47,66,59)
            else:
                cloud=sin(13*u+9*v)+cos(19*u-12*v)+.55*sin(31*u+19*v)
                base=(208,221,223) if cloud>1.12 else (56+int(66*v),141+int(35*v),184+int(24*v))
            noise=m.rng.randrange(-13,14)
            c='#'+bytes(max(0,min(255,channel+noise))//4*4 for channel in base).hex()
            a,b=y-w/2+u*w,.12+v*h
            m.quad(name,c,(x-.002,a,b),(x-.002,a,b+h/nz),
                   (x-.002,a+w/ny,b+h/nz),(x-.002,a+w/ny,b))


def anigre_gallery(m,y):
    tile_floor(m,19.1,37,y-2.51,y+2.51,(183,180,164),'Elevator gallery stone')
    for side in (-1,1):
        sy=y+2.55*side
        for i,x in enumerate(np.arange(19.65,37,.53)):
            m.box('Bookmatched anigre veneer',
                  ['#b58c5b','#c39b65','#c8a471','#b99161'][i%4],
                  x,sy-.07,0,min(.52,37-x),.14,5.85)
            for j in range(3):
                dx=(j+1)*.12+.02*sin(i*3)
                m.box('Fine anigre figure','#ae8659',x+dx,sy-.072*side-.003,.11,.008,.008,5.62)
        for x in (22.5,25,27.5,30,32.5):
            elevator(m,x,sy,-side,'#7d7160')
    m.box('Anigre gallery ceiling','#c2a476',19.1,y-2.62,5.85,17.9,5.24,.1)
    for dy in (-2.34,2.34):
        m.box('Gallery light cove','#f9edcf',19.3,y+dy,5.81,17.7,.075,.06)
    m.box('Anigre end wall','#bc975f',36.95,y-2.55,0,.13,5.1,5.85)


def reception(m,y):
    m.box('White reception recessed base','#9ca2a1',13.7,y-2.36,.02,2.0,4.72,.12)
    m.box('White monolithic reception desk','#e7e7df',13.52,y-2.53,.14,2.35,5.06,.94)
    m.box('White stone counter edge','#f4f4ed',13.46,y-2.59,1.08,2.47,5.18,.075)
    for yy in (y-1.35,y+.65):
        m.box('Reception monitor stand','#494f51',14.43,yy,1.155,.34,.46,.04)
        m.box('Reception computer','#383f44',14.56,yy,1.20,.075,.46,.34)
        m.rod('Desk chair support','#8a8d88',(15.30,yy+.22,.12),(15.30,yy+.22,.57),.055)
        m.box('Desk chair seat','#3c4245',15.04,yy-.03,.56,.51,.54,.09)


def build():
    m=Model((-1586.094,-7942.037,3.285),(14.895,55.44))
    tile_floor(m,.78,19.20,5.7,51.7,(198,198,193),'Oiros stone paving',.96)
    facade(m,1,5.8,51.6,14.04,(13.5,27.5,45.5))
    for y in (5.8,):
        for x in np.arange(1,19,1.59):
            m.box('Liberty return mullion','#a1a9a9',x,y-.04,0,.066,.17,14)
        for z in (3.09,6.49,10.03,13.9):
            m.box('Liberty return transom','#929e9f',1,y-.07,z,18.1,.12,.07)
    for z in np.arange(0,14.1,1.44):
        for x in np.arange(3.8,19.25,1.32):
            m.box('North wall white Thassos marble',
                  m.rng.choice(('#dedfdd','#e6e6e1','#e1e3e1')),
                  x,51.57,z,1.31,.14,min(1.431,14.41-z))
    # A glazed strip remains at the edge of the north entrance.
    for x in (1,1.92,2.85,3.75):
        m.box('Cortlandt return mullions','#98a2a3',x,51.62,0,.065,.13,14)
    portals=(15.5,29.5,43.5)
    for y in np.arange(5.7,51.7,.66):
        size=min(.651,51.7-y)
        for z in np.arange(0,14.14,.98):
            if z<5.88 and any(abs(y+size/2-p)<2.64 for p in portals):
                continue
            d=round(23+6*sin(y*.37)+4*cos(z*.54+y*.2))+m.rng.choice((-2,0,1,3))
            color='#'+bytes((d,d+3,d+7)).hex()
            m.box('Polished Swedish black granite panels',color,19.23,y,z,.17,size,.97)
    for y in portals:
        for sign in (-1,1):
            m.box('Granite portal polished reveal','#202529',18.96,y+sign*2.63-.12,0,.57,.24,6.06)
        m.box('Black granite portal header','#282b2e',18.96,y-2.73,5.86,.57,5.46,.22)
    for y in np.arange(5.7,51.7,2.4):
        m.box('White ceiling panel','#e5e5e1',.75,y,14.01,18.65,min(2.385,51.7-y),.22)
    for x in (4.25,12.35,18.30):
        m.box('Narrow ceiling slot','#666862',x,5.76,13.96,.06,45.88,.05)
        for y in np.arange(6.1,51,1.05):
            m.box('Recessed white ceiling light','#fff6dc',x+.014,y,13.984,.024,.61,.014)
    for y in (14.8,39.18):
        m.rod('Tall white cylindrical lobby column','#e6e7e2',(3.44,y,.10),(3.44,y,14.02),.82,72)
        m.rod('White column base collar','#d6d8d2',(3.44,y,.02),(3.44,y,.12),.84,72)
    for y in (8.9,36.6):
        reception(m,y)
    for y,style in zip(portals,('Forest path','Waterfall','Blue sky')):
        anigre_gallery(m,y)
        film_panel(m,y,style)
    sky_memory(m)
    donovan(m)
    m.write(HERE,'wtc4',[
        ('Liberty approach · Sky Memory and black granite',(5.7,11.0,1.66),(12.9,31.2,6.0),83),
        ('Greenwich gallery · below the titanium arc',(6.8,31.8,1.72),(15.4,42.7,6.1),92),
        ('Thassos wall · Tara Donovan',(7.2,37.2,1.68),(11.2,51.45,6.3),75),
        ('Anigre elevator gallery · Waterfall',(21.7,29.5,1.70),(36.88,29.5,2.72),70),
    ])


if __name__=='__main__':
    build()
