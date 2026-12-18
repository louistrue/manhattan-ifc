from library import *
from pathlib import Path
import random
rng=random.Random(7381)
models=[]
for p in sorted(Path('scanbank').glob('HSR*.jsonl')):
 model=[]
 for row in open(p,'rb'):
  tag,c,v,t=j.loads(row);model.append((tag,c,np.array(v),np.array(t)))
 models.append(model)
assert len(models)==10
placements=[]
for start,vector,spots in [((-508.011,-6626.125),(-.536493,-.843905),[(5.2,1.56,2,1.53),(8.4,2.3,7,0),(11.8,1.73,9,.06),(14.92,2.32,4,.37),(16.45,1.68,6,.19)]),((-518.648,-6643.289),(.88688,-.4619995),[(1.37,2.1,5,1.68),(3.2,1.85,8,3.08),(8.7,1.48,3,2.95),(11.2,2.22,0,2.6),(15.66,1.9,1,2.9)])]:
 u=np.array(vector);r=np.array([u[1],-u[0]])
 for t,k,i,angle in spots:
  placements.append(('SoHo | Broadway at Broome '+str(i+1),np.array(start)+t*u+k*r,math.cos(angle)*u+math.sin(angle)*r,i))
positions=j.loads(open('people/placements.json','rb').read())
for n,xy,vector in positions:
 if "sample" in sys.argv:break
 p=np.array(xy)
 if any(np.linalg.norm(p-q)<1.4 for _,q,_,_ in placements):continue
 used={i for _,q,_,i in placements if np.linalg.norm(p-q)<21}
 choices=[i for i in range(10) if i not in used]
 if not choices:continue
 i=rng.choice(choices)
 angle=rng.uniform(-.26,.26) if i in [1,3,7,8,9] else rng.uniform(-1.47,1.47)
 dx,dy=vector
 placements.append((n,p,np.array([dx*math.cos(angle)-dy*math.sin(angle),dy*math.cos(angle)+dx*math.sin(angle)]),i))
out=open('sample.jsonl' if 'sample' in sys.argv else 'people.jsonl','wb');count=Counter()
for k,(n,p,dir,i) in enumerate(placements):
 a,b=dir;basis=np.array([[b,-a],[a,b]])
 if k>=10 and rng.random()<.5:basis[0]*=-1
 scale=rng.uniform(.969,1.042) if k>=10 else 1
 tint=np.array([rng.uniform(.74,1.3) for _ in range(3)]) if k>=10 else np.ones(3)
 for tag,c,v,t in models[i]:
  vs=v*scale;vs[:,:2]=vs[:,:2]@basis+p
  vs[:,2]+=elev(vs[:,:2])+.164
  # Retain natural complexion. Slightly vary textile palette in distant repeats.
  rgb=np.array(list(bytes.fromhex(c[1:])))
  if rgb[2]>=rgb[0] or rgb[1]>=rgb[0]:c='#'+bytes(np.clip(rgb*tint,0,255).astype(np.uint8)).hex()
  write(out,n+' | Digital Reality Lab '+tag,c,vs,t if np.linalg.det(basis)>0 else t[:,::-1])
 count[n.split(' | ')[0]]+=1
print(count)
open('placements.json','wb').write(j.dumps(placements,option=j.OPT_SERIALIZE_NUMPY))
