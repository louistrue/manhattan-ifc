from interior import *
from towers import Tower, ORIGIN
from pathlib import Path
import random
class Studio(Draw):
 def __init__(self,slug,building,offset,level):
  self.folder=Path('extension')/slug
  tw=Tower(building,j.loads(Path('../towers-footprints.json').read_bytes())[building])
  center=tw.center-ORIGIN+np.array(offset)@tw.rotation
  super().__init__(self.folder/(slug+'.jsonl'),center,tw.rotation[0],level)
  self.cameras=[];self.tw=tw
 def finish(self):
  self.close();(self.folder/'cameras.json').write_bytes(j.dumps(self.cameras))
 def cam(self,label,a,b,angle=83):
  self.cameras.append([label,(self.o+a@self.M).tolist(),(self.o+b@self.M).tolist(),angle])
 def cyl(self,n,c,x,y,a,b,r,R=None,m=16):
  if R is None:R=r
  u=np.arange(m)*math.tau/m
  v=[[x+math.cos(q)*radius,y+math.sin(q)*radius,z] for z,radius in [(a,r),(b,R)] for q in u]
  t=[]
  for i in range(m):
   k=(i+1)%m;t.extend([[i,k,m+k],[m+k,i+m,i]])
   if 0<i<m-1:t.extend([[0,k,i],[m,m+i,m+k]])
  self.add(n,c,v,t)
 def ball(self,n,c,p,r,h=None,m=10,lat=5):
  if h==None:h=r
  v=[[0,0,-h],[0,0,h]]
  t=[]
  for k in range(1,lat):
   z=-math.cos(k*math.pi/lat);a=r*math.sqrt(1-z*z);b=len(v)
   for i in range(m):
    q=i*math.tau/m;v.append([a*math.cos(q),a*math.sin(q),z*h])
    x=b+i;y=b+(i+1)%m
    if k==1:t.append([0,y,x])
    else:t.extend([[x-m,y-m,y],[x-m,y,x]])
    if k==lat-1:t.append([x,y,1])
  self.add(n,c,np.asarray(v)+p,t)
