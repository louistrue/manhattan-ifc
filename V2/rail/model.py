"""Generate the Edition 2 rail meshes from the adjacent source snapshots."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import math
import re

import numpy as np
import orjson as json
from pyogrio.raw import read
import shapely as s
from shapely.geometry import LineString, Point
from shapely.ops import substring

import geo
import relief

ROOT = Path('V2/rail')
relief.grid[:] = np.load('grade.npy')
COLORS = dict(steel='#aebcc3', bed='#444953', tie='#5d4c43', liner='#63727a',
              concrete='#a1a8a3', warning='#e7ad37', tile='#d1d7cf', floor='#869597',
              column='#587277', step='#b3bcbb', hand='#31474d', green='#28775e',
              lift='#4e8e99', grating='#506668')

def features(name):
    return geo.features(str(ROOT / f'{name}-source'))

def unit(a):
    return a / max(1e-10, float(np.linalg.norm(a)))

def left(u):
    return np.array([-u[1], u[0]])

def xyz(xy, z):
    return np.column_stack((xy, np.broadcast_to(z, len(xy))))

def xy_of(point):
    return np.array([point.x, point.y])

def xy_at(line, d):
    return xy_of(line.interpolate(d))

def tangent(line, d):
    return unit(xy_at(line, d+1) - xy_at(line, max(0, d-1)))

def project(line, xy):
    return line.project(Point(xy))

def track_chain(rid):
    return '-'.join(rid.split('-')[:2])

def family(rid):
    if re.fullmatch(r'IRT-MM-\d+S\d*', rid):
        return 'Shuttle'
    return track_chain(rid)

def ll(x, y):
    return geo.ll(np.array([[x,y]]))[0]

station_rows = [(f['properties'], xy_of(geo.project(f['geometry'])))
                for f in features('stations') if f['properties']['borough'] == 'M']
station_pos = {p['gtfs_stop_id']: xy for p, xy in station_rows}
BASE_DEPTH = {'IRT-C':21,'IRT-CC':25,'IND-S':21,'IND-T':25,'IND-G':23,
              'IND-D':16,'BMT-G':14,'IND-B':12,'BMT-Q':10,'IRT-K':12,
              'IRT-M':12,'BMT-H':12,'BMT-J':10,'BMT-R':10,'IND-C':13}
HUB_RAIL = {'R16':-10.5,'A27':-11.0,'127':-8.0,'725':-24.0,'902':-5.0,
            '631':-12.5,'723':-23.0,'901':-6.0,'726':-32.0,'724':-17.0}
DEPTH_POINTS = {
    'BMT-A': ['R16'], 'IND-A': ['A27'], 'IRT-V': ['127'],
    'IRT-CC': ['725','726'], 'IRT-C': ['725','724','723'],
    'IRT-L': ['631'], 'Shuttle': ['902','901'],
}
DEPTH_BUMPS = [
    ('IRT-BB','110',41,270), ('IRT-BB','111',24,170), ('IRT-BB','112',26,130),
    ('IND-A','A05',17,240), ('IND-T','B06',42,240), ('IRT-K','230',17,180),
    ('IRT-V','142',14,170), ('IND-B','D20',17,130), ('BMT-H','Q01',13,140),
    ('IND-C','D13',18,160), ('IND-B','D16',14,140),
]
BUMP = defaultdict(list)
for route, stop, depth, radius in DEPTH_BUMPS:
    BUMP[route].append((station_pos[stop], depth, radius))
BOROUGH = geo.land
CLIP = BOROUGH.buffer(255).simplify(5)
WATER_LINES = {'IRT-C','IND-T','BMT-G','IND-D','IRT-K','BMT-Q','IRT-M',
               'IND-B','IND-A','BMT-B','IRT-L','IRT-F','IND-C'}
BRIDGES = {
    'BMT-J': (ll(-73.9806,40.7154), ll(-73.9706,40.7125), 30.0, 105.0),
    'BMT-H': (ll(-73.9922,40.7105), ll(-73.9883,40.7024), 36.0, 76.0),
    'IND-B': (ll(-73.9922,40.7105), ll(-73.9883,40.7024), 36.0, 76.0),
}

def rail_z(rid, xy):
    """Estimated running rail elevation. Source track Z is uniformly zero."""
    route = family(rid)
    ground = relief.elev(xy)
    depth = np.full(len(xy), float(BASE_DEPTH.get(route, 8.0)))
    if route == 'Shuttle':
        depth[:] = 5.5
    for stop in DEPTH_POINTS.get(route, []):
        dist = np.linalg.norm(xy - station_pos[stop], axis=1)
        weight = np.exp(-0.5*(dist/(210 if route in ('IRT-C','IRT-CC') else 110))**2)
        depth = depth*(1-weight) - HUB_RAIL[stop]*weight
    for center, maximum, radius in BUMP[route]:
        dist = np.linalg.norm(xy-center, axis=1)
        depth += np.maximum(0, maximum-depth)*np.exp(-0.5*(dist/radius)**2)
    if route == 'IRT-L':
        # Lexington express/local tracks overlap in plan north of Grand Central.
        trk = rid.split('-')[-1]
        if trk in ('2','3'):
            mid = station_pos['631']
            n = (xy-mid) @ unit(station_pos['621']-mid)
            depth += 5 * np.clip((n-95)/220, 0, 1)
    if route == 'IND-A' and rid.split('-')[-1] in ('2','4'):
        # Southbound and northbound runs stack beside Central Park.
        a, b = station_pos['A22'], station_pos['A16']
        n = (xy-a) @ unit(b-a)
        depth += 5.3 * np.clip((n+120)/155,0,1)*np.clip((np.linalg.norm(b-a)+30-n)/180,0,1)
    z = ground-depth
    if route in WATER_LINES:
        offshore = s.distance(s.points(xy), BOROUGH)
        z -= np.minimum(12, offshore*.055)
    if route in BRIDGES:
        a,b,high,width = BRIDGES[route]
        d = unit(b-a)
        dist = (xy-a) @ d
        side = np.abs((xy-a) @ left(d))
        w = np.clip((dist+140)/315,0,1) * np.clip((width+35-side)/35,0,1)
        z = (1-w)*z + w*(high + .006*dist)
    if route == 'IRT-BB':
        north = unit(station_pos['107']-station_pos['109'])
        n = (xy-station_pos['109']) @ north
        q = np.clip((n+170)/145,0,1)
        z = z*(1-q)+(ground+8.5)*q
        d = np.linalg.norm(xy-station_pos['116'],axis=1)
        w = np.clip((335-d)/185,0,1)
        z = z*(1-w)+(ground+10.5)*w
    return z

TRACK_MARK = {
    'IRT-B':'#d34e51','IRT-BB':'#d34e51','IRT-V':'#d34e51','IRT-K':'#d34e51',
    'IRT-F':'#d34e51','IRT-FL':'#d34e51','IRT-L':'#52956c','IRT-M':'#52956c',
    'IRT-MM':'#52956c','IRT-C':'#9563ab','IRT-CC':'#9563ab','Shuttle':'#9ba1aa',
    'IND-A':'#487ca7','IND-D':'#487ca7','IND-B':'#cc8450','IND-C':'#cc8450',
    'IND-T':'#ae8e52','IND-G':'#b79942','IND-S':'#b79942','BMT-A':'#b79942',
    'BMT-B':'#b79942','BMT-G':'#b79942','BMT-H':'#b79942','BMT-Q':'#a3a5a8',
    'BMT-J':'#996c4d','BMT-R':'#996c4d',
}

@dataclass
class Track:
    route: str
    line: LineString

def line_parts(g):
    if g.geom_type=='LineString':
        if g.length >= 0.3:
            yield g
    elif hasattr(g,'geoms'):
        for part in g.geoms:
            yield from line_parts(part)

def load_tracks():
    path=ROOT/'track-source/Subways_Track_LRS.gdb'
    meta, _, wkb, fields = read(path, layer='DOS_Track_Network', columns=['ToDate','RouteId'])
    dates, ids = fields
    assert list(meta['fields'])==['ToDate','RouteId']
    raw = s.from_wkb(wkb)
    z = s.get_coordinates(raw, include_z=True)[:,2]
    assert np.nanmax(np.abs(z)) == 0
    lines = s.transform(raw, geo.feet)
    tracks=[]
    for rid, date, g in zip(ids, dates, lines):
        if not np.isnat(date) or not g.intersects(CLIP):
            continue
        for part in line_parts(g.intersection(CLIP)):
            clean = s.remove_repeated_points(part.simplify(.025), tolerance=.015)
            if clean.length > .8:
                tracks.append(Track(rid, clean))
    return tracks

FACES = np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],
                  [0,1,5],[0,5,4],[1,2,6],[1,6,5],
                  [2,3,7],[2,7,6],[3,0,4],[3,4,7]], dtype=np.int32)

class Batch:
    """Group neighboring objects by material and provenance within the vertex cap."""
    def __init__(self, filename):
        self.file = (ROOT/(filename+'.tmp')).open('wb')
        self.filename = filename
        self.pending = {}
        self.used = Counter()

    def add(self, name, color, v, t, anchor):
        v = np.asarray(v).reshape(-1,3)
        t = np.asarray(t).reshape(-1,3)
        assert len(v) <= 24000
        tile = tuple(np.floor(np.asarray(anchor)/400).astype(int))
        key = (name, COLORS.get(color,color), tile)
        start = self.pending.setdefault(key, [[],[],0,np.asarray(anchor)])
        vv, tt, size, a = start
        if size+len(v)>24000:
            self.flush(key)
            self.pending[key] = start = [[],[],0,np.asarray(anchor)]
            vv, tt, size, a = start
        vv.append(v)
        tt.append(t+size)
        start[2] += len(v)

    def flush(self, key):
        vv,tt,_,xy = self.pending.pop(key)
        name,color,tile=key
        self.used[key] += 1
        geo.write(self.file, f'{name} | {tile[0]},{tile[1]}.{self.used[key]} {color}', color,
                  np.concatenate(vv), np.concatenate(tt), xy.round(3).tolist())

    def close(self):
        for key in list(self.pending):
            self.flush(key)
        self.file.close()
        (ROOT/(self.filename+'.tmp')).replace(ROOT/self.filename)

def boxes(batch,name,col,center,forward,length,width,z0,z1,faces=FACES):
    center=np.atleast_2d(center)
    f=np.broadcast_to(forward,center.shape)*np.asarray(length).reshape(-1,1)/2
    l=np.column_stack((-f[:,1],f[:,0])) * (
        np.asarray(width).reshape(-1,1) / np.asarray(length).reshape(-1,1))
    plan=np.stack((center-f-l,center+f-l,center+f+l,center-f+l),axis=1)
    v=np.empty((len(center),8,3))
    v[:,:4,:2]=v[:,4:,:2]=plan
    v[:,:4,2]=np.asarray(z0).reshape(-1,1)
    v[:,4:,2]=np.asarray(z1).reshape(-1,1)
    t=faces+8*np.arange(len(center))[:,None,None]
    batch.add(name,col,v,t,center[len(center)//2])

def sweep(batch,name,col,xy,z,profile,closed=True):
    if len(xy)<2:
        return
    step = np.diff(xy,axis=0)
    step /= np.linalg.norm(step,axis=1)[:,None]
    along = np.vstack((step[0],step[:-1]+step[1:],step[-1]))
    norm = np.linalg.norm(along,axis=1)
    along[norm<.05] = np.vstack((step,step[-1]))[norm<.05]
    along /= np.linalg.norm(along,axis=1)[:,None]
    across = np.column_stack((-along[:,1],along[:,0]))
    profile=np.asarray(profile)
    n=len(profile)
    v=np.empty((len(xy),n,3))
    v[:,:,:2]=xy[:,None,:]+profile[None,:,0,None]*across[:,None,:]
    v[:,:,2]=z[:,None]+profile[None,:,1]
    j=np.arange(n if closed else n-1)
    a=n*np.arange(len(xy)-1)[:,None]+j
    b=n*np.arange(len(xy)-1)[:,None]+(j+1)%n
    t=np.stack((a,b,a+n,b,b+n,a+n),axis=-1).reshape(-1,3)
    if closed:
        j=np.arange(1,n-1)
        caps=np.vstack((np.column_stack((j*0,j+1,j)),np.column_stack((j*0,j,j+1))+n*(len(xy)-1)))
        t=np.vstack((t,caps))
    batch.add(name,col,v,t,xy[len(xy)//2])

def rect(batch,name,col,xy,z,l,r,bottom,top):
    sweep(batch,name,col,xy,z,[(l,bottom),(r,bottom),(r,top),(l,top)])

def sample(line, step):
    xy = np.array(line.coords)
    d = np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    additional = np.arange(step,d[-1],step)
    i = np.searchsorted(d,additional)
    keep = (additional-d[i-1]>.12)&(d[i]-additional>.12)
    t=np.sort(np.r_[d,additional[keep]])
    return np.column_stack([np.interp(t,d,xy[:,k]) for k in range(2)])

def model_tracks(batch, tracks, stations):
    platforms = s.STRtree([Point(st.center) for st in stations])
    for tr in tracks:
        group=family(tr.route)
        for a in np.arange(0,tr.line.length,145.):
            part=substring(tr.line,float(a),min(a+145.,tr.line.length))
            if part.length<.2:
                continue
            xy=sample(part,11.)
            z=rail_z(tr.route,xy)
            nearby=platforms.query(part,predicate='dwithin',distance=58)
            base=f'MTA mapped track XY, estimated section ({group})'
            sweep(batch,base+' roadbed','bed',xy,z,
                  [(1.54,-.56),(1.54,-.24),(-1.54,-.24),(-1.54,-.56)],False)
            if group in TRACK_MARK:
                sweep(batch,base+' corridor stripe',TRACK_MARK[group],xy,z,
                      [(-1.40,-.232),(-1.54,-.232)],False)
            for side in (-1,1):
                off=side*.7525
                prof=[(off-.035,0),(off+.035,0),(off+.035,-.16)]
                if side < 0:
                    prof=[(off-.035,-.16),(off-.035,0),(off+.035,0)]
                sweep(batch,base+' running rails','steel',xy,z,prof[::-1],False)
            d=np.arange(math.ceil(a/5.)*5.,a+part.length,5.) if len(nearby) else []
            if len(d):
                points=s.line_interpolate_point(tr.line,d)
                cp=s.get_coordinates(points)
                before=s.get_coordinates(s.line_interpolate_point(tr.line,np.maximum(0,d-.4)))
                after=s.get_coordinates(s.line_interpolate_point(tr.line,np.minimum(tr.line.length,d+.4)))
                u=after-before
                u/=np.linalg.norm(u,axis=1)[:,None]
                h=rail_z(tr.route,cp)
                boxes(batch,base+' representative sleepers','tie',cp,u,.24,2.52,h-.25,h-.13)
            if group in {'IND-S','IND-T','IRT-C','IRT-CC'} and not len(
                platforms.query(part,predicate='dwithin',distance=113)):
                # Open crown for section visibility, two haunches per bore.
                for sign in (-1,1):
                    prof=[(sign*o,h) for o,h in
                          [(1.64,-.65),(1.82,1.45),(1.73,2.70),(1.23,3.62),(.69,4.02)]]
                    if sign==1:
                        prof.reverse()
                    sweep(batch,'Inferred open tunnel lining ('+group+')','liner',xy,z,prof,False)

def station_routes(p):
    stop=p['gtfs_stop_id']
    line=p['line']
    routes={
        'Astoria':'BMT-G','Broadway - Brighton':'BMT-A','Broadway':'BMT-B',
        'Manhattan Bridge':'BMT-H','Jamaica':'BMT-J BMT-R','Canarsie':'BMT-Q',
        '8th Av - Fulton St':'IND-A','Concourse':'IND-C','63rd St':'IND-T IND-G',
        '6th Av - Culver':'IND-B','Queens Blvd':'IND-D','Broadway - 7Av':'IRT-B IRT-BB IRT-V',
        'Clark St':'IRT-K','Lexington Av':'IRT-L IRT-MM IRT-M',
        'Lenox - White Plains Rd':'IRT-F','Flushing':'IRT-C IRT-CC',
        'Lexington - Shuttle':'Shuttle','Second Av':'IND-S',
    }
    if stop=='901' or stop=='902':
        return {'IRT-MM-1S','IRT-MM-4S'}
    if stop=='301':
        return {'IRT-F-1','IRT-F-4'}
    return set(routes[line].split())

ISLAND_PAIRS = {
    '127':((0,1),(2,3)), 'R16':((0,1),(2,3)), 'A27':((0,1),(2,3)),
    '631':((0,1),(2,3)), '725':((0,1),), '723':((0,1),),
    '902':((0,1),), '901':((0,1),), '726':((0,1),),
}
LENGTH = {'127':156,'R16':173,'A27':181,'631':157,'723':156,'725':156,
          '902':93,'901':93,'726':155,'302':88}

@dataclass
class Station:
    p: dict
    anchor: np.ndarray
    center: np.ndarray
    forward: np.ndarray
    track: Track
    deck: float
    length: float
    lanes: list
    target: np.ndarray = None
    target_z: float = None

    @property
    def name(self):
        return f"{self.p['stop_name']} ({self.p['daytime_routes']}, {self.p['gtfs_stop_id']})"

def build_stations(tracks):
    tree=s.STRtree([tr.line for tr in tracks])
    stations=[]
    for p,anchor in station_rows:
        stop=p['gtfs_stop_id']
        allowed=station_routes(p)
        point=Point(anchor)
        ids=tree.query(point,predicate='dwithin',distance=47)
        rows=[]
        for idx in ids:
            tr=tracks[idx]
            if tr.route not in allowed and family(tr.route) not in allowed:
                continue
            suffix=tr.route.split('-')[-1]
            if tr.route not in allowed and (not re.fullmatch(r'[1-7](?:[A-Z]|/[1-7])?|H[1-4]|M',suffix)):
                continue
            pos=tr.line.project(point)
            cp=xy_at(tr.line,pos)
            rows.append((float(np.linalg.norm(cp-anchor)),tr,pos,cp))
        if not rows:
            idx=tree.nearest(point)
            tr=tracks[idx]
            pos=tr.line.project(point)
            rows=[(float(tr.line.distance(point)),tr,pos,xy_at(tr.line,pos))]
            print('Fallback',stop,tr.route)
        rows.sort(key=lambda r:r[0])
        _,ref,pos,center=rows[0]
        f=tangent(ref.line,pos)
        n=left(f)
        # Prefer one longitudinally aligned path per lateral position and floor.
        tracks_at=[]
        for dist,tr,d,cp in rows:
            off=float((cp-center)@n)
            if dist>31 or abs(float(tangent(tr.line,d)@f))<.8:
                continue
            zz=float(rail_z(tr.route,cp[None,:])[0])
            if not any(abs(off-o)<1.5 and abs(zz-z)<3 for o,z,_,_ in tracks_at):
                tracks_at.append((off,zz,tr,d))
        tracks_at.sort(key=lambda r:r[0])
        ref_z=float(rail_z(ref.route,center[None,:])[0])
        length=LENGTH.get(stop,185 if p['division']!='IRT' else 150)
        lanes=[]
        pairs=ISLAND_PAIRS.get(stop,())
        if pairs and max(j for _,j in pairs)<len(tracks_at):
            for i,j in pairs:
                lo,hi=tracks_at[i],tracks_at[j]
                if hi[0]-lo[0]>4.5:
                    lanes.append((lo[0]+1.57,hi[0]-1.57,(lo[1]+hi[1])/2,lo[2],hi[2]))
        if not lanes:
            by_level=[]
            for o,z,tr,d in sorted(tracks_at,key=lambda item:item[1]):
                if not by_level or abs(z-by_level[-1][0][1])>2.7:
                    by_level.append([])
                by_level[-1].append((o,z,tr,d))
            wide=[]
            for level in by_level:
                level.sort(key=lambda item:item[0])
                for lo,hi in zip(level,level[1:]):
                    separation=hi[0]-lo[0]
                    if 6.1<separation<19:
                        wide.append((lo[0]+1.57,hi[0]-1.57,(lo[1]+hi[1])/2,lo[2],hi[2]))
            lanes=wide
            if not lanes:
                for level in by_level:
                    lo,hi=level[0],level[-1]
                    lanes.append((lo[0]-4.7,lo[0]-1.57,lo[1],lo[2],None))
                    if len(level)>1:
                        lanes.append((hi[0]+1.57,hi[0]+4.7,hi[1],hi[2],None))
        station=Station(p,anchor,center,f,ref,ref_z+1.10,length,lanes)
        stations.append(station)
        if p['complex_id'] in ('610','611'):
            print('Hub',stop,ref.route,[(round(l,1),round(r,1),round(z,1),a.route,b.route if b else '') for l,r,z,a,b in lanes])
    return stations

def platform_path(st, tr, length):
    d=project(tr.line,st.center)
    start=max(0,min(d-length/2,tr.line.length-length))
    end=min(tr.line.length,start+length)
    if end-start<min(40,length*.45):
        tr=st.track
        d=project(tr.line,st.center)
        start=max(0,min(d-length/2,tr.line.length-length))
        end=min(tr.line.length,start+length)
    if end-start<1:
        return np.array([st.center-st.forward*length/2,st.center+st.forward*length/2])
    path=sample(substring(tr.line,start,end),8.)
    if tangent(tr.line,d)@st.forward<0:
        path=path[::-1]
    return path

def path_offset(xy, off):
    g=np.gradient(xy,axis=0)
    g/=np.linalg.norm(g,axis=1)[:,None]
    return xy+np.column_stack((-g[:,1],g[:,0]))*np.asarray(off).reshape(-1,1)

def floor_link(batch,name,a,b,za,zb,width,col='floor'):
    if np.linalg.norm(b-a)<.4:
        return
    rect(batch,name,col,np.array([a,b]),np.array([za,zb]),-width/2,width/2,-.25,0)

def stair(batch,name,a,b,za,zb,width,rails=True):
    delta=b-a
    distance=float(np.linalg.norm(delta))
    if distance<.4:
        return
    rise=zb-za
    if abs(rise)<.35:
        floor_link(batch,name,a,b,za,zb,width)
        return
    along=delta/distance
    count=max(2, math.ceil(abs(rise)/.175))
    run=distance/count
    heights=za+(np.arange(count)+.5)*rise/count
    centers=a+((np.arange(count)+.5)*run)[:,None]*along
    # Treads, exposed risers and two cheek faces. The underside stays open.
    faces=FACES[[2,3,4,5,8,9,10,11] if rise>0 else [2,3,4,5,6,7,8,9]]
    boxes(batch,name,'step',centers,along,run,width,
          heights-abs(rise)/count,heights,faces)
    if rails:
        for side in (-1,1):
            xy=np.array([a,b])+side*(width/2-.07)*left(along)
            rect(batch,name+' handrails','hand',xy,np.array([za,zb]),-.026,.026,.93,.985)
            q=np.array([.07,.93])
            zz=za+q*rise
            boxes(batch,name+' handrails','hand',xy[0]+q[:,None]*delta,along,.055,.055,zz,zz+.96)

def model_stations(batch, stations):
    for st in stations:
        n=left(st.forward)
        targets=[]
        detailed=st.p['complex_id'] in ('610','611')
        name=f'{st.name} | inferred platform at MTA station'
        for l,r,z,lo,hi in st.lanes:
            xy=platform_path(st,lo,st.length)
            path_pos=xy[int(len(xy)/2)]
            track_xy=xy_at(lo.line,project(lo.line,st.center))
            leftrel=l-float((track_xy-st.center)@n)
            rightrel=r-float((track_xy-st.center)@n)
            zz=z+1.10
            if detailed and hi:
                hi_points=s.get_coordinates(s.line_interpolate_point(
                    hi.line,s.line_locate_point(hi.line,s.points(xy))))
                axis=np.gradient(xy,axis=0)
                axis/=np.linalg.norm(axis,axis=1)[:,None]
                normal=np.column_stack((-axis[:,1],axis[:,0]))
                width=(normal*(hi_points-xy)).sum(axis=1)-3.14
                fallback=min(1.0,(rightrel-leftrel)/2)
                centerline=path_offset(xy,leftrel+np.maximum(fallback,width)/2)
                span=max(1,min(rightrel-leftrel,float(np.percentile(width,25))))
            else:
                centerline=path_offset(xy,(leftrel+rightrel)/2)
                span=rightrel-leftrel
            rect(batch,name,'concrete',centerline,np.full(len(xy),zz),-span/2,span/2,-.48,0)
            for edge in (-span/2,span/2-.32):
                sweep(batch,name+' edge band','warning',centerline,np.full(len(xy),zz),
                      [(edge+.32,.022),(edge,.022)],False)
            mid=centerline[len(centerline)//2]
            targets.append((mid,zz,span))
            if detailed or st.p['structure']=='Elevated':
                line=LineString(centerline)
                d=np.arange(5,line.length-4,6 if detailed else 9)
                if len(d):
                    cp=s.get_coordinates(s.line_interpolate_point(line,d))
                    boxes(batch,st.name+' | inferred platform columns','column',cp,st.forward,
                          .28,.28,zz,zz+2.92)
                if detailed:
                    for k in range(1,3):
                        d=line.length*k/3
                        cp=xy_at(line,d)
                        boxes(batch,st.name+' | inferred route signs','hand',cp,st.forward,
                              2.3,.16,zz+2.18,zz+2.63)
                        boxes(batch,st.name+' | inferred route sign band',TRACK_MARK.get(family(lo.route),'floor'),
                              cp,st.forward,2.22,.175,zz+2.23,zz+2.34)
        target,z,_=min(targets,key=lambda item:float(np.linalg.norm(item[0]-st.anchor)))
        st.target,st.target_z=target,z
        if detailed:
            ground=float(relief.elev(st.anchor[None,:])[0])
            upper=min(ground-2.2,z+4.0)
            if upper-z>2:
                for dest,dz,span in targets:
                    a=dest-st.forward*6
                    b=dest+st.forward*(6+max(0,(upper-dz-3.8)*.9))
                    stair(batch,st.name+' | inferred platform-to-concourse stairs',
                          a,b,dz,upper,min(2.4,span-.25))
                    floor_link(batch,st.name+' | inferred concourse slab',
                               b,b+st.forward*20,upper,upper,max(4.0,min(7.0,span)))

def access(batch, name, p, xy, st):
    ground=float(relief.elev(xy[None,:])[0])
    typ=p['entrance_type']
    direction=st.target-xy
    if np.linalg.norm(direction)<2:
        direction=left(st.forward)
    forward=unit(direction)
    across=left(forward)
    deck=st.target_z
    indoor=typ=='Easement - Passage'
    elevated=st.p['structure']=='Elevated'
    start_z=ground-3.2 if indoor else ground+.12
    landing_z=(deck-.4 if elevated else ground-4.4)
    if not elevated:
        landing_z=max(landing_z,deck+.1) if ground>deck+.1 else deck
    if typ=='Elevator':
        for off in (-.84,.84):
            cp=xy+off*across
            boxes(batch,name+' elevator shaft','lift',cp,forward,1.95,.15,
                  min(start_z,deck)-.30,max(start_z+2.45,deck+2.15))
        boxes(batch,name+' elevator headhouse','lift',xy,forward,2.05,1.82,start_z+2.43,start_z+2.67)
        boxes(batch,name+' elevator threshold','tile',xy,forward,2.0,1.8,start_z-.13,start_z)
        floor_link(batch,name+' inferred elevator landing',xy,st.target,deck,deck,1.8)
        return
    width=2.5 if st.p['complex_id'] in ('610','611') else 1.9
    if typ=='Station House':
        width=3.5
    run=max(4.6,abs(landing_z-start_z)*1.55)
    end=xy+forward*run
    if typ in ('Escalator','Stair/Escalator'):
        for edge in (-1,1):
            side=np.array([xy,end])+edge*(width-.42)/2*across
            rect(batch,name+' inclined balustrade','lift',side,np.array([start_z,landing_z]),-.12,.12,.15,.90)
    if not indoor:
        boxes(batch,name+' surface threshold','tile',xy-forward*.65,forward,1.3,width,start_z-.17,start_z)
        for side in (-1,1):
            cp=xy+forward*1.0+side*(width/2+.09)*across
            boxes(batch,name+' surface railing','green',cp,forward,2.1,.14,start_z+.83,start_z+.95)
            for off in (-.9,.9):
                boxes(batch,name+' surface railing','green',cp+forward*off,forward,.13,.13,start_z-.12,start_z+.95)
        if typ=='Station House':
            boxes(batch,name+' station house canopy','green',xy+forward*.8,forward,3.4,width+.55,start_z+2.6,start_z+2.8)
        elif typ.startswith('Easement'):
            boxes(batch,name+' inset access frame','green',xy,forward,.28,width+.28,start_z+2.3,start_z+2.52)
    stair(batch,name+' inferred access stair',xy,end,start_z,landing_z,width)
    if abs(landing_z-deck)<.6:
        floor_link(batch,name+' inferred landing',end,st.target,landing_z,deck,width)
        return
    # Represent deeper access with an offset, reversing flight stack.
    p0=end
    z=landing_z
    extra=math.ceil(abs(deck-landing_z)/4.0)
    for idx,next_z in enumerate(np.linspace(landing_z,deck,extra+1)[1:]):
        sign=(-1)**idx
        p1=p0+forward*sign*max(4.7,1.57*abs(next_z-z))
        stair(batch,name+' inferred lower flight',p0,p1,z,next_z,width)
        if idx+1<extra:
            p0=p1+across*(width+.23)
            floor_link(batch,name+' inferred intermediate landing',p1,p0,next_z,next_z,2.0)
        else:
            p0=p1
        z=next_z
    floor_link(batch,name+' inferred passage to platform',p0,st.target,deck,deck,width)

def model_portals(batch, stations):
    by_stop={st.p['gtfs_stop_id']:st for st in stations}
    by_id=defaultdict(list)
    by_complex=defaultdict(list)
    for st in stations:
        by_id[st.p['station_id']].append(st)
        by_complex[st.p['complex_id']].append(st)
    seen=set()
    types=Counter()
    missing=[]
    for f in features('entrances'):
        p=f['properties']
        if p.get('borough')!='M':
            continue
        if not f['geometry']:
            missing.append(p)
            continue
        xy=xy_of(geo.project(f['geometry']))
        st=by_stop.get(p['gtfs_stop_id'])
        if st is None:
            candidates=by_id[p['station_id']] or by_complex[p['complex_id']]
            if candidates:
                st=min(candidates,key=lambda st:float(np.linalg.norm(st.anchor-xy)))
        if st is None:
            missing.append(p)
            continue
        key=(p['complex_id'],p['entrance_type'],*np.round(xy,1))
        if key in seen:
            continue
        seen.add(key)
        typ=p['entrance_type']
        direction=('entry/exit' if p.get('entry_allowed')==p.get('exit_allowed')=='YES'
                   else 'exit only' if p.get('exit_allowed')=='YES' else
                   'entry only' if p.get('entry_allowed')=='YES' else 'access status unspecified')
        # Batch entrances at the same named station, type and use.
        name=f"{p['stop_name']} | MTA mapped {typ} point ({direction})"
        access(batch,name,p,xy,st)
        types[typ]+=1
    print('Entrance points',dict(types),'missing',len(missing))
    for p in missing:
        print('Missing portal',p)

def major_links(batch,stations):
    by_stop={st.p['gtfs_stop_id']:st for st in stations}
    links=[
        ('Times Square–Port Authority','A27','127',7.2),
        ('Times Square','127','R16',5.5),
        ('Times Square','127','902',4.8),
        ('Times Square','127','725',5.4),
        ('Times Square–Bryant Park','902','D16',4.4),
        ('Grand Central','901','631',6.0),
        ('Grand Central','631','723',5.8),
    ]
    for hub,sa,sb,width in links:
        a,b=by_stop[sa],by_stop[sb]
        p,q=a.target,b.target
        delta=q-p
        if np.linalg.norm(delta)<1:
            continue
        forward=unit(delta)
        across=left(forward)
        z=min(float(relief.elev(np.array([p,q])).min())-2.1,
              max(a.target_z,b.target_z)+3.4)
        if hub=='Times Square' and sb=='725':
            z=a.target_z-3.7
        if hub=='Grand Central' and sb=='723':
            z=a.target_z-2.6
        name=f'{hub} | inferred transfer concourse {sa} to {sb}'
        ends=[]
        for idx,(point,deck) in enumerate(((p,a.target_z),(q,b.target_z))):
            along=forward*(1 if idx==0 else -1)
            landing=point+along*max(5.5,min(14.0,np.linalg.norm(delta)*.24))
            if abs(deck-z)>7:
                bend=point+across*8
                stair(batch,name+' stairs',point,bend,deck,(deck+z)/2,2.25)
                stair(batch,name+' stairs',bend,landing,(deck+z)/2,z,2.25)
            else:
                stair(batch,name+' stairs',point,landing,deck,z,2.4)
            ends.append(landing)
        floor_link(batch,name,*ends,z,z,width)
        if np.linalg.norm(ends[1]-ends[0])>13:
            for side in (-1,1):
                curb=side*(width/2-.14)*across
                floor_link(batch,name+' wall base',ends[0]+curb,ends[1]+curb,z+.62,z+.62,.30,'tile')

def main():
    tracks=load_tracks()
    stations=build_stations(tracks)
    print('Active clipped track parts',len(tracks),'distinct IDs',len({x.route for x in tracks}),
          'track km',round(sum(tr.line.length for tr in tracks)/1000,3))
    print('Network family lengths',dict(Counter({r:round(sum(t.line.length for t in tracks if family(t.route)==r)/1000,1)
           for r in sorted({family(t.route) for t in tracks})})))
    print('Stations',len(stations),'complexes',len({st.p['complex_id'] for st in stations}))
    for filename,func in [('stations.jsonl',lambda b:(model_stations(b,stations),major_links(b,stations))),
                          ('portals.jsonl',lambda b:model_portals(b,stations)),
                          ('metro.jsonl',lambda b:model_tracks(b,tracks,stations))]:
        batch=Batch(filename)
        func(batch)
        batch.close()
        print('Wrote',filename,flush=True)
if __name__=='__main__':
    main()
