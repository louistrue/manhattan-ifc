"""Find city façade batches with triangles close to the matched shell."""
import numpy as np
import shapely
from probe import F, db, frame, load, orjson
from section import ray_roof

with db('Manhattan') as con:
    for slug in F:
        _,_,v,t=load(slug)
        origin,basis=frame(slug)
        world=v@basis+origin
        low,high=world.min(0),world.max(0)
        tris=v[t]
        e=tris[:,1:]-tris[:,0,None]
        roof=abs(np.cross(e[:,0],e[:,1])[:,2]) > .002
        footprint=shapely.union_all(shapely.polygons(tris[roof,:,:2]))
        buffered=footprint.buffer(.65)
        rows=con.execute("""select key,packet from geometry
                            where layer in ('frontage','upper') and
                            west<? and east>? and south<? and north>?""",
                         (high[0]+1,low[0]-1,high[1]+1,low[1]-1))
        counts=[]
        for key,packet in rows:
            _,_,_,_,pv,pt=orjson.loads(packet)
            centroids=(np.array(pv)[pt].mean(1)-origin)@basis.T
            hits=shapely.contains_xy(buffered,centroids[:,0],centroids[:,1])
            c=centroids[hits]
            if not len(c):continue
            exact=shapely.contains_xy(footprint,c[:,0],c[:,1])
            z=ray_roof(v,t,c[:,:2])
            hits=(c[:,2]>=v[:,2].min()-.4)&((c[:,2]<=z+.6)|~exact)
            if hits.sum()>=10:counts.append((key,int(hits.sum())))
        print(slug,sorted(counts,key=lambda pair:-pair[1]))
