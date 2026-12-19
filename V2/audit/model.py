from envelopes import *
from pathlib import Path
import subprocess,json
root=Path('Landmark-Review')
root.mkdir(exist_ok=True)
db=database('audit/model.sqlite')
db.execute('create table if not exists storeys(key text primary key, info text)')
def parts(g):
 if g.geom_type=='Polygon':
  if g.area>1e-5:yield g
 elif g.geom_type in ['MultiPolygon','GeometryCollection']:
  for p in g.geoms:yield from parts(p)
def solid(t,geometry,z,top,c):
 for p in parts(sh.set_precision(geometry,.001)):
  p=sh.orient_polygons(p)
  for tri in sh.constrained_delaunay_triangles(p).geoms:
   a=list(sh.orient_polygons(tri).exterior.coords)[:3]
   t.sheet(c,[(x,y,top) for x,y in a])
   if top>z:t.sheet(c,[(x,y,z) for x,y in reversed(a)])
  if top>z:
   for loop in [p.exterior,*p.interiors]:
    xy=list(loop.coords)[:-1]
    t.ring_strip(c,[(x,y,z) for x,y in xy],[(x,y,top) for x,y in xy])
def wipe(slug):
 db.execute('delete from storeys where key in (select key from geometry where layer=?)',(slug,))
 db.execute('delete from geometry where layer=?',(slug,))
def add(slug,key,n,c,v,f,level=None):
 put(db,slug,key,n,c,v,f)
 if level:db.execute('insert into storeys values (?,?)',(key,json.dumps(level)))
def flush(t,kind,level):
 for i,(c,(v,f)) in enumerate(t.parts.items()):
  if not f:continue
  a=np.asarray(v,float);a[:,:2]=a[:,:2]@t.rotation+t.o;a[:,2]+=t.z
  for k in range(0,len(f),7500):
   q=a[np.asarray(f[k:k+7500])].reshape(-1,3)
   points,indices=np.unique(q.round(3),axis=0,return_inverse=True)
   key=f'{t.slug}-a-{t.id}-{i}-{k}'
   add(t.slug,key,t.name+' | '+level['label']+' | '+kind,c,points,indices.reshape(-1,3),level)
 t.parts.clear();t.id+=1
def save(slug,style='all',dest=None):
 db.commit()
 with subprocess.Popen(['node','levels-writer.mjs',str(dest or root/(slug+'.ifc'))],stdin=subprocess.PIPE) as proc:
  for p,info in db.execute('select packet,info from geometry left join storeys using(key) where layer=? order by geometry.rowid',(slug,)):
   if style=='stack' and (b'Exterior' in p[:170] or b'Roofline' in p[:170]):continue
   proc.stdin.write((p[:-1]+b','+info.encode()+b']' if info else p)+b'\n')
  proc.stdin.close();assert proc.wait()==0
def emit_face(t,a,b,d,c,mat,index,low,high):
 if os.getenv("SKY_INPUT"):
  from skins import detail
  if detail(t,a,b,d,c,mat,index,low,high):return
 length=np.linalg.norm(b-a)
 if length<.005:return
 # Split the elevation into coplanar glass and frame tiles. No opaque wall behind glass.
 n=max(1,round(length/mat.pitch))
 if high-low<1.15 or low<-.1 or length<.8:
  t.sheet(mat.shell,[a,b,c,d]);return
 def quad(x,X,y,Y,color):
  A=a+(d-a)*y;B=b+(c-b)*y;D=a+(d-a)*Y;C=b+(c-b)*Y
  t.sheet(color,[A+x*(B-A),A+X*(B-A),D+X*(C-D),D+x*(C-D)])
 u=(1-mat.opening)*.52
 quad(0,1,0,u,mat.shell);quad(0,1,1-u,1,mat.shell)
 for k in range(n):
  gap=(1-mat.fill)*.5
  l=(k+gap)/n;r=(k+1-gap)/n
  color=mat.glass[(k+index*3+k//5+int(low/11))%len(mat.glass)]
  quad(l,r,u,1-u,color)
  metal=mat.frame if mat.fill>.78 else mat.shell
  quad(k/n,l,u,1-u,metal);quad(r,(k+1)/n,u,1-u,metal)
  if mat.fins and k:
   delta=np.cross(b-a,d-a);delta=delta/max(1e-9,np.linalg.norm(delta))*min(.19,mat.fins)
   p=a+k/n*(b-a);q=d+k/n*(c-d)
   t.sheet(mat.frame,[p,p+delta,q+delta,q])
def facade(t,lo,hi):
 mid=(lo+hi)/2
 active=[b for b in t.bands if b[0]<=mid<b[1]]
 polys=[Polygon(t.ring(b,mid)[:,:2]) for b in active]
 for i,b in enumerate(active):
  A=t.ring(b,lo);B=t.ring(b,hi);M=(A+B)/2
  rest=sh.union_all(polys[:i]+polys[i+1:])
  for k in range(len(M)):
   a,d=A[k-1],B[k-1];q,c=A[k],B[k]
   if t.slug=='edge':
    if 335.28<=lo<338.45 and k==1:
     # South vestibule to the viewing deck.
     q=a+(q-a)*((-1.52-a[0])/(q[0]-a[0]));c=d+(c-d)*((-1.52-d[0])/(c[0]-d[0]))
    if 340.64<=lo<344.13 and k==3:
     # East stair landing from Skyline Seats to Peak.
     a=a+(q-a)*((37.32-a[1])/(q[1]-a[1]));d=d+(c-d)*((37.32-d[1])/(c[1]-d[1]))
   if rest.is_empty:emit_face(t,a,q,d,c,b[-1],k,lo,hi);continue
   line=sh.LineString([M[k-1,:2],M[k,:2]])
   for piece in sh.get_parts(line.difference(rest)):
    if piece.length<.001:continue
    x,y=sorted([line.project(sh.Point(p),normalized=True) for p in (piece.coords[0],piece.coords[-1])])
    emit_face(t,a+x*(q-a),a+y*(q-a),d+x*(c-d),d+y*(c-d),b[-1],k,lo,hi)
