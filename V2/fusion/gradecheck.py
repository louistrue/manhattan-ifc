from base import *
openings=j.loads(Path('fusion/access/openings.geojson').read_bytes())['features']
holes=[s.geometry.shape(o['geometry']).buffer(-.01) for o in openings]
tree=s.STRtree(holes);issues=Counter();area=Counter()
for l,x,y,X,Y,p in d.execute("select layer,west,south,east,north,packet from geometry where layer in ('shore','streets','parks','markings','sidewalks')"):
 ids=tree.query(s.box(x,y,X,Y),predicate='intersects')
 if not len(ids):continue
 *_,v,f=j.loads(p)
 triangles=s.polygons(np.asarray(v)[f][:,:,:2]);triangles=triangles[s.area(triangles)>1e-7]
 for i in ids:
  inside=triangles[s.intersects(triangles,holes[i])]
  if not len(inside):continue
  a=float(s.area(s.intersection(inside,holes[i])).sum())
  if a>1e-5:issues[openings[i]['properties']['access_id']]+=1;area[l]+=a
print('surface residuals',len(issues),area,flush=True)
(out/'Checks/surface.json').write_bytes(j.dumps(dict(apertures=len(holes),trimToleranceMetres=.01,overlaps=issues,projectedArea=area),option=j.OPT_INDENT_2))
assert not issues
