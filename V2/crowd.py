from library import *
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('actors','life/generate.py')
actors=importlib.util.module_from_spec(spec);spec.loader.exec_module(actors)
def origin(name,vs):
 i=int(name.split(' | ')[1].split()[-1])-1
 model=actors.pedestrian(i)
 xyz=np.vstack([v for v,t in model.parts.values()])
 assert len(xyz)==len(vs)
 a=xyz[:,:2];b=vs[:,:2];P,S,Q=np.linalg.svd((a-a.mean(0)).T@(b-b.mean(0)))
 m=P@Q;o=(b-a@m).mean(0);res=np.abs(a@m+o-b).max()
 assert res<.001 and np.linalg.det(m)>.999
 return o,m[0]
if __name__=='__main__':
 positions=defaultdict(list);traffic=open('vehicles.jsonl','wb')
 for line in open('life/life.jsonl','rb'):
  n,c,v,t=j.loads(line)
  if 'Pedestrian' in n:positions[n].extend(v)
  elif 'Cyclist' not in n:traffic.write(line)
 walkers=[]
 for name,v in positions.items():
  o,d=origin(name,np.array(v));walkers.append([name,o,d])
 walkers.sort(key=lambda r:np.linalg.norm(r[1]-[-518,-6642]))
 open('people/placements.json','wb').write(j.dumps(walkers,option=j.OPT_SERIALIZE_NUMPY))
 print(len(walkers),walkers[:5])
