from model import *
import render,hashlib,re
def verify(slug):
 file=root/(slug+'.ifc')
 subprocess.run(['node','audit/read.mjs',file],check=True)
 render.db=database(':memory:')
 err=0;count=0;tris=0
 bbox=[];stats=Counter()
 binary=Path('audit/'+slug+'.ifc.bin')
 with binary.open('rb') as f:
  while line:=f.readline():
   key,n,k,rgb=j.loads(line)
   v=np.frombuffer(f.read(n*4),dtype='f4').reshape(-1,3)[:,[0,2,1]].copy();v[:,1]*=-1
   t=np.frombuffer(f.read(k*4),dtype='u4').reshape(-1,3)
   l,_,name,c,V,T=j.loads(db.execute('select packet from geometry where key=?',(key,)).fetchone()[0])
   assert l==slug and len(T)==len(t)
   delta=max(abs(v.min(0)-np.min(V,axis=0)).max(),abs(v.max(0)-np.max(V,axis=0)).max())
   assert delta<.0006,(key,delta)
   err=max(err,delta)
   count+=1;tris+=len(t)
   bbox.extend([v.min(0),v.max(0)])
   layer='skin' if ' | Exterior' in name or ' | Roofline' in name else 'assembly'
   if slug=='bridges':layer=name.split(' | ')[0].split()[0]
   if slug=='concourse' and name.startswith('Fulton Center |'):layer='Fulton'
   put(render.db,layer,key,name,c,v,t)
 binary.unlink()
 assert (count,tris)==db.execute('select count(*),sum(faces) from geometry where layer=?',(slug,)).fetchone()
 levels={};groups=set();elements=set();related=set()
 for line in file.open():
  if '=IFCBUILDINGSTOREY(' in line:levels[line.split('=')[0]]=float(line.rstrip().split(',')[-1][:-2])
  if '=IFCBUILDINGELEMENTPROXY(' in line:elements.add(line.split('=')[0])
  if '=IFCRELCONTAINEDINSPATIALSTRUCTURE(' in line:
   a=re.findall(r'#\d+',line)[2:];groups.add(a.pop());assert not related.intersection(a);related.update(a)
 assert len(elements)==count and related==elements
 if levels:
  assert set(levels)==groups and len(set(levels.values()))==len(groups)
  if slug in labels:assert sorted(levels.values())==[p['z'] for p in json.loads(Path('audit/'+slug+'.json').read_text())]
 lo=np.min(bbox,axis=0);hi=np.max(bbox,axis=0)
 rec=dict(file=file.name,products=count,triangles=tris,storeys=len(levels),maxBoundsErrorMetres=float(err),sha256=hashlib.sha256(file.read_bytes()).hexdigest())
 print(rec,flush=True)
 (root/'Checks'/(slug+'.json')).write_text(json.dumps(rec,indent=2))
 c=(hi+lo)/2;D=hi-lo
 def frame(tag,eye,aspect=1.36,hide=[]):
  a=render.unit(np.array(eye));r=render.unit(np.cross(a,[0,0,1]));u=np.cross(a,r)
  w=max(abs(r)@D,abs(u)@D*aspect)*1.08
  render.render(str(root/'Views'/(slug+'-'+tag)),tuple(c),np.array(eye),w,aspect,768 if aspect<1 else 1152,exclude=hide)
 if slug in labels:
  frame('front',[.22,-1,.21],.51)
  frame('rear',[-.37,1,.42],.51)
  frame('stack',[.26,-1,.18],.51,['skin'])
 else:
  frame('front',[.3,-1,.48]);frame('rear',[-.32,1,.73])
 if slug in ['bridges','concourse']:
  layers=[a for a, in render.db.execute('select distinct layer from geometry')]
  for item in layers:
   if item=='assembly':continue
   v=np.vstack([j.loads(p)[4] for p, in render.db.execute('select packet from geometry where layer=?',(item,))])
   c=(v.min(0)+v.max(0))/2;D=v.max(0)-v.min(0)
   frame(item,[.22,-1,.45],1.8,[l for l in layers if l!=item])
 render.db.close()
for slug in sys.argv[1:]:verify(slug)
