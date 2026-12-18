import shapely as s, pyproj,numpy as np,orjson as j,mapbox_earcut as ear
from shapely.geometry import shape
origin=np.array([585000,4515000])
def crs(epsg):
 t=pyproj.Transformer.from_crs(epsg,32618,always_xy=True)
 return lambda a:np.column_stack(t.transform(a[:,0],a[:,1]))-origin
ll=crs(4326);feet=crs(2263)
def features(name):
 return j.loads(open(name+'.geojson','rb').read())['features']
def project(g):return s.transform(shape(g),ll)
land=project(features('land')[0]['geometry']).buffer(0)
island=max(land.geoms,key=lambda x:x.area)
def polys(g):
 if g.geom_type=='Polygon':
  if g.area>.01:yield s.orient_polygons(g)
 elif hasattr(g,'geoms'):
  for p in g.geoms:yield from polys(p)
def plane(p):
 rings=[np.asarray(r.coords)[:-1,:2] for r in [p.exterior,*p.interiors]]
 xy=np.concatenate(rings);ends=np.cumsum([len(a) for a in rings],dtype=np.uint32)
 return xy,ear.triangulate_float64(xy,ends).reshape(-1,3),ends
def write(f,name,col,v,t,anchor=None):
 if not len(t):return
 v=np.asarray(v).round(3);t=np.asarray(t,dtype=np.int32)
 assert np.isfinite(v).all() and t.min()>=0 and t.max()<len(v)
 a,b,c=v[t].transpose(1,0,2);n=np.cross(b-a,c-a)
 t=t[(n*n).sum(1)>1.e-10]
 if len(t):f.write(j.dumps([name,col,np.ascontiguousarray(v),np.ascontiguousarray(t),anchor],option=j.OPT_SERIALIZE_NUMPY)+b'\n')
