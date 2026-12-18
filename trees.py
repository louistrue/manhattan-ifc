from geo import *
from scipy.spatial import cKDTree
from collections import defaultdict
pts=[]
for line in open('parks.jsonl','rb'):
 n,c,v,t=j.loads(line)
 if 'trunks' in n:pts.extend(np.asarray(v)[:,:2])
data=[f['properties'] for f in features('streettrees')]
xy=ll(np.array([[float(a['longitude']),float(a['latitude'])] for a in data]))
dist=cKDTree(pts).query(xy)[0]
s.prepare(land)
groups=defaultdict(list)
for i in np.where((dist>2.5)&s.contains_xy(land,*xy.T))[0]:
 x,y=xy[i];groups[int(x//300),int(y//300),int(data[i]['tree_id'])%4].append(i)
out=open('trees.jsonl','wb')
for (x,y,k),ids in groups.items():
 vs=[];ts=[];tr=[];tf=[]
 for i in ids:
  h=min(14,3.7+.38*float(data[i]['tree_dbh']));r=.305*h;p=np.r_[xy[i],0]
  o=len(vs);m=len(tr)
  vs.extend([p+[0,0,h*.23],p+[0,0,h]])
  for l in range(6):
   a=l*np.pi/3+i;u=np.array([np.cos(a),np.sin(a),0])
   vs.append(p+r*u+[0,0,h*(.55+.04*np.sin(3*a))]);q=o+2+l;b=o+2+(l+1)%6
   ts.extend([[o,b,q],[o+1,q,b]])
   if l%2==0:
    tr.extend([p+u*.18,p+u*.11+[0,0,h*.48]]);q=m+l;b=m+(l+2)%6;tf.extend([[q,b,b+1],[q,b+1,q+1]])
 write(out,f'Street canopy {x}/{y}', ['#668350','#789255','#597648','#79945e'][k],vs,ts)
 write(out,f'Street trunks {x}/{y}','#635344',tr,tf)
print(sum(map(len,groups.values())),len(data))
