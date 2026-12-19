"""Generate the Schwarzman Building public interiors. Run from Manhattan/."""
from collections import defaultdict
from math import cos, pi, sin, sqrt
from pathlib import Path
import random
import sqlite3
from collections import Counter
import sys

import numpy as np
import orjson
import shapely

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))


rng = random.Random(476)
MARBLE = '#ddd3bc'
STONE = '#c6b393'
OAK = '#724024'
WOOD = '#8a522a'
DARK = '#482918'
GOLD = '#ba8b48'
BRONZE = '#79542e'
groups = defaultdict(lambda: [[], []])
chunks = []
room = ''


def mesh(label, color, vertices, triangles):
    key = (f'NYPL | {room} | {label}', color)
    points, faces = groups[key]
    if len(points) + len(vertices) > 23000:
        chunks.append((key, points, faces))
        points, faces = groups[key] = ([], [])
    offset = len(points)
    points.extend(vertices)
    faces.extend((a + offset, b + offset, c + offset) for a, b, c in triangles)


def quad(label, color, a, b, c, d):
    mesh(label, color, [a,b,c,d], [(0,1,2),(0,2,3)])


def box(label, color, x, y, z, dx, dy, dz):
    xa, xb = x-dx/2, x+dx/2
    ya, yb = y-dy/2, y+dy/2
    zz = z+dz
    v = [(xa,ya,z),(xb,ya,z),(xb,yb,z),(xa,yb,z),
         (xa,ya,zz),(xb,ya,zz),(xb,yb,zz),(xa,yb,zz)]
    faces = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    mesh(label, color, v, [(a,b,c) for a,b,c,d in faces]+[(a,c,d) for a,b,c,d in faces])


def tube(label, color, a, b, radius, end=None, sides=8):
    a, b = np.array(a), np.array(b)
    direction = b-a
    direction /= np.linalg.norm(direction)
    axis = (0,0,1) if abs(direction[2]) < .9 else (1,0,0)
    u = np.cross(direction, axis)
    u /= np.linalg.norm(u)
    v = np.cross(direction, u)
    vectors = [cos(i*2*pi/sides)*u + sin(i*2*pi/sides)*v for i in range(sides)]
    points = [a+radius*d for d in vectors]+[b+(radius if end is None else end)*d for d in vectors]
    faces = []
    for i in range(sides):
        j = (i+1)%sides
        faces.extend(((i,j,j+sides),(i,j+sides,i+sides)))
    faces.extend((0,i+1,i) for i in range(1,sides-1))
    faces.extend((sides,sides+i,sides+i+1) for i in range(1,sides-1))
    mesh(label, color, points, faces)


def post(label, color, x, y, z, height, radius, cap=None, sides=8):
    tube(label, color, (x,y,z),(x,y,z+height),radius,cap,sides)


def frame(label, color, x, y, z, dx, dy, width, height):
    for s in (-1,1):
        box(label,color,x,y+s*(dy-width)/2,z,dx,width,height)
        box(label,color,x+s*(dx-width)/2,y,z,width,dy-2*width,height)


def orb(label, color, x, y, z, r, sides=8):
    angles = [i*2*pi/sides for i in range(sides)]
    points = [(x,y,z-r),(x,y,z+r)]
    for h in (-.5,.5):
        points.extend((x+r*.866*cos(a),y+r*.866*sin(a),z+r*h) for a in angles)
    faces = []
    for i in range(sides):
        a,b = 2+i,2+(i+1)%sides
        faces.extend([(0,b,a),(a,b,b+sides),(a,b+sides,a+sides),(1,a+sides,b+sides)])
    mesh(label,color,points,faces)


def facade(label, axis, fixed, lo, hi, z, top, openings, color=STONE, depth=.26):
    """Wall with genuine arched openings and solid spandrels."""
    def p(u, d, h):
        return (u,d,h) if axis == 'x' else (d,u,h)

    def block(center, bottom, width, height, across=fixed):
        if width > .001 and height > .001:
            dims = (width,depth) if axis == 'x' else (depth,width)
            box(label,color,*p(center,across,bottom),*dims,height)

    cursor = lo
    for center,width,sill,spring,rise in sorted(openings):
        a,b = center-width/2,center+width/2
        block((cursor+a)/2,z,a-cursor,top-z)
        block(center,z,width,sill-z)
        if rise:
            profile = [(center+width/2*cos(i*pi/16),spring+rise*sin(i*pi/16)) for i in range(16,-1,-1)]
            for (x1,h1),(x2,h2) in zip(profile,profile[1:]):
                for off in (-depth/2,depth/2):
                    # Double-sided wall faces, even in back-face culled viewers.
                    pts = [p(x1,fixed+off,h1),p(x2,fixed+off,h2),p(x2,fixed+off,top),p(x1,fixed+off,top)]
                    quad(label,color,*(pts if (off<0)==(axis=='x') else pts[::-1]))
                quad(label,color,p(x1,fixed-depth/2,h1),p(x1,fixed+depth/2,h1),
                     p(x2,fixed+depth/2,h2),p(x2,fixed-depth/2,h2))
        else:
            block(center,spring,width,top-spring)
        cursor=b
    block((cursor+hi)/2,z,hi-cursor,top-z)


def arch_trim(label, axis, center, y, bottom, spring, width, rise, color=MARBLE, step=.25):
    def p(s,h):
        return (s,y,h) if axis=='x' else (y,s,h)
    for sign in (-1,1):
        u=center+sign*(width/2+step/2)
        tube(label,color,p(u,bottom),p(u,spring),step*.54,sides=8)
    for j in range(16):
        a,b=j*pi/16,(j+1)*pi/16
        points=[p(center+r*cos(t),spring+q*sin(t)) for r,q,t in
                [(width/2,rise,a),(width/2+step,rise+step,a),
                 (width/2+step,rise+step,b),(width/2,rise,b)]]
        quad(label,color,*points)
        quad(label,color,*points[::-1])
    tube(label,color,p(center,spring+rise-.06),p(center,spring+rise+step+.18),step*.46)


def window(axis, x, y, sill, spring, width, rise, inward, blind=False):
    def p(s,h,d=0):
        return (x+s,y+d,h) if axis=='x' else (x+d,y+s,h)
    trim_axis = y+inward*.18 if axis=='x' else x+inward*.18
    arch_trim('Carved window surrounds',axis,x if axis=='x' else y,trim_axis,sill,spring,width,rise)
    profile=[p(width/2*cos(i*pi/20),spring+rise*sin(i*pi/20)) for i in range(21)]
    hue='#a5967d' if blind else '#8eb2bf'
    quad('Blind arches' if blind else 'Daylight glazing',hue,p(-width/2,sill),p(width/2,sill),profile[0],profile[-1])
    quad('Blind arches' if blind else 'Daylight glazing',hue,profile[-1],profile[0],p(width/2,sill),p(-width/2,sill))
    label='Bronze window frames'
    mesh('Daylight glazing' if not blind else 'Blind arches',hue,[p(0,spring),*profile],
         [(0,i,i+1) for i in range(1,21)]+[(0,i+1,i) for i in range(1,21)])
    if blind:
        return
    for s in np.linspace(-width/2,width/2,7):
        h=spring+rise*sqrt(max(0,1-(2*s/width)**2))
        tube(label,BRONZE,p(s,sill,inward*.04),p(s,h,inward*.04),.028)
    for h in np.linspace(sill,spring,5):
        tube(label,BRONZE,p(-width/2,h,inward*.04),p(width/2,h,inward*.04),.030)
    for h in (spring+rise*.36,spring+rise*.71):
        s=width/2*sqrt(1-((h-spring)/rise)**2)
        tube(label,BRONZE,p(-s,h,inward*.04),p(s,h,inward*.04),.029)


BOOK_COLORS = ['#534139','#67533a','#796742','#997548','#4d5350','#554044',
               '#864e3a','#32454a','#a08a60','#b7a27a','#344e49','#684832']


def shelf(axis, fixed, start, stop, z, inward, high=True, tiers=5):
    label='Oak casework'
    def piece(color,u,offset,h,du,depth,height,tag=label):
        x,y,dx,dy=(u,fixed+inward*offset,du,depth) if axis=='x' else (fixed+inward*offset,u,depth,du)
        box(tag,color,x,y,h,dx,dy,height)
    bays=max(1,round((stop-start)/1.46))
    width=(stop-start)/bays
    height=.40*tiers+.21
    for i in range(bays):
        a=start+i*width
        la,lb=a,a+width
        if axis=='x':
            points=[(la,fixed,z),(lb,fixed,z),(lb,fixed,z+height),(la,fixed,z+height)]
        else:
            points=[(fixed,la,z),(fixed,lb,z),(fixed,lb,z+height),(fixed,la,z+height)]
        quad(label,DARK,*(points if (axis=='x')==(inward<0) else points[::-1]))
        piece(OAK,a,.24,z,.105,.45,height)
        for row in range(tiers+1):
            h=z+.095+row*.4
            piece(WOOD,a+width/2,.24,h,width,.48,.062)
            if row==tiers:
                continue
            x=a+.13
            while x<a+width-.17:
                w=min(rng.uniform(.032,.096),a+width-.12-x)
                hbook=rng.uniform(.20,.327)
                offset=rng.uniform(.405,.455)
                color=rng.choice(BOOK_COLORS)
                def spine(center,depth,z0,width,height,material,label):
                    l,r=center-width/2,center+width/2
                    d=fixed+inward*depth
                    v=[(l,d,z0),(r,d,z0),(r,d,z0+height),(l,d,z0+height)]
                    if axis=='y':
                        v=[(yy,xx,zz) for xx,yy,zz in v]
                    if (axis=='x')==(inward>0):
                        v.reverse()
                    quad(label,material,*v)
                spine(x+w/2,offset,h+.065,w,hbook,color,'Reference volumes')
                if rng.random()<.085:
                    spine(x+w/2,offset+.002,h+.077+hbook*.66,w*.59,.011,'#b49763','Spine tooling')
                x+=w+rng.uniform(.003,.015)
    piece(OAK,stop,.24,z,.11,.47,height)
    if high:
        piece(WOOD,(start+stop)/2,.21,z+height,stop-start+.13,.53,.095)


def lamp(x,y,z):
    n='Bronze reading lamps'
    post(n,BRONZE,x,y,z,.037,.117,.092,sides=5)
    post(n,GOLD,x,y,z+.034,.308,.024,.020,sides=4)
    post(n,'#c99a4a',x,y,z+.326,.163,.165,.072,sides=16)
    post(n,'#fff1bf',x,y,z+.316,.01,.154,sides=12)
    post(n,BRONZE,x,y,z+.489,.018,.078,sides=12)


def chair(x,y,z,sign):
    box('Oak chairs',WOOD,x,y,z+.435,.43,.44,.058)
    box('Oak chairs',OAK,x+sign*.19,y,z+.76,.053,.41,.14)
    for dx in (-.172,.172):
        for dy in (-.169,.169):
            xx,yy=x+dx,y+dy
            height=.89 if dx*sign>0 else .455
            quad('Oak chairs',DARK,(xx-.028,yy,z),(xx+.028,yy,z),
                 (xx+.028,yy,z+height),(xx-.028,yy,z+height))
            quad('Oak chairs',OAK,(xx,yy+.028,z),(xx,yy-.028,z),
                 (xx,yy-.028,z+height),(xx,yy+.028,z+height))


def desk(x,y,z,length=6.6,count=4,chairs=True):
    label='Renaissance oak desks'
    box(label,DARK,x,y,z+.692,1.19,length-.12,.092)
    box(label,WOOD,x,y,z+.78,1.27,length,.052)
    frame('Desk edge inlay','#aa7745',x,y,z+.833,1.19,length-.1,.024,.006)
    for dy in (-length*.36,length*.36):
        box('Veined marble desk bases','#42483d',x,y+dy,z,.91,.33,.105)
        box(label,OAK,x,y+dy,z+.107,.52,.225,.56)
        box(label,WOOD,x,y+dy,z+.635,.79,.27,.075)
        for sign in (-1,1):
            post(label,WOOD,x+sign*.224,y+dy,z+.11,.51,.086,.039)
    for dy in np.linspace(-length*.36,length*.36,count):
        lamp(x,y+dy,z+.84)
    if chairs:
        for dy in np.linspace(-length*.42,length*.42,count+1):
            for sign in (-1,1):
                chair(x+sign*.90,y+dy,z,sign)


def chandelier(x,y,z,drop=6.1,scale=1):
    label='Four-tier bronze chandeliers'
    crown=z-drop
    for i in range(4):
        a=(i+.5)*pi/2
        tube(label,BRONZE,(x+.28*cos(a),y+.28*sin(a),z),
             (x+1.10*scale*cos(a),y+1.10*scale*sin(a),crown),.019,sides=4)
    post(label,BRONZE,x,y,crown-1.95*scale,2.06*scale,.051,.063,sides=5)
    for tier,(r,n) in enumerate(((1.24,24),(.93,18),(.62,12),(.31,8))):
        r*=scale
        cz=crown-tier*.51*scale
        for i in range(n):
            a,b=i*2*pi/n,(i+1)*2*pi/n
            ax,ay=x+r*cos(a),y+r*sin(a)
            bx,by=x+r*cos(b),y+r*sin(b)
            quad(label,BRONZE,(ax,ay,cz),(bx,by,cz),(bx,by,cz+.09),(ax,ay,cz+.09))
            quad(label,GOLD,(ax,ay,cz+.09),(bx,by,cz+.09),(bx,by,cz+.115),(ax,ay,cz+.115))
            rr=.071*scale
            points=[(ax,ay,cz-rr*2.05),(ax,ay,cz),
                    (ax-rr,ay,cz-rr),(ax,ay-rr,cz-rr),(ax+rr,ay,cz-rr),(ax,ay+rr,cz-rr)]
            mesh('Chandelier globes','#fff0c6',points,
                 [(0,(f-1)%4+2,f) for f in range(2,6)] +
                 [(1,f,(f-1)%4+2) for f in range(2,6)])
    orb(label,GOLD,x,y,crown-1.84*scale,.13*scale,6)


def rosette(x,y,z,r,color=GOLD):
    post('Ceiling rosettes',color,x,y,z-.014,.065,r*.24,sides=5)
    points=[(x,y,z-.02)]
    for i in range(16):
        a=i*pi/8
        radius=r*(.67 if i%2 else 1)
        points.append((x+radius*cos(a),y+radius*sin(a),z+.047))
    mesh('Ceiling rosettes',color,points,[(0,1+(i+1)%16,1+i) for i in range(16)])


def painted_sky(x,y,z,dx,dy,variant):
    """A low-relief color field inspired by the sky murals."""
    local_rng=np.random.default_rng(700+variant)
    centers=np.column_stack((local_rng.uniform(-.6,.6,28),local_rng.uniform(-.47,.48,28),
                            local_rng.uniform(.045,.17,28),local_rng.uniform(.030,.135,28)))
    nx,ny=max(30,int(dx*2.1)),max(24,int(dy*2.1))
    xx,yy=np.meshgrid(np.linspace(-.5,.5,nx+1),np.linspace(-.5,.5,ny+1))
    u=(xx[1:,1:]+xx[:-1,:-1])/2
    v=(yy[1:,1:]+yy[:-1,:-1])/2
    uu=u+.014*np.sin(42*v+16*u)+.007*np.cos(107*v)
    vv=v+.016*np.sin(36*u-12*v)+.006*np.cos(115*u)
    clouds=np.zeros_like(u)
    for cx,cy,sx,sy in centers:
        clouds=np.maximum(clouds,np.exp(-(((uu-cx)/sx)**2+((vv-cy)/sy)**2)))
    cloud=np.clip((clouds-.16)*1.57,0,1)
    light=np.clip(.65+.55*np.cos(11*u-6*v)+.14*np.sin(51*u+12*v),0,1)
    sky=np.array([98,143,167])+np.clip(.5+v,0,1)[...,None]*np.array([28,26,17])
    target=np.array([160,158,163])+light[...,None]*np.array([83,66,40])
    rgb=(np.clip(sky*(1-cloud[...,None])+target*cloud[...,None],0,255)/8).astype(int)*8
    for i in range(ny):
        for j in range(nx):
            color='#%02x%02x%02x'%tuple(rgb[i,j])
            a,b=x+xx[i,j]*dx,x+xx[i,j+1]*dx
            c,d=y+yy[i,j]*dy,y+yy[i+1,j]*dy
            quad('Painted sky panels',color,(a,d,z),(b,d,z),(b,c,z),(a,c,z))


def ceiling(lo,hi,south,north,z,panels):
    label='Polychrome plaster ceiling'
    dx,dy=hi-lo,north-south
    x,y=(lo+hi)/2,(south+north)/2
    # Sky meshes appear through actual openings in the surrounding plaster.
    box(label,'#503323',x,y,z+.11,dx,dy,.24)
    for margin,width,depth,color in ((.05,.38,.49,'#755038'),(.40,.21,.40,GOLD),
                                    (.69,.52,.32,'#5e492e'),(1.25,.13,.24,'#cf9d52')):
        frame(label,color,x,y,z-depth,dx-margin*2,dy-margin*2,width,depth+.12)
    for side in (-1,1):
        for u in np.arange(lo+1.4,hi-1,.57):
            box('Cornice dentils','#a57947',u,y+side*(dy/2-.37),z-.62,.14,.21,.18)
        for v in np.arange(south+1.4,north-1,.57):
            box('Cornice dentils','#a57947',x+side*(dx/2-.37),v,z-.62,.21,.14,.18)
    widths=[end-start for start,end in panels]
    for i,((start,end),span) in enumerate(zip(panels,widths)):
        mid=(start+end)/2
        inset=dy-9.5
        painted_sky(mid,y,z,span-1.22,inset-1.25,i+int(dx))
        for pad,w,h,color in ((0,.22,.20,'#462e24'),(.21,.26,.32,GOLD),(.48,.115,.22,'#e2ac60')):
            frame('Gilt mural surrounds',color,mid,y,z-h,span-2*pad,inset-2*pad,w,h+.10)
        for side in (-1,1):
            for u in np.arange(start+.42,end-.34,.43):
                box('Gilt bead and reel','#c9944b',u,y+side*(inset/2-.39),z-.37,.075,.10,.098)
            for u in np.linspace(start+.72,end-.72,max(2,round(span/2.35))):
                v=y+side*(inset/2+1.56)
                box(label,'#604630',u,v,z-.12,2.0,2.45,.23)
                frame(label,'#966439',u,v,z-.30,2.02,2.46,.17,.33)
                frame(label,'#c99650',u,v,z-.22,1.70,2.13,.07,.31)
                frame(label,'#4e5750',u,v,z-.15,1.55,1.96,.18,.15)
                rosette(u,v,z-.21,.32)
                for sign in (-1,1):
                    rosette(u+sign*.50,v+sign*.68,z-.20,.15,'#a8773d')
    for u in [lo+2.7,hi-2.7]+[(panels[i][1]+panels[i+1][0])/2 for i in range(len(panels)-1)]:
        for v in np.linspace(south+4.55,north-4.55,5):
            frame(label,GOLD,u,v,z-.29,1.95,2.28,.14,.37)
            box(label,'#5e4837',u,v,z-.1,1.65,1.98,.22)
            rosette(u,v,z-.2,.36)
            if abs(v-y)<.2:
                post('Circular ceiling grilles','#392a21',u,v,z-.32,.045,.66,sides=20)
                for d in np.linspace(-.52,.52,8):
                    ll=sqrt(.60**2-d*d)
                    box('Circular ceiling grilles',BRONZE,u+d,v,z-.34,.035,2*ll,.025)
                    box('Circular ceiling grilles',BRONZE,u,v+d,z-.34,2*ll,.035,.025)


def quarry(lo,hi,ya,yb,z,aisle=-28.7,cross=True):
    box('Quarry-tile floor','#87523f',(lo+hi)/2,(ya+yb)/2,z-.20,hi-lo,yb-ya,.20)
    colors=['#87523c','#8a5139','#8a543b','#86503b']
    step=.2286*sqrt(2)
    for i,x in enumerate(np.arange(lo+step/2,hi-step/2,step/2)):
        for y in np.arange(ya+step/2+(i%2)*step/2,yb-step/2,step):
            r=step*.487
            quad('Diagonal terra-cotta tiles',rng.choice(colors),(x-r,y,z+.003),
                 (x,y-r,z+.003),(x+r,y,z+.003),(x,y+r,z+.003))
    frame('Cream marble floor borders',MARBLE,(lo+hi)/2,(ya+yb)/2,z+.007,hi-lo,yb-ya,.45,.018)
    for diff in (-1.43,1.43):
        box('Cream marble floor borders',MARBLE,(lo+hi)/2,aisle+diff,z+.009,hi-lo,.44,.018)
    if cross:
        for x in (-3.15,3.15):
            box('Cream marble floor borders',MARBLE,x,(ya+yb)/2,z+.009,.21,yb-ya,.018)


def gallery(axis,fixed,lo,hi,z,inward,doors=()):
    def b(color,u,d,h,w,depth,height,label='Oak gallery and balcony'):
        pos=(u,fixed+inward*d,w,depth) if axis=='x' else (fixed+inward*d,u,depth,w)
        x,y,dx,dy=pos
        box(label,color,x,y,h,dx,dy,height)
    intervals=[]
    cursor=lo
    for a,e in doors:
        intervals.append((cursor,a))
        cursor=e
    intervals.append((cursor,hi))
    for a,e in intervals:
        shelf(axis,fixed,a,e,z+.12,inward)
        b(MARBLE,(a+e)/2,.41,z,e-a,.84,.134,'Perimeter marble platforms')
        b(OAK,(a+e)/2,.45,z+2.43,e-a,.94,.27)
        if axis=='y' and room=='Rose Main Reading Room':
            shelf(axis,fixed,a+.68,e-.89,z+2.70,inward,tiers=4)
        else:
            shelf(axis,fixed,a,e,z+2.70,inward,tiers=4)
        b('#fff0bb',(a+e)/2,.68,z+2.39,e-a,.05,.05,'Shelf lights')
        b(BRONZE,(a+e)/2,.91,z+3.61,e-a,.065,.077,'Bronze balcony rails')
        b(GOLD,(a+e)/2,.91,z+2.79,e-a,.047,.044,'Bronze balcony rails')
        for i,u in enumerate(np.arange(a+.09,e-.05,.235)):
            xx,yy=(u,fixed+inward*.91) if axis=='x' else (fixed+inward*.91,u)
            d,e=(.026,0) if axis=='x' else (0,.026)
            points=[(xx-d,yy-e,z+2.79),(xx+d,yy+e,z+2.79),(xx+d,yy+e,z+3.63),(xx-d,yy-e,z+3.63)]
            quad('Bronze balcony rails',BRONZE,*points)
            quad('Bronze balcony rails',BRONZE,*points[::-1])
            if i%2==0:
                b(GOLD,u+.09,.91,z+3.13,.165,.032,.032,'Bronze balcony rails')
                b(BRONZE,u+.08,.91,z+3.13,.031,.036,.24,'Bronze balcony rails')
        for u in np.arange(a+.4,e-.28,1.5):
            dx,dy=(.22,.54) if axis=='x' else (.54,.22)
            x,y=(u,fixed+inward*.64) if axis=='x' else (fixed+inward*.64,u)
            box('Carved balcony brackets',DARK,x,y,z+2.22,dx,dy,.28)


def panel_desk(x,y,z,length):
    box('Carved delivery screens',OAK,x,y,z,length,1.0,.96)
    box('Carved screen counter',WOOD,x,y,z+.96,length+.26,1.19,.13)
    for u in np.arange(x-length/2+.6,x+length/2-.4,1.14):
        box('Carved oak panels',WOOD,u,y,z+.14,.83,1.035,.61)
        for side in (-1,1):
            post('Fluted screen colonnade',WOOD,u-.49,y+side*.41,z+1.09,1.42,.090,.072)
            arch_trim('Carved oak arcades','x',u,y+side*.41,z+1.16,z+2.08,.79,.39,WOOD,.077)
    box('Cresting and entablature',DARK,x,y,z+2.58,length+.19,.99,.15)
    box('Cresting and entablature',WOOD,x,y,z+2.72,length+.35,1.09,.09)
    for side in (-1,1):
        for u in np.arange(x-length/2,x+length/2,.31):
            orb('Carved acorn cresting',WOOD,u,y+side*.45,z+2.79,.065,6)
        tube('Delivery desk clock',GOLD,(x,y+side*.52,z+2.85),(x,y+side*.59,z+2.85),.32,sides=20)
        tube('Delivery desk clock face','#ded3a8',(x,y+side*.595,z+2.85),(x,y+side*.61,z+2.85),.26,sides=20)
        tube('Clock hands',DARK,(x,y+side*.62,z+2.85),(x+.14,y+side*.62,z+2.98),.011)
        tube('Clock hands',DARK,(x,y+side*.62,z+2.85),(x-.04,y+side*.62,z+3.06),.010)


def endwall(x,d,y,z):
    # The sightline down the center aisle terminates at a blind arch over paired doors.
    def b(label,c,u,h,w,t,depth):
        box(label,c,x+d*depth,y+u,z+h,.075,w,t)
    for row in range(28):
        h=4.30+row*.355
        for col in range(-9,10):
            u=(col+(row%2)*.5)*1.25
            if abs(u)>11.35:continue
            shade=['#c5b393','#c2af8f','#cbb999','#cbb596'][(row*11+col*7+col*row)%4]
            left,right=max(-11.35,u-.612),min(11.35,u+.612)
            if right-left>.05:
                b('Caen ashlar',shade,(left+right)/2,h,right-left,.34,.16)
    for i in [-1,1]:
        b('Dark oak paired leaves','#412818',i*.71,0,1.413,3.02,.015)
        for h in [.37,1.65]:
            b('Recessed door panels','#301f15',i*.71,h,1.1,1.07,.062)
            b('Oak door panels','#593425',i*.71,h+.052,.99,.96,.078)
        b('Brass door furniture','#d7b572',i*.15,1.03,.069,.5,.125)
        b('Marble portal',MARBLE,i*1.51,0,.22,3.26,.25)
        for u,w in [(1.80,.26),(2.11,.115)]:
            b('Oak portal moldings',DARK,i*u,0,w,3.72,.33)
        for u in [2.63,5.9]:
            b('Engaged pilasters','#c4af8e',i*u,4.13,.51,9.67 if u>4 else 4.06,.25)
            for h in [7.96,8.12] if u<4 else [13.46,13.64]:
                b('Impost courses','#d3be9d',i*u,h,.72,.12,.32)
        for offset,diam in [(0,.086),(.19,.047)]:
            tube('Raking pediment',WOOD,(x+.46*d,y+2.25*i,z+3.65+offset),
                 (x+.46*d,y,z+4.47+offset),diam,sides=8)
    b('Portal head',MARBLE,0,3.01,3.25,.25,.26)
    b('Entablature',DARK,0,3.27,4.12,.38,.37)
    b('Pediment base',WOOD,0,3.65,4.51,.105,.44)
    for u in np.arange(-1.98,2.0,.115):
        b('Pediment dentils',WOOD,u,3.55,.065,.085,.45)
    for radius,depth,r in [(2.45,.24,.12),(2.67,.27,.094),(2.85,.29,.048)]:
        def pt(t):
            return (x+depth*d,y+radius*cos(t),z+8.18+radius*sin(t))
        for a in range(48):
            tube('Blind arch concentric courses','#bba787',pt(pi*a/48),pt(pi*(a+1)/48),r,sides=6)
    b('Carved keystone','#cdb791',0,10.46,.42,.76,.37)
    b('Keystone capital',MARBLE,0,11.12,.58,.16,.39)


def rose(z):
    global room
    room='Rose Main Reading Room'
    lo,hi=-297*.3048/2,297*.3048/2
    ya,yb=-40.60,-40.60+78*.3048
    top=z+52*.3048
    cy=(ya+yb)/2
    quarry(lo,hi,ya,yb,z,cy)
    west_bays=[-39.5,-30.3,-21.5,-12.4,0,12.4,21.5,30.3,39.5]
    east_bays=[-39.5,-30.3,-21.5,-8.3,0,8.3,21.5,30.3,39.5]
    for y,inward,bays in ((ya,1,west_bays),(yb,-1,east_bays)):
        openings=[(x,4.27,z+4.30,z+7.35,2.13) for x in bays]
        if y==yb:
            openings=[entry for entry in openings if entry[0] not in (-8.3,0,8.3)]
            openings.append((0,4.27,z,z+7.35,2.13))
        facade('Caen stone side walls','x',y,lo,hi,z,top,openings)
        for x in bays:
            if y==yb and x==0:
                for side in (-1,1):
                    box('Axial portal jambs',MARBLE,side*1.755,y,z,.76,.31,3.40)
                box('Axial portal lintel',MARBLE,0,y,z+3.40,4.27,.31,.9)
                arch_trim('Interior viewing window','x',0,y+.18*inward,z+4.30,z+7.35,4.27,2.13)
                for xx in (-1.42,-.71,0,.71,1.42):
                    hh=z+7.35+2.13*sqrt(1-(xx/2.135)**2)
                    tube('Interior window bronze mullions',BRONZE,(xx,y,z+4.30),(xx,y,hh),.033,sides=6)
                for h in (z+4.31,z+5.30,z+6.29,z+7.35,z+8.35):
                    w=2.135*sqrt(1-(max(0,h-z-7.35)/2.13)**2)
                    tube('Interior window bronze mullions',BRONZE,(-w,y,h),(w,y,h),.030,sides=6)
            else:
                window('x',x,y,z+4.30,z+7.35,4.27,2.13,inward,y==yb and abs(x)==8.3)
        gallery('x',y,lo+.65,hi-.65,z,inward,[(-1.65,1.65)] if y==yb else [])
        box('Stone entablature',MARBLE,0,y+.24*inward,top-1.27,hi-lo,.59,.25)
        box('Stone frieze',STONE,0,y+.37*inward,top-.93,hi-lo,.72,.32)
        for x in np.arange(lo+.35,hi,.59):
            box('Foliated cornice brackets','#a59372',x,y+inward*.64,top-.94,.21,.35,.16)
        for x in [-44,-35,-26,-17,-8,0,8,17,26,35,44]:
            box('Ashlar piers',STONE,x,y+.22*inward,z+4.24,.60,.28,10.2)
    for x,inward in ((lo,1),(hi,-1)):
        facade('Caen stone end walls','y',x,ya,yb,z,top,[(cy,2.9,z,z+3.10,0)])
        endwall(x,inward,cy,z)
        gallery('y',x,ya+.65,yb-.65,z,inward,[(cy-1.65,cy+1.65)])
        for s in (-1,1):
            box('Oak doorway paneling',WOOD,x+inward*.24,cy+s*1.64,z,.46,.34,3.36)
        box('Doorway entablatures',WOOD,x+inward*.24,cy,z+3.10,.50,3.77,.41)
    ceiling(lo,hi,ya,yb,top,[(-41.5,-14.5),(-12.35,12.35),(14.5,41.5)])
    for x in [-39.5,-30.3,-21.5,-12.4,0,12.4,21.5,30.3,39.5]:
        for y in (cy-5.2,cy+5.2):
            chandelier(x,y,top,6.15)
    for sign in (-1,1):
        for x in np.linspace(5.8,40.9,16):
            for y in (cy-4.97,cy+4.97):
                desk(sign*x,y,z)
    # The entrance stays on axis from the Catalog Room into both halves.
    for x in (-1.60,1.60):
        panel_desk(x,ya+4.9,z,2.80)
        panel_desk(x,ya+8.6,z,2.80)
    for x in (-4.0,4.0):
        box('Oak bench and atlas stand',WOOD,x,cy-1,z+.43,1.70,.44,.11)
        box('Oak bench and atlas stand',OAK,x,cy-1.19,z+.48,1.68,.11,.41)
        for side in (-1,1):
            box('Oak bench and atlas stand',OAK,x+side*.66,cy-1,z,.12,.37,.46)


def catalog(z):
    global room
    room='Bill Blass Public Catalog Room'
    a=77*.3048/2
    ya=-40.60+78*.3048
    yb=ya+81*.3048
    cy=(ya+yb)/2
    top=z+52*.3048
    quarry(-a,a,ya,yb,z,cy,False)
    for y,s in ((ya,1),(yb,-1)):
        if y!=ya:
            facade('Catalog axial portals','x',y,-a,a,z,top,[(0,2.75,z,z+3.40,0)])
        if s<0:
            arch_trim('Carved axial portal','x',0,y+s*.21,z,z+2.76,2.70,.64,WOOD,.22)
        gallery('x',y,-a+.47,a-.47,z,s,[(-1.65,1.65)])
    for x,inward in ((-a,1),(a,-1)):
        bays=[ya+4.8,cy,yb-4.8]
        facade('Caen stone walls','y',x,ya,yb,z,top,[(y,4.27,z+4.32,z+7.35,2.13) for y in bays])
        for y in bays:
            window('y',x,y,z+4.32,z+7.35,4.27,2.13,inward)
        gallery('y',x,ya+.50,yb-.50,z,inward)
    ceiling(-a,a,ya,yb,top,[(-7.67,7.67)])
    for x in (-4.8,4.8):
        for y in (cy-5.3,cy+5.3):
            chandelier(x,y,top,5.6,.85)
    for x in (-8.5,-5.6,-2.7,2.7,5.6,8.5):
        desk(x,cy+.1,z,8.1,3,False)
    panel_desk(4.7,cy-6.3,z,9.1)


def vault(x0,x1,y0,y1,spring,rise,axis,color,coffers=True,groins=False):
    """Segmental barrel with optional transverse vault penetrations."""
    label='Carved barrel vault'
    def p(u,v,h):
        return (u,v,h) if axis=='x' else (v,u,h)
    lo,hi,la,lb=(x0,x1,y0,y1) if axis=='x' else (y0,y1,x0,x1)
    center=(la+lb)/2
    def height(u,v):
        base=spring+rise*sqrt(max(0,1-((v-center)/(lb-la)*2)**2))
        if groins:
            for offset in (-7.05,0,7.05):
                t=abs(u-offset)/2.52
                if t<1:
                    base=max(base,spring+(rise-.58)*sqrt(1-t*t))
        return base
    spans=np.linspace(lo,hi,max(22,round((hi-lo)*2)))
    across=np.linspace(la,lb,23)
    for u,v in zip(spans,spans[1:]):
        for a,b in zip(across,across[1:]):
            points=[p(e,f,height(e,f)) for e,f in ((u,a),(u,b),(v,b),(v,a))]
            quad(label,color,*(points if axis=='x' else points[::-1]))
    if not coffers:
        return
    for u in np.arange(lo+.95,hi-.52,1.48):
        for v in np.linspace(la+.72,lb-.72,7):
            corners=[p(s,t,height(s,t)-.075) for s,t in
                     ((u-.55,v-.36),(u+.55,v-.36),(u+.55,v+.36),(u-.55,v+.36))]
            for a,b in zip(corners,corners[1:]+corners[:1]):
                tube('Vault coffer mouldings',color,a,b,.059,sides=4)
            x,y,h=p(u,v,height(u,v)-.17)
            rosette(x,y,h,.125,MARBLE if groins else GOLD)


def stair(x,y,z,width,run,rise,count,axis,sign):
    """Stair flight with one continuous soffit and stepped stone treads."""
    def p(a,b,h):
        return (x+sign*a,y+b,h) if axis=='x' else (x+b,y+sign*a,h)
    depth=run/count
    for i in range(count):
        px,py,h=p((i+.5)*depth,0,z+(i+1)*rise/count)
        dx,dy=(depth+.014,width) if axis=='x' else (width,depth+.014)
        box('Marble stair treads',MARBLE,px,py,h-.22,dx,dy,.22)
    for s in (-1,1):
        a=p(0,s*(width/2-.11),z+1)
        b=p(run,s*(width/2-.11),z+rise+1)
        tube('Carved stone handrails',MARBLE,a,b,.10,sides=8)
        for i in range(count+1):
            t=i/count
            xx,yy,zz=p(run*t,s*(width/2-.11),z+rise*t)
            post('Stone stair balusters',MARBLE,xx,yy,zz,.98,.050,.067,sides=5)
        a,b=p(0,s*width/2,z-.27),p(run,s*width/2,z+rise-.24)
        tube('Marble stair stringers',STONE,a,b,.155,sides=6)
    a,b,c,d=[p(w,s,z+h) for w,s,h in
             ((0,-width/2,-.27),(run,-width/2,rise-.26),
              (run,width/2,rise-.26),(0,width/2,-.27))]
    quad('Stone stair soffit',STONE,a,b,c,d)
    quad('Stone stair soffit',STONE,d,c,b,a)


def astor(z,z2,z3):
    global room
    room='Astor Hall'
    a=70*.3048/2
    ya,yb=24.07,24.07+44*.3048
    cy=(ya+yb)/2
    spring=z+6.49
    top=z+34*.3048
    box('Vermont Danby floor',MARBLE,0,cy,z-.20,2*a,yb-ya,.20)
    for x in np.arange(-a+.60,a,1.03):
        box('Marble paving joints','#c2b7a1',x,cy,z+.004,.018,yb-ya,.006)
    for y in np.arange(ya+.51,yb,1.03):
        box('Marble paving joints','#c2b7a1',0,y,z+.004,2*a,.02,.006)
    for y,s in ((ya,1),(yb,-1)):
        portals=[(x,4.76,z,z+4.0,2.34) for x in (-7.05,0,7.05)]
        facade('Vermont Danby marble arcades','x',y,-a,a,z,spring+.07,portals,MARBLE)
        for x in (-7.05,0,7.05):
            arch_trim('Marble voussoir mouldings','x',x,y+.19*s,z,z+4,4.76,2.34,MARBLE,.22)
            for off in (-2.71,2.71):
                post('Marble engaged columns','#e4dbc4',x+off,y+.21*s,z+.18,3.64,.245,.205,12)
                box('Marble capital and plinth',MARBLE,x+off,y+.21*s,z,.62,.59,.17)
                box('Marble capital and plinth',MARBLE,x+off,y+.21*s,z+3.73,.57,.58,.23)
    for x,sign in ((-a,-1),(a,1)):
        facade('End arcade and stairs','y',x,ya,yb,z,top-.79,
               [(cy+3.0,3.75,z,z+3.90,1.67),(cy-3.0,3.61,z,z+4.05,1.66)],MARBLE)
        arch_trim('Twin stair portals','y',cy+3,x-.21*sign,z,z+3.9,3.75,1.67)
        arch_trim('Twin stair portals','y',cy-3,x-.21*sign,z,z+4.05,3.61,1.66)
    vault(-a,a,ya,yb,spring,top-spring,'x','#d2c6ae',groins=True)
    for x in (-7.05,0,7.05):
        post('Hanging entrance lanterns',BRONZE,x,cy,z+6.30,3.50,.027)
        post('Hanging entrance lanterns','#dfc497',x,cy,z+5.59,.74,.23,.28,8)
        post('Hanging entrance lanterns',BRONZE,x,cy,z+5.52,.11,.30,.29,8)
    for sign in (-1,1):
        room='Twin marble staircases'
        stair(sign*a,cy+3.0,z,3.5,6.3,2.55,15,'x',sign)
        box('Stone stair landings',MARBLE,sign*(a+7.9),cy+3,z+2.32,3.36,3.62,.23)
        stair(sign*(a+7.9),cy+1.2,z+2.55,3.36,9.35,z2-z-2.55,20,'y',-1)
        box('Stone stair landings',MARBLE,sign*(a+7.9),cy-9.45,z2-.24,3.48,2.65,.24)
        mid=z2+(z3-z2)/2
        box('Second-floor turning corridor',MARBLE,sign*(a+7.9),18.00,z2-.23,3.43,6.2,.23)
        stair(sign*(a+7.9),15.9,z2,3.4,8.8,mid-z2,21,'x',sign)
        box('Marble half landing',MARBLE,sign*(a+18.35),13.96,mid-.23,3.4,7.36,.23)
        stair(sign*(a+16.7),12.05,mid,3.4,8.8,z3-mid,21,'x',-sign)
        box('Third-floor stair landing',MARBLE,sign*(a+3.85),12.05,z3-.23,8.10,3.4,.23)
        # Open colonnaded second-floor overlook.
        if sign < 0:
            continue
        box('Second-floor Astor overlook',MARBLE,0,ya-.79,z2-.23,22.0,1.54,.23)
        for x in (-7.05,0,7.05):
            box('Second-floor marble balustrades',MARBLE,x,ya-.29,z2+.95,4.6,.16,.105)
            for j in np.linspace(-2.15,2.15,12):
                post('Second-floor marble balustrades',MARBLE,x+j,ya-.29,z2,.97,.071,.066)


def rotunda(z):
    global room
    room='McGraw Rotunda'
    a=11.8
    ya=-40.60+(78+81)*.3048
    yb=18.6
    cy=(ya+yb)/2
    box('Marble pavement',MARBLE,0,cy,z-.19,2*a,yb-ya,.19)
    frame('Pavement marble inlay','#59604e',0,cy,z+.003,2*a-.57,yb-ya-.65,.165,.017)
    for y,sign in ((ya,1),(yb,-1)):
        facade('Oak panelling','x',y,-a,a,z,z+5.74,[(0,2.75,z,z+3.40,0)],OAK)
        arch_trim('Central marble portals','x',0,y+.20*sign,z,z+3.4,2.75,1.25,MARBLE,.28)
        for x in (-8.5,-4.6,4.6,8.5):
            post('Paired Corinthian pilasters',WOOD,x,y+.21*sign,z+.45,4.4,.17,.142,12)
            box('Gilt Corinthian capitals',GOLD,x,y+.21*sign,z+4.72,.49,.39,.26)
        for x in (-6.55,6.55):
            box('Laning mural ground','#68524b',x,y+.19*sign,z+2.04,3.22,.07,2.40)
            arch_trim('Mural arches','x',x,y+.235*sign,z+1.86,z+4.38,3.34,.75,GOLD,.12)
            for k in range(15):
                px=x+rng.uniform(-1.27,1.27)
                pz=z+rng.uniform(2.10,3.88)
                box('Mural painted masses',rng.choice(['#795e43','#a47b54','#88796c','#53494b']),
                    px,y+.234*sign,pz,rng.uniform(.12,.50),.009,rng.uniform(.22,.57))
        box('Modillion cornice',WOOD,0,y+.25*sign,z+5.40,2*a,.48,.31)
    for x in (-a,a):
        facade('Stair landing surrounds','y',x,ya,yb,z,z+5.8,[(cy,4.4,z,z+3.5,1.7)],MARBLE)
        arch_trim('Arched stair portals','y',cy,x,z,z+3.5,4.4,1.7,MARBLE,.21)
    vault(-a,a,ya,yb,z+5.70,3.16,'x','#8c6850')
    painted_sky(0,cy,z+8.70,13.2,2.42,44)
    frame('Central mural gilt frame',GOLD,0,cy,z+8.59,13.54,2.53,.14,.20)


def secondary(name,x0,x1,y0,y1,z,height,kind,entry='south',entry_at=None):
    global room
    room=name
    x,y=(x0+x1)/2,(y0+y1)/2
    dx,dy=x1-x0,y1-y0
    color='#baad93' if kind!='gallery' else '#a89679'
    box('Floor','#a68160' if kind=='read' else MARBLE,x,y,z-.17,dx,dy,.17)
    frame('Floor perimeter inlay','#766556',x,y,z+.008,dx-.46,dy-.46,.095,.016)
    box('Ceiling',color,x,y,z+height,dx,dy,.17)
    for edge,fixed,a,b,normal in (('south',y0,x0,x1,1),('north',y1,x0,x1,-1),
                                    ('west',x0,y0,y1,1),('east',x1,y0,y1,-1)):
        u=(a+b)/2 if entry_at is None else entry_at
        axis='x' if edge in ('south','north') else 'y'
        opening=[(u,2.2,z,z+2.98,.45)] if edge==entry else []
        facade('Plan-derived perimeter walls',axis,fixed,a,b,z,z+height,opening,color)
        if opening:
            arch_trim('Door casing',axis,u,fixed+.16*normal,z,z+2.98,2.2,.45,MARBLE,.11)
        if edge==('north' if entry=='south' else 'south') and kind=='read':
            shelf(axis,fixed,a+.68,b-.68,z,normal,tiers=4)
    if kind=='read':
        for xx in np.linspace(x0+dx*.24,x1-dx*.24, max(2,int(dx/4))):
            if dy>5:
                desk(xx,y,z,min(dy*.65,5.1),3,True)
    elif kind in ('gallery','studio'):
        for xx in np.arange(x0+2.7,x1-2,3.8):
            for yy in np.arange(y0+2.6,y1-2.0,5.4):
                box('Indicative display cases',DARK,xx,yy,z,1.35,.82,.82)
                frame('Display case bronze frames',BRONZE,xx,yy,z+.82,1.35,.82,.045,.22)
                box('Display case tops','#a9987c',xx,yy,z+1.02,1.35,.82,.025)
    elif kind=='shop':
        for yy in np.arange(y0+2,y1-1.8,3.4):
            box('Retail display tables',WOOD,x,yy,z,2.5,.90,.88)
            for s in (-1,1):
                box('Café seating',DARK,x+s*dx*.22,yy,z,.71,.71,.73)
    elif kind=='event':
        for side in (-1,1):
            for xx in np.linspace(x0+dx*.18,x1-dx*.18,9):
                for yy in np.arange(y+side*.99,y+side*(dy/2-1.7),side*1.02):
                    chair(xx,yy,z,-1)
    # Pendants are generic in the rooms without a reliable fixture survey.
    for xx in np.linspace(x0+dx*.25,x1-dx*.25, max(2,int(dx/6))):
        post('Indicative pendant lighting',BRONZE,xx,y,z+height-.62,.63,.019)
        orb('Indicative pendant lighting','#e6d2a4',xx,y,z+height-.66,.18,8)


def public_rooms(base,z1,z2,z3):
    global room
    room='First-floor cross corridor and Gottesman vestibule'
    box('Marble circulation floor',MARBLE,0,20.48,z1-.17,113,7.18,.17)
    box('Gottesman vestibule floor',MARBLE,0,14.06,z1-.17,27.4,5.75,.17)
    for xx in (-7.05,0,7.05):
        box('Fifth Avenue entrance thresholds',MARBLE,xx,39.43,z1-.18,4.76,4.15,.18)
    for x in range(-50,51,5):
        frame('Corridor marble inlays','#a9967f',x,20.5,z1+.006,4.7,6.65,.063,.018)
        for y in (17.23,23.73):
            post('Corridor colonnade',MARBLE,x,y,z1,3.78,.21,.185,10)
    secondary('Gottesman Hall · Polonsky Treasures',-12.65,12.65,-11.9,11.25,z1,8.5,'gallery','north',0)
    secondary('Library Shop and Café',-37.9,-15.3,-12.2,10.8,z1,4.75,'shop','north')
    secondary('Wachenheim Gallery',-38.5,-15.3,11.7,16.6,z1,4.5,'gallery','north')
    secondary('DeWitt Wallace Periodical Room 108',-46.2,-21.4,25.0,35.8,z1,5.5,'read')
    secondary('Dorot Jewish Division 111',-56.7,-47.0,24.6,35.8,z1,5.5,'read')
    secondary('Ispahani–Bartos Gallery',15.6,37.6,11.7,16.6,z1,4.5,'gallery','north')
    secondary('Visitor Center 115',21.4,38.6,24.6,35.8,z1,4.85,'studio')
    secondary('Lionel Pincus and Princess Firyal Map Division 117',39.2,56.7,24.6,35.8,z1,5.0,'read')
    secondary('Milstein Family Reading Room · Picture Collection 119',38.7,56.4,4.4,16.7,z1,5.1,'read')
    secondary('Irma Milstein Study 120',38.7,49.4,-11.9,3.8,z1,4.6,'read')
    secondary('Milstein Division 121',47.1,56.7,-39.6,-13.2,z1,5.2,'read','north')
    secondary('Bartos Forum · event level',-12.7,12.7,-12.0,11.2,base+.18,3.05,'event','north')
    secondary('Celeste Auditorium · event level',-37.9,-15.3,-12.2,10.8,base+.18,3.0,'event','north')
    secondary('Vartan Gregorian Center · public-facing research rooms',-12.5,12.5,-12.0,9.8,z2,4.30,'read','north')
    secondary('Cullman Center 225',21.5,46.5,25.3,36.1,z2,4.8,'read')
    secondary('Edna Barnes Salomon Room 316',-17.85,17.85,18.66,35.8,z3,8.7,'gallery','south',0)
    secondary('Wallach Art and Architecture 300',-56.7,-45.37,-40.6,-16.85,z3,5.2,'read','east',-28.71)
    secondary('Brooke Russell Astor Reading Room 328',45.37,56.7,-40.6,-16.85,z3,5.2,'read','west',-28.71)
    secondary('Wallach Prints and Photographs 308',-45.7,-22.9,22.5,36.3,z3,5.1,'gallery')
    secondary('Rayner Special Collections · Pforzheimer and Berg',22.9,45.7,22.5,36.3,z3,5.1,'read')
    room='Third-floor public cross corridor'
    for x in (-33.85,33.85):
        box('Marble circulation floor',MARBLE,x,20.56,z3-.18,32.8,3.82,.18)


def registration():
    if "--published-control" in sys.argv:
        return (np.array([915.9592558,-3142.03364092]),np.array([.47515366,.87990283]),
                np.array([.87990283,-.47515366]),22.129,'blocks-17281')
    import relief
    db=HERE.parent/'Manhattan.sqlite'
    with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as con:
        row=con.execute("SELECT packet FROM geometry WHERE layer='blocks' AND name LIKE '%BIN 1034194%'").fetchone()
    layer,key,name,color,vertices,triangles=orjson.loads(row[0])
    xy=np.asarray(vertices)[:,:2]
    corners=np.asarray(shapely.MultiPoint(xy).minimum_rotated_rectangle.exterior.coords)[:4]
    origin=corners.mean(0)
    edges=np.roll(corners,-1,axis=0)-corners
    u=max(edges,key=np.linalg.norm)
    u=u/np.linalg.norm(u)*np.sign(u[1])
    v=np.array([u[1],-u[0]])
    relief.grid[:]=np.load(HERE.parent.parent/'grade.npy')
    fifth=origin+v*42
    grade=float(relief.elev(fifth[None,:])[0])
    return origin,u,v,grade,key


def main():
    origin,u,v,grade,key=registration()
    z1,z2,z3=grade+3.38,grade+9.70,grade+18.08
    rose(z3)
    catalog(z3)
    astor(z1,z2,z3)
    rotunda(z3)
    public_rooms(grade,z1,z2,z3)
    breakdown=Counter()
    for (name,color),points,faces in [*chunks,*((k,*v) for k,v in groups.items())]:
        breakdown[name.rsplit(" | ",1)[-1]]+=len(faces)
    print(breakdown.most_common(23),flush=True)
    triangles=records=0
    chunks.extend((k,*value) for k,value in groups.items())
    output=HERE/'nypl.jsonl'
    temp=output.with_suffix('.tmp')
    with temp.open('wb') as file:
        for (name,color),points,indices in chunks:
            if not indices:
                continue
            p=np.asarray(points,dtype=float)
            p[:,:2]=origin+p[:,0,None]*u+p[:,1,None]*v
            p=p.round(3)
            # Transform is reflected in plan. Flip winding for world Z-up.
            faces=np.asarray(indices,dtype=np.int32)[:,[0,2,1]]
            assert p.shape[0]<=30000 and np.isfinite(p).all()
            assert faces.min()>=0 and faces.max()<len(p)
            a,b,c=p[faces].transpose(1,0,2)
            normal=np.cross(b-a,c-a)
            faces=faces[(normal*normal).sum(1)>1e-12]
            if not len(faces):
                continue
            triangles+=len(faces)
            records+=1
            file.write(orjson.dumps([name,color,p,np.ascontiguousarray(faces)],
                                    option=orjson.OPT_SERIALIZE_NUMPY)+b'\n')
    if triangles>650000:
        temp.unlink()
        raise ValueError(f'{triangles:,} triangles exceed the 650,000 triangle cap')
    temp.replace(output)
    print(f'{records} records, {triangles:,} triangles, {output.stat().st_size:,} bytes')
    print(f'{key} origin {origin}, 42nd axis {u}, Fifth axis {v}, grade {grade:.3f}')
    for name,eye,target in [
        ('Rose South Hall',(-39,-28.71,z3+1.66),(-4,-28.71,z3+5.4)),
        ('Rose North Hall',(39,-28.71,z3+1.66),(4,-28.71,z3+5.3)),
        ('Rose ceiling',(-24,-28.71,z3+1.75),(-19,-28.71,z3+15.80)),
        ('Catalog',(0,4.45,z3+1.67),(-3,-11.6,z3+7.0)),
        ('McGraw',(0,17.6,z3+1.65),(0,8.1,z3+5.20)),
        ('Astor',(0,36.70,z1+1.64),(0,25.20,z1+5.25)),
        ('Gottesman',(0,10.2,z1+1.67),(0,-5,z1+2.4)),
        ('Salomon',(0,20.4,z3+1.65),(2,34.4,z3+4.5)),
    ]:
        def world(q):
            return np.r_[origin+q[0]*u+q[1]*v,q[2]].round(3).tolist()
        print(name,world(eye),world(target))


if __name__=='__main__':
    main()
