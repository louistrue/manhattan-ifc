"""Generate independent envelopes in the existing Manhattan registration."""
from collections import defaultdict
from math import pi, cos, sin, sqrt
from pathlib import Path
import numpy as np
import shapely as s
from shapely.geometry import Polygon, box as rect
import mapbox_earcut as ear
import orjson as j

def polys(g):
 if g.geom_type=='Polygon':
  if g.area>.01:yield s.orient_polygons(g)
 elif hasattr(g,'geoms'):
  for p in g.geoms:yield from polys(p)
def plane(p):
 rings=[np.asarray(r.coords)[:-1,:2] for r in [p.exterior,*p.interiors]]
 xy=np.concatenate(rings);ends=np.cumsum([len(a) for a in rings],dtype=np.uint32)
 return xy,ear.triangulate_float64(xy,ends).reshape(-1,3),ends

from probe import frame

OUT=Path(__file__).parent
STONE='#c6b9a6'
TRIM='#ded0b9'
BASE='#ab9b88'
ROOF='#747a75'
GLASS='#52646a'
BRONZE='#594e42'
GOTH='#ccc5b5'
SLATE='#667279'


class Mesh:
    def __init__(self, slug):
        self.slug=slug
        self.groups=defaultdict(lambda:([],[]))

    def add(self,n,c,v,t):
        points,faces=self.groups[n,c]
        faces.extend(np.asarray(t)+len(points))
        points.extend(v)

    def quad(self,n,c,*v):
        self.add(n,c,v,[(0,1,2),(0,2,3)])

    def sheet(self,n,c,p,point,reverse=False):
        for poly in polys(p):
            q,t,_=plane(poly)
            self.add(n,c,[point(float(a),float(b)) for a,b in q],t[:,::-1] if reverse else t)

    def cap(self,n,c,p,z,reverse=False):
        self.sheet(n,c,p,lambda a,b:(a,b,z),reverse)

    def slab(self,n,c,p,z0,z1):
        self.cap(n,c,p,z1)
        self.cap(n,c,p,z0,True)
        for poly in polys(p):
            for ring in (poly.exterior,*poly.interiors):
                q=list(ring.coords)
                for a,b in zip(q,q[1:]):
                    self.quad(n,c,(*a,z0),(*b,z0),(*b,z1),(*a,z1))

    def box(self,n,c,x0,x1,y0,y1,z0,z1):
        self.slab(n,c,rect(x0,y0,x1,y1),z0,z1)

    def facade(self,n,c,a,b,low,high,holes=(),depth=.45):
        dx,dy=np.subtract(b,a)
        length=np.hypot(dx,dy)
        if length<.015:return
        dx,dy=dx/length,dy/length
        profile=rect(0,low,length,high) if np.isscalar(high) else Polygon([(0,low),(length,low),*reversed(high)])
        p=profile.difference(s.union_all(holes))
        point=lambda u,z,d=0:(a[0]+dx*u-dy*d,a[1]+dy*u+dx*d,z)
        self.sheet(n,c,p,point)
        if depth:
            self.sheet(n,c,p,lambda u,z:point(u,z,depth),True)
            for poly in polys(p):
                for ring in (poly.exterior,*poly.interiors):
                    q=list(ring.coords)
                    for (u,z),(v,w) in zip(q,q[1:]):
                        self.quad(n,c,point(v,w),point(u,z),point(u,z,depth),point(v,w,depth))
        return point,profile

    def surround(self,n,c,point,p,w,d=-.08):
        self.sheet(n,c,p.buffer(w,join_style=2).difference(p),lambda u,z:point(u,z,d))

    def pane(self,n,point,p,divisions=3,d=.28):
        self.sheet(n,GLASS,p,lambda u,z:point(u,z,d))
        x0,z0,x1,z1=p.bounds
        for u in np.linspace(x0,x1,divisions+1)[1:-1]:
            self.sheet(n+' mullions',BRONZE,p.intersection(rect(u-.055,z0,u+.055,z1)),lambda u,z:point(u,z,d-.035))
        for z in np.arange(z0+1.5,z1,1.5):
            self.sheet(n+' transoms',BRONZE,p.intersection(rect(x0,z-.044,x1,z+.044)),lambda u,z:point(u,z,d-.035))

    def wall_loop(self,n,c,p,low,high,cut=None):
        for poly in polys(p):
            for ring in (poly.exterior,*poly.interiors):
                q=list(ring.coords)
                for a,b in zip(q,q[1:]):
                    self.facade(n,c,a,b,low,high,cut(a,b) if cut else ())

    def tower(self,n,c,x,y,levels,sides=12,phase=pi/4):
        angle=np.arange(sides)*2*pi/sides+phase
        v=[(x+r*cos(t),y+r*sin(t),z) for z,r in levels for t in angle]
        f=[(i,i+1,0) for i in range(1,sides-1)]
        for k in range(len(levels)-1):
            for i in range(sides):
                a=k*sides+i
                b=k*sides+(i+1)%sides
                f.extend(((a,b,b+sides),(a,b+sides,a+sides)))
        a=(len(levels)-1)*sides
        f.extend((a,a+i,a+i+1) for i in range(1,sides-1))
        self.add(n,c,v,f)

    def gable(self,n,c,x0,x1,y0,y1,eave,ridge,axis='x',clip=None):
        p=rect(x0,y0,x1,y1)
        if clip is not None:p=p.intersection(clip)
        if axis=='x':
            mid=(y0+y1)/2
            parts=[rect(x0,y0,x1,mid),rect(x0,mid,x1,y1)]
            z=lambda x,y:ridge-(ridge-eave)*abs(y-mid)/(mid-y0)
        else:
            mid=(x0+x1)/2
            parts=[rect(x0,y0,mid,y1),rect(mid,y0,x1,y1)]
            z=lambda x,y:ridge-(ridge-eave)*abs(x-mid)/(mid-x0)
        for part in parts:
            self.sheet(n,c,part.intersection(p),lambda x,y:(x,y,z(x,y)))
        return z

    def save(self):
        origin,a=frame(self.slug)
        with (OUT/(self.slug+'.jsonl')).open('wb') as f:
            for (n,c),(v,t) in self.groups.items():
                v=np.round(np.array(v)@a+origin,3)
                t=np.asarray(t)
                if not len(t):continue
                e=v[t[:,1:]]-v[t[:,0,None]]
                t=t[(np.cross(e[:,0],e[:,1])**2).sum(1)>1e-11]
                for i in range(0,len(t),8300):
                    ids,indices=np.unique(t[i:i+8300],return_inverse=True)
                    pts=v[ids]
                    f.write(j.dumps([n,c,pts,indices.reshape(-1,3)],option=j.OPT_SERIALIZE_NUMPY)+b'\n')


def arch(u,w,b,spring,r,pointed=False):
    xs=np.linspace(-1,1,25)
    h=lambda x:sqrt(max(0,1-abs(x))) if pointed else sqrt(max(0,1-x*x))
    return Polygon([(u-w/2,b),(u+w/2,b),*[(u+w*x/2,spring+r*h(x)) for x in xs[::-1]]])


def circle(x,y,r):
    return s.Point(x,y).buffer(r,quad_segs=16)


def gct():
    m=Mesh('gct')
    p=Polygon([(-42.56,-63),(43.27,-63),(43.27,-42.72),(45.66,-42.72),(45.66,23.89),(-45.66,23.89),(-45.66,-43),(-42.56,-43)])
    lip=s.union_all([
        rect(-47.27,-15.55,47.27,21.42),rect(-10.0,-43.55,10.0,-30.95),
        rect(-11.65,-32.1,11.65,-28.5),rect(-26.05,-29.15,26.05,-20.8),
        rect(-10,-21.05,10,-15.4),
    ])
    base=lip.buffer(.5,join_style=2)
    m.slab('Dining Concourse structural foundation',BASE,base,-5.80,-5.44)
    m.slab('Dining Concourse perimeter retaining walls',BASE,base.difference(lip.buffer(.08)),-5.44,-.79)
    m.slab('Dining Concourse structural cover at terminal setbacks',BASE,base.difference(p),-.38,-.13)
    # Separate roof over the Main Concourse, with broad shoulders above the galleries.
    high=rect(-45.66,-21,45.66,21.5)
    m.cap('Vanderbilt Hall and terminal wings roofing',ROOF,p.difference(high),32.7)
    m.gable('Main Concourse raised longitudinal roof',ROOF,*(-45.66,45.66,-21,21.5),35.2,43.2)
    for x,a,b in ((45.66,(45.66,-21),(45.66,21.5)),(-45.66,(-45.66,21.5),(-45.66,-21))):
        centers=[8.0,21,34]
        windows=[arch(u,8.6,8.15,25,5.0) for u in centers]
        point,_=m.facade('Concourse end triumphal bays',STONE,a,b,0,[(0,35.2),(21.25,43.2),(42.5,35.2)],windows)
        for opening in windows:
            m.surround('Concourse end arch surrounds',TRIM,point,opening,.43)
            m.pane('Concourse exterior end lights',point,opening)
    for y,a,b in ((-21,(-45.66,-21),(45.66,-21)),(21.5,(45.66,21.5),(-45.66,21.5))):
        m.facade('Concourse roof clerestory backing',STONE,a,b,32.7,35.2)
    # South wall and shoulders, open tall outer façade bays and central street threshold.
    archways=[arch(42.56,8.42,-.1,5.5,1.6)]
    upper=[arch(42.56+d,10.0,10.0,23.5,5.0) for d in (-18,0,18)]
    point,_=m.facade('42nd Street limestone front',STONE,(-42.56,-63),(43.27,-63),-1,34, [*archways,*upper])
    for opening in upper:
        m.surround('42nd Street triumphal arch stonework',TRIM,point,opening,.57)
        m.pane('42nd Street tall glazed arches',point,opening,4)
    m.surround('42nd Street entrance stonework',TRIM,point,archways[0],.31)
    for x in (-33,-26,-10,10,26,33):
        m.tower('42nd Street engaged columns',TRIM,x,-63.2,[(8.5,.80),(9.1,.80),(9.3,.62),(27,.50),(27.3,.80),(28,.80)])
    m.box('42nd Street entablature',TRIM,-42.84,43.56,-63.53,-62.29,30.2,31.15)
    m.box('42nd Street upper parapet',STONE,-42.56,43.27,-63.28,-62.58,32.7,34)
    m.box('Tiffany clock pedestal',STONE,-7.7,7.7,-63.85,-61.0,33.1,36.3)
    clock_frame=lambda u,z:(u,-64.0,z)
    m.sheet('Tiffany clock surround',TRIM,circle(0,37.8,2.4),lambda u,z:(u,-63.98,z))
    m.sheet('Tiffany clock enamel dial','#e7d9a7',circle(0,37.8,1.75),clock_frame)
    for i in range(12):
        t=i*pi/6
        u,z=1.47*sin(t),37.8+1.47*cos(t)
        m.sheet('Tiffany clock hour markers',BRONZE,circle(u,z,.10),lambda u,z:(u,-64.025,z))
    for u,z,w in ((.98,38.48,.09),(-.69,38.17,.14)):
        m.sheet('Tiffany clock hands',BRONZE,Polygon([(-w,37.8),(w,37.8),(u,z)]),lambda u,z:(u,-64.04,z))
    for x,h,r in ((-4.7,40.1,1.6),(0,43.0,1.65),(4.7,39.6,1.7)):
        m.tower('Transportation sculpture silhouette',TRIM,x,-62.6,[(34.8,r),(36.0,r),(h-1.15,r*.53),(h-.78,.55),(h-.3,.53),(h,.25)],10)
    for a,b in zip(list(p.exterior.coords),list(p.exterior.coords)[1:]):
        if a[1]==b[1]==-63:continue
        if a[0]==b[0] and abs(a[0])>45:
            start,end=sorted((a[1],b[1]))
            for l,r in [(start,min(end,-21)),(max(start,21.5),end)]:
                if r-l>.1:
                    m.facade('Terminal wing stone walls',STONE,(a[0],l) if a[0]>0 else (a[0],r),(a[0],r) if a[0]>0 else (a[0],l),-1,32.7)
        else:
            length=np.linalg.norm(np.subtract(b,a))
            windows=[arch(u,4.8,8,20,3) for u in np.arange(7,length-3,10)] if length>20 else []
            point,_=m.facade('Terminal wing stone walls',STONE,a,b,-1,32.7,windows)
            for opening in windows:
                m.surround('Terminal wing window surrounds',TRIM,point,opening,.25)
                m.pane('Terminal wing exterior glazing',point,opening)
    m.save()


def nypl():
    m=Mesh('nypl')
    p=Polygon([(-43.3,-59.39),(37.73,-59.39),(37.73,-14.64),(44.22,-14.64),(44.22,14.72),(38,14.72),(38,58.72),(-43.38,58.72),(-43.38,48),(-44.12,48),(-44.12,-47.4),(-44.12,-48.53),(-43.3,-48.53)])
    west=rect(-44.12,-47.4,-15.5,48.0)
    center=rect(-15.5,-14.64,18.5,14.72)
    wings=p.difference(west.union(center))
    m.cap('Lower wing and Fifth Avenue portico roofs',ROOF,wings,24.8)
    m.gable('Reading Room long roof',ROOF,-44.12,-15.5,-47.4,48,32.1,35.0,'y',p)
    m.gable('Central pavilion raised roof',ROOF,-15.5,18.5,-14.64,14.72,33,36.2,'x',p)
    for a,b in [((-44.12,-47.4),(-15.5,-47.4)),((-15.5,48),(-44.12,48))]:
        m.facade('Reading Room roof end gables',STONE,a,b,24.8,[(0,32.1),(14.31,35),(28.62,32.1)])
    for a,b in [((-15.5,-47.4),(-15.5,-14.64)),((-15.5,14.72),(-15.5,48))]:
        m.facade('Reading Room roof edge masonry',STONE,a,b,24.8,32.1)
    for a,b in [((-15.5,-14.64),(18.5,-14.64)),((18.5,14.72),(-15.5,14.72))]:
        m.facade('Central roof attic masonry',STONE,a,b,24.8,33)
    for x in (-15.5,18.5):
        m.facade('Central roof gable masonry',STONE,(x,-14.64),(x,14.72),32.05 if x<0 else 24.8,[(0,33),(14.68,36.2),(29.36,33)])
    for a,b in zip(list(p.exterior.coords),list(p.exterior.coords)[1:]):
        length=np.linalg.norm(np.subtract(b,a))
        entry=a[0]==b[0]==44.22
        west_wall=a[0]==b[0]==-44.12 and length>80
        if west_wall:
            windows=[arch(48-y,4.27,19.00,22.05,2.13) for y in (39.5,30.3,21.5,12.4,0,-12.4,-21.5,-30.3,-39.5)]
            windows += [arch(u,3.36,1.25,5.35,1.32) for u in np.arange(4.2,length-2.7,6.48)]
        elif entry:
            windows=[arch(u,4.84,-.11,4.05,2.25) for u in (7.59,14.64,21.69)]
            windows += [arch(u,3.35,11.0,17.8,1.55) for u in (7.59,14.64,21.69)]
        elif length>10:
            windows=[arch(u,3.36,z,z+4.1,1.32) for u in np.arange(4.2,length-2.7,6.48) for z in (1.25,9.6,16.1)]
        else:windows=[]
        point,_=m.facade('Schwarzman marble exterior walls',STONE,a,b,-4.15,32.1 if west_wall else 24.8,windows)
        for i,opening in enumerate(windows):
            m.surround('Schwarzman carved window surrounds',TRIM,point,opening,.23)
            if not entry or i>2:m.pane('Schwarzman exterior window lights',point,opening)
        if length>2:
            for z in (-.52,7.5,23.85):
                m.sheet('Schwarzman continuous stone courses',TRIM,rect(0,z,length,z+.21),lambda u,z:point(u,z,-.05))
    for y in (-12.5,-10.5,-3.56,3.56,10.5,12.5):
        m.tower('Fifth Avenue portico Corinthian shafts',TRIM,45.03,y,[(.03,.72),(.36,.72),(.52,.55),(12.4,.46),(12.65,.70),(13.22,.72)],16)
    m.box('Fifth Avenue portico entablature',TRIM,43.92,46.15,-13.65,13.65,13.23,14.26)
    m.box('Fifth Avenue portico parapet',STONE,43.9,46.0,-13.45,13.45,14.26,15.1)
    for y in (-7.05,0,7.05):
        m.box('Fifth Avenue entrance threshold extensions',TRIM,41.49,43.88,y-2.38,y+2.38,-.23,-.015)
    m.box('Fifth Avenue portico landing',TRIM,43.88,46.1,-14.45,14.45,-.36,-.015)
    for i in range(17):
        z=-.20-.178*i
        m.box('Fifth Avenue grand stair',TRIM,46.1+i*.34,46.44+i*.34,-14.45,14.45,z-.22,z)
    for y in (-17.8,17.8):
        m.box('Library lion stone plinths',BASE,49.4,52.4,y-1.08,y+1.08,-3.36,-1.13)
        m.box('Library lion plinth cap',TRIM,49.2,52.55,y-1.23,y+1.23,-1.13,-.91)
        m.tower('Patience and Fortitude lion silhouettes','#d1b4a7',51.0,y,[(-.88,.72),(-.53,.82),(-.24,.66),(-.08,.43)],12)
        m.tower('Patience and Fortitude lion silhouettes','#d1b4a7',51.86,y,[(-.88,.48),(-.27,.50),(.14,.38),(.19,.28)],12)
    # Structural backing below known floor geometry, with the public ground rooms and Astor stair void clear.
    for label,piece,low,high in (
        ('Ground event-room foundation',rect(-12.0,-37.9,11.2,12.7),-3.72,-3.40),
        ('First-floor cross-corridor reinforcement',rect(16.93,-56.25,24.03,56.25),-.44,-.185),
        ('Third-floor Reading Room reinforcement',rect(-40.6,-45.26,-16.82,45.26),14.15,14.49),
    ):
        m.slab(label,BASE,piece,low,high)
    m.save()


def patrick():
    m=Mesh('patrick')
    x0,x1=.15,94.6
    h=7.8
    lo,hi=51.7,67.3
    cy=(lo+hi)/2
    low_nave=rect(0,-19.05,43.0,19.05).union(rect(43,-22.75,73.65,22.75)).union(rect(73.65,-18,94.6,17.9))
    chapel=Polygon([(94.55,-5.8),(114.18,-5.8),(116.86,-3),(116.86,1.65),(114.24,4.6),(94.55,4.6)])
    p=low_nave.union(chapel)
    m.slab('Cathedral ground structural mat',BASE,p,-.74,-.092)
    m.box('Fifth Avenue vestibule threshold',TRIM,0,2.2,-1.98,1.98,-.091,-.013)
    north=rect(lo,-22.75,hi,22.75)
    nave=rect(x0,-h,x1,h)
    clerestory=nave.union(north)
    low_roof=low_nave.difference(clerestory)
    for side in (-1,1):
        y0,y1=sorted((side*h,side*23.1))
        m.sheet('Cathedral lower aisle lead roofs',SLATE,low_roof.intersection(rect(0,y0,95,y1)),
                lambda x,y:(x,y,16.0+2.9*(23.1-abs(y))/(23.1-h)))
    m.gable('Lady Chapel roof',SLATE,94.55,116.86,-5.8,4.6,15.6,20.9,'x',chapel)
    east_west=lambda x,y:44.0-(44.0-35.1)*abs(y)/h
    cross=lambda x,y:44.0-(44.0-35.1)*abs(x-cy)/h
    for a,b in ((x0,lo),(hi,x1)):
        m.gable('Nave and choir slate gables',SLATE,a,b,-h,h,35.1,44.0)
    for a,b in ((-22.75,-h),(h,22.75)):
        m.gable('Transept slate gables',SLATE,lo,hi,a,b,35.1,44.0,'y')
    for a,b,top in [((lo,-h),(lo,h),east_west),((hi,-h),(hi,h),east_west),
                    ((lo,-h),(hi,-h),cross),((lo,h),(hi,h),cross)]:
        # The highest of the perpendicular profiles meets on the four valley lines.
        mid=tuple((np.array(a)+b)/2)
        for u,v in ((a,mid),(mid,b)):
            m.sheet('Transept roof valleys',SLATE,Polygon([u,v,(cy,0)]),lambda x,y:(x,y,top(x,y)))
    for a,b in zip(list(low_nave.exterior.coords),list(low_nave.exterior.coords)[1:]):
        length=np.linalg.norm(np.subtract(b,a))
        trans=a[1]==b[1] and abs(a[1])>22
        west=a[0]==b[0]==0
        east=a[0]==b[0]==94.6
        if trans:
            x=cy
            u=(x-a[0])*np.sign(b[0]-a[0])
            windows=[arch(u,9.65,6.2,20.8,8.75,True),arch(u,3.44,-.1,3.7,1.58,True)]
            # Lower outer masonry is split at the exact gable spring height.
            point,_=m.facade('Transept street elevations',GOTH,a,b,-.1,17.3,windows)
            ga,gb=(lo,hi) if b[0]>a[0] else (hi,lo)
            m.facade('Transept end gables',GOTH,(ga,a[1]),(gb,a[1]),17.3,
                              [(0,35.1),(h,44),(2*h,35.1)],[arch(h,9.65,6.2,20.8,8.75,True)])
            m.surround('Transept pointed window stonework',TRIM,point,windows[0],.29)
        elif west:
            windows=[arch(length/2+d,w,-.17,4.5,1.5,True) for d,w in ((0,4.18),(-10.4,2.96),(10.4,2.96))]
            point,_=m.facade('Fifth Avenue lower marble front',GOTH,a,b,-.6,17.4,windows)
            for opening in windows:m.surround('West front carved portal arches',TRIM,point,opening,.36)
        else:
            windows=[] if length<11 or east else [arch(u,4,3.2,7.7,3.6,True) for u in np.arange(4.2,length-2.5,7.01)]
            if east: windows=[rect(max(0,-5.8-a[1]) if b[1]>a[1] else a[1]-4.6,-.1,4.6-a[1] if b[1]>a[1] else a[1]+5.8,15.6)]
            point,_=m.facade('Side aisle and ambulatory marble walls',GOTH,a,b,-.1,16.95,windows)
            if not east:
                for opening in windows:
                    m.surround('Aisle pointed window stonework',TRIM,point,opening,.26)
                    m.pane('Aisle exterior leaded glazing',point,opening)
    for side in (-1,1):
        y=side*h
        for a,b in [(2.15,lo),(hi,94.8)]:
            coords=(a,b) if side<0 else (b,a)
            bounds=[6.16,13.62,20.63,27.64,34.65,41.66,48.67,70.305,77.315,84.325,90.5]
            windows=[arch(abs(x-coords[0]),4.57,18.95,23.62,3.35,True) for x in bounds if a+2.3<x<b-2.3]
            point,_=m.facade('Nave and choir marble clerestory',GOTH,(coords[0],y),(coords[1],y),18.2,35.1,windows)
            for opening in windows:m.surround('Clerestory pointed window stonework',TRIM,point,opening,.22)
        for x in (lo,hi):
            a,b=sorted((side*h,side*22.75),reverse=x==lo)
            windows=[arch(abs(side*u-a),4.42,18.95,23.63,3.4,True) for u in (10.84,17.88)]
            point,_=m.facade('Transept marble clerestory',GOTH,(x,a),(x,b),15.8,35.1,windows)
            for opening in windows:m.surround('Transept clerestory moulding',TRIM,point,opening,.24)
    m.facade('Choir end gable',GOTH,(x1,-h),(x1,h),16.2,[(0,35.1),(h,44),(2*h,35.1)])
    rose=circle(h,26.25,4.04)
    point,_=m.facade('Fifth Avenue rose and central gable',GOTH,(.15,h),(.15,-h),17.4,[(0,35.1),(h,44),(2*h,35.1)],[rose])
    m.surround('Fifth Avenue rose concentric mouldings',TRIM,point,rose,.48)
    m.surround('Fifth Avenue rose concentric mouldings',BASE,point,rose.buffer(.51),.13,-.095)
    for y in (-13.25,13.25):
        m.tower('Fifth Avenue marble tower shafts',GOTH,4.7,y,[(17.39,6.43),(32.8,6.0),(33.3,6.3),(34.0,6.3),(49.4,5.75),(50.2,6.08),(51.2,6.08)],4)
        m.tower('Fifth Avenue octagonal marble spires',TRIM,4.7,y,[(50.9,5.1),(52.5,5.18),(55,4.65),(64,3.6),(74,2.52),(85,1.4),(96,.43),(98.4,.12)],8,pi/8)
        m.tower('Spire finials',BASE,4.7,y,[(98.3,.29),(99.25,.27),(100.32,.09)],8)
        for dx in (-3.9,3.9):
            for dy in (-3.9,3.9):
                m.tower('West tower corner pinnacles',TRIM,4.7+dx,y+dy,[(49.2,.91),(53.3,.91),(56,.67),(61.2,.07)],8)
        for yy in (y-1.48,y+1.48):
            profile=arch(yy,1.74,36.8,45.6,1.95,True)
            m.sheet('West tower belfry louvers','#555556',profile,lambda u,z:(.63,u,z),True)
            m.sheet('West tower belfry arch trim',TRIM,profile.buffer(.26).difference(profile),lambda u,z:(.61,u,z),True)
    for side in (-1,1):
        for x in (10,17.1,24.1,31.15,38.16,76,82.5,89):
            y=side*(18.75 if x<43 else 17.7)
            end=side*7.95
            m.box('Stepped aisle buttress piers',GOTH,x-.63,x+.63,y-.61,y+.61,.0,17.2)
            m.tower('Aisle buttress pinnacles',TRIM,x,y,[(16.9,.84),(19.25,.60),(21.6,.12)],8)
            q=[(y+t*(end-y),18.1+9.3*t-2.4*sin(pi*t)) for t in np.linspace(0,1,14)]
            for (a,z),(b,w) in zip(q,q[1:]):
                m.quad('Flying buttress arches',GOTH,(x-.38,a,z),(x-.38,b,w),(x-.38,b,w+.56),(x-.38,a,z+.56))
                m.quad('Flying buttress arches',GOTH,(x+.38,b,w),(x+.38,a,z),(x+.38,a,z+.56),(x+.38,b,w+.56))
                m.quad('Flying buttress capping',TRIM,(x-.38,a,z+.56),(x-.38,b,w+.56),(x+.38,b,w+.56),(x+.38,a,z+.56))
    for a,b in zip(list(chapel.exterior.coords),list(chapel.exterior.coords)[1:]):
        if a[0]==b[0]==94.55:continue
        length=np.linalg.norm(np.subtract(b,a))
        windows=[arch(u, min(length*.78,2.9),2.8,7.35,3.28,True)
                 for u in (np.arange(3.25,length-1.4,4.74) if length>10 else [length/2])]
        point,_=m.facade('Lady Chapel marble enclosure',GOTH,a,b,-.1,15.6,windows)
        for opening in windows:
            m.surround('Lady Chapel pointed window surrounds',TRIM,point,opening,.22)
            if length<10:m.pane('Lady Chapel east exterior glazing',point,opening)
        if length<10:
            stop=[(0,a[1]),(length,b[1])]
            if min(a[1],b[1])<-.6<max(a[1],b[1]):
                stop.insert(1,(length*(-.6-a[1])/(b[1]-a[1]),-.6))
            m.facade('Lady Chapel apse roof closure',GOTH,a,b,15.59,
                     [(u,20.9-(20.9-15.6)*abs(y+.6)/5.2) for u,y in stop])
    m.save()


if __name__=='__main__':
    gct()
    nypl()
    patrick()
