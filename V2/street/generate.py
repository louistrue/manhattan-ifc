import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
import ctypes as ct
from collections import Counter, defaultdict
import geo
import relief
from geo import np, s, j, ll, plane, polys, project, write
from shapely.geometry import Point, LineString, Polygon
import shapely.ops
from scipy.spatial import cKDTree

root = Path(__file__).parent
relief.grid[:] = np.load('grade.npy')
island = geo.island.buffer(8)
s.prepare(island)
counts = Counter()
totals = Counter()
lib = ct.CDLL('./clip.so')
ptr = ct.POINTER(ct.c_double)
lib.split.argtypes = [ptr, ct.c_int, ct.POINTER(ptr)]
lib.split.restype = ct.c_size_t
highlights = [(name, ll(np.array([[lon, lat]]))[0], radius) for name, lon, lat, radius in [
    ('Times Square', -73.9855, 40.7579, 440), ('SoHo', -74.0004, 40.7241, 560),
    ('World Trade Center', -74.0133, 40.7116, 430), ('Grand Central', -73.9772, 40.7528, 390)]]

def dataset(name):
    return j.loads((root/name).read_bytes())

def features(name):
    return dataset(name)['features']

def lines(g):
    if g.geom_type == 'LineString':
        if g.length > .15:
            yield g
    elif hasattr(g, 'geoms'):
        for part in g.geoms:
            yield from lines(part)

def zone(xy):
    return next((name for name, p, r in highlights if np.linalg.norm(xy-p) < r), 'Manhattan')

def patch(v, t):
    flat = np.ascontiguousarray(v[t], dtype=np.float64)
    out = ptr()
    n = lib.split(flat.ctypes.data_as(ptr), len(t), ct.byref(out))
    points, inv = np.unique(np.ctypeslib.as_array(out, shape=(n*3,)).reshape(-1,3).round(5),
                            axis=0, return_inverse=True)
    points[:,2] += relief.elev(points[:,:2])
    return points, inv.reshape(-1,3)

class Layer:
    def __init__(self, name):
        self.name = name
        self.file = (root/(name+'.pending')).open('wb')
        self.items = {}
        self.parts = Counter()

    def add(self, kind, color, v, t, drape=False):
        if not len(t):
            return
        v = np.asarray(v)
        t = np.asarray(t)
        xy = v[:,:2].mean(0)
        x, y = map(int, np.floor(xy/150))
        k = (kind, color, zone(xy), x, y, drape)
        if k not in self.items:
            self.items[k] = ([],[])
        a, b = self.items[k]
        if len(a)+len(v) > (8500 if drape else 24500):
            self.flush(k)
            a, b = self.items[k] = ([],[])
        b.extend(t+len(a))
        a.extend(v)

    def flush(self, k):
        v, t = self.items.pop(k)
        if not t:
            return
        v, t = np.asarray(v), np.asarray(t)
        kind, color, area, x, y, drape = k
        if drape:
            v, t = patch(v, t)
        for start in range(0,len(t),8000):
            part = t[start:start+8000]
            idx, inv = np.unique(part, return_inverse=True)
            points = v[idx]
            self.parts[k] += 1
            anchor = points[:,:2].mean(0)
            write(self.file, f'{area} · {kind} {x}/{y}.{self.parts[k]}', color, points,
                  inv.reshape(-1,3), anchor.round(3).tolist())
            totals[self.name] += len(part)

    def close(self):
        for k in tuple(self.items):
            self.flush(k)
        self.file.close()
        (root/(self.name+'.pending')).replace(root/(self.name+'.jsonl'))

sidewalk_only = '--sidewalk-only' in sys.argv
walks = Layer('sidewalks')
if not sidewalk_only:
    marks, furniture = Layer('markings'), Layer('furniture')

def surface(layer, kind, color, geometry, z, drape=True):
    for p in polys(geometry):
        xy,t,_ = plane(p)
        height=np.full(len(xy),z) if drape else relief.elev(xy)+z
        layer.add(kind,color,np.column_stack((xy,height)),t,drape)

def unit(v):
    return v / np.linalg.norm(v)

def perpendicular(v):
    return np.array([-v[1],v[0]])

def rectangle(p, u, length, width):
    a=u*length/2
    b=perpendicular(u)*width/2
    return Polygon([p-a-b,p+a-b,p+a+b,p-a+b])

road = []
for f in geo.features('road'):
    # Intersecting features alone are retained before local union queries.
    g = project(f['geometry'])
    if island.intersects(g):
        road.extend(polys(s.make_valid(g)))
roadtree = s.STRtree(road)

def road_at(g):
    ids = roadtree.query(g,predicate='intersects')
    return s.union_all([road[i] for i in ids])

def onroad(g):
    return len(roadtree.query(g,predicate='intersects')) > 0

street = []
props = []
for f in features('center.geojson'):
    a = f['properties']
    if not f['geometry'] or a.get('rw_type') not in ('1','2','3','4','5','6'):
        continue
    if a.get('trafdir') not in ('FT','TF','TW'):
        continue
    for g in lines(project(f['geometry'])):
        if g.length > 6 and island.intersects(g):
            street.append(g)
            props.append(a)
st = s.STRtree(street)

def tangent(g,d):
    a,b=(np.array(g.interpolate(np.clip(d+offset,0,g.length)).coords[0]) for offset in (-2,2))
    return unit(b-a)

def street_frame(p):
    i = st.nearest(p)
    g = street[i]
    d = g.project(p)
    return np.array(g.interpolate(d).coords[0]), tangent(g,d), props[i]

def float_or(text, default):
    try:
        return float(text)
    except (ValueError,TypeError):
        return default

def paint(kind,color,p,u,length,width,roadbed,z=.235):
    q=rectangle(p,u,length,width)
    surface(marks,kind,color,q.intersection(roadbed),z)

white='#e6e4db'
yellow='#e4b744'
if not sidewalk_only:
    crosses=[]
    def crossing(mid, axis, low, high, depth, source, style='ladder'):
        p = Point(mid)
        if high-low<2 or high-low>44 or not island.intersects(p):
            return
        roadbed=road_at(p.buffer(max(abs(low),abs(high))+4))
        if roadbed.is_empty:
            return
        if style=='parallel':
            for off in (-depth/2,depth/2):
                paint('Crosswalk edge bars',white,mid+axis*(low+high)/2+perpendicular(axis)*off,
                      axis,high-low,.15,roadbed)
        else:
            for d in np.arange(low+.38,high-.12,.77):
                paint('Crosswalk zebra bars',white,mid+axis*d,perpendicular(axis),depth,.41,roadbed)
        crosses.append(mid)
        counts[source] += 1
        if zone(mid)!='Manhattan':
            counts[zone(mid)+' crossing layouts'] += 1

    def osm_points():
        for item in dataset('osm1.json')['elements']:
            t=item['tags']
            if item['type']=='node':
                yield item, t, ll(np.array([[item['lon'],item['lat']]]))[0]
            elif t.get('footway')=='crossing' and len(item.get('geometry',[]))>=2:
                yield item, t, ll(np.array([[g['lon'],g['lat']] for g in item['geometry']]))

    osm_nodes=defaultdict(list)
    osm_ways=[]
    for item,t,p in osm_points():
        if item['type']=='node':
            if island.intersects(Point(p)):
                osm_nodes[t.get('highway') or t.get('amenity')].append((p,t))
        elif island.intersects(Point(p.mean(0))):
            osm_ways.append((p,t))

    class Near:
        def __init__(self, step=20):
            self.step=step
            self.cells=defaultdict(list)
        def key(self,p):
            return tuple(map(int,np.floor(p/self.step)))
        def add(self,p):
            self.cells[self.key(p)].append(p)
        def has(self,p,r):
            x,y=self.key(p)
            return any(np.linalg.norm(q-p)<r for i in range(x-1,x+2) for k in range(y-1,y+2)
                       for q in self.cells[i,k])

    def inferred_cross(p,t,source,max_distance=6):
        m,u,a = street_frame(Point(p))
        if np.linalg.norm(m-p)>max_distance:
            return
        axis=perpendicular(u)
        probe=LineString([m-axis*23,m+axis*23])
        span=probe.intersection(road_at(probe))
        options=[g for g in lines(span) if g.distance(Point(m))<1 and g.length<42]
        if options:
            low,high=sorted((np.asarray(max(options,key=lambda g:g.length).coords)[[0,-1]]-m)@axis)
            crossing(m,axis,low+.22,high-.22,2.65,source,
                     'parallel' if t.get('crossing:markings') in ('lines','lines:paired') else 'ladder')

    near=Near()
    for f in (f for path in sorted(root.glob('cross-*.geojson')) for f in features(path.name)):
        if not f['geometry']:
            continue
        for p in polys(project(f['geometry'])):
            center=np.array(p.centroid.coords[0])
            if not island.intersects(Point(center)) or not onroad(p) or near.has(center,4):
                continue
            corners=np.asarray(p.minimum_rotated_rectangle.exterior.coords)[:-1]
            edges=np.roll(corners,-1,axis=0)-corners
            sizes=np.linalg.norm(edges,axis=1)
            k=sizes.argmax()
            u=unit(edges[k])
            length,depth=sizes[k],sizes[(k+1)%4]
            if 3<length<43 and 1<depth<8:
                crossing(center,u,-length/2,length/2,depth,'ArcGIS mapped crossing polygons')
                near.add(center)

    def unmarked(t):
        return t.get('crossing') in ('unmarked','informal','no') or t.get('crossing:markings')=='no'

    for v,t in osm_ways:
        a,b=v[[0,-1]]
        mid=(a+b)/2
        d=np.linalg.norm(b-a)
        if not 3<d<42 or unmarked(t) or near.has(mid,4) or t.get('bridge')=='yes' or t.get('tunnel')=='yes':
            continue
        axis=unit(b-a)
        line=LineString([a,b])
        section=list(lines(line.intersection(road_at(line))))
        if not section:
            continue
        span=max(section,key=lambda g:g.length)
        if span.length<2.7:
            continue
        lo,hi=sorted((np.asarray(span.coords)[[0,-1]]-mid)@axis)
        crossing(mid,axis,lo+.1,hi-.1,2.65,'OSM mapped crossing ways',
                 'parallel' if t.get('crossing:markings') in ('lines','lines:paired') else 'ladder')
        near.add(mid)
    for p,t in osm_nodes['crossing']:
        if not unmarked(t) and not near.has(p,5) and t.get('crossing')!='untagged':
            was=len(crosses)
            inferred_cross(p,t,'OSM crossing points with estimated span')
            if len(crosses)>was:
                near.add(crosses[-1])
    for filename in ('enhanced.geojson','raised.geojson'):
        for f in features(filename):
            if f['geometry']:
                p=np.array(project(f['geometry']).coords[0])
                if island.intersects(Point(p)) and not near.has(p,9):
                    was=len(crosses)
                    inferred_cross(p,{},'NYC DOT enhanced or raised crossing help',14)
                    if len(crosses)>was:near.add(crosses[-1])
    print('crossings',len(crosses),flush=True)
    cross_tree=cKDTree(crosses) if crosses else None

    # Ordinary block runs leave clear space where node-to-node segments meet.
    for g,a in zip(street,props):
        if g.length < 21 or any(0<float_or(a.get(k),13)<10 or float_or(a.get(k),13)>16
                                for k in ('from_level_code','to_level_code')):
            continue
        lanes=int(float_or(a.get('number_travel_lanes'),0))
        if not 1<=lanes<=6 or a['rw_type'] not in ('1','2','3'):
            continue
        width=float_or(a.get('streetwidth'),0)*.3048
        if not 5.7<=width<=34:
            continue
        center=np.asarray(g.interpolate(.5,normalized=True).coords[0])
        bed=road_at(g.buffer(7))
        if bed.is_empty:
            continue
        two=a['trafdir']=='TW'
        offsets=[(0,yellow)] if two else []
        parks=min(2,max(0,int(float_or(a.get('number_park_lanes'),0))))
        travel=np.clip((width-parks*2.15)/lanes,2.5,3.6)
        if lanes>=2:
            for k in range(1,lanes):
                off=(k-lanes/2)*travel
                if not two or abs(off)>1.2:
                    offsets.append((off,white))
        if not offsets:continue
        painted=False
        for d in np.arange(11,g.length-9,6.8):
            p=np.asarray(g.interpolate(d).coords[0])
            if not bed.covers(Point(p)) or cross_tree is not None and cross_tree.query(p)[0]<5:
                continue
            u=tangent(g,d); v=perpendicular(u)
            for off,col in offsets:
                if col==yellow:
                    for dx in (-.145,.145):
                        paint('Estimated double yellow',col,p+v*dx,u,6.81,.11,bed)
                else:
                    paint('Estimated white lane dashes',col,p+v*off,u,2.65,.11,bed)
            painted=True
        if painted:counts['Centerline segments with estimated lane paint']+=1
    print('lanes',counts['Centerline segments with estimated lane paint'],flush=True)

    # Bike centerlines locate the corridor. Offset and paint are schematic.
    for f in features('bike.geojson'):
        a=f['properties']
        if not f['geometry'] or a.get('onoffst')!='ON' or a.get('status')!='Current':
            continue
        if a.get('facilitycl') not in ('I','II'):
            continue
        for g in lines(project(f['geometry'])):
            mid=np.array(g.interpolate(.5,normalized=True).coords[0])
            if g.length<17 or not island.intersects(Point(mid)):continue
            m,u,streetprops=street_frame(Point(mid))
            width=float_or(streetprops.get('streetwidth'),0)*.3048
            if np.linalg.norm(m-mid)>6 or not 7<=width<=33:continue
            bed=road_at(g.buffer(width/2))
            protected=a['facilitycl']=='I'
            if a.get('ft_facilit') and not a.get('tf_facilit'):
                sides=(-1,)
            elif a.get('tf_facilit') and not a.get('ft_facilit'):
                sides=(1,)
            else:
                sides=(-1,1) if not protected else (-1,)
            for d in np.arange(9,g.length-7,6.5):
                p=np.array(g.interpolate(d).coords[0])
                if cross_tree is not None and cross_tree.query(p)[0]<5:continue
                u=tangent(g,d)
                for side in sides:
                    q=p+perpendicular(u)*side*max(1.8,width/2-(2 if protected else 2.85))
                    if not bed.covers(Point(q)):continue
                    if protected and (zone(q)!='Manhattan' or int(d/6.5)%4==0):
                        paint('Estimated green bike lane patches','#568661',q,u,6.35,1.55,bed,.228)
                    paint('Estimated bike lane boundary',white,q-side*perpendicular(u)*.83,u,6.5,.12,bed,.243)
                    if zone(q)!='Manhattan' and int(d/6.5)%4==0:
                        # Chevron stencils suggest the direction without a text mesh.
                        front=q+u*.47
                        for sign in (-1,1):
                            back=q-u*.22+perpendicular(u)*sign*.32
                            paint('Bike chevrons',white,(front+back)/2,unit(front-back),
                                  np.linalg.norm(front-back),.13,bed,.249)
            counts['Bike corridor segments considered']+=1
    marks.close()
    print('markings written',flush=True)

    # Mesh primitives use a shared, locally level footing for each asset.
    box_t=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],
                    [2,3,7],[2,7,6],[3,0,4],[3,4,7]])
    class Asset:
        def __init__(self,p,u,z=None):
            self.p=np.asarray(p)
            self.u=u
            self.v=perpendicular(u)
            self.z=relief.elev(self.p[None,:])[0]+.17 if z is None else z
        def position(self,x,y):
            return self.p+self.u*x+self.v*y
        def box(self,k,c,x,y,z,l,w,h):
            p=self.position(x,y); a=self.u*l/2; b=self.v*w/2
            xy=np.array([p-a-b,p+a-b,p+a+b,p-a+b])
            v=np.column_stack((np.tile(xy,(2,1)),self.z+np.repeat([z,z+h],4)))
            furniture.add(k,c,v,box_t)
        def tube(self,k,c,x,y,z,h,r,top=None,n=8):
            a=np.arange(n)*2*np.pi/n
            unitxy=np.column_stack((np.cos(a),np.sin(a)))
            p=self.position(x,y)
            xy=np.vstack((p+r*unitxy,p+(r if top is None else top)*unitxy))
            v=np.column_stack((xy,self.z+np.repeat([z,z+h],n)))
            t=[]
            for i in range(n):
                q=(i+1)%n
                t.extend([[i,q,q+n],[i,q+n,i+n]])
            for i in range(1,n-1):
                t.extend([[0,i+1,i],[n,n+i,n+i+1]])
            furniture.add(k,c,v,np.array(t))

    steel='#434e53'
    dark='#252b30'
    chrome='#929da1'
    wood='#826050'
    amber='#c18e24'
    def kerb_asset(p,shift=True):
        m,u,_=street_frame(Point(p))
        if shift and onroad(Point(p)):
            local=road_at(Point(p).buffer(3))
            edge=np.array(s.ops.nearest_points(Point(p),local.boundary)[1].coords[0])
            if .08<np.linalg.norm(edge-p)<3.5:
                p=edge+unit(edge-p)*.48
        return Asset(p,u)

    def mapped_points(name):
        for f in features(name):
            if f['geometry'] and f['geometry']['type']=='Point':
                p=np.array(project(f['geometry']).coords[0])
                if island.intersects(Point(p)):
                    yield p,f['properties']

    def do_signal(p,u,detailed):
        a=Asset(p,u)
        a.tube('Traffic signal mast',steel,0,0,-.22,4.7,.075,.047)
        a.tube('Traffic signal base',dark,0,0,-.19,.38,.13,.10)
        a.box('Traffic signal bracket',steel,.32,0,4.05,.66,.076,.075)
        a.box('Yellow signal housing',amber,.68,0,3.70,.26,.28,.80)
        for z,c in ((4.24,'#57181c'),(4.01,'#715022'),(3.78,'#235142')):
            a.box('Signal lenses',c,.68,.15,z,.15,.032,.155)
            if detailed:a.box('Signal visors',dark,.68,.181,z+.13,.20,.115,.045)
        if detailed:
            a.box('Pedestrian signal housing',amber,-.22,0,2.58,.31,.30,.44)
            a.box('Pedestrian signal face',dark,-.22,.158,2.63,.238,.025,.31)
            a.box('Pedestrian signal icon','#c15b36',-.22,.173,2.76,.115,.012,.105)
            a.box('Signal push button',amber,0,.10,1.08,.13,.13,.17)

    sig_near=Near()
    for p,t in [*osm_nodes['traffic_signals'],*mapped_points('signal.geojson')]:
        if sig_near.has(p,12):continue
        a=kerb_asset(p)
        if onroad(Point(a.p)):
            local=road_at(Point(p).buffer(28))
            if local.is_empty:continue
            edge=np.array(s.ops.nearest_points(Point(p),local.boundary)[1].coords[0])
            if np.linalg.norm(edge-p)>22 or np.linalg.norm(edge-p)<.05:continue
            a=Asset(edge+unit(edge-p)*.58,a.u)
        if sig_near.has(a.p,5) or not island.intersects(Point(a.p)):continue
        sig_near.add(p);sig_near.add(a.p)
        do_signal(a.p,a.u,zone(a.p)!='Manhattan')
        counts['Traffic signal assemblies']+=1

    lamps=Near()
    municipal=[]
    for rec in dataset('lamp_points.json'):
        if rec['pole_type']=='CITY' and rec['status']=='Installed' and rec.get('longitude') and rec.get('latitude'):
            p=ll(np.array([[float(rec['longitude']),float(rec['latitude'])]]))[0]
            if island.intersects(Point(p)):municipal.append((p,{}))
    for p,t in [*osm_nodes['street_lamp'],*municipal]:
        if lamps.has(p,7):continue
        lamps.add(p)
        a=kerb_asset(p,False)
        m,u,_=street_frame(Point(p))
        side=1 if np.dot(m-p,a.v)>0 else -1
        rich=zone(p)!='Manhattan'
        lower=zone(p) in ('SoHo','World Trade Center') and t.get('lamp_type')=='lantern'
        h=5.2 if lower else (7.6 if rich else 7.15)
        a.tube('Streetlamp shaft',steel,0,0,-.25,h+.30,.087,.047)
        a.tube('Streetlamp foot',dark,0,0,-.23,.60,.13,.095)
        a.box('Streetlamp arm',steel,0,side*.61,h-.09,.071,1.26,.072)
        a.box('Streetlamp fixture',dark,0,side*1.29,h-.13,.31,.66,.13)
        a.box('Streetlamp diffuser','#f2dfae',0,side*1.32,h-.155,.23,.49,.036)
        if rich:
            a.box('Streetlamp handhole',chrome,.084,0,.56,.026,.11,.26)
        counts['Streetlamp assemblies']+=1

    signs=Near()
    for typ,color,kind in [('stop','#a82930','Stop'),('give_way','#a63836','Yield')]:
        for p,t in osm_nodes[typ]:
            if signs.has(p,5):continue
            a=kerb_asset(p)
            if onroad(Point(a.p)):continue
            signs.add(p)
            a.tube('Signpost',chrome,0,0,-.23,2.9,.037)
            # Octagon or triangle extruded in the sign's vertical plane.
            n=8 if typ=='stop' else 3
            angle=np.arange(n)*2*np.pi/n+(np.pi/8 if n==8 else -np.pi/2)
            pts=np.array([a.position(x*.36,.045) for x in np.cos(angle)])
            v=np.column_stack((pts,a.z+2.53+.36*np.sin(angle)))
            furniture.add(kind+' sign face',color,v,np.array([[0,i,i+1] for i in range(1,n-1)]))
            counts[kind+' signs']+=1

    benches=Near()
    for p,t in [*mapped_points('bench.geojson'),*osm_nodes['bench']]:
        if benches.has(p,3):continue
        benches.add(p)
        a=kerb_asset(p,False)
        for x in (-.68,.68):
            a.box('Bench supports',steel,x,0,-.22,.09,.40,.65)
            if zone(p)!='Manhattan':
                a.box('Bench armrests',steel,x,0,.63,.065,.53,.047)
        for y in (-.17,-.057,.057,.17):
            a.box('Bench seat slats',wood,0,y,.44,1.76,.092,.047)
        if t.get('benchtype')!='backless' and t.get('backrest')!='no':
            for z in (.68,.83):
                a.box('Bench back slats',wood,0,-.224,z,1.76,.049,.115)
            for x in (-.67,.67):
                a.box('Bench back supports',steel,x,-.24,.37,.065,.065,.56)
        counts['Benches']+=1

    shelters=Near()
    for p,t in mapped_points('shelter.geojson'):
        if t.get('boro_code')!='1' or shelters.has(p,7):continue
        shelters.add(p)
        a=kerb_asset(p)
        m,_,_=street_frame(Point(a.p))
        if np.dot(m-a.p,a.v)<0:a=Asset(a.p,-a.u)
        for x in (-1.61,1.61):
            for y in (-.55,.55):
                a.box('Bus shelter frame',steel,x,y,-.20,.075,.075,2.86)
        a.box('Bus shelter roof',steel,0,0,2.66,3.65,1.52,.145)
        a.box('Bus shelter roof lining','#a9aca8',0,0,2.63,3.54,1.39,.035)
        for x in (-.81,.81):
            a.box('Bus shelter glass proxy','#a9bdc0',x,-.55,.31,1.54,.035,2.28)
        a.box('Bus shelter glass proxy','#a9bdc0',-1.62,0,.32,.038,1.09,2.25)
        a.box('Shelter seat',wood,-.52,-.39,.48,1.56,.34,.07)
        a.box('Bus shelter information panel',dark,1.62,-.17,.21,.11,.74,2.25)
        if zone(p)!='Manhattan':
            a.box('Shelter route display','#e2dec8',1.55,-.17,.95,.044,.52,1.12)
        counts['Bus shelters']+=1

    for p,t in osm_nodes['waste_basket']:
        a=kerb_asset(p,False)
        a.tube('Waste basket',dark,0,0,-.17,1.06,.20,.25)
        a.tube('Waste basket rim',steel,0,0,.88,.07,.266)
        counts['Waste baskets']+=1

    for rec in dataset('docks.json')['data']['stations']:
        p=ll(np.array([[rec['lon'],rec['lat']]]))[0]
        if not island.intersects(Point(p)):continue
        ctr,u,_=street_frame(Point(p))
        at_road=onroad(Point(p))
        z=relief.elev(p[None,:])[0]+(.206 if at_road else .17)
        a=Asset(p,u,z)
        n=min(64,max(3,int(rec['capacity'])))
        if n>25 and zone(p)=='Manhattan':
            rows=[(n//2,-.47),(n-n//2,.47)]
        elif n>30:
            rows=[(n//2,-.52),(n-n//2,.52)]
        else:rows=[(n,0)]
        for size,y in rows:
            for idx in range(size):
                x=(idx-(size-1)/2)*.52
                a.box('Citi Bike dock foot',steel,x,y,-.035,.22,.53,.085)
                a.box('Citi Bike dock pedestal',chrome,x,y,.04,.13,.22,.72)
                a.box('Citi Bike dock latch','#215c88',x,y+.031,.70,.20,.28,.145)
        a.box('Citi Bike station terminal','#235e8d',0,-.93,-.055,.34,.27,1.75)
        counts['Citi Bike stations']+=1
        counts['Citi Bike dock positions']+=n

    furniture.close()
    print('furniture written',flush=True)

seen_sidewalks = set()
for path in sorted(root.glob('side-*.geojson')):
    for f in features(path.name):
        key = f.get('id', f['properties'].get('OBJECTID'))
        if key in seen_sidewalks or not f['geometry']:continue
        seen_sidewalks.add(key)
        g=project(f['geometry'])
        if not island.intersects(g):continue
        for p in polys(s.make_valid(g)):
            if p.area<2:continue
            p=p.simplify(.35,preserve_topology=True)
            bed=road_at(p).simplify(.30)
            body=p.difference(bed.buffer(.045,quad_segs=1)).simplify(.32) if not bed.is_empty else p
            if body.is_empty:continue
            center=np.array(p.representative_point().coords[0])
            pavement=['#a6a29a','#ada9a0','#a4a097','#aaa59b'][(int(center[0]//11)+int(center[1]//13))%4]
            surface(walks,'Mapped sidewalk paving',pavement,body,.163,zone(center)!='Manhattan')
            if not bed.is_empty:
                edge=body.intersection(bed.buffer(.29,quad_segs=1)).difference(bed.buffer(.065,quad_segs=1))
                detail=zone(center)!='Manhattan'
                surface(walks,'Curb stones','#bcb8ad',edge.simplify(.09 if detail else .24),.189,detail)
            counts['Mapped sidewalk polygons']+=1
            if zone(center)=='Manhattan' or p.area<25:continue
            m,u,_=street_frame(Point(center))
            b=perpendicular(u)
            # Joint strips are clipped to the paving. Use a limited curb-side band.
            if bed.is_empty:continue
            band=body.intersection(bed.buffer(4.25))
            if band.is_empty:continue
            xy=s.get_coordinates(band)-center
            lower,upper=np.min(xy@u),np.max(xy@u)
            lo,hi=np.min(xy@b),np.max(xy@b)
            if upper-lower>380:continue
            for d in np.arange(lower+1.1,upper,2.5):
                seam=rectangle(center+d*u+(hi+lo)/2*b,b,hi-lo+.2,.022)
                surface(walks,'Paving expansion joints','#8e8d85',band.intersection(seam),.171)
walks.close()
counts.update(totals)
counts['ArcGIS sidewalk records downloaded'] = len(seen_sidewalks)
if sidewalk_only and (root/'counts.json').exists():
    updated = dataset('counts.json')
    updated.update(counts)
else:
    updated = dict(counts)
(root/'counts.json').write_bytes(j.dumps(updated,option=j.OPT_INDENT_2))
print(dict(counts),flush=True)
