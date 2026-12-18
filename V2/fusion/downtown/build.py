"""Build the two public walking links and check their model interfaces."""
import hashlib
import json
import math
from collections import defaultdict
from contextlib import closing
from pathlib import Path
import sqlite3

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

OUT = Path(__file__).resolve().parent
ROOT = OUT.parent.parent
PALETTE = {
    'paving': '#c8beb0', 'wall lining': '#e1d8cb', 'ceiling': '#f0eae1',
    'light strips': '#fff0bf', 'wall pilasters': '#ad9f8e',
    'wayfinding panels': '#174956', 'stair treads and risers': '#b1aaa0',
    'handrails and posts': '#65777d', 'escalator decks': '#839096',
    'escalator balustrades': '#9bb7be', 'landing bands': '#8b8175',
}
rows = defaultdict(lambda: ([], []))


def direction(a, b):
    v = np.array(b[:2]) - a[:2]
    return v / np.linalg.norm(v)


def left(d):
    return np.array([-d[1], d[0]])


def packet(db, key):
    result = db.execute('SELECT packet FROM geometry WHERE key=?', (key,)).fetchone()
    _, _, name, _, v, f = json.loads(result[0])
    return name, np.asarray(v), np.asarray(f)


def surface(db, key, z):
    _, v, f = packet(db, key)
    polygons = [Polygon(t[:, :2]) for t in v[f] if np.all(abs(t[:, 2] - z) < .0011)]
    return unary_union([p for p in polygons if p.area > 1e-8])


def corners(p, normal, lo, hi, bottom, top):
    x, y = np.array(p[:2]) + normal * lo
    u, v = np.array(p[:2]) + normal * hi
    z = p[2]
    return [(x, y, z+bottom), (u, v, z+bottom), (u, v, z+top), (x, y, z+top)]


def solid(route, detail, a, b, na, nb, lo, hi, bottom, top):
    vertices, faces = rows[(route, detail)]
    offset = len(vertices)
    vertices.extend(corners(a, na, lo, hi, bottom, top))
    vertices.extend(corners(b, nb, lo, hi, bottom, top))
    quads = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    for i, j, k, l in quads:
        faces.extend([(offset+i, offset+k, offset+j), (offset+i, offset+l, offset+k)])


def mix(a, b, fraction):
    return a + (b-a)*fraction


def passage(route, points, width, height, enclosed=True, entry=None, exit=None):
    p = np.array(points)
    normals = [left(direction(a, b)) for a, b in zip(p, p[1:])]
    miters = [normals[0]]
    for n, m in zip(normals, normals[1:]):
        miters.append((n+m)/(1+np.dot(n,m)))
    miters.append(normals[-1])
    if entry is not None:
        miters[0] = left(entry)
    if exit is not None:
        miters[-1] = left(exit)
    half = width/2
    for i, (a, b) in enumerate(zip(p, p[1:])):
        na, nb = miters[i:i+2]
        solid(route, 'paving', a, b, na, nb, -half, half, -.26, 0)
        if enclosed:
            solid(route, 'ceiling', a, b, na, nb, -half-.18, half+.18, height, height+.22)
            for s in (-1, 1):
                lo, hi = sorted([s*half, s*(half+.18)])
                solid(route, 'wall lining', a, b, na, nb, lo, hi, -.16, height)
                lo, hi = sorted([s*(half*.56), s*(half*.56+.09)])
                solid(route, 'light strips', a, b, na, nb, lo, hi, height-.10, height)
                n = normals[i]
                lo, hi = sorted([s*(half-.12), s*half])
                length = np.linalg.norm(b[:2]-a[:2])
                for dist in range(5, int(length)-2, 8):
                    solid(route, 'wall pilasters', mix(a,b,dist/length),
                          mix(a,b,(dist+.24)/length), n, n, lo, hi, 0, height)
            if np.linalg.norm(b[:2]-a[:2]) > 12:
                solid(route, 'wayfinding panels', mix(a,b,.22), mix(a,b,.22+2.2/length),
                      normals[i], normals[i], half-.21, half-.13, 2.15, 2.58)
        if not enclosed and np.linalg.norm(b[:2]-a[:2]) > 1:
            solid(route, 'landing bands', mix(a,b,.18), mix(a,b,.24),
                  normals[i], normals[i], -half+.10, half-.10, 0, .012)


def stair(route, start, end, width):
    a, b = np.array(start), np.array(end)
    n = left(direction(a, b))
    count = math.ceil(abs(b[2]-a[2])/.17)
    for i in range(count):
        p = mix(a,b,i/count)
        q = mix(a,b,(i+1)/count)
        p[2] = q[2] = max(p[2],q[2])
        solid(route, 'stair treads and risers', p, q, n, n,
              -width/2, width/2, -.35, 0)
    for offset in (-width/2+.17, width/2-.17):
        solid(route, 'handrails and posts', a, b, n, n, offset-.035, offset+.035, 1, 1.07)
        for fraction in (.035, .25, .5, .75, .965):
            p = mix(a,b,fraction)
            q = p.copy()
            q[:2] += direction(a,b)*.055
            solid(route, 'handrails and posts', p, q, n, n, offset-.027, offset+.027, .10, 1.03)


def threshold(db, key, p, n, width):
    line = LineString([np.array(p[:2])-n*width/2, np.array(p[:2])+n*width/2])
    target = surface(db, key, p[2])
    assert not target.is_empty
    miss = line.difference(target.buffer(.002)).length
    assert miss < .001, (key, p, width, miss)
    return key, tuple(round(float(x), 3) for x in p), width, round(miss, 4)


def build(audit, base):
    axis = np.array([.794,-.608])
    axis /= np.linalg.norm(axis)
    origin = np.array([-1496.38858,-7793.02654])
    east = tuple(origin+60*axis)+(-7.263,)
    west = tuple(origin-60*axis)+(-7.263,)

    east_hall = [east, tuple(origin+66*axis)+(-7.263,), (-1435,-7850,-7.263)]
    church_landing = (-1427,-7864,-4.8)
    church_flight = direction(east_hall[-1],church_landing)
    passage('Oculus east | Main Level approach', east_hall, 6.6, 3.6, exit=church_flight)
    stair('Oculus east | Fulton exit stair', east_hall[-1], church_landing, 6.6)
    dey_start = (-1420,-7874,-4.8)
    dey_end = (-1327,-7928,-4.8)
    passage('Church Street | intermediate landing', [church_landing,dey_start], 6.6, 3.7, False, church_flight, direction(dey_start,dey_end))
    passage('Dey Street | Broadway and Church Street passage', [dey_start,dey_end], 8.23, 3.5)

    p = np.array([-1291.034,-7870.986])
    q = np.array([-1283.613,-7877.319])
    f_xy = (p+q)/2
    f = tuple(f_xy)+(-.266,)
    f_dir = left(direction(p,q))
    # Approach this mapped floor from its south side.
    f_approach = tuple(f_xy-4*f_dir)+(-.266,)
    f_flight = tuple(f_xy-12*f_dir)+(-2.533,)
    f_middle = tuple(f_xy-15*f_dir)+(-2.533,)
    broadway = (-1300,-7914,-4.8)
    halfway = (-1296,-7905,-2.533)
    lower_flight = direction(broadway,halfway)
    passage('Broadway | lower public landing', [dey_end,(-1305,-7924,-4.8),broadway],
            6.6, 3.7, False, direction(dey_start,dey_end), lower_flight)
    stair('Fulton Center | lower flight', broadway,halfway,4.0)
    passage('Fulton Center | intermediate landing', [halfway, f_middle, f_flight],
            4.0, 3.2, False, lower_flight, f_dir)
    stair('Fulton Center | upper flight', f_flight,f_approach,4.0)
    passage('Fulton Center | public station interface', [f_approach,f],4.0,3.2,False)

    west_approach = [west, tuple(origin-68*axis)+(-7.263,), (-1565,-7741,-7.263),(-1595,-7703,-7.263)]
    west_lower = (-1604,-7689,-9.45)
    west_flight = direction(west_approach[-1],west_lower)
    passage('Oculus west | Main Level approach',west_approach,6.6,4.0,exit=west_flight)
    stair('West Concourse | level change',west_approach[-1],west_lower,6.6)
    passage('West Concourse | lower landing',[west_lower,(-1612,-7679,-9.45)],
            6.6,4.0,False,west_flight,direction((-1612,-7679),(-1651,-7672)))
    west_run = [(-1612,-7679,-9.45),(-1651,-7672,-9.45),(-1698,-7655,-9.55),
                (-1733,-7644,-9.65),(-1751,-7640,-9.65)]
    passage('West Concourse | marble-lined connector',west_run,12,4.5)

    # Use the north edge of the surveyed-sidewalk proxy at the public pavilion.
    u = np.array([-1780.937,-7624.725])
    v = np.array([-1773.099,-7620.074])
    w_xy = (u+v)/2
    w = tuple(w_xy)+(3.263,)
    # The exact edge tie is a short branch from the top envelope of the pavilion.
    w_normal = left(direction(u,v))
    w_outside = tuple(w_xy+2.7*w_normal)+(3.263,)
    top = tuple(w_xy+5.0*w_normal)+(3.263,)
    travel = direction(west_run[-1], top)
    low = tuple(np.array(top[:2])-26*travel)+(-9.65,)
    low_entry = tuple(np.array(low[:2])-3.5*travel)+(-9.65,)
    passage('Brookfield pavilion | lower apron',[west_run[-1],low_entry,low],12,4.1,False,direction(*west_run[-2:]),travel)
    n = left(travel)
    for offset in (-4.5,-2.7,-.9,.9,2.7,4.5):
        solid('Brookfield pavilion | six escalators', 'escalator decks', low, top,n,n,offset-.69,offset+.69,-.24,0)
        for edge in (offset-.69,offset+.69):
            solid('Brookfield pavilion | six escalators','escalator balustrades',low,top,n,n,edge-.055,edge+.055,0,1.02)
    crest = tuple(np.array(top[:2])+3*travel)+(3.263,)
    passage('Brookfield pavilion | upper landing',[top,crest],12,3.5,False)
    passage('Brookfield pavilion | West Street pedestrian interface',[crest,w_outside,w],3.0,3.5,False)

    north_pool = surface(base,'places-3',-5.94)
    assert LineString([p[:2] for p in west_approach+west_run]).distance(north_pool) > 6
    return [
        threshold(audit,'oculus-review-0',east,left(axis),6.6),
        threshold(audit,'oculus-review-0',west,left(axis),6.6),
        threshold(audit,'concourse-v2-24',f,left(f_dir),4.0),
        threshold(base,'sidewalks-v2-6527',w,left(w_normal),3.0),
    ], math.dist(dey_start,dey_end), LineString([p[:2] for p in west_approach+west_run+[low]]).length


def main():
    with closing(sqlite3.connect(f'file:{ROOT}/audit/model.sqlite?mode=ro',uri=True)) as audit:
        with closing(sqlite3.connect(f'file:{ROOT}/Manhattan.sqlite?mode=ro',uri=True)) as base:
            checks, dey_length, west_length = build(audit, base)
    output = OUT/'downtown.jsonl'
    with output.open('w') as stream:
        for (name, detail), (vertices, faces) in rows.items():
            stream.write(json.dumps([f'{name} | {detail}', PALETTE[detail],
                                     np.round(vertices,3).tolist(), faces],separators=(',',':'))+'\n')
    records = [json.loads(line) for line in output.read_text().splitlines()]
    for name, color, vertices, faces in records:
        v, f = np.asarray(vertices), np.asarray(faces)
        assert v.shape[1] == 3 and 0 < len(v) <= 24000 and np.isfinite(v).all()
        assert f.shape[1] == 3 and f.dtype.kind in 'iu'
        assert f.min() == 0 and f.max() == len(v)-1
        a,b,c = v[f].transpose(1,0,2)
        assert np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-7), name
    print('Interfaces:',checks)
    print('Centerline lengths, Dey and Oculus–Brookfield lower landing:',dey_length,west_length)
    print('Products, triangles and maximum vertices:',len(records),
          sum(len(r[3]) for r in records),max(len(r[2]) for r in records))
    print('SHA256:',hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
