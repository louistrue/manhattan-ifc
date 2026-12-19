"""Use published V2 survey registrations and fitted interiors without raw GIS caches."""
from pathlib import Path
import math,sys,sqlite3,os
import numpy as np,orjson as j,shapely as s
from extension.catalog import labels
import towers
src=sqlite3.connect(Path(os.environ['SKY_INPUT']).resolve().as_uri()+'?mode=ro',uri=True)
d=sqlite3.connect(os.environ['SKY_OUTPUT'])
def database(path):return d
def get(slug):
 name=labels[slug]
 t=towers.Tower(name,j.loads(Path('../towers-footprints.json').read_bytes())[name])
 t.o=t.center-towers.ORIGIN
 t.z=15.28 if slug=='empire' else next(r['z'] for r in j.loads(Path('audit/'+slug+'.json').read_bytes()) if r['label'].startswith('001 '))
 return t
def local(t,v):
 a=np.asarray(v,float).copy();a[:,:2]=(a[:,:2]-t.o)@t.rotation.T;a[:,2]-=t.z;return a
def records(slug):
 if slug=='edge':
  from extension.edge import generate as e
  if not e.MESH:
   e.outdoor()
   start=e.mesh_counts()
   e.peak(*e.observation())
   e.reflected_geometry(start,lambda x,y:(x,e.INDOOR_Y-y))
  for i,(n,c,v,f) in enumerate(e.records()):yield slug,'edge-l3-'+str(i),'30 Hudson Yards | '+n,c,v,f
 else:
  for p, in src.execute('select packet from geometry where layer=? and key not like ? order by rowid',(slug,slug+'-a-%')):yield j.loads(p)
def put(db,layer,key,name,c,v,f):
 a=np.asarray(v,float);f=np.asarray(f,int)
 assert np.isfinite(a).all() and f.min()>=0 and f.max()<len(a)
 i,k,l=a[f].transpose(1,0,2)
 f=f[np.linalg.norm(np.cross(k-i,l-i),axis=1)>1e-8]
 if not len(f):raise ValueError(key)
 ids,f=np.unique(f,return_inverse=True)
 a=a[ids];f=f.reshape(-1,3)
 assert len(a)<=25000
 x,y,_=a.min(0);X,Y,Z=a.max(0)
 db.execute('insert into geometry values(?,?,?,?,?,?,?,?,?,?,?,?)',(key,layer,name,(x+X)/2,(y+Y)/2,x,y,X,Y,Z,len(f),j.dumps([layer,key,name,c,a.tolist(),f.tolist()])))
def replace(k,p,v,f):
 l,key,n,c,*_=j.loads(p)
 d.execute('delete from geometry where key=?',(k,))
 if len(f):put(d,l,key,n,c,v,f)
 else:d.execute('delete from storeys where key=?',(k,))
