"""Generate and validate the standalone hall repair packets from V2."""
from contextlib import closing
from pathlib import Path
import re

from library import j, np, s, sqlite3, math, plane, polys

OUT = Path(__file__).resolve().parent
LIMIT = 25_000
STONE = '#d2c6b0'
GLASS = '#adc8d2'
METAL = '#737b7d'
WHITE = '#ecebe3'
GREY = '#a4a6a4'


def load(db, layer):
    for key, packet in db.execute('select key,packet from geometry where layer=? order by rowid', (layer,)):
        _, _, name, color, v, f = j.loads(packet)
        yield key, name, color, np.asarray(v).reshape(-1, 3), np.asarray(f).reshape(-1, 3)


class Mesh:
    def __init__(self, origin=(0, 0, 0), axis=(1, 0)):
        ux, uy = np.asarray(axis) / np.linalg.norm(axis)
        self.axis = np.array([[ux, uy, 0], [-uy, ux, 0], [0, 0, 1]])
        self.origin = np.asarray(origin)
        self.rows = {}

    def local(self, xy):
        return (xy - self.origin[:2]) @ self.axis[:2, :2].T

    def add(self, name, color, v, f, world=False):
        v = np.asarray(v)
        f = np.asarray(f)
        if not world:
            v = v @ self.axis + self.origin
        if len(v) > LIMIT:
            for start in range(0, len(f), LIMIT // 3):
                used, inverse = np.unique(f[start:start+LIMIT//3], return_inverse=True)
                self.add(name, color, v[used], inverse.reshape(-1, 3), world=True)
            return
        batches = self.rows.setdefault((name, color), [])
        if not batches or len(batches[-1][0]) + len(v) > LIMIT:
            batches.append(([], []))
        a, b = batches[-1]
        b.extend(f + len(a))
        a.extend(v)

    def quad(self, name, color, a, b, c, d):
        self.add(name, color, [a, b, c, d], [(0, 1, 2), (0, 2, 3)])

    def solid(self, name, color, shape, low, high):
        for p in polys(shape):
            xy, faces, ends = plane(p)
            if not len(faces):
                continue
            n = len(xy)
            v = np.vstack([np.column_stack([xy, np.full(n, z)]) for z in (low, high)])
            sides = []
            for begin, end in zip([0, *ends], ends):
                for a in range(begin, end):
                    b = begin if a+1 == end else a+1
                    sides.extend([(a, b, b+n), (a, b+n, a+n)])
            self.add(name, color, v, np.vstack([faces[:, ::-1], faces+n, sides]))

    def box(self, name, color, a, b):
        self.solid(name, color, s.box(a[0], a[1], b[0], b[1]), a[2], b[2])

    def bar(self, name, color, a, b, width):
        a, b = np.asarray(a), np.asarray(b)
        unit = (b-a) / np.linalg.norm(b-a)
        cross = np.cross(unit, [0, 0, 1] if abs(unit[2]) < .95 else [1, 0, 0])
        cross *= width / (2*np.linalg.norm(cross))
        up = np.cross(unit, cross)
        ring = np.array([-cross-up, cross-up, cross+up, -cross+up])
        v = np.vstack([ring+a, ring+b])
        self.add(name, color, v, [(0,2,1),(0,3,2),(4,5,6),(4,6,7),
                                (0,1,5),(0,5,4),(1,2,6),(1,6,5),
                                (2,3,7),(2,7,6),(3,0,4),(3,4,7)])

    def save(self, slug):
        products = faces = maximum = 0
        with (OUT / f'{slug}.jsonl').open('wb') as out:
            for (name, color), batches in self.rows.items():
                for vertices, triangles in batches:
                    v = np.asarray(vertices).round(3)
                    f = np.asarray(triangles)
                    cross = np.cross(v[f[:,1]]-v[f[:,0]], v[f[:,2]]-v[f[:,0]])
                    f = f[np.linalg.norm(cross, axis=1) > 1.e-5]
                    if not len(f):
                        continue
                    keep, inverse = np.unique(f, return_inverse=True)
                    v = v[keep]
                    f = inverse.reshape(-1, 3)
                    assert len(v) <= LIMIT and np.isfinite(v).all()
                    assert f.min() == 0 and f.max() == len(v)-1
                    assert re.fullmatch(r'#[0-9a-fA-F]{6}', color) and name.strip()
                    out.write(j.dumps([name, color, v, f], option=j.OPT_SERIALIZE_NUMPY) + b'\n')
                    products += 1
                    faces += len(f)
                    maximum = max(maximum, len(v))
        print(slug, products, faces, maximum)


def projection(vertices, faces):
    triangles = [s.Polygon(tri) for tri in vertices[faces, :2]]
    return s.union_all([tri for tri in triangles if tri.area > 1.e-5])


def plates(db, slug):
    result = {}
    for _, n, _, v, f in load(db, slug):
        if not n.endswith('mapped boundary'):
            way = int(n.split(' | OSM ')[1].split(' | ')[0])
            result[way] = (n.split(' | OSM ')[0], projection(v, f), max(v[:,2]))
    return result


def perimeter(mesh, name, color, polygon, base, top, openings=(), width=.22):
    shell = polygon.difference(polygon.buffer(-width, join_style=2))
    entrance_mask = s.union_all(openings)
    mesh.solid(name, color, shell.difference(entrance_mask), base, top)
    mesh.solid(name+' | headers', color, shell.intersection(entrance_mask), base+2.7, top)


def met(db, city):
    angle = math.radians(61.4)
    axis = np.array([math.cos(angle), math.sin(angle)])
    m = Mesh((2500., -210., 0), axis)

    def xy(x, y):
        return (-17+(x-370)*.475, -45+(1058-y)*.475)

    def rect(x, y, X, Y):
        return s.box(*xy(x, Y), *xy(X, y))

    low, high = 30.10, 36.80
    for name, limits, base, roof in [
        ('162 | Leon Levy and Shelby White Court', (75,991,159,1053), low+5.1, low+11.5),
        ('700 | Charles Engelhard Court', (486,773,568,842), high+1.2, low+15.4),
        ('548 | Sculpture Court', (233,851,259,914), low+5.1, low+10.3),
    ]:
        title = 'Met | '+name
        p = rect(*limits)
        m.solid(title+' | skylight infill', GLASS, p, roof+.13, roof+.19)
        m.solid(title+' | clerestory enclosure', GLASS, p.difference(p.buffer(-.10)), base, roof+.13)
        m.solid(title+' | perimeter curb', STONE, p.buffer(.18).difference(p.buffer(-.25)),
                roof-.12, roof+.24)

    # Upper gallery roof follows the joined model room plates and keeps the tall court voids open.
    # Use the actual wall peaks where partitions project above the ordinary gallery ceiling.
    floor_shapes = {}
    for level, z in [(1,low), (2,high)]:
        ordinary = []
        for _, name, _, v, f in load(db, 'met'):
            if f.size and name.endswith(' | floor') and abs(v[:,2].max()-z) < .025:
                ordinary.append(projection(np.column_stack([m.local(v[:,:2]), v[:,2]]), f))
        floor_shapes[level] = s.union_all(ordinary).buffer(.10).buffer(-.07)
    for level, z in [(1,low), (2,high)]:
        shape = floor_shapes[level]
        reserves = s.union_all([rect(303,985,435,1056), rect(615,853,688,975),
                                rect(73,989,161,1055), rect(484,771,569,844),
                                rect(231,849,261,916), rect(347,908,392,993),
                                rect(158,1011,304,1032), rect(337,806,400,901)])
        shape = shape.difference(reserves)
        if level == 1:
            exposed = shape.difference(floor_shapes[2].buffer(.32))
            m.solid('Met | Level 1 roofs over single-storey galleries', STONE, exposed, z+5.14,z+5.37)
            m.solid('Met | Level 1 roof perimeter fascia', STONE,
                    exposed.intersection(shape.difference(shape.buffer(-.14))), z+4.10,z+5.15)
            continue
        raw, = city.execute("select packet from geometry where key='blocks-40160'").fetchone()
        *_, v, f = j.loads(raw)
        v = np.asarray(v).reshape(-1,3)
        shell = projection(np.column_stack([m.local(v[:,:2]),v[:,2]]), np.asarray(f).reshape(-1,3))
        shape = shape.intersection(shell.buffer(-.15))
        paintings = rect(260,772,476,918)
        m.solid('Met | European Paintings gallery skylight field', GLASS, shape.intersection(paintings),
                z+5.12, z+5.28)
        m.solid('Met | Level 2 gallery roof plates', STONE, shape.difference(paintings), z+5.12,z+5.38)
        m.solid('Met | Level 2 roof perimeter fascia', STONE,
                shape.difference(shape.buffer(-.14)), z+4.10,z+5.12)

    # Dendur: cap the reconstructed rafter grid and fill its sloping facade.
    m.solid('Met | Dendur pavilion roof', '#c8c7b7', rect(616,869,687,973), low+16.37,low+16.61)
    m.quad('Met | Dendur sloping window infill', GLASS,
           (*xy(616,856),low+.59), (*xy(616,869),low+16.35),
           (*xy(685,869),low+16.35), (*xy(685,856),low+.59))
    m.solid('Met | Dendur window plinth', STONE, rect(616,855.8,685,856.4), low,low+.59)

    # Low springing infill between the circular domes and the hall box leaves the oculi untouched.
    hall = rect(306,997,432,1043)
    domes = s.union_all([s.affinity.scale(s.Point(xy(x,1020)).buffer(1, quad_segs=16),
                                         20.2*.475,21.9*.475)
                         for x in (328,370,412)])
    m.solid('Met | Great Hall dome springing spandrels', STONE, hall.difference(domes),
            low+17.95,low+18.1)
    for x in (328,370,412):
        profile = s.affinity.scale(s.Point(xy(x,1020)).buffer(1, quad_segs=16),
                                   20.2*.475*.15,21.9*.475*.15)
        m.solid('Met | Great Hall oculus curb', STONE,
                profile.buffer(.06).difference(profile.buffer(-.05)),
                low+18.1+6*(1-.15**2)**.63, low+18.27+6*(1-.15**2)**.63)
    m.save('met')


def ellipse(a, b, count=144):
    return s.Polygon([(a*math.cos(t),b*math.sin(t)) for t in np.arange(count)*math.tau/count])


def oculus(db):
    frame = ((-1496.38858,-7793.02654,3.1), (.794,-.608))
    m, replacement = Mesh(*frame), Mesh(*frame)
    floor, mid, street = -34*.3048, -5.16, -.07
    public = ellipse(53.52,17.80)
    mouths = s.union_all([s.box(-60,-3.75,-50,3.75),s.box(50,-3.75,60,3.75)])
    public = public.union(mouths)
    m.solid('Oculus | concourse slab and passage thresholds', '#d2d1cc', public, floor-.30, floor)
    m.solid('Oculus | lower retaining enclosure', '#d8d7d0',
            public.buffer(.30).difference(public).difference(
                s.union_all([s.box(-61,-3.55,-59,3.55),s.box(59,-3.55,61,3.55)])),
            floor, street)
    # The gallery surfaces have unclosed outer fasciae. Stitch them to the backing wall.
    for name, a, b, z, depth in [('retail',55,18.6,mid,.68),('street',54.1,18.15,street,.65)]:
        outer = ellipse(a,b)
        m.solid(f'Oculus | {name} gallery slab edge', WHITE,
                outer.buffer(.20).difference(outer), z-depth, z)
    hole = ellipse(42.8,12.2)
    for side in [-1,1]:
        xs = sorted([36.9*side,45.0*side])
        bridge = s.box(xs[0],-4,xs[1],4).intersection(hole)
        x0,x1 = sorted([37.1*side,40.2*side])
        original = s.box(x0,-4,x1,4)
        m.solid('Oculus | upper gallery landing extension', WHITE,
                bridge.difference(original), mid-.53, mid)
        # The stair opening is clear through the landing edge, with short guards at its sides.
        for y in [-3.98,3.98]:
            m.bar('Oculus | landing edge rails', METAL, (37.1*side,y,mid+1.08),
                  (41.6*side,y,mid+1.08), .07)
            for x in (37.1,40.1,41.6):
                m.bar('Oculus | landing rail posts', METAL, (x*side,y,mid),(x*side,y,mid+1.08),.06)
        for y in (-3.65,3.65):
            m.bar('Oculus | street entrance jambs',WHITE,(54.0*side,y,street),(54.0*side,y,3.6),.36)
        m.bar('Oculus | street entrance lintels',WHITE,(54.0*side,-3.65,3.6),(54.0*side,3.65,3.6),.34)

        x = side*.997
        f = math.sqrt(1-x*x)
        # Ruled strips close the end of the double vault and leave a street entrance below.
        points = []
        for i in range(19):
            t = i/18
            points.append((x*53.34*(1-.053*t),
                           (17.53*f-1.04)*math.cos(t*1.49)+1.04,
                           (floor+160*.3048)*(.27+.73*f)*math.sin(t*1.49)))
        for a,b in zip(points,points[1:]):
            aa,bb = np.asarray(a),np.asarray(b)
            if b[2] <= 3.6:
                continue
            if a[2] < 3.6:
                aa += (bb-aa)*(3.6-a[2])/(b[2]-a[2])
            m.quad('Oculus | vault end glazing',GLASS,aa,aa*[1,-1,1],bb*[1,-1,1],bb)
        # Short return panels connect the retained shopfront ends to the two street-level mouths.
        for sign in [-1,1]:
            target = (52.2*side,3.68*sign)
            near = (52.28*side,3.49*sign)
            panel = s.LineString([near,target,(54.0*side,3.68*sign)]).buffer(.12, cap_style=2)
            m.solid('Oculus | street portal returns', WHITE, panel, street, 3.6)

    for _, name, color, v, f in load(db, 'oculus'):
        if name == 'Concourse | white marble':
            continue
        local = m.local(v[:,:2])
        if name.startswith('Piazza | paving'):
            keep = s.covers(public, s.points(local))
            f = f[keep[f].all(axis=1)]
        if name.startswith('Upper gallery |') and any(
                label in name for label in ('handrail','baluster',' | rail')):
            centers = local[f].mean(axis=1)
            f = f[~((abs(centers[:,0]) > 39) & (abs(centers[:,1]) < 3.55))]
        if len(f):
            ids, inverse = np.unique(f, return_inverse=True)
            replacement.add(name,color,v[ids],inverse.reshape(-1,3),world=True)
    replacement.save('oculus-replace')
    m.save('oculus')


def atrium(db):
    name, footprint, z = plates(db,'atrium')[1297188545]
    origin = footprint.centroid.coords[0]
    m = Mesh((*origin,0), (1,-.029))
    p = s.transform(footprint,m.local)
    roof = z+12.1
    m.solid(name+' | glazed roof',GLASS,p,roof,roof+.16)
    m.solid(name+' | perimeter steel edge',METAL,p.buffer(.17).difference(p.buffer(-.20)),roof-.32,roof+.22)
    openings = s.union_all([s.box(12,-29,19,-16),s.box(-30,4,-18,10)])
    shell = p.difference(p.buffer(-.11))
    m.solid(name+' | curtain wall infill',GLASS,shell.difference(openings),z,roof)
    m.solid(name+' | glazed entrance transoms',GLASS,shell.intersection(openings),z+3.1,roof)
    for edge in [p.exterior]:
        pts = list(edge.coords)
        for a,b in zip(pts,pts[1:]):
            n = max(1,int(np.linalg.norm(np.subtract(b,a))/3.4))
            for fraction in np.arange(n)/n:
                x,y = np.asarray(a)*(1-fraction)+np.asarray(b)*fraction
                base = z+3.1 if openings.covers(s.Point(x,y)) else z
                m.bar(name+' | curtain wall posts',METAL,(x,y,base),(x,y,roof),.14)
    for h in (3.1,6.1,9.1):
        m.solid(name+' | facade transom bands',METAL,p.buffer(.07).difference(p.buffer(-.15)),
                z+h,z+h+.13)
    for x in range(-21,23,7):
        for line in s.get_parts(s.LineString([(x,-30),(x,30)]).intersection(p)):
            if line.geom_type == 'LineString' and line.length>1:
                a,b = (line.coords[0],line.coords[-1])
                m.bar(name+' | roof grid primary',METAL,(*a,roof-.17),(*b,roof-.17),.28)
    for y in range(-21,23,7):
        for line in s.get_parts(s.LineString([(-30,y),(30,y)]).intersection(p)):
            if line.geom_type == 'LineString' and line.length>1:
                a,b = (line.coords[0],line.coords[-1])
                m.bar(name+' | roof grid secondary',METAL,(*a,roof-.17),(*b,roof-.17),.19)
    terrace = p.intersection(s.box(-30,12,30,30))
    m.solid(name+' | partial upper terrace',STONE,terrace,z+3.4,z+3.72)
    m.solid(name+' | terrace guard',METAL,terrace.intersection(s.box(-30,12,30,12.12)),z+3.72,z+4.8)
    stair(m,name+' | terrace stair',-12,12,4,3,z,z+3.72,22)
    for x in [-15,0,15]:
        m.box(name+' | terrace and roof columns','#a58b61',(x-.26,14-.26,z),(x+.26,14+.26,roof))
    m.save('atrium')


def stair(mesh, name, x, y0, y1, width, z0, z1, count):
    for i in range(count):
        a,b = sorted([y0+(y1-y0)*i/count, y0+(y1-y0)*(i+1)/count])
        z = z0+(z1-z0)*(i+1)/count
        mesh.box(name,STONE,(x-width/2,a,z-.24),(x+width/2,b,z))
    for dx in [-width/2,width/2]:
        mesh.bar(name+' | guard',METAL,(x+dx,y0,z0+1),(x+dx,y1,z1+1),.075)
        for i in np.linspace(0,1,7):
            y,z = y0+(y1-y0)*i,z0+(z1-z0)*i
            mesh.bar(name+' | guard posts',METAL,(x+dx,y,z),(x+dx,y,z+1.0),.05)


def penn(db):
    plans = plates(db,'penn')
    _, undercroft, low = plans[928018701]
    _, farley, street = plans[928018702]
    origin = undercroft.centroid.coords[0]
    m = Mesh((*origin,0), (.878,-.477))
    farley = s.transform(farley,m.local)
    undercroft = s.transform(undercroft,m.local)
    hall = s.box(-41,-28,17,28).intersection(undercroft)
    assert hall.intersection(farley).area < .1, hall.intersection(farley).area
    stairs = [s.box(x-1.65,-11,x+1.65,.5) for x in (-28,-9,9)]
    cut = s.union_all(stairs)
    m.solid('Moynihan | main train hall floor', '#e0d6c3', hall.difference(cut),street-.35,street)
    for x in (-28,-9,9):
        stair(m,'Moynihan | concourse stair',x,0,-10.4,3.2,low,street,32)
        for dx in [-1.65,1.65]:
            m.bar('Moynihan | floor opening guard', METAL,(x+dx,-11,street+1.08),
                  (x+dx,.5,street+1.08),.11)
        m.bar('Moynihan | floor opening guard', METAL,(x-1.65,.5,street+1.08),
              (x+1.65,.5,street+1.08),.11)
    perimeter(m,'Moynihan | hall limestone perimeter',STONE,hall,street,street+13.2,
              [s.box(-42,-6,-39,6),s.box(16,-6,18,6),s.box(-19,-29,-7,-27),s.box(-19,27,-7,29)],.58)
    around = hall.buffer(.15).difference(hall.buffer(-.60))
    m.solid('Moynihan | roof springing cornice',STONE,around,street+12.8,street+13.35)
    for x in (-40,-32,-23,-14,-5,4,16):
        for y in (-27.5,27.5):
            m.box('Moynihan | wall pilasters','#b8ad96',(x-.42,y-.42,street),
                  (x+.42,y+.42,street+13.15))
    # Four adjacent vaulted glazing bays run east-west above the concourse.
    for bay in range(4):
        y0 = -28 + bay*14
        def roof(x, t):
            profile = math.sin(math.pi*t)**.78
            taper = .56+.44*math.sin(math.pi*(x+41)/58)**.65
            return (x,y0+14*t,street+13.2+(92*.3048-13.2)*profile*taper)
        xvals = np.linspace(-41,17,17)
        ts = np.linspace(0,1,13)
        for a,b in zip(xvals,xvals[1:]):
            for c,d in zip(ts,ts[1:]):
                m.quad('Moynihan | vaulted skylight glazing',GLASS,roof(a,c),roof(b,c),roof(b,d),roof(a,d))
                if a != xvals[0]:
                    m.bar('Moynihan | skylight transverse glazing bars',METAL,roof(a,c),roof(a,d),.09)
                m.bar('Moynihan | skylight longitudinal glazing bars',METAL,roof(a,c),roof(b,c),.075)
                if int(round(c*12))%2 == 0:
                    m.bar('Moynihan | skylight diagonal lattice',METAL,roof(a,c),roof(b,d),.095)
        for x in [-41.,17.]:
            for a,b in zip(ts,ts[1:]):
                p,q = roof(x,a),roof(x,b)
                m.quad('Moynihan | glazed vault end walls',GLASS,p,q,
                       (q[0],q[1],street+13.2),(p[0],p[1],street+13.2))
    for y in [-28,-14,0,14,28]:
        m.bar('Moynihan | primary longitudinal trusses',METAL,(-41,y,street+13.2),
              (17,y,street+13.2),.44)
        if abs(y) == 28:
            continue
        for x in range(-40,15,5):
            m.bar('Moynihan | truss lower chord',METAL,(x,y,street+10.9),
                  (x+5,y,street+10.9),.18)
            m.bar('Moynihan | truss diagonals',METAL,(x,y,street+10.9),
                  (x+2.5,y,street+13.2),.16)
            m.bar('Moynihan | truss diagonals',METAL,(x+2.5,y,street+13.2),
                  (x+5,y,street+10.9),.16)

    world = Mesh()
    for way in [541431082,541436825,541439282,928018701]:
        name,p,z = plans[way]
        soffit = z+3.35
        covers = p
        if way == 928018701:
            covers = p.difference(s.transform(cut,lambda a:a @ m.axis[:2,:2] + m.origin[:2]))
        world.solid(f'{name} | OSM {way} | indicative concourse soffit',GREY,covers,z+3.35,z+3.60)
        # Widened concourses retain open lateral connections around their slab edges.
        world.solid(f'{name} | OSM {way} | soffit edge beam', '#b9b5ab',
                    covers.difference(covers.buffer(-.28)), soffit-.34,soffit)
    for key,batches in world.rows.items():
        for v,f in batches:
            m.add(*key,v,f,world=True)
    m.save('penn')


def concourse(db, city):
    plans = plates(db,'concourse')
    m = Mesh()
    # Public circulation outlines identifiable from the source plans. Trackside edges stay open.
    for way in [510806173,510806177,510806211,513706122,513706123,513962806,741160386,815753946,
                512131397,512131405,515665903]:
        name,p,z = plans[way]
        # Keep the roof out of the footprint of any higher mapped floor below its height.
        higher = [q for _,q,w in plans.values() if z+.01 < w < z+3.5 and p.intersects(q)]
        outline = p.difference(s.union_all(higher))
        m.solid(f'{name} | OSM {way} | indicative passage soffit',GREY,outline,z+3.1,z+3.36)
        m.solid(f'{name} | OSM {way} | soffit edge beam','#c2bcb0',
                outline.difference(outline.buffer(-.18)),z+2.92,z+3.1)

    # Register the separately documented Fulton atrium to its civic building footprint.
    raw, = city.execute("select packet from geometry where key='blocks-43755'").fetchone()
    *_, v, f = j.loads(raw)
    base = projection(np.array(v).reshape(-1,3),np.array(f).reshape(-1,3))
    rot = np.asarray(base.minimum_rotated_rectangle.exterior.coords)
    axis = rot[1]-rot[0]
    o = base.centroid.coords[0]
    hall = Mesh((*o,0),axis)
    p = s.transform(base,hall.local)
    z = 4.45
    core = s.Point(0,0).buffer(8.6,quad_segs=16)
    assert p.covers(core)
    grade = z+4.0
    roof = z+34
    for level in [grade,grade+5.1]:
        hall.solid('Fulton Center | circulation gallery ring',STONE,p.difference(core),level-.26,level)
        hall.solid('Fulton Center | gallery void guard',METAL,
                   core.buffer(.08).difference(core.buffer(-.04)),level,level+1.05)
    wall_glass = p.difference(p.buffer(-.11))
    slit = s.box(p.bounds[0]-.5,-3,p.bounds[0]+2,3)
    hall.solid('Fulton Center | street curtain wall',GLASS,wall_glass.difference(slit),grade,roof-9)
    hall.solid('Fulton Center | entrance transom',GLASS,wall_glass.intersection(slit),grade+3,roof-9)
    hall.solid('Fulton Center | roof surrounding dome',GREY,p.difference(core),roof-9.18,roof-9)
    for i in range(64):
        a,b = np.arange(i,i+2)*math.tau/64
        def ring(t,r,z):
            return (r*math.cos(t),r*math.sin(t),z)
        hall.quad('Fulton Center | tapered skylight drum', '#b6babc',ring(a,8.6,roof-9),
                  ring(b,8.6,roof-9),ring(b,4.6,roof),ring(a,4.6,roof))
        hall.bar('Fulton Center | drum ribs',METAL,ring(a,8.6,roof-9),ring(a,4.6,roof),.1)
        for r,H in [(8.32,roof-17),(7.4,roof-11),(5.95,roof-6)]:
            hall.bar('Fulton Center | indicative reflector ring framework','#b5bec1',
                     ring(a,r,H),ring(b,r,H),.064)
    hall.solid('Fulton Center | skylight glazing',GLASS,s.Point(0,0).buffer(4.6,quad_segs=16),roof,roof+.18)
    for key,batches in hall.rows.items():
        for v,f in batches:
            m.add(*key,v,f,world=True)
    m.save('concourse')


def visitors(db):
    old = list(load(db,'visitors'))
    assert len(old) == 320
    # Original generator emits 32 submeshes per staged figure.
    minima = []
    for index in range(0,len(old),32):
        vertices = np.vstack([v for _,_,_,v,_ in old[index:index+32]])
        min_z = vertices[:,2].min()
        minima.append(float(min_z))
        assert abs(min_z - (-7.252)) <= .006
        local = Mesh((-1496.38858,-7793.02654,0),(.794,-.608)).local(vertices[:,:2])
        assert s.covers(ellipse(53.52,17.8),s.points(local)).all()
    print('visitors foot elevations',minima)
    Mesh().save('visitors')


if __name__ == '__main__':
    with closing(sqlite3.connect('file:Landmarks.sqlite?mode=ro',uri=True)) as landmarks, \
         closing(sqlite3.connect('file:Manhattan.sqlite?mode=ro',uri=True)) as city:
        met(landmarks,city)
        oculus(landmarks)
        atrium(landmarks)
        penn(landmarks)
        concourse(landmarks,city)
        visitors(landmarks)
