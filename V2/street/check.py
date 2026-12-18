from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()))
import relief
from geo import j,np
relief.grid[:]=np.load('grade.npy')
root=Path(__file__).parent
overall=0
evidence={}
for layer in (sys.argv[1:] or ('markings','furniture','sidewalks')):
    files=root/(layer+'.jsonl')
    products=triangles=vertices=maximum=0
    margin=float('inf')
    areas=Counter()
    by_type=Counter()
    for line in files.open('rb'):
        name,color,v,t,anchor=j.loads(line)
        v=np.asarray(v)
        t=np.asarray(t)
        assert len(v)<=25_000 and v.shape[1]==3 and bool(np.isfinite(v).all()), name
        assert t.shape[1]==3 and t.min()>=0 and t.max()<len(v), name
        a,b,c=v[t].transpose(1,0,2)
        normals=np.cross(b-a,c-a)
        assert np.min((normals*normals).sum(1))>1.e-10, name
        assert np.isfinite(anchor).all() and len(anchor)==2, name
        if layer=='markings':
            xy=np.concatenate([v[:,:2],(a[:,:2]+b[:,:2]+c[:,:2])/3])
            z=np.concatenate([v[:,2],(a[:,2]+b[:,2]+c[:,2])/3])
            margin=min(margin,float(np.min(z-relief.elev(xy)-.20)))
        area,rest=name.split(' · ',1)
        areas[area]+=len(t)
        by_type[rest.rsplit(' ',1)[0]]+=len(t)
        maximum=max(maximum,len(v))
        products+=1
        triangles+=len(t)
        vertices+=len(v)
    assert products,layer
    overall+=triangles
    evidence[layer]={'products':products,'vertices':vertices,'triangles':triangles,
                     'max_vertices_per_product':maximum,'triangles_by_area':dict(areas),
                     'triangles_by_type':dict(by_type)}
    if layer=='markings':
        evidence[layer]['minimum_paint_clearance_m']=round(margin,5)
assert overall<=3_000_000, overall
if 'markings' in evidence and evidence['markings']['minimum_paint_clearance_m']<.006:
    raise ValueError(evidence['markings']['minimum_paint_clearance_m'])
evidence['total_triangles']=overall
evidence['nyc_sidewalk_source_records']=9514
if not sys.argv[1:]: (root/'validation.json').write_bytes(j.dumps(evidence,option=j.OPT_INDENT_2))
print([(k,v['products'],v['triangles'],v['max_vertices_per_product']) for k,v in evidence.items() if isinstance(v,dict)], overall)
