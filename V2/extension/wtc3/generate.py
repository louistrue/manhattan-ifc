"""Generate the 3 WTC public lobby as absolute, color-batched triangle meshes."""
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
        local = np.array(p, dtype=float)
        # Taper the northern wing to the angled Oculus-side podium boundary.
        north_weight = np.maximum(local[..., 1] - 47, 0) / 9.7
        local[..., 1] -= np.maximum(local[..., 0] - 3, 0) * .114 * north_weight
        return np.round(local @ self.basis.T + self.origin, 5).tolist()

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


def turnstiles(m, x, centers):
    for y in centers:
        for dy in (-.53,.53):
            m.box('Speed gate housing','#373d40',x,y+dy-.10,.02,1.24,.20,.92)
            m.box('Brushed steel gate cap','#929d9e',x-.018,y+dy-.12,.94,1.28,.24,.042)
            m.box('Card reader','#23272b',x+.12,y+dy-.075,.982,.22,.15,.025)
            m.box('Reader indicator','#55b094',x+.28,y+dy-.047,1.008,.035,.09,.008)
        m.box('Speed gate tinted wings','#91acb2',x+.61,y-.40,.52,.038,.40,.30)
        m.box('Speed gate tinted wings','#a0b6ba',x+.61,y+.01,.52,.038,.40,.30)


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


def joystick(m):
    """Quantize the installation's published front image into colored geometry."""
    from PIL import Image
    im = Image.open(HERE/'mural.jpg').convert('RGB').resize((216,85)).quantize(colors=76)
    palette = im.getpalette()
    width,height = 14.02,5.18
    m.box('Joystick canvas and support','#292930',7.9,8.99,1.22,width,.055,height)
    for row in range(im.height):
        for col in range(im.width):
            index=im.getpixel((col,row))*3
            color='#'+bytes(palette[index:index+3]).hex()
            x=7.9+width*(im.width-1-col)/im.width
            z=1.22+height*(im.height-1-row)/im.height
            m.quad('James Rosenquist · Joystick (2002)',color,
                   (x,9.049,z),(x,9.049,z+height/im.height),
                   (x+width/im.width,9.049,z+height/im.height),(x+width/im.width,9.049,z))


def fish(m):
    length=6.172
    copper=['#b65229','#c66537','#dd7b44','#e58f50','#a44929','#f2a662']
    def body(t, a):
        r = max(0.016,sin(pi*(.055+.945*t))**.73) if t<1 else .016
        return (8.45 + .84*r*cos(a) + .45*sin(4*t),
                22.5 + length*(t-.5),
                8.45 + 1.02*r*sin(a) + .28*sin(tau*t))
    for j in range(45):
        for i in range(30):
            t=(j+.5)/45
            a=tau*(i+.5*(j%2))/30
            if m.rng.random() < .14:
                continue
            va=[body(min(1,t+dt),a+da) for dt,da in
                [(-.010,-.082),(.012,-.090),(.015,.066),(-.006,.103)]]
            m.quad('Frank Gehry · Fish on Fire copper scales',m.rng.choice(copper),*va)
    for i in range(12):
        a=i*tau/12
        for j in range(60):
            m.rod('Fish steel armature','#773e30',body(j/60,a),body((j+1)/60,a),.009,5)
    for j in range(27):
        t=j/27
        for i in range(30):
            a=i*tau/30
            m.rod('Fish circumferential wire','#9c4d30',body(t,a),body(t,a+tau/30),.008,5)
    for sign in (-1,1):
        for i in range(26):
            s=i/26
            root=body(.84+s*.11,sign*.85)
            tip=(8.40+sign*(.2+.82*s),24.65+.81*s,8.36+sign*(.18+.76*s))
            m.rod('Copper tail filaments',copper[i%6],root,tip,.015,6)
    for y in (21.2,23.6):
        m.rod('Fish suspension cable','#aeb1ac',(8.7,y,9.26),(8.7,y,18.14),.009,8)


def build():
    m=Model((-1565.192,-7865.238,3.285),(15.598,55.964))
    tile_floor(m,.75,35,1.0,56.7,(172,172,166),'Sardinian gray granite')
    tile_floor(m,35,58,17,41,(160,161,157),'Elevator hall granite')
    facade(m,1,1,56.7,18.25,(7.4,33.6,49.8))
    for y in (1,56.7):
        for x in np.arange(1,18,2.05):
            m.box('Return glazing frames','#829096',x,y-.045,0,.105,.22,18.25)
        for z in (3.15,6.5,10,14,18.1):
            m.box('Return transom','#829096',1,y-.045,z,17,.14,.08)
    m.box('High perimeter ceiling','#b6b8b4',.8,1,18.25,34.5,55.7,.26)
    for y in np.arange(1.1,56.6,2.45):
        m.box('Perimeter ceiling channel','#939b9b',1,y,18.22,10,.024,.03)
    for y in np.arange(8.95,47,2):
        m.box('Stretched luminous ceiling','#f6eee0',10.9,y,8.14,24.05,1.83,.15)
        m.box('Ceiling satin shadow rib','#9e9686',10.85,y-.14,8.08,24.13,.15,.21)
        for x in np.arange(12.3,34,3.7):
            m.rod('Recessed ceiling downlight','#fffae7',(x,y-.063,8.066),(x,y-.063,8.09),.055,14)
    m.box('Satin soffit fascia','#aca79d',10.67,9,8.04,.21,38,.66)
    for y, direction in [(9,1),(47,-1)]:
        for x in np.arange(11,35,1.32):
            m.box('SEFAR laminated glass wall panel',
                  m.rng.choice(('#b0aaa0','#b7b0a4','#b3aea6','#a9a59e')),
                  x,y-.12,0,min(1.30,35-x),.23,8.07)
        m.box('Dark wall plinth','#4d5154',10.8,y-.16,.015,24.2,.30,.14)
    # The mural wall occupies the south return of the hall.
    m.box('Mural backing wall','#a8a39b',5,8.71,0,17.2,.27,7.93)
    joystick(m)
    fish(m)
    for y in (17,41):
        for x in (31.4,38.2):
            m.box('Brushed metal structural pier','#a6a49d',x-.69,y-.67,0,1.38,1.34,8.12)
            m.box('Pier black reveal','#35383b',x-.73,y-.71,0,1.46,1.42,.11)
    m.box('Reception recessed toe','#24292b',23.2,21.6,.025,3.22,13.9,.14)
    m.box('Long black reception counter','#252a2c',22.98,21.4,.15,3.60,14.3,.88)
    m.box('Reception polished rim','#6c6c66',22.95,21.35,1.03,3.66,14.4,.047)
    m.box('Backlit white onyx reception screen','#f1ddba',24.44,22.0,1.08,.22,13.10,.49)
    for y in np.arange(22.1,35.1,.63):
        m.box('Onyx stone joints','#c8b69b',24.435,y,1.085,.012,.01,.47)
    for y in (23.2,26.5,29.8,33.1):
        m.box('Reception terminal','#343a3d',24.93,y,1.08,.36,.60,.06)
        m.box('Reception display','#515b5c',25.12,y+.02,1.14,.05,.55,.36)
        m.rod('Task chair base','#4e4f4e',(25.87,y+.29,.04),(25.87,y+.29,.55),.075)
        m.box('Task chair seat','#282c2f',25.61,y,.51,.54,.56,.10)
        m.box('Task chair back','#303436',26.04,y,.60,.09,.56,.51)
    turnstiles(m,34,(19.1,20.5,36.8,38.2))
    for y in (17,24.2,33.8,41):
        for x in np.arange(35.5,57.5,1.86):
            m.box('Black elevator bank wall','#2c3032',x,y-.12,0,1.84,.24,3.67)
    for y,side in [(17,1),(24.2,-1),(33.8,1),(41,-1)]:
        for x in np.arange(39,56,2.13):
            elevator(m,x,y,side,'#696c6a')
    m.box('Elevator bank end wall','#393c3b',57.85,17,0,.15,24,4.3)
    m.box('Elevator bank ceiling','#c6c4b9',35,17,3.69,23,24,.2)
    for y in (18,23.1,34.9,40):
        m.box('Elevator linear light','#fff4dc',35,y,3.66,22.8,.075,.03)
    m.write(HERE,'wtc3',[
        ('Greenwich entry · reception and luminous ceiling',(3.8,31.5,1.66),(26,28.7,4.0),82),
        ('Gehry copper fish and Rosenquist mural',(4.8,33,1.65),(10.0,19.1,5.6),86),
        ('Rosenquist mural from reception approach',(17.4,21,1.72),(15.0,9.05,3.8),74),
        ('Reception and elevator procession',(28.5,39.4,1.65),(44,38.2,2.2),74),
    ])


if __name__=='__main__':
    build()
