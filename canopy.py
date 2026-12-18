from geo import *
from osm import ways,E
import parks
from scipy.spatial import cKDTree
from collections import defaultdict
central=next(parks.feature_geometry(f) for f in parks.features('nyc-parks.geojson') if f['properties']['gispropnum']=='M010')
areas,_=parks.central_details(central)
open_areas=s.union_all([areas[k] for k in ('water','lawn','path')]).buffer(1.5)
ground=central.buffer(-4).difference(open_areas)
wood=areas['woodland']
exclusions=[project(f['geometry']) for f in features('buildings') if -73.983<float(f['geometry']['coordinates'][0][0][0][0])<-73.948 and 40.764<float(f['geometry']['coordinates'][0][0][0][1])<40.801]
ground=ground.difference(s.union_all([p.buffer(1.5) for p in exclusions if central.intersects(p)]))
for g in [ground,wood]:s.prepare(g)
pts=[]
for fn in ['parks','trees']:
 for l in open(fn+'.jsonl','rb'):
  n,c,v,t,*_=j.loads(l)
  if 'trunks' in n:pts.extend(np.asarray(v)[:,:2])
tree=cKDTree(pts)
rng=np.random.default_rng(2512)
g=np.array(ground.bounds).reshape(2,2)
xy=rng.uniform(*g,(350000,2))
xy=xy[s.contains_xy(ground,*xy.T)]
xy=xy[tree.query(xy)[0]>3.7]
xy=xy[(s.contains_xy(wood,*xy.T))|(rng.random(len(xy))<.23)]
grid=defaultdict(list)
with open('canopy.jsonl','w') as output:
 m=parks.Meshes(output);count=0
 for x,y in xy:
  i,k=int(x//4),int(y//4)
  if any((px-x)**2+(py-y)**2<16 for a in range(i-1,i+2) for b in range(k-1,k+2) for px,py in grid.get((a,b),[])):continue
  grid[i,k].append((x,y))
  parks.tree(m,'Central Park | inferred',x,y,float(rng.uniform(9,32)));count+=1
  if count>=16447:break
 for key in list(m.batches):m.flush(key)
 print(count,m.stats)
memorial=next(s.Polygon(v) for k,t,v in ways('wtc.osm') if k=='129835611')
root=E.parse('wtc.osm')
xy=ll(np.array([[float(a.get('lon')),float(a.get('lat'))] for a in root.xpath('//node[tag[@k="natural" and @v="tree"]]')]))
xy=xy[s.contains_xy(memorial,*xy.T)&(tree.query(xy)[0]>2)]
with open('grove.jsonl','w') as output:
 m=parks.Meshes(output)
 for x,y in xy:parks.tree(m,'Memorial Plaza',x,y,15.)
 for key in list(m.batches):m.flush(key)
 print(len(xy))
