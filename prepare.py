from geo import *
import sqlite3,os,sys
from collections import defaultdict,Counter
db=sqlite3.connect('Manhattan.sqlite')
db.execute('CREATE TABLE IF NOT EXISTS geometry (key TEXT PRIMARY KEY, layer TEXT, name TEXT, x REAL,y REAL,west REAL,south REAL,east REAL,north REAL,height REAL,faces INTEGER,packet BLOB)')
masks=features('towers-mask')
bins={str(b) for a in masks for b in a['properties']['bins']}|{'1089309','1085637'}
centers={a['properties']['name']:project(a['geometry']).centroid.coords[0] for a in masks}
def add(layer,key,n,c,v,t,anchor):
 v=np.ascontiguousarray(v.round(3));t=np.ascontiguousarray(t,dtype=np.int32)
 assert len(c)==7 and c.startswith('#') and np.isfinite(v).all() and t.min()>=0 and t.max()<len(v)
 a,b,d=v[t].transpose(1,0,2);norm=np.cross(b-a,d-a)
 t=t[(norm*norm).sum(1)>1e-10]
 if not len(t):return
 x,y,z=v.min(0);X,Y,Z=v.max(0)
 assert z>=-100 and Z<600,(n,z,Z)
 if anchor is None:anchor=[(x+X)/2,(y+Y)/2]
 packet=j.dumps([layer,key,n,c,v,t],option=j.OPT_SERIALIZE_NUMPY)
 db.execute('INSERT INTO geometry VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(key,layer,n,*anchor,x,y,X,Y,Z,len(t),packet))
for layer in sys.argv[1:]:
 db.execute('DELETE FROM geometry WHERE layer=?',(layer,))
 dropped=Counter()
 for i,row in enumerate(open(layer+'.jsonl','rb')):
  n,c,v,t,*extra=j.loads(row);anchor=extra[0] if extra else None
  if layer in ['blocks','facades']:
   b=n.split(' | BIN ')[1].split(' ')[0]
   if b in bins:dropped[b]+=1;continue
  v=np.array(v,dtype=float);t=np.array(t,dtype=np.int32)
  if layer in ['blocks','facades'] and '| survey' in n:v[:,:2]+=[-.13235,.91645]
  if layer=='towers':anchor=centers[n.split(' | ')[0]]
  key=f'{layer}-{i}'
  if layer in ('parks','canopy') and max(np.ptp(v[:,:2],axis=0))>550:
   cells=np.floor(v[t,:2].mean(1)/300).astype(int)
   labels=cells[:,0]*1000+cells[:,1]
   for l in np.unique(labels):
    ids,inv=np.unique(t[labels==l].flatten(),return_inverse=True)
    add(layer,key+'-'+str(l),n,c,v[ids],inv.reshape(-1,3),None)
  else:add(layer,key,n,c,v,t,anchor)
 db.commit();print(layer,db.execute('SELECT count(*),sum(faces),max(height) FROM geometry WHERE layer=?',(layer,)).fetchone(),dropped,flush=True)
