"""Validate interchange, roof clearance and targeted open entrance sightlines."""
import re
from pathlib import Path
import numpy as np
from probe import F, frame, interior, orjson
from section import ray_roof

ROOT=Path(__file__).parent
PORTALS={
    'gct': [((0,-65,2),(0,-62.61,2))],
    'nypl': [((46.02,y,2),(41.54,y,2)) for y in (-7.05,0,7.05)],
    'patrick': [((-1,y,2),(2.15,y,2)) for y in (-10.4,0,10.4)]
               + [((-1,0,26.25),(2.59,0,26.25))],
}

def roof(n):
    return any(w in n.lower() for w in (' roofing',' roofs',' raised longitudinal roof',' raised roof',' long roof',' slate gables','roof valleys','lady chapel roof'))

def count_crossings(tris,a,b):
    a,b=np.array(a),np.array(b)
    p,q,r=tris.transpose(1,0,2)
    direction=b-a
    v=q-p
    w=r-p
    k=np.cross(direction,w)
    det=(v*k).sum(1)
    mask=abs(det)>1e-8
    v,w,k,p,det=(item[mask] for item in (v,w,k,p,det))
    d=a-p
    u=(d*k).sum(1)/det
    m=np.cross(d,v)
    v2=(direction*m).sum(1)/det
    t=(w*m).sum(1)/det
    return int(((u>=-1e-7)&(v2>=-1e-7)&(u+v2<=1+1e-7)&(t>0)&(t<1)).sum())

for slug in F:
    origin,basis=frame(slug)
    roofs=[]
    meshes=[]
    counts=[]
    for ln,line in enumerate((ROOT/(slug+'.jsonl')).open('rb'),1):
        name,color,p,f=orjson.loads(line)
        p,f=np.array(p),np.array(f)
        assert name and re.fullmatch('#[0-9a-f]{6}',color)
        assert 3<=len(p)<=25000 and p.shape==(len(p),3) and np.isfinite(p).all()
        assert len(f)>0 and f.shape==(len(f),3) and f.dtype.kind in 'iu'
        assert f.min()==0 and f.max()==len(p)-1
        e=p[f[:,1:]]-p[f[:,0,None]]
        assert ((np.cross(e[:,0],e[:,1])**2).sum(1)>1e-11).all()
        local=(p-origin)@basis.T
        meshes.append(local[f])
        if roof(name):roofs.append(local[f])
        counts.append((len(p),len(f)))
    triangles=np.concatenate(meshes)
    hits=sum(count_crossings(triangles,a,b) for a,b in PORTALS[slug])
    assert hits==0,(slug,hits)
    old=np.concatenate([p for _,_,p,_ in interior(slug)])
    r=np.concatenate(roofs).reshape(-1,3)
    z=ray_roof(r,np.arange(len(r)).reshape(-1,3),old[:,:2])
    above=old[:,2]>z+.15
    exposed=old[above&np.isfinite(z)]
    absent=old[~np.isfinite(z)]
    print(slug,len(counts),'products',sum(v for v,_ in counts),'vertices',
          sum(f for _,f in counts),'faces',max(v for v,_ in counts),'max verts',
          hits,'opening intersections',len(exposed),'above roof',len(absent),'outside roof XY')
    for label,p in [('above roof',exposed),('outside XY',absent)]:
        if len(p):print(' ',label,p.min(0).round(2),p.max(0).round(2))
    assert not len(exposed)
    assert not len(absent) or (slug=='gct' and absent[:,2].max() < 0) or (slug=='patrick' and absent[:,2].max()<.1)
