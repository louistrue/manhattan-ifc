from cuts import *
masks=[]
for k,rec in j.loads((out/'Checks/entrances.json').read_bytes()).items():
 p,q=np.array(rec['xyz']),np.array(rec['outside'])
 v=(q-p)[:2]/2.65;u=np.array([v[1],-v[0]])
 masks.append(Polygon([p[:2]+u*x+v*y for x,y in [(-1.59,-.8),(1.59,-.8),(1.59,2.64),(-1.59,2.64)]]))
print('Aprons',apply(masks,['shore','streets','sidewalks','parks','markings']))
d.commit()
