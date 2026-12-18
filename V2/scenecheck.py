from library import *
d=database()
for l in ['trees','furniture','waterworks','life']:
 print(l)
 for n,p in d.execute("select name,packet from geometry where layer=? and west<-490 and east>-540 and south<-6620 and north>-6660",(l,)):
  if l=='life' and 'Taxi' not in n or l=='furniture' and not ('mast' in n or 'bench' in n or 'Lamp' in n) or l=='waterworks' and 'black' not in n:continue
  vs=np.array(j.loads(p)[4]);dis=np.linalg.norm(vs[:,:2]-[-518,-6643],axis=1);i=dis.argmin()
  if dis[i]<30:print(n,vs[i],round(dis[i],1))
