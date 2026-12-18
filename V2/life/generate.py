"""Build static, terrain-fitted Manhattan street-life meshes. Run from Manhattan."""
from collections import Counter, defaultdict
from math import cos, sin, tau
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, str(Path.cwd()))
import geo
import relief

ROOT = Path(__file__).resolve().parent
STREET = ROOT.parent / 'street'
relief.grid[:] = np.load('grade.npy')
rng = np.random.default_rng(481)
BLACK = '#29282a'
GLASS = '#394953'
RUBBER = '#202124'
CHROME = '#aab2b5'


def unit(v):
    return v / np.linalg.norm(v)


def left(v):
    return np.array([-v[1], v[0]])


def read(path):
    return geo.j.loads(path.read_bytes())['features']


class Mesh:
    def __init__(self):
        self.parts = defaultdict(lambda: ([], []))

    def add(self, color, vertices, faces):
        vs, ts = self.parts[color]
        ts.extend(tuple(len(vs) + i for i in face) for face in faces)
        vs.extend(vertices)

    def loft(self, color, rings):
        n = len(rings[0])
        t = [(0, i+1, i) for i in range(1, n-1)]
        for k in range(len(rings)-1):
            for i in range(n):
                a, b = k*n+i, k*n+(i+1)%n
                t.extend(((a,b,b+n), (a,b+n,a+n)))
        k = (len(rings)-1)*n
        t.extend((k,k+i,k+i+1) for i in range(1,n-1))
        self.add(color, [v for ring in rings for v in ring], t)

    def box(self, color, x, y, z, length, width, height, chamfer=.022):
        self.shell(color, [(z,x-length/2,x+length/2,width/2),
                           (z+height,x-length/2,x+length/2,width/2)], y, chamfer)

    def shell(self, color, levels, y=0, c=.12):
        self.loft(color, [[(x,y+b,z) for x,b in
            [(a,-w+c),(a+c,-w),(b-c,-w),(b,-w+c),
             (b,w-c),(b-c,w),(a+c,w),(a,w-c)]] for z,a,b,w in levels])

    def tube(self, color, start, end, r0, r1=None, n=12):
        a,b = np.asarray(start),np.asarray(end)
        axis = unit(b-a)
        ref = (1,0,0) if abs(axis[0]) < .8 else (0,1,0)
        u = unit(np.cross(ref,axis))
        v = np.cross(axis,u)
        self.loft(color, [[p+r*(cos(tau*i/n)*u+sin(tau*i/n)*v) for i in range(n)]
            for p,r in ((a,r0),(b,r0 if r1 is None else r1))])

    def ellipsoid(self, color, center, radii, n=10, lat=7):
        c,r = np.asarray(center),np.asarray(radii)
        rings = [[c+r*(cos(a)*cos(tau*i/n),cos(a)*sin(tau*i/n),sin(a))
                  for i in range(n)] for a in np.linspace(-np.pi/2,np.pi/2,lat+1)[1:-1]]
        vs = [v for ring in rings for v in ring]
        ts = []
        for k in range(len(rings)-1):
            for i in range(n):
                a,b = k*n+i,k*n+(i+1)%n
                ts.extend(((a,b,b+n),(a,b+n,a+n)))
        low, high = len(vs), len(vs)+1
        vs.extend([c-(0,0,r[2]), c+(0,0,r[2])])
        for i in range(n):
            j = (i+1)%n
            ts.extend(((low,j,i),(high,low-n+i,low-n+j)))
        self.add(color,vs,ts)

    def panel(self, color, a,b,c,d):
        self.add(color, [a,b,c,d], [(0,1,2),(0,2,3)])


VEHICLES = {
    'Taxi sedan': (4.89,1.84,1.47,'#f7b914'),
    'Taxi minivan': (5.15,1.99,1.76,'#ffbf17'),
    'Delivery van': (5.53,2.05,2.57,'#edeae3'),
    'Sedan': (4.71,1.82,1.45,'#536475'),
    'Crossover': (4.63,1.88,1.66,'#a64d3e'),
}


def vehicle(kind):
    m = Mesh()
    length,width,height,col = VEHICLES[kind]
    x,y = length/2,width/2
    van = kind == 'Delivery van'
    high = van or kind in ('Taxi minivan','Crossover')
    belt = 1.08 if high else .92
    rear = -.93*x if high else -.57*x
    rear_top = rear+.11 if high else rear+.33
    front,front_top = .66*x,.24*x
    m.shell(col,[(.34,-.91*x,.90*x,.72*y),(.50,-x,x,.98*y),
                 (belt-.12,-x,x,y),(belt,-.96*x,.96*x,.94*y)])
    m.shell(col,[(belt-.025,rear,front,.93*y),(height-.12,rear_top,front_top,.79*y),
                 (height,rear_top+.11,front_top-.12,.71*y)])
    z0,z1 = belt+.055,height-.16
    t0,t1 = (z0-belt+.025)/(height-.12-belt+.025),(z1-belt+.025)/(height-.12-belt+.025)
    edge = lambda t: y*(.93-.14*t)+.004
    end = lambda a,b,t: a+(b-a)*t
    for side in (-1,1):
        for lo,hi in ([(.67,.94)] if van else [(.035,.29),(.32,.58),(.61,.94)]):
            pts = []
            for t,z,r in ((t0,z0,lo),(t0,z0,hi),(t1,z1,hi),(t1,z1,lo)):
                a,b = end(rear,rear_top,t),end(front,front_top,t)
                pts.append((a+(b-a)*r,side*edge(t),z))
            m.panel(GLASS, *(pts if side < 0 else pts[::-1]))
        for dx in ([-.2,.40] if van else [-.76,.35]):
            m.box(CHROME,dx,side*y*.978,belt-.10,.15,.035,.033,.009)
        m.tube(BLACK,(.86,side*y*.88,belt+.04),(.89,side*y*1.05,belt+.12),.025)
        m.ellipsoid(col,(.89,side*y*1.08,belt+.14),(.10,.079,.06))
        m.box('#eae9d8',x-.014,side*y*.69,belt-.20,.05,.30,.115)
        m.box('#b5252d',-x+.014,side*y*.73,belt-.18,.05,.24,.14)
        m.box('#ec882d',x-.015,side*y*.88,belt-.21,.045,.09,.085)
        for ax in (-.61*x,.60*x):
            # Three tire bands leave a rounded shoulder and expose the rim.
            for a,b,r,s in [(.76,.81,.285,.33),(.81,1.015,.33,.33),(1.015,1.06,.33,.286)]:
                m.tube(RUBBER,(ax,side*y*a,.33),(ax,side*y*b,.33),r,s,24)
            m.tube('#81878a',(ax,side*y*1.065,.33),(ax,side*y*1.077,.33),.204,n=20)
            for i in range(6):
                ang = tau*i/6
                m.tube(CHROME,(ax,side*y*1.082,.33),
                       (ax+.166*cos(ang),side*y*1.082,.33+.166*sin(ang)),.018,n=8)
            m.tube('#53565b',(ax,side*y*1.082,.33),(ax,side*y*1.097,.33),.055)
    for a,b,sign in [(front,front_top,1)]+([] if van else [(rear,rear_top,-1)]):
        f0,f1 = end(a,b,t0)+.006*sign,end(a,b,t1)+.006*sign
        pts = [(f0,-edge(t0)*.87,z0),(f0,edge(t0)*.87,z0),
               (f1,edge(t1)*.85,z1),(f1,-edge(t1)*.85,z1)]
        m.panel(GLASS,*(pts if sign==1 else pts[::-1]))
    m.box(BLACK,x-.009,0,belt-.31,.061,.94,.17)
    for z in np.linspace(belt-.282,belt-.17,4):
        m.box('#6d7478',x+.024,0,z,.008,.80,.012,.003)
    for sign in (-1,1):
        m.box('#e4be45',sign*(x+.012),0,.51,.032,.31,.126,.012)
        m.box(BLACK,sign*(x+.031),0,.56,.01,.25,.014,.004)
    if kind.startswith('Taxi'):
        m.box(BLACK,-.14,0,height-.012,.38,.63,.058)
        m.shell('#f7ce64',[(height+.04,-.33,.04,.30),(height+.19,-.27,-.01,.24)],c=.035)
        for side in (-1,1):
            door = side*(y+.007)
            m.tube('#262624',(.31,door,belt-.29),(.31,door+side*.006,belt-.29),
                   .147,n=24)
            m.box(col,.31,door+side*.009,belt-.245,.164,.005,.037,.002)
            m.box(col,.31,door+side*.009,belt-.379,.040,.005,.137,.002)
            for i in range(4):
                m.box('#262624',-.78+i*.077,door,belt-.37,.046,.011,.083,.004)
    if van:
        for side in (-1,1):
            m.box('#253e59',-.63,side*y*.855,1.48,1.73,.035,.18)
            m.box('#e37330',-.63,side*y*.843,1.37,1.73,.035,.071)
        for yy in (-.62,.62):
            m.box('#333c43',rear_top-.11,yy,1.17,.029,.35,.07)
    return m


def pedestrian(i, riding=False):
    m = Mesh()
    skin = ['#ac7351','#794932','#d0a47e','#936445','#e0b393'][i%5]
    jacket = ['#3e5c69','#a4483e','#bd9c65','#3b3b46','#607254','#626186'][i%6]
    pants = ['#333845','#454949','#283e57','#65594c'][i%4]
    hair = ['#2b201d','#514034','#2b2828','#83563b'][i%4]
    stride = (1 if i%2 else -1)*(.14+.045*(i%4))
    hip = (-.16,0,.97) if riding else (0,0,.88)
    chest = (.09,0,1.30) if riding else (.012,0,1.28)
    for side in (-1,1):
        y = side*.10
        ankle = (side*.13,y,.25+side*.055) if riding else (side*stride,y,.085)
        knee = (.32,y,.66+side*.07) if riding else (-side*stride*.29,y,.47)
        m.tube(pants,(hip[0],y,hip[2]),knee,.096,.066)
        m.tube(pants,knee,ankle,.070,.041)
        m.ellipsoid('#e3dfd3' if i%3==1 else BLACK,
            (ankle[0]+.050,y,ankle[2]-.025),(.125,.053,.060))
        shoulder = (chest[0],side*.181,chest[2]-.015)
        elbow = (.34,side*.20,1.16) if riding else (-side*stride*.65,side*.218,1.08)
        hand = (.53,side*.235,1.14) if riding else (-side*stride,side*.228,.92)
        m.tube(jacket,shoulder,elbow,.078,.054)
        m.tube(jacket,elbow,hand,.058,.038)
        m.ellipsoid(skin,hand,(.044,.037,.060))
        if not riding and side==1 and i%4==1:
            m.box('#b78850',hand[0],.24,.60,.22,.17,.25,.025)
            for off in (-.054,.054):
                m.tube('#7d5b37',(hand[0]+off,.22,.843),hand,.009,n=8)
    m.ellipsoid(pants,hip,(.112,.167,.123))
    m.ellipsoid(jacket,((hip[0]+chest[0])/2,0,1.12),(.123,.205,.255))
    m.tube(skin,(chest[0],0,1.31),(chest[0]+.012,0,1.44),.058)
    hx = chest[0]+.023
    m.ellipsoid(skin,(hx,0,1.514),(.103,.083,.127),16)
    m.ellipsoid('#e09532' if riding else hair,(hx-.022,0,1.582),
                (.106,.093,.081),16)
    m.ellipsoid(skin,(hx+.092,0,1.508),(.032,.023,.026))
    for side in (-1,1):
        m.ellipsoid(skin,(hx-.005,side*.083,1.505),(.023,.015,.034))
        m.ellipsoid('#342728',(hx+.086,side*.043,1.538),(.012,.011,.007),8,5)
    if i%3==0:
        m.ellipsoid('#44434a',(chest[0]-.125,0,1.18),(.105,.156,.193))
    return m


def bicycle(i):
    m = pedestrian(i, True)
    for x in (-.56,.58):
        wheel_steps, tire_steps = 32, 8
        wheel = []
        for j in range(wheel_steps):
            ang = tau*j/wheel_steps
            for k in range(tire_steps):
                rim = tau*k/tire_steps
                radius = .324+.026*cos(rim)
                wheel.append((x+radius*cos(ang),.026*sin(rim),.35+radius*sin(ang)))
        faces = []
        for j in range(wheel_steps):
            for k in range(tire_steps):
                a = j*tire_steps+k
                b = j*tire_steps+(k+1)%tire_steps
                c = (j+1)%wheel_steps*tire_steps+(k+1)%tire_steps
                d = (j+1)%wheel_steps*tire_steps+k
                faces.extend(((a,b,c),(a,c,d)))
        m.add(RUBBER,wheel,faces)
        for j in range(16):
            angle = tau*j/16
            m.tube(CHROME,(x,.026*(-1)**j,.35),
                   (x+.305*cos(angle),0,.35+.305*sin(angle)),.0035,n=6)
        m.tube('#73797e',(x,-.045,.35),(x,.045,.35),.032)
    crank,seat,head = (0,0,.435),(-.18,0,.89),(.47,0,.92)
    for a,b in [(crank,seat),(seat,head),(head,crank),(seat,(-.56,0,.35)),
                (crank,(-.56,0,.35)),(head,(.58,0,.35)),(head,(.52,0,1.14))]:
        m.tube('#24749b' if i%2==0 else '#ae5638',a,b,.026)
    m.box(BLACK,-.18,0,.89,.25,.15,.057)
    m.tube(BLACK,(.52,-.25,1.14),(.52,.25,1.14),.019)
    for x,col in [(-.67,'#cf3431'),(.60,'#ebeee4')]:
        m.box(col,x,0,.74,.05,.09,.05)
    return m


CAMERA = Point(-533,-6646)
# Triangle covers both Broadway-facing and Broome-facing ground-floor bays.
VIEW = Polygon([(-535,-6648),(-508,-6626),(-490,-6659)]).buffer(.65)
ZONES = {
    'SoHo': (-532.9,-6644.,145,26,65),
    'Times Square': (633.,-2612.,86,10,31),
    'Grand Central': (1340.,-3192.,92,10,26),
}


def nearby_polygons(features, zone_points):
    # A geographic bbox rejection avoids projecting the city-wide datasets.
    inverse = geo.pyproj.Transformer.from_crs(32618,4326,always_xy=True)
    lon,lat = inverse.transform(zone_points[:,0]+585000,zone_points[:,1]+4515000)
    bounds = [(x-.0035,y-.003,y+.003,x+.0035) for x,y in zip(lon,lat)]
    for f in features:
        geometry = f['geometry']
        if not geometry:
            continue
        polygons = geometry['coordinates']
        if geometry['type'] == 'Polygon':
            polygons = [polygons]
        for rings in polygons:
            if not rings or not rings[0]:
                continue
            xs,ys = zip(*(p[:2] for p in rings[0]))
            if not any(max(xs)>=x0 and min(xs)<=x1 and max(ys)>=y0 and min(ys)<=y1
                       for x0,y0,y1,x1 in bounds):
                continue
            g = geo.project({'type':'Polygon','coordinates':rings})
            yield from geo.polys(geo.s.make_valid(g))


def footprint(p, u, length, width):
    a,b = u*length/2,left(u)*width/2
    return Polygon([p-a-b,p+a-b,p+a+b,p-a+b])


def spatial_data():
    coords = np.array([zone[:2] for zone in ZONES.values()])
    road = list(nearby_polygons(geo.features('road'),coords))
    buildings = list(nearby_polygons(geo.features('buildings'),coords))
    sidewalks = []
    for path in sorted(STREET.glob('side-retry-*.geojson')):
        sidewalks.extend(nearby_polygons(read(path),coords))
    assert road and buildings and sidewalks, 'Local road, footprint and sidewalk source data required'
    centers = []
    for f in read(STREET/'center.geojson'):
        prop = f['properties']
        if prop.get('trafdir') not in ('FT','TF','TW') or prop.get('rw_type') != '1':
            continue
        for ring in f['geometry']['coordinates']:
            line = LineString(geo.ll(np.array(ring)))
            if not any(line.distance(Point(*xy)) < 170 for xy in coords):
                continue
            if min(line.length, float(prop['streetwidth'] or 0)) < 12:
                continue
            centers.append((line, prop))
    return road,buildings,sidewalks,centers


def frame(line, d):
    p = np.asarray(line.interpolate(d).coords[0])
    a = np.asarray(line.interpolate(max(0,d-1)).coords[0])
    b = np.asarray(line.interpolate(min(line.length,d+1)).coords[0])
    return p,unit(b-a)


def furniture_obstacles():
    """Project low furniture triangles into local collision masks."""
    shapes = defaultdict(list)
    with (STREET/'furniture.jsonl').open('rb') as source:
        for row in source:
            _,_,vertices,triangles,*_ = geo.j.loads(row)
            v = np.array(vertices)
            t = np.array(triangles)
            for zone,(x,y,radius,*_) in ZONES.items():
                near = np.all(np.abs(v[:,:2]-[x,y])<radius+12,axis=1)
                if not near.any():
                    continue
                low = np.zeros(len(v),dtype=bool)
                low[near] = v[near,2]-relief.elev(v[near,:2]) < 2.85
                for tri in t[low[t].any(axis=1)]:
                    shapes[zone].append(Polygon(v[tri,:2]).buffer(.12,quad_segs=2))
    return {zone: geo.s.union_all(shapes[zone]) for zone in ZONES}


def emit(out, mesh, name, pos, direction, offset, counts):
    basis = np.array([direction,left(direction)])
    for color,(verts,faces) in mesh.parts.items():
        v = np.asarray(verts,dtype=float)
        v[:,:2] = v[:,:2]@basis + pos
        v[:,2] += relief.elev(v[:,:2]) + offset
        v = v.round(3)
        t = np.asarray(faces)
        a,b,c = v[t].transpose(1,0,2)
        n = np.cross(b-a,c-a)
        t = np.ascontiguousarray(t[(n*n).sum(axis=1)>1.e-12])
        assert len(v)<=30000 and len(t) and np.isfinite(v).all()
        assert t.min()>=0 and t.max()<len(v)
        out.write(geo.j.dumps([name,color,v,t],option=geo.j.OPT_SERIALIZE_NUMPY)+b'\n')
        counts['packets'] += 1
        counts['triangles'] += len(t)


def run():
    roads,buildings,sidewalks,centers = spatial_data()
    obstacles = furniture_obstacles()
    counts = Counter()
    placements = []
    with (ROOT/'life.pending').open('wb') as out:
        for zone,(x,y,radius,n_vehicles,n_walkers) in ZONES.items():
            anchor = Point(x,y)
            area = anchor.buffer(radius+15)
            local = lambda polys: geo.s.union_all([g for g in polys if g.intersects(area)])
            road = local(roads)
            walls = local(buildings).buffer(.34)
            barriers = walls.union(obstacles[zone])
            walk = local(sidewalks).difference(road.buffer(.32)).difference(barriers)
            road = road.buffer(-.16).difference(barriers)
            occupied = []
            traffic = []
            walkers = []
            for line,prop in centers:
                if not line.intersects(area):
                    continue
                width = float(prop['streetwidth'])*.3048
                name = prop['full_street_name']
                code = prop['trafdir']
                for d in np.arange(11.,line.length-10.,4.6):
                    p,u = frame(line,d)
                    if np.linalg.norm(p-[x,y])>radius:
                        continue
                    for sign in (1,-1) if code=='TW' else ((-1,) if code=='TF' else (1,)):
                        v = u*sign
                        lanes = int(prop['number_travel_lanes'] or 1)
                        offsets = (-max(1.65,width*.15),) if code=='TW' else (
                            (0.,) if lanes==1 else (-min(2.3,width*.17), min(2.3,width*.17)))
                        for dy in offsets:
                            traffic.append((p+left(v)*dy,v,name,code))
                    for side in (-1,1):
                        for dy in np.arange(max(2.,width/2-1.0),width/2+5.,.7):
                            walkers.append((p+left(u)*(side*dy),u*side,name))
            rng.shuffle(traffic)
            rng.shuffle(walkers)

            def accept(fp, surface):
                return (surface.covers(fp) and not fp.intersects(VIEW) and
                        not fp.intersects(CAMERA.buffer(5)) and
                        not any(fp.intersects(other) for other in occupied))

            # Nearest usable candidates stage a recognizable cab on each named
            # approach; every candidate goes through the same spatial checks.
            soho_specs = [
                ('Taxi sedan','BROADWAY',(-545,-6665)),
                ('Taxi minivan','BROADWAY',(-514,-6615)),
                ('Taxi sedan','BROOME ST',(-552,-6632)),
                ('Delivery van','BROOME ST',(-566,-6624)),
                ('Crossover','BROOME ST',(-501,-6662)),
                ('Cyclist','BROADWAY',(-553,-6677)),
                ('Cyclist','BROOME ST',(-575,-6619)),
            ]
            plan = soho_specs if zone=='SoHo' else []
            palette = ['Taxi sedan','Sedan','Taxi minivan','Crossover','Sedan','Cyclist']
            for i in range(n_vehicles):
                kind,street,preferred = plan[i] if i<len(plan) else (palette[i%6],None,None)
                candidates = [q for q in traffic if not street or q[2]==street]
                if preferred:
                    candidates.sort(key=lambda q: np.linalg.norm(q[0]-preferred))
                length,width = (1.86,.66) if kind=='Cyclist' else VEHICLES[kind][:2]
                for p,u,name,code in candidates:
                    fp = footprint(p,u,length+.90,width*1.12+.35)
                    if not accept(fp,road):
                        continue
                    occupied.append(fp)
                    mesh = bicycle(i) if kind=='Cyclist' else vehicle(kind)
                    emit(out,mesh,f'{zone} | {kind} {i+1:02d} | {name}',p,u,.20,counts)
                    placements.append((zone,kind,name,code,*p,*u))
                    counts[zone+' '+kind] += 1
                    break
            walkers.sort(key=lambda q: np.linalg.norm(q[0]-[x,y])//28 + rng.random())
            for p,u,name in walkers:
                if counts[zone+' Pedestrian'] >= n_walkers:
                    break
                fp = footprint(p,u,1.02,.86)
                if not accept(fp,walk):
                    continue
                occupied.append(fp.buffer(.22))
                i = counts[zone+' Pedestrian']
                emit(out,pedestrian(i),f'{zone} | Pedestrian {i+1:02d} | {name}',
                     p,u,.16,counts)
                counts[zone+' Pedestrian'] += 1
    assert counts['triangles'] <= 450000, counts
    (ROOT/'life.pending').replace(ROOT/'life.jsonl')
    for row in placements:
        if row[0]=='SoHo':
            print('%s | %s | %s | %s | (%.2f, %.2f) toward (%.3f, %.3f)'%row)
    print(dict(counts))


if __name__ == '__main__':
    run()
