"""Generate V2/patrick/patrick.jsonl from the read-only Manhattan shell."""
from collections import Counter
from math import atan2, degrees
from pathlib import Path
import sqlite3
import sys

import numpy as np
import orjson
import shapely

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))

import geo
import relief

from architecture import CHAPEL_Y, aisle_geometry, apsidal_end, chapel, pavement, upper_church, west_wall
from furnishings import chapels_and_lighting, gallery, sanctuary, seating
from mesh import parts

KEY = 'blocks-38574'
ORIGIN_XY = np.array([1371.6425,-2519.2240])
VERTEX_LIMIT = 30_000
TRIANGLE_LIMIT = 380_000


def registration():
    db_path = ROOT/'V2'/'Manhattan.sqlite'
    with sqlite3.connect(db_path.as_uri()+'?mode=ro',uri=True) as db:
        name, packet = db.execute(
            'SELECT name, packet FROM geometry WHERE key = ?', (KEY,)
        ).fetchone()
    layer,key,label,_,v,_=orjson.loads(packet)
    assert layer == 'blocks' and key == KEY and name == label and 'BIN 1081150' in name
    v=np.asarray(v)
    footprint=v[v[:,2]<v[:,2].max()-.001,:2]
    # The closing vertex is repeated by the shell generator.
    shell=shapely.Polygon(footprint)
    assert shell.is_valid and shell.area>3_500
    west_north, west_south = footprint[[0,3]]
    origin=(west_north+west_south)/2
    assert np.linalg.norm(origin-ORIGIN_XY)<.01
    north=west_north-west_south
    north/=np.linalg.norm(north)
    east=np.array([north[1],-north[0]])
    relief.grid[:]=np.load(ROOT/'grade.npy')
    near=geo.ll(np.array([[-73.9763,40.7586]]))[0]
    assert shell.distance(shapely.Point(near))<3
    grade=relief.elev(np.array([origin,origin+east*2,origin+east*55,origin+east*108]))
    floor_z=round(float(grade[1]+.8),2)
    return origin,east,north,floor_z,shell,grade


def make():
    pavement()
    upper_church()
    aisle_geometry()
    apsidal_end()
    chapel()
    west_wall()
    seating()
    gallery()
    sanctuary()
    chapels_and_lighting()


def write_model(origin,east,north,floor_z,shell):
    target=HERE/'patrick.jsonl'
    temp=target.with_suffix('.jsonl.tmp')
    name_counts=Counter(name for name,_ in parts)
    counters=Counter()
    low=np.full(3,np.inf)
    high=np.full(3,-np.inf)
    shell_screen=shapely.buffer(shell,.02)
    outside=[]
    try:
        with temp.open('wb') as fd:
            for (name,color),(points,triangles) in sorted(parts.items()):
                v=np.asarray(points)
                xy = origin + v[:,0,None]*east + v[:,1,None]*north
                xyz = np.round(np.column_stack((xy,v[:,2]+floor_z)),3)
                faces=np.asarray(triangles,dtype=int)
                edges=xyz[faces[:,1:]]-xyz[faces[:,0,None]]
                ok=np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1)>1e-8
                counters['collapsed faces removed']+=int((~ok).sum())
                faces=faces[ok]
                bad = ~shapely.contains_xy(shell_screen,xyz[:,0],xyz[:,1])
                if bad.any():
                    outside.append((name,int(bad.sum()),v[bad][0].tolist()))
                low=np.minimum(low,xyz.min(axis=0))
                high=np.maximum(high,xyz.max(axis=0))
                # Chunk by faces and remap. Three vertices per face is the upper bound.
                chunk_size=VERTEX_LIMIT//3
                for start in range(0,len(faces),chunk_size):
                    chunk=faces[start:start+chunk_size]
                    ids,inverse=np.unique(chunk,return_inverse=True)
                    name_base='St Patrick Cathedral · '+name
                    if name_counts[name]>1:
                        name_base += ' · '+color
                    if len(faces)>chunk_size:
                        name_base += f' · {start//chunk_size+1}'
                    fd.write(orjson.dumps([name_base,color,xyz[ids].tolist(),
                             inverse.reshape(-1,3).tolist()],option=orjson.OPT_APPEND_NEWLINE))
                    counters['records']+=1
                    counters['triangles']+=len(chunk)
                    counters['largest record'] = max(counters['largest record'],len(ids))
        if outside:
            raise ValueError(f'Vertices outside registered shell: {outside}')
        if not 0<counters['triangles']<=TRIANGLE_LIMIT:
            raise ValueError(f'Triangle budget exceeded: {counters}')
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    print(dict(counters), 'bounds', low,high)


def main():
    origin,east,north,floor_z,shell,grade=registration()
    print(f'Origin {origin} floor {floor_z} grade {grade.round(3)}')
    print(f'Axis east {east} north {north} grid azimuth {degrees(atan2(*east)):.3f}°')
    make()
    write_model(origin,east,north,floor_z,shell)
    for label,eye,target in [
            ('Nave arrival',(11.16,0,1.66),(78.8,0,8.4)),
            ('Vault from central aisle',(42,0,1.68),(55,0,24.5)),
            ('South aisle',(27,-10.9,1.68),(48,-10.2,7.4)),
            ('High altar',(66.12,0,1.99),(79.0,0,5.1)),
            ('West organ reverse',(28.2,0,1.70),(5.7,0,13.15)),
            ('Lady Chapel',(103.0,CHAPEL_Y,1.65),(112.8,CHAPEL_Y,4.75)),
    ]:
        def world(p):
            return (*np.round(origin+p[0]*east+p[1]*north,3),round(p[2]+floor_z,3))
        print(label,world(eye),'→',world(target))


if __name__=='__main__':
    main()
