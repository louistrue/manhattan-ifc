from geo import *
from osm import ways
from city import prism
from collections import defaultdict
from shapely.geometry import Polygon
nj=next(v for k,t,v in ways('fortlee.osm') if k=='388120934')
# Limit the New Jersey fragment to the Palisades next to the bridge
nj=Polygon([*nj,*list(nj[::-1]-[850,0])]).buffer(0).intersection(s.box(200,6800,5000,9300))
area=s.union_all([project(a['geometry']).buffer(0) for a in features('boroughs') if a['properties']['boroname']!='Manhattan']).intersection(island.simplify(20).buffer(1710)).difference(land)
area=area.simplify(.5)
out=open('banks.jsonl','wb')
for g,label,col,h in [(nj,'Fort Lee','#71845d',55),(area,'East River and Harlem River shore','#aeaa9d',0)]:
 for i in range(-6,17):
  for k in range(-23,24):
   b=s.box(500*i,500*k,500*i+500,500*k+500)
   if not g.intersects(b):continue
   for m,p in enumerate(polys(g.intersection(b))):
    v,t,_=prism(p,h+3.6);v[:,2]-=3.6
    write(out,f'{label} {i}/{k}.{m}',col,v,t)
s.prepare(area)
batch=defaultdict(list)
for f in features('road'):
 g=project(f['geometry'])
 if not area.intersects(g):continue
 for p in polys(g.buffer(0).intersection(area).simplify(.4)):
  batch[int(p.centroid.x//300),int(p.centroid.y//300)].append(p)
for key,ps in batch.items():
 v=[];t=[]
 for p in ps:
  xy,idx,_=plane(p);t.extend(idx+len(v));v.extend(xy)
 write(out,'Nearby roadbed %d/%d'%key,'#777778',np.column_stack([v,np.full(len(v),.18)]),t)
out=open('neighbors.jsonl','wb')
for f in features('opposite'):
 g=project(f['geometry']).buffer(0)
 if not area.covers(g.representative_point()) or g.area<4:continue
 a=f['properties'];h=float(a.get('height_roof') or 0)*.3048
 if h<1:continue
 v,t,_=prism(g.simplify(.3),h)
 col=['#998477','#b29985','#c0b2a0','#b8a493'][int(a['doitt_id'])%4] if h<50 else '#8899a3'
 write(out,'Riverfront context | BIN '+a['bin'],col,v,t)
