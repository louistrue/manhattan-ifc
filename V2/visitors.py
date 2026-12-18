from library import *
from pathlib import Path
p=np.array([-1496.38858,-7793.02654,3.1]);u=np.array([.7939603,-.6079696,0])
w=np.array([-u[1],u[0],0])
with open('visitors.jsonl','wb') as f:
 for i,(x,y,r) in enumerate([(-9,-6,.5),(-16,3,1.5),(7,-3,-2),(-9,-4.7,-2.9),(17,8,1.75),(-2,10,.89),(24,-2,1.65),(-15,4.3,1.4),(14,-7,.1),(-6,-1.2,-1.32)]):
  a,b=math.cos(r),math.sin(r)
  for l in open(sorted(Path('scanbank').glob('HSR*.jsonl'))[i],'rb'):
   n,c,v,t=j.loads(l)
   write(f,'Oculus visitors | DRL '+n,c,np.array(v)@np.array([b*u-a*w,a*u+b*w,[0.,0.,1.]])+p+u*x+w*y+[0,0,-34*.3048+.011],t)
