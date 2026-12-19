from model import *
from collections import Counter
# Reserve continuous clear zones around the actual room meshes, including double height spaces.
rooms_z={'aspire':[(386.33,393)],'centralpark':[(306.88,310.84)],'chrysler':[(.03,7.86)],'cps220':[(-7.12,-.26)],'edge':[(332.5,344.4)],'one57':[(5.26,14.06)],'park432':[(48.3,56.98)],'rainbow':[(236.35,244.34)],'steinway':[(-.59,10.21)],'summit':[(-5.79,-2.49),(319.59,336.3)],'west53':[(.86,5.47),(32.12,45.75),(50.96,54.4),(163.86,171.32)],'woolworth':[(-.03,9.58)],'wtc3':[(.02,18.7)],'wtc4':[(.02,14.88)]}
extra={'summit':[-5.6],'cps220':[-5.6]}
def levels(t,s):
 slug=t.slug
 n=s['count'];top=min(s['top'],max(a[1] for a in t.bands))
 anchors={1:0,n+1:top}
 anchors.update({'summit':{57:319.575,58:326.136,59:332.232,60:336.62,61:354,62:375},
 'rainbow':{65:236.325,66:242,67:245,68:251,69:255,70:259.08},
 'one57':{2:5.235},'edge':{63:329,64:334.935,65:340.7,66:344.8},
 'park432':{11:48.275,12:52.7,13:57.3},
 'centralpark':{65:306.855,66:311.24},'west53':{10:32.095,11:38.2,12:39.8,13:46.2,14:50.935},
 'aspire':{93:393.5,94:400.1}}.get(slug,{}))
 for i,h in s['anchors'].items():
  if 1<int(i)<=n and 0<h<top:anchors[int(i)]=h
 if slug=='rainbow':anchors.pop(n+1)
 x=sorted(anchors);y=[anchors[i] for i in x]
 assert min(np.diff(y))>0,(slug,anchors)
 z=np.interp(np.arange(1,n+1),x,y).round(3).tolist()
 for low,high in rooms_z[slug]:
  if low< -2:continue
  j0=min(range(n),key=lambda k:abs(z[k]-low))
  if low<1.1:j0=0
  if slug in ('edge','aspire','rainbow','summit','park432','centralpark','west53','one57'):continue
  if (j0==0 or low-z[j0-1]>2) and (j0==n-1 or z[j0+1]-low>2):z[j0]=round(low-.025,3)
 return extra.get(slug,[])+z
def build(slug,s):
 wipe(slug);t=Profile(slug);t.id=0
 Z=levels(t,s);N=len(extra.get(slug,[]))
 info=[dict(label=(f'B{N-i}' if i<N else f'{i+1-N:03}')+' | '+t.name,z=round(z+t.z,3),description='Reconstructed physical sequence. Heights and structure approximate. Suite names retain advertised floor numbering.') for i,z in enumerate(Z)]
 def at(z):return info[max(0,np.searchsorted(Z,z+.001,side='right')-1)]
 flush(t,'Roofline and architectural details',info[-1])
 limits=sorted({v for b in t.bands for v in b[:2]})
 breaks=sorted(set(limits+Z))
 if slug=='aspire':breaks=sorted(set(breaks+[415.14]))
 if slug=='edge':breaks=sorted(set(breaks+[335.28,338.45,340.64,344.13]))
 masks=[[] for r in rooms_z[slug]]
 for l,k,n,c,v,f in records(slug):
  if slug=='aspire' and not os.getenv('SKY_INPUT'):
   v=np.array(v);v[:,2]-=5.
  a=local(t,v);z=a[:,2].min()
  add(slug,k,n,c,v,f,at(z+.38))
  for i,(bot,top) in enumerate(rooms_z[slug]):
   if min(a[:,2])>top or max(a[:,2])<bot or l=='crystals':continue
   masks[i].append(sh.MultiPoint(a[:,:2]).convex_hull)
 masks=[sh.union_all(L).buffer(.045,quad_segs=2,join_style='bevel') for L in masks]
 def reserve(lo,hi):
  return sh.union_all([m for m,(a,b) in zip(masks,rooms_z[slug]) if lo<b+.01 and hi>a-.01])
 for lo,hi in zip(breaks,breaks[1:]):
  facade(t,lo,hi)
  flush(t,'Exterior glazing, piers and spandrels',at(lo))
 for h in limits:
  before=t.area(h-.00001);after=t.area(h+.00001)
  terrace=before.symmetric_difference(after)
  if slug=='rainbow' and h==259.08:continue
  if not terrace.is_empty:
   solid(t,terrace.difference(reserve(h,h)),h,h,'#99988e' if h>0 else '#77746e')
   flush(t,'Exterior setback and soffit',at(h))
 for i,z in enumerate(Z):
  hi=(Z[i+1] if i+1<len(Z) else min(max(limits),z+3.4))-.24
  shape=t.area(min(z,max(limits)-.0001)).intersection(t.area(z-.22)).buffer(-.035,join_style='mitre')
  # Maintain the outward wall at every stair-step and leave shaft penetrations open.
  permitted=shape.intersection(t.area(hi))
  for q in limits:
   if z<q<hi:permitted=permitted.intersection(t.area(q-.001)).intersection(t.area(q+.001))
  core=[];posts=[]
  for p in parts(permitted):
   if p.area<40:continue
   x,y,X,Y=p.bounds
   cx,cy=p.centroid.coords[0]
   w,d=min(8,(X-x)*.14),min(5,(Y-y)*.13)
   for side in (-1,1):
    a=box(cx-w if side<0 else cx+.95,cy-d,cx-.95 if side<0 else cx+w,cy+d)
    if w>1.8 and p.covers(a.buffer(.35)):core.append(a)
   for ring in parts(p.buffer(-.78,join_style='mitre')):
    for a,b in zip(ring.exterior.coords,list(ring.exterior.coords)[1:]):
     for m in np.linspace(a,b,max(1,math.ceil(math.dist(a,b)/7.5)),endpoint=False):
      u,v=m
      if all(np.linalg.norm(m-n)>.64 for n in posts):posts.append(m)
  voids=sh.union_all(core)
  no=reserve(z-.22,z)
  plate=shape.difference(no).difference(voids)
  if plate.area<1:plate=shape.difference(no)
  if slug=='aspire' and i==91:z=386.30
  if plate.area>.01:
   assert plate.intersection(no).area<1e-5
   solid(t,plate,z-.22,z,'#b9b0a1')
   flush(t,'Structural deck',info[i])
  else:print('existing room supplies level',slug,i+1,z,flush=True)
  clear=reserve(z,hi)
  if hi>z:
   walls=voids.buffer(.18,join_style='mitre').difference(voids).difference(clear)
   solid(t,walls,z,hi+.02,'#948f86')
   for u,v in posts:
    col=box(u-.21,v-.21,u+.21,v+.21)
    if col.disjoint(clear) and col.disjoint(voids) and permitted.covers(col):solid(t,col,z,hi+.02,'#76777b')
   flush(t,'Shaft walls and perimeter columns',info[i])
 found={json.loads(a)['label'] for a, in db.execute('select info from storeys join geometry using(key) where layer=?',(slug,))}
 assert len(found)==len(info),(slug,[x for x in info if x['label'] not in found])
 if not os.getenv('SKY_INPUT'):Path('audit/'+slug+'.json').write_text(json.dumps(info,indent=1))
 if not os.getenv('SKY_INPUT'):
  save(slug)
if __name__=='__main__':
 data=json.loads(Path('audit/levels.json').read_text())
 for slug in sys.argv[1:] or list(labels)[1:]:build(slug,data[slug])
