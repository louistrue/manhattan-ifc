"""Build the N106US first-contact scene as flat-colour indexed meshes."""
from collections import defaultdict
from math import cos, pi, radians, sin, sqrt
from pathlib import Path
import sys

import numpy as np
import orjson
from PIL import Image, ImageDraw, ImageFont
from shapely import box, union_all

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from geo import ll, plane

OUTPUT = Path(__file__).with_name("flight.jsonl")
LAT = 40 + 46 / 60 + 16.78 / 3600
LON = -(74 + 20.50 / 3600)
HEADING = 209.9
TRACK = 210.7
TRAVEL = 19.0
PITCH = radians(6)
ROLL = radians(.4)
AXIS_Z = 1.93
NAVY = "#182635"
RED = "#a52730"
WHITE = "#e9e8e1"
GRAY = "#aeb7b8"
METAL = "#b4bec0"
parts = defaultdict(lambda: [[], []])

def project_bearing(bearing):
    angle = radians(bearing)
    return ll(np.array([[LON, LAT], [LON + sin(angle) * .001 / cos(radians(LAT)),
                                       LAT + cos(angle) * .001]]))

touch, ahead = project_bearing(HEADING)
forward = (ahead - touch) / np.linalg.norm(ahead - touch)
right = np.array([forward[1], -forward[0]])
_, ahead = project_bearing(TRACK)
track = (ahead - touch) / np.linalg.norm(ahead - touch)
# The aft underside reaches first contact about 13 m behind this datum.
origin = touch + 13 * forward + TRAVEL * track

def world(points, water=False):
    x, y, z = np.asarray(points, dtype=float).T
    if not water:
        y, z = y*cos(ROLL) + z*sin(ROLL), z*cos(ROLL) - y*sin(ROLL)
        x, z = x*cos(PITCH) + z*sin(PITCH), z*cos(PITCH) - x*sin(PITCH)
        z = z + AXIS_Z
    xy = origin - x[:, None]*forward + y[:, None]*right
    return np.column_stack((xy, z))

def mesh(name, color, points, faces, *, water=False, flip=False):
    pts, tris = parts[name, color]
    offset = len(pts)
    pts.extend(world(points, water))
    if flip:
        tris.extend((c+offset, b+offset, a+offset) for a,b,c in faces)
    else:
        tris.extend((a+offset, b+offset, c+offset) for a,b,c in faces)

def strip(name, color, rows, *, closed=False, water=False, flip=False):
    n = len(rows[0])
    faces = []
    for i in range(len(rows)-1):
        for j in range(n if closed else n-1):
            a, b = i*n+j, i*n+(j+1)%n
            faces.extend(((a,b,a+n),(b,b+n,a+n)))
    mesh(name,color,np.asarray(rows).reshape(-1,3),faces,water=water,flip=flip)

def patch(name,color,uv,place,*,flip=False,refine=False):
    from shapely.geometry import Polygon
    vertices, faces, _ = plane(Polygon(uv))
    if refine:
        triangles = []
        pending = list(vertices[faces])
        while pending:
            a,b,c = pending.pop()
            if max(np.linalg.norm(b-a),np.linalg.norm(c-b),np.linalg.norm(a-c)) <= .18:
                triangles.append((a,b,c))
                continue
            ab,bc,ca = (a+b)/2,(b+c)/2,(c+a)/2
            pending.extend(((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)))
        vertices, inverse = np.unique(np.asarray(triangles).reshape(-1,2),axis=0,return_inverse=True)
        faces = inverse.reshape(-1,3)
    mesh(name,color,[place(*p) for p in vertices],faces,flip=flip)

def ellipse(x,z,rx,rz,count=26):
    return [(x+rx*cos(a),z+rz*sin(a)) for a in np.linspace(0,2*pi,count,endpoint=False)]

def rounded_rect(x,z,w,h,r):
    points = []
    for sx,sz,start in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
        for a in np.radians(np.linspace(start,start+90,6)):
            points.append((x+sx*(w/2-r)+r*cos(a),z+sz*(h/2-r)+r*sin(a)))
    return points

# Aft-positive body stations. Values are x, half-width, upper height, lower depth, centre.
STATIONS = np.array([
    (-18.785,0,0,0,-.36),(-18.70,.32,.25,.25,-.36),(-18.45,.65,.51,.47,-.34),
    (-18.05,.95,.75,.68,-.31),(-17.54,1.20,1.05,.89,-.23),(-16.95,1.51,1.37,1.17,-.13),
    (-16.2,1.76,1.66,1.50,-.07),(-15.35,1.90,1.86,1.77,-.02),
    (-14.15,1.975,1.98,1.96,0),(10.2,1.975,1.98,1.96,0),
    (11.7,1.91,1.94,1.87,.03),(13.2,1.73,1.76,1.58,.12),
    (14.8,1.48,1.45,1.15,.22),(16.25,1.14,1.06,.76,.33),
    (17.5,.78,.68,.47,.43),(18.34,.42,.38,.30,.48),(18.64,.20,.21,.18,.51),
    (18.785,0,0,0,.52)])
from scipy.interpolate import PchipInterpolator
body_section = PchipInterpolator(STATIONS[:,0],STATIONS[:,1:],axis=0)

def hull(x,a):
    width,up,down,mid = body_section(x)
    s = sin(a)
    y,z = width*cos(a),mid+s*(up if s>=0 else down)
    # The NTSB observed outward port buckling and inward starboard crushing.
    # This small submerged deformation is illustrative, preserving the dorsal outline.
    if x > 5 and s < -.46:
        envelope = np.exp(-((x-10.8)/3.4)**2) * ((-s-.46)/.54)**.8
        buckle = .70+.21*sin(14*x+7*a)+.09*sin(29*x-5*a)
        y -= .19*envelope*buckle
        z += .31*envelope*buckle*(1 if y>0 else .44)
    return x,y,z

def skin(side, x, z, lift=.016):
    w,up,down,mid = body_section(x)
    level = z-mid
    ratio = level / (up if level>=0 else down)
    return x, side*(w*sqrt(max(0,1-ratio**2))+lift), z

def side_patch(name,color,points,side,lift=.016,refine=False):
    patch(name,color,points,lambda x,z:skin(side,x,z,lift),flip=(side>0),refine=refine)

def outline(name,color,points,side,width=.016,lift=.022):
    for (x,z),(u,v) in zip(points,points[1:]+points[:1]):
        length = np.hypot(u-x,v-z)
        if length < 1e-7:
            continue
        dx,dz = (v-z)*width/(2*length),(x-u)*width/(2*length)
        side_patch(name,color,[(x-dx,z-dz),(u-dx,v-dz),(u+dx,v+dz),(x+dx,z+dz)],side,lift)

def body():
    xs = sorted(set(np.linspace(-18.785,18.785,240)) | set(STATIONS[:,0]))
    # Nose-on: navy above the two narrow cheatlines, dove grey below.
    bands = [(0,pi, NAVY,80),
             (pi,pi+.053,RED,3),(pi+.053,pi+.090,WHITE,3),
             (pi+.090,2*pi-.090,GRAY,78),(2*pi-.090,2*pi-.053,WHITE,3),
             (2*pi-.053,2*pi,RED,3)]
    for a,b,color,n in bands:
        strip("Fuselage · painted skin",color,[[hull(x,t) for t in np.linspace(a,b,n+1)] for x in xs])
    for side in (1,-1):
        for x in np.r_[np.arange(-13.25,-5.25,.53),[-4.82,-3.96],np.arange(-3.25,8.95,.53)]:
            side_patch("Cabin windows · aluminium bezels", "#b5bec0",rounded_rect(x,.72,.285,.37,.109),side)
            side_patch("Cabin windows · recessed glazing", "#475963",rounded_rect(x,.72,.214,.292,.083),side,.027)
            side_patch("Cabin windows · reflected sky", "#70848e",rounded_rect(x-.028,.756,.099,.145,.047),side,.032)
        for x in [-14.35,10.77]:
            outline("Passenger door seals","#101b26",rounded_rect(x,.51,1.03,1.93,.17),side,.054)
            outline("Passenger door edges", "#a2acac",rounded_rect(x,.51,.98,1.88,.15),side,.023,.029)
            side_patch("Door handles", METAL,rounded_rect(x+.30,.62,.15,.046,.021),side,.037)
        for x in [-4.82,-3.96]:
            outline("Overwing exit edges","#9ba7a9",rounded_rect(x,.58,.68,1.25,.12),side,.024,.029)
            side_patch("Overwing exit placards","#a13c43",rounded_rect(x,.02,.32,.068,.02),side,.03)
        for pane in [
            [(-17.93,.30),(-17.44,.32),(-17.27,.86),(-17.50,.82),(-17.72,.59)],
            [(-17.37,.32),(-16.75,.40),(-16.52,.97),(-17.18,.88)],
            [(-16.66,.41),(-16.10,.50),(-15.91,.89),(-16.43,.98)],
        ]:
            outline("Flight deck window frames","#8b9ca3",pane,side,.072,.036)
            side_patch("Flight deck glazing","#243d4b",pane,side,.044,refine=True)
        side_patch("Flight deck sky reflection","#577482",
                   [(-17.30,.44),(-16.81,.51),(-16.65,.89),(-16.85,.86)],side,.063,refine=True)
        for x,z in [(-16.6,-.42),(-12.5,-.34),(-11.7,-.32),(6.64,-.35),(7.24,-.35),(11.7,-.22)]:
            outline("Fuselage service stencils","#707b7e",ellipse(x,z,.095,.065),side,.013)
        if side == 1:
            for x,z,w,h in [(-11.3,-.94,1.63,1.03),(6.3,-.88,1.71,.96),(9.2,-.78,.92,.75)]:
                outline("Cargo compartment door outlines","#78858a",rounded_rect(x,z,w,h,.11),side,.017)
    for x in [-15.9,4.12,13.1]:
        rows = [[np.add(hull(u,a),(0,.005*cos(a),.005*sin(a))) for a in np.linspace(0,2*pi,173)]
                for u in [x-.008,x+.008]]
        strip("Fuselage skin joints","#839095",rows)

def vector_text(name,text,center,width,height,side,z,font):
    # Convert the font mask into contiguous polygons, including letter counters.
    face = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/"+font,96)
    left,top,right_edge,bottom = face.getbbox(text)
    image = Image.new("L",(right_edge-left,bottom-top))
    ImageDraw.Draw(image).text((-left,-top),text,font=face,fill=255)
    mask = np.array(image) >= 123
    rects = []
    for row,values in enumerate(mask):
        edges = np.flatnonzero(np.diff(np.r_[False,values,False]))
        rects.extend(box(a,row,b,row+1) for a,b in edges.reshape(-1,2))
    shapes = union_all(rects).simplify(.66,preserve_topology=True)
    for poly in getattr(shapes,"geoms",[shapes]):
        uv,faces,_ = plane(poly)
        points = [skin(side,center-side*(u/image.width-.5)*width,
                       z+(.5-v/image.height)*height,.048) for u,v in uv]
        mesh(name,WHITE,points,faces,flip=True)

def flag(side,x,z,w,h):
    side_patch("US registration flag","#dadad3",[(x,z),(x+w,z),(x+w,z+h),(x,z+h)],side,.041)
    for i in range(7):
        zz=z+i*h/7
        low=x if i<3 else x+w*.43
        side_patch("US registration flag · stripes",RED,
                   [(low,zz),(x+w,zz),(x+w,zz+h/14),(low,zz+h/14)],side,.047)
    side_patch("US registration flag · canton","#344960",
               [(x,z+h*.43),(x+w*.43,z+h*.43),(x+w*.43,z+h),(x,z+h)],side,.047)

def livery():
    for side in (-1,1):
        vector_text("U·S AIRWAYS · fuselage titles","U·S AIRWAYS",-6.92,9.05,.61,side,1.43,"DejaVuSerif-Bold.ttf")
        vector_text("N106US · registration","N106US",7.97,1.55,.255,side,1.39,"DejaVuSans-Bold.ttf")
        vector_text("106 · fleet marking","106",-14.4,.24,.073,side,.48,"DejaVuSans-Bold.ttf")
        flag(side,6.15,1.28,.46,.23)
        # The forward emblem is a grey flag over navy in this US Airways scheme.
        for i in range(4):
            z=1.13+.10*i
            x=-12.86 if i<2 else -12.52
            side_patch("Forward US Airways flag","#b4c1c3",[(x,z),(-11.71,z),(-11.71,z+.049),(x,z+.049)],side,.039)
        side_patch("Forward US Airways flag","#b4c1c3",[(-12.86,1.31),(-12.59,1.31),(-12.59,1.52),(-12.86,1.52)],side,.039)

# Span, leading edge, trailing edge, reference height, thickness/chord.
WING = np.array([
    (.85,-6.73,4.58,-.81,.148),(1.95,-6.05,4.36,-.87,.144),
    (3.5,-4.77,4.02,-.82,.137),(5.75,-3.53,3.78,-.67,.127),
    (7.0,-2.83,3.63,-.54,.116),(9.2,-1.68,4.03,-.36,.109),
    (11.8,-.31,5.11,-.12,.101),(14.4,1.03,6.11,.14,.095),
    (16.82,2.27,6.75,.42,.075),(17.05,2.56,6.53,.46,.054)])
TAIL = np.array([
    (.10,10.35,16.86,.34,.123),(1.25,11.46,17.15,.49,.109),
    (3.0,12.60,17.52,.73,.101),(5.2,14.12,18.04,1.04,.092),
    (6.24,14.79,18.28,1.19,.081)])
FIN = np.array([
    (1.08,10.15,16.05,0,.135),(1.7,11.40,16.42,0,.119),
    (2.2,12.17,16.72,0,.117),(3.15,13.01,17.04,0,.110),
    (4.67,14.14,17.45,0,.103),(5.51,14.82,17.72,0,.091),
    (6.35,15.43,17.98,0,.081),(6.78,15.78,18.05,0,.065),
    (6.89,15.92,18.01,0,.027)])
def airfoil(section, side, span,chord,upper=True,deployed=False,vertical=False,raise_by=0):
    le,te,ref,thickness=[np.interp(span,section[:,0],column) for column in section[:,1:].T]
    length=te-le
    p=chord
    z=5*thickness*length*(.2969*sqrt(p)-.126*p-.3516*p*p+.2843*p**3-.1036*p**4)
    z=ref+(z if upper else -z)+raise_by
    x=le+length*p
    if deployed and p>.65:
        extra=(p-.65)*length
        x+=.04+.17*(p-.65)/.35
        z-=extra*.268
    if deployed and p<.095:
        x-=.145*(1-p/.095)
        z-=.059*(1-p/.095)
    return (x,side*z,span) if vertical else (x,side*span,z)

def surface(name, section, side, s0,s1,c0,c1,color,*,deployed=False,vertical=False):
    spans=np.linspace(s0,s1,max(3,int((s1-s0)*9)+1))
    chords=np.linspace(c0,c1,max(4,int((c1-c0)*32)+1))
    def point(s,c,upper):
        return airfoil(section,side,s,c,upper,deployed,vertical)
    upper=[[point(s,c,True) for c in chords] for s in spans]
    lower=[[point(s,c,False) for c in chords] for s in spans]
    reverse=(side<0) != vertical
    strip(name,color,upper,flip=reverse)
    strip(name,color,lower,flip=not reverse)
    strip(name,color,[lower[0],upper[0]],flip=reverse)
    strip(name,color,[upper[-1],lower[-1]],flip=reverse)
    strip(name,color,[[u[0] for u in upper],[l[0] for l in lower]],flip=reverse)
    strip(name,color,[[l[-1] for l in lower],[u[-1] for u in upper]],flip=reverse)

def tube(name,color,stations,centre_y,centre_z,count=64):
    rows=[[(x,centre_y+ry*cos(a),centre_z+rz*sin(a)) for a in np.linspace(0,2*pi,count,endpoint=False)]
          for x,ry,rz in stations]
    strip(name,color,rows,closed=True)

def wings():
    for side,name in ((-1,"Port"),(1,"Starboard")):
        for a,b in zip(WING[:,0],WING[1:,0]):
            surface(name+" wing · slats",WING,side,a,b,0,.091,"#bbbfbd",deployed=True)
            surface(name+" wing · leading edge",WING,side,a,b,.092,.18,"#a8b1b4")
            surface(name+" wing · centre box",WING,side,a,b,.18,.65,"#929da1")
            if a>=11.8 or b <= 1.95:
                surface(name+" wing · aileron and root trailing edge",WING,side,a,b,.655,1,GRAY)
            else:
                seam=.055 if a in (1.95,7.0) else 0
                surface(name+" wing · flaps",WING,side,a+seam,b,.655,1,"#a9b2b2",deployed=True)
                surface(name+" wing · spoiler panels",WING,side,a+.056,b-.045,.51,.63,"#9fa9ab")
        for span,x in [(3.85,2.23),(6.7,2.86),(10.2,3.53),(12.6,4.47)]:
            tube(name+" wing · flap track fairings","#a9b1b2",
                 [(x-.60,0,0),(x-.39,.16,.17),(x,.19,.23),(x+1.1,.092,.11),(x+1.65,0,0)],
                 side*span,airfoil(WING,side,span,.70)[2]-.48,28)
        winglet = np.array([(-.31,4.52,5.05,16.97,.10),(.46,3.71,5.30,16.97,.10),
                           (1.05,4.30,5.57,16.95,.10),(1.29,4.69,5.63,16.90,.055)])
        surface(name+" wingtip fence",winglet,side,-.31,1.20,0,1,NAVY,vertical=True)
        surface(name+" wingtip fence · red tip",winglet,side,1.20,1.29,0,1,RED,vertical=True)
        tube(name+" navigation light","#b93834" if side<0 else "#298b70",
             [(2.54,0,0),(2.62,.117,.07),(2.83,.101,.075),(2.98,0,0)],side*16.93,.48,24)
        for a,b in zip(TAIL[:,0],TAIL[1:,0]):
            surface(name+" horizontal stabilizer",TAIL,side,a,b,0,.69,"#a4aeb1")
            surface(name+" elevator",TAIL,side,a,b,.696,1,"#b7bfc0")
        # Rounded wing/body fairing wraps the ventral centre section.
        tube(name+" wing-to-body fairing",GRAY,
             [(-7.85,0,0),(-6.20,.44,.26),(-4.90,.70,.55),(-1,.81,.57),
              (1.7,.74,.50),(4.4,.48,.33),(6.55,.18,.20),(7.4,0,0)],
             side*1.52,-.99)
    for side in (-1,1):
        for a,b,color in [(1.08,6.04,NAVY),(6.04,6.25,WHITE),(6.25,6.89,RED)]:
            # Full-section halves are emitted once per side with separate upper skins.
            fin_skin(side,a,b,color)
        def flag_xy(x,z):
            le,te=np.interp(z,FIN[:,0],FIN[:,1]),np.interp(z,FIN[:,0],FIN[:,2])
            p=np.clip((x-le)/(te-le),0,1)
            return airfoil(FIN,side,z,p,True,vertical=True,raise_by=.026)
        for i in range(5):
            z=3.28+.258*i
            x=14.61 if i<3 else 15.14
            patch("Vertical tail · flag stripes","#b8c5c7",[(x,z),(16.78,z),(16.78,z+.128),(x,z+.128)],
                  flag_xy,flip=side>0,refine=True)
        patch("Vertical tail · flag canton","#b8c5c7",[(14.61,4.02),(15.04,4.02),(15.04,4.44),(14.61,4.44)],
              flag_xy,flip=side>0,refine=True)
    tube("Tail cone · APU exhaust rim","#68767a",[(18.56,.21,.20),(18.74,.14,.13),(18.83,.125,.111),
                                                 (18.833,.087,.078),(18.76,.075,.071)],0,.51)
    tube("Tail cone · APU exhaust cavity","#242c30",[(18.76,.075,.071),(18.66,0,0)],0,.51)
    for x,size in [(-5.56,.24),(.80,.17),(5.91,.31)]:
        y,z=.03,hull(x,pi/2)[2]
        mesh("VHF aerials",WHITE,[(x-.15,y,z),(x+.23,y,z),(x+.18,y,z+size),
                                 (x-.15,y+.034,z),(x+.23,y+.034,z),(x+.18,y+.034,z+size)],
             [(0,1,2),(5,4,3),(0,3,4),(0,4,1),(1,4,5),(1,5,2),(2,5,3),(2,3,0)])
    for x,z in [(-3.15,2.0),(.72,-1.97)]:
        tube("Red anti-collision beacon",RED,[(x-.108,0,0),(x-.071,.10,.066),(x+.075,.10,.066),(x+.115,0,0)],0,z,24)

def fin_skin(side,a,b,color):
    zz=sorted(set(np.linspace(a,b,max(5,round((b-a)*19))) ) | {z for z in FIN[:,0] if a<z<b})
    for c0,c1,name in [(0,.20,"leading edge"),(.20,.753,"fin"),(.758,1,"rudder")]:
        cs=np.linspace(c0,c1,15)
        rows=[[airfoil(FIN,side,z,c,True,vertical=True) for c in cs] for z in zz]
        strip("Vertical tail · "+name,color,rows,flip=side>0)

def engines():
    y,z=5.595,-1.88
    for side,name in ((-1,"Port"),(1,"Starboard")):
        tube(name+" engine pylon",GRAY,
             [(-5.53,0,0),(-5.17,.19,.23),(-4.35,.30,.56),(-3.28,.29,.69),
              (-2.27,.21,.51),(-1.11,.09,.20),(-.73,0,0)],side*y,-1.10,48)
    tube("Port pylon · exposed mount","#465257",
         [(-4.94,0,0),(-4.87,.24,.085),(-3.51,.23,.12),(-3.35,0,0)],-y,-1.63,32)
    # Front to back on the outside, back to front on the inner duct.
    tube("Starboard CFM56 · aluminium intake lip",METAL,
         [(-5.86,.907,.895),(-5.97,.956,.948),(-5.99,1.014,1.008),(-5.94,1.06,1.052),
          (-5.83,1.094,1.077),(-5.66,1.11,1.089)],y,z,96)
    tube("Starboard CFM56 · nacelle",GRAY,
         [(-5.66,1.11,1.089),(-5.21,1.16,1.120),(-4.68,1.175,1.12),(-3.89,1.12,1.06),
          (-3.27,1.03,.965),(-2.95,.92,.88),(-2.83,.859,.82)],y,z,96)
    tube("Starboard CFM56 · intake liner","#5b6a70",
         [(-4.64,.91,.893),(-5.21,.924,.906),(-5.64,.901,.88),(-5.86,.907,.895)],y,z,96)
    tube("Starboard CFM56 · fan shadow","#24313a",[(-4.52,.01,.01),(-4.64,.91,.893)],y,z,96)
    tube("Starboard CFM56 · nozzle and exhaust","#626766",
         [(-2.83,.859,.82),(-2.64,.78,.74),(-2.52,.654,.622),(-2.19,.55,.51),
          (-2.08,.51,.47),(-2.05,.43,.405),(-2.14,.35,.33),(-2.42,.32,.30)],y,z,96)
    tube("Starboard CFM56 · hot plug","#5d5750",
         [(-2.5,.24,.24),(-2.24,.257,.251),(-2.01,.20,.193),(-1.88,.09,.081),(-1.87,0,0)],y,z)
    tube("Starboard CFM56 · spinner","#38454b",
         [(-5.23,0,0),(-5.19,.074,.074),(-5.08,.118,.118),(-4.92,.163,.163),
          (-4.76,.196,.196),(-4.61,.20,.20)],y,z)
    for i in range(36):
        angle=2*pi*i/36
        rows=[]
        for t in np.linspace(0,1,10):
            radius=.174+.694*t
            a=angle+.47*t**1.3
            chord=.045+.075*sin(pi*t*.88)
            rows.append([(-4.88+.19*t+.23*u,
                          y+radius*cos(a+u*chord/radius),
                          z+radius*sin(a+u*chord/radius)) for u in (0,.5,1)])
        color=["#66777e","#5c6e77","#76848a"][i%3]
        strip("Starboard CFM56 · swept fan blades",color,rows,flip=True)
        mid_angle=angle+.47*.56**1.3
        shroud=[(-4.70,y+r*cos(mid_angle+a),z+r*sin(mid_angle+a))
                for r,a in [(.55,0),(.60,.12),(.60,.19),(.55,.06)]]
        mesh("Starboard CFM56 · midspan blade shrouds","#78878a",shroud,[(0,2,1),(0,3,2)])
    swirl=[]
    for t in np.linspace(0,1,30):
        a=t*1.73*pi
        r=.012+.132*t
        x=np.interp(r,[0,.074,.118,.163,.196],[-5.23,-5.19,-5.08,-4.92,-4.76])-.007
        swirl.append([(x,y+(r+dr)*cos(a),z+(r+dr)*sin(a)) for dr in [-.009,.009]])
    strip("Starboard CFM56 · spinner spiral","#c6cdcc",swirl,flip=True)
    for x,r in [(-5.30,1.157),(-4.66,1.174),(-3.83,1.114)]:
        tube("Starboard CFM56 · cowling seams","#839298",[(x-.007,r,r*.953),(x+.007,r,r*.953)],y,z)

def wake():
    rng=np.random.default_rng(1549)
    colors=["#63808a","#7c969e","#a2b9bf","#c3d5d8","#e0e9e7"]
    # Two nacelle/pylon disturbance tracks and a widening aft-belly sheet.
    for lateral,start,length,width,count in [(5.5,-5.1,29,2.2,540),
                                             (-5.5,-3.8,29,3.1,740),(0,4.7,34,4.0,1010)]:
        for _ in range(count):
            t=rng.random()
            x=start+t*length
            y=lateral*(1+.22*t)+rng.normal(0,width*(.12+.48*t))
            long=rng.uniform(.10,1.35)*(1+t*.45)
            wide=rng.uniform(.027,.48)*(1+t*.63)
            z=.026+rng.uniform(.005,.026)
            c=colors[rng.choice(5,p=[.16,.20,.28,.24,.12])]
            points=[(x-long,y,z),(x-long*.55,y-wide*.62,z+.004),
                    (x+long*.42,y-wide,z),(x+long,y+wide*.17,z),
                    (x+long*.48,y+wide*.82,z+.003),(x-long*.26,y+wide,z)]
            mesh("Hudson · broken foam and aerated water",c,points,
                 [(0,1,5),(1,2,5),(2,3,4),(2,4,5)],water=True)
    for side in (-1,1):
        # Spray ribbons fold out and back, with sparse ballistic droplets at their ends.
        for i in range(34):
            x0=rng.uniform(-4.9,12.5)
            y0=side*rng.uniform(2.1,5.5)
            length=rng.uniform(1.1,8.0)
            height=rng.uniform(.12,1.5)
            reach=rng.uniform(.42,4.7)
            rows=[]
            for t in np.linspace(0,1,14):
                xx=x0+length*t
                yy=y0+side*reach*t
                zz=.05+height*4*t*(1-t)
                width=.008+rng.uniform(.025,.25)*sin(pi*t)
                rows.append([(xx-width,yy,zz),(xx+width,yy,zz-.016)])
            strip("Hudson · torn impact spray sheets",
                  colors[(i%3)+2],rows,water=True,flip=side>0)
            strip("Hudson · reverse face of impact spray",
                  colors[(i%3)+2],rows,water=True,flip=side<0)
        for i in range(950):
            t=rng.random()
            x=rng.uniform(-5,29)
            y=side*rng.uniform(1.6,11.2)
            height=rng.uniform(.04,1.7)*sin(pi*t)**1.25*max(.12,1-(x+5)/41)
            z=.04+height
            r=rng.uniform(.013,.076)
            points=[(x-r*1.75,y,z),(x,y-r,z),(x+r*1.75,y,z),
                    (x,y+r,z),(x+.10*r,y,z+r),(x-.19*r,y,z-r*.37)]
            mesh("Hudson · suspended spray",colors[2+i%3],points,
                 [(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)],water=True)

def write_output():
    total=objects=0
    temporary=OUTPUT.with_suffix(".jsonl.tmp")
    with temporary.open("wb") as stream:
        for (name,color),(pts,triangles) in parts.items():
            coordinates=np.array(pts).round(4)
            assert np.isfinite(coordinates).all()
            faces=np.array(triangles,dtype=np.int32)
            assert faces.min()>=0 and faces.max()<len(coordinates)
            a,b,c=coordinates[faces].transpose(1,0,2)
            faces=faces[np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-9]
            # Remap only the vertices referenced by each emitted chunk.
            for start in range(0,len(faces),10000):
                chunk=faces[start:start+10000]
                used,indices=np.unique(chunk,return_inverse=True)
                assert len(used)<=30000
                label=f"{name} [{start//10000+1}]" if len(faces)>10000 else name
                stream.write(orjson.dumps([label,color,np.ascontiguousarray(coordinates[used]),
                                          np.ascontiguousarray(indices.reshape(-1,3))],
                                          option=orjson.OPT_SERIALIZE_NUMPY)+b"\n")
                total+=len(chunk)
                objects+=1
    assert 0<total<=250000, total
    temporary.replace(OUTPUT)
    print(f"{objects} objects, {total:,} triangles")
    print(f"First contact XY {touch}, aircraft datum XY {origin}, heading {HEADING}° true")

if __name__ == "__main__":
    body()
    livery()
    wings()
    engines()
    wake()
    write_output()
