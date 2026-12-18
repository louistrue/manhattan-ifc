"""Public liturgical furnishings and decorative silhouettes."""
from math import cos, pi, sin

from architecture import CHAPEL_Y, HALF
from mesh import BRONZE, GOLD, PALE, STONE, WALL, WOOD, WOOD_EDGE, arch, band, box, mesh, quad, rings, tube


def pew(name,x,y0,y1,z=0, facing=1):
    def timber(material,a,b,c,d,e,f):
        edge=sorted((x+facing*a,x+facing*b))
        box(name,material,*edge,c,d,z+e,z+f)
    timber(WOOD,-.38,.17,y0,y1,.42,.51)
    timber(WOOD,-.43,-.34,y0,y1,.48,.98)
    timber(WOOD_EDGE,-.46,-.31,y0,y1,.97,1.027)
    timber(WOOD_EDGE,-.22,.10,y0+.1,y1-.1,.11,.17)
    supports = [y0+.07,y1-.07]
    if y1-y0>3.0:
        supports.append((y0+y1)/2)
    profile=[(-.46,.02),(.18,.02),(.27,.11),(.24,.43),(.11,.56),(-.16,.59),
             (-.18,.98),(-.25,1.04),(-.36,1.04),(-.46,.96)]
    for y in supports:
        width = .075 if y in supports[:2] else .046
        points=[(x+u*facing,y+v,z+h) for v in (-width,width) for u,h in profile]
        n=len(profile)
        faces=[]
        for i in range(n):
            j=(i+1)%n
            faces.extend(((i,j,j+n),(i,j+n,i+n)))
        # Fan from an interior point of the stepped plank.
        for offset,v in ((0,-width),(n,width)):
            center=len(points)
            points.append((x-.31*facing,y+v,z+.44))
            for i in range(n):
                j=(i+1)%n
                faces.append((center,i+offset,j+offset) if offset==0 else (center,j+offset,i+offset))
        if facing<0:
            faces=[(i,k,j) for i,j,k in faces]
        mesh(name+' · shaped ends',WOOD_EDGE,points,faces)


def seating():
    for side in (-1,1):
        for a,b in ((11.6,21.4),(22.8,33.5),(34.9,45.6),(47.1,51.1)):
            for i in range(round((b-a)/.93)):
                x=a+i*.93
                pew('Nave oak pews',x,*sorted((side*1.82,side*6.37)))
        for i in range(8):
            pew('Lady Chapel pews',101.8+i*.96,
                *sorted((CHAPEL_Y+side*.95,CHAPEL_Y+side*3.46)))
        for i in range(5):
            x=68.0+i*1.04
            pew('Choir stalls',x,*sorted((side*5.21,side*6.53)),.29)
        for i in range(4):
            x=54.3+i*.96
            pew('Transept seating',x,*sorted((side*14.2,side*18.45)))
            pew('Transept seating',x,*sorted((side*9.15,side*13.7)))


def candle(name, x,y,z,height=.30):
    rings(name+' · brass socket',GOLD,x,y,[(z,.064),(z+.025,.064),(z+.052,.039)],8)
    rings(name+' · wax', '#e9d7aa',x,y,[(z+.034,.026),(z+height,.023)],8)
    rings(name+' · flame', '#ffd293',x,y,[(z+height,.01),(z+height+.025,.018),
          (z+height+.065,.001)],7)


def figure(name,x,y,z,h,color):
    rings(name,color,x,y,[(z,.16*h),(z+.14*h,.16*h),(z+.66*h,.11*h),
          (z+.75*h,.16*h),(z+.82*h,.078*h),(z+.88*h,.071*h),
          (z+.91*h,.092*h),(z+.97*h,.084*h),(z+h,.038*h)],10)


def altar_table(name,x,y,z,w=3.7,d=1.2):
    box(name+' · marble mensa','#e4dfd4',x-d/2,x+d/2,y-w/2,y+w/2,z+.92,z+1.11)
    box(name+' · foot',STONE,x-d*.46,x+d*.46,y-w*.46,y+w*.46,z,z+.15)
    box(name+' · panel','#bfb8aa',x-d*.36,x+d*.33,y-w*.40,y+w*.40,z+.15,z+.91)
    for i in range(5):
        cy=y+(i-2)*w*.163
        box(name+' · carved panels','#d9d2c1',x-d*.39,x-d*.355,cy-w*.064,cy+w*.064,z+.23,z+.82)


def sanctuary():
    box('Sanctuary · first step','#c4b7a4',64.6,91.7,-6.35,6.35,0,.145)
    box('Sanctuary · second step','#d4c8b4',64.96,91.3,-6.28,6.28,.145,.29)
    box('Sanctuary · third step','#bfb19e',65.34,90.9,-6.21,6.21,.29,.435)
    for i,color in enumerate(('#716251','#ad8b75','#ded0b2')):
        t=2.01-i*.18
        box('Sanctuary · marble bands',color,65.45,89.9,-t,-t+.09,.435,.44+i*.002)
        box('Sanctuary · marble bands',color,65.45,89.9,t-.09,t,.435,.44+i*.002)
    for j in range(3):
        t=j*.21
        box('High altar · predella',('#cdc1ac','#c1b4a5','#b5a795')[j],
            75.0+t,82.6-t,-3.35+t,3.35-t,.435+j*.151,.435+(j+1)*.151)
    z=.888
    altar_table('High altar',78.8,0,z)
    for i in (-1,1):
        for j in range(3):
            candle('High altar candles',79.13,i*(.69+j*.34),z+1.11,.46+.06*j)
    box('High altar crucifix',BRONZE,79.23,79.34,-.051,.051,2.00,3.34)
    box('High altar crucifix',BRONZE,79.23,79.34,-.36,.36,2.88,2.98)
    for x in (76.8,81.35):
        for y in (-2.70,2.70):
            rings('Bronze baldachin · columns',BRONZE,x,y,[(z,.37),(z+.26,.37),
                  (z+.34,.25),(6.15,.169),(6.39,.24),(6.58,.33),(6.74,.33)],12)
            for i in range(6):
                theta=i*pi/3
                u,v=x+.157*cos(theta),y+.157*sin(theta)
                rings('Bronze baldachin · attached shafts',GOLD,u,v,[(z+.32,.043),(6.35,.042)],7)
            rings('Bronze baldachin · pinnacles',GOLD,x,y,[(6.71,.32),(7.28,.24),
                  (7.39,.33),(7.89,.16),(8.38,.029)],10)
            figure('Bronze baldachin · corner figures',x,y,8.42,.68,BRONZE)
    for a,b in (((76.8,-2.7),(76.8,2.7)),((81.35,-2.7),(81.35,2.7)),
                ((76.8,-2.7),(81.35,-2.7)),((76.8,2.7),(81.35,2.7))):
        dx,dy=b[0]-a[0],b[1]-a[1]
        width=(dx*dx+dy*dy)**.5
        frame=lambda u,z:((a[0]+b[0])/2+dx*u/width,(a[1]+b[1])/2+dy*u/width,z)
        band('Bronze baldachin · pointed canopy',GOLD,frame,width,5.93,1.54,.19,18)
        tube('Bronze baldachin · canopy cornice',BRONZE,[frame(-width/2,7.72),frame(width/2,7.72)],.115)
        quad('Bronze baldachin · steep canopy','#77603f',(*a,7.74),(*b,7.74),
             (79.24,.12,10.48),(78.94,-.12,10.48),double=True)
        for j in range(1,9):
            u=(j/9-.5)*width
            x,y,z=frame(u,7.72)
            rings('Bronze baldachin · cresting',GOLD,x,y,[(z,.084),(z+.12,.07),(z+.32,.019)],7)
    figure('Bronze baldachin · Christ the King',79.09,0,10.48,1.14,GOLD)
    for j in range(4):
        box('Marble pulpit · steps',STONE,66.7+j*.39,67.11+j*.39,-5.4,-4.37,.435,.60+j*.229)
    rings('Marble pulpit · carved octagon',PALE,68.56,-4.91,[(.44,.50),(.65,.50),
          (.77,.35),(1.22,.36),(1.52,.77),(1.64,.83),(2.5,.83),(2.63,.90)],8,pi/8)
    for i in range(8):
        angle=i*pi/4
        figure('Marble pulpit · carved panels',68.56+.76*cos(angle),-4.91+.76*sin(angle),1.76,.62,STONE)
    for side in (-1,1):
        for i in range(3):
            x=84+i*2.0
            rings('Cardinals’ galeros','#8b333b',x,side*4.45,[(9.15,.28),(9.19,.35),
                  (9.24,.35),(9.26,.18),(9.42,.14),(9.46,.08)],12)
            tube('Galero cords','#80574f',[(x,side*4.45,9.45),(x,side*4.45,15.8)],.015,5)


def organ_case(name,x,y,z,width, depth, height):
    box(name+' · carved oak case',WOOD,x-depth*.54,x+depth*.49,y-width/2,y+width/2,z,z+.20*height)
    for i in range(5):
        span=width/5
        cy=y+(i-2)*span
        top=z+height*(1-.104*abs(i-2))
        box(name+' · dark pipe chamber','#342822',x-depth*.42,x+depth*.17,cy-span*.48,cy+span*.48,z,top-.25)
        frame=lambda u,h:(x+depth*.53,cy+u,h)
        band(name+' · Gothic casework',WOOD_EDGE,frame,span*.93,top-.21*height,.205*height,.08,12)
        for s in (-1,1):
            j=cy+s*span*.48
            rings(name+' · carved pinnacles',WOOD_EDGE,x+depth*.43,j,
                  [(z,.10),(top-.62,.10),(top-.40,.18),(top+.17,.07),(top+.55,.014)],8)
        for j in range(9):
            u=(j-4)*span*.094
            pipe_z=z+.18*height
            pipe_top=top-(.12+.028*abs(j-4))*height
            radius=span*(.044-.002*abs(j-4))
            front=x+depth*(.38-.012*abs(j-4))
            color=('#ada8a0','#c7c2b6','#8e8983')[(i+j)%3]
            rings(name+' · metal pipes',color,front,cy+u,[(pipe_z,.35*radius),
                  (pipe_z+.47,radius),(pipe_top,radius)],10)
            box(name+' · pipe mouths','#47423b',front+radius*.9,front+radius*1.03,
                cy+u-radius*.55,cy+u+radius*.55,pipe_z+.52,pipe_z+.61)


def gallery():
    box('West organ loft · underside',STONE,2.45,10.9,-7.11,7.11,6.65,7.24)
    box('West organ loft · oak floor',WOOD,2.6,10.83,-7.1,7.10,7.24,7.33)
    box('West organ loft · parapet',WOOD,10.53,10.95,-7.12,7.12,7.32,8.55)
    box('West organ loft · rail mouldings',WOOD_EDGE,10.48,11.02,-7.18,7.18,8.51,8.67)
    for i in range(25):
        y=(i-12)*.54
        frame=lambda u,z:(10.99,y+u,z)
        band('West organ loft · pointed oak panels',WOOD_EDGE,frame,.34,8.08,.32,.039,10)
        for s in (-1,1):
            tube('West organ loft · pointed oak panels',WOOD_EDGE,
                 [frame(s*.17,7.58),frame(s*.17,8.08)],.024,6)
    organ_case('Kilgen Gallery Organ',5.25,0,7.33,12.4,2.93,11.5)
    organ_case('Kilgen Chancel Organ',84.3,9.53,.23,4.1,1.22,6.8)
    box('Organ console',WOOD,8.35,9.27,-1.15,1.15,7.33,8.41)
    for j in range(5):
        box('Organ console · manuals','#d6c5a7',9.24+j*.07,9.34+j*.07,-.57,.57,8.26-j*.102,8.29-j*.102)


def chapels_and_lighting():
    altar_table('Lady Chapel altar',112.15,CHAPEL_Y,.33,2.80,.87)
    box('Lady Chapel altar · platform',STONE,110.64,114.28,CHAPEL_Y-2.14,CHAPEL_Y+2.14,0,.33)
    for j in range(7):
        y=CHAPEL_Y+(j-3)*.43
        x=113.78
        box('Lady Chapel · carved altar backdrop',WALL,x-.27,x+.03,y-.2,y+.2,.33,2.83)
        frame=lambda u,z:(x-.29,y+u,z)
        band('Lady Chapel · reredos crockets',PALE,frame,.33,2.45,.55,.043,10)
        figure('Lady Chapel · reredos figures',x-.31,y,1.47,.71,PALE)
        candle('Lady Chapel altar candles',112.32,y,.33+1.11,.32)
    for side in (-1,1):
        for i,(x,y) in enumerate(((19.75,15.14),(29.0,15.14),(38.5,15.14),
                                 (69.6,19.6),(77.8,15.15),(84.8,15.15))):
            name=('Baptistery' if side==1 else 'Our Lady of Guadalupe chapel') if i==3 else 'Side devotional chapels'
            y*=side
            if i==3 and side==1:
                rings(name+' · font',PALE,x,y,[(0,.76),(.18,.76),(.29,.37),
                      (.81,.36),(.94,.72),(1.18,.73),(1.21,.67)],12)
                rings(name+' · basin', '#9b9387', x,y,[(1.19,.59),(1.20,.63)],12)
                continue
            box(name+' · dais',STONE,x-1.48,x+1.48,y-.88,y+.88,0,.17)
            box(name+' · marble altar',PALE,x-1.1,x+1.1,y-.54,y+.54,.17,1.23)
            box(name+' · marble altar edge',STONE,x-1.19,x+1.19,y-.62,y+.62,1.18,1.27)
            box(name+' · devotional panel','#8d745a',x-.67,x+.67,
                *sorted((y+side*.34,y+side*.50)),1.27,3.67)
            figure(name+' · devotional statue',x,y-side*.04,1.30,1.74,PALE)
            for k in (-1,1):
                candle(name+' · candles',x+k*.91,y-side*.16,1.27,.32)
        for x in (15.0,25.6,36.0,46.6,71.5,81.5):
            for k in (0,1):
                y=side*(4.1+9.1*k)
                z=7.47 if k else 9.6
                top=12.7 if k else 28.2
                tube('Suspended chandeliers · stems',BRONZE,[(x,y,z),(x,y,top)],.017,6)
                rings('Suspended chandeliers · bronze hub',GOLD,x,y,[(z-.35,.105),
                      (z-.23,.19),(z+.07,.15),(z+.25,.067)],10)
                for i in range(6):
                    a=i*pi/3
                    dx,dy=.46*cos(a),.46*sin(a)
                    tube('Suspended chandeliers · scrolled arms',BRONZE,
                         [(x,y,z-.09),(x+dx*.55,y+dy*.55,z-.25),(x+dx,y+dy,z-.08),
                          (x+dx,y+dy,z+.06)],.023,6)
                    rings('Suspended chandeliers · glass shades','#ead7aa',x+dx,y+dy,
                          [(z+.005,.059),(z+.07,.081),(z+.25,.049)],8)
