from geo import *
from collections import Counter,defaultdict
import sys
counts=Counter()
def mesh(faces):
 verts={};tris=[];walls=[]
 for typ,rings in faces:
  ids=[];ends=[]
  for r in rings:
   points=list(zip(*[iter(map(float,r.split()))]*3))
   if points[-1]==points[0]:points.pop()
   ids.extend(verts.setdefault(p,len(verts)) for p in points)
   ends.append(len(ids))
  if len(ids)==4 and len(ends)==1 and typ=='W':
   a,b,c,d=ids
   tris.extend(((a,b,c),(a,c,d)));walls.append(ids)
  elif len(ids)==3:tris.append(ids)
  elif len(ids)>3:
   p=np.array(points) if len(ends)==1 else np.array([list(verts)[i] for i in ids])
   n=np.cross(p[:ends[0]],np.roll(p[:ends[0]],-1,axis=0)).sum(0)
   axis=np.argmax(abs(n))
   uv=p[:,[(axis+1)%3,(axis+2)%3]]
   t=ear.triangulate_float64(uv,np.array(ends,dtype=np.uint32)).reshape(-1,3)
   if n[axis]<0:t=t[:,::-1]
   tris.extend(np.array(ids)[t])
 v=np.array(list(verts))
 v[:,:2]=feet(v[:,:2]);v[:,2]=(v[:,2]-v[:,2].min())*.30480061
 return v,tris,walls
def prism(g,h):
 v=[];t=[];walls=[]
 for p in polys(g):
  xy,f,ends=plane(p);n=len(xy);o=len(v)
  for z in [0,h]:v.extend(np.column_stack([xy,np.full(n,z)]))
  t.extend(f[:,::-1]+o);t.extend(f+n+o)
  for l,r in zip([0,*ends],ends):
   for i in range(int(l),int(r)):
    a=i+o;b=(i+1 if i+1<r else int(l))+o
    t.extend([[a,b,b+n],[a,b+n,a+n]]);walls.append([a,b,b+n,a+n])
 return np.array(v),t,walls
warm='aa785d b18a72 a06e57 c6ab89 b78e75 935f50 bba58e d2b999 946453 a37866 b09582 c6b49b'.split()
stone='d1c5af c6b99f b7aaa0 c4b8a8 d6c9b3 b29d88 a49689'.split()
glass='74919f 78949c 648290 7898a8 506874 8a9fa8 93a8ab 657984'.split()
def building(k,g,attr,survey):
 h=float(attr.get('height_roof') or 0)*.3048
 year=int(float(attr.get('construction_year') or 0));seed=int(k)*7919
 mode='survey'
 if survey:
  v,t,walls=mesh(survey)
  hh=v[:,2].max()
  box=s.box(*v[:,:2].min(0),*v[:,:2].max(0))
  if not t or hh<1 or hh>550 or (h>1 and abs(hh-h)>max(12,.27*h)) or box.intersection(g.envelope).area<.65*max(box.area,g.envelope.area):
   counts['conflict']+=1;survey=None
 if not survey:
  mode='footprint'
  if h<1:counts['estimated']+=1;h=4
  v,t,walls=prism(g,h)
 counts[mode]+=1
 c=g.representative_point();anchor=[c.x,c.y];name=(attr['name'] or 'Manhattan')+' | BIN '+attr['bin']+' | '+k+' | '+mode
 palette=glass if year>=1960 and h>48 else stone if h>40 or year>=1980 else warm
 write(out,name,'#'+palette[seed%len(palette)],v,t,anchor)
 if h<38 or not walls:return
 w=v[np.array(walls)];wv=[];wt=[]
 for q in w:
  z=q[:,2];base=z.min();height=z.max()-base
  if height<10 or np.count_nonzero(z==base)!=2 or np.count_nonzero(z==z.max())!=2:continue
  q=np.roll(q,-np.argmin(z),axis=0)
  if q[1,2]!=base:q=np.roll(q,1,axis=0)
  a,b,c,d=q
  if abs(a[0]-d[0])+abs(a[1]-d[1])+abs(b[0]-c[0])+abs(b[1]-c[1])>.05:continue
  u=b-a;length=np.linalg.norm(u)
  if length<6:continue
  u/=length;off=np.array([u[1],-u[0],0])*.075
  levels=max(1,round(height/(3.85 if h>100 else 3.25)))
  x=a+off+u*.65;y=b+off-u*.65
  for m in range(levels):
   lo=np.array([0,0,(m+.31)*height/levels]);hi=np.array([0,0,(m+.81)*height/levels])
   i=len(wv);wv.extend([x+lo,y+lo,y+hi,x+hi]);wt.extend([[i,i+1,i+2],[i,i+2,i+3]])
 if wt:write(detail,name+' | inferred glazing','#415663' if palette==glass else '#504e4b',wv,wt,anchor)
if __name__=='__main__':
 out=open('blocks.jsonl','wb');detail=open('facades.jsonl','wb')
 data={};s.prepare(land)
 for f in features('buildings'):
  a=f['properties'];g=project(f['geometry'])
  if not g.is_valid:g=g.buffer(0)
  if g.area>1 and land.intersects(g):data[a['doitt_id']]=(g,a)
 chunks=defaultdict(list)
 for line in open('lod2.jsonl','rb'):
  k,faces=j.loads(line)
  if k in data:chunks[k].extend(faces)
 for i,(k,(g,a)) in enumerate(data.items()):
  building(k,g,a,chunks.pop(k,None))
  if i%5000==0:print(i,counts,flush=True)
 print(counts)
