from cuts import *
# Partition the stair and floor geometry into horizontal treads; test a vertical pedestrian envelope.
def sections():
 groups=defaultdict(list)
 for layer,name,p in d.execute("select layer,name,packet from geometry where layer in ('midtown','downtown')"):
  if not name.endswith(('paving','corridor slab','stair treads','stair treads and risers','escalator decks')):continue
  *_,v,f=j.loads(p);tris=np.array(v)[f];a=tris[:,1]-tris[:,0];b=tris[:,2]-tris[:,0]
  for t in tris[abs(np.cross(a,b)[:,2])>.005]:
   if np.ptp(t[:,2])>.02:
    if 'escalator decks' not in name:continue
    for z in np.arange(t[:,2].min(),t[:,2].max(),.3):
     pts=[]
     for u,w in zip(t,t[[1,2,0]]):
      if z<=u[2]<=z+.30:pts.append(u[:2])
      for zz in [z,z+.3]:
       if (u[2]<zz)!=(w[2]<zz):pts.append((u+(w-u)*(zz-u[2])/(w[2]-u[2]))[:2])
     if len(pts)>=3:groups[(name,round(z,3))].append(s.MultiPoint(pts).convex_hull)
   else:groups[(name,round(float(t[:,2].max()),3))].append(Polygon(t[:,:2]))
 # discard lower shell of each slab wherever overlapped by the walking surface
 shapes={k:s.union_all(v) for k,v in groups.items()}
 for (name,z),shape in shapes.items():
  if shape.area<.01:continue
  upper=s.union_all([a for (n,h),a in shapes.items() if name==n and z<h<=z+.55])
  m=shape.difference(upper).buffer(-.025)
  if not m.is_empty:yield m,z,name
def clear():
 cuts=list(sections());tree=s.STRtree([a[0] for a in cuts]);stats=Counter()
 layers=['oculus','concourse','gct','summit','penn','shore','streets','sidewalks','blocks','stations','parks','markings','frontage','upper','wtc3','wtc4','aspire','memorial']
 for k,l,x,y,X,Y in d.execute('select key,layer,west,south,east,north from geometry where layer in ('+','.join('?'*len(layers))+') and west<1650 and east>-1900 and south<-2800 and north>-8200',layers).fetchall():
  ids=tree.query(box(x,y,X,Y),predicate='intersects')
  if not len(ids):continue
  for i in ids:
   mask,z,n=cuts[i]
   row=d.execute('select packet from geometry where key=?',(k,)).fetchone()
   if not row:break
   count=cut(row[0],mask,z+2.28,z+.045)
   if count:stats[l]+=count
 print('Clearance',len(cuts),stats,flush=True)
 d.execute('delete from storeys where key not in (select key from geometry)')
 d.commit()
 (out/'Checks/transfers.json').write_bytes(j.dumps(dict(walkingPatches=len(cuts),clearance=2.28,facesTrimmed=stats),option=j.OPT_INDENT_2))
clear()
