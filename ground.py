from plaza import pools
from geo import *
from collections import defaultdict
from city import prism
out=open('shore.jsonl','wb');water=open('water.jsonl','wb');roads=open('streets.jsonl','wb')
def tiles(g,step):
 x,y,X,Y=g.bounds
 for i in range(int(x//step),int(X//step)+1):
  for k in range(int(y//step),int(Y//step)+1):
   b=s.box(i*step,k*step,(i+1)*step,(k+1)*step)
   if g.intersects(b):yield i,k,b
for i,k,b in tiles(s.box(-5200,-11700,8000,11700),1000):
 xy,t,_=plane(b.difference(s.union_all(pools)));write(water,f'Hudson - East River - Harbor {i}/{k}','#436e7d',np.column_stack([xy,np.full(len(xy),-3)]),t)
for i,k,b in tiles(land,500):
 for m,p in enumerate(polys(land.intersection(b).difference(s.union_all(pools)))):
  v,t,_=prism(p,3.6);v[:,2]-=3.6
  write(out,f'Manhattan shoreline {i}/{k}.{m}','#b7b1a4',v,t)
area=land.buffer(1);s.prepare(area)
batches=defaultdict(list)
for f in features('road'):
 g=project(f['geometry'])
 if not area.intersects(g):continue
 if not g.is_valid:g=g.buffer(0)
 if not area.contains(g):g=g.intersection(area)
 for p in polys(g.simplify(.23)):
  c=p.centroid
  if p.area>2:batches[int(c.x//250),int(c.y//250)].append(p)
for key,ps in batches.items():
 v=[];t=[]
 for p in ps:
  xy,idx,_=plane(p)
  t.extend(idx+len(v));v.extend(xy)
 write(roads,'NYC Roadbed %d/%d'%key,'#606265',np.column_stack([v,np.full(len(v),.2)]),t)
print('road area',sum(p.area for ps in batches.values() for p in ps),'tiles',len(batches))
