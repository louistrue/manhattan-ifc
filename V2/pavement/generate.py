"""Generate the Broadway/Broome pavement overlay from the Manhattan root."""
from collections import Counter, defaultdict
from pathlib import Path
import ctypes
import sys

sys.path.insert(0, str(Path.cwd()))
import geo
import relief
from geo import j, np, s
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points

ROOT = Path(__file__).resolve().parent
CENTER = np.array([-518.65, -6643.29])
RADIUS = 40.
DISK = Point(CENTER).buffer(RADIUS - .002, quad_segs=96)
SCAN = Point(CENTER).buffer(45)
ROAD, WALK = .200, .163
RNG = np.random.default_rng(5401857)
relief.grid[:] = np.load('grade.npy')


def pieces(g):
    if g.geom_type == 'Polygon':
        if g.area > 1.e-8:
            yield g
    elif hasattr(g, 'geoms'):
        for part in g.geoms:
            yield from pieces(part)


def mesh_footprints(path, classify):
    """Recover the actual XY extents of the rendered objects."""
    groups = defaultdict(list)
    lo_x, lo_y, hi_x, hi_y = SCAN.bounds
    for line in Path(path).open('rb'):
        name, color, vertices, triangles, *_ = j.loads(line)
        category = classify(name, color)
        if category is None:
            continue
        v = np.asarray(vertices)
        if (v[:, 0].min() > hi_x or v[:, 0].max() < lo_x
                or v[:, 1].min() > hi_y or v[:, 1].max() < lo_y):
            continue
        t = v[np.asarray(triangles)]
        if category == 'obstacles':
            t = t[np.min(t[:,:,2] - relief.elev(t[:,:,:2].reshape(-1, 2)).reshape(-1, 3), axis=1) < .32]
        if len(t):
            xy = t[:, :, :2]
            keep = (np.all(xy.min(axis=1) <= [hi_x, hi_y], axis=1)
                    & np.all(xy.max(axis=1) >= [lo_x, lo_y], axis=1))
            p = s.polygons(xy[keep])
            groups[category].extend(p[s.area(p) > 1.e-8])
    return {key: s.union_all(group).intersection(SCAN) for key, group in groups.items()}


def frame(origin, u, v, x0, y0, x1, y1):
    return Polygon([origin + x*u + y*v for x, y in [(x0,y0), (x1,y0), (x1,y1), (x0,y1)]])


def unit(vec):
    return vec / np.linalg.norm(vec)


def xy(point):
    return np.array(point.coords[0])


def axes():
    matches = defaultdict(list)
    for f in geo.j.loads(Path('V2/street/center.geojson').read_bytes())['features']:
        n = f['properties']['full_street_name']
        if n not in ('BROADWAY', 'BROOME ST') or not f['geometry']:
            continue
        g = geo.project(f['geometry'])
        for line in s.get_parts(g):
            if line.distance(Point(CENTER)) < 39:
                matches[n].append(line)
    return matches


def inputs():
    road = mesh_footprints('streets.jsonl', lambda n,c: 'road')['road']
    sidewalk = mesh_footprints('V2/street/sidewalks.jsonl', lambda n,c:
                               'curb' if 'Curb stones' in n else
                               'joint' if 'expansion joints' in n else c)
    paint = mesh_footprints('V2/street/markings.jsonl', lambda n,c: 'paint')['paint']
    obstacles = mesh_footprints('V2/street/furniture.jsonl', lambda n,c: 'obstacles')['obstacles']
    drains = mesh_footprints('V2/util/drainage.jsonl', lambda n,c:
                             'drains' if 'catch basin' in n else None).get('drains', Polygon())
    walk = s.union_all([p for k,p in sidewalk.items() if k.startswith('#')])
    return road, sidewalk, walk, paint, obstacles.union(drains)


def survey():
    for row in j.loads((ROOT/'ramp-survey.json').read_bytes()):
        yield row, geo.ll(np.array([row['the_geom']['coordinates']]))[0]


def tint(base, shift):
    return '#' + ''.join(f'{int(np.clip(v+shift,0,255)):02x}' for v in base)


IRON = (66, 63, 59)
ASPHALT = (96, 98, 101)


class Mesh:
    def __init__(self):
        self.batches = defaultdict(list)
        self.stats = Counter()
        self.splitter = ctypes.CDLL('./clip.so')
        ptr = ctypes.POINTER(ctypes.c_double)
        self.splitter.split.argtypes = [ptr, ctypes.c_int, ctypes.POINTER(ptr)]
        self.splitter.split.restype = ctypes.c_size_t

    def face(self, name, color, g, offset):
        for p in pieces(g):
            vertices, faces, _ = geo.plane(s.orient_polygons(p))
            if len(faces):
                z = offset(vertices) if callable(offset) else np.full(len(vertices), offset)
                coords = np.column_stack([vertices, z])
                self.batches[name, color].extend(coords[faces])

    def write(self, path):
        ptr = ctypes.POINTER(ctypes.c_double)
        temp = path.with_suffix('.pending')
        with temp.open('wb') as out:
            for (name, color), triangles in self.batches.items():
                for start in range(0, len(triangles), 6000):
                    block = np.ascontiguousarray(triangles[start:start+6000])
                    clipped = ptr()
                    assert np.isfinite(block).all(), name
                    n = self.splitter.split(block.ctypes.data_as(ptr), len(block), ctypes.byref(clipped))
                    pts = np.ctypeslib.as_array(clipped, shape=(n, 3)).copy()
                    assert np.isfinite(pts).all(), (name,n,len(block),pts[~np.isfinite(pts).all(axis=1)][:8])
                    pts[:, 2] += relief.elev(pts[:, :2])
                    verts, inv = np.unique(pts.round(5), axis=0, return_inverse=True)
                    ids = inv.reshape(-1,3)
                    a, b, c = verts[ids].transpose(1,0,2)
                    cross = np.cross(b-a,c-a)
                    keep = np.abs(cross[:, 2]) > 1.e-7
                    ids = ids[keep]
                    reverse = cross[keep, 2] < 0
                    ids[reverse] = ids[reverse][:, [0, 2, 1]]
                    if not len(ids):
                        continue
                    used, remap = np.unique(ids, return_inverse=True)
                    verts = verts[used]
                    ids = remap.reshape(-1,3)
                    assert len(verts) <= 30_000 and np.isfinite(verts).all()
                    assert np.linalg.norm(verts[:,:2]-CENTER, axis=1).max() <= RADIUS, (name, verts[np.linalg.norm(verts[:,:2]-CENTER,axis=1)>RADIUS][:5])
                    name_tag = f'Broadway / Broome · {name} {color} {start//6000+1}'
                    out.write(j.dumps([name_tag,color,verts,ids], option=j.OPT_SERIALIZE_NUMPY)+b'\n')
                    self.stats[name] += len(ids)
        assert sum(self.stats.values()) <= 240_000
        temp.replace(path)


def curb_frame(road, streets, anchor, label):
    line = min((l for k, group in streets.items() if k in label
                for l in group), key=lambda l:l.distance(Point(anchor)))
    a,b = np.asarray(line.coords)[[0,-1]]
    u = unit(b-a)
    v = np.array([-u[1],u[0]])
    if (anchor-a) @ v < 0:
        v = -v
    cross = road.boundary.intersection(LineString([anchor - 9*v,anchor + 5*v]))
    if cross.is_empty:
        cross = road.boundary
    return xy(nearest_points(cross, Point(anchor))[0]), u, v


def warning_dome(mesh, center, offset, worn):
    angles = np.arange(8) * np.pi/4
    ring = np.column_stack([np.cos(angles),np.sin(angles)])
    outer = center + .0125*ring
    inner = center + .008*ring
    dark = (136, 68, 55) if worn else (151, 66, 52)
    for i in range(8):
        k = (i+1)%8
        quad = Polygon([outer[i],outer[k],inner[k],inner[i]])
        # Bevel rises linearly from its outer edge to the top edge.
        normal = unit(ring[i]+ring[k])
        edge = float((outer[i]-center) @ normal)
        depth = edge - float((inner[i]-center) @ normal)
        mesh.face('Warning dome bevels', tint(dark, round(11*normal[0]+8*normal[1])), quad,
                  lambda points: offset(points)+.003+.004*(edge-(points-center)@normal)/depth)
    mesh.face('Warning dome crowns', tint(dark, 16), Polygon(inner),
              lambda points: offset(points)+.007)


def ramps(mesh, road, walk, curb_stones, streets, blocked):
    occupied = Polygon()
    for row, anchor in survey():
        label = ('BROADWAY' if row['rampid']=='164869' else
                 'BROOME ST' if row['ramp_onstr']=='BROOME STREET' else 'BROADWAY')
        curb,u,v = curb_frame(road,streets,anchor,label)
        depth = np.clip((anchor-curb) @ v + .6, 1.65, 2.9)
        width = np.clip(float(row['ramp_width'])*.0254, 1.03, 2.2)
        half = width/2
        allowed = walk.difference(road.buffer(.018).union(blocked).union(occupied.buffer(.035)))
        # The modeled sidewalk is lower than the road. Match the road at the
        # toe and blend to the surviving sidewalk at the rear and side edges.
        full = frame(curb,u,v,-half-.4,-.07,half+.4,depth)
        curb_contact = full.intersection(curb_stones).intersection(allowed)
        curb_xy = s.get_coordinates(curb_contact)
        curb_end = float(np.max((curb_xy-curb)@v))+.015 if len(curb_xy) else .30
        curb_end = min(curb_end,depth-.05)

        def offset(points):
            local = points-curb
            d = local @ v
            across = np.abs(local @ u)
            main = np.clip(1-d/depth,0,1)
            flare = np.clip((half+.4-across)/.4,0,1)
            curb_clearance = .019*np.clip((depth-d)/(depth-curb_end),0,1)
            return .175 + np.maximum(.030*main*flare, curb_clearance)

        # Strips expose the changes in slope and provide separate concrete pours.
        for i,(x0,x1) in enumerate([(-half-.4,-half),(-half,half),(half,half+.4)]):
            rows = sorted({-.07,.37,.90,depth,curb_end})
            for y0,y1 in zip(rows, rows[1:]):
                g = frame(curb,u,v,x0,y0,x1,y1).intersection(allowed)
                mesh.face('Curb ramp ' + row['rampid'],
                          ['#a8a399','#b4ada1','#a8a399'][i], g, offset)
        # Put the panel at the first contiguous paved section near the toe.
        if row['dws_conditions'] != 'Missing':
            for start in np.arange(.10,.88,.075):
                panel = frame(curb,u,v,-half+.03,start,half-.03,start+.61)
                if allowed.buffer(.001).covers(panel):
                    break
            else:
                panel = panel.intersection(allowed)
            worn = row['dws_conditions'] == 'Defective'
            mesh.face('Detectable warning panels', '#89594c' if worn else '#963e32',
                      panel, lambda p: offset(p)+.002)
            for x in np.arange(-half+.075,half-.055,.051):
                for y in np.arange(start+.039,start+.585,.051):
                    c = curb+x*u+y*v
                    if panel.covers(Point(c).buffer(.013)):
                        warning_dome(mesh,c,offset,worn)
        occupied = occupied.union(full.intersection(allowed))
        print('Ramp',row['rampid'], 'toe', curb.round(2), 'surface m²',
              round(full.intersection(allowed).area,2))
    return occupied


def grate(mesh, center, u, v, length, width):
    half_l, half_w = length/2,width/2
    def rect(x0,y0,x1,y1):
        return frame(center,u,v,x0,y0,x1,y1)
    outer = rect(-half_l,-half_w,half_l,half_w)
    lip = rect(-half_l+.032,-half_w+.032,half_l-.032,half_w-.032)
    inner = rect(-half_l+.073,-half_w+.073,half_l-.073,half_w-.073)
    mesh.face('Vault perimeter seal','#5e554a',outer.difference(lip),WALK+.012)
    mesh.face('Vault cast frame','#59544c',lip.difference(inner),WALK+.018)
    mesh.face('Vault grille slot shadows','#28292a',inner,WALK+.014)
    for x in np.arange(-half_l+.077,half_l-.086,.048):
        mesh.face('Vault iron bar faces',tint(IRON,int(RNG.integers(1,19))),
                  rect(x,-half_w+.070,x+.019,half_w-.070),WALK+.023)
        mesh.face('Vault iron bar highlights','#69635a',
                  rect(x,-half_w+.070,x+.004,half_w-.070),WALK+.024)
    for y in np.arange(-half_w+.16,half_w-.13,.24):
        mesh.face('Vault grille cross braces','#514d48',
                  rect(-half_l+.069,y,half_l-.069,y+.015),WALK+.025)
    for x in (-half_l+.052,half_l-.052):
        for y in (-half_w+.052,half_w-.052):
            mesh.face('Vault frame fasteners','#787068',
                      Point(center+x*u+y*v).buffer(.012,quad_segs=2),WALK+.023)
    return outer


def vaults(mesh, walk, road, streets):
    used = Polygon()
    for street, hint, count in [
        ('BROADWAY', [-515.0,-6633.5], 3),
        ('BROOME ST', [-505.2,-6650.0], 2),
        ('BROADWAY', [-550.4,-6658.5], 2),
    ]:
        hint = np.array(hint)
        _,u,v = curb_frame(road,streets,hint,street)
        candidates = [hint+i*u+k*v for i in [0,2.65,-2.65,5.30,-5.30,7.95,-7.95]
                      for k in [0,.6,-.6,1.2,-1.2,1.8,-1.8,2.4,-2.4]]
        for center in candidates:
            footprint = frame(center,u,v,-1.20,-.35,1.20,.35)
            if (walk.covers(footprint.buffer(.13)) and not used.intersects(footprint.buffer(.45))
                    and road.distance(footprint) > 1.5):
                used = used.union(grate(mesh,center,u,v,2.4,.70))
                print('Inferred vault',center.round(2))
                count -= 1
                if count == 0:
                    break
    return used


def manholes(mesh, allowed):
    occupied = Polygon()
    for point, radius in [([-530.3,-6645.0],.37), ([-537.6,-6654.8],.34),
                          ([-524.0,-6628.0],.35), ([-506.2,-6660.5],.30),
                          ([-553.5,-6631.6],.33), ([-545.9,-6671.3],.32)]:
        point = np.array(point)
        p = next((Point(point+[x,y]) for x,y in [(0,0),(.8,.2),(-.6,1.0),(1.5,0),(-1.2,0)]
                  if allowed.covers(Point(point+[x,y]).buffer(radius+.23))), None)
        if p is None:
            continue
        outer = p.buffer(radius+.11, quad_segs=12)
        rim = p.buffer(radius+.035, quad_segs=12)
        lip = p.buffer(radius, quad_segs=12)
        cover = p.buffer(radius-.018, quad_segs=12)
        for name,col,poly,z in [
            ('Manhole asphalt collars','#4d4d4d',outer.difference(rim),.212),
            ('Manhole cast frames','#666059',rim.difference(lip),.214),
            ('Manhole lid gaps','#393633',lip.difference(cover),.212),
            ('Manhole lids','#534f4a',cover,.215),
            ('Manhole cast concentric rings','#6a6157',
             p.buffer(radius-.043,quad_segs=12).difference(p.buffer(radius-.053,quad_segs=12)),.219),
        ]:
            mesh.face(name,col,poly,z)
        center=xy(p)
        u=np.array([.85,.5268]);v=np.array([-u[1],u[0]])
        for x in np.arange(-radius,radius,.045):
            for y in np.arange(-radius,radius,.045):
                if np.hypot(x,y) < radius-.075:
                    # Rotated short bars form the cast-in checker pattern.
                    d = center+x*u+y*v
                    g = Polygon([d+.018*u,d+.010*v,d-.018*u,d-.010*v])
                    mesh.face('Manhole raised tread',tint(IRON,int(RNG.integers(17,33))),g,.220)
        for x in (-.63*radius,.63*radius):
            mesh.face('Manhole lifting pockets','#353434',
                      frame(center,u,v,x-.024,-.015,x+.024,.015),.221)
        occupied = occupied.union(outer)
        print('Inferred manhole',center.round(2))
    return occupied


def jitter_outline(center, a, b, angle=0, n=17):
    t = np.arange(n)*2*np.pi/n
    jitter = RNG.uniform(.81,1.16,n)
    u = np.array([np.cos(angle),np.sin(angle)])
    v = np.array([-u[1],u[0]])
    return Polygon(center + (a*jitter*np.cos(t))[:,None]*u
                   + (b*jitter*np.sin(t))[:,None]*v)


def road_repairs(mesh, allowed, road):
    gutter = road.buffer(-.045).difference(road.buffer(-.49)).intersection(allowed)
    inner_seam = road.buffer(-.45).difference(road.buffer(-.469)).intersection(allowed)
    mesh.face('Weathered gutter strip','#595a5a',gutter,.208)
    mesh.face('Gutter seam','#4e4e4e',inner_seam,.210)
    used = gutter
    for p, a,b,angle in [
        ([-523.3,-6632.9],3.50,.54,1.05), ([-530.8,-6638.3],2.15,.64,1.0),
        ([-514.7,-6654.5],4.5,.72,-.52), ([-541.5,-6655.4],3.5,.7,1.01),
        ([-544.7,-6635.0],3.05,.55,-.55), ([-501.0,-6665.2],2.0,1.05,-.52),
        ([-530.0,-6619.5],1.2,.68,1.02), ([-539.5,-6640.4],1.4,.96,-.53),
    ]:
        p=np.array(p)
        outer = jitter_outline(p,a,b,angle).intersection(allowed).difference(used)
        if outer.area < .05:
            continue
        inner = outer.buffer(-.027)
        mesh.face('Asphalt repair seal','#4e4e50',outer.difference(inner),.209)
        mesh.face('Asphalt repair fill',tint(ASPHALT,int(RNG.integers(-10,5))),inner,.208)
        used=used.union(outer)
    # Hairline cracks and occasional tar-filled spurs follow individual repairs.
    for start, end in [((-525.1,-6634.5),(-523.3,-6631.6)),
                       ((-515.7,-6654.0),(-511.3,-6656.6)),
                       ((-542.5,-6657.3),(-540.6,-6653.8)),
                       ((-541.0,-6638.0),(-543.4,-6636.6)),
                       ((-531.0,-6647.3),(-532.4,-6648.8))]:
        a,b = np.array(start),np.array(end)
        axis=unit(b-a)
        normal=np.array([-axis[1],axis[0]])
        for shift,width in [(0,.014),(.13,.007)]:
            xy=np.linspace(a,b,13)+(shift+RNG.uniform(-.075,.075,13))[:,None]*normal
            crack=LineString(xy).buffer(width/2,quad_segs=1).intersection(allowed)
            mesh.face('Asphalt crack seal', '#505052' if shift == 0 else '#575656',crack,.213)
    return used


def mosaic(mesh, allowed, kind, base, pitch, offset, washout=True):
    if allowed.is_empty:
        return
    minx,miny,maxx,maxy=allowed.bounds
    x=np.arange(np.floor(minx/pitch)*pitch,maxx+pitch*1.5,pitch)
    y=np.arange(np.floor(miny/pitch)*pitch,maxy+pitch*1.5,pitch)
    xy_grid=np.stack(np.meshgrid(x,y,indexing='ij'),axis=-1)
    xy_grid+=RNG.uniform(-.27*pitch,.27*pitch,xy_grid.shape)
    a=xy_grid[:-1,:-1].reshape(-1,2)
    b=xy_grid[1:,:-1].reshape(-1,2)
    c=xy_grid[1:,1:].reshape(-1,2)
    d=xy_grid[:-1,1:].reshape(-1,2)
    triangles=np.concatenate([np.stack([a,b,c],axis=1),np.stack([a,c,d],axis=1)])
    s.prepare(allowed)
    candidates=s.polygons(triangles)
    keep=s.intersects(allowed,candidates)
    triangles=triangles[keep]
    candidates=candidates[keep]
    points=triangles.mean(axis=1)
    q=points-CENTER
    macro=1.9*np.sin(q[:,0]*.52+q[:,1]*.31)+1.6*np.cos(q[:,1]*.61-q[:,0]*.28)
    micro=np.clip(RNG.normal(0,1.65,len(q)),-4,4)
    fade=np.clip((40-np.linalg.norm(q,axis=1))/6,0,1) if washout else 1
    shifts=np.round((micro+macro)*fade).astype(int)
    for g, shift in zip(s.intersection(candidates,allowed),shifts):
        if shift:
            mesh.face(kind,tint(base,shift),g,offset)


def flecks(mesh, region, kind, palette, offset, number, max_size):
    s.prepare(region)
    p = CENTER+RNG.uniform(-40,40,(number,2))
    p = p[s.contains_xy(region,p[:,0],p[:,1])]
    for center in p:
        major = RNG.uniform(.011,max_size)
        g=jitter_outline(center, major, major*RNG.uniform(.24,.9), RNG.uniform(0,np.pi), n=5)
        if region.covers(g):
            mesh.face(kind,palette[int(RNG.integers(len(palette)))],g,offset)


def sidewalk_wear(mesh, allowed, walk_colors):
    for color, footprint in walk_colors.items():
        if not color.startswith('#'):
            continue
        region=allowed.intersection(footprint)
        base=tuple(bytes.fromhex(color[1:]))
        mosaic(mesh,region,'Concrete mottling',base,.49,WALK+.004)
        s.prepare(region)
        for q in CENTER+RNG.uniform(-40,40,(130,2)):
            if not region.contains(Point(q)):
                continue
            g=jitter_outline(q,RNG.uniform(.12,.66),RNG.uniform(.06,.28),RNG.uniform(0,np.pi))
            outer=g.intersection(region)
            inner=g.buffer(-.038).intersection(region)
            mesh.face('Concrete stain fringes',tint(base,-8),outer.difference(inner),WALK+.006)
            mesh.face('Concrete stains',tint(base,int(RNG.integers(-20,-10))),inner,WALK+.007)
        flecks(mesh,region,'Concrete aggregate',[tint(base,k) for k in (-18,-13,-8,8,13)],
               WALK+.009,7000,.052)


def build():
    road, sw, walk, paint, obstacles = inputs()
    streets=axes()
    mesh=Mesh()
    exclusions = paint.buffer(.031).union(obstacles.buffer(.055))
    road_use=road.intersection(DISK).buffer(-.008).difference(exclusions.union(walk.buffer(.010)))
    sidewalk_use=walk.intersection(DISK).difference(road.buffer(.018).union(
        obstacles.buffer(.055)).union(paint.buffer(.031)))
    ramp_use=ramps(mesh,road,walk.intersection(DISK),sw['curb'],streets,exclusions)
    vault_use=vaults(mesh,sidewalk_use.difference(ramp_use.buffer(.16)).difference(
        sw['curb'].buffer(.055)),road,streets)
    cover_use=manholes(mesh,road_use)
    repairs=road_repairs(mesh,road_use.difference(cover_use.buffer(.009)),road)
    asphalt=road_use.difference(cover_use.buffer(.009))
    mosaic(mesh,asphalt.difference(repairs),'Asphalt mottling',ASPHALT,.42,.205)
    flecks(mesh,asphalt,'Asphalt aggregate',
           ['#565859','#6c6d6d','#737575','#5b5d60','#696968'],.211,24000,.066)
    sidewalk_wear(mesh,sidewalk_use.difference(ramp_use.buffer(.012)).difference(
        vault_use.buffer(.012)).difference(sw['curb'].union(sw['joint']).buffer(.021)),sw)
    mesh.write(ROOT/'pavement.jsonl')
    print(dict(mesh.stats))
    print('Total triangles:',sum(mesh.stats.values()))


if __name__ == '__main__':
    build()
