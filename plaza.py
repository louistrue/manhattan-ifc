from osm import *
from city import prism
from collections import defaultdict
from shapely.affinity import scale
pools=[];parts=defaultdict(lambda:([],[]))
def add(name,col,v,t):
 a,b=parts[name,col];b.extend(np.asarray(t)+len(a));a.extend(v)
def beam(a,b,r,R):
 d=b-a;u=np.cross(d,[0,0,1]);u/=np.linalg.norm(u);w=np.cross(d,u);w/=np.linalg.norm(w)
 ring=np.array([u+w,w-u,-u-w,u-w])
 v=np.vstack((a+r*ring,b+R*ring))
 t=[[2,1,0],[3,2,0],[4,5,6],[4,6,7]]
 for i in range(4):
  l=(i+1)%4;t.extend([[i,l,l+4],[i,l+4,i+4]])
 add('Oculus | steel ribs','#f7f5ed',v,t)
for key,t,v in ways('wtc.osm'):
 if key in ('697722178','697722181'):
  p=s.Polygon(v);pools.append(p);n=t['name']
  for g,z,h,col,label in [(p.buffer(1.25,join_style=2)-p,0,1.13,'#675346','bronze parapet'),(p,-9.2,.16,'#22515a','basin'),(scale(p,.32,.32),-9,.05,'#0f242a','central void')]:
   xyz,f,_=prism(g,h);xyz[:,2]+=z;add(n+' | '+label,col,xyz,f)
  for a,b in zip(v,v[1:]):
   add(n+' | cascades','#85acb1',[[*a,-9.1],[*b,-9.1],[*b,.8],[*a,.8]],[[0,1,2],[0,2,3]])
   for x in np.linspace(0,1,80,endpoint=False):
    xy=a+(b-a)*x;d=(b-a)*.003
    add(n+' | falls','#c3dedf',[[*xy,-9],[*(xy+d),-9],[*(xy+d),.72],[*xy,.72]],[[0,1,2],[0,2,3]])
 if key=='278033606':
  center=np.r_[s.Polygon(v).minimum_rotated_rectangle.centroid.coords[0],0.]
  u=np.array([.794,-.608,0]);w=np.array([.608,.794,0]);z=np.array([0,0,1])
  for side in (-1,1):
   last=None
   for x in np.linspace(-.995,.995,57):
    c=center+x*55*u;r=(1-x*x)**.72
    a=c+w*side*(2+14*r);b=a+z*(6+7*r)-w*side*2
    d=c+w*side*1.3+z*(9+19*r)
    wing=c+w*side*(4+34*r)+z*(11+36*r)+u*x*9
    beam(a,b,.32,.5);beam(b,d,.5,.26);beam(b,wing,.54,.06)
    if last is not None:add('Oculus | skylight','#86a4af',[*last,a,b,d],[[0,3,4],[0,4,1],[1,4,5],[1,5,2]])
    last=[a,b,d]
with open('places.jsonl','wb') as f:
 for (n,c),(v,t) in parts.items():write(f,n,c,v,t)
