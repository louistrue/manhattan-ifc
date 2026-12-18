from library import *
from city import prism
from contextlib import ExitStack
with ExitStack() as stack:
 files={k:stack.enter_context(open(k+'.jsonl','wb')) for k in ['penn','concourse','atrium']}
 count=Counter()
 for k,t,v in j.loads(open('indoor.json','rb').read()):
  if len(v)<4 or v[0]!=v[-1] or t.get('indoor')!='area' or t.get('access') in ['private','no']:continue
  p=s.Polygon(ll(np.array(v))).buffer(0)
  if not island.contains(p.centroid):continue
  x,y=p.centroid.coords[0]
  if 1150<x<1550 and -3400<y<-2900:continue
  level=t.get('level','')
  if level not in ['-1','-2','-3','-4','-5','1'] or 'name' not in t:continue
  layer='penn' if k in [541431082,541436825,541439282,928018701,928018702] else 'atrium' if k==1297188545 else 'concourse'
  if layer=='concourse' and int(level)>0:continue
  label=f"{t['name']} | OSM {k} | Level {level} | indicative Z"
  z=(float(elev(np.array([[0.,-3450.]]))[0]) if layer=='penn' else float(elev(np.array([[x,y]]))[0]))+min(0,int(level))*5.2+.12
  for g in polys(p):
   a,b,_=prism(g,.16);a[:,2]+=z-.16
   write(files[layer],label,['#bca48a','#c9cacc','#aaa799','#b9b5a8'][abs(int(level))%4],a,b)
   for strip in polys(g-g.buffer(-.15)):
    a,b,_=prism(strip,.035);a[:,2]+=z
    write(files[layer],label+' | mapped boundary','#886e4e',a,b)
  count[layer]+=1
 print(count)
