import os
if os.getenv("SKY_INPUT"):from snapshot import *
else:from base import *
from shapely import Polygon,LineString,box
from collections import Counter
def cut(p,mask,ceiling=1e4,bottom=-500):
 l,k,n,c,v,f=j.loads(p);V=np.array(v);F=np.array(f)
 tris=V[F];lo=tris.min(1);hi=tris.max(1)
 x,y,X,Y=mask.bounds
 ids=np.where((lo[:,0]<X)&(hi[:,0]>x)&(lo[:,1]<Y)&(hi[:,1]>y)&(lo[:,2]<ceiling)&(hi[:,2]>bottom))[0]
 if not len(ids):return 0
 ids=ids[s.intersects(mask,s.box(lo[ids,0]-.001,lo[ids,1]-.001,hi[ids,0]+.001,hi[ids,1]+.001))]
 drop=[];extra=[]
 for idx in ids:
  t=tris[idx];a,b,g=t;A=np.stack([b-a,g-a]);normal=np.cross(*A)
  vertical=abs(normal[2])<1e-9
  if vertical:
   axis=np.argmax(np.ptp(t[:,:2],axis=0))
   low=t[np.argmin(t[:,axis])];high=t[np.argmax(t[:,axis])]
   line=LineString([low[:2],high[:2]])
   inter=line.intersection(mask)
   if inter.length<.00001:continue
   def segments(shape):
    if shape.geom_type=='LineString':yield shape
    elif hasattr(shape,'geoms'):
     for q in shape.geoms:yield from segments(q)
   cutter=s.union_all([box(q.bounds[axis],bottom,q.bounds[axis+2],ceiling) for q in segments(inter)])
   cols=[axis,2]
  else:
   cols=[0,1];cutter=mask
  local=t[:,cols];tri=Polygon(local)
  if tri.area<1e-11 or not tri.intersects(cutter):continue
  inv=np.linalg.inv(A[:,cols])
  if not vertical:
   for z,sign in [(ceiling,1),(bottom,-1)]:
    if ((t[:,2]-z)*sign<=0).all():continue
    q=[]
    for u,w in zip(t,t[[1,2,0]]):
     if (u[2]-z)*sign<=0:q.append(u[:2])
     if (u[2]<z)!=(w[2]<z):q.append((u+(w-u)*(z-u[2])/(w[2]-u[2]))[:2])
    if len(q)<3:cutter=Polygon();break
    cutter=cutter.intersection(Polygon(q))
  rest=tri.difference(cutter)
  if rest.area>=tri.area-1e-10:continue
  drop.append(idx)
  for part in s.constrained_delaunay_triangles(rest).geoms:
   xyz=(np.asarray(part.exterior.coords)[:3]-local[0])@inv@A+a
   if np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])@normal<0:xyz=xyz[::-1]
   extra.extend(xyz)
 if drop:
  keep=np.delete(F,drop,axis=0)
  if extra:
   keep=np.vstack([keep,np.arange(len(extra)).reshape(-1,3)+len(V)]);V=np.vstack([V,extra])
  replace(k,p,V,keep)
 return len(drop)
def footprint(layer,pattern):
 masks=[project_mesh(p) for p, in d.execute('select packet from geometry where layer=? and name like ?',(layer,pattern))]
 assert len(masks),(layer,pattern)
 return s.union_all(masks)
def apply(masks,layers):
 masks=[m for m in masks if not m.is_empty]
 tree=s.STRtree(masks);stats=Counter()
 for k,l,x,y,X,Y in d.execute('select key,layer,west,south,east,north from geometry where layer in ('+','.join('?'*len(layers))+')',layers).fetchall():
  ids=tree.query(box(x,y,X,Y),predicate='intersects')
  if not len(ids):continue
  mask=s.union_all([masks[i] for i in ids]);s.prepare(mask)
  p=d.execute('select packet from geometry where key=?',(k,)).fetchone()[0]
  stats[l]+=cut(p,mask)
 return stats
def surface():
 masks=[]
 for l,n in [('oculus','%concourse slab and passage%'),('gct','Dining Concourse structural foundation'),('penn','%main train hall floor'),('atrium','%indicative Z'),('patrick','%ground structural mat'),('nypl','Ground event-room foundation'),('empire','%1 Estimated floor | Structural deck'),('memorial','%bronze parapet'),('concourse','Fulton Center | circulation gallery ring')]:
  geo=footprint(l,n)
  if l=='empire':geo=footprint(l,'Empire State Building | 1 Estimated floor | Structural deck')
  geo=s.union_all([Polygon(a.exterior) for a in polys(geo)]).buffer(-.09)
  if l=='concourse':geo=geo.centroid.buffer(8.55)
  assert geo.area>10,l
  print(l,geo.area,flush=True);masks.append(geo)
  if l in ('penn','atrium'):
   key='blocks-40737' if l=='penn' else 'blocks-124'
   p=d.execute('select packet from geometry where key=?',(key,)).fetchone()[0]
   print('Host trim',key,cut(p,geo.buffer(.15),100 if l=='penn' else 14.45))
 for l in [a[0] for a in d.execute("select distinct layer from geometry where name like '% | 001 | % | Structural deck'")]:
  shape=footprint(l,'% | 001 | % | Structural deck')
  masks.extend(Polygon(p.exterior).buffer(-.12) for p in polys(shape))
 return masks
if __name__=='__main__':
 if 'portal' in sys.argv:
  raw=j.loads(Path('fusion/access/openings.geojson').read_bytes())
  masks=[s.geometry.shape(r['geometry']).buffer(0) for r in raw['features']]
  assert all(abs(a.centroid.x)<12000 and abs(a.centroid.y)<14000 and .01<a.area<500 for a in masks)
  tag='portal'
 else:masks=surface();tag='buildings'
 stats=apply(masks,['shore','streets','sidewalks','parks','markings','corner','pavement'])
 print(stats,flush=True)
 d.commit()
 (out/'Checks'/(tag+'.json')).write_bytes(j.dumps(dict(masks=len(masks),area=s.union_all(masks).area,trianglesTouched=stats),option=j.OPT_INDENT_2))
