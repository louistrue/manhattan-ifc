from library import *
import render
import glob
d=database();r=render.db=database(':memory:')
for k,l,n,p in d.execute("select key,layer,name,packet from geometry where east>-565 and west<-470 and north>-6690 and south<-6594 and layer not in ('metro','stations','sewer-cutaway','water-cutaway','water','trees','parks','upper','sample','atelier','people','pavement','corner')"):
 _,_,_,c,v,t=j.loads(p)
 if not any(-569<X<-464 and -6692<Y<-6594 for X,Y,Z in v) and l!='shore':continue
 put(r,l,k,n,c,v,t)
for f in ['corner.jsonl','sample.jsonl','atelier/atelier.jsonl',*glob.glob('pavement/*jsonl')]:
 for i,line in enumerate(open(f,'rb')):
  n,c,v,t,*_=j.loads(line);put(r,f,f+str(i),n,c,v,t)
if 'check' in sys.argv:
 for i,(name,p,dir,model) in enumerate(j.loads(open('placements.json','rb').read())[:10]):
  x,y=p;print(i,np.round(p,1),end=' ');ok=False
  for l,pack in r.execute("select layer,packet from geometry where layer in ('sidewalks','streets','waterworks','furniture','blocks') and west<? and east>? and south<? and north>?",(x+.36,x-.36,y+.36,y-.36)):
   _,_,n,c,v,t=j.loads(pack);a=np.array(v)[np.array(t)]
   if l in ['sidewalks','streets']:
    for tri in a[:,:,:2]:
     p0,p1,p2=tri
     if np.all(np.min(tri,0)<=p) and np.all(np.max(tri,0)>=p) and s.Polygon(tri).contains(s.Point(p)):
      print(l,end=' ');ok|=l=='sidewalks';break
   elif np.min(np.linalg.norm(a[:,:,:2]-p,axis=2))<.44:print('near',n,end=' ')
  print(ok)
else:
 render.walk('Display',-522.6,-6642.1,-514,-6635,-.43,69,1.55)
 render.walk('Corner',-527,-6640,-514,-6637,.75,74)
 render.walk('AtGrade',-524,-6648,-513,-6644,1.75,83)
