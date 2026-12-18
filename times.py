from osm import *
from city import prism
import sqlite3
out=open('times.jsonl','wb')
def solid(name,c,g,z,h):
 v,t,_=prism(g,h);v[:,2]+=z;write(out,name,c,v,t)
for key,t,v in ways('times.osm'):
 if key=='1216256939':
  a,b=v;u=(b-a)/28;d=np.array([-u[1],u[0]])/np.linalg.norm(u)
  for i in range(28):
   l=a+i*u;w=4.2+i*.09
   solid('TKTS | red glass steps %02d'%(i+1),'#c52d39',s.Polygon([l-d*w,l+d*w,l+d*w+u,l-d*w+u]),.24,.19*(i+1))
  for sign in [-1,1]:
   solid('TKTS | glass balustrade','#91acb6',s.LineString([a+4.3*sign*d,b+6.8*sign*d]).buffer(.07),.25,1.1)
 if key=='266774911':
  xy=v[:-1].mean(0);solid('One Times Square | mast','#bcbab1',s.Point(xy).buffer(.19),99,15)
  vs=[];f=[]
  for i,lat in enumerate(np.linspace(-np.pi/2,np.pi/2,11)):
   for k in range(20):
    ang=k*np.pi/10;vs.append([*(xy+1.9*np.cos(lat)*np.array([np.cos(ang),np.sin(ang)])),112+1.9*np.sin(lat)])
    if i:
     x=i*20+k;y=i*20+(k+1)%20;f.extend([[x-20,y-20,y],[x-20,y,x]])
  write(out,'Times Square Ball','#b4e8f5',vs,f)
 if key=='266170825':
  for i,(a,b) in enumerate(zip(v,v[1:])):
   d=b-a;u=d/np.linalg.norm(d);q=np.array([-u[1],u[0]])
   for k in range(5 if i!=3 else 9):
    z=6+10*k
    solid('One Times Square | display surround','#252633',s.LineString([a+q*.75,b+q*.75]).buffer(.32,cap_style=2),z,9.98)
    solid('One Times Square | LED display',['#b92d44','#217b9b','#d59c38','#42498b','#ca5647'][(i+k)%5],s.LineString([a+q*1.1+u*.28,b+q*1.1-u*.28]).buffer(.08,cap_style=2),z+.35,9.28)
 if key=='1413528620':
  solid('Duffy Square | sign','#c93443',s.LineString(v).buffer(.2),6,22)
 if key in ['702540312','702540318']:
  g=s.Polygon(v).buffer(0)
  if key=='702540312':solid('Duffy Square | plaza','#c0b8ad',g,.205,.03)
