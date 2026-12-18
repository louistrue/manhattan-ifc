"""Check delivery packet shape, location, geometry, and limits."""
from pathlib import Path
import json
import re
import numpy as np
import orjson

root=Path('V2/rail')
report={}
for kind in ('metro','stations','portals'):
    path=root/(kind+'.jsonl')
    stats=dict(products=0,vertices=0,triangles=0,max_vertices=0)
    bounds=np.array([[np.inf]*3,[-np.inf]*3])
    names=set()
    with path.open('rb') as f:
        for row in f:
            name,color,vertices,triangles,anchor=orjson.loads(row)
            v=np.array(vertices); t=np.array(triangles)
            assert name not in names,(kind,name)
            names.add(name)
            assert re.fullmatch(r'#[0-9a-f]{6}',color)
            assert v.shape==(len(v),3) and np.isfinite(v).all() and 3<=len(v)<=25000
            assert t.shape==(len(t),3) and len(t)>0 and t.min()>=0 and t.max()<len(v)
            assert len(anchor)==2 and np.isfinite(anchor).all()
            assert np.all(v.min(0)[:2]-5<=anchor) and np.all(anchor<=v.max(0)[:2]+5)
            a,b,c=v[t].transpose(1,0,2)
            assert np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>9.9e-6)
            stats['products']+=1; stats['vertices']+=len(v); stats['triangles']+=len(t)
            stats['max_vertices']=max(stats['max_vertices'],len(v))
            bounds[0]=np.minimum(bounds[0],v.min(0));bounds[1]=np.maximum(bounds[1],v.max(0))
    stats['bounds_xyz']=bounds.tolist()
    stats['bytes']=path.stat().st_size
    report[kind]=stats
report['total_triangles']=sum(x['triangles'] for x in report.values())
print(json.dumps(report,indent=2))
