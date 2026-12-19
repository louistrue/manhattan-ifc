from build import Batch
from typology import classify
import numpy as np

def building(covered,base=0):
    return dict(key='blocks-123',color='#ba7856',name='Brick commercial loft',base=base,top=18,
                walls=[[0,0,13,0,base,18,covered]],
                profile=classify('Brick commercial loft','#ba7856',18-base),
                roof=dict(z=18,area=121,outline=[[0,0],[13,0],[13,10],[0,10]],holes=[[[5,5],[8,5],[8,8],[5,8]]]))

for covered in [False,True]:
    g=Batch(building(covered))
    items=g.build()
    assert g.count['curb_segments']==8 and g.count['cornices']==1
    assert (g.count['windows']>0)==(not covered)
    assert g.count['doors']==int(not covered)
    for _,_,name,_,v,t in items:
        points=np.array(v)
        assert np.isfinite(points).all()
        if 'curb' not in name:assert (points[:,1]<0).all()
        a,b,c=points[t].transpose(1,0,2)
        assert (np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-8).all()
g=Batch(building(False))
g.row['walls'][0][4]=7
g.build()
assert g.count['windows']>0 and g.count['doors']==0

from finish import Finish
from locate import rows
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile,json
for covered in (False,True):
    g=Finish(building(covered))
    out=g.build()
    assert bool(out)!=covered
    assert all(a[1].startswith('finish-') for a in out)
with TemporaryDirectory() as d:
    with zipfile.ZipFile(Path(d)/'Finish-2.zip','w') as f:
        f.writestr('finish-2.jsonl',json.dumps(dict(key='blocks-123',name='example',part=0)))
        f.writestr('finish-2-000.ifc','')
    assert next(rows(Path(d),'EXAMPLE'))[2]=='finish-2-000.ifc'
