from library import *
import render
from pathlib import Path
def look(layer,name,eye,target,angle=91,res=1340):
 d=render.db=database(':memory:')
 for i,line in enumerate(open(f'{layer}/{layer}.jsonl','rb')):
  n,c,v,t,*extra=j.loads(line);put(d,layer,str(i),n,c,v,t)
 if layer=="oculus":
  for i,line in enumerate(open("visitors.jsonl","rb")):
   n,c,v,t,*rest=j.loads(line);put(d,"visitors","v"+str(i),n,c,v,t)
 render.render(name,tuple(eye),np.subtract(eye,target),92,1.62,res,angle)
if 'oculus' in sys.argv:
 p=np.array([-1496.38858,-7793.02654,3.1])
 u=np.array([.794,-.608,0])
 look('oculus','Oculus',p-25*u+[0,0,-8.55],p+16*u+[0,0,6.4],96,1680)
if 'empire' in sys.argv:
 look('empire','Empire',(685.375,-3702.024,17.23),(669.259,-3693.354,19.98),76,1680)
 look('empire','Celestial',(683.613,-3701.076,17.23),(674.807,-3696.338,26.23),88)
if 'aspire' in sys.argv:
 p=np.array([-1646.83,-7632.63,394.6])
 u=np.array([.8773,-.4799,0]);w=np.array([.4799,.8773,0])
 look('aspire','Aspire',p-24*u+[0,0,1.57],p-12*u+6*w+[0,0,1.41],91)
