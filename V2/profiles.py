from render import *
from pathlib import Path
import render
d=render.db=database(':memory:')
for i,f in enumerate(sorted(Path('scanbank').glob('*.jsonl'))):
 for k,line in enumerate(open(f,'rb')):
  name,c,v,t=j.loads(line);v=np.array(v);v[:,0]+=i
  put(d,'person',str(i)+'-'+str(k),name,c,v,t)
render.render('Faces',(4.5,0,.88),[0,1,.02],10,4.65,2700)
