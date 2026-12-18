"""Plan and section for the nave, transepts, choir and Lady Chapel."""
from math import cos, pi, sin

import numpy as np

from glazing import wheel, window
from mesh import PALE, RIB, STONE, WALL, arch, arch_height, band, box, mesh, quad, rings, tube, wall

NAVE = (2.2, 10.12, 17.13, 24.14, 31.15, 38.16, 45.17, 52.18)
CHOIR = (66.8, 73.81, 80.82, 87.83)
HALF = 7.315
LOW_WALL = 16.35
CHAPEL_Y = -.64
SPRING = 20.1
CROWN = 34.14
APSE = [(87.83 + 6.1*cos((-90+36*i)*pi/180), HALF*sin((-90+36*i)*pi/180))
        for i in range(6)]


def floor(name, x0, x1, y0, y1, z=0):
    colors = ('#b2a68e','#b7ad97','#bcb19c','#c0b6a3','#a99f8e')
    nx, ny = max(1, round((x1-x0)/1.06)), max(1, round((y1-y0)/1.03))
    box(name+' · grout', '#8f8573', x0,x1,y0,y1,z-.085,z-.013)
    for i in range(nx):
        for j in range(ny):
            a = x0+i*(x1-x0)/nx
            b = x0+(i+1)*(x1-x0)/nx
            c = y0+j*(y1-y0)/ny
            d = y0+(j+1)*(y1-y0)/ny
            quad(name+' · limestone flags', colors[(13*i+17*j+i*j)%len(colors)],
                 (a+.011,c+.011,z),(b-.011,c+.011,z),(b-.011,d-.011,z),(a+.011,d-.011,z))


def pavement():
    for a,b in zip((2.2,43.4,73.8),(43.4,73.8,94.0)):
        floor('Cathedral pavement', a,b,-LOW_WALL,LOW_WALL)
    for side in (-1,1):
        y0,y1 = sorted((side*LOW_WALL, side*21.4))
        floor('Transept pavement',43.4,73.2,y0,y1)
    floor('Ambulatory passage', 94.0,100.1,-5.3,4.1)
    floor('Lady Chapel mosaic floor', 100.1,114.45,CHAPEL_Y-4.12,CHAPEL_Y+4.12)
    floor('Lady Chapel east end', 114.45,115.8,CHAPEL_Y-2.0,CHAPEL_Y+2.0)
    for side in (-1,1):
        y = side*1.56
        box('Nave pavement · dark inlay','#4d4542', 2.3,64.9,y-.07,y+.07,.002,.018)
        box('Nave pavement · warm inlay','#927557', 2.3,64.9,y+.09,y+.14,.002,.013)
    for x in (8.6,20,35.3,48.5,60.1):
        for i in range(4):
            r = .12+.09*i
            quad('Nave pavement · marble lozenges', ('#614c48','#dfd1b1','#915b51','#e4d9ba')[i],
                 (x-r,0,.026-.002*i),(x,-r,.026-.002*i),
                 (x+r,0,.026-.002*i),(x,r,.026-.002*i))


def pier(name, x, y, height, radius=.59, phase=0):
    rings(name+' · moulded base', WALL, x,y,[(0,radius*1.53),(.18,radius*1.53),
          (.24,radius*1.38),(.49,radius*1.38),(.60,radius*1.08)], 12, phase)
    rings(name+' · core', STONE, x,y,[(.48,radius),(height-.36,radius)], 16)
    for i in range(8):
        angle = pi*i/4+phase
        a,b = x+.90*radius*cos(angle),y+.90*radius*sin(angle)
        rings(name+' · engaged shafts', PALE, a,b,[(.59,radius*.28),(.70,radius*.23),
              (height-.32,radius*.23),(height-.15,radius*.31)], 8)
    rings(name+' · capital', RIB, x,y,[(height-.39,radius*.97),(height-.25,radius*1.18),
          (height-.12,radius*1.39),(height+.02,radius*1.39)], 12, phase)


def vault(name, a,b,c,d, spring,crown):
    """Four web quadrants meeting at diagonal ribs and the carved central boss."""
    h = crown-spring
    n = 8
    for signx in (-1,1):
        for signy in (-1,1):
            p = []
            for i in range(n+1):
                for j in range(n+1):
                    u,v = signx*i/n, signy*j/n
                    p.append(((a+b)/2+(b-a)*u/2, (c+d)/2+(d-c)*v/2,
                              spring+h*arch_height(min(abs(u),abs(v)))))
            f = []
            for i in range(n):
                for j in range(n):
                    k = i*(n+1)+j
                    f.extend(((k,k+1,k+n+2),(k,k+n+2,k+n+1)))
            if signx*signy < 0:
                f = [(i,k,j) for i,j,k in f]
            mesh(name+' · plaster webs', '#e4d9c1' if signx==signy else '#ded1b9', p, f)
            rib = [p[i*(n+2)] for i in range(n+1)]
            tube(name+' · diagonal ribs', RIB, [(x,y,z-.08) for x,y,z in rib], .115, 6)
    rings(name+' · boss', '#bf9d62', (a+b)/2,(c+d)/2,[(crown-.31,.07),(crown-.25,.18),
          (crown-.14,.31),(crown-.07,.34)], 14)


def vault_edge(name, frame, width, spring, crown, radius=.17):
    path = arch(frame,width,spring,crown-spring,10)
    tube(name,RIB,path,radius,6)
    tube(name,PALE,[(x,y,z-.17) for x,y,z in path],radius*.52,6)


def vault_infill(name, frame, width, lower, spring, crown):
    outline=arch(frame,width,spring,crown-spring,12)
    for j,(p,q) in enumerate(zip(outline,outline[1:])):
        u0,u1=width/2*(j/12-1),width/2*((j+1)/12-1)
        if max(p[2],q[2])>lower:
            quad(name,STONE,frame(u0,lower),frame(u1,lower),
                 frame(u1,max(lower+.001,q[2])),frame(u0,max(lower+.001,p[2])),double=True)


def arcade(side, bounds, label):
    y = side*HALF
    for a,b in zip(bounds,bounds[1:]):
        mid=(a+b)/2
        def face(u,z):
            return (mid+u,y-side*.16,z)
        def backing(u,z):
            return (mid+u,y+side*.17,z)
        width=b-a
        head=arch(face,width,8.85,4.65,20)
        for i,(p,q) in enumerate(zip(head,head[1:])):
            u0,u1 = width/2*(i/20-1),width/2*((i+1)/20-1)
            quad(label+' · arcade spandrel',STONE,p,q,face(u1,17.12),face(u0,17.12),double=True)
            quad(label+' · arcade soffit',WALL,p,q,backing(u1,q[2]),backing(u0,p[2]),double=True)
        band(label+' · arcade archivolt',PALE,face,width,8.85,4.65,.25)
        band(label+' · arcade archivolt',RIB,face,width+.51,8.85,4.91,.10)
        for z in (13.81,16.94,18.71):
            tube(label+' · stringcourse',RIB,[face(-width/2,z),face(width/2,z)],.108)
        for i in range(5):
            u=(i-2)*width/7
            tube(label+' · blind triforium', WALL,
                 arch(lambda q,z: face(u+q,z),width/8.7,14.94,.63,5), .045, 5)
            for v in (-width/17.4,width/17.4):
                tube(label+' · blind triforium', WALL,[face(u+v,14.02),face(u+v,14.94)],.046,6)
        def glazing(u,z):
            return (mid+u,y+side*.24,z)
        window(label+' clerestory',glazing,face,width, min(4.42,width-.8),
               19.05,23.61,3.27,24.9+4.2,round(mid)+side,4,17.12)
        vault_infill(label+' · clerestory crown', glazing,width,29.1,SPRING,CROWN)
        # The upper wall follows the formeret instead of protruding above the roof.
        vault_edge(label+' · formeret',face,width,SPRING,CROWN,.116)
    for x in bounds:
        pier(label+' pier',x,y,8.86)
        for j in (-1,0,1):
            r=.18 if j==0 else .107
            rings(label+' · upper shafts',RIB,x+j*.21,y-side*.22,[(8.74,r),(19.8,r),
                  (20.03,r*1.36),(20.14,r*1.40)],8)


def upper_church():
    for a,b in zip(NAVE,NAVE[1:]):
        vault('Nave vault',a,b,-HALF,HALF,SPRING,CROWN)
    vault('Crossing vault',NAVE[-1],CHOIR[0],-HALF,HALF,SPRING,CROWN+.1)
    for a,b in zip(CHOIR,CHOIR[1:]):
        vault('Choir vault',a,b,-HALF,HALF,SPRING,CROWN)
    for x in (*NAVE,*CHOIR):
        vault_edge('High transverse arches',lambda u,z:(x,u,z),HALF*2,SPRING,CROWN)
    for side in (-1,1):
        arcade(side,NAVE,'Nave')
        arcade(side,CHOIR,'Choir')


def aisle_geometry():
    for side in (-1,1):
        y=side*LOW_WALL
        for bounds,label in ((NAVE,'Nave aisle'),((CHOIR[0],73.2,*CHOIR[2:]),'Choir aisle')):
            for a,b in zip(bounds,bounds[1:]):
                # Transept flank continues the lower aisle toward the cross arm.
                outer = 20.9 if a>=43.4 and b<=73.8 else LOW_WALL
                c,d = sorted((side*HALF,side*outer))
                vault(label+' vault',a,b,c,d,8.85,14.95)
                mid=(a+b)/2
                def frame(u,z):
                    return (mid+u,side*outer,z)
                def face(u,z):
                    return (mid+u,side*(outer-.18),z)
                window(label+' window',frame,face,b-a,4.12,3.15,7.65,3.65,
                       14.97,round(mid)*3+side)
                box(label+' · dado', WALL,a,b, min(side*outer,side*(outer-.21)),
                    max(side*outer,side*(outer-.21)),0,2.32)
                vault_edge(label+' · transverse arches',lambda u,z:(b,(c+d)/2+u,z),
                           d-c,8.85,14.95,.12)
                pier(label+' · wall responds',b-.18,side*(outer-.24),8.85,.26)
        for x in (43.4,45.17,73.2):
            wall('Transept return',lambda u,z:(x,side*u,z),LOW_WALL,21.4,0,15.0)
        # Continuous opening across the crossing, with two high vault bays in each arm.
        ystart=side*HALF
        yend=side*21.4
        for i in range(2):
            ya=ystart+(yend-ystart)*i/2
            yb=ystart+(yend-ystart)*(i+1)/2
            c,d=sorted((ya,yb))
            vault('Transept vault',NAVE[-1],CHOIR[0],c,d,SPRING,CROWN)
            vault_edge('Transept transverse rib',lambda u,z:((NAVE[-1]+CHOIR[0])/2+u,yb,z),
                       CHOIR[0]-NAVE[-1],SPRING,CROWN)
            for x,shift in ((NAVE[-1],1),(CHOIR[0],-1)):
                def frame(u,z):
                    return (x-shift*.13,(c+d)/2+u,z)
                def face(u,z):
                    return (x+shift*.14,(c+d)/2+u,z)
                window('Transept clerestory',frame,face,d-c,4.1,19.05,23.63,3.35,29.1,
                       i+side*2,4,14.1)
                vault_infill('Transept clerestory crown',frame,d-c,29.1,SPRING,CROWN)
                vault_infill('Transept arcade upper wall',frame,d-c,14.08,8.85,14.95)
        mid=(NAVE[-1]+CHOIR[0])/2
        def fen(u,z):
            return (mid+u,yend,z)
        def mould(u,z):
            return (mid+u,yend-side*.18,z)
        window('Transept end window',fen,mould,CHOIR[0]-NAVE[-1],9.15,6.45,20.7,8.25,
               31.0,12+side,5)
        vault_infill('Transept end wall crown',fen,CHOIR[0]-NAVE[-1],31,SPRING,CROWN)
        band('Transept door portal',RIB,mould,3.3,3.62,1.65,.24)
        box('Transept bronze doors','#513830',mid-1.64,mid+1.64,yend-.042,yend+.042,.0,3.62)


def apsidal_end():
    for i,((x,y),(a,b)) in enumerate(zip(APSE,APSE[1:])):
        d=np.hypot(x-a,y-b)
        dx,dy=(a-x)/d,(b-y)/d
        mx,my=(x+a)/2,(y+b)/2
        def frame(u,z):
            return (mx+dx*u,my+dy*u,z)
        def face(u,z):
            return (mx+dx*u-.20*dy,my+dy*u+.20*dx,z)
        window('Apse clerestory',frame,face,d,min(d-.36,3.44),19.08,24.12,3,32.1,i+43,3,12.5)
        band('Apse arcade',RIB,face,d,8.8,3.7,.24)
        arc=arch(face,d,8.8,3.7,15)
        for j,(p,q) in enumerate(zip(arc,arc[1:])):
            quad('Apse arcade · spandrel',STONE,p,q,face(d/2*((j+1)/15-1),13.1),
                 face(d/2*(j/15-1),13.1),double=True)
        pier('Apse radial pier',x,y,8.84,.46)
        rings('Apse upper shaft',PALE,x-.09,y,[(8.85,.17),(20.12,.17)],10)
        apex=(86.6,0,CROWN)
        start=(x,y,SPRING)
        def radial(r):
            return (apex[0]+(start[0]-apex[0])*r, apex[1]+(start[1]-apex[1])*r,
                    SPRING+(CROWN-SPRING)*arch_height(r)-.07)
        tube('Apse radial vault ribs',RIB,[radial(j/25) for j in range(26)],.134)
        # Split each bay at the apex of its wall formeret.
        for half in (0,1):
            points=[]
            for j in range(1,15):
                r=j/14
                for k in range(13):
                    u=half/2+k/24
                    px,py=x+(a-x)*u,y+(b-y)*u
                    z=SPRING+(CROWN-SPRING)*arch_height(r)
                    z+=1.12*r*r*arch_height(2*u-1)
                    points.append((apex[0]+(px-apex[0])*r,apex[1]+(py-apex[1])*r,z))
            cap=len(points)
            points.append(apex)
            faces=[(cap,k+1,k) for k in range(12)]
            for j in range(13):
                for k in range(12):
                    q=j*13+k
                    faces.extend(((q,q+1,q+14),(q,q+14,q+13)))
            mesh('Apse · fan vault plaster','#e2d6bd',points,faces)
    x,y=APSE[-1]
    pier('Apse radial pier',x,y,8.84,.46)
    tube('Apse radial vault ribs',RIB,[(86.6+(x-86.6)*i/25,y*i/25,
         SPRING+(CROWN-SPRING)*arch_height(i/25)-.07) for i in range(26)],.134)
    for side in (-1,1):
        c,d=sorted((side*HALF,side*LOW_WALL))
        floor('Apse ambulatories',87.83,94.0,c,d,.023)
        vault('Apse ambulatory vault',87.83,94.0,c,d,8.85,14.95)
        wall('Ambulatory east recess',lambda u,z:(94.0,u,z),c,d,0,14.92)
        wall('Ambulatory side walls',lambda u,z:(u,side*LOW_WALL,z),87.83,94.0,0,14.92)
    wall('Ambulatory and chapel junction',lambda u,z:(94.0,u,z),-7.32,CHAPEL_Y-4.15,0,14.96)
    wall('Ambulatory and chapel junction',lambda u,z:(94.0,u,z),CHAPEL_Y+4.15,7.32,0,14.96)
    wall('Ambulatory and chapel junction',lambda u,z:(94.0,u,z),CHAPEL_Y-4.15,CHAPEL_Y+4.15,12.2,14.96)
    for side in (-1,1):
        wall('Chapel approach',lambda u,z:(u,side*4.15+CHAPEL_Y,z),94,100.1,0,10.8)
    vault('Chapel approach vault',93.4,100.1,CHAPEL_Y-4.15,CHAPEL_Y+4.15,7.1,12.2)


def chapel():
    low,high = CHAPEL_Y-4.12,CHAPEL_Y+4.12
    for a,b in ((100.1,104.8),(104.8,109.55),(109.55,114.15)):
        vault('Lady Chapel vault',a,b,low,high,8.3,15.0)
        for side,y in ((-1,low),(1,high)):
            def frame(u,z):
                return ((a+b)/2+u,y,z)
            def face(u,z):
                return ((a+b)/2+u,y-.15*side,z)
            window('Lady Chapel stained glass',frame,face,b-a,2.79,2.8,7.35,3.20,12.8,
                   round(a)+side,3)
            pier('Lady Chapel wall shafts',b,y-.20*side,8.28,.19)
        vault_edge('Lady Chapel transverse rib',lambda u,z:(b,CHAPEL_Y+u,z),8.24,8.3,15.0,.106)
    end=[(114.15,low),(115.86,CHAPEL_Y-2.25),(115.86,CHAPEL_Y+2.25),(114.15,high)]
    for i,((a,b),(c,d)) in enumerate(zip(end,end[1:])):
        w=np.hypot(c-a,d-b)
        def frame(u,z):
            return ((a+c)/2+u*(c-a)/w,(b+d)/2+u*(d-b)/w,z)
        def face(u,z):
            x,y,z=frame(u,z)
            return (x-.16*(d-b)/w,y+.16*(c-a)/w,z)
        window('Lady Chapel apse window',frame,face,w,min(w-.23,2.88),2.82,7.35,3.14,11.4,72+i,3)
        quad('Lady Chapel apse ceiling','#e3d7c0',(a,b,11.4),(c,d,11.4),
             (114.15,CHAPEL_Y,15.0),(114.15,CHAPEL_Y,12.3),double=True)
    frame=lambda u,z:(100.15,CHAPEL_Y+u,z)
    band('Lady Chapel entry moulding',PALE,frame,7.0,5.0,2.65,.23)
    # Geometry format has opaque surfaces. The glass screen gets its perimeter only.
    tube('Lady Chapel glass screen perimeter','#79938c',arch(frame,6.92,5.0,2.59),.037,6)
    for y in (-3.44,-1.45,0,1.45,3.44):
        tube('Lady Chapel glass screen perimeter','#79938c',[frame(y,.06),frame(y,4.25)],.031,6)
    tube('Lady Chapel glass screen transom','#79938c',[frame(-3.44,4.25),frame(3.44,4.25)],.052,6)


def west_wall():
    x = 2.2
    for side in (-1,1):
        a,b=sorted((side*HALF,side*LOW_WALL))
        wall('Fifth Avenue vestibule',lambda u,z:(x,u,z),a,b,0,15.0)
    for y,w in ((0,3.9),(-10.4,2.85),(10.4,2.85)):
        frame=lambda u,z:(x+.13,y+u,z)
        band('Fifth Avenue bronze portals · jambs',PALE,frame,w,4.45,1.45,.25)
        box('Fifth Avenue bronze portals','#514539',x,x+.15,y-w/2,y+w/2,0,4.45)
        for i in (-1,1):
            for j in range(3):
                box('Fifth Avenue bronze portals · relief','#6b5940',x+.15,x+.18,
                    y+i*w/4-w*.19,y+i*w/4+w*.19,.25+j*1.34,1.32+j*1.34)
    frame=lambda u,z:(x+.42,u,z)
    for a,b in ((-HALF,-1.95),(1.95,HALF)):
        wall('West vestibule portal recess',frame,a,b,0,4.45)
    for z0,z1 in ((4.45,22.1),(30.4,33.6)):
        wall('West front wall',frame,-HALF,HALF,z0,z1)
    wall('West front wall',frame,-HALF,-4.15,22.1,30.4)
    wall('West front wall',frame,4.15,HALF,22.1,30.4)
    zc, r = 26.25, 3.94
    for i in range(80):
        corners = []
        for j in (i,i+1):
            angle = 2*pi*j/80
            u,v = cos(angle),sin(angle)
            outer = 4.15/max(abs(u),abs(v))
            corners.append((frame(r*u,zc+r*v),frame(outer*u,zc+outer*v)))
        (a,b),(c,d) = corners
        quad('Fifth Avenue rose · spandrels',STONE,a,b,d,c,double=True)
    wheel('Fifth Avenue west rose',frame,zc,r,12)
