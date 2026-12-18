import sqlite3, orjson, numpy as np, shapely
from pathlib import Path
from collections import Counter
F={
'gct':('blocks-17558',(1346.475,-3171.775),(0.878406,-0.477915),16.176),
'nypl':('blocks-17281',(915.959,-3142.034),(0.879903,-0.475154),25.509),
'patrick':('blocks-38574',(1371.6425,-2519.224),(0.88446417,-0.46660811),21.87)}
def db(name): return sqlite3.connect(f'file:{name}.sqlite?mode=ro',uri=True)
def frame(slug):
 _,origin,(x,y),z=F[slug]
 return np.array((*origin,z)),np.array(((x,y,0),(-y,x,0),(0,0,1)))
def load(slug):
 origin,a=frame(slug)
 row=db('Manhattan').execute('select packet from geometry where key=?',(F[slug][0],)).fetchone()
 _,_,n,c,v,t=orjson.loads(row[0])
 return n,c,(np.array(v)-origin)@a.T,np.array(t)
def interior(slug):
 origin,a=frame(slug)
 for line in Path(f'{slug}/{slug}.jsonl').open('rb'):
  n,c,v,t=orjson.loads(line)
  yield n,c,(np.array(v)-origin)@a.T,np.array(t)
if __name__=='__main__':
 for d in ['Landmarks','Manhattan']:
  print(d,db(d).execute('select layer,count(*) from geometry group by layer').fetchall())
 for slug in F:
  n,c,v,t=load(slug)
  p=shapely.union_all(shapely.polygons(v[t][:,:,:2][np.abs(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])[:,2])>.0001]))
  print(slug,n,c,len(v),len(t),v.min(0),v.max(0), Counter(v[:,2].round(1)).most_common(18))
  print(shapely.simplify(p,.38).wkt)
  for n,c,v,t in interior(slug):
   bad=~shapely.contains_xy(p.buffer(.15),v[:,0],v[:,1])
   if sum(bad)>max(10,len(v)*.12):print('OUT',sum(bad),len(v),n,v[bad].min(0).round(2),v[bad].max(0).round(2))
